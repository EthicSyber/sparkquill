---
title: "S6: PostgreSQL for an app"
group: "Part 3: SQL in applications"
summary: Move the library to PostgreSQL and use what a server adds - roles with least privilege, JSONB, row-level security, and connection pooling.
status: outline
---
## What this module will cover

- Porting the SQLite schema: identity columns, `date`, `timestamptz`, `numeric`
- Roles for the app, a read-only reporting role, and `GRANT`
- `jsonb` for member preferences, with an index
- Row-level security so each member sees only their own loans
- Pooling connections, and safe settings for a production server

## Project

**library-pg**: the library on PostgreSQL with an app role, a reporting role and row-level security, plus a script that proves each role can do only what it should.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
