---
title: How to find slow queries
group: How to
summary: Finding the queries worth fixing, reading EXPLAIN ANALYZE, spotting the N+1 pattern from application code, and the usual fixes, in SQLite and PostgreSQL.
---
Don't guess. Find which queries take the time, look at how they run, fix the worst one, and measure again.

## 1. Find them

**PostgreSQL**: the `pg_stat_statements` extension keeps totals for every distinct query. Turn it on (it needs `shared_preload_libraries = 'pg_stat_statements'` in `postgresql.conf` and a restart; managed services usually have it already), then:

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

SELECT calls,
       round(total_exec_time::numeric, 1) AS total_ms,
       round(mean_exec_time::numeric, 2) AS mean_ms,
       left(query, 80) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;
```

Sort by **total** time first: a 2 ms query run a million times a day matters more than a 3 second report run once. Also set `log_min_duration_statement = '500ms'` to log any single slow statement with its parameters.

**SQLite**: there's no server to keep statistics, so measure in the program (time each query in your data-access layer and log the slow ones), or try queries in the shell with `.timer on`.

## 2. See how it runs

`EXPLAIN` shows the plan; `EXPLAIN ANALYZE` (PostgreSQL) runs the query and shows what actually happened. The same page-view table as in [indexes and query plans](/sql-reference/indexes-and-query-plans):

```sql
CREATE TABLE page_views (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id integer NOT NULL,
    path        text NOT NULL,
    viewed_at   timestamp NOT NULL
);
INSERT INTO page_views (customer_id, path, viewed_at)
SELECT i % 8 + 1, '/product/' || (i % 10 + 1), TIMESTAMP '2026-01-01' + i * INTERVAL '2 minutes'
FROM generate_series(1, 100000) AS i;
ANALYZE page_views;
SET max_parallel_workers_per_gather = 0;
```

```sql
EXPLAIN (ANALYZE, BUFFERS OFF, COSTS OFF, TIMING OFF, SUMMARY OFF)
SELECT path, COUNT(*) FROM page_views
WHERE customer_id = 3 AND viewed_at >= '2026-02-01' AND viewed_at < '2026-02-02'
GROUP BY path;
```

```text
                                                                                      QUERY PLAN
--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 GroupAggregate (actual rows=5 loops=1)
   Group Key: path
   ->  Sort (actual rows=90 loops=1)
         Sort Key: path
         Sort Method: quicksort  Memory: 27kB
         ->  Seq Scan on page_views (actual rows=90 loops=1)
               Filter: ((viewed_at >= '2026-02-01 00:00:00'::timestamp without time zone) AND (viewed_at < '2026-02-02 00:00:00'::timestamp without time zone) AND (customer_id = 3))
               Rows Removed by Filter: 99910
(8 rows)
```

Read it from the innermost line outwards. The `Seq Scan` read every row and threw away all but 90 of them (`Rows Removed by Filter`). A scan that removes almost everything it reads is the classic sign of a missing index. (`TIMING OFF` and the others hide the numbers that change each run; leave them on when you're investigating. PostgreSQL 18 and later print row counts with two decimals, `rows=90.00`, and include buffer counts unless you say `BUFFERS OFF`.)

```sql
CREATE INDEX page_views_customer_time ON page_views (customer_id, viewed_at);
```

```sql
EXPLAIN (ANALYZE, BUFFERS OFF, COSTS OFF, TIMING OFF, SUMMARY OFF)
SELECT path, COUNT(*) FROM page_views
WHERE customer_id = 3 AND viewed_at >= '2026-02-01' AND viewed_at < '2026-02-02'
GROUP BY path;
```

```text
                                                                                        QUERY PLAN
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 HashAggregate (actual rows=5 loops=1)
   Group Key: path
   Batches: 1  Memory Usage: 24kB
   ->  Bitmap Heap Scan on page_views (actual rows=90 loops=1)
         Recheck Cond: ((customer_id = 3) AND (viewed_at >= '2026-02-01 00:00:00'::timestamp without time zone) AND (viewed_at < '2026-02-02 00:00:00'::timestamp without time zone))
         Heap Blocks: exact=6
         ->  Bitmap Index Scan on page_views_customer_time (actual rows=90 loops=1)
               Index Cond: ((customer_id = 3) AND (viewed_at >= '2026-02-01 00:00:00'::timestamp without time zone) AND (viewed_at < '2026-02-02 00:00:00'::timestamp without time zone))
(8 rows)
```

Now the index finds the 90 rows directly. In SQLite, `.eqp on` in the shell prints the plan before each query's results.

What to look for in a plan:

| Sign | Likely cause |
|---|---|
| `Seq Scan` / `SCAN` with many rows removed by a filter | a missing or unusable index |
| estimated rows far from actual rows | stale statistics: run `ANALYZE` |
| `Sort` spilling to disk (`external merge`) | sorting a huge result: index for the order, or raise `work_mem` |
| `Nested Loop` over many thousands of rows | a join that should use an index or a hash join |
| `USE TEMP B-TREE FOR ORDER BY` (SQLite) | no index serves the `ORDER BY` |

## 3. The N+1 problem

Often no single query is slow; there are just far too many. A page lists 50 orders, then for each one asks for its customer:

```python
orders = con.execute("SELECT id, customer_id FROM orders ORDER BY id DESC LIMIT 50").fetchall()
for order_id, customer_id in orders:
    name = con.execute("SELECT name FROM customers WHERE id = ?", (customer_id,)).fetchone()[0]
    ...
```

That's 51 queries where one join would do:

```python
rows = con.execute("""
    SELECT o.id, c.name
    FROM orders AS o JOIN customers AS c ON c.id = o.customer_id
    ORDER BY o.id DESC LIMIT 50
""").fetchall()
```

ORMs make this easy to do by accident (lazy loading). In EF Core, `Include()` or a projection with `Select()` loads related data in the same query. The tell-tale sign in `pg_stat_statements` is one simple query with a huge `calls` count.

## 4. The usual fixes

In rough order of how often they're the answer:

1. **Add the right index** for the `WHERE`, `JOIN` and `ORDER BY` columns, and index foreign keys.
2. **Make conditions index-friendly**: no functions on the column, no leading `%` (see [indexes and query plans](/sql-reference/indexes-and-query-plans)).
3. **Fetch less**: only the columns you need instead of `SELECT *`, and keyset paging instead of a big `OFFSET` (see [sorting, limiting and paging](/sql-reference/sorting-limiting-and-paging)).
4. **Fewer round trips**: joins instead of loops, one multi-row `INSERT` or `COPY` instead of thousands, and transactions around batches of writes (in SQLite, 1,000 inserts in one transaction can be a hundred times faster than 1,000 separate ones).
5. **Refresh statistics** with `ANALYZE`.
6. **Precompute**: a summary table or materialised view for heavy reports (see [views and triggers](/sql-reference/views-and-triggers)).

Measure after each change, and keep the ones that help.
