---
title: Syntax cheat sheet
group: Start here
summary: Every common SQL statement and clause on one page, in the order you write them, with the order the database actually runs them.
---
Uppercase keywords are a convention, not a rule: SQL keywords are case-insensitive. Identifiers (table and column names) are case-insensitive too unless you put them in double quotes. Strings use **single** quotes. Statements end with `;`.

## Reading data

```sql
SELECT [DISTINCT] column, expression AS alias, ...
FROM table [AS t]
[JOIN other AS o ON o.key = t.key]
[WHERE row_condition]
[GROUP BY column, ...]
[HAVING group_condition]
[ORDER BY column [ASC | DESC] [NULLS FIRST | LAST], ...]
[LIMIT n [OFFSET m]];
```

The database runs the clauses in a different order from the one you write:

| Written | Runs | So |
|---|---|---|
| 1. `SELECT` | 5 | aliases defined here aren't visible in `WHERE` |
| 2. `FROM` / `JOIN` | 1 | the tables come first |
| 3. `WHERE` | 2 | filters rows, before grouping: no aggregates here |
| 4. `GROUP BY` | 3 | makes groups |
| 5. `HAVING` | 4 | filters groups: aggregates allowed |
| 6. `ORDER BY` | 6 | can use `SELECT` aliases |
| 7. `LIMIT` | 7 | last of all |

## Conditions

| Write | Means |
|---|---|
| `=`, `<>` (or `!=`), `<`, `<=`, `>`, `>=` | comparisons |
| `AND`, `OR`, `NOT` | combine (`AND` binds tighter: use brackets) |
| `x BETWEEN 10 AND 20` | `x >= 10 AND x <= 20` (both ends included) |
| `x IN ('a', 'b')` | `x = 'a' OR x = 'b'` |
| `name LIKE 'Ma%'` | pattern: `%` any text, `_` one character |
| `x IS NULL`, `x IS NOT NULL` | the only way to test for NULL (`= NULL` is never true) |
| `EXISTS (subquery)` | the subquery returns at least one row |

## Joins

```sql
SELECT ... FROM a JOIN b ON b.a_id = a.id;          -- inner: matching rows only
SELECT ... FROM a LEFT JOIN b ON b.a_id = a.id;     -- every a, with b or NULLs
SELECT ... FROM a FULL JOIN b ON b.a_id = a.id;     -- everything from both sides
SELECT ... FROM a CROSS JOIN b;                     -- every combination
```

## Grouping and windows

```sql
SELECT category, COUNT(*), AVG(price) FROM products GROUP BY category HAVING COUNT(*) > 1;
SELECT name, price, RANK() OVER (PARTITION BY category ORDER BY price DESC) FROM products;
```

## Subqueries and CTEs

```sql
WITH recent AS (SELECT * FROM orders WHERE ordered_at >= '2026-03-01')
SELECT customer_id, COUNT(*) FROM recent GROUP BY customer_id;
```

## Changing data

```sql
INSERT INTO t (a, b) VALUES (1, 'x'), (2, 'y');
INSERT INTO t (a, b) SELECT ... ;
INSERT INTO t (a, b) VALUES (1, 'x') ON CONFLICT (a) DO UPDATE SET b = excluded.b;   -- upsert
UPDATE t SET b = 'z' WHERE a = 1;
DELETE FROM t WHERE a = 1;
... RETURNING *;                         -- PostgreSQL and SQLite: return the changed rows
```

> [!WARNING]
> `UPDATE` and `DELETE` without a `WHERE` change **every** row. Write the `WHERE` first, run it as a `SELECT` to see which rows it matches, then turn it into the `UPDATE`.

## Transactions

```sql
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT;                                  -- or ROLLBACK;
```

## Schema

```sql
CREATE TABLE t (
    id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- SQLite: INTEGER PRIMARY KEY
    name text NOT NULL UNIQUE,
    qty  integer NOT NULL DEFAULT 0 CHECK (qty >= 0),
    parent_id integer REFERENCES parents(id) ON DELETE CASCADE
);
ALTER TABLE t ADD COLUMN note text;
CREATE INDEX t_name_idx ON t (name);
CREATE VIEW v AS SELECT ...;
DROP TABLE IF EXISTS t;
```

## Comments

```sql
-- to the end of the line
/* across
   lines */
```

## Quoting

| You want | Write |
|---|---|
| a string | `'O''Brien'` (double the quote inside) |
| an identifier with spaces or capitals | `"Order Total"` |
| a date | `DATE '2026-03-01'` (PostgreSQL) or `'2026-03-01'` |
| a value from user input | a **parameter**, never string building: see [SQL injection](/sql-reference/sql-injection-and-parameters) |
