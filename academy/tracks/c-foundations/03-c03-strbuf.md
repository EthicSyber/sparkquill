---
title: "C3: strbuf, a string library"
group: "Part 2: Libraries and real data"
summary: Build strbuf, a growable string library with a clean header, and learn API design, realloc growth, variadic functions with va_list, static libraries, a Makefile, unit tests and Valgrind.
---
## What you'll build

C strings are fixed-size arrays, so building text of unknown length (a report, a JSON reply, a command line) means tracking sizes by hand, which is where overflows come from. `strbuf` fixes that once: a small **library** with a header other programs include, a string that grows as you append, and a `printf`-style append:

```c
// app.c
#include <stdio.h>
#include "strbuf.h"

int main(void) {
    strbuf sb;
    if (sb_init(&sb) != 0) return 1;
    sb_append(&sb, "open ports:");
    int ports[] = {22, 80, 443};
    for (int i = 0; i < 3; i++) sb_appendf(&sb, " %d", ports[i]);
    puts(sb.data);                         // open ports: 22 80 443
    sb_free(&sb);
    return 0;
}
```

You'll use `strbuf` again in later modules, so it gets tests, a Makefile and a leak check like a real library.

## What you'll learn

- Designing a C API: names, ownership, error returns, invariants
- Header guards, and what goes in `.h` versus `.c`
- `realloc` and capacity doubling, safely
- Variadic functions: `...`, `va_list`, `va_copy` and `vsnprintf`
- `__attribute__((format))` so the compiler checks your `printf`-like function
- Building a static library (`.a`) with `ar`, and a Makefile with `test` and `valgrind` targets
- Writing unit tests, and using ASan and Valgrind on them

## Step 1: design the API first

Write the header before the code. Decide, for every function, what it returns on failure and who owns the memory:

| Decision | Choice in strbuf |
|---|---|
| Naming | every name starts with `sb_` (C has no namespaces) |
| Errors | functions that can fail return `0` or `SB_ERR_NOMEM`; they never exit or print |
| Invariant | after `sb_init`, `data` is never `NULL` and always ends with `'\0'`, so `puts(sb.data)` always works |
| Ownership | the `strbuf` owns `data`; `sb_free` releases it; `sb_detach` hands it to the caller |
| After failure | a failed append leaves the string unchanged |

An **invariant** is something that's true after every public function returns. Writing it in the header tells callers what they can rely on, and tells you what each function must preserve.

## Step 2: the header

```c
// strbuf.h (first part)
#ifndef STRBUF_H
#define STRBUF_H
#include <stddef.h>

typedef struct {
    char *data;
    size_t len;     // characters, not counting the '\0'
    size_t cap;     // bytes allocated, counting the '\0'
} strbuf;
```

The `#ifndef` **include guard** stops the header's contents being seen twice if two other headers both include it. The header includes `stddef.h` itself because it uses `size_t`: a header should compile on its own. See [headers and multiple files](/c-reference/headers-and-multiple-files).

> [!NOTE]
> The struct's fields are visible, so callers can read `sb.data` and `sb.len` directly, which is convenient. The C reference's [opaque Stack example](/c-reference/headers-and-multiple-files) shows the other style, where only a pointer type is public and every access goes through functions.

## Step 3: growing with realloc

Every append first makes sure there's room with `sb_reserve`:

```c
// strbuf.c (excerpt)
int sb_reserve(strbuf *sb, size_t extra) {
    if (extra > SIZE_MAX - sb->len - 1) return SB_ERR_NOMEM;     // len + extra + 1 would wrap
    size_t need = sb->len + extra + 1;
    if (need <= sb->cap) return 0;
    size_t cap = sb->cap ? sb->cap : SB_MIN_CAP;
    while (cap < need) {
        if (cap > SIZE_MAX / 2) { cap = need; break; }
        cap *= 2;
    }
    char *p = realloc(sb->data, cap);
    if (!p) return SB_ERR_NOMEM;
    sb->data = p;
    sb->cap = cap;
    return 0;
}
```

Three details matter:

1. **Overflow check first.** `len + extra + 1` is computed in `size_t`; if `extra` is huge, it wraps to a small number and the "enough room" test passes wrongly. This is the [integer overflow before allocation](/c-reference/secure-c) bug class.
2. **Doubling.** Growing by a fixed amount makes building a long string slow (every append copies everything); doubling keeps the average cost of an append constant.
3. **`p = realloc(...)`, not `sb->data = realloc(...)`.** If `realloc` fails it returns `NULL` but the old block is still valid. Assigning straight to `sb->data` would lose the only pointer to it: a leak, and the string would be gone.

## Step 4: appending

```c
// strbuf.c (excerpt)
int sb_append_n(strbuf *sb, const char *s, size_t n) {
    if (sb_reserve(sb, n) != 0) return SB_ERR_NOMEM;
    memcpy(sb->data + sb->len, s, n);
    sb->len += n;
    sb->data[sb->len] = '\0';
    return 0;
}
```

`sb_append` is `sb_append_n(sb, s, strlen(s))`, and `sb_append_char` passes the address of one `char` with length 1. Keeping a single function that does the real work means one place to get right.

## Step 5: a printf-style append

A **variadic** function takes a variable number of arguments, written `...`. Inside, `va_start` begins reading them as a `va_list`, and the `v` versions of the printf family (`vsnprintf`) accept that list. The trick is to call `vsnprintf` twice: once with no buffer to **measure**, then again to write.

```c
// strbuf.c (excerpt)
int sb_appendf(strbuf *sb, const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    va_list again;
    va_copy(again, ap);                       // a va_list can only be walked once
    int n = vsnprintf(NULL, 0, fmt, ap);      // how long will it be?
    va_end(ap);
    if (n < 0 || sb_reserve(sb, (size_t)n) != 0) {
        va_end(again);
        return SB_ERR_NOMEM;
    }
    vsnprintf(sb->data + sb->len, sb->cap - sb->len, fmt, again);
    va_end(again);
    sb->len += (size_t)n;
    return 0;
}
```

> [!PITFALL]
> Using the same `va_list` for both calls is undefined behaviour: the first call consumes it. That's why the code makes a copy with `va_copy`, and every `va_start` and `va_copy` needs its own `va_end`.

In the header, GCC and Clang accept an attribute that makes them check calls like they check `printf`:

```c
// strbuf.h (excerpt)
int  sb_appendf(strbuf *sb, const char *fmt, ...)
#if defined(__GNUC__) || defined(__clang__)
    __attribute__((format(printf, 2, 3)))     // argument 2 is the format, checking starts at 3
#endif
    ;
```

Now `sb_appendf(&sb, "%d", "text")` gets the same `-Wformat` warning `printf` would. The `#if` keeps the header working on compilers without the attribute.

## Step 6: tests

Each test function builds a `strbuf`, checks results with a `CHECK` macro that reports the line and keeps going, and frees what it used. Test the edges: empty strings, growth past many doublings, formats longer than the current capacity, trimming a string that's all whitespace, freeing twice. The [testing how-to](/c-reference/how-to-test-c-code) explains the macro.

## Step 7: a library and a Makefile

A **static library** is an archive of object files that the linker copies from. `ar rcs libstrbuf.a strbuf.o` builds it; programs link it like any other file. The Makefile has four jobs:

| Target | Does |
|---|---|
| `make` | builds `libstrbuf.a` with `-O2 -g` |
| `make test` | builds the tests with ASan and UBSan and runs them |
| `make valgrind` | builds the tests without sanitizers and runs them under Valgrind |
| `make clean` | removes everything built |

```text
$ make test
all tests passed
$ make valgrind
...
==29147== All heap blocks were freed -- no leaks are possible
==29147== ERROR SUMMARY: 0 errors from 0 contexts (suppressed: 0 from 0)
```

Valgrind and ASan overlap, but each catches things the other misses; running both on a library's tests is cheap insurance. On macOS, run `make test` (ASan) and use `leaks --atExit -- ./test_strbuf` in place of Valgrind.

## Practice

**1.** What happens with `sb_append(&sb, sb.data)` (appending a string to itself) once the buffer needs to grow?

:::answer
`sb_append` passes `sb.data` as `s`. `sb_reserve` calls `realloc`, which may move the string and free the old block, but `s` still points at the old block, so the `memcpy` reads freed memory. ASan reports it:

```text
ERROR: AddressSanitizer: heap-use-after-free on address 0x502000000010 ...
READ of size 10 at 0x502000000010 thread T0
    #0 ... in memcpy
```

Either document "s must not point into sb" in the header, or detect it: remember `s - sb->data` as an offset before reserving and rebuild `s` afterwards.
:::

**2.** Add `int sb_insert(strbuf *sb, size_t pos, const char *s)` that inserts text at a position.

:::hint
Reserve room first, then `memmove` the tail (including the `'\0'`) right by `strlen(s)`, then `memcpy` the new text into the gap. Use `memmove`, not `memcpy`: the source and destination overlap. Reject `pos > sb->len`.
:::

:::solution
```c
// strbuf.c (excerpt)
int sb_insert(strbuf *sb, size_t pos, const char *s) {
    if (pos > sb->len) return SB_ERR_NOMEM;   // or a new SB_ERR_RANGE code
    size_t n = strlen(s);
    if (sb_reserve(sb, n) != 0) return SB_ERR_NOMEM;
    memmove(sb->data + pos + n, sb->data + pos, sb->len - pos + 1);   // + 1 moves the '\0'
    memcpy(sb->data + pos, s, n);
    sb->len += n;
    return 0;
}
```
:::

**3.** Why does `sb_free` set `data` to `NULL` and the sizes to 0?

:::answer
So calling it twice is harmless (`free(NULL)` does nothing) and any later use of the struct fails obviously instead of touching freed memory. It also keeps the struct in a state that describes itself correctly: no buffer, length 0.
:::

## Project solution

> [!PROJECT]
> Build the `strbuf` library:
> 1. `strbuf.h` declares the type and `sb_init`, `sb_free`, `sb_reserve`, `sb_append`, `sb_append_n`, `sb_append_char`, `sb_appendf`, `sb_clear`, `sb_trim`, `sb_starts_with` and `sb_detach`, each with its contract in a comment;
> 2. `data` is always a valid `'\0'`-terminated string after `sb_init`, and a failed call leaves the string unchanged;
> 3. size calculations can't overflow, and a failed `realloc` doesn't leak;
> 4. `sb_appendf` is checked by `-Wformat`;
> 5. `make test` passes under ASan and UBSan, and `make valgrind` reports no errors and no leaks.

:::hint
Write the tests alongside each function, not at the end. Run `make test` after every change; a sanitizer report right after you wrote the bug is much easier to understand than one a week later.
:::

:::solution Project solution
`strbuf.h`:

```c
// strbuf.h - a growable string
#ifndef STRBUF_H
#define STRBUF_H
#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>

/* A string that grows as you append. data is always NUL-terminated
   (never NULL once initialised), len excludes the NUL, cap includes it. */
typedef struct {
    char *data;
    size_t len;
    size_t cap;
} strbuf;

#define SB_ERR_NOMEM (-1)

int  sb_init(strbuf *sb);                               /* 0, or SB_ERR_NOMEM */
void sb_free(strbuf *sb);                               /* safe to call twice */
int  sb_reserve(strbuf *sb, size_t extra);              /* room for extra more chars */
int  sb_append(strbuf *sb, const char *s);
int  sb_append_n(strbuf *sb, const char *s, size_t n);
int  sb_append_char(strbuf *sb, char c);
int  sb_appendf(strbuf *sb, const char *fmt, ...)
#if defined(__GNUC__) || defined(__clang__)
    __attribute__((format(printf, 2, 3)))               /* -Wformat checks the arguments */
#endif
    ;
void sb_clear(strbuf *sb);                              /* length 0, keeps the memory */
void sb_trim(strbuf *sb);                               /* strip whitespace at both ends */
bool sb_starts_with(const strbuf *sb, const char *prefix);
char *sb_detach(strbuf *sb);                            /* take the string; caller frees it */

#endif
```

`strbuf.c`:

```c
// strbuf.c
#include "strbuf.h"
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SB_MIN_CAP = 16 };

int sb_init(strbuf *sb) {
    sb->data = malloc(SB_MIN_CAP);
    if (!sb->data) {
        sb->len = sb->cap = 0;
        return SB_ERR_NOMEM;
    }
    sb->data[0] = '\0';
    sb->len = 0;
    sb->cap = SB_MIN_CAP;
    return 0;
}

void sb_free(strbuf *sb) {
    free(sb->data);
    sb->data = NULL;
    sb->len = sb->cap = 0;
}

int sb_reserve(strbuf *sb, size_t extra) {
    if (extra > SIZE_MAX - sb->len - 1) return SB_ERR_NOMEM;     /* len + extra + 1 would wrap */
    size_t need = sb->len + extra + 1;
    if (need <= sb->cap) return 0;
    size_t cap = sb->cap ? sb->cap : SB_MIN_CAP;
    while (cap < need) {
        if (cap > SIZE_MAX / 2) { cap = need; break; }
        cap *= 2;                                                /* doubling: appends stay cheap */
    }
    char *p = realloc(sb->data, cap);                            /* keep the old block if this fails */
    if (!p) return SB_ERR_NOMEM;
    sb->data = p;
    sb->cap = cap;
    return 0;
}

int sb_append_n(strbuf *sb, const char *s, size_t n) {
    if (sb_reserve(sb, n) != 0) return SB_ERR_NOMEM;
    memcpy(sb->data + sb->len, s, n);
    sb->len += n;
    sb->data[sb->len] = '\0';
    return 0;
}

int sb_append(strbuf *sb, const char *s) {
    return sb_append_n(sb, s, strlen(s));
}

int sb_append_char(strbuf *sb, char c) {
    return sb_append_n(sb, &c, 1);
}

int sb_appendf(strbuf *sb, const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    va_list again;
    va_copy(again, ap);                                  /* a va_list can only be used once */
    int n = vsnprintf(NULL, 0, fmt, ap);                 /* measure first */
    va_end(ap);
    if (n < 0 || sb_reserve(sb, (size_t)n) != 0) {
        va_end(again);
        return SB_ERR_NOMEM;
    }
    vsnprintf(sb->data + sb->len, sb->cap - sb->len, fmt, again);
    va_end(again);
    sb->len += (size_t)n;
    return 0;
}

void sb_clear(strbuf *sb) {
    sb->len = 0;
    if (sb->data) sb->data[0] = '\0';
}

void sb_trim(strbuf *sb) {
    size_t start = 0, end = sb->len;
    while (start < end && isspace((unsigned char)sb->data[start])) start++;
    while (end > start && isspace((unsigned char)sb->data[end - 1])) end--;
    memmove(sb->data, sb->data + start, end - start);
    sb->len = end - start;
    sb->data[sb->len] = '\0';
}

bool sb_starts_with(const strbuf *sb, const char *prefix) {
    size_t n = strlen(prefix);
    return n <= sb->len && memcmp(sb->data, prefix, n) == 0;
}

char *sb_detach(strbuf *sb) {
    char *s = sb->data;
    sb->data = NULL;
    sb->len = sb->cap = 0;
    return s;
}
```

`test_strbuf.c`:

```c
// test_strbuf.c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "strbuf.h"

static int failures = 0;
#define CHECK(cond) do { if (!(cond)) { failures++; \
    fprintf(stderr, "%s:%d: CHECK failed: %s\n", __FILE__, __LINE__, #cond); } } while (0)

static void test_append(void) {
    strbuf sb;
    CHECK(sb_init(&sb) == 0);
    CHECK(sb.len == 0 && strcmp(sb.data, "") == 0);
    CHECK(sb_append(&sb, "hello") == 0);
    CHECK(sb_append_char(&sb, ',') == 0);
    CHECK(sb_append_n(&sb, " world!!!", 6) == 0);
    CHECK(strcmp(sb.data, "hello, world") == 0);
    CHECK(sb.len == 12);
    sb_free(&sb);
    sb_free(&sb);                         /* twice is safe */
}

static void test_growth(void) {
    strbuf sb;
    CHECK(sb_init(&sb) == 0);
    for (int i = 0; i < 1000; i++) CHECK(sb_append(&sb, "abc") == 0);
    CHECK(sb.len == 3000);
    CHECK(sb.cap > sb.len);
    CHECK(sb.data[2999] == 'c' && sb.data[3000] == '\0');
    sb_free(&sb);
}

static void test_appendf(void) {
    strbuf sb;
    CHECK(sb_init(&sb) == 0);
    CHECK(sb_appendf(&sb, "%s has %d open ports", "10.0.0.5", 3) == 0);
    CHECK(strcmp(sb.data, "10.0.0.5 has 3 open ports") == 0);
    CHECK(sb_appendf(&sb, "%s", "") == 0);
    CHECK(sb.len == strlen("10.0.0.5 has 3 open ports"));
    /* A long formatted string forces a resize inside appendf. */
    CHECK(sb_appendf(&sb, "%0200d", 7) == 0);
    CHECK(sb.len == 25 + 200 && sb.data[sb.len - 1] == '7');
    sb_free(&sb);
}

static void test_trim_and_prefix(void) {
    strbuf sb;
    CHECK(sb_init(&sb) == 0);
    CHECK(sb_append(&sb, " \t GET /index.html \n") == 0);
    sb_trim(&sb);
    CHECK(strcmp(sb.data, "GET /index.html") == 0);
    CHECK(sb_starts_with(&sb, "GET "));
    CHECK(!sb_starts_with(&sb, "POST"));
    CHECK(!sb_starts_with(&sb, "GET /index.html and more"));
    sb_clear(&sb);
    sb_trim(&sb);
    CHECK(sb.len == 0 && sb.data[0] == '\0');
    CHECK(sb_append(&sb, "   ") == 0);
    sb_trim(&sb);
    CHECK(sb.len == 0);
    sb_free(&sb);
}

static void test_detach(void) {
    strbuf sb;
    CHECK(sb_init(&sb) == 0);
    CHECK(sb_append(&sb, "kept") == 0);
    char *s = sb_detach(&sb);
    CHECK(strcmp(s, "kept") == 0);
    CHECK(sb.data == NULL && sb.len == 0);
    free(s);                              /* the caller owns it now */
    sb_free(&sb);                         /* still safe */
}

int main(void) {
    test_append();
    test_growth();
    test_appendf();
    test_trim_and_prefix();
    test_detach();
    if (failures) {
        printf("%d checks failed\n", failures);
        return 1;
    }
    puts("all tests passed");
    return 0;
}
```

`Makefile`:

```makefile
# Makefile
CC      ?= cc
CFLAGS  ?= -std=c17 -Wall -Wextra -Wpedantic -O2 -g
SAN     := -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all

.PHONY: all test valgrind clean

all: libstrbuf.a

strbuf.o: strbuf.c strbuf.h
	$(CC) $(CFLAGS) -c strbuf.c -o $@

libstrbuf.a: strbuf.o
	$(AR) rcs $@ $^

test: test_strbuf.c strbuf.c strbuf.h
	$(CC) $(SAN) test_strbuf.c strbuf.c -o test_strbuf
	./test_strbuf

valgrind: test_strbuf.c libstrbuf.a
	$(CC) $(CFLAGS) test_strbuf.c libstrbuf.a -o test_strbuf_vg
	valgrind --leak-check=full --error-exitcode=1 ./test_strbuf_vg

clean:
	rm -f *.o *.a test_strbuf test_strbuf_vg
```

To use it from another program: `cc -std=c17 -Wall -Wextra -I path/to/strbuf app.c path/to/strbuf/libstrbuf.a -o app`.
:::

> [!CHALLENGE]
> Add `sb_split(const strbuf *sb, char sep, size_t *count)` returning a newly allocated array of newly allocated strings, and `sb_split_free` to release it. Decide and document what happens with empty fields (`"a,,b"`), then test it under ASan. This is the shape of most C APIs that return several allocations.

## Quick reference

| Need | Use |
|---|---|
| Grow a buffer | `p = realloc(old, n); if (!p) { /* old is still valid */ }` |
| Room check that can't wrap | `if (extra > SIZE_MAX - len - 1) fail;` |
| Move overlapping bytes | `memmove(dst, src, n)` |
| Variadic function | `int f(const char *fmt, ...)`, `va_start`, `va_end` |
| Use the arguments twice | `va_copy(copy, ap)` |
| Measure formatted length | `vsnprintf(NULL, 0, fmt, ap)` |
| printf checking for your function | `__attribute__((format(printf, FMT_ARG, FIRST_ARG)))` |
| Static library | `ar rcs libname.a a.o b.o`, then link `libname.a` |
| Header guard | `#ifndef NAME_H` / `#define NAME_H` / `#endif` |

## Self-check

**Q1.** Why is `sb->data = realloc(sb->data, cap);` a bug?

:::answer
If `realloc` fails it returns `NULL` and leaves the original block allocated. The assignment overwrites the only pointer to that block, so it leaks, and the string's contents are lost. Assign to a temporary, check it, then update the struct.
:::

**Q2.** What does `vsnprintf(NULL, 0, fmt, ap)` return, and why is it useful?

:::answer
The number of characters the formatted output would need (not counting the `'\0'`), without writing anything. It lets you reserve exactly enough room before formatting, so the second call never truncates.
:::

**Q3.** A test passes normally but fails under `make test`. Is the sanitizer wrong?

:::answer
Almost certainly not. ASan and UBSan report real memory errors and undefined behaviour that happened not to change the result in the normal build. Read the report's first frame in your code and fix the bug; it would surface later with another compiler, input or optimisation level.
:::
