---
title: "C++ full scale: from solid to expert"
summary: Large programs in modern C++ that grow lesson by lesson and have to survive what strangers feed them, starting with a scanner that searches files with rules, like YARA.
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
| 2 Running | a decoy server that attackers mistake for a real one, and that writes down what they do | structure an application | keep hundreds of conversations going at once, with coroutines, for weeks |
| 3 Engine | a runtime for WebAssembly, which runs programs you don't trust | run a service | build from a specification, and keep foreign code inside its box |
| 4 Expert | a tool that runs a program with threads in every possible order | build an engine | say exactly what a program promises, and let a machine search for the case that breaks it |

**Level 1 is written.** The other three follow, in this order.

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

The code is C++23. It builds without a warning in GCC 14 and in Clang 18 with libc++, and its tests pass under AddressSanitizer, UndefinedBehaviorSanitizer and ThreadSanitizer on Linux. It only uses what a Mac has too, but it hasn't been tried on one. On Windows, use WSL.

## Level 1: cindersift

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F1.1 | find a thousand words as quickly as one | the shape of a program, Aho-Corasick, testing against a simple program |
| F1.2 | read a language for rules, and say in which line the mistake is | lexer and parser, `std::variant`, `std::expected`, limits for nesting |
| F1.3 | decide which rules fit a file | patterns with holes, `std::visit`, overflow that nobody notices |
| F1.4 | scan whole folders with many threads | sharing work without a lock, files that change, reports that can't be forged |
| F1.5 | do all that several times faster | tables and caches, the worst case, fuzzing, comparing with the real YARA, CI |

All samples are harmless. A small script that comes with the first lesson makes them.

## Related

- [C++ from the ground up](/tracks/cpp-foundations) starts from zero, with security in every lesson
- The [C++ reference](/cpp-reference), to look things up
