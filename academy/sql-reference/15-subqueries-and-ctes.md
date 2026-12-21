---
title: Subqueries and CTEs
group: Querying
summary: Scalar, IN and EXISTS subqueries, correlated subqueries, subqueries in FROM, WITH (common table expressions) for readable steps, and recursive CTEs for trees.
---
A query's result is a table, so queries can be used inside other queries.

## A subquery that returns one value

Products dearer than average:

```sql
SELECT name, price
FROM products
WHERE price > (SELECT AVG(price) FROM products)
ORDER BY price DESC;
```

```text
             name            | price
-----------------------------+--------
 27-inch monitor             | 249.00
 Noise-cancelling headphones | 199.00
 Mechanical keyboard         |  89.00
(3 rows)
```

The inner query runs, returns one number, and the outer query uses it like a constant. A **scalar** subquery must return one row and one column; more than one row is an error.

## IN and EXISTS

Customers who have ordered something from the audio category:

```sql
SELECT name
FROM customers
WHERE id IN (
    SELECT o.customer_id
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    JOIN products AS p ON p.id = i.product_id
    WHERE p.category = 'audio'
)
ORDER BY name;
```

```text
      name
----------------
 Ada Lovelace
 Barbara Liskov
 Ken Thompson
(3 rows)
```

`EXISTS` asks "is there at least one matching row?" and is often clearer when the subquery depends on the outer row:

```sql
SELECT c.name
FROM customers AS c
WHERE EXISTS (
    SELECT 1 FROM orders AS o
    WHERE o.customer_id = c.id AND o.status = 'cancelled'
);
```

```text
     name
--------------
 Grace Hopper
(1 row)
```

The subquery mentions `c.id` from the outer query: it's **correlated**, so conceptually it runs once per customer. Modern planners turn `IN` and `EXISTS` into joins, so pick whichever reads better.

## Subqueries in SELECT

A correlated scalar subquery can add a computed column:

```sql
SELECT c.name,
       (SELECT MAX(o.ordered_at) FROM orders AS o WHERE o.customer_id = c.id) AS last_order
FROM customers AS c
ORDER BY last_order DESC NULLS LAST
LIMIT 4;
```

```text
      name      |      last_order
----------------+---------------------
 Linus Torvalds | 2026-04-22 17:35:00
 Barbara Liskov | 2026-04-21 12:00:00
 Ada Lovelace   | 2026-04-15 07:30:00
 Ken Thompson   | 2026-04-02 22:48:00
(4 rows)
```

Fine for a handful of rows; for big tables, a join with `GROUP BY` is usually faster.

## Subqueries in FROM

A subquery in `FROM` (a **derived table**) must have an alias:

```sql
SELECT status, ROUND(AVG(total), 2) AS avg_total
FROM (
    SELECT o.id, o.status, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    GROUP BY o.id, o.status
) AS t
GROUP BY status
ORDER BY status;
```

```text
   status  | avg_total
-----------+-----------
 cancelled |     79.98
 paid      |    263.16
 pending   |    199.00
 shipped   |    120.48
(4 rows)
```

## WITH: common table expressions

The same query with a **CTE**: give the subquery a name at the top, then use it like a table. Long queries become a readable series of steps:

```sql
WITH order_totals AS (
    SELECT o.id, o.customer_id, o.status, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    GROUP BY o.id, o.customer_id, o.status
),
big_spenders AS (
    SELECT customer_id, SUM(total) AS spent
    FROM order_totals
    WHERE status <> 'cancelled'
    GROUP BY customer_id
    HAVING SUM(total) > 250
)
SELECT c.name, b.spent
FROM big_spenders AS b
JOIN customers AS c ON c.id = b.customer_id
ORDER BY b.spent DESC;
```

```text
        name       | spent
-------------------+--------
 Margaret Hamilton | 583.00
 Ada Lovelace      | 367.47
 Alan Turing       | 298.00
 Linus Torvalds    | 265.46
(4 rows)
```

Each CTE can use the ones before it. Think of them as variables for tables.

## Recursive CTEs: walking a tree

The staff table is a tree: everyone has a manager except the CEO. A **recursive** CTE starts from some rows (the anchor), then repeatedly joins to find the next level, until no new rows appear:

```sql
WITH RECURSIVE chain AS (
    SELECT id, name, manager_id, 0 AS depth, name AS path
    FROM staff
    WHERE manager_id IS NULL                       -- the anchor: the CEO
    UNION ALL
    SELECT s.id, s.name, s.manager_id, c.depth + 1, c.path || ' > ' || s.name
    FROM staff AS s
    JOIN chain AS c ON s.manager_id = c.id         -- the next level down
)
SELECT depth, path FROM chain ORDER BY path;
```

```text
 depth |                       path
-------+-------------------------------------------------
     0 | Sam Rivera
     1 | Sam Rivera > Priya Shah
     2 | Sam Rivera > Priya Shah > Mei Chen
     3 | Sam Rivera > Priya Shah > Mei Chen > Aisha Khan
     3 | Sam Rivera > Priya Shah > Mei Chen > Jonas Berg
     2 | Sam Rivera > Priya Shah > Omar Haddad
     1 | Sam Rivera > Tom Becker
     2 | Sam Rivera > Tom Becker > Leo Martins
     2 | Sam Rivera > Tom Becker > Nora Quinn
(9 rows)
```

The same pattern walks category trees, folder structures, bill-of-materials, and graphs (with a depth limit or a visited list, so a cycle can't loop forever). It can also generate rows:

```sql
WITH RECURSIVE days(d) AS (
    SELECT DATE '2026-03-01'
    UNION ALL
    SELECT d + 1 FROM days WHERE d < DATE '2026-03-05'
)
SELECT d FROM days;
```

```text
     d
------------
 2026-03-01
 2026-03-02
 2026-03-03
 2026-03-04
 2026-03-05
(5 rows)
```

Date arithmetic is one of the places the dialects differ. PostgreSQL adds days to a `date` with `+`; SQLite keeps dates as text and moves them with `date()`:

```sql
WITH RECURSIVE days(d) AS (
    SELECT '2026-03-01'
    UNION ALL
    SELECT date(d, '+1 day') FROM days WHERE d < '2026-03-05'
)
SELECT d FROM days;
```

```text
     d
------------
 2026-03-01
 2026-03-02
 2026-03-03
 2026-03-04
 2026-03-05
(5 rows)
```

(PostgreSQL also has `generate_series(DATE '2026-03-01', DATE '2026-03-05', INTERVAL '1 day')` for exactly this.)

## Which to use?

| Need | Use |
|---|---|
| one value to compare with | a scalar subquery |
| "is in this list" / "has a matching row" | `IN` / `EXISTS` |
| "has no matching row" | `NOT EXISTS` (not `NOT IN`) |
| an intermediate result, used once | a subquery in `FROM`, or a CTE |
| several steps, or the same step used twice | CTEs |
| trees and sequences | `WITH RECURSIVE` |
