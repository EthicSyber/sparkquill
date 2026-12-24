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

This track takes you from there to the hard end of the craft. There are four levels, and each one is **one project that grows for five or six lessons**. Each level uses the database that suits it:

| Level | The project | The database | You leave able to |
|---|---|---|---|
| 1 Solid | **cinderstock** knows every machine in the company, who had it when, and which ones are vulnerable | PostgreSQL | design a database in clear parts, keep history, test it, and find out why it's slow |
| 2 Running | an alarm desk that takes in events day and night while people work with them | PostgreSQL and Redis | run a database under load, and change it while it's in use |
| 3 Engine | one detection rule, translated for SQL, KQL and MongoDB, with a machine that checks that all three agree | all three languages | build a tool on top of databases, and prove that it's right |
| 4 Expert | data for many customers that stays correct while servers fail | PostgreSQL and MongoDB, each on several servers | say exactly what your data survives, and test it by breaking things |

Level 1 is written, and the others follow in the next releases.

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

## Related

- [SQL from the ground up](/tracks/sql-foundations), [NoSQL from the ground up](/tracks/nosql-foundations) and [KQL threat hunting](/tracks/kql-hunting) start from zero
- [SQL reference](/sql-reference/glossary)
