---
title: "Build your own compiler"
summary: "Write a real compiler, step by step: from a single number to a small language with functions, lists, clear error messages, an optimizer and its own register allocation, for Apple silicon and x86-64."
project: Flint, a small language that becomes machine code
school: Assembly and compilers
order: 91
decks: [assembly]
quiz: compilers-quiz
labs: [python-functions]
tags: [compilers, python, assembly, linux, macos]
---
## How this track works

A compiler is a program that turns a text into another program. In this track you write one. It begins with 40 lines that can compile a single number. Each lesson adds **one idea**, and after each lesson you have a compiler that works.

The language is called **Flint**. It is made for this track, small enough to finish and large enough to be useful:

```flint
fn fib(n: int) -> int {
    if n < 2 { return n; }
    return fib(n - 1) + fib(n - 2);
}

print(fib(32));
```

The compiler itself is written in Python and uses only what comes with it. It doesn't use a library for the hard parts, because the hard parts are what you came for.

Every module has:

- **what you'll build** and **what you'll learn**
- the build, step by step, with real output
- practice tasks with hidden solutions
- everything that changes in the project, file by file, with tests
- a quick-reference table and a self-check

## What you need

- **Python 3.12 or newer**, and the basics of it: functions, lists, dictionaries and classes. Less common parts, such as `match` and data classes, are explained when they appear.
- **A C compiler**, called `cc`. It turns the assembly into a file that runs. [AS0](/tracks/assembly/as00-setup) shows how to install it.
- **A little assembly.** CP4 explains each instruction it uses. If you want to know more about them, the first five modules of [Assembly from the ground up](/tracks/assembly/as00-setup) are the right preparation.

> [!NOTE]
> How this was tested: every stage of the compiler ran on x86-64 Linux with its tests. The ARM64 code ran on ARM64 Linux in an emulator. For macOS, the assembly was built in Apple's object format, and that machine code ran in the same emulator. It has **not** been run on a real Mac. If something differs on yours, use the report link in the footer.

## Why build a compiler

You use one every day, and it stops being magic once you have written one. You'll know why some errors are found before a program runs and others aren't, what an optimizer can and can't do for you, and why a variable doesn't always have a place in memory. The parts are useful by themselves too: reading a text in a fixed form, checking it, and reporting mistakes well is what search boxes, configuration files, detection rules and database queries need.

## The path

| Module | You'll add | You'll learn |
|---|---|---|
| CP0 | a compiler for one number | what a compiler does, and who does the rest |
| CP1 | the lexer | from letters to words, and errors that show the exact place |
| CP2 | the parser | grammar, trees, and why `*` comes before `+` |
| CP3 | the interpreter | running a tree, 64-bit arithmetic, a second opinion for later |
| CP4 | the code generator | from a tree to assembly, for two processors |
| CP5 | variables and the checker | stack slots, types, and finding mistakes before the program runs |
| CP6 | `if` and `while` | jumps, labels, and values that are only worked out if needed |
| CP7 | functions | frames, recursion, and the rules for calls |
| CP8 | text and lists | addresses, memory, and a check that stops buffer overflows |
| CP9 | steps and an optimizer | a form between tree and assembly, known values, dead code |
| CP10 | register allocation | lives, sharing registers, and what happens when they run out |
| CP11 | a fuzzer | testing with invented programs, and shrinking those that fail |
| CP12 | the finished tool | packing it, good messages, and programs in your own language |
