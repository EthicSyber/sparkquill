---
title: "Java full scale: from solid to expert"
summary: Large programs that grow lesson by lesson and have to survive people who want to break them, starting with a scanner that tells you what a library can do to your computer.
project: Four full-scale programs, each one harder than the last
school: Java
order: 46
decks: [java]
quiz: java-full-scale-quiz
tags: [java, secure-coding]
---
## Who this is for

You can write Java. You know classes, records, collections, exceptions, streams and tests, and you've finished programs of a few files. But a bigger program is a different thing. Where does each piece go? How do you test the part that reads hostile files? How do you know that it's right, and not just quiet?

This track answers that by building. There are four levels, and each one is **one program that grows for five or six lessons**:

| Level | The program | You arrive able to | You leave able to |
|---|---|---|---|
| 1 Solid | **emberscope** looks into jars and tells you what they can do to your computer, and how your program gets there | write small programs | give a program of a thousand lines a shape, test it, and change it without fear |
| 2 Running | **flamewarden** signs people in, for weeks, while others try to get in | structure an application | keep a service healthy under load and under attack |
| 3 Engine | **kilnscript** is a small language that is turned into real Java classes, and can't do more than you allow | run a service | build what others import: from a design, fast, and measured |
| 4 Expert | **forgequorum** is a ledger on several machines that stays right even when some of them lie | build an engine | say exactly what a program promises, and let a machine search for the case that breaks it |

**All four levels are written.**

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [Java from the ground up](/tracks/java-foundations). If you can follow [Maven and tests](/tracks/java-foundations/jv10-maven-and-tests) and [Ship it](/tracks/java-foundations/jv18-ship-it) there, start here.

## Secure from the first line

As in the first Java track, security isn't a chapter at the end. Every program here deals with people or files that you can't trust. In every lesson you write the obvious version, watch it fail for real, and build the one that holds.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- **Break it**: the obvious version, and how it fails when you run it
- the build, step by step, with the reason for every choice. In programs of this size, the choices are the hard part
- practice with hidden solutions
- every file that's new or changed, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a program that runs and tests that pass. Type the code yourself, and commit after each lesson. When something fails, you can then see what you changed.

The code is for Java 25, the current long-term support release. It was built and tested on Linux. On Windows, use WSL for the commands.

## Level 1: emberscope

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F1.1 | read the classes in a jar, even in a hostile one | the shape of a program, class files, limits, a million broken inputs |
| F1.2 | say what a library can do | rules as data, seeing calls that aren't written as calls, a program that checks its own design |
| F1.3 | show the way from your code to the dangerous call | walking a graph, inheritance and interfaces, being careful in the right direction |
| F1.4 | notice a library that was swapped or can suddenly do more | lock files, sealed types for results, files that are never half read |
| F1.5 | look into hidden corners, use every processor, and stand guard in your build | jars in jars, work in parallel with a fixed order, exit codes, shipping |

emberscope works on real libraries: the ones in your own projects.

## Level 2: flamewarden

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F2.1 | sign people up and in, and stay awake when 200 come at once | a service with a core, password hashes, what a stopwatch gives away, a limit on work |
| F2.2 | slow down guessers and still let honest people in | a counter with one number, paying before trying, whom to believe |
| F2.3 | notice a stolen session, and give signed passes to other services | tokens that work once, Ed25519, a new key every day |
| F2.4 | stop cleanly, survive `kill -9`, and outlast slow visitors | testing a promise, time limits, a failure that never heals |
| F2.5 | run for weeks | cleaning in small bites, a journal, an alarm, backups, systemd with few rights |

flamewarden uses one library, the driver for SQLite. Everything else comes with Java.

## Level 3: kilnscript

| Lesson | The language can now... | You'll learn |
|---|---|---|
| F3.1 | be read, and say where a script is wrong | lexer, parser, how strongly signs bind, limits for everything that calls itself |
| F3.2 | refuse nonsense and run the rest | types, an interpreter, fuel, finding out what things really cost |
| F3.3 | become real Java classes | bytecode, the Class-File API, the verifier, honest measuring |
| F3.4 | prove that both ways give the same answer | random programs, comparing two versions, planting mistakes |
| F3.5 | do exactly what you allow | gates with a price, checking finished classes, classes that go away |

kilnscript needs nothing but Java 25.

## Level 4: forgequorum

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F4.1 | keep a book that nobody can bend | signatures and replays, blocks and hashes, objects that never change |
| F4.2 | agree with three others, even if one of them lies | votes, proofs, why it takes two rounds, a protocol without a clock |
| F4.3 | live with lost messages and frozen machines | simulating a whole world from one number, safety and liveness |
| F4.4 | crash without forgetting its word, and name whoever lies | planted mistakes, thinking like a thief, evidence |
| F4.5 | run as four real servers | a journal for power cuts, bytes from strangers, a customer who believes nobody |

forgequorum needs nothing but Java 25, too.

## Related

- [Java from the ground up](/tracks/java-foundations) starts from zero
- The **Java Fundamentals** quiz, with code to read and lines to type
