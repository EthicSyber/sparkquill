---
title: "JavaScript full scale: from solid to expert"
summary: Four large programs in TypeScript and Node.js that grow lesson by lesson - a supply chain checker, a service that never sleeps, a bundler and an encrypted editor for many people at once.
project: Four full-scale programs, each one harder than the last
school: "Web: JavaScript, HTML and CSS"
order: 12
decks: [web-dev]
quiz: javascript-full-scale-quiz
labs: [javascript-repl-basics]
tags: [javascript, web]
---
## Who this is for

You can write JavaScript. You know functions, objects, promises and modules, and you've made a few things that work. But when a program gets bigger, it gets away from you: a change in one place breaks another, nothing is tested, and you're never sure that it works.

This track takes you from there to the hard end of the craft. There are four levels, and each one is **one program that grows for five or six lessons**:

| Level | The program | You arrive able to | You leave able to |
|---|---|---|---|
| 1 Solid | **tinderlock** checks what npm is about to put into your project, against your own rules | write scripts and small apps | give a program of 1,700 lines a shape, test it, and change it without fear |
| 2 Running | **cinderpost** takes in webhooks and hands them on, day and night | structure an application | handle slow clients, full queues and restarts, and keep a service healthy for weeks |
| 3 Engine | **smeltpack** is a bundler: it reads modules, throws away what's unused, and writes one file | run a service | build what others import: a parser, a module graph, source maps, speed |
| 4 Expert | **hearthpad** is an editor in which many people write at once, offline too, and the server can't read a word | build an engine | say exactly what a program promises, and let a machine search for the case that breaks it |

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [TypeScript essentials](/tracks/javascript/j28-typescript) and [testing](/tracks/javascript/j29-testing) in the JavaScript track. If you can follow those two, start here.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice. In programs of this size, the choices are the hard part
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- the files that are new or have changed, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a program that runs and tests that pass. Type the code yourself, and commit after each lesson. When something fails, you can then see what you changed.

The code is TypeScript, run by Node.js directly. It's tested on Node 24 and 26.

## Level 1: tinderlock

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F1.1 | read a lockfile, and say who brought a package in | a core without files or printing, `unknown` to typed, searching a graph |
| F1.2 | find what's wrong, by your own policy | rules checked by the compiler, shapes that make types, exceptions that run out |
| F1.3 | ask the registry about hundreds of packages | limits, timeouts, retries, ETags, failures as values |
| F1.4 | look inside a package without running it | checksums, a binary format, hostile archives |
| F1.5 | stop a bad update in CI | trust in pull requests, escaping, approved output, publishing without a password |

You don't need a project of your own to follow along. An example is part of the first lesson, and in F1.4 you'll run a small registry with a stolen package on your own computer. Nothing in it is dangerous.

## Level 2: cinderpost

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F2.1 | take in signed webhooks from strangers | bytes and text, limits for size and time, signatures |
| F2.2 | keep them, whatever happens | SQLite, `fsync`, shared commits, `kill -9` in a test |
| F2.3 | hand them on for two days if it has to | queues, lanes, retries, a clock that the test moves |
| F2.4 | let others choose where to | SSRF, DNS rebinding, trust, an admin API |
| F2.5 | tell you how it's doing | metrics, heap snapshots, the event loop |
| F2.6 | be stopped and started under load | shutdown, backpressure, a full disk, chaos, systemd |

Everything runs on your own computer, including the attackers. The chaos test works on Linux and macOS. It hasn't been tried on Windows, which doesn't have the same signals.

## Level 3: smeltpack

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F3.1 | cut JavaScript into words | a lexer, sticky patterns, testing against a reference |
| F3.2 | turn the words into a tree | recursive descent, precedence, arrow functions |
| F3.3 | find all modules, and the variable behind each import | scopes, Node's rules for packages, circles |
| F3.4 | write them into one file | new names, live bindings, random programs from a seed |
| F3.5 | leave out what nobody uses | side effects, promises that lie, a fair comparison |
| F3.6 | lead an error back to its place, build while you type, and pack itself | source maps, profiling, watching files |

This level has the longest files of the track, as a parser for a whole language can't be short. You don't need to know anything about compilers. If you want to go on from there, [Build a compiler](/tracks/compilers) leads down to machine code.

## Level 4: hearthpad

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F4.1 | bring together what many people write at once | CRDTs, a tree that keeps sentences together |
| F4.2 | prove it in thousands of random stories | deterministic simulation, promises, shrinking a failure |
| F4.3 | hide everything from the server | Web Crypto, signatures, hash chains, a dishonest server |
| F4.4 | work over a connection that breaks all the time | streams, offline first, "twice doesn't hurt" |
| F4.5 | be used in the browser, also offline | IndexedDB, service workers, who delivers the code |
| F4.6 | deal with a real paper of 259,778 edits | speed with a judge, honest limits |

The program is half as long as smeltpack, and you'll think about it for longer. You don't need to know anything about cryptography. The browser test needs Chrome on your computer.

## Related

- [JavaScript: zero to hero](/tracks/javascript) starts from the beginning, with 32 smaller projects
- [Web reference](/web-reference/glossary)
