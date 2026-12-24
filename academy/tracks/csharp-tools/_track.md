---
title: "Small C# tools"
summary: "Six programs you'll really use: find duplicate files, stop passwords before they reach Git, check a website's links, keep a password vault, and build a tiny spreadsheet and a chat server."
project: Six command-line tools, each finished in one lesson, with tests
school: C# and .NET
order: 6
decks: [csharp]
quiz: csharp-tools-quiz
labs: [csharp-repl-basics, dotnet-cli-workflow]
tags: [csharp]
---
## Small, but not toys

A small tool is the best place to learn one idea well. It fits in your head, it's finished in an evening, and you can use it the next day.

Each of these six is short, between 140 and 400 lines without the tests. And each one is built the way a tool should be when somebody relies on it: it says what's wrong in plain words, it can be stopped, it doesn't lose data, and it has tests.

## The six tools

| Lesson | The tool | You'll learn |
|---|---|---|
| T1 | `dupes` finds files you have twice | hashing, sieves from cheap to expensive, `Parallel.ForEachAsync`, Ctrl+C |
| T2 | `leakcheck` stops a commit that contains a password | generated regexes, entropy, running another program, Git hooks |
| T3 | `linkcheck` finds the broken links on a website | `HttpClient`, channels and workers, polite retries, a fake web for tests |
| T4 | `vault` keeps your passwords in an encrypted file | AES-GCM, keys from passwords, saving without losing anything |
| T5 | `cells` is a spreadsheet in the terminal | parsers, C# 15 unions, working out only what changed |
| T6 | `chat` lets several people talk at once | TCP, lines from a stream of bytes, queues for slow readers |

They don't build on each other, so **take them in any order**. T1 is the shortest. T5 and T6 are the longest.

## How a lesson goes

1. **Why**: the problem.
2. **First, the obvious way**: the version most people would write first, and what goes wrong with it, measured.
3. **Pseudocode**: the plan in plain words. Try it from there before you read on.
4. **Walkthrough**: the whole tool, file by file, and its tests.
5. **How it works**, a **challenge** with a solution, a **self-check** and a **checkpoint**.

**Before you start:** be comfortable with C# classes, records, collections, LINQ and `async`/`await`. The C# Guide up to M24 gets you there. You need the .NET 11 SDK, and Git for T2.

## Use your tools anywhere

A finished tool can go in a folder of its own:

```console
$ dotnet publish Dupes -o ~/tools
```

Add `~/tools` to your `PATH` once, and `dupes`, `leakcheck` and the rest work from every folder.

## Related

- [Cinderdeep](/tracks/cinderdeep) is one bigger project that grows for eleven lessons.
- [Sentinel](/tracks/sentinel) grows a security tool that reads log files.
- [C# full scale](/tracks/csharp-full-scale) is the next step: large programs that grow over several lessons.
