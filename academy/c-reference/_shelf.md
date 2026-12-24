---
title: C reference
summary: Terms, syntax, pointers and memory, the standard library, build tools, debugging and writing C that is safe, with how-to pages and a guide to warnings and crashes.
order: 5
tags: [c]
---
Five ways in:

- **Start here**: the [glossary](/c-reference/glossary), a one-page [syntax cheat sheet](/c-reference/syntax-cheat-sheet), and [standards and compilers](/c-reference/standards-and-compilers). If you already know C#, Python or Rust, an optional [side-by-side comparison](/c-reference/coming-from-other-languages) maps what carries over.
- **Language** pages go deep on one topic each. [Pointers](/c-reference/pointers) and [dynamic memory](/c-reference/dynamic-memory) are the heart of C.
- **Standard library** covers `stdio.h`, `string.h`, `stdlib.h`, errors, time and maths, and the POSIX calls most tools need.
- **Tools and safety** covers compiler flags, Make and CMake, debuggers, sanitizers, and [secure C](/c-reference/secure-c): the bugs attackers look for.
- **How to** pages solve one job from start to finish, and [warnings and crashes](/c-reference/warnings-and-crashes) decodes what goes wrong.

Examples target **C17**, the version every current compiler supports; pages say when something needs **C23**. Every example on this shelf compiles with GCC and `-Wall -Wextra`. To build real tools step by step, follow the [C from the ground up](/tracks/c-foundations) track, and then [C full scale](/tracks/c-full-scale) for large programs.
