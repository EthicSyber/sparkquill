---
title: SQL reference
summary: Querying, joining, grouping and window functions, changing data safely, schema design, indexes and query plans, and SQL injection, with SQLite and PostgreSQL side by side.
order: 6
tags: [sql, sqlite, postgresql]
---
Five ways in:

- **Start here**: the [glossary](/sql-reference/glossary), a one-page [syntax cheat sheet](/sql-reference/syntax-cheat-sheet), [dialects and versions](/sql-reference/dialects-and-versions), [thinking in sets](/sql-reference/thinking-in-sets), and [the sample database](/sql-reference/sample-database) every example uses.
- **Querying** goes from [SELECT and WHERE](/sql-reference/select-and-where) through [joins](/sql-reference/joins) and [grouping](/sql-reference/aggregates-and-group-by) to [window functions](/sql-reference/window-functions).
- **Changing data and schema** covers inserts and updates, [transactions](/sql-reference/transactions), constraints, design, and [indexes and query plans](/sql-reference/indexes-and-query-plans).
- **Databases and safety** covers [SQL injection](/sql-reference/sql-injection-and-parameters), SQLite and PostgreSQL in practice, migrations and backups.
- **How to** pages solve one job from start to finish, and [errors](/sql-reference/errors) decodes the messages you'll meet.

Every example runs against the [shop sample database](/sql-reference/sample-database) on **both SQLite and PostgreSQL** unless the page says it's for one of them, and the output under it is real. Output tables are PostgreSQL's (SQLite returns the same rows, but prints numbers such as `89.00` as `89.0`). To learn SQL by building things, follow the [SQL from the ground up](/tracks/sql-foundations) track.

To try queries without installing anything, open the [SQL console](/sql-console): real SQLite running in your browser on the same shop database, with 16 exercises that check your answers.
