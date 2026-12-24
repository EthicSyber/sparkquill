---
title: "NoSQL full scale: from solid to expert"
summary: Four large projects that grow lesson by lesson - runbooks for bad nights in MongoDB, a gate that decides in a millisecond with Redis, a storage engine of your own, and a cluster across two regions with Cassandra.
project: Four full-scale projects, each one harder than the last
school: NoSQL
order: 61
decks: [nosql]
quiz: nosql-full-scale-quiz
labs: [bash-basics, linux-pipes-and-text]
tags: [nosql, mongodb, redis, python]
---
## Who this is for

You've used MongoDB and Redis. You can insert, find and group, and you know what a sorted set is. Then it gets serious: a document grows until nothing fits any more, two people save at the same moment and one of them loses, a server dies and takes the last second with it, and somebody asks which of your numbers are right.

This track takes you from there to the hard end of the craft. There are four levels, and each one is **one project that grows for five or six lessons**. Each level belongs to another kind of database:

| Level | The project | The database | You leave able to |
|---|---|---|---|
| 1 Solid | **blazebook**, the runbooks of a security team, and a log of every incident | MongoDB, documents | design documents from questions, keep copies right, find anything fast |
| 2 Running | **flashgate**, a gate in front of an API that decides in a millisecond | Redis, on several servers | make fast decisions that are right, count without missing one, and lose a server calmly |
| 3 Engine | **peatbed**, a key-value store with its own files | written by you, in Python | say what happens on the disk when you write, and prove that nothing gets lost |
| 4 Expert | **pyregrid**, a memory of everything seen, in two regions | Cassandra, on six servers | choose what may be old, and what may never be lost, when servers and lines fail |

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [the recipe box](/tracks/nosql-foundations/n01-recipe-box) and [the sales report](/tracks/nosql-foundations/n02-sales-report) in the NoSQL track. If you can follow those two, start here.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- every file that's new or has changed, in full, under **The files**
- a self-check, and what comes next

The programs are written in Python, and you should be able to read it. You need Docker, and Python 3.12 or newer. Every lesson ends with a program that runs and tests that pass. Commit after each lesson. When something fails, you can then see what you changed. All data is invented.

## Level 1: blazebook

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F1.1 | keep runbooks, and runs with a log | designing from questions, three designs measured, a schema the database checks |
| F1.2 | change a book without changing the past | snapshots, versions, two editors at once, steps of different kinds |
| F1.3 | let twenty people work on one run | transactions, sending twice, write skew, hot documents |
| F1.4 | find a run among 200,000 | indexes for filter and order, pages, words, teams, testing query plans |
| F1.5 | look after itself at night | numbers that can be added up, checking copies, roles, CI |

The code is tested on MongoDB 8 and 9.

## Level 2: flashgate

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F2.1 | check a key and count, in one trip | round trips, races, functions inside Redis, storing keys safely |
| F2.2 | keep limits that can't be tricked | GCRA, bursts, leases for slow requests, testing time |
| F2.3 | keep a million addresses out | Bloom filters, HyperLogLog, Top-K, an exact check behind a rough one |
| F2.4 | bill every request once | idempotent work, final numbers, what Redis keeps when it's killed |
| F2.5 | stay open when Redis dies | replicas, Sentinel, lost writes, a fallback that isn't blind |
| F2.6 | run on six servers | Redis Cluster, hash slots, promises, a storm with a judge |

This level needs Redis 8 and MongoDB 8. Docker brings both.

## Level 3: peatbed

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F3.1 | survive a power cut | logs, fsync, checksums, group commit |
| F3.2 | hold more than fits into memory | sorted files, an index of blocks, switching in one step |
| F3.3 | find a key with one read | Bloom filters, levels, merging, tombstones |
| F3.4 | show one moment to everybody | views, ranges, optimistic transactions |
| F3.5 | speak the language of Redis | protocols, comparing with the original, group commit for a server |
| F3.6 | hold documents, and prove itself | ordered bytes, indexes, simulation, planted mistakes |

peatbed needs nothing but Python 3.12 or newer, on Linux or macOS (or WSL). From F3.5 on, Docker brings the real Redis and MongoDB to compare with.

## Level 4: pyregrid

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F4.1 | answer "have we seen this before?" on three servers | partitions, a table for each question |
| F4.2 | go on when a server is missing, and lose nothing when two are | consistency levels, hints, writing twice |
| F4.3 | keep decisions, and count | last write wins, lightweight transactions, totals without a counter |
| F4.4 | forget, for good | tombstones, repair, rows that end by themselves |
| F4.5 | live in two regions, also when they can't reach each other | `LOCAL_QUORUM`, what may be decided alone, moving over |
| F4.6 | prove itself in a storm | promises, a judge, planted mistakes |

pyregrid needs Docker with about 3 GB of memory for the first four lessons and 6 GB for the last two, Python 3.12 or 3.13, and `pip install cassandra-driver`.

## Related

- [NoSQL from the ground up](/tracks/nosql-foundations) starts from zero, with twelve smaller projects
- [Databases full scale](/tracks/databases-full-scale) uses several kinds of databases side by side
- [NoSQL reference](/nosql-reference/glossary): MongoDB and Redis, every concept with real output
