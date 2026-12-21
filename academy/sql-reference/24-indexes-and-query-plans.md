---
title: Indexes and query plans
group: Changing data and schema
summary: What an index is, reading EXPLAIN in SQLite and PostgreSQL, scans versus index searches, multi-column and covering indexes, when an index can't help, and what indexes cost.
---
Without an index, finding rows means reading the whole table: a **scan**. An **index** is a sorted copy of one or more columns, with a pointer back to each row, so the database can jump to the rows it wants (a **search** or **seek**), like a book's index.

The shop's tables are too small for this to matter, so this page adds a table of a page-view log with 100,000 rows:

```sql
CREATE TABLE page_views (
    id          INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    path        TEXT NOT NULL,
    viewed_at   TEXT NOT NULL
) STRICT;
WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 100000)
INSERT INTO page_views (customer_id, path, viewed_at)
SELECT i % 8 + 1,
       '/product/' || (i % 10 + 1),
       datetime('2026-01-01', '+' || (i * 2) || ' minutes')
FROM n;
ANALYZE;
```

```sql
CREATE TABLE page_views (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id integer NOT NULL,
    path        text NOT NULL,
    viewed_at   timestamp NOT NULL
);
INSERT INTO page_views (customer_id, path, viewed_at)
SELECT i % 8 + 1,
       '/product/' || (i % 10 + 1),
       TIMESTAMP '2026-01-01' + i * INTERVAL '2 minutes'
FROM generate_series(1, 100000) AS i;
ANALYZE page_views;
```

## Asking for the plan

Put `EXPLAIN QUERY PLAN` (SQLite) or `EXPLAIN` (PostgreSQL) in front of a query to see how the database will run it, without running it.

```sql
EXPLAIN QUERY PLAN
SELECT COUNT(*) FROM page_views WHERE viewed_at >= '2026-03-01' AND viewed_at < '2026-03-02';
```

```text
QUERY PLAN
`--SCAN page_views
```

```sql
EXPLAIN (COSTS OFF)
SELECT COUNT(*) FROM page_views WHERE viewed_at >= '2026-03-01' AND viewed_at < '2026-03-02';
```

```text
                                                                        QUERY PLAN
----------------------------------------------------------------------------------------------------------------------------------------------------------
 Aggregate
   ->  Seq Scan on page_views
         Filter: ((viewed_at >= '2026-03-01 00:00:00'::timestamp without time zone) AND (viewed_at < '2026-03-02 00:00:00'::timestamp without time zone))
(3 rows)
```

`SCAN` and `Seq Scan` both mean "read every row". (PostgreSQL may split a big scan across workers: that's the `Gather` and `Parallel` lines.) `COSTS OFF` hides PostgreSQL's cost estimates, which are useful but differ from machine to machine.

## Adding an index

```sql
CREATE INDEX page_views_viewed_at ON page_views (viewed_at);
```

```sql
EXPLAIN QUERY PLAN
SELECT COUNT(*) FROM page_views WHERE viewed_at >= '2026-03-01' AND viewed_at < '2026-03-02';
```

```text
QUERY PLAN
`--SEARCH page_views USING COVERING INDEX page_views_viewed_at (viewed_at>? AND viewed_at<?)
```

```sql
EXPLAIN (COSTS OFF)
SELECT COUNT(*) FROM page_views WHERE viewed_at >= '2026-03-01' AND viewed_at < '2026-03-02';
```

```text
                                                                          QUERY PLAN
--------------------------------------------------------------------------------------------------------------------------------------------------------------
 Aggregate
   ->  Index Only Scan using page_views_viewed_at on page_views
         Index Cond: ((viewed_at >= '2026-03-01 00:00:00'::timestamp without time zone) AND (viewed_at < '2026-03-02 00:00:00'::timestamp without time zone))
(3 rows)
```

Now SQLite says `SEARCH ... USING COVERING INDEX`, and PostgreSQL uses an `Index Only Scan`: both read just the slice of the index for that day (720 rows) instead of 100,000. "Covering" and "only" mean the index alone holds every column the query needs, so the table itself isn't touched.

To see real timings in PostgreSQL, `EXPLAIN ANALYZE` runs the query and reports actual rows and times per step. In the `sqlite3` shell, `.timer on` prints how long each statement takes.

## Multi-column indexes

"This customer's views on 1 March" can use the `viewed_at` index to find the day, but then has to check every row from that day for the customer. An index on `(customer_id, viewed_at)` is sorted by customer, then by time within each customer, so it finds exactly the rows wanted. It also serves everything the old index did for queries that name a customer, so replace it:

```sql
DROP INDEX page_views_viewed_at;
CREATE INDEX page_views_customer_time ON page_views (customer_id, viewed_at);
```

```sql
EXPLAIN QUERY PLAN
SELECT path, viewed_at FROM page_views
WHERE customer_id = 3 AND viewed_at >= '2026-03-01' AND viewed_at < '2026-03-02'
ORDER BY viewed_at;
```

```text
QUERY PLAN
`--SEARCH page_views USING INDEX page_views_customer_time (customer_id=? AND viewed_at>? AND viewed_at<?)
```

```sql
EXPLAIN (COSTS OFF)
SELECT path, viewed_at FROM page_views
WHERE customer_id = 3 AND viewed_at >= '2026-03-01' AND viewed_at < '2026-03-02'
ORDER BY viewed_at;
```

```text
                                                                                        QUERY PLAN
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 Sort
   Sort Key: viewed_at
   ->  Bitmap Heap Scan on page_views
         Recheck Cond: ((customer_id = 3) AND (viewed_at >= '2026-03-01 00:00:00'::timestamp without time zone) AND (viewed_at < '2026-03-02 00:00:00'::timestamp without time zone))
         ->  Bitmap Index Scan on page_views_customer_time
               Index Cond: ((customer_id = 3) AND (viewed_at >= '2026-03-01 00:00:00'::timestamp without time zone) AND (viewed_at < '2026-03-02 00:00:00'::timestamp without time zone))
(6 rows)
```

Both engines now use the index for **both** conditions (`customer_id=? AND viewed_at>?...` in SQLite, the `Index Cond` line in PostgreSQL), instead of finding the day and filtering.

They differ on the `ORDER BY`. SQLite walks the index in order, so rows come out already sorted and there's no `USE TEMP B-TREE FOR ORDER BY` step. PostgreSQL chose a **bitmap** scan: it collects the matching row locations from the index, reads them in table order (one customer's views are scattered through the table, and reading in table order means fewer jumps around the disk), then sorts the 90 rows it found. Sorting 90 rows is cheap, so that's a sensible trade. With fewer, more scattered or more clustered rows it might choose a plain `Index Scan` that needs no sort. The planner weighs these costs for you; the plan tells you which it picked.

Column order matters. The index helps a query on `customer_id` alone, or `customer_id` plus `viewed_at`, but not `viewed_at` alone, just as a phone book sorted by surname, then first name, doesn't help find everyone called "Ada". Put columns tested with `=` first, then the one used for a range or sort.

## When an index can't help

```sql
EXPLAIN QUERY PLAN
SELECT COUNT(*) FROM page_views WHERE substr(viewed_at, 1, 7) = '2026-03';
```

```text
QUERY PLAN
`--SCAN page_views USING COVERING INDEX page_views_customer_time
```

Wrapping the column in a function hides it from the index, so the database must compute `substr` for every row. (SQLite reads the whole index rather than the whole table because the index is smaller and holds `viewed_at`, but it's still a `SCAN`: every entry.) Rewrite as a range on the bare column (`viewed_at >= '2026-03-01' AND viewed_at < '2026-04-01'`), or create an index on the expression itself.

The same goes for:

| Query | Why the index on `col` is skipped | Instead |
|---|---|---|
| `WHERE lower(email) = ?` | function on the column | an expression index `ON t (lower(email))` |
| `WHERE name LIKE '%lamp'` | leading wildcard | full-text search (FTS5, PostgreSQL `tsvector`) or a trigram index |
| `WHERE price + 10 > 50` | arithmetic on the column | `WHERE price > 40` |
| `WHERE status <> 'shipped'` on mostly-shipped data | most rows match anyway | nothing: a scan is right here |
| tiny tables | a scan is already fast | nothing |

The planner uses statistics (gathered by `ANALYZE`) to guess how many rows match. If a condition matches most of the table, a scan is genuinely faster than jumping through an index, and the planner picks it on purpose.

## Indexes you get for free

`PRIMARY KEY` and `UNIQUE` constraints create an index. Foreign keys **don't**: in both engines, index the referencing column yourself (`CREATE INDEX ON orders (customer_id)`), or every join from customer to orders and every delete of a customer scans `orders`.

## What indexes cost

Every index is another structure to update on each `INSERT`, `UPDATE` and `DELETE`, and it takes disk space. Index for the queries you actually run, find slow ones first (see [how to find slow queries](/sql-reference/how-to-find-slow-queries)), and drop indexes nothing uses (PostgreSQL's `pg_stat_user_indexes` shows `idx_scan` counts).

## Index kinds in PostgreSQL

| Kind | For |
|---|---|
| B-tree (default) | `=`, `<`, `>`, `BETWEEN`, `ORDER BY`, prefix `LIKE 'abc%'` (with the right collation or `text_pattern_ops`) |
| GIN | JSONB containment, arrays, full-text search, trigram (`pg_trgm`) |
| GiST, SP-GiST | ranges, geometry, nearest-neighbour |
| BRIN | huge tables whose rows arrive in order (logs by time): tiny and cheap |
| Hash | `=` only; rarely better than B-tree |

**Partial** indexes cover only some rows: `CREATE INDEX ON orders (ordered_at) WHERE status = 'pending'` stays small when pending orders are few. SQLite supports partial and expression indexes too.
