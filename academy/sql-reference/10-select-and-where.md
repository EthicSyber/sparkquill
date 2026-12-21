---
title: SELECT and WHERE
group: Querying
summary: Choosing columns and rows: SELECT lists, expressions and aliases, DISTINCT, WHERE with comparisons, AND, OR, IN, BETWEEN and LIKE, and the mistakes that change your results.
---
## Choosing columns

`SELECT` lists the columns you want; `FROM` says which table. `*` means every column, which is handy for exploring and a bad idea in application code (add a column and every query's result changes).

```sql
SELECT name, price FROM products ORDER BY id LIMIT 3;
```

```text
         name        | price
---------------------+-------
 Mechanical keyboard | 89.00
 Wireless mouse      | 24.50
 USB-C hub           | 39.99
(3 rows)
```

Columns can be **expressions**, and `AS` names the result:

```sql
SELECT name,
       price,
       stock,
       price * stock AS stock_value,
       UPPER(category) AS category
FROM products
WHERE stock > 0
ORDER BY stock_value DESC
LIMIT 4;
```

```text
             name            | price  | stock | stock_value |   category
-----------------------------+--------+-------+-------------+-------------
 Noise-cancelling headphones | 199.00 |     9 |     1791.00 | AUDIO
 27-inch monitor             | 249.00 |     5 |     1245.00 | DISPLAYS
 Mechanical keyboard         |  89.00 |    12 |     1068.00 | PERIPHERALS
 Wireless mouse              |  24.50 |    40 |      980.00 | PERIPHERALS
(4 rows)
```

`AS` is optional (`price * stock stock_value` works) but makes queries easier to read. An alias with spaces needs double quotes: `AS "Stock value"`.

## DISTINCT

`DISTINCT` removes duplicate rows from the result:

```sql
SELECT DISTINCT country FROM customers ORDER BY country;
```

```text
 country
---------
 UK
 US
(2 rows)
```

It applies to the whole row, not one column: `SELECT DISTINCT country, city` gives each distinct *pair*.

## Choosing rows with WHERE

`WHERE` keeps the rows for which the condition is true:

```sql
SELECT name, category, price
FROM products
WHERE category = 'accessories' AND price < 30
ORDER BY price;
```

```text
       name      |   category  | price
-----------------+-------------+-------
 Cable organiser | accessories |  9.99
 Desk lamp       | accessories | 29.00
(2 rows)
```

| Operator | Example |
|---|---|
| `=`, `<>`, `!=` | `status <> 'cancelled'` |
| `<`, `<=`, `>`, `>=` | `price >= 50` |
| `BETWEEN a AND b` | `price BETWEEN 20 AND 40` (includes 20 and 40) |
| `IN (...)` | `status IN ('paid', 'shipped')` |
| `LIKE` | `name LIKE '%keyboard%'` |
| `IS NULL` | `city IS NULL` |
| `NOT` | `NOT (price > 100)`, `status NOT IN ('cancelled')` |

### AND, OR and brackets

`AND` binds tighter than `OR`, exactly like `*` and `+`. This query was meant to find accessories or audio products under 30:

```sql
SELECT name, category, price
FROM products
WHERE category = 'accessories' OR category = 'audio' AND price < 30
ORDER BY price;
```

```text
       name      |   category  | price
-----------------+-------------+-------
 Cable organiser | accessories |  9.99
 Desk lamp       | accessories | 29.00
 Laptop stand    | accessories | 34.99
(3 rows)
```

The laptop stand at 34.99 slipped in, because the condition means `accessories OR (audio AND price < 30)`. With brackets, or with `IN`:

```sql
SELECT name, category, price
FROM products
WHERE category IN ('accessories', 'audio') AND price < 30
ORDER BY price;
```

```text
       name      |   category  | price
-----------------+-------------+-------
 Cable organiser | accessories |  9.99
 Desk lamp       | accessories | 29.00
(2 rows)
```

> [!TIP]
> Whenever a `WHERE` mixes `AND` and `OR`, add brackets, even when you know the precedence. The next reader might not.

### Pattern matching with LIKE

`%` matches any run of characters (including none), `_` matches exactly one:

```sql
SELECT name FROM products WHERE name LIKE '%e%' AND name NOT LIKE '% %' ORDER BY name;
```

```text
  name
--------
 Webcam
(1 row)
```

`LIKE` is case-sensitive in PostgreSQL and case-insensitive (for ASCII letters) in SQLite. For case-insensitive matching that works the same on both, compare lowercase: `LOWER(name) LIKE '%usb%'`. PostgreSQL also has `ILIKE`.

> [!PITFALL]
> `LIKE '%word%'` can't use a normal index (the start of the value is unknown), so on a big table it reads every row. For real text search, use full-text search (PostgreSQL's `tsvector`, SQLite's FTS5).

## Dates in WHERE

Dates and timestamps compare like everything else. Write them in ISO format, which both engines understand:

```sql
SELECT id, customer_id, ordered_at
FROM orders
WHERE ordered_at >= '2026-03-01' AND ordered_at < '2026-04-01'
ORDER BY ordered_at;
```

```text
 id | customer_id |      ordered_at
----+-------------+---------------------
  6 |           3 | 2026-03-03 13:30:00
  7 |           5 | 2026-03-17 15:55:00
  8 |           2 | 2026-03-28 10:10:00
(3 rows)
```

Use a half-open range (`>=` start, `<` the next start) for "everything in March". `BETWEEN '2026-03-01' AND '2026-03-31'` would miss orders placed during the day on 31 March, because `'2026-03-31'` means midnight at the start of that day.

## Literal values

| Type | Write |
|---|---|
| text | `'Boston'`; a quote inside is doubled: `'O''Brien'` |
| number | `42`, `3.14`, `-7` |
| date or time | `'2026-03-01'`, `'2026-03-01 14:30:00'` |
| boolean | `true`, `false` (PostgreSQL; SQLite 3.23+ accepts them as 1 and 0) |
| nothing | `NULL` |

Double quotes are for **identifiers**, not strings. `WHERE city = "Boston"` is an error in PostgreSQL ("column Boston does not exist") and, for historical reasons, silently works in SQLite. Always use single quotes for strings.
