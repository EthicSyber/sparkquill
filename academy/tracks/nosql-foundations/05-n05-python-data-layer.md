---
title: "N5: A data layer in Python"
group: "Part 4: NoSQL in applications"
summary: Put the recipe box behind a small, tested Python data layer with pymongo, add a Redis cache in front of it, and make every query safe from NoSQL injection.
status: outline
---
## What this module will cover

- One shared `MongoClient` and Redis connection, configured from environment variables
- Functions for each job the app needs, so nothing else builds filters from raw input
- Type and shape checks on every value from outside, against NoSQL operator injection
- `Decimal128`, dates and `ObjectId` crossing between BSON and Python
- Cache-aside with Redis in front of the slow queries, and invalidation on write
- Tests against real MongoDB and Redis containers, with a fresh database per run

## Project

**recipebox**: a command-line tool for the N1 recipe box (`recipebox search`, `recipebox add`, `recipebox rate`), backed by a tested data layer and a Redis cache.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
