---
title: "C from the ground up"
summary: Learn C the way systems programmers and security researchers use it, by building real tools - a hex viewer, a word counter with its own hash table, a string library, and an SSH log analyzer - with pointers, memory and sanitizers explained along the way.
project: 10 tools → your own C toolbox and a reusable library
school: C
order: 40
decks: [c-lang]
labs: [bash-basics, linux-pipes-and-text]
---
## How this track works

This track teaches C **tool by tool**. Every module builds one complete program and introduces the parts of C that program needs. When a module uses something new, it links to the [C reference](/c-reference/glossary) so you can read the details there and come back.

Every module has:

- **What you'll build** and **what you'll learn**
- the build, step by step, with hints and pitfalls
- practice tasks with hidden solutions
- the full project solution, built with `-Wall -Wextra` without warnings, with tests that run under AddressSanitizer and UndefinedBehaviorSanitizer
- stretch goals, a quick-reference table and a self-check

> [!TIP]
> Coming from C#, Python or Rust? Read [C for C#, Python and Rust developers](/c-reference/coming-from-other-languages) first. The two ideas to get early are [pointers](/c-reference/pointers) and [who frees what](/c-reference/dynamic-memory); every module practises both.

## Why learn C

C is the language of operating systems, network devices, embedded firmware, and the C library every other language calls into. For security work it is essential: most memory-corruption vulnerabilities, exploit write-ups and CTF binaries are C. Writing C yourself, with the [secure C](/c-reference/secure-c) habits this track uses from the start, is the fastest way to recognise those bugs.

## The path

| Module | Project | You'll learn |
|---|---|---|
| C0 | Set up your workshop | a compiler, warnings, sanitizers, a debugger, VS Code with clangd |
| C1 | `hexview`, a hex viewer | bytes, `unsigned char`, `printf` formats, files in binary mode, arguments, exit codes |
| C2 | `wordfreq`, a word counter | `malloc` and `free`, structs and pointers, your own hash table, `qsort` |
| C3 | `strbuf`, a string library | headers and opaque APIs, `realloc` growth, `va_list`, a Makefile, unit tests, Valgrind |
| C4 | `logwatch`, an SSH attack spotter | parsing untrusted text safely, `getline`, `getopt`, `inet_pton`, dynamic arrays |
| C5 | `minish`, a tiny shell | `fork`, `execvp`, `waitpid`, pipes, redirection, signals |
| C6 | `portcheck`, a TCP port checker | sockets, `getaddrinfo`, non-blocking connects with timeouts, `poll` |
| C7 | `bmpfilter`, an image filter | binary file formats, endianness, structs versus byte parsing, fuzzing a parser |
| C8 | An arena allocator | alignment, memory layout, writing an allocator, benchmarking |
| C9 | Ship it | CMake, CI on Linux and macOS, hardening flags, fuzzing in CI, releases |

All ten modules are written, from setup to a tested, hardened, released toolbox.

## Related

- [C reference](/c-reference/glossary): terms, syntax, the standard library, tools and secure C
- [C and Rust](/c-reference/c-and-rust): how the two languages work together, and how Rust's rules map to C bugs
- The **C** quiz deck and the shell labs, linked on each module
