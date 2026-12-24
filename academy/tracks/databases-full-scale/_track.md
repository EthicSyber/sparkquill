---
title: "Databases full scale: from solid to expert"
summary: Four large database projects that grow lesson by lesson - a register of every machine, an alarm desk that never rests, one detection rule for three databases, and data that survives failing servers.
project: Four full-scale databases, each one harder than the last
school: Databases
order: 72
decks: [sql, nosql, kql]
quiz: databases-full-scale-quiz
labs: [bash-basics, linux-pipes-and-text]
tags: [sql, postgresql, blue-team]
---
## Who this is for

You can write a query with a join and a `GROUP BY`. You've made a few tables, and they work. But a database that other people depend on is something else: the files that come in are wrong, somebody asks what was true last month, a query that took no time takes a minute, and you're not sure that the numbers in the report are right.

This track takes you from there to the hard end of the craft. There are four levels, and each one is **one project that grows for five to seven lessons**. Each level uses the database that suits it:

| Level | The project | The database | You leave able to |
|---|---|---|---|
| 1 Solid | **cinderstock** knows every machine in the company, who had it when, and which ones are vulnerable | PostgreSQL | design a database in clear parts, keep history, test it, and find out why it's slow |
| 2 Running | **smokebell**, an alarm desk that takes in events day and night while people work with them | PostgreSQL and Redis | run a database under load, and change it while it's in use |
| 3 Engine | **embertongue**, one detection rule translated for SQL, KQL and MongoDB, with a machine that checks that all three agree | all three languages | build a tool on top of databases, and prove that it's right |
| 4 Expert | **kilnvault**, an evidence vault for many customers that stays correct while servers fail | PostgreSQL and MongoDB, each on several servers | say exactly what your data survives, and test it by breaking things |

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [the monthly sales report](/tracks/sql-foundations/s03-sales-report) and [the SSH log](/tracks/sql-foundations/s04-auth-log-hunt) in the SQL track. If you can follow those two, start here.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- every file that's new or has changed, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a database that you can build from nothing with one command, and with tests that pass. Commit after each lesson. When something fails, you can then see what you changed.

## Level 1: cinderstock

| Lesson | The register can now... | You'll learn |
|---|---|---|
| F1.1 | read three messy files and say what it couldn't read | an inbox of plain text, safe conversion, a deploy command, tests |
| F1.2 | tell which lines are about the same machine | entity resolution, `ON CONFLICT`, merging rows, property tests |
| F1.3 | say who had an address on the night of an incident | ranges, exclusion constraints, rebuilding from raw data |
| F1.4 | find vulnerable machines, and how long they were open | comparing versions, three-valued answers, multiranges |
| F1.5 | run every night without you | guards, roles, query plans with 5,000 machines, CI |

You need PostgreSQL 16 or newer, `psql` and `bash`, and no other programming language. The code is tested on PostgreSQL 16, 17, 18 and 19. All data is invented.

## Level 2: smokebell

| Lesson | The desk can now... | You'll learn |
|---|---|---|
| F2.1 | take in events and store each one exactly once | keys that make sending twice safe, batches, what a commit promises |
| F2.2 | judge them with many workers, and call people | a queue with `SKIP LOCKED`, one alarm per attack, outbox and lease |
| F2.3 | be used by many people at once | what belongs in Redis, races, stampedes, living without Redis |
| F2.4 | change a table of ten million rows while it's in use | locks, add-fill-tighten, `CONCURRENTLY`, two versions at once |
| F2.5 | drop a day of events in a tenth of a second | partitions, `VACUUM`, long transactions |
| F2.6 | lose every one of its parts within a minute | connection pools, the numbers that matter, testing by breaking |

You need Docker for PostgreSQL and Redis, and Python 3.11 or newer. The sensors and workers are written in Python, and you should be able to read it. The code is tested on PostgreSQL 16, 17, 18 and 19 with Redis 8.

## Level 3: embertongue

| Lesson | The language can now... | You'll learn |
|---|---|---|
| F3.1 | be read, explained and judged | small languages, trees, error messages, deciding what a rule means |
| F3.2 | become SQL | NULL and `NOT`, constants in quotes, tests with nasty values |
| F3.3 | become KQL | empty and null, friendly operators, a KQL engine on your own computer |
| F3.4 | become a MongoDB pipeline | expressions, constants that turn into fields, addresses by hand |
| F3.5 | count in a stretch of time | sliding windows in three ways, running a rule every hour |
| F3.6 | be checked by a machine and shipped | random tests, shrinking, what tests can't find, speed |

You need Docker for the three databases, and Python 3.11 or newer. Microsoft's KQL engine runs on Intel and AMD processors only. On a Mac with an M chip you do the lessons with PostgreSQL and MongoDB, and the KQL part is checked on GitHub.

## Level 4: kilnvault

| Lesson | The vault can now... | You'll learn |
|---|---|---|
| F4.1 | keep many customers apart in the same tables | row level security, roles, holes in it, tests from the catalog |
| F4.2 | show every change, and check its promises | hash chains, isolation levels, write skew, histories |
| F4.3 | lose a server and none of its entries | replication, quorum, what "done" means, reading from copies |
| F4.4 | choose a new primary by itself | majority, promises, timelines, split brain |
| F4.5 | undo a mistake that all servers have copied | point-in-time recovery, reading the log, restore drills |
| F4.6 | keep files in the region of the customer | MongoDB replica sets, sharding, two databases without a transaction |
| F4.7 | survive a storm of accidents | testing by breaking, planted mistakes, what tests can't show |

You need Docker with about 4 GB of memory, and Python 3.11 or newer. From F4.3 on, it has to be PostgreSQL 19.

## Related

- [SQL full scale](/tracks/sql-full-scale) goes deeper into the SQL language: analytics, graphs, your own aggregates, and concurrency
- [SQL from the ground up](/tracks/sql-foundations), [NoSQL from the ground up](/tracks/nosql-foundations) and [KQL threat hunting](/tracks/kql-hunting) start from zero
- [SQL reference](/sql-reference/glossary)
