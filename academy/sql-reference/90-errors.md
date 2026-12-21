---
title: Errors
group: Troubleshooting
summary: The error messages you'll meet most in SQLite and PostgreSQL, what each one means, and how to fix it. Every message here was produced by running the statement shown.
---
Each entry shows the statement, the real message from both engines, and the fix. Search this page for a phrase from your error.

## The table or column doesn't exist

```sql
SELECT * FROM customer;
```

```text
-- SQLite
Error: no such table: customer
-- PostgreSQL
ERROR:  relation "customer" does not exist
```

A typo (`customer` for `customers`), the wrong database file or schema, or a migration that hasn't run. In psql, `\dt` lists the tables; in the SQLite shell, `.tables`. Note SQLite will happily **create** an empty database if you open a file name that doesn't exist, so a typo in the path gives "no such table" too.

```sql
SELECT name, emial FROM customers;
```

```text
-- SQLite
Error: no such column: emial
-- PostgreSQL
ERROR:  column "emial" does not exist
HINT:  Perhaps you meant to reference the column "customers.email".
```

## Double quotes are for names

```sql
SELECT * FROM customers WHERE name = "Ada Lovelace";
```

```text
ERROR:  column "Ada Lovelace" does not exist
```

In SQL, `'single quotes'` make a string and `"double quotes"` name a column or table, so PostgreSQL looked for a column called `Ada Lovelace`. SQLite runs the same query without complaint: for compatibility with old code, when a double-quoted word isn't a column it treats it as a string. That hides the bug until the word happens to be a column name:

```sql
SELECT COUNT(*) AS matches FROM customers WHERE name = "name";
```

```text
 matches
---------
       8
(1 row)
```

That compared the `name` column with itself, so every row matched. Always use single quotes for text. (SQLite can be built to refuse double-quoted strings, with the `SQLITE_DQS=0` option.)

## Ambiguous column

```sql
SELECT id, name FROM orders JOIN customers ON customers.id = orders.customer_id;
```

```text
-- SQLite
Error: ambiguous column name: id
-- PostgreSQL
ERROR:  column reference "id" is ambiguous
```

Both tables have an `id`. Qualify every column in a join with its table or alias: `o.id`, `c.name` (see [joins](/sql-reference/joins)).

## Must appear in GROUP BY

```sql
SELECT category, name, COUNT(*) FROM products GROUP BY category;
```

```text
ERROR:  column "products.name" must appear in the GROUP BY clause or be used in an aggregate function
```

Each group returns one row, so every selected column must be grouped or aggregated. SQLite allows this query and picks a `name` from some row of the group, which is rarely what you want. See [aggregates and GROUP BY](/sql-reference/aggregates-and-group-by).

## Aggregates aren't allowed in WHERE

```sql
SELECT category FROM products WHERE COUNT(*) > 2 GROUP BY category;
```

```text
-- SQLite
Error: misuse of aggregate: COUNT()
-- PostgreSQL
ERROR:  aggregate functions are not allowed in WHERE
```

`WHERE` filters rows before grouping; conditions on groups go in `HAVING COUNT(*) > 2`.

## Syntax error

```sql
SELECT name, FROM customers;
```

```text
-- SQLite
Error: near "FROM": syntax error
-- PostgreSQL
ERROR:  syntax error at or near "FROM"
```

The engine points at the word where it gave up, which is often just **after** the real mistake: here, the comma before `FROM`. Also look for a missing comma between columns, a missing closing parenthesis or quote, or a reserved word used as a name (`order`, `user`, `group`: quote it as `"order"`, or better, rename it).

## Duplicate key

```sql
INSERT INTO customers (name, email, country, joined) VALUES ('Ada Again', 'ada@example.com', 'UK', '2026-05-01');
```

```text
-- SQLite
Error: UNIQUE constraint failed: customers.email
-- PostgreSQL
ERROR:  duplicate key value violates unique constraint "customers_email_key"
DETAIL:  Key (email)=(ada@example.com) already exists.
```

A `UNIQUE` or `PRIMARY KEY` constraint stopped a second row with the same value. Check first, use `ON CONFLICT` to update or skip (see [insert, update and delete](/sql-reference/insert-update-delete)), or report "that email is already registered" to the user.

## NOT NULL

```sql
INSERT INTO customers (name, country, joined) VALUES ('No Email', 'US', '2026-05-01');
```

```text
-- SQLite
Error: NOT NULL constraint failed: customers.email
-- PostgreSQL
ERROR:  null value in column "email" of relation "customers" violates not-null constraint
DETAIL:  Failing row contains (10, No Email, null, null, US, 2026-05-01).
```

A required column was left out (so it got NULL). Supply it, or give the column a `DEFAULT`.

## Foreign key

```sql
INSERT INTO orders (customer_id, ordered_at, status) VALUES (42, '2026-05-01 10:00:00', 'paid');
```

```text
-- SQLite
Error: FOREIGN KEY constraint failed
-- PostgreSQL
ERROR:  insert or update on table "orders" violates foreign key constraint "orders_customer_id_fkey"
DETAIL:  Key (customer_id)=(42) is not present in table "customers".
```

The referenced row doesn't exist (or, on `DELETE`, other rows still point at the one you're deleting). SQLite's message doesn't say which key: run `PRAGMA foreign_key_check;` to list the broken references. And if SQLite **doesn't** complain when it should, `PRAGMA foreign_keys = ON` was never run on that connection.

## CHECK constraint

```sql
UPDATE products SET stock = stock - 50 WHERE id = 1;
```

```text
-- SQLite
Error: CHECK constraint failed: stock >= 0
-- PostgreSQL
ERROR:  new row for relation "products" violates check constraint "products_stock_check"
DETAIL:  Failing row contains (1, Mechanical keyboard, peripherals, 89.00, -38).
```

The new row breaks a rule in the table definition. The message names the constraint (PostgreSQL) or its expression (SQLite).

## A subquery returned more than one row

```sql
SELECT name FROM customers WHERE id = (SELECT customer_id FROM orders WHERE status = 'paid');
```

```text
ERROR:  more than one row returned by a subquery used as an expression
```

`=` needs exactly one value. Use `IN (...)` if several are fine, or fix the subquery so it can only return one. SQLite doesn't complain: it silently uses the first row, which hides the bug.

## Comparing different types

```sql
SELECT * FROM orders WHERE customer_id = '1' || '';
```

```text
ERROR:  operator does not exist: integer = text
HINT:  No operator matches the given name and argument types. You might need to add explicit type casts.
```

PostgreSQL won't compare an integer with text without a cast. Usually the fix is in the program: send the parameter as a number, not a string. SQLite converts quietly instead.

## Invalid input for a type

```sql
INSERT INTO orders (customer_id, ordered_at, status) VALUES (1, '31/04/2026', 'paid');
```

```text
ERROR:  date/time field value out of range: "31/04/2026"
HINT:  Perhaps you need a different "datestyle" setting.
```

Dates should be ISO 8601: `'2026-04-30'`. SQLite stores any text you give it, so bad dates only show up later as wrong sort orders and failed date maths: validate in the program.

## Division by zero

```sql
SELECT 10 / 0 AS result;
```

```text
 result
--------
 NULL
(1 row)
```

```sql
SELECT 10 / 0 AS result;
```

```text
ERROR:  division by zero
```

PostgreSQL raises an error; SQLite returns NULL. Guard with `NULLIF(divisor, 0)`, which gives NULL in both.

## Current transaction is aborted

```sql
BEGIN;
SELECT * FROM no_such_table;
SELECT 1;
```

```text
ERROR:  relation "no_such_table" does not exist
```

Shown here is the first error; the `SELECT 1` after it then fails with `current transaction is aborted, commands ignored until end of transaction block`. After any error inside a PostgreSQL transaction, every statement is refused until `ROLLBACK`. Look further up the log for the **first** error: that's the real one. See [transactions](/sql-reference/transactions).

## database is locked

SQLite's `database is locked` (`SQLITE_BUSY`) means another connection holds the write lock. Fixes, in order: set a busy timeout so connections wait (`PRAGMA busy_timeout = 5000;`), turn on `PRAGMA journal_mode = WAL;`, keep write transactions short, start them with `BEGIN IMMEDIATE`, and make sure no forgotten connection or open DB browser has an uncommitted transaction. See [SQLite](/sql-reference/sqlite).

## Other messages, briefly

| Message | Meaning |
|---|---|
| `attempt to write a readonly database` | file or folder permissions: SQLite also needs to write the `-journal` / `-wal` file next to it |
| `permission denied for table orders` | the PostgreSQL role lacks a `GRANT` |
| `password authentication failed for user` | wrong password, or `pg_hba.conf` expects another method |
| `connection refused` / `could not connect to server` | PostgreSQL isn't running, or it's on another host or port |
| `too many connections` | use a connection pool; find code that doesn't close connections |
| `deadlock detected` | two transactions locked rows in opposite orders; retry, and update rows in a consistent order |
| `could not serialize access` | a `SERIALIZABLE` conflict: retry the transaction |
| `value too long for type character varying(n)` | the text is longer than the column allows |
| `numeric field overflow` | the number doesn't fit `numeric(p,s)` |
