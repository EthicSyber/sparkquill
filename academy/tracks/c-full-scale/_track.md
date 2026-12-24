---
title: "C full scale: from solid to expert"
summary: Four large programs that grow lesson by lesson - a network traffic analyzer, a gateway that never sleeps, a compression library and a TCP stack of your own.
project: Four full-scale programs, each one harder than the last
school: C
order: 41
decks: [c-lang]
quiz: c-full-scale-quiz
labs: [linux-networking, linux-pipes-and-text]
tags: [c, networking, secure-coding]
---
## Who this is for

You can write a C program. You know pointers, structs and `malloc`, and you've built a few tools of one or two files. But when a program gets bigger, it gets away from you: everybody frees everything, one wrong length crashes it somewhere else, and you're never sure that it's right.

This track takes you from there to the hard end of the craft. There are four levels, and each one is **one program that grows for five or six lessons**:

| Level | The program | You arrive able to | You leave able to |
|---|---|---|---|
| 1 Solid | **sparkscope** reads network traffic and says who scans, who calls home and who smuggles data out | write small tools | give a program of a thousand lines a shape, test it, and feed it the worst input there is |
| 2 Running | **torchgate** stands in front of web servers and shares the work between them | structure an application | handle thousands of connections at once, and keep a program healthy for weeks |
| 3 Engine | **ashpack** is a compression library that reads and writes gzip files | run a service | build from a specification, measure, and make it fast without making it wrong |
| 4 Expert | **pyrewire** is a TCP stack: reliable connections out of an unreliable network | build an engine | say exactly what a program promises, and let a machine search for the case that breaks it |

Each level is a program of its own, so you can start with level 2 if level 1 looks too easy.

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [bmpfilter](/tracks/c-foundations/c07-bmpfilter) and [settle](/tracks/c-foundations/c10-settle) in the C track. If you can follow those two, start here. [Ship it](/tracks/c-foundations/c09-ship-it) explains CMake, which every project here uses.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice. In programs of this size, the choices are the hard part
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- every file that's new or changed, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a program that runs and tests that pass. Type the code yourself, and commit after each lesson. When something fails, you can then see what you changed.

The code is C17. It builds without a warning in GCC 14 and Clang 18, and its tests pass under AddressSanitizer and UndefinedBehaviorSanitizer on Linux. Except for the last lesson, which needs Linux, it only uses what a Mac has too, but it hasn't been tried on one.

## Level 1: sparkscope

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F1.1 | open a capture file | reading bytes that may lie, a core without files or printing |
| F1.2 | say who talks to whom in every packet | layers of headers, lengths as claims, tests that build their own packets |
| F1.3 | put packets together into conversations | a hash table nobody can attack, forgetting the oldest in one step |
| F1.4 | find scans, beacons and tunnels | reading names from strangers, rules as data, tests from both sides of a limit |
| F1.5 | watch a network while it happens | pipes, damaged input by the hundred thousand, fuzzing, guarding the program's shape, CI |

You don't need a network to follow along. A small program that comes with the first lesson writes a capture of ten minutes in an office, with three things in it that shouldn't be there.

## Level 2: torchgate

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F2.1 | pass on bytes for thousands of visitors at once | an event loop, sockets that don't wait, backpressure |
| F2.2 | understand requests and refuse the ambiguous ones | strict parsing, request smuggling, a connection as a state machine |
| F2.3 | throw out visitors who are slow on purpose | a heap of deadlines, limits, tests with a clock of their own |
| F2.4 | share the work and get around dead servers | choosing by open work, health checks, when a second try is dangerous |
| F2.5 | stop without cutting anybody off, and say how it's doing | signals, draining, metrics, `epoll` against `poll`, chaos tests |

Everything runs on your own computer. A small web server to put behind the gateway comes with the first lesson.

## Level 3: ashpack

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F3.1 | read and write the simplest gzip files | working from a specification, bits, data in pieces, checksums |
| F3.2 | open every gzip file | Huffman codes, matches, strict checks |
| F3.3 | survive files that were made to do harm | decompression bombs, safe writing, comparing with zlib |
| F3.4 | make files smaller | hash chains, looking ahead, testing a packer |
| F3.5 | make them as small as gzip does | the best codes within a limit, deciding by cost |
| F3.6 | unpack almost three times as fast, and be installed | profiling, tables, shared libraries |

The library needs nothing but C. For the comparison in the tests you also want zlib, which every package manager has.

## Level 4: pyrewire

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F4.1 | write packets, and lose them in the same way each time | numbers in a circle, simulation from a seed |
| F4.2 | open and close connections | state machines, a core that does nothing by itself |
| F4.3 | bring every byte through a bad network | waiting times that learn, pieces that come too early |
| F4.4 | share a narrow line with others | congestion collapse, slow start, fast repair |
| F4.5 | be searched for mistakes by a machine | invariants, trying all orders, cutting a failure down |
| F4.6 | withstand somebody who sends false packets | exact numbers, SYN cookies, fuzzing with a memory |
| F4.7 | talk to Linux and `curl` | a network card made of software, testing against strangers |

The first six lessons need no network at all. The last one needs Linux, and on a Mac, Docker.

> [!PITFALL]
> Network traffic belongs to the people who made it. Only capture on your own computer and network, or where you have permission in writing.

## Related

- [C from the ground up](/tracks/c-foundations/c00-setup) starts from zero, with twelve smaller tools
- [C reference](/c-reference/glossary)
