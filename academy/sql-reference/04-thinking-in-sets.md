---
title: Thinking in sets
group: Start here
summary: For programmers: why SQL describes the result instead of the steps, and the habits from loops and objects that make SQL slow or wrong.
---
In most programming languages you write **how**: loop over the orders, check each one, add to a total. In SQL you write **what**: "the total of the orders that match". The database decides how, using indexes and statistics you don't see. That's why a short query can replace a page of code, and why code that loops over rows one at a time is usually the slowest way to use a database.

## One statement, the whole set

The loop way to find each customer's spending, in plain pseudocode:

```text
totals = an empty table of customer → amount
for each order:
    for each item in that order:
        add item.qty × item.unit_price to totals[order.customer_id]
```

The SQL way says what the answer is:

```sql
SELECT o.customer_id, SUM(i.qty * i.unit_price) AS spent
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.id
GROUP BY o.customer_id
ORDER BY spent DESC;
```

```text
 customer_id | spent
-------------+--------
           5 | 583.00
           1 | 367.47
           2 | 298.00
           4 | 265.46
           8 | 199.00
           3 | 139.88
           7 |  58.99
(7 rows)
```

No loop, no dictionary, no order of operations. The same query runs on 12 orders or 12 million.

## Habits to unlearn

| Habit from code | In SQL |
|---|---|
| Fetch rows, then filter in your program | filter in `WHERE`, so only the rows you need cross the network |
| Loop and run one query per item (N+1) | one query with a `JOIN` or `IN` |
| Read a value, change it in code, write it back | `UPDATE t SET stock = stock - 1 WHERE ...`, which can't lose a concurrent update |
| Rows have an order | they don't, unless you say `ORDER BY` |
| `x == null` | `x IS NULL`: anything compared with NULL is unknown, see [NULL](/sql-reference/null) |
| Build the query string with the user's input | parameters: see [SQL injection](/sql-reference/sql-injection-and-parameters) |
| Objects with lists inside | rows, with another table for the list (see [schema design](/sql-reference/schema-design)) |

## Results are tables

Every query's result is itself a table, so you can query a query. That's what subqueries and CTEs do: build the answer in named steps, each one a table.

```sql
WITH order_totals AS (
    SELECT order_id, SUM(qty * unit_price) AS total
    FROM order_items
    GROUP BY order_id
)
SELECT COUNT(*) AS orders, ROUND(AVG(total), 2) AS average, MAX(total) AS biggest
FROM order_totals;
```

```text
 orders | average | biggest
--------+---------+---------
     12 |  159.32 |  583.00
(1 row)
```

> [!NOTE]
> Each clause is one step on the whole set: `WHERE` keeps some rows, `GROUP BY` folds rows into groups, `JOIN` matches rows across tables. The database does that work where the data lives, instead of your program fetching every row and looping over it.
