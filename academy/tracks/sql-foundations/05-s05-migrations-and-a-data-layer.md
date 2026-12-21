---
title: "S5: Migrations and a data layer"
group: "Part 3: SQL in applications"
summary: Grow the library schema with numbered migration files and a small runner, then put a Python data layer in front of it with parameters, transactions and tests.
status: outline
---
## What this module will cover

- Numbered migration files and a `schema_migrations` table
- A migration runner in Python that applies each file in a transaction
- The SQLite table-rebuild recipe for changes `ALTER TABLE` can't make
- A data layer: one place that opens connections, every value as a parameter
- Testing it against a fresh database built by the same migrations

## Project

**libdesk**: a command-line front desk for the S1-S2 library (`libdesk lend`, `libdesk return`, `libdesk overdue`), backed by migrations and a tested data layer.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
