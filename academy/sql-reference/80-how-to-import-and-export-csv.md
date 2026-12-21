---
title: How to import and export CSV
group: How to
summary: Loading a CSV file into SQLite and PostgreSQL through a staging table, empty values and NULL, exporting query results to CSV, and doing it from Python.
---
Spreadsheets, exports from other systems and open data mostly arrive as CSV. The reliable way in is the same in every database: load the file as text into a **staging table**, check it, then convert it into the real table with SQL.

The file for this page, `new_products.csv`:

```text
sku,name,price
A1,Desk mat,19.5
A2,"Lamp, LED",29
A3,Stand,
```

Note the quoted name with a comma in it, and the missing price on the last line.

## SQLite

`.import --csv` reads a CSV into a table. If the table doesn't exist, it creates one with every column as `TEXT`, named from the header row:

```text
$ sqlite3 shop.db
sqlite> .import --csv new_products.csv staging
sqlite> SELECT *, typeof(price) FROM staging;
A1|Desk mat|19.5|text
A2|Lamp, LED|29|text
A3|Stand||text
```

The missing price arrived as an empty string, not NULL. Importing straight into a typed table shows why staging is worth it:

```text
sqlite> CREATE TABLE new_products (sku TEXT PRIMARY KEY, name TEXT NOT NULL, price REAL) STRICT;
sqlite> .import --csv --skip 1 new_products.csv new_products
new_products.csv:4: INSERT failed: cannot store TEXT value in REAL column new_products.price
sqlite> SELECT * FROM new_products;
A1|Desk mat|19.5
A2|Lamp, LED|29.0
```

> [!PITFALL]
> `.import` isn't all-or-nothing: the rows before the bad line stayed in the table. Import into a staging table, or wrap the import in `BEGIN;` ... `COMMIT;` and `ROLLBACK;` if it reports an error.

From staging, convert with SQL, turning empty strings into NULL:

```text
sqlite> DELETE FROM new_products;
sqlite> INSERT INTO new_products (sku, name, price)
   ...> SELECT sku, name, CAST(NULLIF(price, '') AS REAL) FROM staging;
sqlite> SELECT sku, name, price, typeof(price) FROM new_products;
A1|Desk mat|19.5|real
A2|Lamp, LED|29.0|real
A3|Stand||null
sqlite> DROP TABLE staging;
```

This is also the place to trim spaces, fix case, check for duplicates (`GROUP BY sku HAVING COUNT(*) > 1`) and reject rows that don't fit, before anything touches the real table.

**Export** with headers on and CSV mode, sending one query's output to a file:

```text
sqlite> .headers on
sqlite> .mode csv
sqlite> .once customers.csv
sqlite> SELECT id, name, city FROM customers;
```

Or in one command from the shell: `sqlite3 -header -csv shop.db "SELECT id, name, city FROM customers" > customers.csv`.

## PostgreSQL

The server's `COPY` command reads files on the **server**. From your own machine, use psql's `\copy`, which has the same options but reads and writes files where psql runs:

```text
shop=# CREATE TABLE staging (sku text, name text, price text);
shop=# \copy staging FROM 'new_products.csv' CSV HEADER
COPY 3
shop=# INSERT INTO products (name, category, price, stock)
shop-# SELECT name, 'accessories', price::numeric, 0 FROM staging WHERE price IS NOT NULL;
INSERT 0 2
```

In `CSV` format, PostgreSQL reads an unquoted empty value as NULL (and a quoted `""` as an empty string), so `A3`'s price is already NULL here.

**Export** any query:

```text
shop=# \copy (SELECT id, name, city FROM customers ORDER BY id) TO 'customers.csv' CSV HEADER
COPY 8
```

`COPY` is also the fastest way to load big files: much faster than many `INSERT`s.

## From Python

The `csv` module handles quoting; parameters handle the values (see [SQL injection and parameters](/sql-reference/sql-injection-and-parameters)):

```python
import csv
import sqlite3

con = sqlite3.connect("shop.db")
with open("new_products.csv", newline="", encoding="utf-8") as f, con:
    rows = [(r["sku"], r["name"], float(r["price"]) if r["price"] else None)
            for r in csv.DictReader(f)]
    con.executemany("INSERT INTO new_products (sku, name, price) VALUES (?, ?, ?)", rows)
```

`with con:` commits if the block finishes and rolls back if anything raises, so a bad row leaves the table unchanged.

## CSV gotchas

| Problem | Fix |
|---|---|
| a byte-order mark makes the first header `\ufeffsku` | open with `encoding="utf-8-sig"`, or strip it |
| Excel wrote `;` separators (some locales) | `.separator ";"` in SQLite, `DELIMITER ';'` in `COPY` |
| `1,234.50` or `1.234,50` | clean in staging with `replace()` before casting |
| dates like `03/04/2026` | ambiguous: convert in staging with an explicit format, store ISO `2026-04-03` |
| leading zeros lost (`007` became `7`) | keep codes, phone numbers and ZIP codes as text |
| line breaks inside quoted values | fine for real CSV parsers; a problem for `split(',')`. Never parse CSV by hand. |
