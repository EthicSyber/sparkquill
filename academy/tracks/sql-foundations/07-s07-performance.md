---
title: "S7: A million rows"
group: "Part 4: Scale and safety"
summary: Generate a million-row order history, find the slow queries, read their plans, and fix them with the right indexes, query rewrites and batching.
---
## What you'll build

Every query in this track so far ran on a few dozen rows, where everything is instant. Real shops have years of orders. In this module you'll generate **a million orders and two million order lines**, the same data in SQLite and PostgreSQL, then run ten everyday report queries against them, find out why the slow ones are slow, and fix them.

The project is a benchmark, **shop-at-scale**, that times the ten queries before and after the fixes, and checks that no fix changed an answer:

```text
== PostgreSQL, before
query                   ms  rows  answer
customer_orders     29.514    10  14a36f3ad0
one_day             36.102     1  8f6b29e305
...
== PostgreSQL, after
query                   ms  rows  answer
customer_orders      0.438    10  14a36f3ad0
one_day              0.229     1  8f6b29e305
...
PostgreSQL before and after: every answer matches
SQLite and PostgreSQL: every answer matches
```

## What you'll learn

- Generating realistic data in bulk with **recursive CTEs** (SQLite) and **`generate_series`** (PostgreSQL)
- Timing queries, and reading plans with **`EXPLAIN QUERY PLAN`** and **`EXPLAIN ANALYZE`**
- Choosing indexes: **multi-column**, **covering**, **partial** and **expression** indexes
- Rewrites that let an index work: **sargable** conditions, **keyset paging**, `NOT EXISTS`, and **set-based** updates
- When no index helps: a **summary table** or **materialized view**
- Loading data fast: **one transaction**, `executemany`, and `COPY`

You need about 600 MB of free disk space, SQLite 3.38+, PostgreSQL 15+, and Python 3.12+ with `psycopg` for the PostgreSQL half (installed in [S6](/tracks/sql-foundations/s06-postgresql-for-apps)).

> [!NOTE]
> Every timing on this page is real, from one run on one machine. Yours will be different, maybe very different. What matters is the **ratio** between before and after, and the plan, which tells you *why*.

## Step 1: a million orders

The shop's tables are the SQL reference's [sample database](/sql-reference/sample-database) made bigger, with prices in whole cents (integers) so both engines add up money exactly the same way:

```sql
-- schema-sqlite.sql: the big shop (SQLite). No indexes yet apart from the keys.
CREATE TABLE customers (
    id       INTEGER PRIMARY KEY,
    name     TEXT NOT NULL,
    email    TEXT NOT NULL,
    country  TEXT NOT NULL,
    joined   TEXT NOT NULL              -- 'YYYY-MM-DD'
) STRICT;
CREATE TABLE products (
    id           INTEGER PRIMARY KEY,
    name         TEXT NOT NULL,
    category     TEXT NOT NULL,
    price_cents  INTEGER NOT NULL
) STRICT;
CREATE TABLE orders (
    id           INTEGER PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES customers(id),
    ordered_at   TEXT NOT NULL,         -- 'YYYY-MM-DD HH:MM:SS', UTC
    status       TEXT NOT NULL
) STRICT;
CREATE TABLE order_items (
    order_id     INTEGER NOT NULL REFERENCES orders(id),
    product_id   INTEGER NOT NULL REFERENCES products(id),
    qty          INTEGER NOT NULL,
    unit_cents   INTEGER NOT NULL,
    PRIMARY KEY (order_id, product_id)
) STRICT;
```

The PostgreSQL version (`schema-pg.sql`) is the same with `date` and `timestamp` columns.

To fill them you need numbers from 1 to a million. PostgreSQL has a function for that, `generate_series(1, 1000000)`. SQLite gets the same with a **recursive CTE**: a query that starts with one row and keeps adding the next until a condition stops it.

```sql
WITH RECURSIVE n(i) AS (
    SELECT 1                                   -- the first row
    UNION ALL
    SELECT i + 1 FROM n WHERE i < 1000000      -- each new row from the previous one
)
SELECT count(*), max(i) FROM n;
```

Every "random" choice is arithmetic on the row number, so the data is **the same on every run and on both engines**. For example, an order's customer is `1 + (i * 7919 % 50000)` (7919 is a prime, which spreads the values around), and its product picks favour low ids so that some products sell much more than others, like a real shop:

```sql
-- generate-sqlite.sql: 50,000 customers, 2,000 products, 1,000,000 orders and about 2 million items.
-- The same formulas as generate-pg.sql, so both engines hold identical data.
-- Every "random" choice is arithmetic on the row number: same data on every run.
BEGIN;

WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 50000)
INSERT INTO customers (id, name, email, country, joined)
SELECT i, 'Customer ' || i, 'c' || i || '@example.com',
       CASE i % 8 WHEN 0 THEN 'US' WHEN 1 THEN 'UK' WHEN 2 THEN 'DE' WHEN 3 THEN 'FR'
                  WHEN 4 THEN 'JP' WHEN 5 THEN 'BR' WHEN 6 THEN 'IN' ELSE 'CA' END,
       date('2023-01-01', '+' || (i * 37 % 1000) || ' days')
FROM n;

WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 2000)
INSERT INTO products (id, name, category, price_cents)
SELECT i, 'Product ' || i,
       CASE i % 10 WHEN 0 THEN 'audio' WHEN 1 THEN 'books' WHEN 2 THEN 'cables' WHEN 3 THEN 'cameras'
                   WHEN 4 THEN 'desks' WHEN 5 THEN 'displays' WHEN 6 THEN 'games' WHEN 7 THEN 'lighting'
                   WHEN 8 THEN 'peripherals' ELSE 'storage' END,
       500 + (i * 7919 % 49500)
FROM n;

WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 1000000)
INSERT INTO orders (id, customer_id, ordered_at, status)
SELECT i, 1 + (i * 7919 % 50000),
       datetime('2024-01-01', '+' || ((i * i * 7 + i * 104729) % 63072000) || ' seconds'),
       CASE WHEN (i / 7) % 20 = 0 THEN 'cancelled' WHEN (i / 7) % 20 IN (1, 2) THEN 'pending'
            WHEN (i / 7) % 20 = 3 THEN 'paid' ELSE 'shipped' END
FROM n;

WITH RECURSIVE k(j) AS (SELECT 1 UNION ALL SELECT j + 1 FROM k WHERE j < 3)
INSERT INTO order_items (order_id, product_id, qty, unit_cents)
SELECT o.id, p.id, 1 + (o.id * 7 + k.j) % 4, p.price_cents
FROM orders AS o
JOIN k ON k.j <= 1 + o.id % 3
JOIN products AS p ON p.id = 1 + ((o.id * 31 + k.j * 7919) % (100 + o.id % 1901));  -- low ids sell more

COMMIT;
ANALYZE;
```

```text
$ sqlite3 shop.db < schema-sqlite.sql
$ time sqlite3 shop.db < generate-sqlite.sql

real	0m2.692s
$ sqlite3 shop.db "SELECT count(*) FROM orders; SELECT count(*) FROM order_items"
1000000
2000000
```

PostgreSQL takes longer, about 27 seconds here, mostly checking two million foreign keys. `generate-pg.sql` uses `generate_series` and an array for the lists of names; it's in the project solution. The last statement of both scripts, `ANALYZE`, gathers **statistics** about the data (how many rows, how values are spread) that the query planner uses to choose a plan. Run it after any big load.

> [!TIP]
> A whole load runs inside one `BEGIN` ... `COMMIT`. Step 8 shows why that one line makes it hundreds of times faster.

## Step 2: ten queries and a stopwatch

`bench.py` holds ten queries a shop runs every day, each in a **slow** version (written the obvious way) and a **fast** version (after this module). It runs each one three times, reports the middle time, and reduces the answer to a short hash:

| Query | Asks |
|---|---|
| `customer_orders` | a customer's 10 most recent orders |
| `one_day` | how many orders on 1 June 2025 |
| `email_lookup` | find a customer by an email typed in any case |
| `stale_pending` | pending orders from the shop's first week |
| `deep_page` | page 45,001 of the order list, 20 per page |
| `quiet_customers` | customers with no order since 1 December 2025 |
| `top_audio` | the five best-selling audio products |
| `one_order` | the lines of one order |
| `monthly_revenue` | revenue per month for 2025 |
| `cancel_stale` | cancel every pending order older than March 2024 (rolled back afterwards) |

Before any fix, on SQLite:

```text
$ python3 bench.py sqlite shop.db
query                   ms  rows  answer
customer_orders     35.781    10  14a36f3ad0
one_day             85.738     1  8f6b29e305
email_lookup         3.847     1  47a675a59c
stale_pending       40.007     1  404f37bbf9
deep_page           13.278    20  3907eecb09
quiet_customers     55.736     1  1e0d8376e8
top_audio          144.048     5  602217d607
one_order            0.006     1  dc6448eaf5
monthly_revenue    672.292    12  cf9284aba0
cancel_stale       163.568     1  efcc88c907
```

Tens of milliseconds doesn't sound slow, but a web page that runs five of these takes a quarter of a second, and with a hundred people at once the server spends all its time scanning. Look at `one_order` too: it's already fast, because it looks rows up by the primary key. **Don't fix what isn't slow.**

## Step 3: reading a plan

A query says **what** you want; the database's **planner** decides **how**: which index to use, which table to read first, how to join. The plan is the first thing to look at for a slow query.

In SQLite, put `EXPLAIN QUERY PLAN` in front of the query (or type `.eqp on` in the shell to see it before every query):

```text
sqlite> EXPLAIN QUERY PLAN SELECT id, ordered_at, status FROM orders WHERE customer_id = 4242 ORDER BY ordered_at DESC, id DESC LIMIT 10;
QUERY PLAN
|--SCAN orders
`--USE TEMP B-TREE FOR ORDER BY
```

`SCAN orders` means "read every row of `orders`": all million, to find this customer's 20 or so. `USE TEMP B-TREE FOR ORDER BY` means it then sorts them. The words to look for:

| SQLite says | Means |
|---|---|
| `SCAN t` | reads the whole table |
| `SEARCH t USING INDEX i (col=?)` | jumps into an index |
| `USING COVERING INDEX` | the index alone has every column needed: the table isn't read at all |
| `USE TEMP B-TREE FOR ORDER BY` | sorts the rows after finding them |

PostgreSQL's `EXPLAIN ANALYZE` actually **runs** the query and shows the real time and row count at each step (`COSTS OFF` hides the planner's estimates to keep it short):

```text
bigshop=# EXPLAIN (ANALYZE, COSTS OFF) SELECT id, ordered_at, status FROM orders WHERE customer_id = 4242 ORDER BY ordered_at DESC, id DESC LIMIT 10;
                                        QUERY PLAN
------------------------------------------------------------------------------------------
 Limit (actual time=21.087..24.078 rows=10 loops=1)
   ->  Gather Merge (actual time=21.085..24.073 rows=10 loops=1)
         Workers Planned: 2
         Workers Launched: 2
         ->  Sort (actual time=18.084..18.085 rows=5 loops=3)
               Sort Key: ordered_at DESC, id DESC
               Sort Method: quicksort  Memory: 25kB
               Worker 0:  Sort Method: quicksort  Memory: 25kB
               Worker 1:  Sort Method: quicksort  Memory: 25kB
               ->  Parallel Seq Scan on orders (actual time=4.465..18.010 rows=7 loops=3)
                     Filter: (customer_id = 4242)
                     Rows Removed by Filter: 333327
 Planning Time: 0.620 ms
 Execution Time: 24.132 ms
(14 rows)
```

Read it from the most indented line outwards. Three processes (`loops=3`: the main one and two workers) each scanned a third of the table (`Parallel Seq Scan`), threw away 333,327 rows each (`Rows Removed by Filter`) and kept about 7. **Rows removed** is the number that shouts: a million rows read to return ten.

> [!PITFALL]
> `EXPLAIN ANALYZE` really runs the statement. On an `UPDATE` or `DELETE` it changes data, so wrap it: `BEGIN; EXPLAIN ANALYZE UPDATE ...; ROLLBACK;`.

## Step 4: the right index

An index is a sorted copy of some columns with a pointer back to each row, so the database can jump to the rows it needs instead of reading them all. The skill is choosing **which columns, in which order**.

### Multi-column: equality first, then the sort

`customer_orders` filters on `customer_id` and sorts by `ordered_at`. An index on **both**, in that order, holds each customer's orders together and already sorted by time:

```sql
CREATE INDEX orders_customer_time ON orders (customer_id, ordered_at);
```

```text
sqlite> EXPLAIN QUERY PLAN SELECT id, ordered_at, status FROM orders WHERE customer_id = 4242 ORDER BY ordered_at DESC, id DESC LIMIT 10;
QUERY PLAN
`--SEARCH orders USING INDEX orders_customer_time (customer_id=?)
```

```text
bigshop=# EXPLAIN (ANALYZE, COSTS OFF) SELECT id, ordered_at, status FROM orders WHERE customer_id = 4242 ORDER BY ordered_at DESC, id DESC LIMIT 10;
                                                   QUERY PLAN
-----------------------------------------------------------------------------------------------------------------
 Limit (actual time=0.437..0.439 rows=10 loops=1)
   ->  Incremental Sort (actual time=0.436..0.437 rows=10 loops=1)
         Sort Key: ordered_at DESC, id DESC
         Presorted Key: ordered_at
         Full-sort Groups: 1  Sort Method: quicksort  Average Memory: 25kB  Peak Memory: 25kB
         ->  Index Scan Backward using orders_customer_time on orders (actual time=0.342..0.398 rows=11 loops=1)
               Index Cond: (customer_id = 4242)
 Planning Time: 0.435 ms
 Execution Time: 0.466 ms
(9 rows)
```

From 24 ms to under half a millisecond. `Index Scan Backward` reads the index from newest to oldest; `Presorted Key: ordered_at` says the index already did most of the sorting, and only ties on time need sorting by `id`.

The order of the columns matters. `(customer_id, ordered_at)` serves "this customer, by time". It also serves "this customer" alone. But it can't help "everything by time", because the times are sorted only *within* each customer. That's what a second index, on `ordered_at` alone, is for.

### Expression: index what the query computes

`email_lookup` searches `lower(email) = lower('C31337@Example.com')`. An index on `email` doesn't help, because the query compares `lower(email)`, not `email`. Index the expression itself (both engines support this):

```sql
CREATE INDEX customers_email_lower ON customers (lower(email));
```

```text
sqlite> EXPLAIN QUERY PLAN SELECT id, name FROM customers WHERE lower(email) = lower('C31337@Example.com');
QUERY PLAN
`--SEARCH customers USING INDEX customers_email_lower (<expr>=?)
```

The query must use exactly the same expression as the index.

### Partial: index only the rows you ask about

Pending orders are about 10% of the table, and `stale_pending` only ever asks about pending ones. A **partial** index holds only those rows:

```sql
CREATE INDEX orders_pending ON orders (ordered_at) WHERE status = 'pending';
```

```text
sqlite> EXPLAIN QUERY PLAN SELECT count(*), min(ordered_at) FROM orders WHERE status = 'pending' AND ordered_at < '2024-01-08';
QUERY PLAN
`--SEARCH orders USING COVERING INDEX orders_pending (ordered_at<?)
```

A tenth of the size of a full index, and the planner uses it whenever a query's `WHERE` includes `status = 'pending'`.

### Covering: carry the columns the query needs

`top_audio` joins audio products to their order lines and adds up `qty`. An index on `order_items (product_id)` finds the lines, but then every line has to be fetched from the table to read `qty`. Put `qty` in the index too and the table is never touched:

```sql
CREATE INDEX order_items_product ON order_items (product_id, qty);           -- SQLite
CREATE INDEX order_items_product ON order_items (product_id) INCLUDE (qty);  -- PostgreSQL
```

`INCLUDE` (PostgreSQL 11+) stores `qty` in the index without sorting by it. SQLite has no `INCLUDE`, so `qty` goes in as a second key column, which works the same for this query:

```text
sqlite> EXPLAIN QUERY PLAN SELECT p.id, sum(oi.qty) AS units FROM products AS p JOIN order_items AS oi ON oi.product_id = p.id WHERE p.category = 'audio' GROUP BY p.id ORDER BY units DESC, p.id LIMIT 5;
QUERY PLAN
|--SCAN p
|--SEARCH oi USING COVERING INDEX order_items_product (product_id=?)
`--USE TEMP B-TREE FOR ORDER BY
```

> [!WARNING]
> Every index makes writes slower (each `INSERT` updates every index on the table) and takes disk space: here the SQLite file grew from 114 MB to 203 MB. Index for the queries you actually run, check with the plan that each index is used, and drop the ones that aren't.

## Step 5: rewrite so the index can work

Some queries are slow because of **how they're written**: the index exists, but the query hides the column from it.

### Sargable conditions

`one_day` was written as "the date part of `ordered_at` is 1 June". With the `ordered_at` index in place, SQLite still reads all of it:

```text
sqlite> EXPLAIN QUERY PLAN SELECT count(*) FROM orders WHERE date(ordered_at) = '2025-06-01';
QUERY PLAN
`--SCAN orders USING COVERING INDEX orders_ordered_at
```

The index is sorted by `ordered_at`, not by `date(ordered_at)`, so the database has to compute `date()` for every entry. A condition an index can use is called **sargable** ("search argument able"): the bare column on one side, a value on the other. Ask for the same day as a **range**:

```text
sqlite> EXPLAIN QUERY PLAN SELECT count(*) FROM orders WHERE ordered_at >= '2025-06-01' AND ordered_at < '2025-06-02';
QUERY PLAN
`--SEARCH orders USING COVERING INDEX orders_ordered_at (ordered_at>? AND ordered_at<?)
```

PostgreSQL shows the difference in milliseconds:

```text
bigshop=# EXPLAIN (ANALYZE, COSTS OFF) SELECT count(*) FROM orders WHERE ordered_at::date = DATE '2025-06-01';
                                         QUERY PLAN
--------------------------------------------------------------------------------------------
 Finalize Aggregate (actual time=30.813..34.548 rows=1 loops=1)
   ->  Gather (actual time=30.639..34.539 rows=3 loops=1)
         Workers Planned: 2
         Workers Launched: 2
         ->  Partial Aggregate (actual time=27.860..27.861 rows=1 loops=3)
               ->  Parallel Seq Scan on orders (actual time=0.071..27.807 rows=445 loops=3)
                     Filter: ((ordered_at)::date = '2025-06-01'::date)
                     Rows Removed by Filter: 332888
 Planning Time: 0.093 ms
 Execution Time: 34.602 ms
(10 rows)

bigshop=# EXPLAIN (ANALYZE, COSTS OFF) SELECT count(*) FROM orders WHERE ordered_at >= TIMESTAMP '2025-06-01' AND ordered_at < TIMESTAMP '2025-06-02';
                                                                           QUERY PLAN
----------------------------------------------------------------------------------------------------------------------------------------------------------------
 Aggregate (actual time=0.712..0.713 rows=1 loops=1)
   ->  Index Only Scan using orders_ordered_at on orders (actual time=0.418..0.650 rows=1335 loops=1)
         Index Cond: ((ordered_at >= '2025-06-01 00:00:00'::timestamp without time zone) AND (ordered_at < '2025-06-02 00:00:00'::timestamp without time zone))
         Heap Fetches: 0
 Planning Time: 0.148 ms
 Execution Time: 0.737 ms
(6 rows)
```

Both return 1,335. Use `>=` the start and `<` the next start (a **half-open** range) for any period: it never misses the last second of a day and never counts midnight twice.

### Keyset paging instead of OFFSET

`deep_page` shows page 45,001 with `LIMIT 20 OFFSET 900000`. The database can't jump to row 900,000; it has to count its way there:

```text
bigshop=# EXPLAIN (ANALYZE, COSTS OFF) SELECT id, customer_id FROM orders ORDER BY id LIMIT 20 OFFSET 900000;
                                          QUERY PLAN
----------------------------------------------------------------------------------------------
 Limit (actual time=104.436..104.440 rows=20 loops=1)
   ->  Index Scan using orders_pkey on orders (actual time=0.009..81.791 rows=900020 loops=1)
 Planning Time: 0.105 ms
 Execution Time: 104.454 ms
(4 rows)
```

900,020 rows read to show 20. **Keyset paging** remembers where the last page ended and asks for what comes after it:

```text
bigshop=# EXPLAIN (ANALYZE, COSTS OFF) SELECT id, customer_id FROM orders WHERE id > 900000 ORDER BY id LIMIT 20;
                                       QUERY PLAN
-----------------------------------------------------------------------------------------
 Limit (actual time=0.012..0.015 rows=20 loops=1)
   ->  Index Scan using orders_pkey on orders (actual time=0.011..0.014 rows=20 loops=1)
         Index Cond: (id > 900000)
 Planning Time: 0.084 ms
 Execution Time: 0.025 ms
(5 rows)
```

Every page now costs the same, however deep. The price is that you can only go to the **next** (or previous) page, not jump to page 45,001, which is what infinite scroll and "load more" do anyway. Practice 2 pages by a column that has ties.

### NOT EXISTS instead of NOT IN

`quiet_customers` was written with `NOT IN (SELECT customer_id FROM orders WHERE ...)`. Rewritten with `NOT EXISTS` and the `(customer_id, ordered_at)` index, it's faster on both engines, but the bigger reason to prefer it is **correctness**: if the subquery ever returns a NULL, `x NOT IN (...)` is never true and the query silently returns nothing (the [NULL page](/sql-reference/null) shows this). `NOT EXISTS` has no such trap.

### One UPDATE instead of a loop

`cancel_stale`'s slow version is the way programs are often written: fetch the ids, then send one `UPDATE` per order:

```python
ids = [r[0] for r in conn.execute("SELECT id FROM orders WHERE status = 'pending' AND ordered_at < ...")]
for order_id in ids:
    conn.execute("UPDATE orders SET status = 'cancelled' WHERE id = %s", (order_id,))
```

The fast version is one **set-based** statement that does all 8,200 rows at once:

```sql
UPDATE orders SET status = 'cancelled'
WHERE status = 'pending' AND ordered_at < TIMESTAMP '2024-03-01';
```

On PostgreSQL that's 736 ms against 196 ms: the loop pays for 8,200 round trips to the server. On SQLite, which runs inside your program with no network in between, the gap is small (164 ms against 135 ms). Round trips are the cost that grows with distance; set-based SQL removes them.

## Step 6: when no index helps

`monthly_revenue` adds up every order line of 2025: half the database. No index makes reading a million rows cheap. When a big report runs often and its data changes slowly, **compute it once** and keep the result.

In SQLite that's a summary table:

```sql
CREATE TABLE daily_sales (
    day    TEXT PRIMARY KEY,               -- 'YYYY-MM-DD'
    month  TEXT NOT NULL,                  -- 'YYYY-MM'
    cents  INTEGER NOT NULL
) STRICT;
INSERT INTO daily_sales (day, month, cents)
SELECT substr(o.ordered_at, 1, 10), substr(o.ordered_at, 1, 7), sum(oi.qty * oi.unit_cents)
FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id
WHERE o.status <> 'cancelled'
GROUP BY 1, 2;
```

PostgreSQL has this built in as a **materialized view**: a view whose result is stored, recomputed with `REFRESH MATERIALIZED VIEW`:

```sql
CREATE MATERIALIZED VIEW daily_sales AS
SELECT o.ordered_at::date AS day, to_char(o.ordered_at, 'YYYY-MM') AS month,
       sum(oi.qty * oi.unit_cents) AS cents
FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id
WHERE o.status <> 'cancelled'
GROUP BY 1, 2;
CREATE UNIQUE INDEX daily_sales_day ON daily_sales (day);
```

The report then reads 730 small rows instead of two million: 672 ms became 0.16 ms on SQLite, and 571 ms became 0.63 ms on PostgreSQL.

```text
sqlite> SELECT month, sum(cents) AS cents FROM daily_sales WHERE month >= '2025-01' GROUP BY month ORDER BY month LIMIT 3;
┌─────────┬────────────┐
│  month  │   cents    │
├─────────┼────────────┤
│ 2025-01 │ 5154955182 │
│ 2025-02 │ 4694440635 │
│ 2025-03 │ 5165647129 │
└─────────┴────────────┘
```

The catch is **freshness**: the summary is only as new as its last refresh. That's fine for "revenue by month" and wrong for "is this book on the shelf". Practice 3 keeps it up to date.

## Step 7: the results

After running `fixes-sqlite.sql` (all of Steps 4 and 6) and switching to the fast queries:

| Query | SQLite before | SQLite after | PostgreSQL before | PostgreSQL after | Fix |
|---|---:|---:|---:|---:|---|
| `customer_orders` | 35.8 ms | 0.01 ms | 29.5 ms | 0.44 ms | multi-column index |
| `one_day` | 85.7 ms | 0.07 ms | 36.1 ms | 0.23 ms | range instead of `date()` |
| `email_lookup` | 3.8 ms | 0.004 ms | 16.4 ms | 0.11 ms | expression index |
| `stale_pending` | 40.0 ms | 0.04 ms | 27.7 ms | 0.17 ms | partial index |
| `deep_page` | 13.3 ms | 0.01 ms | 60.6 ms | 0.08 ms | keyset paging |
| `quiet_customers` | 55.7 ms | 34.7 ms | 47.0 ms | 41.5 ms | `NOT EXISTS` + index |
| `top_audio` | 144.0 ms | 16.5 ms | 63.5 ms | 19.8 ms | covering index |
| `one_order` | 0.006 ms | 0.027 ms | 0.28 ms | 1.31 ms | none needed |
| `monthly_revenue` | 672.3 ms | 0.16 ms | 571.0 ms | 0.63 ms | summary table / materialized view |
| `cancel_stale` | 163.6 ms | 135.3 ms | 735.5 ms | 195.6 ms | one `UPDATE` instead of a loop |

And the line that matters most: **every answer is the same** before and after, and on both engines. Some lessons from the table:

- The biggest wins came from **reading less**, not from clever SQL.
- `quiet_customers` barely moved: it genuinely has to check all 50,000 customers. Not every query can be instant; it has to be *fast enough*.
- `one_order` was already fine and stayed fine (sub-millisecond numbers jump around between runs).
- SQLite is often faster than PostgreSQL here because there's no network or separate server process. On a real server with many users writing at once, PostgreSQL's design pays off.

## Step 8: loading data fast

The other half of scale is **writing**. `batch.py` inserts the same 20,000 rows several ways:

```text
$ python3 batch.py dbname=bigshop
SQLite: one commit per row                           11.24 s
SQLite: one transaction, one execute per row          0.02 s
SQLite: one transaction, executemany                  0.01 s
PostgreSQL: one commit per row                        2.68 s
PostgreSQL: one transaction, one execute per row      1.29 s
PostgreSQL: one transaction, executemany              0.14 s
PostgreSQL: COPY                                      0.03 s
```

- **One commit per row** is the slowest by far: every commit waits for the disk to confirm the data is safe. SQLite in autocommit mode does that 20,000 times.
- **One transaction** commits once. For SQLite that alone is a 500× speed-up.
- For PostgreSQL, each `execute` is still a round trip to the server. **`executemany`** sends them in batches (psycopg pipelines them), and **`COPY`** streams all the rows in one go, the fastest way into PostgreSQL. From the `psql` shell, `\copy events FROM 'events.csv' WITH (FORMAT csv, HEADER)` does the same from a file.

For a big one-off load into PostgreSQL there's more you can do: create indexes **after** loading (building an index once is faster than updating it a million times), and run `ANALYZE` at the end.

## Practice

**1.** A report asks for June 2025 with `WHERE substr(ordered_at, 1, 7) = '2025-06'`. Check its plan in SQLite, rewrite it, and confirm the count doesn't change.

:::solution
```text
sqlite> EXPLAIN QUERY PLAN SELECT count(*) FROM orders WHERE substr(ordered_at, 1, 7) = '2025-06';
QUERY PLAN
`--SCAN orders USING COVERING INDEX orders_ordered_at
sqlite> EXPLAIN QUERY PLAN SELECT count(*) FROM orders WHERE ordered_at >= '2025-06-01' AND ordered_at < '2025-07-01';
QUERY PLAN
`--SEARCH orders USING COVERING INDEX orders_ordered_at (ordered_at>? AND ordered_at<?)
sqlite> SELECT count(*) FROM orders WHERE substr(ordered_at, 1, 7) = '2025-06';
40982
sqlite> SELECT count(*) FROM orders WHERE ordered_at >= '2025-06-01' AND ordered_at < '2025-07-01';
40982
```

`substr()` on the column hides it from the index (`SCAN`); the half-open range is sargable (`SEARCH`). The covering index makes even the scan fairly quick here, but on a table whose rows are wider it would read the whole table.
:::

**2.** The order list is shown newest first, `ORDER BY ordered_at DESC, id DESC`, 3 per page. Page 1 ends with order 968779 at `2025-12-30 23:56:18`. Write the query for page 2 with keyset paging. Why isn't `WHERE ordered_at < '2025-12-30 23:56:18'` enough?

:::hint
Several orders can share a timestamp. The "position" of the last row is the pair `(ordered_at, id)`, and both engines can compare pairs: `(a, b) < (x, y)`.
:::

:::solution
```sql
SELECT id, ordered_at FROM orders
WHERE (ordered_at, id) < (TIMESTAMP '2025-12-30 23:56:18', 968779)   -- SQLite: ('2025-12-30 23:56:18', 968779)
ORDER BY ordered_at DESC, id DESC
LIMIT 3;
```

```text
   id   |     ordered_at
--------+---------------------
 860374 | 2025-12-30 23:56:18
 205899 | 2025-12-30 23:56:18
 932378 | 2025-12-30 23:55:50
(3 rows)
```

SQLite returns the same three rows. Comparing only the time skips every other order from the same second:

```text
bigshop=# SELECT id, ordered_at FROM orders WHERE ordered_at < TIMESTAMP '2025-12-30 23:56:18' ORDER BY ordered_at DESC, id DESC LIMIT 3;
   id   |     ordered_at
--------+---------------------
 932378 | 2025-12-30 23:55:50
 138503 | 2025-12-30 23:55:50
  26375 | 2025-12-30 23:55:50
(3 rows)
```

Orders 860374 and 205899 would never be shown. Always page by a **unique** key: add the primary key as the tie-breaker, in both the `ORDER BY` and the comparison.
:::

**3.** A new order arrives for 30 December 2025. Bring `daily_sales` up to date: in SQLite for just that day, and in PostgreSQL for the whole view without blocking reports while it runs.

:::solution
SQLite: recompute one day and **upsert** it (insert, or update if the day exists):

```sql
INSERT INTO daily_sales (day, month, cents)
SELECT substr(o.ordered_at, 1, 10), substr(o.ordered_at, 1, 7), sum(oi.qty * oi.unit_cents)
FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id
WHERE o.status <> 'cancelled' AND o.ordered_at >= '2025-12-30' AND o.ordered_at < '2025-12-31'
GROUP BY 1, 2
ON CONFLICT (day) DO UPDATE SET cents = excluded.cents;
```

With one new line of 2 × 1999 cents, the day's total went from 171074820 to 171078818.

PostgreSQL:

```text
bigshop=# REFRESH MATERIALIZED VIEW CONCURRENTLY daily_sales;
REFRESH MATERIALIZED VIEW
Time: 1690.725 ms (00:01.691)
```

`CONCURRENTLY` lets reports keep reading the old contents while the new ones are computed; it needs a unique index on the view (`daily_sales_day`). It still recomputes **everything** (1.7 s here), so run it on a schedule, not after every order. For figures that must always be current, update a summary table from the code that writes orders, or with a trigger.
:::

## Project solution

> [!PROJECT]
> Build **shop-at-scale**: the schemas and generators for both engines, `bench.py` with the ten queries in slow and fast versions, `fixes-sqlite.sql` and `fixes-pg.sql`, and a `check.sh` that builds each database, benchmarks before and after, and fails if any answer changed or the two engines disagree.

:::solution Project solution
```text
shop-at-scale/
├── batch.py
├── bench.py
├── check.sh
├── fixes-pg.sql
├── fixes-sqlite.sql
├── generate-pg.sql
├── generate-sqlite.sql
├── schema-pg.sql
└── schema-sqlite.sql
```

`schema-pg.sql`:

```sql
-- schema-pg.sql: the big shop (PostgreSQL). No indexes yet apart from the keys.
CREATE TABLE customers (
    id       integer PRIMARY KEY,
    name     text NOT NULL,
    email    text NOT NULL,
    country  text NOT NULL,
    joined   date NOT NULL
);
CREATE TABLE products (
    id           integer PRIMARY KEY,
    name         text NOT NULL,
    category     text NOT NULL,
    price_cents  integer NOT NULL
);
CREATE TABLE orders (
    id           integer PRIMARY KEY,
    customer_id  integer NOT NULL REFERENCES customers(id),
    ordered_at   timestamp NOT NULL,    -- UTC
    status       text NOT NULL
);
CREATE TABLE order_items (
    order_id     integer NOT NULL REFERENCES orders(id),
    product_id   integer NOT NULL REFERENCES products(id),
    qty          integer NOT NULL,
    unit_cents   integer NOT NULL,
    PRIMARY KEY (order_id, product_id)
);
```

`generate-pg.sql`:

```sql
-- generate-pg.sql: 50,000 customers, 2,000 products, 1,000,000 orders and about 2 million items.
-- The same formulas as generate-sqlite.sql, so both engines hold identical data.
BEGIN;

INSERT INTO customers (id, name, email, country, joined)
SELECT i, 'Customer ' || i, 'c' || i || '@example.com',
       (ARRAY['US', 'UK', 'DE', 'FR', 'JP', 'BR', 'IN', 'CA'])[i % 8 + 1],
       DATE '2023-01-01' + (i * 37 % 1000)
FROM generate_series(1, 50000) AS i;

INSERT INTO products (id, name, category, price_cents)
SELECT i, 'Product ' || i,
       (ARRAY['audio', 'books', 'cables', 'cameras', 'desks', 'displays', 'games', 'lighting',
              'peripherals', 'storage'])[i % 10 + 1],
       500 + (i * 7919 % 49500)
FROM generate_series(1, 2000) AS i;

INSERT INTO orders (id, customer_id, ordered_at, status)
SELECT i, 1 + (i::bigint * 7919 % 50000),
       TIMESTAMP '2024-01-01' + ((i::bigint * i * 7 + i::bigint * 104729) % 63072000) * INTERVAL '1 second',
       CASE WHEN (i / 7) % 20 = 0 THEN 'cancelled' WHEN (i / 7) % 20 IN (1, 2) THEN 'pending'
            WHEN (i / 7) % 20 = 3 THEN 'paid' ELSE 'shipped' END
FROM generate_series(1, 1000000) AS i;

INSERT INTO order_items (order_id, product_id, qty, unit_cents)
SELECT o.id, p.id, 1 + (o.id * 7 + k) % 4, p.price_cents
FROM orders AS o
CROSS JOIN generate_series(1, 3) AS k
JOIN products AS p ON p.id = 1 + ((o.id::bigint * 31 + k * 7919) % (100 + o.id % 1901))  -- low ids sell more
WHERE k <= 1 + o.id % 3;

COMMIT;
ANALYZE;
```

`fixes-sqlite.sql`:

```sql
-- fixes-sqlite.sql: the indexes and the summary table the rewritten queries use (SQLite)

-- a customer's orders, newest first: equality column first, then the sort column
CREATE INDEX orders_customer_time ON orders (customer_id, ordered_at);
-- time ranges: a day, a month, everything since a date
CREATE INDEX orders_ordered_at ON orders (ordered_at);
-- lookups by email typed in any case: index the expression the query uses
CREATE INDEX customers_email_lower ON customers (lower(email));
-- only pending orders, which are a few percent of the table
CREATE INDEX orders_pending ON orders (ordered_at) WHERE status = 'pending';
-- items by product, carrying qty so the index alone answers "units sold"
CREATE INDEX order_items_product ON order_items (product_id, qty);

-- revenue per day, computed once instead of on every report
CREATE TABLE daily_sales (
    day    TEXT PRIMARY KEY,               -- 'YYYY-MM-DD'
    month  TEXT NOT NULL,                  -- 'YYYY-MM'
    cents  INTEGER NOT NULL
) STRICT;
INSERT INTO daily_sales (day, month, cents)
SELECT substr(o.ordered_at, 1, 10), substr(o.ordered_at, 1, 7), sum(oi.qty * oi.unit_cents)
FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id
WHERE o.status <> 'cancelled'
GROUP BY 1, 2;

ANALYZE;
```

`fixes-pg.sql`:

```sql
-- fixes-pg.sql: the indexes and the summary the rewritten queries use (PostgreSQL)

CREATE INDEX orders_customer_time ON orders (customer_id, ordered_at);
CREATE INDEX orders_ordered_at ON orders (ordered_at);
CREATE INDEX customers_email_lower ON customers (lower(email));
CREATE INDEX orders_pending ON orders (ordered_at) WHERE status = 'pending';
-- INCLUDE adds qty to the index without making it part of the key (an index-only scan)
CREATE INDEX order_items_product ON order_items (product_id) INCLUDE (qty);

-- revenue per day, stored; REFRESH MATERIALIZED VIEW daily_sales recomputes it
CREATE MATERIALIZED VIEW daily_sales AS
SELECT o.ordered_at::date AS day, to_char(o.ordered_at, 'YYYY-MM') AS month,
       sum(oi.qty * oi.unit_cents) AS cents
FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id
WHERE o.status <> 'cancelled'
GROUP BY 1, 2;
CREATE UNIQUE INDEX daily_sales_day ON daily_sales (day);

VACUUM ANALYZE;
```

`bench.py`:

```python
"""bench.py: time ten report queries on the big shop, before and after the fixes.

    python3 bench.py sqlite shop.db              the original queries
    python3 bench.py sqlite shop.db --fixed      the rewritten queries (run fixes-sqlite.sql first)
    python3 bench.py pg dbname=bigshop [--fixed] the same on PostgreSQL (needs psycopg)
    add --answers FILE to save each query's answer for comparing runs

Each query runs three times; the middle time is reported, so one slow run (a cold
cache) doesn't decide the result. Every answer is reduced to a short hash, and
check.sh compares the hashes: a fix that changes an answer is a bug, not a speed-up.
"""
import argparse
import hashlib
import statistics
import time
from decimal import Decimal

# name: {"slow": {engine: sql}, "fast": {engine: sql}}. "both" means the same SQL on both engines.
QUERIES = {
    "customer_orders": {
        "slow": {"both": "SELECT id, ordered_at, status FROM orders WHERE customer_id = 4242 "
                         "ORDER BY ordered_at DESC, id DESC LIMIT 10"},
        "fast": {"both": "SELECT id, ordered_at, status FROM orders WHERE customer_id = 4242 "
                         "ORDER BY ordered_at DESC, id DESC LIMIT 10"},
    },
    "one_day": {
        "slow": {"sqlite": "SELECT count(*) FROM orders WHERE date(ordered_at) = '2025-06-01'",
                 "pg": "SELECT count(*) FROM orders WHERE ordered_at::date = DATE '2025-06-01'"},
        "fast": {"sqlite": "SELECT count(*) FROM orders "
                           "WHERE ordered_at >= '2025-06-01' AND ordered_at < '2025-06-02'",
                 "pg": "SELECT count(*) FROM orders "
                       "WHERE ordered_at >= TIMESTAMP '2025-06-01' AND ordered_at < TIMESTAMP '2025-06-02'"},
    },
    "email_lookup": {
        "slow": {"both": "SELECT id, name FROM customers WHERE lower(email) = lower('C31337@Example.com')"},
        "fast": {"both": "SELECT id, name FROM customers WHERE lower(email) = lower('C31337@Example.com')"},
    },
    "stale_pending": {
        "slow": {"sqlite": "SELECT count(*), min(ordered_at) FROM orders "
                           "WHERE status = 'pending' AND ordered_at < '2024-01-08'",
                 "pg": "SELECT count(*), min(ordered_at) FROM orders "
                       "WHERE status = 'pending' AND ordered_at < TIMESTAMP '2024-01-08'"},
        "fast": {"sqlite": "SELECT count(*), min(ordered_at) FROM orders "
                           "WHERE status = 'pending' AND ordered_at < '2024-01-08'",
                 "pg": "SELECT count(*), min(ordered_at) FROM orders "
                       "WHERE status = 'pending' AND ordered_at < TIMESTAMP '2024-01-08'"},
    },
    "deep_page": {
        "slow": {"both": "SELECT id, customer_id FROM orders ORDER BY id LIMIT 20 OFFSET 900000"},
        "fast": {"both": "SELECT id, customer_id FROM orders WHERE id > 900000 ORDER BY id LIMIT 20"},
    },
    "quiet_customers": {
        "slow": {"sqlite": "SELECT count(*) FROM customers AS c WHERE c.id NOT IN "
                           "(SELECT customer_id FROM orders WHERE ordered_at >= '2025-12-01')",
                 "pg": "SELECT count(*) FROM customers AS c WHERE c.id NOT IN "
                       "(SELECT customer_id FROM orders WHERE ordered_at >= TIMESTAMP '2025-12-01')"},
        "fast": {"sqlite": "SELECT count(*) FROM customers AS c WHERE NOT EXISTS "
                           "(SELECT 1 FROM orders AS o WHERE o.customer_id = c.id AND o.ordered_at >= '2025-12-01')",
                 "pg": "SELECT count(*) FROM customers AS c WHERE NOT EXISTS "
                       "(SELECT 1 FROM orders AS o WHERE o.customer_id = c.id "
                       "AND o.ordered_at >= TIMESTAMP '2025-12-01')"},
    },
    "top_audio": {
        "slow": {"both": "SELECT p.id, sum(oi.qty) AS units FROM products AS p "
                         "JOIN order_items AS oi ON oi.product_id = p.id WHERE p.category = 'audio' "
                         "GROUP BY p.id ORDER BY units DESC, p.id LIMIT 5"},
        "fast": {"both": "SELECT p.id, sum(oi.qty) AS units FROM products AS p "
                         "JOIN order_items AS oi ON oi.product_id = p.id WHERE p.category = 'audio' "
                         "GROUP BY p.id ORDER BY units DESC, p.id LIMIT 5"},
    },
    "one_order": {
        "slow": {"both": "SELECT p.name, oi.qty, oi.unit_cents FROM order_items AS oi "
                         "JOIN products AS p ON p.id = oi.product_id WHERE oi.order_id = 777777 ORDER BY p.name"},
        "fast": {"both": "SELECT p.name, oi.qty, oi.unit_cents FROM order_items AS oi "
                         "JOIN products AS p ON p.id = oi.product_id WHERE oi.order_id = 777777 ORDER BY p.name"},
    },
    "monthly_revenue": {
        "slow": {"sqlite": "SELECT substr(o.ordered_at, 1, 7) AS month, sum(oi.qty * oi.unit_cents) AS cents "
                           "FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id "
                           "WHERE o.status <> 'cancelled' AND o.ordered_at >= '2025-01-01' "
                           "GROUP BY month ORDER BY month",
                 "pg": "SELECT to_char(o.ordered_at, 'YYYY-MM') AS month, sum(oi.qty * oi.unit_cents) AS cents "
                       "FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id "
                       "WHERE o.status <> 'cancelled' AND o.ordered_at >= TIMESTAMP '2025-01-01' "
                       "GROUP BY month ORDER BY month"},
        "fast": {"both": "SELECT month, sum(cents) AS cents FROM daily_sales "
                         "WHERE month >= '2025-01' GROUP BY month ORDER BY month"},
    },
    "cancel_stale": {
        # a write: run inside a transaction that is rolled back, so the data never changes
        "slow": {"loop": True},
        "fast": {"sqlite": "UPDATE orders SET status = 'cancelled' "
                           "WHERE status = 'pending' AND ordered_at < '2024-03-01'",
                 "pg": "UPDATE orders SET status = 'cancelled' "
                       "WHERE status = 'pending' AND ordered_at < TIMESTAMP '2024-03-01'"},
    },
}
STALE = {"sqlite": "'2024-03-01'", "pg": "TIMESTAMP '2024-03-01'"}


def connect(engine, target):
    if engine == "sqlite":
        import sqlite3
        conn = sqlite3.connect(target, autocommit=True)
        return conn, "?"
    import psycopg
    return psycopg.connect(target, autocommit=True), "%s"


def normalise(value):
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if hasattr(value, "isoformat"):
        return value.isoformat(sep=" ") if hasattr(value, "hour") else value.isoformat()
    return value


def run_loop(conn, engine, mark):
    """The slow way to cancel stale orders: fetch the ids, then one UPDATE per order."""
    ids = [r[0] for r in conn.execute(
        f"SELECT id FROM orders WHERE status = 'pending' AND ordered_at < {STALE[engine]}").fetchall()]
    for order_id in ids:
        conn.execute(f"UPDATE orders SET status = 'cancelled' WHERE id = {mark}", (order_id,))
    return len(ids)


def run_once(conn, engine, mark, sql):
    """Return (seconds, rows)."""
    write = sql is None or sql.lstrip().upper().startswith("UPDATE")
    start = time.perf_counter()
    if write:
        conn.execute("BEGIN")
        try:
            if sql is None:
                changed = run_loop(conn, engine, mark)
            else:
                changed = conn.execute(sql).rowcount
            rows = [(changed,)]
        finally:
            conn.execute("ROLLBACK")
    else:
        rows = conn.execute(sql).fetchall()
    return time.perf_counter() - start, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("engine", choices=["sqlite", "pg"])
    parser.add_argument("target", help="SQLite file, or a PostgreSQL connection string")
    parser.add_argument("--fixed", action="store_true", help="run the rewritten queries")
    parser.add_argument("--only", help="run just this query")
    parser.add_argument("--answers", help="write 'name hash' lines to this file")
    args = parser.parse_args()
    conn, mark = connect(args.engine, args.target)
    version = "fast" if args.fixed else "slow"
    answers = []
    print(f"{'query':<16} {'ms':>9}  rows  answer")
    for name, versions in QUERIES.items():
        if args.only and name != args.only:
            continue
        q = versions[version]
        sql = None if q.get("loop") else q.get("both", q.get(args.engine))
        times, rows = [], None
        for _ in range(3):
            seconds, rows = run_once(conn, args.engine, mark, sql)
            times.append(seconds)
        rows = [tuple(normalise(v) for v in r) for r in rows]
        digest = hashlib.sha256(repr(rows).encode()).hexdigest()[:10]
        answers.append(f"{name} {digest}")
        print(f"{name:<16} {statistics.median(times) * 1000:>9.3f}  {len(rows):>4}  {digest}")
    if args.answers:
        with open(args.answers, "w", encoding="utf-8") as f:
            f.write("\n".join(answers) + "\n")
    conn.close()


if __name__ == "__main__":
    main()
```

`batch.py`:

```python
"""batch.py: load 20,000 rows four ways and time each (SQLite, and PostgreSQL if a dsn is given).

    python3 batch.py                      SQLite only
    python3 batch.py dbname=bigshop       SQLite and PostgreSQL (needs psycopg)
"""
import os
import sqlite3
import sys
import time

ROWS = [(i, f"Event {i}", i % 97) for i in range(1, 20001)]


def timed(label, fn):
    start = time.perf_counter()
    fn()
    print(f"{label:<50} {time.perf_counter() - start:>7.2f} s")


def sqlite_runs():
    path = "batch.db"
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path, autocommit=True)
    conn.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, name TEXT, score INTEGER) STRICT")

    def one_commit_per_row():
        for row in ROWS:
            conn.execute("INSERT INTO events VALUES (?, ?, ?)", row)   # autocommit: each is its own transaction

    def one_transaction():
        conn.execute("BEGIN")
        for row in ROWS:
            conn.execute("INSERT INTO events VALUES (?, ?, ?)", row)
        conn.execute("COMMIT")

    def executemany():
        conn.execute("BEGIN")
        conn.executemany("INSERT INTO events VALUES (?, ?, ?)", ROWS)
        conn.execute("COMMIT")

    for label, fn in (("SQLite: one commit per row", one_commit_per_row),
                      ("SQLite: one transaction, one execute per row", one_transaction),
                      ("SQLite: one transaction, executemany", executemany)):
        conn.execute("DELETE FROM events")
        timed(label, fn)
    conn.close()
    os.remove(path)


def pg_runs(dsn):
    import psycopg
    conn = psycopg.connect(dsn, autocommit=True)
    conn.execute("DROP TABLE IF EXISTS events")
    conn.execute("CREATE TABLE events (id integer PRIMARY KEY, name text, score integer)")

    def one_commit_per_row():
        for row in ROWS:
            conn.execute("INSERT INTO events VALUES (%s, %s, %s)", row)

    def one_transaction():
        with conn.transaction():
            for row in ROWS:
                conn.execute("INSERT INTO events VALUES (%s, %s, %s)", row)

    def executemany():
        with conn.transaction():
            conn.cursor().executemany("INSERT INTO events VALUES (%s, %s, %s)", ROWS)

    def copy():
        with conn.transaction():
            with conn.cursor().copy("COPY events (id, name, score) FROM STDIN") as cp:
                for row in ROWS:
                    cp.write_row(row)

    for label, fn in (("PostgreSQL: one commit per row", one_commit_per_row),
                      ("PostgreSQL: one transaction, one execute per row", one_transaction),
                      ("PostgreSQL: one transaction, executemany", executemany),
                      ("PostgreSQL: COPY", copy)):
        conn.execute("TRUNCATE events")
        timed(label, fn)
    conn.execute("DROP TABLE events")
    conn.close()


sqlite_runs()
if len(sys.argv) > 1:
    pg_runs(sys.argv[1])
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - build the big shop, run the benchmark before and after the fixes, and make sure
# no fix changed an answer: sh check.sh [sqlite|pg|both]   (default: both)
# PostgreSQL needs a local server and psycopg (pip install "psycopg[binary]"); set PYTHON to the
# interpreter that has it, e.g. PYTHON=.venv/bin/python sh check.sh
set -eu
cd "$(dirname "$0")"
which=${1:-both}
py=${PYTHON:-python3}

same() {  # same FILE1 FILE2 WHAT
    if diff -u "$1" "$2"; then echo "$3: every answer matches"; else echo "$3: answers differ" >&2; exit 1; fi
}

if [ "$which" != pg ]; then
    rm -f check.db
    sqlite3 check.db < schema-sqlite.sql
    sqlite3 check.db < generate-sqlite.sql
    echo "== SQLite, before"
    "$py" bench.py sqlite check.db --answers before-sqlite.txt
    sqlite3 check.db < fixes-sqlite.sql
    echo "== SQLite, after"
    "$py" bench.py sqlite check.db --fixed --answers after-sqlite.txt
    same before-sqlite.txt after-sqlite.txt "SQLite before and after"
    rm -f check.db
fi

if [ "$which" != sqlite ]; then
    dropdb --if-exists shop_check 2>/dev/null
    createdb shop_check
    psql -X -q -v ON_ERROR_STOP=1 -d shop_check -f schema-pg.sql
    psql -X -q -v ON_ERROR_STOP=1 -d shop_check -f generate-pg.sql
    echo "== PostgreSQL, before"
    "$py" bench.py pg dbname=shop_check --answers before-pg.txt
    psql -X -q -v ON_ERROR_STOP=1 -d shop_check -f fixes-pg.sql
    echo "== PostgreSQL, after"
    "$py" bench.py pg dbname=shop_check --fixed --answers after-pg.txt
    same before-pg.txt after-pg.txt "PostgreSQL before and after"
    dropdb shop_check
fi

if [ "$which" = both ]; then
    same before-sqlite.txt before-pg.txt "SQLite and PostgreSQL"
fi
rm -f before-*.txt after-*.txt
```

```text
$ PYTHON=.venv/bin/python sh check.sh
== SQLite, before
query                   ms  rows  answer
customer_orders     35.781    10  14a36f3ad0
one_day             85.738     1  8f6b29e305
email_lookup         3.847     1  47a675a59c
stale_pending       40.007     1  404f37bbf9
deep_page           13.278    20  3907eecb09
quiet_customers     55.736     1  1e0d8376e8
top_audio          144.048     5  602217d607
one_order            0.006     1  dc6448eaf5
monthly_revenue    672.292    12  cf9284aba0
cancel_stale       163.568     1  efcc88c907
== SQLite, after
query                   ms  rows  answer
customer_orders      0.014    10  14a36f3ad0
one_day              0.072     1  8f6b29e305
email_lookup         0.004     1  47a675a59c
stale_pending        0.038     1  404f37bbf9
deep_page            0.009    20  3907eecb09
quiet_customers     34.671     1  1e0d8376e8
top_audio           16.505     5  602217d607
one_order            0.027     1  dc6448eaf5
monthly_revenue      0.160    12  cf9284aba0
cancel_stale       135.337     1  efcc88c907
SQLite before and after: every answer matches
== PostgreSQL, before
query                   ms  rows  answer
customer_orders     29.514    10  14a36f3ad0
one_day             36.102     1  8f6b29e305
email_lookup        16.366     1  47a675a59c
stale_pending       27.715     1  404f37bbf9
deep_page           60.569    20  3907eecb09
quiet_customers     46.965     1  1e0d8376e8
top_audio           63.540     5  602217d607
one_order            0.281     1  dc6448eaf5
monthly_revenue    571.024    12  cf9284aba0
cancel_stale       735.528     1  efcc88c907
== PostgreSQL, after
query                   ms  rows  answer
customer_orders      0.438    10  14a36f3ad0
one_day              0.229     1  8f6b29e305
email_lookup         0.107     1  47a675a59c
stale_pending        0.170     1  404f37bbf9
deep_page            0.083    20  3907eecb09
quiet_customers     41.540     1  1e0d8376e8
top_audio           19.774     5  602217d607
one_order            1.307     1  dc6448eaf5
monthly_revenue      0.632    12  cf9284aba0
cancel_stale       195.568     1  efcc88c907
PostgreSQL before and after: every answer matches
SQLite and PostgreSQL: every answer matches
```

Your times will differ; your answer hashes should be exactly these, because the data is generated the same way everywhere. The whole check takes about a minute. `sh check.sh sqlite` skips PostgreSQL.
:::

> [!CHALLENGE]
> Add three queries of your own to `bench.py` (ideas: "the 10 customers who spent most in 2025", "products never ordered", "orders per hour of the day"). Measure them, read their plans, fix the slow ones, and keep the answers identical. Then grow the data to 10 million orders and see which fixes still hold.

## Quick reference

| Task | SQLite | PostgreSQL |
|---|---|---|
| numbers 1 to N | `WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < N)` | `generate_series(1, N)` |
| see the plan | `EXPLAIN QUERY PLAN ...` or `.eqp on` | `EXPLAIN ...` |
| run it and time each step | `.timer on` | `EXPLAIN (ANALYZE) ...` |
| update statistics | `ANALYZE` | `ANALYZE` (autovacuum also does it) |
| multi-column index | `(equality column, sort or range column)` | same |
| covering index | add the columns as extra keys | `INCLUDE (cols)` |
| partial index | `CREATE INDEX ... WHERE status = 'pending'` | same |
| expression index | `CREATE INDEX ... (lower(email))` | same |
| sargable date filter | `col >= start AND col < next_start` | same |
| keyset page | `WHERE (t, id) < (?, ?) ORDER BY t DESC, id DESC LIMIT n` | same |
| stored report | summary table + upsert | `MATERIALIZED VIEW` + `REFRESH ... CONCURRENTLY` |
| fast load | one transaction + `executemany` | `COPY` (or `\copy` in psql) |

## Self-check

1. A table has an index on `(customer_id, ordered_at)`. Which of these can use it: `WHERE customer_id = 5`, `WHERE ordered_at > '2025-01-01'`, `WHERE customer_id = 5 AND ordered_at > '2025-01-01'`?

:::answer
The first and the third. The index is sorted by `customer_id` first, so it can find one customer, or one customer's range of times. It can't find a range of times across all customers, because those are scattered through the index; that needs an index that starts with `ordered_at`.
:::

2. Why is `WHERE date(ordered_at) = '2025-06-01'` slow even with an index on `ordered_at`?

:::answer
The index is sorted by `ordered_at`, but the condition compares `date(ordered_at)`, so the database has to compute it for every row. Rewrite it as the range `ordered_at >= '2025-06-01' AND ordered_at < '2025-06-02'`, or index the expression itself.
:::

3. What does `Rows Removed by Filter: 333327` in a plan tell you?

:::answer
That this step read 333,327 rows it then threw away. A large number there, next to a small number of rows returned, usually means a missing or unusable index.
:::

4. Why is inserting 20,000 rows with one commit per row so slow, and what are the two fixes?

:::answer
Each commit waits for the data to be safely on disk, and 20,000 waits add up. Wrap the inserts in one transaction (one commit), and send them in bulk: `executemany`, or `COPY` in PostgreSQL, which also removes the per-row round trips to the server.
:::
