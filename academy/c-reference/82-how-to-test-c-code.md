---
title: "How to: test C code"
group: How to
summary: Unit tests with assert and a tiny one-header framework, edge cases worth testing, running every test under sanitizers, and a GitHub Actions workflow for Linux and macOS.
---
C has no built-in test runner, but it does not need much: a test is a program that calls your functions and exits with `0` when everything matched. This page builds that up from `assert` to a small reusable header and CI.

## Step 1: split the code so it can be tested

Keep logic in functions in their own `.c` file with a header, and keep `main` thin. Then a test program links the same `.c` file with its own `main`. See [headers and multiple files](/c-reference/headers-and-multiple-files).

```c
// trim.h
#ifndef TRIM_H
#define TRIM_H
#include <stddef.h>

/* Removes leading and trailing whitespace in place; returns s. */
char *trim(char *s);
/* Parses a port number 1-65535; returns -1 if text is not one. */
int parse_port(const char *text);

#endif
```

```c
// trim.c
#include "trim.h"
#include <ctype.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>

char *trim(char *s) {
    char *start = s;
    while (isspace((unsigned char)*start)) start++;
    size_t len = strlen(start);
    while (len > 0 && isspace((unsigned char)start[len - 1])) len--;
    memmove(s, start, len);
    s[len] = '\0';
    return s;
}

int parse_port(const char *text) {
    if (text == NULL || *text == '\0') return -1;
    char *end;
    errno = 0;
    long v = strtol(text, &end, 10);
    if (errno != 0 || *end != '\0' || v < 1 || v > 65535) return -1;
    return (int)v;
}
```

## Step 2: assert

The quickest test uses `assert` from `assert.h`. A failed assert prints the file, line and expression, then aborts:

```c
// test_assert.c
#include <assert.h>
#include <string.h>
#include "trim.h"

int main(void) {
    char a[] = "  hello  ";
    assert(strcmp(trim(a), "hello") == 0);
    assert(parse_port("22") == 22);
    assert(parse_port("65536") == -1);
    return 0;
}
```

> [!PITFALL]
> `assert` does nothing when `NDEBUG` is defined, and many release builds (CMake's `Release` type included) define it. Never put code with side effects inside `assert`, and never build tests with `-DNDEBUG`.

Plain `assert` also stops at the first failure and cannot show the values it compared. A few macros fix both.

## Step 3: a one-header test framework

```c
// check.h - a tiny test framework in one header
#ifndef CHECK_H
#define CHECK_H
#include <stdio.h>
#include <string.h>

static int check_failures = 0;
static int check_count = 0;

#define CHECK(cond) do {                                                    \
        check_count++;                                                      \
        if (!(cond)) {                                                      \
            check_failures++;                                               \
            fprintf(stderr, "%s:%d: CHECK failed: %s\n",                    \
                    __FILE__, __LINE__, #cond);                             \
        }                                                                   \
    } while (0)

#define CHECK_INT_EQ(got, want) do {                                        \
        long long g_ = (got), w_ = (want);                                  \
        check_count++;                                                      \
        if (g_ != w_) {                                                     \
            check_failures++;                                               \
            fprintf(stderr, "%s:%d: %s == %lld, expected %lld\n",           \
                    __FILE__, __LINE__, #got, g_, w_);                      \
        }                                                                   \
    } while (0)

#define CHECK_STR_EQ(got, want) do {                                        \
        const char *g_ = (got), *w_ = (want);                               \
        check_count++;                                                      \
        if (g_ == NULL || strcmp(g_, w_) != 0) {                            \
            check_failures++;                                               \
            fprintf(stderr, "%s:%d: %s == \"%s\", expected \"%s\"\n",       \
                    __FILE__, __LINE__, #got, g_ ? g_ : "(null)", w_);      \
        }                                                                   \
    } while (0)

#define CHECK_DONE() (                                                      \
        printf("%d checks, %d failed\n", check_count, check_failures),      \
        check_failures == 0 ? 0 : 1)

#endif
```

Why it is written this way:

- `#cond` turns the expression into a string, and `__FILE__` / `__LINE__` give the location, so a failure says exactly what broke.
- `do { ... } while (0)` makes each macro act like one statement, so it is safe inside an `if` without braces (see [the preprocessor](/c-reference/preprocessor)).
- The values are copied into `g_` and `w_` once, so an argument like `next()` is not called twice.
- It keeps going after a failure and reports a count at the end.

## Step 4: test the edges

```c
// test_trim.c
#include "check.h"
#include "trim.h"

static void test_trim(void) {
    char a[] = "  hello  ";
    CHECK_STR_EQ(trim(a), "hello");
    char b[] = "\t\n";
    CHECK_STR_EQ(trim(b), "");
    char c[] = "";
    CHECK_STR_EQ(trim(c), "");
    char d[] = "no-spaces";
    CHECK_STR_EQ(trim(d), "no-spaces");
}

static void test_parse_port(void) {
    CHECK_INT_EQ(parse_port("22"), 22);
    CHECK_INT_EQ(parse_port("65535"), 65535);
    CHECK_INT_EQ(parse_port("0"), -1);
    CHECK_INT_EQ(parse_port("65536"), -1);
    CHECK_INT_EQ(parse_port("80x"), -1);
    CHECK_INT_EQ(parse_port(""), -1);
    CHECK_INT_EQ(parse_port(NULL), -1);
    CHECK_INT_EQ(parse_port("99999999999999999999"), -1);
}

int main(void) {
    test_trim();
    test_parse_port();
    return CHECK_DONE();
}
```

```text
$ cc -std=c17 -Wall -Wextra -g -fsanitize=address,undefined test_trim.c trim.c -o test_trim
$ ./test_trim
12 checks, 0 failed
```

And when something is wrong (here the test expects `parse_port("0")` to be `0`):

```text
test_trim.c:19: parse_port("0") == -1, expected 0
12 checks, 1 failed
```

What to test for almost every C function:

| Edge | Examples |
|---|---|
| Empty input | `""`, length `0`, an empty file |
| `NULL` pointers | if the function promises to handle them |
| Boundaries | `0`, `1`, the maximum, one past the maximum (`65535`, `65536`) |
| Overflow | numbers too big for the type (`"99999999999999999999"`) |
| Trailing junk | `"80x"`, `" 80"` |
| Exactly full buffers | input whose length equals the buffer size minus one, and equal to it |
| Every error path | missing files, failed allocations, truncated records |

## Step 5: always run tests under sanitizers

A test that passes can still write past a buffer. Build the test binary with `-fsanitize=address,undefined -fno-sanitize-recover=all` so any memory error or undefined behaviour **fails** the test run, instead of being printed and ignored. See [debugging and sanitizers](/c-reference/debugging-and-sanitizers).

In a Makefile (see [build tools](/c-reference/build-tools)):

```makefile
# Makefile (excerpt)
TEST_FLAGS := -std=c17 -Wall -Wextra -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all

test: test_trim
	./test_trim

test_trim: test_trim.c trim.c trim.h check.h
	$(CC) $(TEST_FLAGS) test_trim.c trim.c -o $@
```

## Step 6: run it in CI

`.github/workflows/c.yml` builds and tests on Linux with GCC and Clang, and on macOS:

```yaml
name: C
on: [push, pull_request]

jobs:
  test:
    strategy:
      matrix:
        include:
          - { os: ubuntu-latest, cc: gcc }
          - { os: ubuntu-latest, cc: clang }
          - { os: macos-latest, cc: clang }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - name: Build and test with sanitizers
        run: make test CC=${{ matrix.cc }}
      - name: Release build has no warnings
        run: ${{ matrix.cc }} -std=c17 -Wall -Wextra -Werror -O2 -c trim.c
```

Two compilers catch more problems than one, because GCC and Clang warn about different things. Add Valgrind on the Linux job (`sudo apt-get install -y valgrind`, then `valgrind --error-exitcode=1 ./test_trim` on a build without sanitizers) for an extra check.

## Bigger projects

When the number of tests grows, a framework saves work:

| Framework | Style |
|---|---|
| **Unity** (ThrowTheSwitch) | small, plain C, popular for embedded code |
| **cmocka** | mocks for functions, used by Samba and libssh |
| **Criterion** | tests register themselves; parallel runs |
| **CTest** | CMake's runner: `add_test()` then `ctest` runs any test program |

Fuzzing complements unit tests for anything that parses input; see the fuzzing section of [debugging and sanitizers](/c-reference/debugging-and-sanitizers).
