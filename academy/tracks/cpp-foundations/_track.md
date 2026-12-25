---
title: "C++ from the ground up"
summary: "Learn modern C++ from the first line, with security built into every lesson: each module builds a useful tool, breaks a careless version of it on purpose, and turns the lesson into a habit."
project: 12 tools that hold up against bad input, bad luck and attackers
school: C++
order: 43
decks: [cpp]
quiz: cpp-foundations-quiz
labs: [bash-basics, linux-pipes-and-text]
tags: [cpp, secure-coding]
---
## How this track works

This track teaches C++ **tool by tool**. Every module builds one complete program and introduces the parts of the language that program needs. No programming language is assumed: CX0 starts with installing a compiler.

Security isn't a chapter at the end. In every module you **write the careless version first**, the one most people would write, and watch it fail: a password check that reads only the first word, a bill that pays money back, a passphrase that can be recreated in a second. Then you build the version that holds, and take one or two **habits** along to the next module.

Every module has:

- **What you'll build** and **what you'll learn**
- the build, step by step, with real output
- the careless version and what the tools say about it
- practice tasks with hidden solutions
- the full project with its tests, built without warnings by GCC and Clang and tested with the sanitizers on
- a quick-reference table, the habits so far, and a self-check

## Why learn C++

Browsers, games, databases, trading systems, machine learning libraries and a large part of every operating system are written in C++. It gives you control over memory and speed, together with types that can take care of both for you. It's also where many of the worst security holes come from, so people who can write C++ that holds up, and spot the kind that doesn't, are needed on both sides of security work.

The track uses **C++23** and its current library. Much of what you find in older tutorials, such as `new` and `delete` by hand, is something modern C++ lets you leave behind.

## The path

| Module | Project | You'll learn | What goes wrong first |
|---|---|---|---|
| CX0 | Set up your workshop | a compiler, three safety nets, your first program | a program that prints the right answer by accident |
| CX1 | `passcheck`, a password checker | text, decisions, loops, functions | input with spaces, input that's empty, sizes below zero |
| CX2 | `splitbill`, money without mistakes | number types, `std::optional`, several files, tests | rounding, overflow, half a number |
| CX3 | `wordforge`, passphrases nobody can guess | vectors, references, files, random numbers | a predictable seed, a list that moves |
| CX4 | `probewatch`, who is trying the doors? | structs, maps, `string_view`, sorting | a view of text that is gone, a log that talks to your terminal |
| CX5 | `gatelist`, a list of who may come in | classes, constructors, operators | an object that was never valid |
| CX6 | `safetemp`, files that clean up after themselves | RAII, moving, `unique_ptr`, the rule of zero | leaks, closing twice, a file someone else can swap |
| CX7 | `emberconf`, settings that survive anything | exceptions, `std::expected`, atomic saves | an error halfway through |
| CX8 | `ringlog`, the last thousand events | templates, concepts, iterators, ranges | code that compiles for the wrong type |
| CX9 | `pngpeek`, look inside a picture | `std::span`, byte order, fuzzing | a file that lies about its size |
| CX10 | `hashhunt`, find duplicate files | threads, locks, stopping cleanly | two threads, one variable |
| CX11 | Ship it | CMake, static analysis, hardening, CI, releases | a flaw in a library you didn't write |

CX0 to CX4 are first tools, CX5 to CX8 types you can trust, and CX9 to CX11 take your programs out to strangers. After that, [C++ full scale](/tracks/cpp-full-scale) goes on with large programs that grow lesson by lesson.

## Related

- The [C++ reference](/cpp-reference), to look things up: every topic of this track on a page of its own
- The [C++ Fundamentals](/decks/cpp) quiz, for practice between the modules
- [C from the ground up](/tracks/c-foundations) is a separate track for the older, smaller language. You don't need it for this one
- [Secure C](/c-reference/secure-c) describes the bugs both languages share
