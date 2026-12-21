---
title: Dialects and versions
group: Start here
summary: Standard SQL versus the dialects of SQLite, PostgreSQL, SQL Server and MySQL, the differences you'll hit first, and which engine to learn on.
---
SQL is an ISO standard (the latest edition is SQL:2023), but no engine implements all of it, and every engine adds its own extensions. The core, `SELECT`, joins, `GROUP BY`, `INSERT`, `UPDATE`, `DELETE`, transactions, works almost everywhere. The details differ.

## The engines on this shelf

| | SQLite | PostgreSQL |
|---|---|---|
| What it is | a library: the whole database is one file, inside your program | a server you connect to over the network |
| Good for | apps, tools, tests, phones, learning, small to medium websites | web apps, many users writing at once, analytics, anything big |
| Users and permissions | none (file permissions) | roles, grants, row-level security |
| Types | flexible: a column's type is a hint unless the table is `STRICT` | strict and rich: `numeric`, `timestamptz`, `jsonb`, arrays, ranges |
| Current version | 3.54 (December 2026) | 19 (released autumn 2026) |
| Examples checked on | 3.45 and 3.53 | 16 |

Every example on this shelf was run on both, unless the page says otherwise. The features used are old enough to work on current releases.

Two other engines you'll meet at work:

- **SQL Server** (Microsoft, and Azure SQL): the T-SQL dialect. `TOP 10` instead of `LIMIT 10`, `IDENTITY(1,1)`, `[brackets]` for identifiers, `GETDATE()`.
- **MySQL** and **MariaDB**: very common on the web. `AUTO_INCREMENT`, backticks for identifiers, and a history of being lenient with bad data (turn on strict mode).

## Differences you'll hit first

| Task | SQLite | PostgreSQL | SQL Server | MySQL |
|---|---|---|---|---|
| auto-numbered id | `INTEGER PRIMARY KEY` | `GENERATED ALWAYS AS IDENTITY` | `IDENTITY(1,1)` | `AUTO_INCREMENT` |
| first 10 rows | `LIMIT 10` | `LIMIT 10` or `FETCH FIRST 10 ROWS ONLY` | `TOP 10` or `FETCH FIRST` | `LIMIT 10` |
| text type | `TEXT` | `text` (or `varchar(n)`) | `nvarchar(n)` | `varchar(n)` |
| true/false | `1` / `0` | `true` / `false` | `bit` 1 / 0 | `1` / `0` |
| now | `datetime('now')` | `now()` | `SYSDATETIME()` | `NOW()` |
| join strings | `a \|\| b` | `a \|\| b` or `concat(a, b)` | `a + b` or `CONCAT` | `CONCAT(a, b)` |
| case-insensitive match | `LIKE` (ASCII only) | `ILIKE` | depends on collation | depends on collation |
| upsert | `ON CONFLICT` | `ON CONFLICT` or `MERGE` | `MERGE` | `ON DUPLICATE KEY UPDATE` |
| return changed rows | `RETURNING` | `RETURNING` | `OUTPUT` | no |
| parameter placeholder (in drivers) | `?`, `:name` | `$1` (or `%s` in psycopg) | `@name` | `?` |

## Types in SQLite

SQLite is unusual: by default a column's declared type only sets a preference ("type affinity"), and any column can hold any type. `'abc'` happily goes into an `INTEGER` column. Since version 3.37, `STRICT` tables enforce the declared types, and this shelf's sample database uses them:

```sql
INSERT INTO products (name, category, price, stock) VALUES ('Mystery', 'misc', 'cheap', 1);
```

```text
Error: cannot store TEXT value in REAL column products.price
```

Dates have no type of their own in SQLite: store them as ISO 8601 text (`'2026-03-01 10:15:00'`), which sorts and compares correctly, and use the date functions on it.

## Which should I learn on?

Learn on **SQLite** first (nothing to install or run: Python has it built in, and the `sqlite3` command line tool is one download), then use **PostgreSQL** for anything with a server. The SQL you learn on one carries over to the other almost unchanged, and both follow the standard more closely than most.

> [!TIP]
> When a page says "PostgreSQL only" or "SQLite only", the rest of the page still applies to both.
