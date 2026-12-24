---
title: "SQL full scale: from solid to expert"
summary: Large SQL projects that grow lesson by lesson - answers from a click log, a map of who could take over a company, an extension for PostgreSQL, and totals that stay right while everybody writes at once.
project: Four full-scale SQL projects, each one harder than the last
school: SQL
order: 51
decks: [sql]
quiz: sql-full-scale-quiz
tags: [sql, postgresql]
---
## Who this is for

You can join tables, group rows and use a transaction. Now the questions get harder. How many people came back, and is that better than last month? Which one right should we take away? Why is this total wrong by three euros, and nobody got an error?

This track takes you from there to the hard end of SQL. There are four levels, and each one is **one project that grows for five or six lessons**:

| Level | The project | You leave able to |
|---|---|---|
| 1 Solid | **embertrail**, answers from a click log | turn messy events into numbers that everybody can trust, with window functions and grouping sets |
| 2 Strong | **flarepath**, a map of who could take over a company | store and search graphs in SQL, and make a slow question a thousand times faster |
| 3 Engine | **emberstat**, an extension for PostgreSQL | write your own types and aggregates, and ship them with versions |
| 4 Expert | **coalcount**, totals that are right at every moment | say what must be true while many people write at once, and prove it by trying every order |

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [the monthly sales report](/tracks/sql-foundations/s03-sales-report) and [performance](/tracks/sql-foundations/s07-performance) in the SQL track. If you can follow those two, start here. Each level stands on its own, so you can also begin with the one that you need.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- every file that's new or has changed, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a project that you can build from nothing with a few commands, and with tests that pass. Commit after each lesson. When something fails, you can then see what you changed.

## What you need

PostgreSQL 16 or newer, `psql` and `bash`, on Linux, a Mac or in WSL. All data is made by the projects themselves, and everybody gets the same.

- From F3.4 on, level 3 has to copy files to the machine on which PostgreSQL runs. Your own computer or a container is fine.
- Level 4 needs `pgbench`, which comes with the PostgreSQL server. From F4.5 on, it also needs Python 3.11 or newer with `psycopg`.

All output comes from PostgreSQL 19 on Linux. The projects are tested on 16, 17, 18 and 19. Nothing here was run on a Mac.

## Level 1: embertrail

| Lesson | The trail can now... | You'll learn |
|---|---|---|
| F1.1 | take in events that come late, twice and with wrong clocks | three times for each event, time zones, a calendar without holes |
| F1.2 | tell visits and people apart | gaps and islands, `lag`, running counts |
| F1.3 | show where people drop out | funnels in the right order, people whose time isn't over |
| F1.4 | show who's still here after weeks | cohorts, 0 against NULL, luck against change |
| F1.5 | add up in every direction, and check itself | `CUBE`, Simpson's paradox, promises |

## Level 2: flarepath

| Lesson | The map can now... | You'll learn |
|---|---|---|
| F2.1 | say how far one account can get | graphs in tables, recursive queries, circles |
| F2.2 | find the shortest and the cheapest way | breadth-first search, prices, programs that check each other |
| F2.3 | answer for 5,000 accounts at once | searching backwards, bits |
| F2.4 | name the fewest rights to take away | maximum flow, minimum cut, a proof |
| F2.5 | tell you each morning what's new, and why | history with `RETURNING`, finding the cause |

## Level 3: emberstat

| Lesson | The extension can now... | You'll learn |
|---|---|---|
| F3.1 | put averages and deviations together | types, operators, aggregates, numbers that lose digits |
| F3.2 | merge percentiles | sketches, a promise about the error |
| F3.3 | count different people in six kilobytes | hashes, estimates, how to test them |
| F3.4 | be installed and upgraded by others | extensions, versions, backups |
| F3.5 | answer questions about data that's gone | rollups, jobs that can run twice, deleting with proof |

## Level 4: coalcount

| Lesson | The totals can now... | You'll learn |
|---|---|---|
| F4.1 | follow every sale | transition tables, lost updates, deadlocks |
| F4.2 | follow a product into another category | changes to a join, `FOR SHARE`, what a command can see |
| F4.3 | keep up when everybody sells at once | notes and folds, why numbers don't come in order |
| F4.4 | say what we knew back then | two times, ranges, exclusion constraints |
| F4.5 | be tested in every possible order | driving several connections, planted bugs |
| F4.6 | be repaired while the shop is open | one moment for many commands, a storm, deploys |

## Related

- [SQL from the ground up](/tracks/sql-foundations) starts from zero
- [Databases full scale](/tracks/databases-full-scale): what happens around the language, with queues, several servers and backups
- [SQL reference](/sql-reference/glossary): every statement and concept, with SQLite and PostgreSQL side by side
