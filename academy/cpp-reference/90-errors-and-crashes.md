---
title: Errors and crashes
group: Troubleshooting
summary: What the messages of the compiler, the linker, the library and the system mean, the usual cause, and what to do.
---
Always fix the **first** error, and compile again. Many of the others come from it.

## The compiler

| Message | Usual cause |
|---|---|
| `expected ';' before ...` | a missing `;` on the line **above**, or after the `}` of a class |
| `'x' was not declared in this scope` | a typing mistake, a missing `#include`, a missing `std::` |
| `'print' is not a member of 'std'` | `-std=c++23` is missing, or the library is too old |
| `no matching function for call to` | wrong number or type of arguments; the lines below list what was tried |
| `passing 'const X' as 'this' argument discards qualifiers` | a function that should be `const` isn't |
| `use of deleted function` | you're copying something that can't be copied, such as a `unique_ptr`: use `std::move`, or pass a reference |
| `constraints not satisfied` | the type doesn't meet the demand of a template |
| `invalid use of incomplete type` | the type was only announced: include its header |
| `narrowing conversion` | braces refuse a value that may not fit |
| `call to consteval function ... is not a constant expression` | often a format that doesn't fit its values: `println("{:d}", "text")` |

## Warnings that are really errors

| Warning | Why it matters |
|---|---|
| `-Wreturn-type`, control reaches end of non-void function | undefined behavior, and a likely crash |
| `-Wsign-compare` | -1 becomes a huge number |
| `-Wmaybe-uninitialized` | reads whatever was in memory |
| `-Wdangling-reference`, `-Wreturn-stack-address` | the object is gone before you use it |
| `-Wconversion` | something may be cut off |
| `-Wshadow` | two variables with one name; you may be changing the wrong one |

## The linker

| Message | Usual cause |
|---|---|
| `undefined reference to 'f()'`, `Undefined symbols` | a `.cpp` file or a library is missing in the command, or the declaration and definition don't match exactly |
| `multiple definition of 'f()'` | a function with its body in a header: add `inline`, or move it to a `.cpp` file |
| `undefined reference to 'vtable for X'` | a virtual function that was declared but never written |
| `undefined reference to 'main'` | no `main`, or you wanted `-c` |
| `undefined reference to 'std::...'` with Clang | parts built with two different libraries: use `-stdlib=libc++` everywhere or nowhere |

## While it runs

| You see | It means |
|---|---|
| `Assertion '__n < this->size()' failed` | an index outside of a container; the library check stopped it |
| `terminate called after throwing an instance of 'std::out_of_range'` | nobody caught the exception; its `what()` stands below |
| `terminate called without an active exception` | a `std::thread` ended without `join` |
| `std::bad_alloc` | no memory, or a size that wrapped around to a huge number |
| `std::length_error` | the same, found earlier: a `vector` or `string` was asked for an impossible size |
| `std::bad_optional_access` | `value()` on an empty optional |
| `Segmentation fault` (139) | memory that isn't yours: build with ASan and run it again |
| `Aborted` (134) | a check, `assert` or an uncaught exception ended it |
| `Illegal instruction`, `Trace/BPT trap` | a check of Clang's library, or a function without a `return` |
| `Killed` (137) | out of memory, and the system ended it |
| `stack-overflow` | a function that calls itself forever, or a huge local array |
| `free(): invalid pointer`, `double free` | two owners |

The number is what `echo $?` shows after the program. Above 128, it's 128 plus the number of the signal.

## It works here, but not there

1. Build with the sanitizers **here**. The bug is most likely undefined behavior that happens to go well on your computer.
2. Compare the compilers and their flags: `c++ --version`.
3. Look for variables without a value, and for the order in which arguments are worked out.
4. Look for `long`, for line endings, and for the language settings of the computer.

## It fails only sometimes

Two threads, a variable without a value, the clock, random numbers, or the order in an `unordered_map`. Run the test a hundred times with ThreadSanitizer. If random numbers are involved, print the seed, so that you can repeat the run.

## Next step

[Debugging and sanitizers](/cpp-reference/debugging-and-sanitizers) shows how to find the line. [Undefined behavior](/cpp-reference/undefined-behavior) explains why the program can do such strange things.
