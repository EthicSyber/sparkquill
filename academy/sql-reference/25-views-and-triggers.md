---
title: Views and triggers
group: Changing data and schema
summary: Saving a query as a view, materialised views in PostgreSQL, and triggers that run on insert, update or delete, with an audit-log example in both engines.
---
## Views: a saved query

A **view** is a query with a name. It stores no data; querying it runs the query underneath. Order totals come up on nearly every page of this reference, so give them a name:

```sql
CREATE VIEW order_totals AS
SELECT o.id AS order_id, o.customer_id, o.status, o.ordered_at,
       SUM(i.qty * i.unit_price) AS total
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.id
GROUP BY o.id, o.customer_id, o.status, o.ordered_at;

SELECT c.name, COUNT(*) AS orders, SUM(t.total) AS spent
FROM order_totals AS t
JOIN customers AS c ON c.id = t.customer_id
WHERE t.status <> 'cancelled'
GROUP BY c.name
ORDER BY spent DESC
LIMIT 3;
```

```text
        name       | orders | spent
-------------------+--------+--------
 Margaret Hamilton |      1 | 583.00
 Ada Lovelace      |      3 | 367.47
 Alan Turing       |      2 | 298.00
(3 rows)
```

Views are good for:

- **Naming a concept** once (an order's total, an active customer) so every query agrees on it.
- **Hiding detail**: a `current_products` view with `WHERE deleted_at IS NULL` for soft-deleted rows.
- **Permissions** (PostgreSQL): give a reporting role access to a view of some columns, not to the table.

The planner folds a view's query into yours, so a simple view costs nothing extra. Change one with `CREATE OR REPLACE VIEW` (PostgreSQL) or `DROP VIEW` then `CREATE VIEW` (SQLite).

## Materialised views (PostgreSQL)

A **materialised** view stores its result, like a table that remembers how it was made. Reads are fast; the data is as old as the last refresh:

```sql
CREATE MATERIALIZED VIEW monthly_sales AS
SELECT date_trunc('month', ordered_at)::date AS month, SUM(total) AS sales
FROM order_totals
WHERE status <> 'cancelled'
GROUP BY 1;

SELECT * FROM monthly_sales ORDER BY month;
```

```text
   month    | sales
------------+--------
 2026-01-01 | 357.98
 2026-02-01 | 317.46
 2026-03-01 | 691.90
 2026-04-01 | 464.48
(4 rows)
```

Run `REFRESH MATERIALIZED VIEW monthly_sales;` when the data should catch up (from a scheduled job, for example). SQLite has no materialised views; a table rebuilt by a script does the same job.

## Triggers: run SQL when data changes

A **trigger** runs automatically before or after an `INSERT`, `UPDATE` or `DELETE` on a table. A common use is an audit log: record every price change, whoever made it, from whatever program.

```sql
CREATE TABLE price_changes (
    product_id integer NOT NULL,
    old_price  numeric(8,2) NOT NULL,
    new_price  numeric(8,2) NOT NULL,
    changed_at timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

In SQLite the trigger's body is SQL statements between `BEGIN` and `END`; `OLD` and `NEW` are the row before and after:

```sql
CREATE TRIGGER log_price_change
AFTER UPDATE OF price ON products
WHEN OLD.price <> NEW.price
BEGIN
    INSERT INTO price_changes (product_id, old_price, new_price)
    VALUES (OLD.id, OLD.price, NEW.price);
END;
```

In PostgreSQL the body is a function (written in PL/pgSQL), and the trigger calls it:

```sql
CREATE FUNCTION log_price_change() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO price_changes (product_id, old_price, new_price)
    VALUES (OLD.id, OLD.price, NEW.price);
    RETURN NEW;
END;
$$;

CREATE TRIGGER log_price_change
AFTER UPDATE OF price ON products
FOR EACH ROW
WHEN (OLD.price IS DISTINCT FROM NEW.price)
EXECUTE FUNCTION log_price_change();
```

Now any price change is logged, and an update that doesn't change the price isn't:

```sql
UPDATE products SET price = 79.00 WHERE id = 1;
UPDATE products SET price = 24.50 WHERE id = 2;      -- same price: not logged
UPDATE products SET price = price * 1.1 WHERE category = 'audio';

SELECT product_id, old_price, new_price FROM price_changes ORDER BY product_id;
```

```text
 product_id | old_price | new_price
------------+-----------+-----------
          1 |     89.00 |     79.00
          7 |    199.00 |    218.90
         10 |     49.00 |     53.90
(3 rows)
```

## BEFORE triggers: change or reject the row

A `BEFORE` trigger runs before the row is written, so it can stop the write. A rule that order items can't be added to a cancelled order:

```sql
CREATE TRIGGER no_items_on_cancelled
BEFORE INSERT ON order_items
WHEN (SELECT status FROM orders WHERE id = NEW.order_id) = 'cancelled'
BEGIN
    SELECT RAISE(ABORT, 'order is cancelled');
END;
```

```sql
CREATE FUNCTION no_items_on_cancelled() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF (SELECT status FROM orders WHERE id = NEW.order_id) = 'cancelled' THEN
        RAISE EXCEPTION 'order % is cancelled', NEW.order_id;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER no_items_on_cancelled
BEFORE INSERT ON order_items
FOR EACH ROW EXECUTE FUNCTION no_items_on_cancelled();
```

Order 4 is cancelled:

```sql
INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (4, 2, 1, 24.50);
```

```text
-- SQLite
Error: order is cancelled
-- PostgreSQL
ERROR:  order 4 is cancelled
```

In PostgreSQL a `BEFORE` trigger can also change the row by editing `NEW` and returning it: setting `NEW.updated_at := now();` is the classic "last modified" column.

## Use triggers sparingly

Triggers are invisible from the statement that fires them: someone reading `UPDATE products SET price = ...` doesn't see the insert into `price_changes`. They're the right tool for rules that must hold whatever program writes the data (audit logs, derived columns, integrity checks a `CHECK` can't express). For ordinary application logic, keep the code in the application, where it's visible and testable. Prefer a constraint over a trigger whenever a constraint can say it.
