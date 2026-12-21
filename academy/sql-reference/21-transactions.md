---
title: Transactions
group: Changing data and schema
summary: BEGIN, COMMIT and ROLLBACK, all-or-nothing changes, what happens on an error, savepoints, isolation levels, lost updates, and locking in SQLite and PostgreSQL.
---
A **transaction** groups statements so they take effect together or not at all. The classic case is taking stock out of the warehouse and recording the order: if one half fails, neither should happen.

## BEGIN, COMMIT, ROLLBACK

```sql
BEGIN;
UPDATE products SET stock = stock - 2 WHERE id = 1;
INSERT INTO orders (customer_id, ordered_at, status) VALUES (6, '2026-05-02 10:00:00', 'paid');
INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (13, 1, 2, 89.00);
COMMIT;

SELECT o.id, o.customer_id, p.name, p.stock
FROM orders AS o JOIN order_items AS i ON i.order_id = o.id JOIN products AS p ON p.id = i.product_id
WHERE o.id = 13;
```

```text
 id | customer_id |         name        | stock
----+-------------+---------------------+-------
 13 |           6 | Mechanical keyboard |    10
(1 row)
```

Until `COMMIT`, other connections don't see the changes, and `ROLLBACK` throws them all away:

```sql
BEGIN;
DELETE FROM order_items;
SELECT COUNT(*) AS items_inside FROM order_items;
ROLLBACK;

SELECT COUNT(*) AS items_after FROM order_items;
```

```text
 items_inside
--------------
            0
(1 row)

 items_after
-------------
          21
(1 row)
```

Without `BEGIN`, each statement is its own transaction and commits as soon as it finishes ("autocommit"). That's how both `sqlite3` and `psql` start, and how most drivers behave unless told otherwise (Python's `sqlite3` module is an exception with its own rules; see [querying from code](/sql-reference/how-to-query-from-code)).

## When a statement fails

The engines react differently to an error inside a transaction.

**PostgreSQL** marks the whole transaction as failed. Every later statement is refused until you `ROLLBACK`:

```sql
BEGIN;
UPDATE products SET stock = stock - 1 WHERE id = 2;
UPDATE products SET stock = stock - 100 WHERE id = 5;   -- breaks CHECK (stock >= 0)
```

```text
ERROR:  new row for relation "products" violates check constraint "products_stock_check"
DETAIL:  Failing row contains (5, Laptop stand, accessories, 34.99, -82).
```

```sql
UPDATE products SET stock = stock - 1 WHERE id = 3;
-- ERROR:  current transaction is aborted, commands ignored until end of transaction block
ROLLBACK;
```

**SQLite** fails only that statement. The transaction stays open with the earlier changes in it, and it's up to you to `ROLLBACK`:

```sql
BEGIN;
UPDATE products SET stock = stock - 1 WHERE id = 2;
UPDATE products SET stock = stock - 100 WHERE id = 5;
```

```text
Error: CHECK constraint failed: stock >= 0
```

> [!PITFALL]
> In SQLite, a program that catches the error and carries on will `COMMIT` the first `UPDATE` without the second: exactly the half-done change a transaction is meant to prevent. Always roll back when any statement in a transaction fails. Most drivers' "transaction" helpers (`with conn:` in Python, `using var tx` in C#) do that for you.

## Savepoints

A **savepoint** is a mark inside a transaction you can roll back to without losing everything:

```sql
BEGIN;
UPDATE products SET price = 79.00 WHERE id = 1;
SAVEPOINT before_mouse;
UPDATE products SET price = 0 WHERE id = 2;           -- oops
ROLLBACK TO SAVEPOINT before_mouse;
COMMIT;

SELECT id, name, price FROM products WHERE id IN (1, 2) ORDER BY id;
```

```text
 id |         name        | price
----+---------------------+-------
  1 | Mechanical keyboard | 79.00
  2 | Wireless mouse      | 24.50
(2 rows)
```

The keyboard's new price was kept; the mouse's mistake was undone. In PostgreSQL, a savepoint is also how you recover from an error without losing the whole transaction.

## Isolation: what other transactions see

Transactions running at the same time can see each other's work in different ways. The SQL standard names four **isolation levels**:

| Level | PostgreSQL | SQLite |
|---|---|---|
| Read uncommitted | treated as read committed | (not separate) |
| Read committed | the default: each statement sees data committed before it started | (not separate) |
| Repeatable read | the whole transaction sees one snapshot | (not separate) |
| Serializable | as if the transactions ran one after another; may fail with a serialization error you retry | always: one writer at a time |

Set it per transaction in PostgreSQL: `BEGIN ISOLATION LEVEL SERIALIZABLE;`.

## The lost update

Two people buy the last webcam at the same moment. Each program does "read the stock, subtract one, write it back":

```sql
-- session A                          -- session B
SELECT stock FROM products WHERE id = 8;      -- 1
                                      SELECT stock FROM products WHERE id = 8;   -- 1
UPDATE products SET stock = 0 WHERE id = 8;
                                      UPDATE products SET stock = 0 WHERE id = 8;
-- two webcams sold, one in stock
```

Under read committed, both succeed. The fixes, simplest first.

**Do it in one statement**, so the database checks and changes at once. Our webcam has 3 in stock, so this sells one and returns what's left:

```sql
UPDATE products SET stock = stock - 1 WHERE id = 8 AND stock >= 1 RETURNING stock;
```

```text
 stock
-------
     2
(1 row)
```

If it returns no row, the item was sold out, and the program tells the user. The `CHECK (stock >= 0)` constraint is a second line of defence.

**Lock the row** while deciding, in PostgreSQL: `SELECT stock FROM products WHERE id = 8 FOR UPDATE;` makes session B wait until A commits, and B then reads the new value.

**Use `SERIALIZABLE`** in PostgreSQL, and retry the whole transaction when it reports a serialization failure.

## Locking in SQLite

SQLite allows many readers but one writer for the whole database file. A plain `BEGIN` takes the write lock only at the first write, so two transactions that both read and then write can deadlock; one gets `database is locked` (SQLITE_BUSY).

- Start transactions that will write with `BEGIN IMMEDIATE`, which takes the write lock up front.
- Set a busy timeout (`PRAGMA busy_timeout = 5000;`, or your driver's timeout) so a connection waits for the lock instead of failing at once.
- Turn on write-ahead logging, `PRAGMA journal_mode = WAL;`, so readers don't block the writer or each other. It stays on for the file.

More in [SQLite](/sql-reference/sqlite).

## Rules of thumb

- Keep transactions short: never wait for a user or a network call with one open.
- Roll back on any error, then decide whether to retry.
- Put "check then change" in one statement, or lock the row.
- `DDL` (`CREATE`, `ALTER`, `DROP`) is transactional in both PostgreSQL and SQLite, which makes [migrations](/sql-reference/migrations-and-backups) safe to roll back; MySQL and Oracle commit DDL immediately.
