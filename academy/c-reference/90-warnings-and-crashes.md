---
title: Warnings, errors and crashes
group: Troubleshooting
summary: What common GCC and Clang messages, linker errors and run-time crashes (segfaults, double free, stack smashing) mean, and how to fix each one.
---
Messages below are real output from GCC 14 with `-Wall -Wextra`. Clang words them a little differently but uses the same warning names in brackets, such as `[-Wformat]`, so you can search either.

> [!TIP]
> Fix the **first** error first. One missing semicolon or header can cause a cascade of later errors that disappear once it is fixed. Build with `-Wall -Wextra` always, and treat every warning as a bug until you know why it is not.

## Compiler errors

| Message | Means | Fix |
|---|---|---|
| `error: implicit declaration of function 'printf' [-Wimplicit-function-declaration]` | you called a function before any declaration of it (an error since GCC 14) | include its header (`stdio.h` here), or declare your own function above the call or in a header |
| `error: 'count' undeclared (first use in this function)` | a name that does not exist here | a typo, a variable declared in another block, or a missing header |
| `error: expected ',' or ';' before 'return'` | a missing `;` on the line **before** | look at the end of the previous line |
| `error: conflicting types for 'f'; have 'double(int)'` | the definition does not match an earlier declaration | make the prototype in the header match the definition |
| `error: passing argument 1 of 'f' from incompatible pointer type [-Wincompatible-pointer-types]` | wrong pointer type, such as `double *` for `int *` (an error since GCC 14) | pass the right type; casting usually hides a real bug |
| `error: initialization of 'int *' from 'int' makes pointer from integer without a cast [-Wint-conversion]` | a number where a pointer belongs, often a missing `&` or `*` | check the levels of indirection (see [pointers](/c-reference/pointers)) |
| `error: storage size of 'x' isn't known` | a variable of an incomplete struct type | include the header that defines the struct, or use a pointer to it |
| `error: invalid use of undefined type 'struct stack'` | reaching inside an opaque struct | use the functions from its header instead |
| `error: lvalue required as left operand of assignment` | assigning to something that is not a variable, like `a + 1 = 2` or `if (5 = x)` | fix the expression |

## Warnings that are almost always bugs

| Warning | Means | Fix |
|---|---|---|
| `format '%d' expects argument of type 'int', but argument 2 has type 'long int' [-Wformat=]` | the `printf` format does not match the value | `%ld` for `long`, `%zu` for `size_t`, `%lld` for `long long`, `%p` for pointers |
| `control reaches end of non-void function [-Wreturn-type]` | a path that returns nothing; the caller gets garbage | add the missing `return` |
| `'total' is used uninitialized [-Wuninitialized]` | reading a variable before setting it (often only reported with `-O1` or higher) | initialise at the declaration: `int total = 0;` |
| `function returns address of local variable [-Wreturn-local-addr]` | the local is gone once the function returns | return by value, use a caller's buffer, or `malloc` (see [dynamic memory](/c-reference/dynamic-memory)) |
| `suggest parentheses around assignment used as truth value [-Wparentheses]` | `if (x = 5)` assigns instead of comparing | use `==`; wrap in extra parentheses only when assignment is intended |
| `comparison of integer expressions of different signedness: 'int' and 'size_t' [-Wsign-compare]` | a negative `int` turns into a huge unsigned number | use `size_t` for sizes and indexes |
| `pointer 'msg' used after 'free' [-Wuse-after-free]` | exactly what it says | stop using it, or free it later |
| `'__builtin_memcpy' writing 10 bytes into a region of size 8 overflows the destination [-Wstringop-overflow=]` | the compiler proved a buffer overflow | make the buffer bigger or copy with a length check |
| `conversion from 'double' to 'int' may change value [-Wfloat-conversion]` (with `-Wconversion`) | the fraction is dropped silently | convert explicitly with `(int)` or `lround` |

## Linker errors

These come from `ld` (Linux) or `ld` with Apple's wording (macOS) after compiling succeeded.

```text
/usr/bin/ld: /tmp/ccazZ4Pt.o: in function `main':
undef.c:(.text+0x9): undefined reference to `helper'
collect2: error: ld returned 1 exit status
```

On macOS the same problem reads `Undefined symbols for architecture arm64: "_helper", referenced from: _main in undef.o`.

| Message | Means | Fix |
|---|---|---|
| `undefined reference to 'helper'` | declared, but no object file defines it | add the `.c` file that defines it to the build, check the spelling, or add the library (`-lm`, `-lpthread`, `-lcurl`) **after** your files |
| `undefined reference to 'sqrt'` | the maths library is not linked (Linux) | add `-lm` at the end of the command |
| `undefined reference to 'main'` | linking a file with no `main`, or a typo like `int mian` | compile library files with `-c`, or fix the name |
| `multiple definition of 'counter'; ... first defined here` | the same global is defined in two `.c` files, usually because a header contains `int counter = 0;` | put `extern int counter;` in the header and the definition in one `.c` file (see [headers and multiple files](/c-reference/headers-and-multiple-files)) |
| `cannot find -lfoo` | the library or its `-dev` package is not installed | install it (`apt install libfoo-dev`, `brew install foo`) or add `-L/path` |

## Run-time crashes

| What you see | Exit code | Usual cause |
|---|---|---|
| `Segmentation fault` | 139 | reading or writing memory you don't own: a `NULL` or uninitialised pointer, an index far out of bounds, a freed pointer, or infinite recursion (stack overflow) |
| `free(): double free detected in tcache 2` then `Aborted` | 134 | freeing the same pointer twice |
| `free(): invalid pointer` | 134 | freeing something `malloc` did not return: a local variable, a string literal, or a pointer moved past the start |
| `*** stack smashing detected ***: terminated` | 134 | writing past the end of a local array; the stack protector caught it at function return |
| `*** buffer overflow detected ***: terminated` | 134 | `_FORTIFY_SOURCE` caught an overflowing `strcpy`, `memcpy` or `sprintf` |
| `Bus error` | 135 | misaligned access on some CPUs, or reading a memory-mapped file that shrank |
| `Floating point exception` | 136 | integer division or modulo by zero (despite the name) |
| `Aborted` after `Assertion 'x' failed.` | 134 | an `assert` you wrote failed; the message names the file and line |
| Wrong results that change between runs or with `-O2` | any | undefined behaviour: uninitialised variables, overflow, out-of-bounds reads (see [undefined behaviour](/c-reference/undefined-behavior)) |

Exit codes above 128 mean "killed by signal (code − 128)": 139 is signal 11 (`SIGSEGV`) and 134 is signal 6 (`SIGABRT`).

## Finding the cause of a crash

1. Rebuild with `-g -fsanitize=address,undefined` and run the same input. ASan usually replaces a vague `Segmentation fault` with the exact line, the kind of error, and where the memory was allocated and freed.
2. If it still crashes without a clear report, run it in `gdb` (`lldb` on macOS) and type `bt` for the backtrace. The first frame in **your** code is where to look.
3. Crashes inside `strlen`, `memcpy`, `printf` or `free` almost always mean you passed them a bad pointer or length.
4. If the bug only shows up in optimised builds, suspect undefined behaviour and run with UBSan.

[Debugging and sanitizers](/c-reference/debugging-and-sanitizers) walks through each tool with real reports.

> [!NOTE]
> Output printed just before a crash can go missing, because `stdout` is buffered when it goes to a pipe or file. Print debug messages to `stderr`, which is unbuffered.
