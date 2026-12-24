---
title: "SQL from the ground up"
summary: Learn SQL by building real databases - a library catalogue, a lending desk, a sales report and an SSH attack hunt - in SQLite and PostgreSQL side by side, with every query's output checked.
project: 12 projects → databases, reports and detections you can rebuild and test
school: SQL
order: 50
decks: [sql]
quiz: sql-foundations-quiz
labs: [bash-basics, linux-pipes-and-text]
tags: [sql, sqlite, postgresql]
---
## How this track works

This track teaches SQL **project by project**. Every module builds something complete and introduces the parts of SQL it needs. When a module uses something new, it links to the [SQL reference](/sql-reference/glossary) so you can read the details there and come back.

Every module has:

- **What you'll build** and **what you'll learn**
- the build, step by step, with the real output of every query
- practice tasks with hidden solutions
- the full project: `.sql` files you can rebuild the database from, and a `check.sh` that proves the answers are still right
- a quick-reference table and a self-check

> [!TIP]
> Read [thinking in sets](/sql-reference/thinking-in-sets) first; it's short. SQL describes the result you want, not the loop that builds it, and that's the idea everything else rests on.

## Why learn SQL

Almost every application keeps its data in a relational database, and SQL is how you ask it questions. It's the same language in a phone app's SQLite file, a web app's PostgreSQL server and a company's data warehouse. For security work it matters twice: SQL injection is still one of the most common serious vulnerabilities, and the query skills you learn here carry straight over to log analysis and threat hunting.

## The path

| Module | Project | You'll learn |
|---|---|---|
| S0 | Set up your workshop | SQLite and PostgreSQL, the `sqlite3` shell and `psql`, the shop sample database |
| S1 | A library catalogue | `CREATE TABLE`, keys and constraints, `INSERT`, `SELECT`, `WHERE`, `ORDER BY`, `UPDATE`, `DELETE` |
| S2 | Members and loans | joins, `LEFT JOIN`, `GROUP BY` and `HAVING`, dates, CTEs, a checkout that checks |
| S3 | The monthly sales report | grouping by month, `CASE`, running totals, rankings and shares with window functions |
| S4 | Hunting in an SSH log | CSV import, detection rules, time buckets, `LAG`, correlated subqueries, an index and a view |
| S5 | Migrations and a data layer | numbered migrations, a Python data layer, parameters, transactions, tests |
| S6 | PostgreSQL for an app | roles and grants, JSONB, row-level security, pooling |
| S7 | A million rows | finding slow queries, plans, indexes, rewrites, batching |
| S8 | Search a document library | full-text search with SQLite FTS5 and PostgreSQL |
| S9 | Ship it | CI with a real database, migrations on deploy, backups, monitoring |
| S10 | A ledger that can't be wrong | races, constraints, idempotent transfers, locks and deadlocks, one-door access, load tests with `pgbench` |
| S11 | Rooms that can't be booked twice | time ranges, exclusion constraints, gaps, summer time, weekly series |

All twelve modules are written.

## Related

- [SQL full scale](/tracks/sql-full-scale) is the next step in SQL itself: four large projects, from solid to expert
- [Databases full scale](/tracks/databases-full-scale) is another one: large database projects that grow over several lessons
- [SQL reference](/sql-reference/glossary): every statement and concept, with SQLite and PostgreSQL side by side
- [SQL injection and parameters](/sql-reference/sql-injection-and-parameters): tested code in Python, C#, Rust and C
- [C4 logwatch](/tracks/c-foundations/c04-logwatch): the SSH hunt from S4, written in C
- The **SQL** quiz deck and the shell labs, linked on each module
