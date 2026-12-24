---
title: "Rust full scale: big programs that hold up"
summary: Four large projects that take you from small tools to expert work. Each one grows over several lessons, is broken on purpose, measured and tested until you can explain why it holds.
project: a log search engine → a server → an async runtime → a store that survives losing a machine
school: Rust
order: 31
decks: [rust]
quiz: rust-full-scale-quiz
tags: [rust, performance]
---
## How this track works

[Rust tools](/tracks/rust-tools) builds a new program in every lesson. This track does the opposite. It has **four projects**, and each one grows over five or six lessons, the way real programs do: features are added, a design turns out to be right or wrong, and people begin to rely on it.

Do Rust tools R0 to R4 first, or know what they cover: ownership, structs, enums, traits, errors and writing a test. You don't need to be good at lifetimes yet. That's where this track starts.

Every lesson has:

- what you'll build, with its real output, and the plan before the code
- the code in steps, with the reason for each decision
- **Break it**: the obvious version, and how it fails when you try it
- practice with hidden solutions, and all files as they are at that point
- a self-check, and three or more questions in the lesson quiz

## The four levels

| Level | Project | You arrive able to | You leave able to |
|---|---|---|---|
| 1 Solid | `sift`, a log search engine | write small tools | structure a program in crates, borrow with confidence, measure, change it without fear |
| 2 Running | `emberwire`, a server that speaks Redis's protocol | structure a program | build a service that runs for weeks: many clients, time, limits, shutdown |
| 3 Engine | `cinderloop`, an async runtime of your own | run a service | write unsafe code and prove it sound, use atomics, know what `await` does |
| 4 Expert | `ashkeep`, a replicated store | build an engine | keep promises when machines die and networks split, and check that by machine |

All four levels are written. Together, that's 23 lessons. Take your time: a level is a project of several weeks if you type everything yourself and do the practice.

## Level 1: sift

| Lesson | You'll build | You'll learn |
|---|---|---|
| F1.1 | a parser that copies nothing | workspaces, lifetimes in structs, newtypes, property tests, counting allocations |
| F1.2 | filters typed on the command line | traits, blanket implementations, generic or `dyn`, `FromStr`, constant memory, broken pipes |
| F1.3 | reports with percentiles | reports that stack and merge, dyn compatibility, histograms |
| F1.4 | the same on every core | profiling, `memchr`, cutting a file for threads, `thread::scope`, what a shared lock costs |
| F1.5 | a second format and JSON output | `Cow` and borrowed JSON, output as a promise, breaking changes, release builds |

## Level 2: emberwire

This level uses `async` from the first hour on. If it's new to you, read [the async reference](/rust-reference/async) and build [uptime (R6)](/tracks/rust-tools/r06-uptime) first.

| Lesson | You'll build | You'll learn |
|---|---|---|
| F2.1 | a protocol that real Redis clients speak | sans-IO parsing, requests in pieces, limits for strangers, pipelining |
| F2.2 | the same for thousands of clients | tasks, locks and `await`, back pressure, finding a slowdown that no test shows |
| F2.3 | values that expire | two collections in step, work in small portions, time as an argument, tests against a model |
| F2.4 | publish and subscribe | `select!`, cancel safety, queues with a limit, `Drop` for cleaning up |
| F2.5 | a journal that survives crashes | `fsync`, group commit, recovery, an orderly shutdown, tests that kill the program |
| F2.6 | a service for a real machine | passwords, logs, metrics, honest load tests, a hardened systemd unit |

## Level 3: cinderloop

You don't need any experience with `unsafe` or atomics for this level. You do need `async`, as in level 2. The programs work on Linux and macOS. On Windows, use WSL.

| Lesson | You'll build | You'll learn |
|---|---|---|
| F3.1 | a queue in raw memory | `unsafe` with written promises, allocation, panics in `drop`, Miri |
| F3.2 | a queue for two threads, without a lock | `Release` and `Acquire`, loom, false sharing, reading noisy measurements |
| F3.3 | futures and a channel that sleeps | `poll`, wakers, `Pin`, lost wake-ups, fences |
| F3.4 | threads that run tasks | a task's states in one byte, `catch_unwind`, aborting, an orderly end |
| F3.5 | timers and TCP | `epoll` and `kqueue`, edge triggered news, `sleep`, `timeout` |
| F3.6 | level 2's server on it, against `tokio` | hops, work stealing, fairness, Miri, loom and sanitizers in CI |

## Level 4: ashkeep

You need the ideas from F2.1 (logic without a network) and F2.5 (journals and `fsync`) here. You can do this level without level 3.

| Lesson | You'll build | You'll learn |
|---|---|---|
| F4.1 | a world for machines in one thread, and a store that forgets | deterministic simulation, split networks, why copies aren't enough |
| F4.2 | elections | majorities, terms, votes that survive a crash, random patience |
| F4.3 | one log for all machines | replicated state machines, what's final and when, rules instead of examples |
| F4.4 | a checker for the answers of many clients | linearizability, commands that run once, reads that aren't out of date |
| F4.5 | a journal on a disk that loses power | binary formats, torn writes, failed `fsync`, snapshots |
| F4.6 | three programs that `redis-cli` can talk to | real time and networks around tested logic, failover, what each kind of test can't see |

## Related

- [Rust reference](/rust-reference/glossary): terms, syntax, the standard library and crates
- [Rust tools](/tracks/rust-tools): the track before this one
