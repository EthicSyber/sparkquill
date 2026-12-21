---
title: Migrations and backups
group: Databases and safety
summary: Changing a live schema safely with numbered migration files, the SQLite table-rebuild recipe, PostgreSQL changes that don't lock busy tables, and backups you have actually restored.
---
A schema changes as the application grows. A **migration** is one change, written down as a script, so every copy of the database (your laptop, the test server, production) goes through the same steps in the same order.

## Migration files

Keep them in the repository, numbered, and never edit one that has run anywhere else:

```text
migrations/
  0001_create_customers.sql
  0002_create_products_and_orders.sql
  0003_add_customer_phone.sql
  0004_products_price_in_cents.sql
```

The database records which have run. A table works everywhere:

```sql
CREATE TABLE IF NOT EXISTS schema_migrations (
    version    text PRIMARY KEY,
    applied_at timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

A runner lists the files, skips the versions already in the table, and runs each new one **in a transaction** together with its `INSERT INTO schema_migrations`, so a failed migration leaves nothing half-done. (SQLite programs often use `PRAGMA user_version`, a free integer in the file header, instead of a table.)

Frameworks do this for you: EF Core migrations (see [the ASP.NET track](/tracks/aspnet/a09-relationships-and-queries)), Alembic for Python, `sqlx migrate` and refinery for Rust, Flyway and Liquibase for anything. They all follow the same idea.

> [!TIP]
> Make each migration small and do one thing. "Add a column" and "fill it" and "make it NOT NULL" as three steps are easier to review, run and undo than one big script.

## Changes that are easy, and changes that aren't

| Change | Risk |
|---|---|
| add a table, a nullable column, an index | low |
| add a `NOT NULL` column | needs a `DEFAULT`, or add nullable, fill, then set `NOT NULL` |
| rename a column or table | breaks running code that uses the old name: add new, copy, switch code, drop old |
| change a type | rewrites the table; may fail on existing data |
| drop a column or table | irreversible without a backup; deploy code that stops using it first |

The safe pattern for anything that running code depends on is **expand, then contract**: add the new thing alongside the old, release code that writes both and reads the new, back-fill old rows, then remove the old thing in a later release.

## The SQLite table rebuild

SQLite's `ALTER TABLE` can add, rename and drop columns, but not change a type or a constraint. For that, build a new table and swap it in. Converting `products.price` from `REAL` to whole cents:

```sql
PRAGMA foreign_keys = OFF;
BEGIN;
CREATE TABLE products_new (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    category    TEXT NOT NULL,
    price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
    stock       INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0)
) STRICT;
INSERT INTO products_new (id, name, category, price_cents, stock)
SELECT id, name, category, CAST(round(price * 100) AS INTEGER), stock FROM products;
DROP TABLE products;
ALTER TABLE products_new RENAME TO products;
PRAGMA foreign_key_check;
COMMIT;
PRAGMA foreign_keys = ON;
```

- `foreign_keys` must be switched off **outside** the transaction (the pragma does nothing inside one), so the `DROP` doesn't trip over `order_items`.
- `PRAGMA foreign_key_check;` lists any broken references before you commit. It should print nothing.
- Recreate any indexes, triggers and views that belonged to the old table: `.schema products` before you start shows them.
- Then update the code that used `price`.

## PostgreSQL changes on a busy table

Most `ALTER TABLE` forms take a lock that blocks every read and write of the table while they run. On a big, busy table, that's an outage. The safe versions:

| Instead of | Use |
|---|---|
| `CREATE INDEX` (blocks writes while it builds) | `CREATE INDEX CONCURRENTLY` (not inside a transaction) |
| `ADD CONSTRAINT ... FOREIGN KEY` / `CHECK` (checks every row under lock) | `ADD CONSTRAINT ... NOT VALID`, then `VALIDATE CONSTRAINT` separately |
| `ALTER COLUMN ... TYPE` (rewrites the table) | a new column, back-filled in batches, then a switch |
| `ADD COLUMN ... DEFAULT gen_random_uuid()` (a volatile default rewrites the table) | constant and stable defaults (`0`, `now()`) are instant (PostgreSQL 11+); otherwise add, then back-fill |

Set `SET lock_timeout = '5s';` at the start of a migration, so if it has to wait for a lock it fails quickly instead of queueing every other query behind it.

## Backups

A backup you haven't restored is a hope, not a backup. Test the restore.

**SQLite**: a consistent copy while in use with `sqlite3 shop.db ".backup shop-2026-12-21.db"` or `VACUUM INTO`; SQL text with `.dump`. See [SQLite](/sql-reference/sqlite).

**PostgreSQL**: `pg_dump` writes a consistent snapshot of one database while it's in use:

```text
pg_dump -Fc -d shop -f shop.dump            # custom format: compressed, restore selectively
createdb shop_restored
pg_restore -d shop_restored shop.dump       # restore into an empty database
pg_dump -d shop --schema-only > schema.sql  # just the CREATE statements
pg_dumpall --globals-only > roles.sql       # roles and other server-wide settings
```

For larger systems, **continuous archiving** (base backups plus the write-ahead log, with tools such as pgBackRest or Barman, or a managed service's built-in backups) allows **point-in-time recovery**: restoring to the moment before someone ran a bad `DELETE`.

A backup plan answers:

- **How much data can we lose?** A nightly dump loses up to a day; WAL archiving loses seconds.
- **How long can a restore take?** Time it.
- **Where are the copies?** Not only on the same server or in the same account. Keep at least one off-site and one that can't be deleted by the credentials the application uses.
- **Are they encrypted?** Backups contain everything the database does, including personal data.

## Before running a migration on production

1. Run it against a recent copy of production data, and time it.
2. Take a backup (or check last night's restored cleanly).
3. Check it's in a transaction, or plan how to undo it.
4. Watch the error rate and slow-query log afterwards.
