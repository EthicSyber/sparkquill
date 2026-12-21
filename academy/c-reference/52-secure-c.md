---
title: Secure C
group: Tools and safety
summary: The bug classes attackers look for in C - overflows, format strings, integer wraparound, use after free, races and injection - with the safe pattern for each and the hardening flags to ship with.
---
Most serious security bugs in operating systems, browsers and network devices are **memory-safety** bugs in C and C++. Learning C as a security person means learning to spot these patterns in code reviews and exploit write-ups, and never writing them yourself.

| Bug class | CWE | Typical cause |
|---|---|---|
| Stack or heap buffer overflow | CWE-787, CWE-121, CWE-122 | copying input without checking its length |
| Out-of-bounds read | CWE-125 | trusting a length field from the input |
| Format string | CWE-134 | `printf(user_input)` |
| Integer overflow before allocation | CWE-190, CWE-680 | `malloc(count * size)` wraps to a small number |
| Use after free / double free | CWE-416, CWE-415 | two owners of one pointer |
| Uninitialised memory | CWE-457, CWE-908 | sending a struct with padding or unset fields |
| Time-of-check to time-of-use | CWE-367 | `access()` then `open()` |
| OS command injection | CWE-78 | `system()` with user input |

## Copy with a length, every time

```c
// does not compile cleanly with -Werror: never write this
char name[16];
strcpy(name, "a name much longer than sixteen bytes");   // writes past the end of name
```

```c
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
    const char *input = argc > 1 ? argv[1] : "a name much longer than sixteen bytes";
    char name[16];

    int n = snprintf(name, sizeof name, "%s", input);   // always terminated, never overflows
    if (n < 0 || (size_t)n >= sizeof name) {
        fprintf(stderr, "name too long (%d bytes, max %zu)\n", n, sizeof name - 1);
        return 1;
    }
    printf("hello %s\n", name);
    return 0;
}
```

| Avoid | Use instead | Why |
|---|---|---|
| `gets` | `fgets` | `gets` cannot be used safely; removed in C11 |
| `strcpy`, `strcat` | `snprintf`, or check `strlen` first and `memcpy` | no length limit |
| `sprintf` | `snprintf` | no length limit |
| `strncpy` | `snprintf`, or `memcpy` plus a terminator | does not terminate when the source is too long |
| `scanf("%s", buf)` | `scanf("%15s", buf)`, or `fgets` then parse | no width means no limit |
| `atoi` | `strtol` with `errno` and end-pointer checks | cannot report errors or overflow |
| `system`, `popen` with input | `execvp` / `posix_spawnp` with an argument array | the shell interprets `; | $()` |
| `rand` for secrets | `getrandom` (Linux) or `arc4random_buf` (macOS, BSD, glibc 2.36+) | `rand` is predictable |

See [string functions](/c-reference/string-functions) for each one in detail.

## Format strings

```c
#include <stdio.h>

int main(int argc, char **argv) {
    const char *user = argc > 1 ? argv[1] : "%x %x %x %n";
    // printf(user);          // BUG: the input becomes the format; %x leaks the stack, %n writes memory
    printf("%s\n", user);     // the input is only ever an argument
    fputs(user, stdout);      // or skip formatting altogether
    putchar('\n');
    return 0;
}
```

GCC and Clang warn with `-Wformat-security` (part of `-Wformat=2`) when the format is not a string literal. Treat that warning as an error.

## Integer overflow in sizes

`count * size` is computed in `size_t`. If an attacker controls `count`, the product can **wrap** to a small number: `malloc` succeeds with a tiny buffer and the loop that fills it overflows the heap.

```c
// C23
#include <stdckdint.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

void *alloc_array(size_t count, size_t size) {
    size_t bytes;
    if (ckd_mul(&bytes, count, size)) return NULL;   // true when the result did not fit
    return malloc(bytes);
}

int main(void) {
    void *ok = alloc_array(1000, 8);
    void *bad = alloc_array(SIZE_MAX / 4, 8);        // would wrap around
    printf("ok %s, bad %s\n", ok ? "allocated" : "NULL", bad ? "allocated" : "NULL");
    free(ok);
    return 0;
}
```

Output: `ok allocated, bad NULL`. Before C23, use `calloc(count, size)` (which checks the multiplication itself), `reallocarray`, or check by hand: `if (size != 0 && count > SIZE_MAX / size) return NULL;`.

> [!PITFALL]
> Lengths read from a file or packet are attacker-controlled. Check every one against the bytes you actually have **before** using it: `if (len > remaining) return ERR_TRUNCATED;`. Heartbleed was an out-of-bounds read caused by trusting a length field.

## Signed and unsigned

Comparing an `int` with a `size_t` converts the `int` to unsigned, so `-1` becomes a huge number. A negative length that slips past `if (len < sizeof buf)` because the check used `int` is a classic overflow. Keep sizes in `size_t`, parse input with `strtoul` or `strtoll` plus range checks, and compile with `-Wsign-compare` (in `-Wextra`) and `-Wconversion`.

## Use after free and double free

- Give every allocation **one owner**: the function or struct responsible for freeing it. Document it in the header.
- Set the pointer to `NULL` after `free`. `free(NULL)` is a safe no-op, so a second `free` does nothing instead of corrupting the heap.
- Don't keep pointers into an array that might be `realloc`ed; keep an index instead.
- Run tests under ASan (see [debugging and sanitizers](/c-reference/debugging-and-sanitizers)).

## Uninitialised memory and leaking secrets

```c
#include <string.h>

struct reply {
    char status;        // 1 byte, then 3 bytes of padding
    int code;
};

void fill(struct reply *r) {
    memset(r, 0, sizeof *r);   // zero the padding too, before it is sent anywhere
    r->status = 'O';
    r->code = 200;
}
```

Padding bytes and unset fields hold whatever was in that memory before, which can include keys or passwords. Zero structs before filling them (or initialise with `= {0}`), and send fields one at a time rather than raw structs.

To wipe a secret, plain `memset` before `free` can be **removed by the optimiser** because nothing reads the memory afterwards. Use a function the compiler must keep: C23's `memset_explicit` where your C library has it, `explicit_bzero` on Linux and BSD, or `memset_s` on macOS.

## Races on files (TOCTOU)

```c
#define _POSIX_C_SOURCE 200809L
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>

int main(void) {
    // BUG pattern: if (access(path, W_OK) == 0) fd = open(path, O_WRONLY);
    // Between the check and the open, an attacker can swap the file for a symlink to /etc/shadow.

    int fd = open("/tmp/report.txt", O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (fd < 0) { perror("/tmp/report.txt"); return 1; }   // fails safely if it already exists
    if (write(fd, "ok\n", 3) != 3) perror("write");
    close(fd);
    unlink("/tmp/report.txt");
    return 0;
}
```

Open first, then check what you opened with `fstat`. For temporary files, use `mkstemp`, which creates a unique file with mode `0600` atomically.

## Hardening flags for release builds

These do not fix bugs, but they make many bugs much harder to exploit:

```bash
cc -std=c17 -O2 -Wall -Wextra -Wformat=2 -Werror=format-security \
   -D_FORTIFY_SOURCE=3 -fstack-protector-strong -fstack-clash-protection \
   -fPIE -pie -Wl,-z,relro,-z,now -Wl,-z,noexecstack \
   app.c -o app
```

| Flag | Protects against |
|---|---|
| `-D_FORTIFY_SOURCE=3` (needs `-O1` or higher) | adds bounds checks to `memcpy`, `strcpy`, `sprintf` and friends when sizes are known |
| `-fstack-protector-strong` | a **canary** before the return address; overwriting it aborts the program |
| `-fstack-clash-protection` | jumping over the guard page with a huge stack allocation |
| `-fPIE -pie` | makes the program position independent, so **ASLR** can move it |
| `-Wl,-z,relro,-z,now` | makes the GOT read-only after start-up |
| `-Wl,-z,noexecstack` | a non-executable stack (**NX**) |
| `-fcf-protection` (x86) / `-mbranch-protection=standard` (Arm) | control-flow integrity in hardware |

GCC 14 and newer can turn on a recommended set with one flag, `-fhardened`. Ubuntu, Fedora and Debian already enable most of these by default. `checksec --file=./app` (from the `checksec` package or pwntools) shows which protections a binary has: the same check a penetration tester runs first.

> [!NOTE]
> On macOS, Apple's toolchain enables stack protectors, PIE and NX by default, and Apple Silicon adds pointer authentication for system code.

## A review checklist

When you read C code, for a review or a bug hunt, ask of every function that touches input:

1. Where does each length come from, and is it checked against the real buffer size?
2. Can any size calculation overflow or go negative?
3. Is every `malloc`, `open` and `fopen` checked, and freed or closed on **every** path?
4. Can a pointer be used after the thing it points to was freed or reallocated?
5. Is input ever used as a format string, a shell command, or a path without checks?
6. Do the tests run under ASan and UBSan, and is the parser fuzzed?

The [CERT C Coding Standard](https://wiki.sei.cmu.edu/confluence/display/c/SEI+CERT+C+Coding+Standard) and the CWE Top 25 go deeper. For the Rust approach, where the compiler rules out most of this table, see [C and Rust](/c-reference/c-and-rust).
