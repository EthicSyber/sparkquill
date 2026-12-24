---
title: "NoSQL from the ground up"
summary: Learn document databases with MongoDB and key-value stores with Redis by building real things - a recipe box, the shop's sales report, a game leaderboard with sessions and rate limits, and an SSH attack hunt - with every query's output checked.
project: 12 projects → document stores, caches and detections you can rebuild and test
school: NoSQL
order: 60
decks: [nosql]
quiz: nosql-foundations-quiz
labs: [bash-basics, linux-pipes-and-text]
tags: [nosql, mongodb, redis]
---
## How this track works

This track teaches NoSQL **project by project**. Every module builds something complete and introduces the parts of MongoDB or Redis it needs. When a module uses something new, it links to the [NoSQL reference](/nosql-reference/glossary) so you can read the details there and come back.

Every module has:

- **What you'll build** and **what you'll learn**
- the build, step by step, with the real output of every command
- practice tasks with hidden solutions
- the full project: scripts you can rebuild the data from, and a `check.sh` that proves the answers are still right
- a quick-reference table and a self-check

> [!TIP]
> Read [kinds of NoSQL](/nosql-reference/kinds-of-nosql) first; it's short. It explains what "NoSQL" covers and when a document database or a key-value store is the right tool, which is the idea the whole track builds on.

## Why learn NoSQL

Most real systems use more than one kind of database. A relational database often holds the core records, but product catalogues, user profiles, logs and events frequently live in a document database such as MongoDB, and almost every busy website keeps sessions, caches and rate limits in Redis. For security work, both matter: exposed MongoDB and Redis servers are among the most common causes of data leaks, NoSQL injection is a real and often-missed bug, and aggregation pipelines are a powerful way to hunt through logs.

## The path

| Module | Project | You'll learn |
|---|---|---|
| N0 | Set up your workshop | MongoDB and Redis in Docker, `mongosh`, `redis-cli`, the shop sample database |
| N1 | A recipe box | documents, `insertMany`, `find` with operators, arrays, projections, updates, schema validation |
| N2 | The shop's sales report | the aggregation pipeline: `$unwind`, `$group`, `$lookup`, months, `$facet`, `$merge` |
| N3 | A game's leaderboard and sessions | Redis strings, hashes, sorted sets, TTLs, `MULTI`, a rate-limited login |
| N4 | Hunting in an SSH log | importing JSON lines, detection pipelines, time buckets, password spraying, indexes and `explain` |
| N5 | A data layer in Python | pymongo and redis-py, a tested data layer, injection-safe queries, cache-aside |
| N6 | Changing the shape | schema versions, a migration runner with a lock, update pipelines, validation during a migration |
| N7 | A million events | indexes with ESR, `explain`, the bucket pattern, time series collections, TTL |
| N8 | Live updates | change streams and resume tokens, Redis streams with consumer groups, idempotent Lua, pub/sub |
| N9 | Ship it | settings from the environment, TLS, least-privilege users and Redis ACLs, eviction, tested backups, CI |
| N10 | A box office | conditions in the filter, holds that run out, safe retries, what "saved" means, living without Redis, stateful tests with Hypothesis |
| N11 | What's near me? | points and areas, 2dsphere indexes, `$geoNear`, live positions in Redis, checking a fast search against a simple one |

All twelve modules are written.

## Related

- [NoSQL full scale](/tracks/nosql-full-scale) is the next step: four large projects, from solid to expert
- [Databases full scale](/tracks/databases-full-scale) is a next step: large database projects that grow over several lessons
- [NoSQL reference](/nosql-reference/glossary): MongoDB and Redis, every concept with real output
- [NoSQL injection](/nosql-reference/nosql-injection) and [securing MongoDB and Redis](/nosql-reference/securing-mongodb-and-redis)
- [SQL from the ground up](/tracks/sql-foundations): the same shop data in a relational database, and the same SSH hunt in SQL (S4)
- The **NoSQL** quiz deck and the shell labs, linked on each module
