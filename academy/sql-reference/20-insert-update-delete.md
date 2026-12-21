---
title: Insert, update and delete
group: Changing data and schema
summary: INSERT with VALUES and SELECT, RETURNING, UPDATE with conditions and from other tables, DELETE, upserts with ON CONFLICT, and how not to change every row by accident.
---
Every example on this page changes the [sample database](/sql-reference/sample-database). The changes build on each other from top to bottom.

## INSERT

Name the columns, then give the values. Columns you leave out get their default (or NULL):

```sql
INSERT INTO customers (name, email, city, country, joined)
VALUES ('Katherine Johnson', 'katherine@example.com', 'Hampton', 'US', '2026-05-01');

SELECT id, name, city FROM customers WHERE id > 7 ORDER BY id;
```

```text
 id |        name       |   city
----+-------------------+---------
  8 | Barbara Liskov    | Boston
  9 | Katherine Johnson | Hampton
(2 rows)
```

The `id` was filled in for us (an identity column in PostgreSQL, an `INTEGER PRIMARY KEY` in SQLite). Several rows go in one statement by repeating the parentheses: `VALUES (...), (...), (...)`.

> [!TIP]
> Always list the columns. `INSERT INTO customers VALUES (...)` depends on the table's column order, and breaks (or worse, puts values in the wrong columns) when a column is added.

## RETURNING: see what you changed

Both engines (SQLite 3.35+) can return the rows a statement wrote, which saves a second query to find the new id:

```sql
INSERT INTO products (name, category, price)
VALUES ('Monitor arm', 'accessories', 64.00)
RETURNING id, name, stock;
```

```text
 id |     name    | stock
----+-------------+-------
 11 | Monitor arm |     0
(1 row)
```

`stock` came back as 0: the column's `DEFAULT`. `RETURNING` works on `UPDATE` and `DELETE` too.

## INSERT ... SELECT

Insert the result of a query. A restock list of everything that's sold out:

```sql
CREATE TABLE restock (product_id integer PRIMARY KEY, wanted integer NOT NULL);

INSERT INTO restock (product_id, wanted)
SELECT id, 10 FROM products WHERE stock = 0;

SELECT r.product_id, p.name, r.wanted FROM restock AS r JOIN products AS p ON p.id = r.product_id ORDER BY 1;
```

```text
 product_id |       name       | wanted
------------+------------------+--------
          3 | USB-C hub        |     10
         10 | Portable speaker |     10
         11 | Monitor arm      |     10
(3 rows)
```

## UPDATE

`SET` the new values for the rows `WHERE` picks. The right-hand side can use the row's current values:

```sql
UPDATE products
SET price = price * 0.9
WHERE category = 'audio'
RETURNING name, price;
```

```text
             name            | price
-----------------------------+--------
 Noise-cancelling headphones | 179.10
 Portable speaker            |  44.10
(2 rows)
```

> [!WARNING]
> An `UPDATE` or `DELETE` without `WHERE` changes **every row**. Before running one by hand, run it as a `SELECT` with the same `WHERE` and check the rows, or run it inside a transaction and look before you `COMMIT` (see [transactions](/sql-reference/transactions)).

Look what that did to the prices:

```sql
SELECT name, price FROM products WHERE category = 'audio' ORDER BY id;
```

```text
-- SQLite
             name            | price
-----------------------------+-------
 Noise-cancelling headphones | 179.1
 Portable speaker            |  44.1
(2 rows)

-- PostgreSQL
             name            | price
-----------------------------+--------
 Noise-cancelling headphones | 179.10
 Portable speaker            |  44.10
(2 rows)
```

The values agree, but they're stored differently. PostgreSQL's `numeric(8,2)` is an exact decimal with two places. SQLite's `REAL` is a binary floating-point number, and most decimal fractions can't be stored exactly in binary:

```sql
SELECT 0.1 + 0.2 = 0.3 AS exact;
```

```text
-- SQLite
 exact
-------
     0
(1 row)

-- PostgreSQL
 exact
-------
 true
(1 row)
```

PostgreSQL reads `0.1` as an exact `numeric`, so the sum is exactly 0.3. SQLite reads it as a float, and the sum is 0.30000000000000004. For money, use `numeric` in PostgreSQL and whole cents in an `INTEGER` column in SQLite.

## UPDATE from another table

Mark restocked products as back in stock, using the `restock` table. Both engines accept `UPDATE ... FROM` (SQLite 3.33+):

```sql
UPDATE products
SET stock = products.stock + r.wanted
FROM restock AS r
WHERE r.product_id = products.id;

SELECT name, stock FROM products WHERE id IN (SELECT product_id FROM restock) ORDER BY id;
```

```text
       name       | stock
------------------+-------
 USB-C hub        |    10
 Portable speaker |    10
 Monitor arm      |    10
(3 rows)
```

The portable older form uses a correlated subquery: `SET stock = stock + (SELECT wanted FROM restock WHERE product_id = products.id) WHERE id IN (SELECT product_id FROM restock)`.

## DELETE

```sql
DELETE FROM restock WHERE product_id = 11 RETURNING product_id, wanted;
```

```text
 product_id | wanted
------------+--------
         11 |     10
(1 row)
```

Foreign keys protect the rows other tables point to. Order 1 has items, so it can't go on its own:

```sql
DELETE FROM orders WHERE id = 1;
```

```text
-- SQLite
Error: FOREIGN KEY constraint failed
-- PostgreSQL
ERROR:  update or delete on table "orders" violates foreign key constraint "order_items_order_id_fkey" on table "order_items"
DETAIL:  Key (id)=(1) is still referenced from table "order_items".
```

Delete the children first, or declare the foreign key `ON DELETE CASCADE` so the database does it (see [tables, types and constraints](/sql-reference/tables-types-and-constraints)).

> [!NOTE]
> SQLite only enforces foreign keys after `PRAGMA foreign_keys = ON`, once per connection. It's off by default for backward compatibility. Turn it on in every program that opens the database.

## Upsert: insert or update

"Insert this row, or if one with the same key exists, update it instead" is `ON CONFLICT`, in both engines:

```sql
INSERT INTO restock (product_id, wanted) VALUES (3, 5), (8, 20)
ON CONFLICT (product_id) DO UPDATE SET wanted = restock.wanted + excluded.wanted;

SELECT product_id, wanted FROM restock ORDER BY product_id;
```

```text
 product_id | wanted
------------+--------
          3 |     15
          8 |     20
         10 |     10
(3 rows)
```

Product 3 was already in the list, so its `wanted` went from 10 to 15; product 8 wasn't, so it was inserted. `excluded` is the row that would have been inserted. `ON CONFLICT DO NOTHING` skips duplicates quietly. PostgreSQL also has the standard `MERGE` statement for bigger sync jobs.

## Deleting everything

`DELETE FROM restock;` removes every row (and fires triggers). PostgreSQL's `TRUNCATE restock;` does the same much faster on big tables; SQLite has no `TRUNCATE` but optimises a `DELETE` with no `WHERE`. `DROP TABLE restock;` removes the table itself.

Next: [transactions](/sql-reference/transactions), which make several changes succeed or fail together.
