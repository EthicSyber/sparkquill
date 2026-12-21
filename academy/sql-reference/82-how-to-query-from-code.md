---
title: How to query from code
group: How to
summary: A small data layer in Python for SQLite and PostgreSQL. Opening connections with the right settings, rows as dicts, an all-or-nothing order with transactions, and what the same pieces are called in C#, Rust and C.
---
Every language talks to a database the same way: open a **connection**, send SQL with **parameters**, read **rows**, and wrap related changes in a **transaction**. This page builds a small data layer for the [shop database](/sql-reference/sample-database) that places an order: insert the order, take each item out of stock, record the items, and do all of it or none of it.

## SQLite from Python

```python
"""A small data layer for the shop database (SQLite)."""
import sqlite3
from contextlib import closing


def connect(path="shop.db"):
    con = sqlite3.connect(path, autocommit=False, timeout=5.0)  # Python 3.12+
    con.row_factory = sqlite3.Row                # rows act like dicts: row["name"]
    con.execute("PRAGMA foreign_keys = ON")
    return con


def customer_orders(con, customer_id):
    return con.execute(
        """
        SELECT o.id, o.status, SUM(i.qty * i.unit_price) AS total
        FROM orders AS o JOIN order_items AS i ON i.order_id = o.id
        WHERE o.customer_id = ?
        GROUP BY o.id, o.status
        ORDER BY o.id
        """,
        (customer_id,),
    ).fetchall()


def place_order(con, customer_id, items, when):
    """items: list of (product_id, qty). All or nothing."""
    with con:                                    # commit at the end, roll back on any exception
        order_id = con.execute(
            "INSERT INTO orders (customer_id, ordered_at, status) VALUES (?, ?, 'pending') RETURNING id",
            (customer_id, when),
        ).fetchone()[0]
        for product_id, qty in items:
            sold = con.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ? RETURNING price",
                (qty, product_id, qty),
            ).fetchone()
            if sold is None:
                raise ValueError(f"product {product_id}: not enough stock")
            con.execute(
                "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
                (order_id, product_id, qty, sold["price"]),
            )
    return order_id


if __name__ == "__main__":
    with closing(connect()) as con:
        for row in customer_orders(con, 1):
            print(dict(row))
        print("new order", place_order(con, 6, [(1, 1), (2, 2)], "2026-05-03 09:00:00"))
        try:
            place_order(con, 6, [(1, 1), (3, 1)], "2026-05-03 09:05:00")   # USB-C hub: none left
        except ValueError as e:
            print("refused:", e)
        print("orders now", con.execute("SELECT COUNT(*) FROM orders").fetchone()[0])
        print("keyboards left", con.execute("SELECT stock FROM products WHERE id = 1").fetchone()[0])
```

```text
$ python3 shopdb.py
{'id': 1, 'status': 'shipped', 'total': 108.98}
{'id': 3, 'status': 'shipped', 'total': 223.5}
{'id': 10, 'status': 'paid', 'total': 34.99}
new order 13
refused: product 3: not enough stock
orders now 13
keyboards left 11
```

The second order asked for a keyboard and a USB-C hub. The keyboard's stock was taken first, then the hub turned out to be sold out, and the exception rolled back the whole transaction: no order 14, and the keyboard's stock is back to 11.

What each piece is for:

- **`connect()` in one place**, so every connection gets `foreign_keys = ON`, a busy timeout and the row factory. Forgetting a setting in one corner of a program is how bugs start.
- **`autocommit=False`** (Python 3.12+) makes the `sqlite3` module follow the standard Python database API: a transaction is always open, and `commit()` or `rollback()` ends it. Older Python versions have the legacy `isolation_level` behaviour, which only opens transactions before data-changing statements.
- **`with con:`** commits when the block ends and rolls back if it raises. It does **not** close the connection; `closing()` does that.
- **`?` parameters** everywhere (see [SQL injection and parameters](/sql-reference/sql-injection-and-parameters)).
- **`RETURNING`** gets the new id and the current price in the same statement that changed the row.
- **The stock check is inside the `UPDATE`** (`AND stock >= ?`), so two orders at once can't both take the last one (see [transactions](/sql-reference/transactions)).

## PostgreSQL from Python

With psycopg 3 (`pip install "psycopg[binary]"`), the same layer changes very little:

```python
"""The same data layer for PostgreSQL, with psycopg 3."""
import os

import psycopg
from psycopg.rows import dict_row


def connect():
    # e.g. DATABASE_URL=postgresql://shop_app@localhost/shop (password in ~/.pgpass)
    return psycopg.connect(os.environ.get("DATABASE_URL", "dbname=shop"), row_factory=dict_row)


def place_order(con, customer_id, items, when):
    with con.transaction():                      # commit at the end, roll back on any exception
        order_id = con.execute(
            "INSERT INTO orders (customer_id, ordered_at, status) VALUES (%s, %s, 'pending') RETURNING id",
            (customer_id, when),
        ).fetchone()["id"]
        for product_id, qty in items:
            sold = con.execute(
                "UPDATE products SET stock = stock - %s WHERE id = %s AND stock >= %s RETURNING price",
                (qty, product_id, qty),
            ).fetchone()
            if sold is None:
                raise ValueError(f"product {product_id}: not enough stock")
            con.execute(
                "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (%s, %s, %s, %s)",
                (order_id, product_id, qty, sold["price"]),
            )
    return order_id


if __name__ == "__main__":
    with connect() as con:
        print("new order", place_order(con, 6, [(1, 1), (2, 2)], "2026-05-03 09:00:00"))
        try:
            place_order(con, 6, [(1, 1), (3, 1)], "2026-05-03 09:05:00")
        except ValueError as e:
            print("refused:", e)
        print(con.execute("SELECT COUNT(*) AS orders FROM orders").fetchone())
```

- Placeholders are `%s` instead of `?`.
- `dict_row` gives plain dicts.
- `con.transaction()` is the explicit transaction block; `with connect() as con:` commits when it ends and closes the connection.
- The connection details come from the environment, never from the code.

A web application keeps a **pool** of open connections rather than connecting per request: `psycopg_pool.ConnectionPool` in Python, built into Npgsql and most other drivers.

## The same pieces in other languages

| | C# | Rust | C |
|---|---|---|---|
| SQLite driver | Microsoft.Data.Sqlite | rusqlite | the SQLite C API (`sqlite3.h`) |
| PostgreSQL driver | Npgsql | `postgres`, `tokio-postgres`, sqlx | libpq |
| connection | `new SqliteConnection("Data Source=shop.db")` | `Connection::open("shop.db")` | `sqlite3_open_v2()` |
| parameters | `cmd.Parameters.AddWithValue("$id", id)` | `params![id]` | `sqlite3_bind_int64()` |
| transaction | `using var tx = con.BeginTransaction(); ... tx.Commit();` | `let tx = con.transaction()?; ... tx.commit()?;` | `BEGIN` / `COMMIT` / `ROLLBACK` with `sqlite3_exec()` |
| rolls back if you don't commit | yes, on `Dispose` | yes, on drop | no: you must |
| higher level | Dapper, EF Core | sqlx (checks queries at compile time), Diesel | (none standard) |

The [SQL injection page](/sql-reference/sql-injection-and-parameters) has a complete, tested lookup program in each of these languages, and the [ASP.NET track](/tracks/aspnet/a09-relationships-and-queries) uses EF Core with SQLite.

## Checklist for any data layer

- One function opens connections, with the settings applied.
- Every value goes in as a parameter.
- Related changes share one transaction, and an error rolls it back.
- Connections are closed (or returned to the pool), even on errors.
- Database errors are logged in full and shown to users as a short, generic message.
- Tests run against a real database: a temporary SQLite file, or a throwaway PostgreSQL database, built by the same [migrations](/sql-reference/migrations-and-backups) as production.
