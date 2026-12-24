---
title: "The C# Guide: zero to hero"
summary: The complete tutorial and reference. Every concept from data types and casting to building a full app, with hints, practice exercises and a small project in every module.
project: 31 small projects → a full Expense Tracker app
school: C# and .NET
order: 1
decks: [csharp]
quiz: csharp-guide-quiz
labs: [csharp-repl-basics, dotnet-cli-workflow, csharp-linq-drills]
tags: [csharp]
---
## How this guide is different

Pocket Quest and Sentinel teach C# by building *one* project. This guide teaches C# **topic by topic**, in depth, so it doubles as the reference you come back to. Every module has:

1. **Explanations that start from why**, then the rules, then the edge cases, with no other programming language assumed.
2. **Helpful hints** in yellow boxes, and **pitfalls** in red: the things the official docs assume you already know.
3. **Practice exercises** with hints and solutions you click to reveal. Try first, then peek.
4. **A small project** that uses everything in the module. Each one is a complete program you can run.
5. **A quick-reference table** at the end, for looking things up later.
6. **Self-check questions** with hidden answers.

## The path

| Part | Modules | You'll be able to… |
|---|---|---|
| 1. Foundations | M1–M8 | write console programs with types, casting, strings, logic, methods and arrays |
| 2. Object-oriented C# | M9–M14 | design programs with classes, records, null safety, inheritance and interfaces |
| 3. Collections and functional C# | M15–M19 | use generics, collections, lambdas, events and LINQ fluently |
| 4. Robust code | M20–M24 | handle errors properly, work with files, JSON, time and async, and write tests |
| 5. Building apps | M25–M31 | build and ship a real app: solution, DI, web API, database, UI, error handling, tests, and coping with services that fail |

M30 brings it all together in a complete **Expense Tracker** app, and M31 adds what such an app needs when a service it depends on is slow, down or wrong.

> [!TIP]
> Type the examples instead of copying them, at least in Part 1. Your fingers learn the syntax faster than your eyes do, and the compiler errors you'll make are part of the lesson.

## Setup for the whole guide

Create one scratch folder with a project per module:

```bash
mkdir csharp-guide && cd csharp-guide
dotnet new console -n M01
cd M01 && dotnet run
```

For each module's project, run `dotnet new console -n <ProjectName>` and put the code in `Program.cs`.
