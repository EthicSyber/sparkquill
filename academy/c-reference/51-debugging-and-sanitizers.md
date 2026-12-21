---
title: Debugging and sanitizers
group: Tools and safety
summary: Finding memory bugs with AddressSanitizer, UndefinedBehaviorSanitizer and Valgrind, reading their reports, and stepping through a crash with gdb or lldb.
---
C does not check array bounds, freed pointers or overflow for you. Four tools do, and every C project should run at least the first two on every test run.

| Tool | Finds | How |
|---|---|---|
| **AddressSanitizer** (ASan) | buffer overflows, use after free, double free, leaks | compile with `-fsanitize=address` |
| **UndefinedBehaviorSanitizer** (UBSan) | signed overflow, bad shifts, misaligned or null pointer use | compile with `-fsanitize=undefined` |
| **Valgrind** (Memcheck) | invalid reads and writes, leaks, uninitialised values | run `valgrind ./app`; no rebuild needed |
| **gdb** / **lldb** | where and why a program crashed; step through code | compile with `-g`, run under the debugger |

ThreadSanitizer (`-fsanitize=thread`) finds data races in threaded code; it cannot be combined with ASan. MemorySanitizer (`-fsanitize=memory`, Clang on Linux only) finds reads of uninitialised memory.

## The debug build

```bash
cc -std=c17 -Wall -Wextra -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer app.c -o app
```

`-g` puts file and line numbers in the reports, `-fno-omit-frame-pointer` keeps stack traces complete, and `-O1` keeps the program fast enough to test while staying readable. Sanitizers slow a program by about 2x and use more memory, so ship release builds without them.

> [!NOTE]
> On macOS, Apple's Clang supports ASan and UBSan but not LeakSanitizer. Use `leaks --atExit -- ./app` (built into macOS) to find leaks there, or run your tests on Linux too.

## A heap buffer overflow

This loop writes one element past the end of a 5-element array:

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int n = 5;
    int *scores = malloc(n * sizeof *scores);
    if (!scores) return 1;
    for (int i = 0; i <= n; i++)    // bug: <= runs one past the end
        scores[i] = i * 10;
    printf("%d\n", scores[0]);
    free(scores);
    return 0;
}
```

Without a sanitizer it prints `0` and exits normally: the bug is silent. With ASan (saved as `overflow.c`):

```text
==26341==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x503000000054 at pc 0x55c5231373da bp 0x7ffc44daf9c0 sp 0x7ffc44daf9b0
WRITE of size 4 at 0x503000000054 thread T0
    #0 0x55c5231373d9 in main /tmp/cdbg/overflow.c:9
    ...
0x503000000054 is located 0 bytes after 20-byte region [0x503000000040,0x503000000054)
allocated by thread T0 here:
    #0 0x7f2ae46fd9c7 in malloc ../../../../src/libsanitizer/asan/asan_malloc_linux.cpp:69
    #1 0x55c5231372ef in main /tmp/cdbg/overflow.c:6
SUMMARY: AddressSanitizer: heap-buffer-overflow /tmp/cdbg/overflow.c:9 in main
==26341==ABORTING
```

How to read it, top to bottom:

1. **What**: `heap-buffer-overflow`, a `WRITE of size 4` (one `int`).
2. **Where**: the first frame in your code, `overflow.c:9`, the line inside the loop.
3. **Which memory**: "0 bytes after 20-byte region": exactly one past the end of the 5 × 4 byte array.
4. **Its history**: "allocated by ... overflow.c:6", the `malloc`.

The program stops at the first error, so fix it and run again. The block of "shadow bytes" after the summary is ASan's internal map and can be ignored.

## Use after free

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
    char *msg = malloc(16);
    if (!msg) return 1;
    strcpy(msg, "hello");
    free(msg);
    printf("%s\n", msg);            // bug: msg was freed
    return 0;
}
```

GCC 12 and newer already warn at compile time: `warning: pointer 'msg' used after 'free' [-Wuse-after-free]`. When the pattern is too indirect for the compiler, ASan catches it at run time and shows three stacks: the bad access, where the memory was **freed**, and where it was **allocated**:

```text
==26350==ERROR: AddressSanitizer: heap-use-after-free on address 0x502000000010 ...
READ of size 2 at 0x502000000010 thread T0
    #1 0x55a98afe32cf in main /tmp/cdbg/uaf.c:10
freed by thread T0 here:
    #1 0x55a98afe32ad in main /tmp/cdbg/uaf.c:9
previously allocated by thread T0 here:
    #1 0x55a98afe325e in main /tmp/cdbg/uaf.c:6
```

Setting a pointer to `NULL` right after `free` turns a silent use-after-free into an immediate, obvious crash.

## Leaks

```c
#include <stdlib.h>
#include <string.h>

static char *copy(const char *s) {
    char *p = malloc(strlen(s) + 1);
    if (p) strcpy(p, s);
    return p;
}

int main(void) {
    char *a = copy("kept");
    char *b = copy("forgotten");    // bug: never freed
    (void)b;
    free(a);
    return 0;
}
```

LeakSanitizer is part of ASan on Linux and reports when the program exits:

```text
==26359==ERROR: LeakSanitizer: detected memory leaks

Direct leak of 10 byte(s) in 1 object(s) allocated from:
    #0 0x7fb7092fd9c7 in malloc ../../../../src/libsanitizer/asan/asan_malloc_linux.cpp:69
    #1 0x55d487db0286 in copy /tmp/cdbg/leak2.c:5
    #2 0x55d487db0304 in main /tmp/cdbg/leak2.c:12

SUMMARY: AddressSanitizer: 10 byte(s) leaked in 1 allocation(s).
```

Read the stack from the bottom up: `main` line 12 called `copy`, which allocated the 10 bytes ("forgotten" plus its terminator). That is where ownership started, so that is where a matching `free` belongs.

## Undefined behaviour

```c
#include <limits.h>
#include <stdio.h>

int main(void) {
    int big = INT_MAX;
    int next = big + 1;             // signed overflow: undefined behaviour
    printf("%d\n", next);
    return 0;
}
```

With `-fsanitize=undefined`, the program reports the line and keeps running (it then prints `-2147483648`, but nothing guarantees that):

```text
app.c:6:9: runtime error: signed integer overflow: 2147483647 + 1 cannot be represented in type 'int'
```

Add `-fno-sanitize-recover=undefined` to make UBSan stop at the first error, which is what you want in tests. See [undefined behaviour](/c-reference/undefined-behavior) for the full list of traps.

## Valgrind

Valgrind runs an unchanged program on a simulated CPU and checks every memory access. It is about 20 to 50 times slower than ASan but needs no rebuild (only `-g` for line numbers). It runs on Linux; on Apple Silicon Macs use ASan instead.

```bash
valgrind --leak-check=full ./overflow
```

```text
==26370== Invalid write of size 4
==26370==    at 0x1091E9: main (overflow.c:9)
==26370==  Address 0x4a7c054 is 0 bytes after a block of size 20 alloc'd
==26370==    at 0x4846828: malloc (in /usr/libexec/valgrind/vgpreload_memcheck-amd64-linux.so)
==26370==    by 0x1091AC: main (overflow.c:6)
...
==26370== ERROR SUMMARY: 1 errors from 1 contexts (suppressed: 0 from 0)
```

Leaks are grouped by how sure Valgrind is: **definitely lost** (no pointer to the block is left: a real leak), **indirectly lost** (only reachable through a lost block), **possibly lost**, and **still reachable** (pointers exist at exit; usually harmless). Fix "definitely lost" first.

Do not run a program under both: build without `-fsanitize` for Valgrind.

## Debugging a crash with gdb

```c
#include <stdio.h>
#include <string.h>

struct user { const char *name; int age; };

static size_t name_length(const struct user *u) {
    return strlen(u->name);
}

int main(void) {
    struct user people[] = { {"ada", 36}, {NULL, 41} };
    for (int i = 0; i < 2; i++)
        printf("%zu\n", name_length(&people[i]));
    return 0;
}
```

Run in a terminal, it prints `3` and then `Segmentation fault` (exit code 139). Build with `-g -O0` and run it in gdb:

```text
$ gdb -q ./crash
(gdb) run
Program received signal SIGSEGV, Segmentation fault.
__strlen_evex () at ../sysdeps/x86_64/multiarch/strlen-evex-base.S:81
(gdb) bt
#0  __strlen_evex () at ../sysdeps/x86_64/multiarch/strlen-evex-base.S:81
#1  0x00005555555551a8 in name_length (u=0x7fffffffa5b0) at crash.c:7
#2  0x0000555555555208 in main () at crash.c:13
(gdb) frame 1
#1  0x00005555555551a8 in name_length (u=0x7fffffffa5b0) at crash.c:7
7	    return strlen(u->name);
(gdb) print *u
$1 = {name = 0x0, age = 41}
(gdb) frame 2
(gdb) print i
$2 = 1
```

The crash is inside the C library (`strlen`), but the **backtrace** (`bt`) shows the first frame in your code: line 7, called from line 13 with `i == 1`, whose `name` is `NULL`. Crashes inside library functions almost always mean you passed them a bad pointer.

| gdb | lldb | Does |
|---|---|---|
| `run args` | `run args` | start the program |
| `break file.c:42` | `b file.c:42` | stop at a line |
| `break func` | `b func` | stop when a function is called |
| `next` / `step` | `next` / `step` | run one line, over / into calls |
| `continue` | `continue` | run to the next breakpoint |
| `bt` | `bt` | backtrace: the chain of calls |
| `frame N` / `up` / `down` | `frame select N` / `up` / `down` | move between stack frames |
| `print expr` | `p expr` | show a value; `print *ptr`, `print arr[3]` |
| `print arr[0]@5` | `parray 5 arr` | show 5 elements behind a pointer |
| `info locals` | `frame variable` | all local variables |
| `watch var` | `watchpoint set variable var` | stop when a variable changes |
| `quit` | `quit` | exit |

On macOS, Apple ships `lldb` with the Xcode command line tools; gdb is not available on Apple Silicon. Both work the same way with `-g`.

> [!TIP]
> Without a debugger, `printf` debugging works too, but print to `stderr` (`fprintf(stderr, ...)`). `stdout` is buffered when it goes to a file or pipe, so lines printed just before a crash can be lost.

## Fuzzing

A **fuzzer** feeds your code millions of generated inputs and reports any that crash. With Clang, write one function and link with `-fsanitize=fuzzer,address`:

```c
// fuzz_parse.c
#include <stddef.h>
#include <stdint.h>

int parse_record(const char *data, size_t len);   // the code under test

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    parse_record((const char *)data, size);
    return 0;
}
```

```bash
clang -g -O1 -fsanitize=fuzzer,address fuzz_parse.c parse.c -o fuzz_parse
./fuzz_parse corpus/          # runs until it finds a crash; saves the input as crash-<hash>
```

Fuzzing finds the input-handling bugs attackers look for, so fuzz every parser that reads untrusted data. The C track's last project sets this up in CI.
