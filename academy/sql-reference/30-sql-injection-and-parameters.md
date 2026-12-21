---
title: SQL injection and parameters
group: Databases and safety
summary: How SQL injection works, why parameters stop it, parameterised queries in Python, C#, Rust and C, table and column names that can't be parameters, LIKE wildcards, and least privilege.
---
**SQL injection** happens when a program builds SQL by pasting user input into the query text. The input stops being data and becomes code. It has been on the OWASP Top 10 for as long as there's been one, and it's completely preventable.

## How it works

A program looks up a customer by name, building the query with string formatting:

```python
sql = f"SELECT id, name, email FROM customers WHERE name = '{name}'"
```

With `Ada Lovelace` it works. Now someone types `x' OR '1'='1`. The query becomes:

```sql
SELECT id, name, email FROM customers WHERE name = 'x' OR '1'='1' ORDER BY id LIMIT 3;
```

```text
 id |     name     |       email
----+--------------+-------------------
  1 | Ada Lovelace | ada@example.com
  2 | Alan Turing  | alan@example.com
  3 | Grace Hopper | grace@example.com
(3 rows)
```

The quote in the input closed the string, and the rest became SQL: every customer is returned (only the first three are shown here). Worse inputs can read other tables with `UNION SELECT`, change data, or, with some drivers that allow several statements per call, run `; DROP TABLE customers; --`.

> [!WARNING]
> Escaping quotes by hand (replacing `'` with `''`) is not a fix. Character sets, numeric contexts (`WHERE id = 1 OR 1=1`, no quotes needed) and driver quirks have all broken hand-rolled escaping. Use parameters.

## The fix: parameters

A **parameterised query** (also called a prepared statement or bind variables) sends the SQL text and the values separately. The SQL is parsed first, with placeholders; the values fill the placeholders afterwards and can never change the query's structure. `x' OR '1'='1` is then just a strange name that matches nobody.

The placeholder syntax depends on the driver:

| Driver | Placeholder |
|---|---|
| SQLite (C API, Python `sqlite3`, rusqlite) | `?`, `?1`, `:name`, `$name` |
| psycopg (Python, PostgreSQL) | `%s`, `%(name)s` |
| Npgsql, Microsoft.Data.Sqlite (C#) | `@name` or `$name` |
| PostgreSQL itself (`PREPARE`, libpq) | `$1`, `$2` |
| JDBC | `?` |

### Python (sqlite3)

Both versions side by side, so you can try the attack:

```python
import sqlite3
import sys

con = sqlite3.connect("shop.db")
name = sys.argv[1]

# WRONG: the input becomes part of the SQL text
rows = con.execute(f"SELECT id, name, email FROM customers WHERE name = '{name}'").fetchall()
print("unsafe:", rows)

# RIGHT: the SQL is fixed; the input is sent separately as a parameter
rows = con.execute("SELECT id, name, email FROM customers WHERE name = ?", (name,)).fetchall()
print("safe:  ", rows)
```

```text
$ python3 lookup.py "x' OR '1'='1"
unsafe: [(1, 'Ada Lovelace', 'ada@example.com'), (2, 'Alan Turing', 'alan@example.com'), ...]
safe:   []
```

### Python (psycopg, PostgreSQL)

```python
import sys

import psycopg

name = sys.argv[1]
with psycopg.connect("dbname=shop") as con:
    rows = con.execute(
        "SELECT id, name, email FROM customers WHERE name = %s", (name,)
    ).fetchall()
    print(rows)

    # named parameters work too
    rows = con.execute(
        "SELECT name FROM customers WHERE country = %(country)s AND joined >= %(since)s ORDER BY name",
        {"country": "US", "since": "2025-06-01"},
    ).fetchall()
    print(rows)
```

> [!PITFALL]
> psycopg's `%s` looks like Python's `%` formatting, but it isn't. `con.execute("... = %s" % name)` is string formatting and **is** injectable. Pass the values as the second argument and let the driver do it.

### C# (Microsoft.Data.Sqlite)

A file-based app (`dotnet run Lookup.cs`); the same code works with Npgsql for PostgreSQL using `NpgsqlConnection` and `@name`:

```csharp
#:package Microsoft.Data.Sqlite@10.*
using Microsoft.Data.Sqlite;

var name = args.Length > 0 ? args[0] : "Ada Lovelace";

using var con = new SqliteConnection("Data Source=shop.db");
con.Open();

using var cmd = con.CreateCommand();
cmd.CommandText = "SELECT id, name, email FROM customers WHERE name = $name";
cmd.Parameters.AddWithValue("$name", name);

using var reader = cmd.ExecuteReader();
while (reader.Read())
{
    Console.WriteLine($"{reader.GetInt64(0)} {reader.GetString(1)} {reader.GetString(2)}");
}
```

With EF Core, `FromSql($"... WHERE name = {name}")` and `ExecuteSql($"...")` turn the interpolated values into parameters, so they're safe. `FromSqlRaw` with a string you built yourself is not. See [relationships and queries](/tracks/aspnet/a09-relationships-and-queries) for EF Core.

### Rust (rusqlite)

`cargo add rusqlite --features bundled`:

```rust
use rusqlite::{params, Connection};

fn main() -> rusqlite::Result<()> {
    let name = std::env::args().nth(1).unwrap_or_else(|| "Ada Lovelace".into());
    let con = Connection::open("shop.db")?;

    let mut stmt = con.prepare("SELECT id, name, email FROM customers WHERE name = ?1")?;
    let rows = stmt.query_map(params![name], |row| {
        Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?, row.get::<_, String>(2)?))
    })?;
    for row in rows {
        let (id, name, email) = row?;
        println!("{id} {name} {email}");
    }
    Ok(())
}
```

### C (SQLite C API)

Compile with `cc lookup.c -lsqlite3`:

```c
#include <sqlite3.h>
#include <stdio.h>

int main(int argc, char **argv)
{
    const char *name = argc > 1 ? argv[1] : "Ada Lovelace";
    sqlite3 *db = NULL;
    sqlite3_stmt *stmt = NULL;
    int rc = 1;

    if (sqlite3_open_v2("shop.db", &db, SQLITE_OPEN_READONLY, NULL) != SQLITE_OK) {
        fprintf(stderr, "open: %s\n", sqlite3_errmsg(db));
        goto done;
    }
    if (sqlite3_prepare_v2(db, "SELECT id, name, email FROM customers WHERE name = ?1",
                           -1, &stmt, NULL) != SQLITE_OK) {
        fprintf(stderr, "prepare: %s\n", sqlite3_errmsg(db));
        goto done;
    }
    /* SQLITE_TRANSIENT: SQLite copies the string, so name may change afterwards */
    sqlite3_bind_text(stmt, 1, name, -1, SQLITE_TRANSIENT);

    int step;
    while ((step = sqlite3_step(stmt)) == SQLITE_ROW) {
        printf("%lld %s %s\n", (long long)sqlite3_column_int64(stmt, 0),
               (const char *)sqlite3_column_text(stmt, 1),
               (const char *)sqlite3_column_text(stmt, 2));
    }
    if (step != SQLITE_DONE) {
        fprintf(stderr, "step: %s\n", sqlite3_errmsg(db));
        goto done;
    }
    rc = 0;
done:
    sqlite3_finalize(stmt);
    sqlite3_close(db);
    return rc;
}
```

`sqlite3_bind_*` functions number the parameters from 1. Always check `sqlite3_step` ends with `SQLITE_DONE`, and always `sqlite3_finalize` every statement.

## What can't be a parameter

Parameters stand for **values**. Table names, column names, `ASC`/`DESC` and keywords can't be parameters. When a user picks a sort column, map their choice onto a fixed list:

```python
SORTS = {"name": "name", "newest": "joined DESC", "city": "city NULLS LAST"}

def customers_sorted(con, sort_key):
    order_by = SORTS.get(sort_key, "name")   # never the raw input
    return con.execute(f"SELECT name, city, joined FROM customers ORDER BY {order_by}").fetchall()
```

The f-string is safe here only because `order_by` can only be one of three strings you wrote. If you must use a name you didn't write, quote it as an identifier with the driver's helper (`psycopg.sql.Identifier`, for example), and still check it against the table's real columns.

## Lists and LIKE

**IN lists**: build one placeholder per value, never paste the values:

```python
ids = [1, 3, 7]
marks = ", ".join("?" for _ in ids)               # "?, ?, ?"
rows = con.execute(f"SELECT name FROM customers WHERE id IN ({marks})", ids).fetchall()
```

(psycopg can pass a Python list for `= ANY(%s)` in PostgreSQL instead.)

**LIKE**: a parameter stops injection, but `%` and `_` in the input are still wildcards. A search box where someone types `%` matches everything. Escape them when the user means them literally:

```python
def like_escape(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

pattern = "%" + like_escape(user_text) + "%"
rows = con.execute("SELECT name FROM products WHERE name LIKE ? ESCAPE '\\'", (pattern,)).fetchall()
```

## Defence in depth

Parameters are the fix. These limit the damage if something is missed:

- **Least privilege**: the web app's database user can read and write the tables it needs and nothing more. It doesn't own the schema, can't `DROP`, and doesn't see other applications' databases. In PostgreSQL: `CREATE ROLE shop_app LOGIN PASSWORD '...'`, then `GRANT SELECT, INSERT, UPDATE ON orders, order_items TO shop_app;` and so on.
- **One statement per call**: most drivers refuse several statements in one parameterised call, which blocks the `; DROP TABLE` style.
- **Don't show database errors to users**: log them, and show a generic message. Error text helps an attacker map the schema.
- **Validate input** for what it should be (an id is a positive integer, a date is a date) before it gets near the database.
- **Review raw SQL** in code that otherwise uses an ORM: the escape hatches (`FromSqlRaw`, `text()`, `.raw()`) are where injection hides.
- **Test for it**: put `'` and `x' OR '1'='1` in every input in your tests; a parameterised query returns nothing or a clean error.

Stored procedures don't help by themselves: a procedure that builds dynamic SQL from its arguments is just as injectable.
