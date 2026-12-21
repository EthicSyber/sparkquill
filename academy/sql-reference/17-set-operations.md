---
title: Set operations
group: Querying
summary: UNION and UNION ALL, INTERSECT and EXCEPT, the rules for combining results, and when a join or EXISTS is the better tool.
---
A join puts tables side by side. A **set operation** stacks two results on top of each other, or compares them row by row. Both sides must have the same number of columns, with compatible types; the column names come from the first query.

## UNION and UNION ALL

The UK customers' cities, plus every customer city starting with B:

```sql
SELECT city FROM customers WHERE country = 'UK'
UNION
SELECT city FROM customers WHERE city LIKE 'B%'
ORDER BY city;
```

```text
    city
------------
 Berkeley
 Boston
 London
 Manchester
(4 rows)
```

`UNION` removes duplicate rows (Boston appears twice in the data, once in the result). `UNION ALL` keeps every row and skips the work of finding duplicates:

```sql
SELECT city FROM customers WHERE country = 'UK'
UNION ALL
SELECT city FROM customers WHERE city LIKE 'B%'
ORDER BY city;
```

```text
    city
------------
 Berkeley
 Boston
 Boston
 London
 Manchester
(5 rows)
```

> [!TIP]
> Use `UNION ALL` unless you need duplicates removed. Removing them means sorting or hashing the whole result, and on big tables that's the slow part.

A common use is one list built from different tables, with a label column saying where each row came from:

```sql
SELECT 'customer' AS kind, name FROM customers WHERE name LIKE 'A%'
UNION ALL
SELECT 'staff', name FROM staff WHERE name LIKE 'A%'
ORDER BY kind, name;
```

```text
   kind   |     name
----------+--------------
 customer | Ada Lovelace
 customer | Alan Turing
 staff    | Aisha Khan
(3 rows)
```

The `ORDER BY` at the end sorts the combined result, not the last query. To sort or limit one side on its own, wrap it in a subquery.

## INTERSECT: in both

Products that were ordered in January **and** in April:

```sql
SELECT i.product_id FROM order_items AS i JOIN orders AS o ON o.id = i.order_id
WHERE o.ordered_at >= '2026-01-01' AND o.ordered_at < '2026-02-01'
INTERSECT
SELECT i.product_id FROM order_items AS i JOIN orders AS o ON o.id = i.order_id
WHERE o.ordered_at >= '2026-04-01' AND o.ordered_at < '2026-05-01'
ORDER BY product_id;
```

```text
 product_id
------------
          1
          9
(2 rows)
```

## EXCEPT: in the first, not the second

Products ordered in the first quarter but not since:

```sql
SELECT p.name FROM products AS p
JOIN order_items AS i ON i.product_id = p.id
JOIN orders AS o ON o.id = i.order_id
WHERE o.ordered_at < '2026-04-01'
EXCEPT
SELECT p.name FROM products AS p
JOIN order_items AS i ON i.product_id = p.id
JOIN orders AS o ON o.id = i.order_id
WHERE o.ordered_at >= '2026-04-01'
ORDER BY name;
```

```text
       name
-----------------
 27-inch monitor
 USB-C hub
 Webcam
(3 rows)
```

Oracle calls `EXCEPT` `MINUS`. PostgreSQL also has `INTERSECT ALL` and `EXCEPT ALL`, which keep duplicates by count; SQLite doesn't.

## Set operations and NULL

Unlike `=`, set operations treat two NULLs as the same value. Take the customers table away from itself:

```sql
SELECT name, city FROM customers
EXCEPT
SELECT name, city FROM customers;
```

```text
 name | city
------+------
(0 rows)
```

Nothing is left, so Radia's row, with its NULL city, matched itself. A join with `=` doesn't see it that way:

```sql
SELECT COUNT(*) AS with_equals FROM customers AS a
JOIN customers AS b ON b.name = a.name AND b.city = a.city;

SELECT COUNT(*) AS with_not_distinct FROM customers AS a
JOIN customers AS b ON b.name = a.name AND b.city IS NOT DISTINCT FROM a.city;
```

```text
 with_equals
-------------
           7
(1 row)

 with_not_distinct
-------------------
                 8
(1 row)
```

`IS NOT DISTINCT FROM` is "equal, counting two NULLs as equal" (SQLite 3.39+; older SQLite writes it `IS`). That makes `EXCEPT` a handy way to check two tables or two query versions give exactly the same rows, NULLs included: run it both ways and expect nothing back.

## Mixing them

In PostgreSQL and the SQL standard, `INTERSECT` binds tighter than `UNION` and `EXCEPT`, and parentheses can group the parts. SQLite gives them all the same precedence, works left to right, and doesn't accept parentheses around a part. So a query that mixes them can mean different things in the two engines. The portable answer is a CTE for each step, so there's only one operator per query. UK customers who ordered in April:

```sql
WITH uk AS (SELECT id FROM customers WHERE country = 'UK'),
     ordered_in_april AS (SELECT customer_id AS id FROM orders WHERE ordered_at >= '2026-04-01')
SELECT id FROM uk
INTERSECT
SELECT id FROM ordered_in_april;
```

```text
 id
----
  1
(1 row)
```

## Set operation or join?

| Question | Tool |
|---|---|
| one list from several queries or tables | `UNION ALL` |
| "has a match in" | `EXISTS` or `INTERSECT` |
| "has no match in" | `NOT EXISTS` or `EXCEPT` |
| columns from both tables side by side | a [join](/sql-reference/joins) |
| are these two results identical? | `EXCEPT` both ways (both empty = identical) |

`EXISTS` can compare on some columns and return others; `INTERSECT` and `EXCEPT` compare whole rows. Pick the one that says what you mean.
