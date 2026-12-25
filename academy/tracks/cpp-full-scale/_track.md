---
title: "C++ full scale: from solid to expert"
summary: Large programs in modern C++ that grow lesson by lesson and have to survive what strangers feed them, starting with a scanner that searches files with rules, like YARA, a decoy server that writes down what attackers try, a WebAssembly runtime that keeps foreign programs in their box, and a tool that runs threads in every order that matters.
project: Four full-scale programs, each one harder than the last
school: C++
order: 44
decks: [cpp]
quiz: cpp-full-scale-quiz
tags: [cpp, secure-coding]
---
## Who this is for

You can write C++. You know classes, RAII, smart pointers, the containers and a bit of threads, and you've finished programs of a few files. But when a program grows, new questions come up. Where does each piece go? Who owns what? How do you change the heart of it and know that it still works?

This track answers that by building. There are four levels, and each one is **one program that grows for five or six lessons**:

| Level | The program | You arrive able to | You leave able to |
|---|---|---|---|
| 1 Solid | **cindersift** searches files with rules, in a part of YARA's language | write small tools | give a program of a thousand lines a shape, write a parser that strangers can't break, and make it fast without making it wrong |
| 2 Running | **emberlure** is a decoy: a server that looks weak, and writes down what attackers do | structure an application | hold thousands of conversations in one thread, with coroutines, and keep a service healthy for weeks |
| 3 Engine | **cinderbox** is a runtime for WebAssembly: it runs programs you don't trust | run a service | build from a specification, and keep foreign code inside its box |
| 4 Expert | **emberbraid** runs a program with threads in every order that matters, and shows the one that breaks it | build an engine | say exactly what a program promises, and let a machine search for the case that breaks it |

Each level is a program of its own, so you can start with level 2 if level 1 looks too easy.

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [pngpeek](/tracks/cpp-foundations/cx09-pngpeek) and [hashhunt](/tracks/cpp-foundations/cx10-hashhunt) in the first C++ track. If you can follow those two, start here. [Ship it](/tracks/cpp-foundations/cx11-ship-it) explains CMake, which every project here uses.

## Secure from the first line

Security isn't a chapter at the end. Every program here deals with files, rules or people that you can't trust. In every lesson you run the obvious version, watch it fail for real, and build the one that holds. Sanitizers, comparisons with a simple program, and a fuzzer then try to prove you wrong.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice. In programs of this size, the choices are the hard part
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- every file that's new or changed, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a program that runs and tests that pass. Type the code yourself, and commit after each lesson. When something fails, you can then see what you changed.

The code is C++23. It builds without a warning in GCC 14 and in Clang 18 with libc++, and its tests pass under AddressSanitizer and UndefinedBehaviorSanitizer on Linux, and under ThreadSanitizer where there are threads. It only uses what a Mac has too, but it hasn't been tried on one. On Windows, use WSL.

## Level 1: cindersift

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F1.1 | find a thousand words as quickly as one | the shape of a program, Aho-Corasick, testing against a simple program |
| F1.2 | read a language for rules, and say in which line the mistake is | lexer and parser, `std::variant`, `std::expected`, limits for nesting |
| F1.3 | decide which rules fit a file | patterns with holes, `std::visit`, overflow that nobody notices |
| F1.4 | scan whole folders with many threads | sharing work without a lock, files that change, reports that can't be forged |
| F1.5 | do all that several times faster | tables and caches, the worst case, fuzzing, comparing with the real YARA, CI |

All samples are harmless. A small script that comes with the first lesson makes them.

## Level 2: emberlure

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F2.1 | talk to thousands of visitors in one thread | coroutines from the inside, a loop, a network that only exists in the tests |
| F2.2 | throw out whoever stays too long | time limits, places that give themselves back, parameters that outlive their caller |
| F2.3 | let attackers into a computer made of texts | a fake that can't become real, telnet, state machines |
| F2.4 | run for weeks, and stop without losing a line | signals, full disks, a service with nothing to steal |
| F2.5 | survive weeks of bad visitors in a second | invariants, simulation from a seed, fuzzing a server |

Everything runs on your own computer. The visitors come from a small script.

> [!PITFALL]
> A decoy that others can reach attracts people who mean harm. Only put one into a network that's yours, or where you have permission in writing.

## Level 3: cinderbox

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F3.1 | read a WebAssembly file, and say what's in it | building from a specification, LEB128, files of seven bytes that ask for gigabytes |
| F3.2 | prove that a program is harmless without running it | validation with types, unreachable code, a type that proves a check |
| F3.3 | run it | an interpreter without recursion, arithmetic without undefined behavior, 18,644 official tests |
| F3.4 | let strangers work, and stop the bad ones | imports, fuel, confused deputies, C++ compiled for WebAssembly |
| F3.5 | do it ten times faster | slots in place of a stack, measuring each trick, random programs as judges |
| F3.6 | stand up to the engine of a browser | comparing, NaN, fuzzing, an installable library |

You also need `wabt`, Clang with `wasm-ld`, Python and Node. The lessons say when, and where to get them.

## Level 4: emberbraid

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F4.1 | run two threads in every order, and show the bad one | fibers, a scheduler of your own, going through a tree of decisions |
| F4.2 | say who waits for whom | deadlocks, lost wake-ups, loops that wait politely |
| F4.3 | do the same with a small part of the runs | vector clocks, leaving out orders that repeat others, a simple judge for a clever search |
| F4.4 | show values that are out of date | relaxed, acquire, release and `seq_cst`, data races, comparing with a formal model |
| F4.5 | judge a stack that has no lock | linearizability, the ABA problem, testing the real code |
| F4.6 | search programs that are too large for all orders | a queue without a lock, honest promises, random search, a library |

Everything runs on one computer with Linux or macOS. For one step you can install herd7, but you don't have to.

## Related

- [C++ from the ground up](/tracks/cpp-foundations) starts from zero, with security in every lesson
- The [C++ reference](/cpp-reference), to look things up
