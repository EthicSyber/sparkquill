---
title: "Python full scale: from solid to expert"
summary: Four large programs that grow lesson by lesson - a network auditor, a service that never sleeps, a database and a cluster that survives failing machines.
project: Four full-scale programs, each one harder than the last
school: Python
order: 21
decks: [python]
quiz: python-full-scale-quiz
labs: [python-functions, python-data-drills, python-security-toolkit]
tags: [python, networking]
---
## Who this is for

You can write a Python script. You know functions, dictionaries, classes and exceptions, and you've made a few tools that fit in one file. But when a program gets bigger, it gets away from you: a change in one place breaks another, nothing is tested, and you're never sure that it works.

This track takes you from there to the hard end of the craft. There are four levels, and each one is **one program that grows for five to seven lessons**:

| Level | The program | You arrive able to | You leave able to |
|---|---|---|---|
| 1 Solid | **flintcheck** checks the configurations of a whole network against your rules, and remembers every change | write scripts and small tools | give a program of a thousand lines a shape, test it, and change it without fear |
| 2 Running | **beaconwatch** watches services day and night, and shows them live | structure an application | handle a thousand things at once, and keep a program healthy for weeks |
| 3 Engine | **coaldb** is an SQL database with its own files | run a service | build what others import: file formats, a query language, crash safety, speed |
| 4 Expert | **hearthring** keeps one truth on five machines while some of them fail | build an engine | say exactly what a program promises, and let a machine search for the case that breaks it |

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [the expense tracker](/tracks/python-projects/p05-expense-tracker) and [shipping a package](/tracks/python-projects/p09-ship-it) in the Python projects track. If you can follow those two, start here.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice. In programs of this size, the choices are the hard part
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- every file that's new, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a program that runs and tests that pass. Type the code yourself, and commit after each lesson. When something fails, you can then see what you changed.

The code is tested on Python 3.12, 3.13 and 3.14.

## Level 1: flintcheck

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F1.1 | read a router's configuration as a tree | parsing with a stack, a core without files or printing, refusing half a file |
| F1.2 | find what's wrong, by your own policy | a registry of rules, checked settings, exceptions that run out |
| F1.3 | remember every version and say what changed | comparing trees, SQLite transactions, migrations, hiding secrets |
| F1.4 | fetch from the whole network over SSH | threads, timeouts, retries, `Protocol`, failures as values |
| F1.5 | run every night without you | reports, approved output, a test for the architecture, CI |

You don't need a network to follow along. Three configurations are part of the first lesson, and in F1.4 you'll run small SSH servers on your own computer.

## Level 2: beaconwatch

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F2.1 | ask 5,000 services how they are | asyncio, task groups, timeouts, limits, what one blocking line does |
| F2.2 | keep a steady beat, and raise the alarm only when it's real | schedules that don't drift, state machines, an event loop with its own clock |
| F2.3 | survive `kill -9`, and deliver every message | a database next to a loop, back pressure, the outbox, compacting old data |
| F2.4 | show everything live on a web page | server-sent events, slow readers, protecting a local page |
| F2.5 | run for weeks | clean stops, reloading, failing loudly, watchdogs, finding leaks |

Level 2 uses one package, `aiohttp`. Its program is made for Linux and macOS, since Windows has no `SIGHUP`. On Windows, use WSL.

## Level 3: coaldb

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F3.1 | keep 100,000 rows in a file, and notice damage | pages, encodings, keys that sort like their values, model tests |
| F3.2 | find any row with three page reads | the B+tree: searching, splitting, freeing, checking its rules |
| F3.3 | survive a power cut at any moment | the write-ahead log, `fsync`, a simulated disk that fails |
| F3.4 | understand SQL | tokens, trees, the Pratt parser, errors that point at the mistake |
| F3.5 | answer queries | compiling expressions, NULL, a chain of generators, savepoints |
| F3.6 | choose a fast way by itself | indexes, three kinds of join, a planner, `explain` |
| F3.7 | prove that it's right, and run faster | random SQL against SQLite, planted bugs, shrinking, profiling |

Level 3 uses only the standard library. It runs on Linux and macOS, since Windows has no `fcntl`. On Windows, use WSL. If SQL is new to you, do a few lessons of [SQL foundations](/tracks/sql-foundations) before F3.5.

## Level 4: hearthring

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F4.1 | live in a simulated network, and lose data in it | servers without a clock, time that jumps, worlds that repeat, split brain |
| F4.2 | judge whether its answers were possible | linearizability, searching with memory, shrinking a failure |
| F4.3 | choose one leader, and never two | majorities, terms, votes, random patience |
| F4.4 | store data on five servers that agree | the replicated log, safe commits, repeated commands, honest reads |
| F4.5 | remember its promises after any crash | append-only files, atomic replacement, snapshots |
| F4.6 | run for real, while its processes are killed | batching, a handshake with a secret key, chaos, swarm testing |

Level 4 uses only the standard library, too. The simulation runs everywhere. For the real servers in F4.6, take Linux, macOS or WSL.

## Related

- [Python projects](/tracks/python-projects) starts from zero, with thirteen smaller tools
- [Python reference](/python-reference/glossary)
