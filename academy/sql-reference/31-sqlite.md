---
title: SQLite
group: Databases and safety
summary: SQLite in practice. The sqlite3 shell and its dot-commands, the PRAGMAs every program should set, WAL mode, flexible typing and STRICT tables, concurrency limits, backups, and when to pick something else.
---
SQLite is a database in a single file, run by a library inside your program: no server, no setup, no user accounts. It ships with Python, every phone, every browser and most operating systems, and it's probably the most widely deployed database there is. It's the right choice far more often than people expect: desktop and mobile apps, command-line tools, tests, small and medium websites, and data analysis.

## The sqlite3 shell

`sqlite3 shop.db` opens (or creates) a database and gives a prompt. Lines starting with `.` are commands for the shell, not SQL:

| Command | Does |
|---|---|
| `.tables` | list tables |
| `.schema products` | show the `CREATE` statement |
| `.mode box` / `.mode table` / `.mode csv` / `.mode json` | output format |
| `.headers on` | column names in CSV and list modes |
| `.read file.sql` | run a file of SQL |
| `.import --csv data.csv t` | load a CSV into a table (see [import and export CSV](/sql-reference/how-to-import-and-export-csv)) |
| `.once out.csv` | send the next query's output to a file |
| `.timer on` | show how long each statement takes |
| `.eqp on` | show the query plan before each query |
| `.backup backup.db` | a consistent copy, even while in use |
| `.quit` | leave (or Ctrl+D) |

```text
$ sqlite3 shop.db
sqlite> .mode box
sqlite> SELECT id, name FROM customers LIMIT 2;
┌────┬──────────────┐
│ id │     name     │
├────┼──────────────┤
│ 1  │ Ada Lovelace │
│ 2  │ Alan Turing  │
└────┴──────────────┘
```

Run one query from a script with `sqlite3 shop.db "SELECT COUNT(*) FROM orders;"`.

## The PRAGMAs to set

A few settings are off by default for backward compatibility. Set them when each connection opens:

```sql
PRAGMA foreign_keys = ON;      -- enforce REFERENCES (per connection)
PRAGMA journal_mode = WAL;     -- better concurrency (stored in the file; set once)
PRAGMA busy_timeout = 5000;    -- wait up to 5 s for a lock instead of failing at once
PRAGMA synchronous = NORMAL;   -- with WAL: safe against app crashes, much faster commits
```

> [!PITFALL]
> `foreign_keys` is **off** in every new connection. A program that forgets it can insert orders for customers that don't exist, and nothing complains. Set it in the one function that opens connections.

## WAL mode

By default SQLite writes changes through a rollback journal, and a writer blocks readers. In **write-ahead log** mode, changes are appended to a `-wal` file next to the database, so readers keep reading the last committed state while one writer works. It's faster for most workloads and is what you want for anything with more than one connection. Keep the `-wal` and `-shm` files with the database; copy all three or use `.backup`.

## Types

A normal SQLite column accepts any value; its declared type is only a preference. `STRICT` tables (3.37+) make types real. Dates are text, Unix times or Julian days, with functions to convert. See [tables, types and constraints](/sql-reference/tables-types-and-constraints) and [functions and expressions](/sql-reference/functions-and-expressions).

Every ordinary table has a hidden 64-bit `rowid`; an `INTEGER PRIMARY KEY` column is that rowid under another name. Without `AUTOINCREMENT`, a deleted highest id can be reused; with it, ids only go up (at a small cost).

## Concurrency: what SQLite can and can't do

- Any number of readers at once.
- **One writer at a time** for the whole database. Writes are fast (thousands of small transactions per second with WAL), so this suits most websites, but not many processes writing heavily at once.
- Over a network file system (NFS, SMB), locking is unreliable: keep the file on a local disk.
- Start write transactions with `BEGIN IMMEDIATE` (see [transactions](/sql-reference/transactions)).

## Backups

Don't copy the file while a program has it open: you may copy half a transaction. Instead:

| Method | |
|---|---|
| `sqlite3 shop.db ".backup backup.db"` | the online backup API: consistent, works while in use |
| `sqlite3 shop.db "VACUUM INTO 'backup.db'"` | a consistent, compacted copy |
| `sqlite3 shop.db .dump > shop.sql` | SQL text that recreates everything; good for version control and moving between versions |
| Litestream and similar | continuous replication of the WAL to cloud storage |

`PRAGMA integrity_check;` checks a file for corruption (it prints `ok`). See [migrations and backups](/sql-reference/migrations-and-backups).

## Useful extras built in

- **JSON** functions and `->` / `->>` (see [JSON in SQL](/sql-reference/json)).
- **FTS5** full-text search: `CREATE VIRTUAL TABLE docs USING fts5(title, body);` then `WHERE docs MATCH 'sqlite AND wal'`.
- **Window functions**, CTEs, `RETURNING`, `UPSERT`, generated columns: all as in this reference.
- **R*Tree** for range and geographic lookups.

## When to choose something else

Reach for PostgreSQL (or another server database) when you need many concurrent writers, several application servers sharing one database over a network, fine-grained user permissions inside the database, or features like `LISTEN/NOTIFY`, row-level security or rich types. Until then, SQLite's single file is a real advantage: easy to back up, test, ship and inspect.

Next: [PostgreSQL](/sql-reference/postgresql).
