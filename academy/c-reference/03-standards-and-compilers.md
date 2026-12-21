---
title: Standards and compilers
group: Start here
summary: The C standards from C89 to C23 and what each added, the main compilers, the flags worth always using, and how a .c file becomes a program.
---
## The standards

C is defined by an ISO standard, revised every several years. Each compiler supports a range of them; you pick one with a flag.

| Standard | Flag | Year | Notable additions |
|---|---|---|---|
| C89 / C90 | `-std=c89` | 1989 | the first standard ("ANSI C") |
| C99 | `-std=c99` | 1999 | `//` comments, declarations anywhere, `for (int i…)`, `stdint.h`, `stdbool.h`, `inline`, designated initialisers, variable-length arrays, `long long`, `snprintf` |
| C11 | `-std=c11` | 2011 | `_Static_assert`, `_Generic`, threads (`threads.h`, optional), atomics, anonymous structs, `aligned_alloc`, `_Noreturn` |
| C17 | `-std=c17` | 2018 | bug fixes only: the safe, universal default today |
| **C23** | `-std=c23` | 2024 | `bool`/`true`/`false`, `nullptr`, `constexpr`, `typeof`, `auto` type inference, `[[nodiscard]]` and other attributes, binary literals `0b1010`, digit separators `1'000'000`, `#embed`, `<stdbit.h>`, `<stdckdint.h>` checked arithmetic, `memset_explicit`; K&R function definitions removed |

The next standard is being drafted under the working name **C2y**.

> [!NOTE]
> GCC 15 and later compile as C23 (`gnu23`) by default. Older compilers default to C17. Say what you mean with `-std=c17` or `-std=c23`, so a build behaves the same everywhere. In code, `__STDC_VERSION__` tells you which standard is active: `201710L` for C17 and `202311L` for C23 (some compilers released before C23 was final report a provisional value such as `202000L`).

A taste of C23:

```c
// C23
#include <stdio.h>
#include <stdckdint.h>

constexpr int MAX_USERS = 1'000;

[[nodiscard]] static int twice(int x) { return x * 2; }

int main(void) {
    auto n = twice(21);                 // n is an int
    typeof(n) copy = n;
    bool ok = true;
    int *p = nullptr;
    int sum;
    if (ckd_add(&sum, MAX_USERS, 0b1010)) {  // returns true on overflow
        return 1;
    }
    printf("%d %d %d %d %s\n", n, copy, sum, ok, p == nullptr ? "null" : "set");
    return 0;
}
```

## The compilers

| Compiler | Where | Notes |
|---|---|---|
| **GCC** | Linux (default), everywhere | `gcc`. The reference for Linux and most embedded work. |
| **Clang** | macOS (as `cc`/`gcc` from Xcode's command line tools), Linux, Windows | `clang`. Very clear error messages; the sanitizers and `clang-tidy` come from the same project. |
| **MSVC** | Windows (Visual Studio) | `cl`. Supports C11 and C17 with `/std:c11` / `/std:c17`; its C23 support is partial. |

> [!TIP]
> On macOS, `gcc` is actually Clang (`gcc --version` says "Apple clang"). That's fine for everything on this shelf.

## Flags worth always using

```bash
gcc -std=c17 -Wall -Wextra -Wpedantic -g -O0 main.c -o app                 # while developing
gcc -std=c17 -Wall -Wextra -g -fsanitize=address,undefined main.c -o app   # while testing
gcc -std=c17 -Wall -Wextra -O2 -D_FORTIFY_SOURCE=3 -fstack-protector-strong main.c -o app  # for release
```

| Flag | Does |
|---|---|
| `-std=c17` | pick the standard |
| `-Wall -Wextra` | turn on the most useful warnings (they're off by default!) |
| `-Wpedantic` | warn about compiler extensions outside the standard |
| `-Werror` | treat warnings as errors (good in CI) |
| `-g` | include debug information for gdb and lldb |
| `-O0` / `-O2` | no optimisation (debugging) / standard optimisation (release) |
| `-fsanitize=address,undefined` | catch memory errors and undefined behaviour at run time |
| `-D_FORTIFY_SOURCE=3` | checked versions of `memcpy`, `strcpy`… (needs `-O1` or higher) |
| `-fstack-protector-strong` | detect stack buffer overflows before a function returns |
| `-o name` | name the output |
| `-c` | compile only, producing an object file |
| `-I dir` / `-L dir` / `-lname` | where to find headers / libraries, and which library to link |

More in [build tools](/c-reference/build-tools) and [sanitizers](/c-reference/debugging-and-sanitizers).

## From source to program

```text
main.c ──preprocess──▶ (main.i) ──compile──▶ (main.s) ──assemble──▶ main.o ┐
util.c ─────────────────────────────────────────────────────────▶ util.o ├─link──▶ app
libc  (printf, malloc …) ─────────────────────────────────────────────────┘
```

1. **Preprocess**: paste in `#include` files, expand macros, drop `#if`'d-out code (`gcc -E` shows the result).
2. **Compile**: C to assembly for one *translation unit* at a time (`gcc -S`).
3. **Assemble**: assembly to an object file of machine code (`gcc -c`).
4. **Link**: join object files and libraries, resolving every name to its definition.

That's why a missing `#include` gives a **compiler** warning ("implicit declaration"), but a missing function body gives a **linker** error ("undefined reference to `foo`").
