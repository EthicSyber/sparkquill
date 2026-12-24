---
title: "Assembly from the ground up"
summary: "Learn what a processor really does, one instruction at a time: registers, loops, memory, the stack, system calls and compiler output, on an Apple silicon Mac, on ARM64 Linux and on x86-64."
project: small, tested tools in ARM64 and x86-64 assembly
school: Assembly and compilers
order: 90
decks: [assembly]
quiz: assembly-quiz
labs: [bash-basics]
tags: [assembly, linux, macos]
---
## How this track works

You learn assembly by writing **small functions that do one job**, and checking each one with a test. Every module explains an idea, shows it in the debugger, and ends with a project that works.

Every module has:

- **what you'll build** and **what you'll learn**
- the build, step by step, with real output
- practice tasks with hidden solutions
- the full project, with tests
- a quick-reference table and a self-check

No programming language is assumed. From AS1 on, a short C file calls your functions and prints the results. It is always given in full, and you never have to write C.

## Two processors, one track

| Your computer | Its processor | Say |
|---|---|---|
| a Mac with an M1 or later | ARM64 | Apple silicon |
| a Raspberry Pi, or an ARM cloud server | ARM64 | aarch64 |
| most Windows and Linux PCs, older Macs | x86-64 | Intel or AMD |

The main text uses **ARM64**, which has the cleaner design. Every function is also given for **x86-64** in a fold-out box, and both versions pass the same tests. Pick the one your computer has. When you know one of them, reading the other is a good exercise.

> [!NOTE]
> How this was tested: every program ran on x86-64 Linux, and on ARM64 Linux in an emulator. For macOS, the code was assembled with Apple's object format as the target, and that machine code ran in the same emulator with the Linux C library. It has **not** been run on a real Mac. If something differs on yours, use the report link in the footer.

## Why learn assembly

Every program you run ends up as these instructions. Knowing them makes the rest of computing less mysterious: why some code is fast, what a crash report says, what a compiler did with your code, and what a debugger shows when there is no source. In security, it is the language of malware analysis, crash triage and memory-safety bugs.

## The path

| Module | Project | You'll learn |
|---|---|---|
| AS0 | Your first instructions | the tools, a program in two instructions, calling the C library, the debugger |
| AS1 | `clock`, seconds to hours | registers, arithmetic, division and remainders, functions and their inputs |
| AS2 | `numbers`, answers by looping | comparing, jumping, loops, signed and unsigned |
| AS3 | `bytes`, work on text and lists | loading, storing, addresses, sizes, byte order, lookup tables |
| AS4 | `sorter`, a list in any order | the stack, saved registers, recursion, callbacks, `printf` on a Mac |
| AS5 | `shout`, a whole command-line tool | system calls, `read` and `write`, buffers, errors, a program without a library |
| AS6 | `detective`, four unknown functions | what a compiler writes, its tricks, a method for reading machine code |
| AS7 | `crc`, the checksum in ZIP and PNG files | masks and shifts, lookup tables, measuring speed |
| AS8 | `mandel`, a picture from arithmetic | floating point, rounding, NaN, a square root step by step |
| AS9 | `lanes`, sixteen bytes at a time | SIMD, masks instead of branches, leftovers, honest measurements |
| AS10 | `rescue`, four broken functions | reading a crash, buffer overflows, and the protections against them |
| AS11 | `tally`, a finished tool | structures, command-line arguments, testing against a program you trust |

All twelve modules are written. The same school continues with a compiler, the program that writes assembly for you.
