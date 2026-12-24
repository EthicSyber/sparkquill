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

This track takes you from there to the hard end of the craft. There are four levels, and each one is **one program that grows for five or six lessons**:

| Level | The program | You arrive able to | You leave able to |
|---|---|---|---|
| 1 Solid | **flintcheck** checks the configurations of a whole network against your rules, and remembers every change | write scripts and small tools | give a program of a thousand lines a shape, test it, and change it without fear |
| 2 Running | **beaconwatch** watches services day and night, and shows them live | structure an application | handle a thousand things at once, and keep a program healthy for weeks |
| 3 Engine | **coaldb** is an SQL database with its own files | run a service | build what others import: file formats, a query language, crash safety, speed |
| 4 Expert | **hearthring** keeps one truth on five machines while some of them fail | build an engine | say exactly what a program promises, and let a machine search for the case that breaks it |

Levels 1 and 2 are written, and the others follow in the next releases.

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

## Related

- [Python projects](/tracks/python-projects) starts from zero, with thirteen smaller tools
- [Python reference](/python-reference/glossary)
