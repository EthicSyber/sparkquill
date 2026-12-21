---
title: Joins
group: Querying
summary: INNER, LEFT, RIGHT, FULL and CROSS joins, joining on several conditions, self-joins, joining many tables, the duplicate-row trap, and anti-joins for "has no".
---
Data is split across tables so each fact is stored once (see [schema design](/sql-reference/schema-design)). A **join** puts it back together: for each row of one table, find the rows of another that match a condition.

## INNER JOIN

```sql
SELECT o.id, c.name, o.status
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
WHERE o.id <= 4
ORDER BY o.id;
```

```text
 id |     name     |   status
----+--------------+-----------
  1 | Ada Lovelace | shipped
  2 | Alan Turing  | shipped
  3 | Ada Lovelace | shipped
  4 | Grace Hopper | cancelled
(4 rows)
```

`JOIN` means `INNER JOIN`: keep only the pairs where `ON` is true. Each order has exactly one customer, so each order appears once, now with the customer's name. The short names `o` and `c` are **aliases**; once a table has one, use it everywhere in the query.

> [!TIP]
> Always qualify columns with the table alias in a join (`o.id`, `c.name`), even when the name is unique. The query keeps working when someone later adds a column with the same name to the other table.

## LEFT JOIN: keep rows with no match

Which customers have placed how many orders, **including** customers with none?

```sql
SELECT c.name, COUNT(o.id) AS orders
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
GROUP BY c.id, c.name
ORDER BY orders DESC, c.name;
```

```text
        name       | orders
-------------------+--------
 Ada Lovelace      |      3
 Alan Turing       |      2
 Grace Hopper      |      2
 Linus Torvalds    |      2
 Barbara Liskov    |      1
 Ken Thompson      |      1
 Margaret Hamilton |      1
 Radia Perlman     |      0
(8 rows)
```

A `LEFT JOIN` keeps every row from the left table. When there's no match, the right table's columns are NULL, which is why the query counts `o.id` (NULL for Radia, so 0) rather than `*` (which would count her one row as 1).

| Join | Keeps |
|---|---|
| `INNER JOIN` | only matching pairs |
| `LEFT JOIN` | every left row, matched or not |
| `RIGHT JOIN` | every right row (SQLite 3.39+); usually rewritten as a `LEFT JOIN` with the tables swapped |
| `FULL JOIN` | every row from both sides (SQLite 3.39+) |
| `CROSS JOIN` | every combination: rows × rows |

> [!PITFALL]
> A condition on the right table in `WHERE` turns a `LEFT JOIN` back into an inner join, because for unmatched rows that column is NULL and the condition is unknown. To filter the right side and still keep unmatched left rows, put the condition in `ON`:
>
> ```sql
> FROM customers AS c
> LEFT JOIN orders AS o ON o.customer_id = c.id AND o.status = 'shipped'
> ```

## Joining many tables

Each `JOIN` adds one more table. Follow the foreign keys:

```sql
SELECT o.id AS order_id, c.name AS customer, p.name AS product, i.qty, i.unit_price
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
JOIN order_items AS i ON i.order_id = o.id
JOIN products AS p ON p.id = i.product_id
WHERE o.id IN (5, 7)
ORDER BY o.id, p.name;
```

```text
 order_id |      customer     |       product       | qty | unit_price
----------+-------------------+---------------------+-----+------------
        5 | Linus Torvalds    | Cable organiser     |   3 |       9.99
        5 | Linus Torvalds    | Desk lamp           |   1 |      29.00
        5 | Linus Torvalds    | Laptop stand        |   1 |      34.99
        7 | Margaret Hamilton | 27-inch monitor     |   2 |     249.00
        7 | Margaret Hamilton | Mechanical keyboard |   1 |      85.00
(5 rows)
```

## The duplicate-row trap

A join multiplies rows: an order with three items becomes three rows. Summing an order-level value after joining to items counts it once per item. Here's an attempt at "items bought by each customer, and how many orders":

```sql
SELECT c.name, COUNT(o.id) AS orders, SUM(i.qty) AS items
FROM customers AS c
JOIN orders AS o ON o.customer_id = c.id
JOIN order_items AS i ON i.order_id = o.id
WHERE c.id IN (1, 4)
GROUP BY c.id, c.name
ORDER BY c.id;
```

```text
      name      | orders | items
----------------+--------+-------
 Ada Lovelace   |      5 |     6
 Linus Torvalds |      6 |     9
(2 rows)
```

Ada has 3 orders, not 5: `COUNT(o.id)` counted each order once per item. Count distinct orders instead, or aggregate in a subquery first:

```sql
SELECT c.name, COUNT(DISTINCT o.id) AS orders, SUM(i.qty) AS items
FROM customers AS c
JOIN orders AS o ON o.customer_id = c.id
JOIN order_items AS i ON i.order_id = o.id
WHERE c.id IN (1, 4)
GROUP BY c.id, c.name
ORDER BY c.id;
```

```text
      name      | orders | items
----------------+--------+-------
 Ada Lovelace   |      3 |     6
 Linus Torvalds |      2 |     9
(2 rows)
```

When the numbers from a join look too big, this is almost always why.

## Self-joins

A table can be joined to itself, with two aliases. Each staff member with their manager:

```sql
SELECT s.name, s.role, m.name AS manager
FROM staff AS s
LEFT JOIN staff AS m ON m.id = s.manager_id
ORDER BY s.id;
```

```text
     name    |       role       |  manager
-------------+------------------+------------
 Sam Rivera  | CEO              | NULL
 Priya Shah  | CTO              | Sam Rivera
 Tom Becker  | Head of Sales    | Sam Rivera
 Mei Chen    | Engineering lead | Priya Shah
 Jonas Berg  | Engineer         | Mei Chen
 Aisha Khan  | Engineer         | Mei Chen
 Leo Martins | Sales rep        | Tom Becker
 Nora Quinn  | Sales rep        | Tom Becker
 Omar Haddad | Support          | Priya Shah
(9 rows)
```

(A `LEFT JOIN`, so the CEO, who has no manager, is kept.) To walk the whole chain of managers, see recursive CTEs in [subqueries and CTEs](/sql-reference/subqueries-and-ctes).

## Anti-joins: rows with no match

"Customers who have never ordered" is a classic. `NOT EXISTS` says it directly:

```sql
SELECT c.name
FROM customers AS c
WHERE NOT EXISTS (SELECT 1 FROM orders AS o WHERE o.customer_id = c.id)
ORDER BY c.name;
```

```text
      name
---------------
 Radia Perlman
(1 row)
```

A `LEFT JOIN` that keeps only the unmatched rows does the same:

```sql
SELECT c.name
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
WHERE o.id IS NULL
ORDER BY c.name;
```

```text
      name
---------------
 Radia Perlman
(1 row)
```

Avoid `NOT IN (subquery)` for this: if the subquery ever returns a NULL, it returns nothing (see [NULL](/sql-reference/null)).

## CROSS JOIN

Every row paired with every row. Rarely what you want by accident (a join with a missing `ON` condition in old-style `FROM a, b` syntax does this), but useful on purpose, for example every customer country with every category, as the frame of a report:

```sql
SELECT DISTINCT c.country, p.category
FROM customers AS c
CROSS JOIN products AS p
ORDER BY c.country, p.category;
```

```text
 country |   category
---------+-------------
 UK      | accessories
 UK      | audio
 UK      | displays
 UK      | peripherals
 US      | accessories
 US      | audio
 US      | displays
 US      | peripherals
(8 rows)
```

## USING and NATURAL

`JOIN t USING (col)` joins on equally named columns. `NATURAL JOIN` joins on *all* equally named columns, which silently changes when a column is added: avoid it.
