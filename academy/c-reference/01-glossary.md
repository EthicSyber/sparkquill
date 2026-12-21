---
title: C glossary
group: Start here
summary: The words you'll meet in C, A to Z, in one plain sentence each, with links to the pages that go deeper.
---
Use your browser's find (Ctrl+F or ⌘F) to jump to a word.

## A–D

| Term | Meaning |
|---|---|
| **address** | Where a value lives in memory. `&x` gives the address of `x`. |
| **array** | A fixed number of values of one type side by side in memory: `int a[10];`. See [arrays and strings](/c-reference/arrays-and-strings). |
| **array decay** | In most expressions an array turns into a pointer to its first element, losing its length. |
| **ASan** | AddressSanitizer: a compiler option (`-fsanitize=address`) that catches memory errors as they happen. See [sanitizers](/c-reference/debugging-and-sanitizers). |
| **buffer overflow** | Writing past the end of an array: the classic C security bug. See [secure C](/c-reference/secure-c). |
| **calloc** | Allocates zeroed memory for `n` items: `calloc(n, sizeof *p)`. |
| **cast** | Converting a value to another type explicitly: `(double)total / count`. |
| **compiler** | The program that turns `.c` files into object files and executables: GCC, Clang, MSVC. |
| **const** | "Read only through this name": `const char *msg`. |
| **declaration / definition** | A declaration says a name exists (`int add(int, int);`); a definition creates it (with a body or storage). |
| **dangling pointer** | A pointer to memory that has been freed or has gone out of scope. Using it is undefined behaviour. |
| **dereference** | Follow a pointer to the value it points at: `*p`. |

## E–L

| Term | Meaning |
|---|---|
| **enum** | Named integer constants: `enum color { RED, GREEN };`. |
| **errno** | A global set by many library functions when they fail; read it right after the failure. See [errors](/c-reference/errors-and-errno). |
| **extern** | Declares a variable or function defined in another file. |
| **file scope** | Names declared outside any function: visible from there to the end of the file. |
| **FILE \*** | A handle to an open stream (file, stdin, stdout) from `stdio.h`. |
| **free** | Gives memory from `malloc`, `calloc` or `realloc` back. Every allocation needs exactly one `free`. |
| **function prototype** | A declaration with parameter types, usually in a header: `size_t strlen(const char *s);`. |
| **header file** | A `.h` file of declarations shared between `.c` files with `#include`. See [headers](/c-reference/headers-and-multiple-files). |
| **heap** | Memory you allocate and free yourself, at run time. |
| **implementation-defined** | Behaviour the standard leaves to each compiler, which must document it (the size of `int`, for example). |
| **include guard** | `#ifndef X_H / #define X_H / … / #endif` so a header is only processed once. |
| **linker** | Joins object files and libraries into an executable, matching names to definitions. |
| **lvalue** | An expression that names a storage location (it can appear on the left of `=`). |

## M–R

| Term | Meaning |
|---|---|
| **macro** | A `#define` name the preprocessor replaces with text before compiling. See [the preprocessor](/c-reference/preprocessor). |
| **make** | A build tool that rebuilds only what changed, driven by a `Makefile`. See [build tools](/c-reference/build-tools). |
| **malloc** | Allocates `n` bytes on the heap and returns a pointer, or `NULL` on failure. See [dynamic memory](/c-reference/dynamic-memory). |
| **memory leak** | Allocated memory that is never freed. |
| **NULL** | A pointer that points at nothing. C23 adds `nullptr`. |
| **null terminator** | The `'\0'` byte that ends every C string. |
| **object file** | Compiled machine code for one `.c` file (`.o` / `.obj`), not yet linked. |
| **pointer** | A variable that holds an address: `int *p = &x;`. See [pointers](/c-reference/pointers). |
| **pointer arithmetic** | `p + 1` moves by one *element* (`sizeof *p` bytes), not one byte. |
| **POSIX** | The Unix standard: `unistd.h`, `fork`, `open`, `opendir`. Available on Linux and macOS, not natively on Windows. |
| **preprocessor** | The step before compiling that handles `#include`, `#define` and `#if`. |
| **realloc** | Resizes an allocation, possibly moving it. |
| **restrict** | A promise that a pointer is the only way the function reaches that memory, letting the compiler optimise. |

## S–Z

| Term | Meaning |
|---|---|
| **scope** | Where a name can be used: block, function, file. |
| **segfault** | "Segmentation fault": the OS stopped the program for touching memory it doesn't own. |
| **signed / unsigned** | Whether an integer type can be negative. Mixing them in comparisons is a classic bug. |
| **size_t** | The unsigned type for sizes and counts; what `sizeof` and `strlen` return. |
| **sizeof** | The size in bytes of a type or object, worked out at compile time. |
| **stack** | Memory for local variables, freed automatically when the function returns. |
| **standard library** | The headers every C implementation provides: `stdio.h`, `stdlib.h`, `string.h`… See [the tour](/c-reference/stdlib-tour). |
| **static** | At file scope: private to the file. Inside a function: keeps its value between calls. |
| **string** | An array of `char` ending with `'\0'`. C has no string type. |
| **struct** | A type grouping named fields. See [structs](/c-reference/structs-unions-and-enums). |
| **translation unit** | One `.c` file after the preprocessor has pasted in its headers: what the compiler actually compiles. |
| **typedef** | A new name for a type: `typedef struct point Point;`. |
| **undefined behaviour (UB)** | Code the standard gives no meaning to: anything may happen, including "seems to work". See [undefined behaviour](/c-reference/undefined-behavior). |
| **union** | A type whose members share the same memory. |
| **use after free** | Using memory after `free`. A common security hole. |
| **Valgrind** | A tool that runs a program and reports leaks and invalid memory use. |
| **void \*** | A pointer to "something": converts to and from any object pointer type. |
| **volatile** | Tells the compiler a value may change behind its back (hardware registers, signal handlers). |
