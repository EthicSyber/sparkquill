---
title: JSON, CSV and SQLite
group: Standard library
summary: Reading and writing the three data formats you will use most, all built in, with the gotchas that bite first.
---
## JSON

```python
import json
from pathlib import Path

data = {"name": "Ada", "tags": ["math", "code"], "active": True, "score": None}
text = json.dumps(data, indent=2, sort_keys=True)  # Python → JSON string
back = json.loads(text)                            # JSON string → Python

Path("data.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
loaded = json.loads(Path("data.json").read_text(encoding="utf-8"))
# or with file objects: json.dump(data, f) / json.load(f)
```

| JSON | Python |
|---|---|
| object | `dict` |
| array | `list` |
| string | `str` |
| number | `int` / `float` |
| `true` / `false` / `null` | `True` / `False` / `None` |

> [!PITFALL]
> JSON has no dates, sets, tuples or `Decimal`. `json.dumps(datetime.now())` raises `TypeError`. Convert first, or pass `default=str`. Tuples come back as lists, and dict keys always come back as strings.

```python
json.dumps({"when": datetime.now()}, default=str)
from dataclasses import asdict
json.dumps(asdict(task))           # dataclass → dict → JSON
```

## CSV

```python
import csv

with open("people.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):              # each row is a dict keyed by the header
        print(row["name"], int(row["age"]))    # every value is a str: convert yourself

rows = [{"name": "Ada", "age": 36}, {"name": "Linus", "age": 28}]
with open("out.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["name", "age"])
    w.writeheader()
    w.writerows(rows)
```

> [!TIP]
> Always open CSV files with `newline=""`; otherwise you get blank lines between rows on Windows. Excel-made files may start with a BOM: open them with `encoding="utf-8-sig"`.

Use `csv.reader` / `csv.writer` for plain lists, `delimiter=";"` or `"\t"` for other separators, and `csv.Sniffer` to guess the format. For big analytical work, see [pandas](/python-reference/pandas).

## SQLite

A full SQL database in one file, with no server.

```python
import sqlite3

con = sqlite3.connect("app.db")
con.row_factory = sqlite3.Row             # rows act like dicts
con.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY,
        spent_on TEXT NOT NULL,
        category TEXT NOT NULL,
        amount_cents INTEGER NOT NULL
    )""")

with con:                                  # commits on success, rolls back on error
    con.execute(
        "INSERT INTO expenses (spent_on, category, amount_cents) VALUES (?, ?, ?)",
        ("2026-12-21", "food", 1250),
    )

for row in con.execute("SELECT category, SUM(amount_cents) AS total FROM expenses GROUP BY category"):
    print(row["category"], row["total"] / 100)
con.close()
```

> [!WARNING]
> **Never** build SQL with f-strings or `+`. Always use `?` placeholders (or `:name` with a dict). `f"... WHERE name = '{name}'"` is an SQL injection hole.

Other tips: `executemany(sql, rows)` for bulk inserts; `sqlite3.connect(":memory:")` for tests; store money as integer cents; `python -m sqlite3 app.db` opens a shell (3.12+).

## Try it

```python
import csv, io, json, sqlite3

raw = "date,category,amount\n2026-12-20,food,12.50\n2026-12-21,travel,30\n2026-12-21,food,4.25\n"
rows = list(csv.DictReader(io.StringIO(raw)))

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE t (day TEXT, category TEXT, cents INTEGER)")
with con:
    con.executemany("INSERT INTO t VALUES (?, ?, ?)",
                    [(r["date"], r["category"], round(float(r["amount"]) * 100)) for r in rows])
totals = {c: cents / 100 for c, cents in con.execute(
    "SELECT category, SUM(cents) FROM t GROUP BY category ORDER BY category")}
print(json.dumps(totals, indent=2))
```
