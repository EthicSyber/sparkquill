---
title: Sorting, limiting and paging
group: Querying
summary: ORDER BY with several keys, ASC and DESC, NULLS FIRST and LAST, LIMIT and OFFSET, and keyset pagination, which stays fast on page 1,000.
---
## ORDER BY

Without `ORDER BY`, rows come back in whatever order is convenient for the engine, which can change between runs, versions and data sizes. If the order matters, say so.

```sql
SELECT name, category, price
FROM products
ORDER BY category, price DESC;
```

```text
             name            |   category  | price
-----------------------------+-------------+--------
 Laptop stand                | accessories |  34.99
 Desk lamp                   | accessories |  29.00
 Cable organiser             | accessories |   9.99
 Noise-cancelling headphones | audio       | 199.00
 Portable speaker            | audio       |  49.00
 27-inch monitor             | displays    | 249.00
 Mechanical keyboard         | peripherals |  89.00
 Webcam                      | peripherals |  59.90
 USB-C hub                   | peripherals |  39.99
 Wireless mouse              | peripherals |  24.50
(10 rows)
```

Each key has its own direction: here categories A to Z, and within each, the most expensive first. You can sort by an alias or an expression too: `ORDER BY price * stock DESC`.

### Where do NULLs go?

PostgreSQL puts NULLs **last** in ascending order (they count as larger than everything); SQLite puts them **first**. Say which you want, and both agree:

```sql
SELECT name, city FROM customers ORDER BY city NULLS LAST, name;
```

```text
        name       |    city
-------------------+------------
 Ken Thompson      | Berkeley
 Barbara Liskov    | Boston
 Margaret Hamilton | Boston
 Ada Lovelace      | London
 Alan Turing       | Manchester
 Grace Hopper      | New York
 Linus Torvalds    | Portland
 Radia Perlman     | NULL
(8 rows)
```

(`NULLS FIRST` and `NULLS LAST` need SQLite 3.30 or newer.)

## LIMIT and OFFSET

`LIMIT n` keeps the first `n` rows **after** sorting; `OFFSET m` skips `m` rows first.

```sql
SELECT name, price FROM products ORDER BY price DESC LIMIT 3;
```

```text
             name            | price
-----------------------------+--------
 27-inch monitor             | 249.00
 Noise-cancelling headphones | 199.00
 Mechanical keyboard         |  89.00
(3 rows)
```

```sql
SELECT name, price FROM products ORDER BY price DESC LIMIT 3 OFFSET 3;
```

```text
       name       | price
------------------+-------
 Webcam           | 59.90
 Portable speaker | 49.00
 USB-C hub        | 39.99
(3 rows)
```

The standard spelling, which PostgreSQL and SQL Server also accept, is `OFFSET 3 ROWS FETCH FIRST 3 ROWS ONLY`.

> [!PITFALL]
> `LIMIT` without `ORDER BY` returns *some* rows, not the first ones. And if the sort key has ties (two products with the same price), the order inside the tie is unpredictable, so pages can overlap or skip rows. Add a unique column as a final tie-breaker: `ORDER BY price DESC, id`.

## Paging: OFFSET versus keyset

Page 3 with `OFFSET` looks like this:

```sql
SELECT id, name FROM products ORDER BY id LIMIT 20 OFFSET 40;
```

It's simple, and fine for small tables. But to skip 40,000 rows the database still has to find and step over them, so deep pages get slower and slower. And if a row is inserted while someone is paging, everything shifts by one.

**Keyset pagination** remembers where the last page ended and asks for what comes after:

```sql
SELECT id, name, price
FROM products
WHERE id > 4          -- the last id on the previous page
ORDER BY id
LIMIT 3;
```

```text
 id |             name            | price
----+-----------------------------+--------
  5 | Laptop stand                |  34.99
  6 | Desk lamp                   |  29.00
  7 | Noise-cancelling headphones | 199.00
(3 rows)
```

With an index on the sort key, every page costs the same. For a sort on a non-unique column, carry both values:

```sql
SELECT id, name, price
FROM products
WHERE (price, id) < (39.99, 3)     -- the last row of the second page above: USB-C hub
ORDER BY price DESC, id DESC
LIMIT 3;
```

```text
 id |      name      | price
----+----------------+-------
  5 | Laptop stand   | 34.99
  6 | Desk lamp      | 29.00
  2 | Wireless mouse | 24.50
(3 rows)
```

That's the third page, the same rows `LIMIT 3 OFFSET 6` would give, but found directly. The row comparison `(price, id) < (39.99, 3)` means "price is smaller, or the price is equal and the id is smaller". Both engines support it (SQLite since 3.15). The ASP.NET lesson [A9](/tracks/aspnet/a09-relationships-and-queries) uses keyset pagination in a real API.

## Top N per group

"The most expensive product in each category" needs a [window function](/sql-reference/window-functions), not `LIMIT`, because `LIMIT` applies to the whole result.
