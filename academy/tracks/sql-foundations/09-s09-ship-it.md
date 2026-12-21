---
title: "S9: Ship it"
group: "Part 4: Scale and safety"
summary: Put a database project into production shape - tests in CI against a real PostgreSQL, migrations on deploy, backups you've restored, and monitoring for slow queries.
status: outline
---
## What this module will cover

- GitHub Actions with a PostgreSQL service container
- Running migrations on deploy, and rolling back safely
- Backups with `pg_dump` and SQLite `.backup`, and a tested restore
- `pg_stat_statements` and slow-query logging
- A checklist for production databases

## Project

**library-release**: CI that builds the library database from migrations, runs the data layer's tests on SQLite and PostgreSQL, and a backup-and-restore script with its own test.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
