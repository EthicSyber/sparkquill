---
title: "C# full scale: from solid to expert"
summary: Four large programs that grow lesson by lesson - a scanner for vulnerable packages, a service that never loses a message, a web server from bare sockets, and a log that nobody can secretly change.
project: Four full-scale programs, each one harder than the last
school: C# and .NET
order: 7
decks: [csharp]
quiz: csharp-full-scale-quiz
labs: [dotnet-cli-workflow, csharp-linq-drills]
tags: [csharp, secure-coding]
---
## Who this is for

You can write C#. You know classes, records, collections, LINQ and `await`, and you've finished a few programs that fit in a handful of files. But a bigger program is a different thing. Where does each piece go? How do you test the part that talks to the internet? How do you know it's right, and not just quiet?

This track answers that by building. There are four levels, and each one is **one program that grows for five or six lessons**:

| Level | The program | You arrive able to | You leave able to |
|---|---|---|---|
| 1 Solid | **flarelock** finds the packages in your projects that have known security holes, and tells you how to get rid of them | write small programs | give a program of a thousand lines a shape, test it, and change it without fear |
| 2 Running | **sparkrelay** passes messages on to other systems, for weeks, even when they're slow or down | structure an application | handle a thousand things at once, and keep a service healthy |
| 3 Engine | **hearthserve** is a web server, built from bare sockets | run a service | build what others import: from a specification, fast, and measured |
| 4 Expert | **emberproof** is a log that can prove nobody changed it, not even its owner | build an engine | say exactly what a program promises, and let a machine search for the case that breaks it |

Level 1 is written, and the others follow in later releases.

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [testing](/tracks/csharp-guide/m24-testing) and [solutions and packages](/tracks/csharp-guide/m25-solutions-and-packages) in the C# Guide. If you can follow those two, start here.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice. In programs of this size, the choices are the hard part
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- every file that's new or changed, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a program that runs and tests that pass. Type the code yourself, and commit after each lesson. When something fails, you can then see what you changed.

The code is for .NET 11 and C# 15. It was built and tested on Linux.

## Level 1: flarelock

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F1.1 | put versions in order and tell which ones a range covers | value types with correct equality, a compiler that guards your design, testing against a judge |
| F1.2 | read lock files and say why a package is there | walking a graph, C# 15 unions for results, reading JSON you didn't write |
| F1.3 | check your projects against every known hole | HTTP, a cache on disk that survives everything, tests without a network |
| F1.4 | tell you what's new since last time | SQLite, transactions, migrations, two programs at once |
| F1.5 | print the repair, write a report and be installed | choosing upgrades, SARIF, tools, CI, bugs that only happen in some countries |

flarelock works on real data: your own projects, and the live list of advisories on nuget.org. You don't need an account for it.

## Related

- [The C# Guide](/tracks/csharp-guide) starts from zero
- [Small C# tools](/tracks/csharp-tools) are six programs of one lesson each
- [C# and .NET reference](/reference/glossary)
