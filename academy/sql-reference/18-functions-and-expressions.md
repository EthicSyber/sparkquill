---
title: Functions and expressions
group: Querying
summary: Arithmetic and integer division, CASE, COALESCE and NULLIF, CAST, text functions, pattern matching, and dates and times in SQLite and PostgreSQL.
---
Anywhere SQL expects a value (a `SELECT` column, a `WHERE` condition, an `ORDER BY` key) you can write an expression. Most of the basics are the same everywhere; dates are where the dialects part ways.

## Arithmetic

```sql
SELECT 7 / 2 AS int_div, 7 % 2 AS remainder, 7 / 2.0 AS real_div, 7.0 / 2 AS also_real;
```

```text
 int_div | remainder |      real_div      |     also_real
---------+-----------+--------------------+--------------------
       3 |         1 | 3.5000000000000000 | 3.5000000000000000
(1 row)
```

> [!PITFALL]
> An integer divided by an integer is an integer in both SQLite and PostgreSQL: `7 / 2` is 3. This bites percentages: `COUNT(*) / total * 100` gives 0. Multiply by `100.0` first, or `CAST` one side, as in `100.0 * shipped / orders`.

```sql
SELECT COUNT(*) FILTER (WHERE status = 'shipped') / COUNT(*) * 100 AS wrong,
       ROUND(100.0 * COUNT(*) FILTER (WHERE status = 'shipped') / COUNT(*), 1) AS pct_shipped
FROM orders;
```

```text
 wrong | pct_shipped
-------+-------------
     0 |        58.3
(1 row)
```

## CASE

`CASE` is SQL's if/else. It returns the first `THEN` whose `WHEN` is true, else the `ELSE` value (or NULL if there's no `ELSE`):

```sql
SELECT name, stock,
       CASE
           WHEN stock = 0 THEN 'sold out'
           WHEN stock < 10 THEN 'low'
           ELSE 'ok'
       END AS stock_level
FROM products
ORDER BY stock, name
LIMIT 5;
```

```text
       name       | stock | stock_level
------------------+-------+-------------
 Portable speaker |     0 | sold out
 USB-C hub        |     0 | sold out
 Webcam           |     3 | low
 27-inch monitor  |     5 | low
 Desk lamp        |     7 | low
(5 rows)
```

The short form compares one value: `CASE status WHEN 'paid' THEN 1 WHEN 'pending' THEN 2 ELSE 3 END`. A `CASE` in `ORDER BY` gives a custom sort order.

## COALESCE, NULLIF and friends

| Expression | Gives |
|---|---|
| `COALESCE(a, b, c)` | the first that isn't NULL |
| `NULLIF(a, b)` | NULL if `a = b`, else `a` (handy against division by zero: `x / NULLIF(y, 0)`) |
| `GREATEST(a, b)`, `LEAST(a, b)` | PostgreSQL (ignores NULLs); SQLite writes `max(a, b)`, `min(a, b)` (NULL if any is NULL) |

```sql
SELECT name, COALESCE(city, '(unknown)') AS city
FROM customers
WHERE country = 'US'
ORDER BY name
LIMIT 4;
```

```text
      name      |   city
----------------+----------
 Barbara Liskov | Boston
 Grace Hopper   | New York
 Ken Thompson   | Berkeley
 Linus Torvalds | Portland
(4 rows)
```

More in [NULL](/sql-reference/null).

## CAST

`CAST(value AS type)` converts. PostgreSQL also has the shorthand `value::type`.

```sql
SELECT CAST('42' AS integer) + 1 AS n, '2026' || '-12' AS joined_text;
```

```text
 n  | joined_text
----+-------------
 43 | 2026-12
(1 row)
```

Converting a fraction to an integer is where the two engines differ:

```sql
SELECT CAST(3.99 AS integer) AS n;
```

```text
-- SQLite
 n
---
 3
(1 row)

-- PostgreSQL
 n
---
 4
(1 row)
```

SQLite truncates toward zero; PostgreSQL rounds. When it matters, say what you mean with `ROUND()`, or `FLOOR()` and `CEIL()` (SQLite has these when built with its math functions, which the official builds are).

Bad input differs too. SQLite converts as much as it can and never complains:

```sql
SELECT CAST('abc' AS integer) AS a, CAST('12abc' AS integer) AS b;
```

```text
 a | b
---+----
 0 | 12
(1 row)
```

PostgreSQL refuses:

```sql
SELECT CAST('abc' AS integer) AS a;
```

```text
ERROR:  invalid input syntax for type integer: "abc"
```

> [!WARNING]
> SQLite's quiet conversions are why it pays to validate input in the application and to use `STRICT` tables (see [tables, types and constraints](/sql-reference/tables-types-and-constraints)).

## Text

`||` joins text in both engines (and in the standard). `+` does not: in SQLite `'a' + 'b'` is 0.

```sql
SELECT name,
       UPPER(name) AS upper,
       LENGTH(name) AS len,
       SUBSTR(name, 1, 3) AS first3,
       REPLACE(LOWER(name), ' ', '-') AS slug,
       TRIM('  padded  ') || '|' AS trimmed
FROM customers
ORDER BY id
LIMIT 3;
```

```text
     name     |    upper     | len | first3 |     slug     | trimmed
--------------+--------------+-----+--------+--------------+---------
 Ada Lovelace | ADA LOVELACE |  12 | Ada    | ada-lovelace | padded|
 Alan Turing  | ALAN TURING  |  11 | Ala    | alan-turing  | padded|
 Grace Hopper | GRACE HOPPER |  12 | Gra    | grace-hopper | padded|
(3 rows)
```

Finding a character's position is spelled differently. The part of the email before the `@`:

```sql
SELECT email, SUBSTR(email, 1, INSTR(email, '@') - 1) AS user_part
FROM customers WHERE id = 1;
```

```text
      email      | user_part
-----------------+-----------
 ada@example.com | ada
(1 row)
```

```sql
SELECT email, split_part(email, '@', 1) AS user_part,
       SUBSTR(email, 1, strpos(email, '@') - 1) AS same_thing
FROM customers WHERE id = 1;
```

```text
      email      | user_part | same_thing
-----------------+-----------+------------
 ada@example.com | ada       | ada
(1 row)
```

| Job | SQLite | PostgreSQL |
|---|---|---|
| join text | <code>a &#124;&#124; b</code> | <code>a &#124;&#124; b</code>, `concat(a, b)` (treats NULL as empty) |
| position of a substring | `instr(s, sub)` | `strpos(s, sub)`, `position(sub IN s)` |
| pad | `printf('%5s', s)` / `format()` | `lpad(s, 5)`, `rpad`, `format('%5s', s)` |
| join a group's values | `group_concat(x, ', ')` / `string_agg` (3.44+) | `string_agg(x, ', ')` |
| regular expressions | `REGEXP` only if an extension adds it | `~`, `~*`, `regexp_replace`, `regexp_matches` |

## Pattern matching: LIKE

`LIKE` matches a pattern where `%` is "any run of characters" and `_` is "exactly one":

```sql
SELECT name FROM products WHERE name LIKE '%board%' OR name LIKE 'W_b%' ORDER BY name;
```

```text
         name
---------------------
 Mechanical keyboard
 Webcam
(2 rows)
```

> [!PITFALL]
> Case sensitivity differs. SQLite's `LIKE` ignores case for ASCII letters; PostgreSQL's `LIKE` is case-sensitive, and `ILIKE` is the case-insensitive version. For portable code, compare `LOWER(name) LIKE LOWER(pattern)`.

```sql
SELECT COUNT(*) AS matches FROM products WHERE name LIKE 'webcam';
```

```text
-- SQLite
 matches
---------
       1
(1 row)

-- PostgreSQL
 matches
---------
       0
(1 row)
```

To match a literal `%` or `_`, escape it: `LIKE '100\%' ESCAPE '\'`. A pattern that starts with `%` can't use an ordinary index (see [indexes and query plans](/sql-reference/indexes-and-query-plans)).

## Dates and times

PostgreSQL has real `date`, `time`, `timestamp`, `timestamptz` and `interval` types. SQLite stores dates as text (ISO 8601, `'2026-03-04 11:00:00'`), as a Julian day number, or as Unix seconds, and works on them with a few functions. Text in ISO format sorts in date order, which is why the sample database's `ordered_at < '2026-03-01'` works in both.

How long each shipped order took, in days:

```sql
SELECT id, shipped_at - ordered_at AS took,
       ROUND(EXTRACT(EPOCH FROM shipped_at - ordered_at) / 86400, 1) AS days
FROM orders
WHERE shipped_at IS NOT NULL
ORDER BY days DESC
LIMIT 3;
```

```text
 id |       took      | days
----+-----------------+------
  5 | 4 days 08:44:00 |  4.4
  9 | 3 days 10:12:00 |  3.4
  8 | 2 days 02:10:00 |  2.1
(3 rows)
```

```sql
SELECT id, ROUND(julianday(shipped_at) - julianday(ordered_at), 1) AS days
FROM orders
WHERE shipped_at IS NOT NULL
ORDER BY days DESC
LIMIT 3;
```

```text
 id | days
----+------
  5 |  4.4
  9 |  3.4
  8 |  2.1
(3 rows)
```

Orders per month:

```sql
SELECT date_trunc('month', ordered_at)::date AS month, COUNT(*) AS orders
FROM orders GROUP BY 1 ORDER BY 1;
```

```text
   month    | orders
------------+--------
 2026-01-01 |      2
 2026-02-01 |      3
 2026-03-01 |      3
 2026-04-01 |      4
(4 rows)
```

```sql
SELECT strftime('%Y-%m', ordered_at) AS month, COUNT(*) AS orders
FROM orders GROUP BY 1 ORDER BY 1;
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

| Job | SQLite | PostgreSQL |
|---|---|---|
| now | `datetime('now')` (UTC) | `now()` (timestamptz), `CURRENT_DATE` |
| add 7 days | `date(d, '+7 days')` | `d + 7` (date), `ts + INTERVAL '7 days'` |
| difference in days | `julianday(b) - julianday(a)` | `b - a` (dates: integer; timestamps: interval) |
| part of a date | `strftime('%Y', d)` (text) | `EXTRACT(YEAR FROM d)`, `date_part('year', d)` |
| start of month | `date(d, 'start of month')` | `date_trunc('month', d)` |
| format | `strftime('%d/%m/%Y', d)` | `to_char(d, 'DD/MM/YYYY')` |

> [!TIP]
> Store times in UTC. In PostgreSQL use `timestamptz` (it stores an instant and converts on display); in SQLite store ISO text in UTC and convert in the application. Mixing local times from different zones in one column is a bug waiting for daylight saving time.

## Expressions in GROUP BY and ORDER BY

`GROUP BY 1` and `ORDER BY 1` refer to the first column of the `SELECT` list, as in the per-month queries above. It's handy for quick queries; in code that lives a long time, repeat the expression or use the column alias so a reordered `SELECT` doesn't silently change the grouping.

Next: [changing data](/sql-reference/insert-update-delete).
