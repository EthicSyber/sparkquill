---
title: Aggregates and GROUP BY
group: Querying
summary: COUNT, SUM, AVG, MIN and MAX, GROUP BY on one or more columns, HAVING versus WHERE, COUNT(DISTINCT), FILTER, and the "column must appear in GROUP BY" rule.
---
## Aggregates over the whole table

An **aggregate** turns many rows into one value:

```sql
SELECT COUNT(*) AS products,
       MIN(price) AS cheapest,
       MAX(price) AS dearest,
       ROUND(AVG(price), 2) AS average,
       SUM(stock) AS units
FROM products;
```

```text
 products | cheapest | dearest | average | units
----------+----------+---------+---------+-------
       10 |     9.99 |  249.00 |   78.44 |   154
(1 row)
```

| Function | Returns | NULLs |
|---|---|---|
| `COUNT(*)` | number of rows | counted |
| `COUNT(x)` | number of non-NULL `x` | skipped |
| `COUNT(DISTINCT x)` | number of different non-NULL values | skipped |
| `SUM(x)`, `AVG(x)` | total, mean | skipped; NULL if there are no values |
| `MIN(x)`, `MAX(x)` | smallest, largest (numbers, text, dates) | skipped |

## GROUP BY

`GROUP BY` splits the rows into groups, one per distinct value, and the aggregates run once per group:

```sql
SELECT category, COUNT(*) AS products, MIN(price) AS cheapest, MAX(price) AS dearest
FROM products
GROUP BY category
ORDER BY category;
```

```text
   category  | products | cheapest | dearest
-------------+----------+----------+---------
 accessories |        3 |     9.99 |   34.99
 audio       |        2 |    49.00 |  199.00
 displays    |        1 |   249.00 |  249.00
 peripherals |        4 |    24.50 |   89.00
(4 rows)
```

Group by several columns to get one row per combination:

```sql
SELECT c.country, o.status, COUNT(*) AS orders
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
GROUP BY c.country, o.status
ORDER BY c.country, o.status;
```

```text
 country |   status  | orders
---------+-----------+--------
 UK      | paid      |      1
 UK      | shipped   |      4
 US      | cancelled |      1
 US      | paid      |      2
 US      | pending   |      1
 US      | shipped   |      3
(6 rows)
```

### The GROUP BY rule

Every column in the `SELECT` list must either be in `GROUP BY` or be inside an aggregate. Otherwise the database doesn't know *which* row's value to show:

```sql
SELECT category, name, MAX(price) FROM products GROUP BY category;
```

```text
ERROR:  column "products.name" must appear in the GROUP BY clause or be used in an aggregate function
```

PostgreSQL refuses. SQLite runs it, and for `MAX` and `MIN` it even returns the name from the row with the maximum, but that's an SQLite quirk, not SQL; with any other aggregate the name comes from an arbitrary row. To get "the most expensive product in each category" portably, use a [window function](/sql-reference/window-functions).

## WHERE versus HAVING

`WHERE` filters **rows before** grouping; `HAVING` filters **groups after**. Aggregates are only allowed in `HAVING`:

```sql
SELECT customer_id, COUNT(*) AS orders
FROM orders
WHERE status <> 'cancelled'
GROUP BY customer_id
HAVING COUNT(*) >= 2
ORDER BY customer_id;
```

```text
 customer_id | orders
-------------+--------
           1 |      3
           2 |      2
           4 |      2
(3 rows)
```

Read it as: drop cancelled orders, group by customer, keep customers with at least two. Put every condition that doesn't need an aggregate in `WHERE`: it throws rows away earlier, which is faster.

## Counting different things in one query

`COUNT(DISTINCT x)` counts different values. `FILTER (WHERE ...)` (standard SQL; PostgreSQL, and SQLite since 3.30) restricts one aggregate:

```sql
SELECT COUNT(*) AS orders,
       COUNT(DISTINCT customer_id) AS customers,
       COUNT(*) FILTER (WHERE status = 'shipped') AS shipped,
       COUNT(*) FILTER (WHERE status IN ('pending', 'paid')) AS open
FROM orders;
```

```text
 orders | customers | shipped | open
--------+-----------+---------+------
     12 |         7 |       7 |    4
(1 row)
```

On engines without `FILTER`, the same thing is `SUM(CASE WHEN status = 'shipped' THEN 1 ELSE 0 END)`.

## Grouping by an expression

Group by anything you can compute, such as the month of a date. Date functions differ between engines, so this is one place the SQL differs:

```sql
SELECT strftime('%Y-%m', ordered_at) AS month, COUNT(*) AS orders
FROM orders
GROUP BY month
ORDER BY month;
```

```text
  month  | orders
---------+--------
 2026-01 |      2
 2026-02 |      3
 2026-03 |      3
 2026-04 |      4
(4 rows)
```

```sql
SELECT to_char(ordered_at, 'YYYY-MM') AS month, COUNT(*) AS orders
FROM orders
GROUP BY month
ORDER BY month;
```

```text
  month  | orders
---------+--------
 2026-01 |      2
 2026-02 |      3
 2026-03 |      3
 2026-04 |      4
(4 rows)
```

Both give the same table. (PostgreSQL also has `date_trunc('month', ordered_at)`, which keeps the value a timestamp.)

## Revenue per product

Putting it together: what has each product earned, counting only orders that weren't cancelled?

```sql
SELECT p.name,
       SUM(i.qty) AS units,
       SUM(i.qty * i.unit_price) AS revenue
FROM order_items AS i
JOIN orders AS o ON o.id = i.order_id
JOIN products AS p ON p.id = i.product_id
WHERE o.status <> 'cancelled'
GROUP BY p.name
ORDER BY revenue DESC
LIMIT 5;
```

```text
             name            | units | revenue
-----------------------------+-------+---------
 27-inch monitor             |     3 |  747.00
 Noise-cancelling headphones |     2 |  398.00
 Mechanical keyboard         |     3 |  263.00
 Wireless mouse              |     4 |   98.00
 Desk lamp                   |     3 |   87.00
(5 rows)
```
