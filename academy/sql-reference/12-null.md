---
title: NULL
group: Querying
summary: What NULL means, three-valued logic, IS NULL, COALESCE and NULLIF, NULL in aggregates, joins and NOT IN, and the bugs it causes.
---
`NULL` means "no value": unknown, missing or not applicable. Radia has no city on record; order 7 hasn't shipped, so it has no `shipped_at`. NULL isn't zero, isn't an empty string, and isn't equal to anything, not even another NULL.

## Three-valued logic

Any comparison with NULL gives **unknown** (shown as NULL), not true or false, and `WHERE` only keeps rows where the condition is **true**:

```sql
SELECT NULL = NULL AS equal, NULL <> 1 AS not_one, 1 + NULL AS sum, NULL OR true AS either, NULL AND false AS both_;
```

```text
 equal | not_one | sum  | either | both_
-------+---------+------+--------+-------
 NULL  | NULL    | NULL | true   | false
(1 row)
```

`NULL OR true` is true (whatever the unknown is, the `OR` is satisfied), and `NULL AND false` is false. Everything else involving the unknown stays unknown.

So this finds nobody, even though Radia's city is missing:

```sql
SELECT name FROM customers WHERE city = NULL;
```

```text
 name
------
(0 rows)
```

Use `IS NULL` and `IS NOT NULL`:

```sql
SELECT name FROM customers WHERE city IS NULL;
```

```text
      name
---------------
 Radia Perlman
(1 row)
```

> [!PITFALL]
> `WHERE city <> 'Boston'` skips the customer with no city too: for her, the condition is unknown. If you mean "not Boston, including unknown", write `WHERE city <> 'Boston' OR city IS NULL`, or, in PostgreSQL and SQLite, `WHERE city IS DISTINCT FROM 'Boston'` (SQLite: `IS NOT 'Boston'`).

## Replacing NULL: COALESCE and NULLIF

`COALESCE(a, b, ...)` returns the first argument that isn't NULL:

```sql
SELECT name, COALESCE(city, '(unknown)') AS city FROM customers WHERE country = 'US' ORDER BY id;
```

```text
        name       |    city
-------------------+-----------
 Grace Hopper      | New York
 Linus Torvalds    | Portland
 Margaret Hamilton | Boston
 Radia Perlman     | (unknown)
 Ken Thompson      | Berkeley
 Barbara Liskov    | Boston
(6 rows)
```

`NULLIF(a, b)` is the opposite: NULL if `a = b`, otherwise `a`. Its classic job is avoiding division by zero:

```sql
SELECT name, stock, ROUND(100.0 / NULLIF(stock, 0), 2) AS pct_each
FROM products
WHERE category = 'peripherals'
ORDER BY id;
```

```text
         name        | stock | pct_each
---------------------+-------+----------
 Mechanical keyboard |    12 |     8.33
 Wireless mouse      |    40 |     2.50
 USB-C hub           |     0 |     NULL
 Webcam              |     3 |    33.33
(4 rows)
```

`pct_each` is each unit's share of the stock, in percent. The USB-C hub has no stock, so instead of a "division by zero" error (PostgreSQL) the result is NULL.

## NULL in aggregates

Aggregates **skip** NULLs. `COUNT(*)` counts rows; `COUNT(column)` counts non-NULL values:

```sql
SELECT COUNT(*) AS orders, COUNT(shipped_at) AS shipped, COUNT(*) - COUNT(shipped_at) AS not_shipped
FROM orders;
```

```text
 orders | shipped | not_shipped
--------+---------+-------------
     12 |       7 |           5
(1 row)
```

`AVG(x)` divides by the number of non-NULL values, which is usually what you want, but not always: an average rating where "no rating" should count as zero needs `AVG(COALESCE(rating, 0))`. And `SUM` over no rows (or only NULLs) is NULL, not 0: wrap it in `COALESCE(SUM(x), 0)` when you need a number.

## NOT IN and NULL

This is the nastiest NULL trap. Which staff members aren't anyone's manager?

```sql
SELECT name FROM staff WHERE id NOT IN (SELECT manager_id FROM staff);
```

```text
 name
------
(0 rows)
```

No rows, which is wrong: plenty of people manage nobody. The subquery's list includes a NULL (the CEO has no manager), and `x NOT IN (1, 2, NULL)` means `x <> 1 AND x <> 2 AND x <> NULL`, and the last part is never true. Use `NOT EXISTS`, which doesn't have this problem:

```sql
SELECT s.name
FROM staff AS s
WHERE NOT EXISTS (SELECT 1 FROM staff AS r WHERE r.manager_id = s.id)
ORDER BY s.id;
```

```text
     name
-------------
 Jonas Berg
 Aisha Khan
 Leo Martins
 Nora Quinn
 Omar Haddad
(5 rows)
```

## NULL in sorting, UNIQUE and joins

- **Sorting**: where NULLs go depends on the engine; say `NULLS FIRST` or `NULLS LAST` (see [sorting](/sql-reference/sorting-limiting-and-paging)).
- **UNIQUE**: a unique column can hold many NULLs, because NULLs aren't equal to each other. PostgreSQL 15+ has `UNIQUE NULLS NOT DISTINCT` if you want at most one.
- **Joins**: `ON a.x = b.x` never matches NULL to NULL.
- **GROUP BY** and **DISTINCT** are the exception: they put all NULLs in one group.

## Should a column allow NULL?

Make columns `NOT NULL` unless "unknown" or "not applicable" is a real, meaningful state. Every nullable column is a place for these bugs to happen. Use a default (`DEFAULT 0`, `DEFAULT now()`) when there is a sensible one.
