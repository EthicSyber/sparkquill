---
title: Window functions
group: Querying
summary: OVER, PARTITION BY and ORDER BY in a window, ROW_NUMBER, RANK and DENSE_RANK, running totals, LAG and LEAD, frames, "top N per group", and FILTER.
---
`GROUP BY` squashes rows into one per group. A **window function** computes across a group of rows too, but keeps every row: each row gets the value for its "window" next to its own columns.

## OVER: the window

Each product with the average price of its category:

```sql
SELECT name, category, price,
       ROUND(AVG(price) OVER (PARTITION BY category), 2) AS category_avg
FROM products
ORDER BY category, price DESC;
```

```text
             name            |   category  | price  | category_avg
-----------------------------+-------------+--------+--------------
 Laptop stand                | accessories |  34.99 |        24.66
 Desk lamp                   | accessories |  29.00 |        24.66
 Cable organiser             | accessories |   9.99 |        24.66
 Noise-cancelling headphones | audio       | 199.00 |       124.00
 Portable speaker            | audio       |  49.00 |       124.00
 27-inch monitor             | displays    | 249.00 |       249.00
 Mechanical keyboard         | peripherals |  89.00 |        53.35
 Webcam                      | peripherals |  59.90 |        53.35
 USB-C hub                   | peripherals |  39.99 |        53.35
 Wireless mouse              | peripherals |  24.50 |        53.35
(10 rows)
```

`OVER (...)` turns an aggregate into a window function. `PARTITION BY category` says which rows are in each row's window: the rows of the same category. With an empty `OVER ()`, the window is the whole result.

> [!NOTE]
> Window functions run after `WHERE`, `GROUP BY` and `HAVING`, just before `ORDER BY` and `LIMIT`. So they can't be used in `WHERE`; wrap the query in a subquery or CTE to filter on them (see "top N per group" below).

## Numbering rows

```sql
SELECT name, stock,
       ROW_NUMBER() OVER (ORDER BY stock, name) AS row_number,
       RANK()       OVER (ORDER BY stock) AS rank,
       DENSE_RANK() OVER (ORDER BY stock) AS dense_rank
FROM products
WHERE stock < 10
ORDER BY stock, name;
```

```text
             name            | stock | row_number | rank | dense_rank
-----------------------------+-------+------------+------+------------
 Portable speaker            |     0 |          1 |    1 |          1
 USB-C hub                   |     0 |          2 |    1 |          1
 Webcam                      |     3 |          3 |    3 |          2
 27-inch monitor             |     5 |          4 |    4 |          3
 Desk lamp                   |     7 |          5 |    5 |          4
 Noise-cancelling headphones |     9 |          6 |    6 |          5
(6 rows)
```

| Function | Ties | Gaps after ties |
|---|---|---|
| `ROW_NUMBER()` | different numbers (order among ties is arbitrary) | no |
| `RANK()` | same number | yes: 1, 2, 2, 4 |
| `DENSE_RANK()` | same number | no: 1, 2, 2, 3 |

Two products are out of stock, so they tie for first. `ROW_NUMBER` still gives them 1 and 2 (the `name` in its `ORDER BY` decides which is which), `RANK` gives both 1 and skips to 3, and `DENSE_RANK` gives both 1 and carries on with 2.

## Top N per group

The most expensive product in each category. Number the rows per category, then keep number 1:

```sql
WITH ranked AS (
    SELECT name, category, price,
           ROW_NUMBER() OVER (PARTITION BY category ORDER BY price DESC, name) AS n
    FROM products
)
SELECT category, name, price
FROM ranked
WHERE n = 1
ORDER BY category;
```

```text
   category  |             name            | price
-------------+-----------------------------+--------
 accessories | Laptop stand                |  34.99
 audio       | Noise-cancelling headphones | 199.00
 displays    | 27-inch monitor             | 249.00
 peripherals | Mechanical keyboard         |  89.00
(4 rows)
```

Change `n = 1` to `n <= 3` for the top three. Add a tie-breaker (`name` here) to the window's `ORDER BY`, or the winner among equal prices can change from run to run.

## Running totals

With an `ORDER BY` inside `OVER`, an aggregate becomes cumulative: each row sees the rows from the start up to itself.

```sql
WITH order_totals AS (
    SELECT o.id, o.ordered_at, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    WHERE o.status <> 'cancelled' AND o.ordered_at < '2026-03-01'
    GROUP BY o.id, o.ordered_at
)
SELECT id, ordered_at, total,
       SUM(total) OVER (ORDER BY ordered_at) AS running_total
FROM order_totals
ORDER BY ordered_at;
```

```text
 id |      ordered_at     | total  | running_total
----+---------------------+--------+---------------
  1 | 2026-01-05 09:12:00 | 108.98 |        108.98
  2 | 2026-01-09 18:40:00 | 249.00 |        357.98
  3 | 2026-02-02 11:05:00 | 223.50 |        581.48
  5 | 2026-02-20 08:01:00 |  93.96 |        675.44
(4 rows)
```

Add `PARTITION BY` to restart the total for each group, for example per customer.

> [!PITFALL]
> To group by day you might write `CAST(ordered_at AS date)`. PostgreSQL gives a date; SQLite has no date type and gives a number. In SQLite use `date(ordered_at)`; in PostgreSQL `ordered_at::date` or `CAST(... AS date)`. See [dialects and versions](/sql-reference/dialects-and-versions).

```sql
SELECT CAST('2026-01-05 09:12:00' AS date) AS day;
```

```text
-- SQLite
 day
------
 2026
(1 row)

-- PostgreSQL
    day
------------
 2026-01-05
(1 row)
```

## LAG and LEAD: the previous and next row

Days between a customer's orders:

```sql
SELECT customer_id, id, ordered_at::date AS day,
       ordered_at::date - LAG(ordered_at::date) OVER w AS days_since_last
FROM orders
WHERE customer_id IN (1, 2)
WINDOW w AS (PARTITION BY customer_id ORDER BY ordered_at)
ORDER BY customer_id, ordered_at;
```

```text
 customer_id | id |    day     | days_since_last
-------------+----+------------+-----------------
           1 |  1 | 2026-01-05 |            NULL
           1 |  3 | 2026-02-02 |              28
           1 | 10 | 2026-04-15 |              72
           2 |  2 | 2026-01-09 |            NULL
           2 |  8 | 2026-03-28 |              78
(5 rows)
```

The SQLite version, with `julianday()` for the difference:

```sql
SELECT customer_id, id, date(ordered_at) AS day,
       CAST(julianday(date(ordered_at)) - julianday(date(LAG(ordered_at) OVER w)) AS INTEGER) AS days_since_last
FROM orders
WHERE customer_id IN (1, 2)
WINDOW w AS (PARTITION BY customer_id ORDER BY ordered_at)
ORDER BY customer_id, ordered_at;
```

```text
 customer_id | id |    day     | days_since_last
-------------+----+------------+-----------------
           1 |  1 | 2026-01-05 |            NULL
           1 |  3 | 2026-02-02 |              28
           1 | 10 | 2026-04-15 |              72
           2 |  2 | 2026-01-09 |            NULL
           2 |  8 | 2026-03-28 |              78
(5 rows)
```

`LAG(x)` is `x` from the row before in the window (NULL for the first); `LEAD(x)` is the row after. Both take an offset and a default: `LAG(x, 1, 0)`. The `WINDOW w AS (...)` clause names a window once so several functions can share it.

## Frames: which rows count

With `ORDER BY` in the window, the default **frame** is "from the first row to the current row, plus any rows tied with it". You can set it yourself. A moving average of the last three orders' totals:

```sql
WITH order_totals AS (
    SELECT o.id, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    WHERE o.status <> 'cancelled'
    GROUP BY o.id
)
SELECT id, total,
       ROUND(AVG(total) OVER (ORDER BY id ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS avg_last_3
FROM order_totals
ORDER BY id
LIMIT 6;
```

```text
 id | total  | avg_last_3
----+--------+------------
  1 | 108.98 |     108.98
  2 | 249.00 |     178.99
  3 | 223.50 |     193.83
  5 |  93.96 |     188.82
  6 |  59.90 |     125.79
  7 | 583.00 |     245.62
(6 rows)
```

| Frame | Rows |
|---|---|
| `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` | this row and the two before |
| `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | start to here, ties not included |
| `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` | the whole partition |
| `RANGE BETWEEN ...` | by value instead of by row count (ties move together) |

> [!PITFALL]
> `LAST_VALUE(x) OVER (ORDER BY ...)` usually returns the current row's value, not the partition's last, because the default frame ends at the current row. Give it `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`, or use `FIRST_VALUE` with the order reversed.

## Comparing a row with its group

Staff ranked by salary inside each team (people with the same manager):

```sql
SELECT manager_id, name, salary,
       RANK() OVER (PARTITION BY manager_id ORDER BY salary DESC) AS rank_in_team,
       ROUND(salary - AVG(salary) OVER (PARTITION BY manager_id)) AS vs_team_avg
FROM staff
WHERE manager_id IS NOT NULL
ORDER BY manager_id, salary DESC;
```

```text
 manager_id |     name    | salary | rank_in_team | vs_team_avg
------------+-------------+--------+--------------+-------------
          1 | Priya Shah  | 165000 |            1 |       22500
          1 | Tom Becker  | 120000 |            2 |      -22500
          2 | Mei Chen    | 135000 |            1 |       35500
          2 | Omar Haddad |  64000 |            2 |      -35500
          3 | Nora Quinn  |  75000 |            1 |        1500
          3 | Leo Martins |  72000 |            2 |       -1500
          4 | Aisha Khan  | 110000 |            1 |        2500
          4 | Jonas Berg  | 105000 |            2 |       -2500
(8 rows)
```

## Share of a total

A window with an empty `OVER ()` sees every row, so each row can be compared with the total:

```sql
SELECT category,
       SUM(price * stock) AS stock_value,
       ROUND(100.0 * SUM(price * stock) / SUM(SUM(price * stock)) OVER (), 1) AS pct
FROM products
GROUP BY category
ORDER BY stock_value DESC;
```

```text
   category  | stock_value | pct
-------------+-------------+------
 peripherals |     2227.70 | 33.3
 audio       |     1791.00 | 26.7
 accessories |     1432.22 | 21.4
 displays    |     1245.00 | 18.6
(4 rows)
```

`SUM(SUM(...)) OVER ()` reads inside out: the inner `SUM` is the `GROUP BY` aggregate (one per category), the outer one is a window over those rows.

## FILTER: conditional aggregates

Count different things in one pass. Standard SQL and PostgreSQL write `FILTER (WHERE ...)`; SQLite supports it too (3.30+). The portable spelling is `SUM(CASE WHEN ... THEN 1 ELSE 0 END)`:

```sql
SELECT c.country,
       COUNT(*) AS orders,
       COUNT(*) FILTER (WHERE o.status = 'shipped') AS shipped,
       SUM(CASE WHEN o.status IN ('paid', 'pending') THEN 1 ELSE 0 END) AS open
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
GROUP BY c.country
ORDER BY c.country;
```

```text
 country | orders | shipped | open
---------+--------+---------+------
 UK      |      5 |       4 |    1
 US      |      7 |       3 |    3
(2 rows)
```

## Window functions at a glance

| Function | Gives |
|---|---|
| `ROW_NUMBER()` | 1, 2, 3, ... per partition |
| `RANK()`, `DENSE_RANK()` | position, with ties |
| `NTILE(n)` | which of n roughly equal buckets the row falls in |
| `LAG(x, n, default)`, `LEAD(...)` | a value from an earlier or later row |
| `FIRST_VALUE(x)`, `LAST_VALUE(x)`, `NTH_VALUE(x, n)` | a value from the frame |
| `SUM`, `AVG`, `COUNT`, `MIN`, `MAX` with `OVER` | the aggregate over the window or frame |
| `PERCENT_RANK()`, `CUME_DIST()` | relative position, 0 to 1 |

Next: [set operations](/sql-reference/set-operations) combine whole results.
