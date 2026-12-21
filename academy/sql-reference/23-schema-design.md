---
title: Schema design
group: Changing data and schema
summary: Turning a problem into tables. One fact in one place, keys, one-to-many and many-to-many relationships, normal forms in plain words, history and snapshots, and the designs that cause trouble later.
---
A good schema makes the right queries easy and the wrong data impossible. The [sample database](/sql-reference/sample-database) is small, but it shows most of the ideas on this page.

## One fact, one place

Each fact is stored once. A customer's email lives in `customers`, not copied onto every order. If it were copied, changing it would mean updating every order, and missing one leaves the data contradicting itself.

The rule of thumb when designing: list the **things** (nouns: customer, product, order) and give each a table. Then list how they relate.

## Keys

Every table needs a **primary key**: a column (or columns) that identifies a row and never changes.

| Kind | Example | Notes |
|---|---|---|
| surrogate | `id integer GENERATED ALWAYS AS IDENTITY` | meaningless, stable, small. The usual choice. |
| natural | an ISBN, a country code | fine when it's truly unique and never changes. Emails and names fail both tests. |
| composite | `(order_id, product_id)` | natural for junction tables |
| UUID | `uuid` | when ids are created outside the database, or must not be guessable or show how many rows exist |

Real-world uniqueness still gets a constraint even with a surrogate key: `email text NOT NULL UNIQUE`.

## Relationships

**One-to-many**: one customer has many orders. The "many" side holds a foreign key to the "one" side (`orders.customer_id`).

**Many-to-many**: an order has many products and a product is in many orders. Neither side can hold a single foreign key, so a **junction table** sits between them, with a foreign key to each. In the shop that's `order_items`, which also carries facts about the pairing (`qty`, `unit_price`):

```sql
SELECT p.name, COUNT(*) AS orders_containing
FROM products AS p
JOIN order_items AS i ON i.product_id = p.id
GROUP BY p.id, p.name
HAVING COUNT(*) >= 3
ORDER BY orders_containing DESC, p.name;
```

```text
         name        | orders_containing
---------------------+-------------------
 Cable organiser     |                 3
 Mechanical keyboard |                 3
 Wireless mouse      |                 3
(3 rows)
```

**One-to-one**: a customer has at most one loyalty card. Put the extra columns on the main table, or in a second table whose primary key is also a foreign key to the first. Split only when the extra data is large, optional or more sensitive.

**A tree**: each staff member has a manager who is also a staff member: a foreign key to the same table (`staff.manager_id`). Query it with a [recursive CTE](/sql-reference/subqueries-and-ctes).

## The comma-list trap

A tempting shortcut: tags on a product as one text column, `'usb,wireless,sale'`. Every question then becomes string matching:

```sql
CREATE TABLE gadgets (id integer PRIMARY KEY, name text NOT NULL, tags text NOT NULL);
INSERT INTO gadgets VALUES (1, 'Mouse', 'usb,wireless,sale'), (2, 'Hub', 'usb'), (3, 'Speaker', 'wireless,usb-c');

SELECT name FROM gadgets WHERE tags LIKE '%usb%' ORDER BY id;
```

```text
   name
---------
 Mouse
 Hub
 Speaker
(3 rows)
```

The speaker matched "usb" because of "usb-c". Patching the pattern (`',' || tags || ',' LIKE '%,usb,%'`) works but can't use an index, can't stop typos like `'wirless'`, and can't count products per tag without splitting strings. The relational design is a tag table and a junction:

```sql
CREATE TABLE tags (id integer PRIMARY KEY, name text NOT NULL UNIQUE);
CREATE TABLE gadget_tags (
    gadget_id integer NOT NULL REFERENCES gadgets(id),
    tag_id    integer NOT NULL REFERENCES tags(id),
    PRIMARY KEY (gadget_id, tag_id)
);
INSERT INTO tags VALUES (1, 'usb'), (2, 'wireless'), (3, 'sale'), (4, 'usb-c');
INSERT INTO gadget_tags VALUES (1, 1), (1, 2), (1, 3), (2, 1), (3, 2), (3, 4);

SELECT t.name AS tag, COUNT(*) AS gadgets
FROM tags AS t JOIN gadget_tags AS gt ON gt.tag_id = t.id
GROUP BY t.name
ORDER BY gadgets DESC, tag;
```

```text
   tag    | gadgets
----------+---------
 usb      |       2
 wireless |       2
 sale     |       1
 usb-c    |       1
(4 rows)
```

(PostgreSQL arrays and [JSON columns](/sql-reference/json) are a middle ground: useful for data you read as a whole, poor for data you search and join on.)

## Normal forms, in plain words

Normalisation is the formal version of "one fact, one place". The first three forms cover nearly everything:

| Form | Rule | Breaks it |
|---|---|---|
| 1st | one value per cell; no repeating groups | `tags = 'usb,wireless'`, columns `phone1, phone2, phone3` |
| 2nd | every column depends on the **whole** key | `order_items` with `product_name` (depends only on `product_id`) |
| 3rd | non-key columns depend only on the key, not on each other | `customers` with `city` **and** `city_population` |

"The key, the whole key, and nothing but the key."

## History and snapshots

Some copying is correct. `order_items.unit_price` looks like a duplicate of `products.price`, but it isn't the same fact: it's the price **when the order was placed**. Order 7 bought the keyboard at 85.00, before the price was 89.00:

```sql
SELECT i.order_id, p.name, i.unit_price, p.price AS price_now
FROM order_items AS i JOIN products AS p ON p.id = i.product_id
WHERE i.unit_price <> p.price;
```

```text
 order_id |         name        | unit_price | price_now
----------+---------------------+------------+-----------
        7 | Mechanical keyboard |      85.00 |     89.00
(1 row)
```

Ask "will this value change, and if it does, should old records change with it?" If not, store a snapshot. Addresses on orders and tax rates on invoices are the same.

## Choices that come up every time

- **Fixed lists** (order status): a `CHECK (status IN (...))` is simple. A lookup table (`statuses`) is better when the list changes or carries extra data (a label, a sort order). PostgreSQL also has `CREATE TYPE ... AS ENUM`.
- **Soft delete**: a `deleted_at timestamptz` column instead of deleting keeps history, but every query must remember `WHERE deleted_at IS NULL`. A view helps (see [views and triggers](/sql-reference/views-and-triggers)).
- **Audit columns**: `created_at` and `updated_at` on most tables cost little and answer many support questions.
- **Naming**: pick a style and keep it. Lower-case `snake_case` avoids quoting in PostgreSQL (unquoted names are folded to lower case there). Plural table names (`customers`) or singular, but not both.
- **Money**: never floating point (see [insert, update and delete](/sql-reference/insert-update-delete)).

## Designs that cause trouble

| Design | Problem | Instead |
|---|---|---|
| comma lists in a column | can't index, join or validate | a junction table |
| `col1`, `col2`, `col3` | a fixed limit, awkward queries | a child table |
| entity-attribute-value (`entity, attribute, value` rows for everything) | no types, no constraints, painful queries | real columns; JSON for genuinely free-form extras |
| one table per customer, year or tenant | schema changes multiply, queries need `UNION` | one table with a column for it (and partitions if it's huge) |
| no foreign keys "for speed" | orphan rows, and a slower hunt for them later | foreign keys, with indexes on them |

## Denormalising on purpose

Sometimes a copy is worth it for speed: a `orders.total` column kept up to date so a report doesn't sum items every time. Do it after measuring, keep the source of truth clear, and have the database maintain the copy (a trigger, a generated column or a materialised view) rather than every program remembering to. See [indexes and query plans](/sql-reference/indexes-and-query-plans) first: an index is often the cheaper fix.
