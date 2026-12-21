---
title: "S3: The monthly sales report"
group: "Part 2: Reports and analysis"
summary: Turn the shop's raw orders into the report a manager reads - sales by month, running totals, best sellers per category, customer segments - with GROUP BY on dates, CTEs, CASE and window functions.
labs: [bash-basics]
---
## What you'll build

The shop's owner wants a monthly report. You'll write it as one SQL file that runs against the [shop sample database](/sql-reference/sample-database) on either engine and prints four sections:

1. sales per month, with a running total and the change from the month before
2. the best seller in each category
3. customers sorted into segments by how much they've spent
4. the share of revenue each category brings in

## What you'll learn

- Grouping by month, in SQLite and PostgreSQL
- **CTEs** (`WITH`) to build a report in readable steps
- `CASE` to sort values into buckets
- **Window functions**: running totals with `SUM() OVER`, the previous row with `LAG`, rankings with `ROW_NUMBER`, and shares of a total
- Rounding money for display
- Keeping cancelled orders out of the numbers, every time

Load the shop database from [S0](/tracks/sql-foundations/s00-setup) first. Every query here runs on the version of the shop each page starts with.

## Step 1: one number per order

Everything in this report is built on order totals, and cancelled orders never count. Write that once:

```sql
SELECT o.id, o.customer_id, o.ordered_at, SUM(i.qty * i.unit_price) AS total
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.id
WHERE o.status <> 'cancelled'
GROUP BY o.id, o.customer_id, o.ordered_at
ORDER BY o.id
LIMIT 4;
```

```text
 id | customer_id |      ordered_at     | total
----+-------------+---------------------+--------
  1 |           1 | 2026-01-05 09:12:00 | 108.98
  2 |           2 | 2026-01-09 18:40:00 | 249.00
  3 |           1 | 2026-02-02 11:05:00 | 223.50
  5 |           4 | 2026-02-20 08:01:00 |  93.96
(4 rows)
```

Eleven orders remain (order 4 was cancelled). Each later step starts with this query as a CTE called `sales`.

> [!TIP]
> A business rule like "cancelled orders don't count" belongs in one place. In a real project, make `sales` a **view** (see [views and triggers](/sql-reference/views-and-triggers)) so no report can forget it.

## Step 2: sales per month

The month of a timestamp is where the engines differ. PostgreSQL: `to_char(ordered_at, 'YYYY-MM')`. SQLite: `strftime('%Y-%m', ordered_at)`. Both give text like `2026-03`, which sorts correctly.

```sql
WITH sales AS (
    SELECT o.id, o.customer_id, o.ordered_at, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    WHERE o.status <> 'cancelled'
    GROUP BY o.id, o.customer_id, o.ordered_at
)
SELECT to_char(ordered_at, 'YYYY-MM') AS month, COUNT(*) AS orders, SUM(total) AS revenue
FROM sales
GROUP BY 1
ORDER BY 1;
```

```text
  month  | orders | revenue
---------+--------+---------
 2026-01 |      2 |  357.98
 2026-02 |      2 |  317.46
 2026-03 |      3 |  691.90
 2026-04 |      4 |  464.48
(4 rows)
```

```sql
WITH sales AS (
    SELECT o.id, o.customer_id, o.ordered_at, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    WHERE o.status <> 'cancelled'
    GROUP BY o.id, o.customer_id, o.ordered_at
)
SELECT strftime('%Y-%m', ordered_at) AS month, COUNT(*) AS orders, ROUND(SUM(total), 2) AS revenue
FROM sales
GROUP BY 1
ORDER BY 1;
```

```text
  month  | orders | revenue
---------+--------+---------
 2026-01 |      2 |  357.98
 2026-02 |      2 |  317.46
 2026-03 |      3 |   691.9
 2026-04 |      4 |  464.48
(4 rows)
```

SQLite's prices are floating point, so the SQLite version rounds the sum to two places (see [functions and expressions](/sql-reference/functions-and-expressions)).

## Step 3: running total and month-on-month change

Add a second CTE for the monthly rows, then two window functions over them. `SUM(revenue) OVER (ORDER BY month)` adds up every month so far; `LAG(revenue)` is the previous month's value:

```sql
WITH sales AS (
    SELECT o.id, o.ordered_at, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    WHERE o.status <> 'cancelled'
    GROUP BY o.id, o.ordered_at
),
monthly AS (
    SELECT to_char(ordered_at, 'YYYY-MM') AS month, SUM(total) AS revenue
    FROM sales
    GROUP BY 1
)
SELECT month, revenue,
       SUM(revenue) OVER (ORDER BY month) AS running_total,
       revenue - LAG(revenue) OVER (ORDER BY month) AS change
FROM monthly
ORDER BY month;
```

```text
  month  | revenue | running_total |  change
---------+---------+---------------+---------
 2026-01 |  357.98 |        357.98 |    NULL
 2026-02 |  317.46 |        675.44 |  -40.52
 2026-03 |  691.90 |       1367.34 |  374.44
 2026-04 |  464.48 |       1831.82 | -227.42
(4 rows)
```

The first month has no previous month, so its `change` is NULL. Replace `to_char(...)` with `strftime('%Y-%m', ordered_at)` for SQLite; nothing else changes. [Window functions](/sql-reference/window-functions) explains `OVER` in detail.

## Step 4: CASE for buckets

`CASE` returns the first `THEN` whose condition is true. Sort customers into segments by what they've spent:

```sql
WITH sales AS (
    SELECT o.id, o.customer_id, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    WHERE o.status <> 'cancelled'
    GROUP BY o.id, o.customer_id
),
spend AS (
    SELECT c.name, COALESCE(SUM(s.total), 0) AS spent
    FROM customers AS c
    LEFT JOIN sales AS s ON s.customer_id = c.id
    GROUP BY c.id, c.name
)
SELECT name, ROUND(spent, 2) AS spent,
       CASE
           WHEN spent >= 300 THEN 'gold'
           WHEN spent >= 100 THEN 'silver'
           WHEN spent > 0    THEN 'bronze'
           ELSE 'not yet'
       END AS segment
FROM spend
ORDER BY spent DESC, name;
```

```text
        name       | spent  | segment
-------------------+--------+---------
 Margaret Hamilton | 583.00 | gold
 Ada Lovelace      | 367.47 | gold
 Alan Turing       | 298.00 | silver
 Linus Torvalds    | 265.46 | silver
 Barbara Liskov    | 199.00 | silver
 Grace Hopper      |  59.90 | bronze
 Ken Thompson      |  58.99 | bronze
 Radia Perlman     |   0.00 | not yet
(8 rows)
```

The `LEFT JOIN` keeps Radia, who hasn't ordered, and `COALESCE` turns her NULL total into 0. Grace's only completed order was the webcam; her cancelled order doesn't count.

## Step 5: the best seller in each category

"The top one per group" is a window function job. Number the products within each category by units sold, then keep number 1:

```sql
WITH units AS (
    SELECT p.category, p.name, SUM(i.qty) AS sold
    FROM order_items AS i
    JOIN orders AS o ON o.id = i.order_id
    JOIN products AS p ON p.id = i.product_id
    WHERE o.status <> 'cancelled'
    GROUP BY p.category, p.name
),
ranked AS (
    SELECT category, name, sold,
           ROW_NUMBER() OVER (PARTITION BY category ORDER BY sold DESC, name) AS position
    FROM units
)
SELECT category, name, sold
FROM ranked
WHERE position = 1
ORDER BY category;
```

```text
   category  |             name            | sold
-------------+-----------------------------+------
 accessories | Cable organiser             |    6
 audio       | Noise-cancelling headphones |    2
 displays    | 27-inch monitor             |    3
 peripherals | Wireless mouse              |    4
(4 rows)
```

`PARTITION BY category` restarts the numbering for each category. The `name` in the window's `ORDER BY` breaks ties, so the answer is the same every time. A window function can't go in `WHERE` directly (it's computed after `WHERE`), which is why `ranked` is a CTE and the filter is outside it.

## Step 6: share of revenue

A window with an empty `OVER ()` sees every row, so each category's revenue can be divided by the total:

```sql
WITH lines AS (
    SELECT p.category, i.qty * i.unit_price AS amount
    FROM order_items AS i
    JOIN orders AS o ON o.id = i.order_id
    JOIN products AS p ON p.id = i.product_id
    WHERE o.status <> 'cancelled'
)
SELECT category,
       ROUND(SUM(amount), 2) AS revenue,
       ROUND(100.0 * SUM(amount) / SUM(SUM(amount)) OVER (), 1) AS pct
FROM lines
GROUP BY category
ORDER BY revenue DESC;
```

```text
   category  | revenue | pct
-------------+---------+------
 displays    |  747.00 | 40.8
 audio       |  447.00 | 24.4
 peripherals |  420.90 | 23.0
 accessories |  216.92 | 11.8
(4 rows)
```

`SUM(SUM(amount)) OVER ()` reads inside out: the inner `SUM` is per category (the `GROUP BY`), the outer one adds those up across all categories. The `100.0` (not `100`) keeps the division from being an integer division.

## Practice

**1.** Which day of the week gets the most orders? (Ignore cancelled ones.)

:::hint
PostgreSQL: `to_char(ordered_at, 'Dy')` or `EXTRACT(DOW FROM ordered_at)`. SQLite: `strftime('%w', ordered_at)` gives 0 for Sunday to 6 for Saturday.
:::

:::solution
```sql
SELECT strftime('%w', ordered_at) AS weekday, COUNT(*) AS orders
FROM orders
WHERE status <> 'cancelled'
GROUP BY 1
ORDER BY orders DESC, weekday;
```

```text
 weekday | orders
---------+--------
 2       |      3
 1       |      2
 3       |      2
 5       |      2
 4       |      1
 6       |      1
(6 rows)
```

```sql
SELECT EXTRACT(DOW FROM ordered_at)::int AS weekday, COUNT(*) AS orders
FROM orders
WHERE status <> 'cancelled'
GROUP BY 1
ORDER BY orders DESC, weekday;
```

```text
 weekday | orders
---------+--------
       2 |      3
       1 |      2
       3 |      2
       5 |      2
       4 |      1
       6 |      1
(6 rows)
```

0 is Sunday, so the busiest day is Tuesday (2) with three orders, then Monday, Wednesday and Friday with two each.
:::

**2.** For each customer, show their first order date and their most recent one.

:::solution
```sql
SELECT c.name, MIN(o.ordered_at) AS first_order, MAX(o.ordered_at) AS latest_order
FROM customers AS c
JOIN orders AS o ON o.customer_id = c.id
WHERE o.status <> 'cancelled'
GROUP BY c.id, c.name
ORDER BY first_order;
```

```text
        name       |     first_order     |     latest_order
-------------------+---------------------+---------------------
 Ada Lovelace      | 2026-01-05 09:12:00 | 2026-04-15 07:30:00
 Alan Turing       | 2026-01-09 18:40:00 | 2026-03-28 10:10:00
 Linus Torvalds    | 2026-02-20 08:01:00 | 2026-04-22 17:35:00
 Grace Hopper      | 2026-03-03 13:30:00 | 2026-03-03 13:30:00
 Margaret Hamilton | 2026-03-17 15:55:00 | 2026-03-17 15:55:00
 Ken Thompson      | 2026-04-02 22:48:00 | 2026-04-02 22:48:00
 Barbara Liskov    | 2026-04-21 12:00:00 | 2026-04-21 12:00:00
(7 rows)
```
:::

**3.** Rank all products by revenue with `RANK()`, and show only the top five.

:::solution
```sql
WITH revenue AS (
    SELECT p.name, SUM(i.qty * i.unit_price) AS revenue
    FROM order_items AS i
    JOIN orders AS o ON o.id = i.order_id
    JOIN products AS p ON p.id = i.product_id
    WHERE o.status <> 'cancelled'
    GROUP BY p.name
)
SELECT name, ROUND(revenue, 2) AS revenue, RANK() OVER (ORDER BY revenue DESC) AS rank
FROM revenue
ORDER BY rank, name
LIMIT 5;
```

```text
             name            | revenue | rank
-----------------------------+---------+------
 27-inch monitor             |  747.00 |    1
 Noise-cancelling headphones |  398.00 |    2
 Mechanical keyboard         |  263.00 |    3
 Wireless mouse              |   98.00 |    4
 Desk lamp                   |   87.00 |    5
(5 rows)
```
:::

## Project solution

> [!PROJECT]
> Write `report.sql` with the four sections from "What you'll build", in SQLite, each starting with a comment that names it. Then write `report.sh`, which runs it and saves each section as a CSV file (`monthly.csv`, `best-sellers.csv`, `segments.csv`, `categories.csv`) the owner can open in a spreadsheet.

:::hint
The `sqlite3` shell's `.once FILE` sends the **next** query's output to a file. Put `.headers on` and `.mode csv` at the top of the script, and a `.once` before each query.
:::

:::solution Project solution
`report.sql`:

```sql
-- report.sql: the monthly report for the shop (SQLite). Run with report.sh.
.headers on
.mode csv

-- 1. Sales per month, with a running total and the change from the month before
.once monthly.csv
WITH sales AS (
    SELECT o.id, o.ordered_at, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    WHERE o.status <> 'cancelled'
    GROUP BY o.id, o.ordered_at
),
monthly AS (
    SELECT strftime('%Y-%m', ordered_at) AS month, COUNT(*) AS orders, SUM(total) AS revenue
    FROM sales
    GROUP BY 1
)
SELECT month, orders,
       ROUND(revenue, 2) AS revenue,
       ROUND(SUM(revenue) OVER (ORDER BY month), 2) AS running_total,
       ROUND(revenue - LAG(revenue) OVER (ORDER BY month), 2) AS change
FROM monthly
ORDER BY month;

-- 2. The best seller in each category
.once best-sellers.csv
WITH units AS (
    SELECT p.category, p.name, SUM(i.qty) AS sold
    FROM order_items AS i
    JOIN orders AS o ON o.id = i.order_id
    JOIN products AS p ON p.id = i.product_id
    WHERE o.status <> 'cancelled'
    GROUP BY p.category, p.name
),
ranked AS (
    SELECT category, name, sold,
           ROW_NUMBER() OVER (PARTITION BY category ORDER BY sold DESC, name) AS position
    FROM units
)
SELECT category, name, sold
FROM ranked
WHERE position = 1
ORDER BY category;

-- 3. Customers by segment
.once segments.csv
WITH sales AS (
    SELECT o.id, o.customer_id, SUM(i.qty * i.unit_price) AS total
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.id
    WHERE o.status <> 'cancelled'
    GROUP BY o.id, o.customer_id
),
spend AS (
    SELECT c.name, COALESCE(SUM(s.total), 0) AS spent
    FROM customers AS c
    LEFT JOIN sales AS s ON s.customer_id = c.id
    GROUP BY c.id, c.name
)
SELECT name, ROUND(spent, 2) AS spent,
       CASE
           WHEN spent >= 300 THEN 'gold'
           WHEN spent >= 100 THEN 'silver'
           WHEN spent > 0    THEN 'bronze'
           ELSE 'not yet'
       END AS segment
FROM spend
ORDER BY spent DESC, name;

-- 4. Share of revenue by category
.once categories.csv
WITH lines AS (
    SELECT p.category, i.qty * i.unit_price AS amount
    FROM order_items AS i
    JOIN orders AS o ON o.id = i.order_id
    JOIN products AS p ON p.id = i.product_id
    WHERE o.status <> 'cancelled'
)
SELECT category,
       ROUND(SUM(amount), 2) AS revenue,
       ROUND(100.0 * SUM(amount) / SUM(SUM(amount)) OVER (), 1) AS pct
FROM lines
GROUP BY category
ORDER BY revenue DESC;
```

`report.sh`:

```bash
#!/bin/sh
# report.sh - write the monthly report as CSV files: sh report.sh shop.db
set -eu
db=${1:-shop.db}
if [ ! -f "$db" ]; then
    echo "report.sh: no database at $db" >&2
    exit 1
fi
sqlite3 -bail "$db" < report.sql
echo "wrote monthly.csv best-sellers.csv segments.csv categories.csv"
```

Running it:

```text
$ sh report.sh shop.db
wrote monthly.csv best-sellers.csv segments.csv categories.csv
$ cat monthly.csv
month,orders,revenue,running_total,change
2026-01,2,357.98,357.98,
2026-02,2,317.46,675.44,-40.52
2026-03,3,691.9,1367.34,374.44
2026-04,4,464.48,1831.82,-227.42
```
:::

> [!CHALLENGE]
> Make the report work on PostgreSQL too: write `report-pg.sql` with `to_char` instead of `strftime` and psql's `\copy (...) TO 'monthly.csv' CSV HEADER` instead of `.once`. Then compare the CSV files from the two engines: what differs, and why?

## Quick reference

| Task | SQL |
|---|---|
| month of a timestamp | PostgreSQL `to_char(ts, 'YYYY-MM')`; SQLite `strftime('%Y-%m', ts)` |
| a named step | `WITH sales AS (...), monthly AS (...) SELECT ...` |
| buckets | `CASE WHEN x >= 300 THEN 'gold' ... ELSE 'other' END` |
| running total | `SUM(x) OVER (ORDER BY month)` |
| previous row | `LAG(x) OVER (ORDER BY month)` |
| top one per group | `ROW_NUMBER() OVER (PARTITION BY g ORDER BY x DESC)` in a CTE, then `WHERE position = 1` |
| share of total | `100.0 * SUM(x) / SUM(SUM(x)) OVER ()` |

## Self-check

1. Why can't you write `WHERE ROW_NUMBER() OVER (...) = 1`?

:::answer
Window functions are computed after `WHERE` (and after `GROUP BY` and `HAVING`), so the value doesn't exist yet when `WHERE` runs. Compute it in a CTE or subquery, then filter outside.
:::

2. What does `SUM(revenue) OVER (ORDER BY month)` add up for the March row?

:::answer
January, February and March: with an `ORDER BY` in the window, each row's frame runs from the first row up to the current one.
:::

3. Why `100.0 * a / b` instead of `a / b * 100`?

:::answer
If `a` and `b` are integers, `a / b` is integer division and rounds down to 0 for any share under 100%. Starting with `100.0` makes the whole calculation decimal.
:::
