---
title: The sample database
group: Start here
summary: The small shop database every example on this shelf uses, with the scripts to create it in SQLite and PostgreSQL.
---
Every example on this shelf runs against the same small **shop** database: customers who place orders for products, and the staff who run the shop. It's small enough to check answers by eye and big enough to show real problems: a customer with no city, a customer who has never ordered, products that are sold out, an order that was cancelled.

## The tables

| Table | Holds | Key columns |
|---|---|---|
| `customers` | 8 customers | `id`; `email` is unique; `city` may be NULL |
| `products` | 10 products in 4 categories | `id`; `name` is unique; `price`, `stock` |
| `orders` | 12 orders | `id`; `customer_id` → `customers`; `status`; `shipped_at` NULL until shipped |
| `order_items` | 20 lines | `(order_id, product_id)`; `qty`; `unit_price` at the time of the order |
| `staff` | 9 people | `id`; `manager_id` → `staff` (a tree) |

```text
customers 1───* orders 1───* order_items *───1 products

staff (manager_id → staff.id)
```

`order_items.unit_price` is stored separately from `products.price` on purpose: prices change, but an old order must keep the price the customer paid. (Order 7 bought a keyboard for 85.00 during a sale.)

> [!TIP]
> The [SQL console](/sql-console) has this database loaded already, running in real SQLite in your browser. It's the quickest way to try a query from any page on this shelf.

## Create it in SQLite

Save the two scripts below as `schema-sqlite.sql` and `data.sql`, then:

```bash
sqlite3 shop.db < schema-sqlite.sql
sqlite3 shop.db < data.sql
sqlite3 shop.db          # then try: SELECT * FROM products;
```

In the `sqlite3` shell, `.mode box` (or `.mode table`) and `.headers on` make results readable, and `.tables` and `.schema products` show the structure.

```sql
PRAGMA foreign_keys = ON;
CREATE TABLE customers (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL,
    email   TEXT NOT NULL UNIQUE,
    city    TEXT,
    country TEXT NOT NULL,
    joined  TEXT NOT NULL
) STRICT;
CREATE TABLE products (
    id       INTEGER PRIMARY KEY,
    name     TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    price    REAL NOT NULL CHECK (price >= 0),
    stock    INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0)
) STRICT;
CREATE TABLE orders (
    id          INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    ordered_at  TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('pending', 'paid', 'shipped', 'cancelled')),
    shipped_at  TEXT
) STRICT;
CREATE TABLE order_items (
    order_id   INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    qty        INTEGER NOT NULL CHECK (qty > 0),
    unit_price REAL NOT NULL,
    PRIMARY KEY (order_id, product_id)
) STRICT;
CREATE TABLE staff (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    role       TEXT NOT NULL,
    manager_id INTEGER REFERENCES staff(id),
    salary     INTEGER NOT NULL
) STRICT;
```

> [!NOTE]
> SQLite has no exact decimal type, so prices are `REAL` (floating point) here. That's fine for learning, but sums can show tiny errors like `59.970000000000006`. Real money in SQLite is best stored as integer cents. PostgreSQL's `numeric` is exact.

## Create it in PostgreSQL

```bash
createdb shop
psql -d shop -f schema-pg.sql
psql -d shop -f data.sql
psql -d shop             # then: SELECT * FROM products;  \dt lists tables, \d products describes one
```

```sql
CREATE TABLE customers (
    id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name    text NOT NULL,
    email   text NOT NULL UNIQUE,
    city    text,
    country text NOT NULL,
    joined  date NOT NULL
);
CREATE TABLE products (
    id       integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name     text NOT NULL UNIQUE,
    category text NOT NULL,
    price    numeric(8,2) NOT NULL CHECK (price >= 0),
    stock    integer NOT NULL DEFAULT 0 CHECK (stock >= 0)
);
CREATE TABLE orders (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers(id),
    ordered_at  timestamp NOT NULL,
    status      text NOT NULL CHECK (status IN ('pending', 'paid', 'shipped', 'cancelled')),
    shipped_at  timestamp
);
CREATE TABLE order_items (
    order_id   integer NOT NULL REFERENCES orders(id),
    product_id integer NOT NULL REFERENCES products(id),
    qty        integer NOT NULL CHECK (qty > 0),
    unit_price numeric(8,2) NOT NULL,
    PRIMARY KEY (order_id, product_id)
);
CREATE TABLE staff (
    id         integer PRIMARY KEY,
    name       text NOT NULL,
    role       text NOT NULL,
    manager_id integer REFERENCES staff(id),
    salary     integer NOT NULL
);
```

## The data (both engines)

```sql
INSERT INTO customers (name, email, city, country, joined) VALUES
 ('Ada Lovelace',   'ada@example.com',   'London',    'UK', '2025-01-14'),
 ('Alan Turing',    'alan@example.com',  'Manchester','UK', '2025-02-03'),
 ('Grace Hopper',   'grace@example.com', 'New York',  'US', '2025-03-22'),
 ('Linus Torvalds', 'linus@example.com', 'Portland',  'US', '2025-05-09'),
 ('Margaret Hamilton','margaret@example.com', 'Boston', 'US', '2025-06-30'),
 ('Radia Perlman',  'radia@example.com', NULL,        'US', '2025-08-18'),
 ('Ken Thompson',   'ken@example.com',   'Berkeley',  'US', '2025-11-02'),
 ('Barbara Liskov', 'barbara@example.com','Boston',   'US', '2026-01-25');
INSERT INTO products (name, category, price, stock) VALUES
 ('Mechanical keyboard', 'peripherals', 89.00, 12),
 ('Wireless mouse',      'peripherals', 24.50, 40),
 ('USB-C hub',           'peripherals', 39.99, 0),
 ('27-inch monitor',     'displays',   249.00, 5),
 ('Laptop stand',        'accessories', 34.99, 18),
 ('Desk lamp',           'accessories', 29.00, 7),
 ('Noise-cancelling headphones', 'audio', 199.00, 9),
 ('Webcam',              'peripherals', 59.90, 3),
 ('Cable organiser',     'accessories',  9.99, 60),
 ('Portable speaker',    'audio',        49.00, 0);
INSERT INTO orders (customer_id, ordered_at, status, shipped_at) VALUES
 (1, '2026-01-05 09:12:00', 'shipped',   '2026-01-06 14:00:00'),
 (2, '2026-01-09 18:40:00', 'shipped',   '2026-01-11 10:30:00'),
 (1, '2026-02-02 11:05:00', 'shipped',   '2026-02-03 09:15:00'),
 (3, '2026-02-14 20:22:00', 'cancelled', NULL),
 (4, '2026-02-20 08:01:00', 'shipped',   '2026-02-24 16:45:00'),
 (3, '2026-03-03 13:30:00', 'shipped',   '2026-03-04 11:00:00'),
 (5, '2026-03-17 15:55:00', 'paid',      NULL),
 (2, '2026-03-28 10:10:00', 'shipped',   '2026-03-30 12:20:00'),
 (7, '2026-04-02 22:48:00', 'shipped',   '2026-04-06 09:00:00'),
 (1, '2026-04-15 07:30:00', 'paid',      NULL),
 (8, '2026-04-21 12:00:00', 'pending',   NULL),
 (4, '2026-04-22 17:35:00', 'paid',      NULL);
INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES
 (1, 1, 1, 89.00), (1, 9, 2, 9.99),
 (2, 4, 1, 249.00),
 (3, 7, 1, 199.00), (3, 2, 1, 24.50),
 (4, 3, 2, 39.99),
 (5, 5, 1, 34.99), (5, 6, 1, 29.00), (5, 9, 3, 9.99),
 (6, 8, 1, 59.90),
 (7, 4, 2, 249.00), (7, 1, 1, 85.00),
 (8, 2, 2, 24.50),
 (9, 10, 1, 49.00), (9, 9, 1, 9.99),
 (10, 5, 1, 34.99),
 (11, 7, 1, 199.00),
 (12, 1, 1, 89.00), (12, 2, 1, 24.50), (12, 6, 2, 29.00);
INSERT INTO staff (id, name, role, manager_id, salary) VALUES
 (1, 'Sam Rivera',  'CEO',               NULL, 180000),
 (2, 'Priya Shah',  'CTO',               1,    165000),
 (3, 'Tom Becker',  'Head of Sales',     1,    120000),
 (4, 'Mei Chen',    'Engineering lead',  2,    135000),
 (5, 'Jonas Berg',  'Engineer',          4,    105000),
 (6, 'Aisha Khan',  'Engineer',          4,    110000),
 (7, 'Leo Martins', 'Sales rep',         3,     72000),
 (8, 'Nora Quinn',  'Sales rep',         3,     75000),
 (9, 'Omar Haddad', 'Support',          2,     64000);
```

## A first look

```sql
SELECT * FROM products ORDER BY id;
```

```text
 id |             name            |   category  | price  | stock
----+-----------------------------+-------------+--------+-------
  1 | Mechanical keyboard         | peripherals |  89.00 |    12
  2 | Wireless mouse              | peripherals |  24.50 |    40
  3 | USB-C hub                   | peripherals |  39.99 |     0
  4 | 27-inch monitor             | displays    | 249.00 |     5
  5 | Laptop stand                | accessories |  34.99 |    18
  6 | Desk lamp                   | accessories |  29.00 |     7
  7 | Noise-cancelling headphones | audio       | 199.00 |     9
  8 | Webcam                      | peripherals |  59.90 |     3
  9 | Cable organiser             | accessories |   9.99 |    60
 10 | Portable speaker            | audio       |  49.00 |     0
(10 rows)
```

```sql
SELECT id, customer_id, ordered_at, status, shipped_at FROM orders ORDER BY id;
```

```text
 id | customer_id |      ordered_at     |   status  |      shipped_at
----+-------------+---------------------+-----------+---------------------
  1 |           1 | 2026-01-05 09:12:00 | shipped   | 2026-01-06 14:00:00
  2 |           2 | 2026-01-09 18:40:00 | shipped   | 2026-01-11 10:30:00
  3 |           1 | 2026-02-02 11:05:00 | shipped   | 2026-02-03 09:15:00
  4 |           3 | 2026-02-14 20:22:00 | cancelled | NULL
  5 |           4 | 2026-02-20 08:01:00 | shipped   | 2026-02-24 16:45:00
  6 |           3 | 2026-03-03 13:30:00 | shipped   | 2026-03-04 11:00:00
  7 |           5 | 2026-03-17 15:55:00 | paid      | NULL
  8 |           2 | 2026-03-28 10:10:00 | shipped   | 2026-03-30 12:20:00
  9 |           7 | 2026-04-02 22:48:00 | shipped   | 2026-04-06 09:00:00
 10 |           1 | 2026-04-15 07:30:00 | paid      | NULL
 11 |           8 | 2026-04-21 12:00:00 | pending   | NULL
 12 |           4 | 2026-04-22 17:35:00 | paid      | NULL
(12 rows)
```
