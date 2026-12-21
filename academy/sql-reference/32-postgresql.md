---
title: PostgreSQL
group: Databases and safety
summary: PostgreSQL in practice. Running a server, connecting with psql and its backslash commands, databases, schemas and roles, extensions, the types and features worth knowing, and keeping it healthy.
---
PostgreSQL is a database **server**: a program that owns the data files and that clients connect to over a network or a local socket. It's open source, follows the SQL standard closely, and has the richest feature set of the free databases. When an application outgrows a single SQLite file, it's the usual next step.

## Running one

| Where | How |
|---|---|
| macOS | Postgres.app, or `brew install postgresql@19` then `brew services start postgresql@19` |
| Linux | the distribution's packages (`apt install postgresql`), or the PostgreSQL project's own repositories for the newest version |
| Windows | the EDB installer from postgresql.org |
| anywhere with Docker | `docker run --name pg -e POSTGRES_PASSWORD=dev -p 5432:5432 -d postgres:19` |
| managed | every cloud has one (RDS, Cloud SQL, Azure Database for PostgreSQL, and many smaller providers) |

A major version comes out each autumn and is supported for five years. Upgrading between major versions needs `pg_upgrade` or a dump and restore; minor updates (19.1 to 19.2) are drop-in.

## psql

`psql` is the command-line client. `psql -h localhost -U postgres -d shop` connects; with no options it uses your login name and the local socket. Like the SQLite shell, it has its own commands, starting with a backslash:

| Command | Does |
|---|---|
| `\l` | list databases |
| `\c shop` | connect to another database |
| `\dt`, `\dv`, `\di` | list tables, views, indexes |
| `\d products` | describe a table: columns, indexes, constraints, references |
| `\df` | list functions |
| `\x` | expanded display, one column per line (for wide rows) |
| `\timing` | show how long each statement takes |
| `\copy t FROM 'file.csv' CSV HEADER` | load a CSV from your machine |
| `\i file.sql` | run a file |
| `\e` | edit the last query in your editor |
| `\?` / `\h SELECT` | help for psql / for an SQL command |
| `\q` | quit |

`\d` is the one you'll use most:

```text
shop=# \d products
                            Table "public.products"
  Column  |     Type     | Collation | Nullable |           Default
----------+--------------+-----------+----------+------------------------------
 id       | integer      |           | not null | generated always as identity
 name     | text         |           | not null |
 category | text         |           | not null |
 price    | numeric(8,2) |           | not null |
 stock    | integer      |           | not null | 0
Indexes:
    "products_pkey" PRIMARY KEY, btree (id)
    "products_name_key" UNIQUE CONSTRAINT, btree (name)
Check constraints:
    "products_price_check" CHECK (price >= 0::numeric)
    "products_stock_check" CHECK (stock >= 0)
Referenced by:
    TABLE "order_items" CONSTRAINT "order_items_product_id_fkey" FOREIGN KEY (product_id) REFERENCES products(id)
```

Statements end with `;`. A prompt of `shop-#` instead of `shop=#` means psql is waiting for the rest of a statement (often a missing `;` or an unclosed quote).

## Databases, schemas and roles

- A **server** (a "cluster") holds several **databases**. A connection is to one database; queries can't join across databases.
- A database holds **schemas**, namespaces for tables. Everything goes in `public` unless you say otherwise; `CREATE SCHEMA reporting;` then `reporting.daily_sales`.
- **Roles** are users and groups. Give each application its own role with only the rights it needs:

```sql
CREATE ROLE shop_app LOGIN PASSWORD 'use-a-secret-manager';
GRANT CONNECT ON DATABASE shop TO shop_app;
GRANT USAGE ON SCHEMA public TO shop_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO shop_app;
```

Connection strings look like `postgresql://shop_app:secret@localhost:5432/shop`. Keep passwords out of code: use environment variables, a `~/.pgpass` file, or your platform's secret store.

## Features worth knowing

| Feature | Example |
|---|---|
| real types | `date`, `timestamptz`, `interval`, `numeric`, `uuid`, `inet`, arrays (`text[]`), ranges (`tstzrange`) |
| `jsonb` | indexed JSON documents (see [JSON in SQL](/sql-reference/json)) |
| `RETURNING`, `ON CONFLICT`, `MERGE` | see [insert, update and delete](/sql-reference/insert-update-delete) |
| `generate_series` | rows from nothing: dates, numbers |
| `FILTER`, window functions, `LATERAL` | see [window functions](/sql-reference/window-functions) |
| full-text search | `to_tsvector('english', body) @@ to_tsquery('wal & sqlite')` |
| `LISTEN` / `NOTIFY` | simple messages between connections |
| row-level security | `CREATE POLICY` limits which rows each role sees |
| partitioning | split a huge table by date or key, queried as one |

**Extensions** add more: `CREATE EXTENSION pg_trgm;` (fuzzy text search), `pgcrypto`, `postgis` (geography), `pg_stat_statements` (query statistics, see [how to find slow queries](/sql-reference/how-to-find-slow-queries)), `pgvector` (vector similarity search).

## Keeping it healthy

- **VACUUM**: an `UPDATE` or `DELETE` leaves the old row version behind (that's how readers keep seeing a consistent snapshot). Autovacuum cleans these up in the background; leave it on. Tables that churn a lot may need it tuned.
- **ANALYZE**: refreshes the statistics the planner uses. Autovacuum does this too; run it by hand after loading a lot of data.
- **Connections** are relatively expensive (a process each). Use a pool: in your application's driver, or PgBouncer in front of the server.
- **Backups**: `pg_dump` for logical backups, plus continuous archiving for point-in-time recovery. See [migrations and backups](/sql-reference/migrations-and-backups).
- **Logs**: `log_min_duration_statement = 500ms` logs every query slower than half a second.

## SQLite or PostgreSQL?

| | SQLite | PostgreSQL |
|---|---|---|
| setup | none: a file | a server to run, update and back up |
| concurrent writers | one at a time | many |
| clients on other machines | no | yes |
| types | flexible (or STRICT) | strict and rich |
| users and permissions | the file's permissions | roles, grants, row-level security |
| best for | apps, tools, tests, small to medium sites, analysis | multi-user systems, several app servers, heavy writes |

Everything in the querying pages of this reference works in both. Start with whichever your project needs; the SQL you learn carries over.
