---
title: Tables, types and constraints
group: Changing data and schema
summary: CREATE TABLE, choosing column types in SQLite and PostgreSQL, NOT NULL, UNIQUE, CHECK, primary and foreign keys, ON DELETE, defaults, generated columns, ALTER TABLE and STRICT tables.
---
A table's definition is a promise about its data. The more the database enforces, the fewer bad rows your programs have to cope with later.

## CREATE TABLE

A table of product reviews, with most kinds of constraint:

```sql
CREATE TABLE reviews (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id  integer NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    customer_id integer NOT NULL REFERENCES customers(id),
    stars       integer NOT NULL CHECK (stars BETWEEN 1 AND 5),
    body        text    NOT NULL DEFAULT '',
    written_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (product_id, customer_id)          -- one review per customer per product
);
```

The SQLite version, as a `STRICT` table:

```sql
CREATE TABLE reviews (
    id          INTEGER PRIMARY KEY,
    product_id  INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    stars       INTEGER NOT NULL CHECK (stars BETWEEN 1 AND 5),
    body        TEXT    NOT NULL DEFAULT '',
    written_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (product_id, customer_id)
) STRICT;
```

Every constraint turns a class of bug into an error at the moment of the bad write:

```sql
INSERT INTO reviews (product_id, customer_id, stars, body) VALUES (1, 1, 5, 'Clicky.');
INSERT INTO reviews (product_id, customer_id, stars) VALUES (4, 1, 4);
SELECT id, product_id, customer_id, stars, body FROM reviews ORDER BY id;
```

```text
 id | product_id | customer_id | stars |   body
----+------------+-------------+-------+---------
  1 |          1 |           1 |     5 | Clicky.
  2 |          4 |           1 |     4 |
(2 rows)
```

```sql
INSERT INTO reviews (product_id, customer_id, stars, written_at) VALUES (2, 1, 6, '2026-05-03 10:00:00+00');
```

```text
-- SQLite
Error: CHECK constraint failed: stars BETWEEN 1 AND 5
-- PostgreSQL
ERROR:  new row for relation "reviews" violates check constraint "reviews_stars_check"
DETAIL:  Failing row contains (3, 2, 1, 6, , 2026-05-03 10:00:00+00).
```

```sql
INSERT INTO reviews (product_id, customer_id, stars) VALUES (1, 1, 3);
```

```text
-- SQLite
Error: UNIQUE constraint failed: reviews.product_id, reviews.customer_id
-- PostgreSQL
ERROR:  duplicate key value violates unique constraint "reviews_product_id_customer_id_key"
DETAIL:  Key (product_id, customer_id)=(1, 1) already exists.
```

```sql
INSERT INTO reviews (product_id, customer_id, stars) VALUES (99, 1, 3);
```

```text
-- SQLite
Error: FOREIGN KEY constraint failed
-- PostgreSQL
ERROR:  insert or update on table "reviews" violates foreign key constraint "reviews_product_id_fkey"
DETAIL:  Key (product_id)=(99) is not present in table "products".
```

## The constraints

| Constraint | Means |
|---|---|
| `NOT NULL` | a value is required |
| `UNIQUE` | no two rows share the value (NULLs don't count as equal, so several NULLs are allowed) |
| `PRIMARY KEY` | the row's identity: unique and not null, one per table |
| `REFERENCES t(col)` | a **foreign key**: the value must exist in `t` |
| `CHECK (expr)` | the expression must not be false |
| `DEFAULT expr` | the value when an insert leaves the column out |

Name constraints you'll want to recognise in error messages: `CONSTRAINT stars_range CHECK (stars BETWEEN 1 AND 5)`.

## ON DELETE: when the parent goes

A foreign key says what happens to child rows when the row they point to is deleted:

| Action | Child rows |
|---|---|
| `NO ACTION` / `RESTRICT` (default) | the delete fails |
| `CASCADE` | deleted too |
| `SET NULL` | the column becomes NULL |
| `SET DEFAULT` | the column gets its default |

Reviews cascade, so deleting a product takes its reviews with it. Here's a product with a review but no orders:

```sql
INSERT INTO products (name, category, price) VALUES ('Mouse mat', 'accessories', 12.00);
INSERT INTO reviews (product_id, customer_id, stars) VALUES (11, 2, 2);
DELETE FROM products WHERE id = 11;
SELECT COUNT(*) AS reviews_left FROM reviews;
```

```text
 reviews_left
--------------
            2
(1 row)
```

The same `ON UPDATE` actions exist for key changes, but keys that never change make them unnecessary.

## Choosing types

| Data | PostgreSQL | SQLite (STRICT) |
|---|---|---|
| whole numbers | `integer`, `bigint` for big counters and ids | `INTEGER` (up to 64-bit) |
| money, exact decimals | `numeric(10,2)` | `INTEGER` cents |
| measurements | `double precision` | `REAL` |
| text | `text` (`varchar(n)` only if the limit is a real rule) | `TEXT` |
| true/false | `boolean` | `INTEGER` 0/1 (`TRUE`/`FALSE` are 1/0) |
| date | `date` | `TEXT` `'YYYY-MM-DD'` |
| moment in time | `timestamptz` | `TEXT` ISO 8601 in UTC, or `INTEGER` Unix seconds |
| bytes | `bytea` | `BLOB` |
| JSON | `jsonb` | `TEXT` with the [JSON functions](/sql-reference/json) |
| unique id from outside | `uuid` | `TEXT` or `BLOB` |

## SQLite's flexible typing

Without `STRICT`, a SQLite column's type is only a preference (its **affinity**). Any value goes in any column:

```sql
CREATE TABLE loose (n integer);
INSERT INTO loose VALUES (1), ('2'), ('three'), (4.5);
SELECT n, typeof(n) FROM loose;
```

```text
   n   | typeof(n)
-------+-----------
 1     | integer
 2     | integer
 three | text
 4.5   | real
(4 rows)
```

`'2'` was converted to an integer, but `'three'` and `4.5` were stored as they came. A `STRICT` table (SQLite 3.37+) refuses them, as PostgreSQL would:

```sql
CREATE TABLE tight (n INTEGER) STRICT;
INSERT INTO tight VALUES ('three');
```

```text
Error: cannot store TEXT value in INTEGER column tight.n
```

STRICT tables accept only `INTEGER`, `REAL`, `TEXT`, `BLOB` and `ANY` as column types. Use them for new SQLite tables.

## Generated columns

A column computed from others, kept up to date by the database (PostgreSQL 12+, SQLite 3.31+):

```sql
ALTER TABLE order_items ADD COLUMN line_total numeric(10,2)
    GENERATED ALWAYS AS (qty * unit_price) STORED;
SELECT order_id, product_id, qty, unit_price, line_total FROM order_items WHERE order_id = 7 ORDER BY product_id;
```

```text
 order_id | product_id | qty | unit_price | line_total
----------+------------+-----+------------+------------
        7 |          1 |   1 |      85.00 |      85.00
        7 |          4 |   2 |     249.00 |     498.00
(2 rows)
```

SQLite can only add `VIRTUAL` generated columns with `ALTER TABLE` (computed when read):

```sql
ALTER TABLE order_items ADD COLUMN line_total REAL
    GENERATED ALWAYS AS (qty * unit_price) VIRTUAL;
SELECT order_id, product_id, qty, unit_price, line_total FROM order_items WHERE order_id = 7 ORDER BY product_id;
```

```text
 order_id | product_id | qty | unit_price | line_total
----------+------------+-----+------------+------------
        7 |          1 |   1 |       85.0 |       85.0
        7 |          4 |   2 |      249.0 |      498.0
(2 rows)
```

## ALTER TABLE

| Change | PostgreSQL | SQLite |
|---|---|---|
| add a column | `ADD COLUMN` | `ADD COLUMN` (some limits: no `PRIMARY KEY`, `UNIQUE`, or non-constant default) |
| rename a column or table | `RENAME COLUMN`, `RENAME TO` | same |
| drop a column | `DROP COLUMN` | `DROP COLUMN` (3.35+, not if it's indexed or in a constraint) |
| change a type, add a constraint | `ALTER COLUMN ... TYPE`, `ADD CONSTRAINT` | not supported: create a new table, copy, drop, rename |

```sql
ALTER TABLE customers ADD COLUMN phone text;
UPDATE customers SET phone = '+1 555 0100' WHERE id = 3;
SELECT id, name, phone FROM customers WHERE id <= 3 ORDER BY id;
```

```text
 id |     name     |    phone
----+--------------+-------------
  1 | Ada Lovelace | NULL
  2 | Alan Turing  | NULL
  3 | Grace Hopper | +1 555 0100
(3 rows)
```

Adding a `NOT NULL` column to a table with rows needs a `DEFAULT`, or there's nothing to put in the existing rows:

```sql
ALTER TABLE customers ADD COLUMN tier text NOT NULL;
```

```text
-- SQLite
Error: Cannot add a NOT NULL column with default value NULL
-- PostgreSQL
ERROR:  column "tier" of relation "customers" contains null values
```

The SQLite "rebuild the table" recipe, and how to change a busy PostgreSQL table without locking it for long, are in [migrations and backups](/sql-reference/migrations-and-backups).

Next: [schema design](/sql-reference/schema-design), deciding what the tables should be.
