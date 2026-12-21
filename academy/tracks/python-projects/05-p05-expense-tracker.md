---
title: "P5: Expense tracker"
group: "Part 2: Talking to the internet"
summary: A personal expense tracker on SQLite with subcommands, dataclasses, money stored as cents, monthly reports and CSV import and export.
decks: [python]
labs: [python-data-drills]
---
## What you'll build

`spend`, an expense tracker that keeps your data in a single SQLite file:

```text
$ spend add 12.50 food "lunch with Ken" --date 2026-12-21
added #1    2026-12-21  food                12.50  lunch with Ken
$ spend add 42 transport --date 2026-12-19
added #2    2026-12-19  transport           42.00
$ spend import bank-december.csv
imported 5 expenses (0 duplicates skipped, 1 income rows ignored)
$ spend import bank-december.csv
imported 0 expenses (5 duplicates skipped, 1 income rows ignored)
$ spend report --month 2026-12
December 2026
  food                44.90  ███
  rent               950.00  ████████████████████████████████████████████████████████████
  subscriptions       12.99  █
  transport           87.10  ██████
  total            1,094.99
```

It's the same Expense Tracker the C# Guide builds, in Python, so you can compare the two languages side by side.

## What you'll learn

- Designing a small SQLite schema and creating it from Python
- Parameterized queries, and why f-strings in SQL are dangerous
- Money as integer cents, parsed with `Decimal`
- Dataclasses as rows
- `argparse` subcommands: `add`, `list`, `report`, `import`, `export`, `delete`
- `GROUP BY` reports, and a text bar chart
- Importing a bank's CSV export without creating duplicates

## Step 1: the schema

```python
SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id           INTEGER PRIMARY KEY,
    spent_on     TEXT    NOT NULL,            -- ISO date: 2026-12-21
    category     TEXT    NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    note         TEXT    NOT NULL DEFAULT '',
    UNIQUE (spent_on, category, amount_cents, note)
);
CREATE INDEX IF NOT EXISTS ix_expenses_spent_on ON expenses (spent_on);
"""
```

- SQLite has no date type, but **ISO dates sort and compare correctly as text**, so `spent_on LIKE '2026-12-%'` or `BETWEEN '2026-12-01' AND '2026-12-31'` just work.
- The `CHECK` constraint is a last line of defence: even buggy code can't store a zero or negative expense.
- The `UNIQUE` constraint lets the importer skip rows it has seen before (Step 5).

`con.executescript(SCHEMA)` runs it, and `IF NOT EXISTS` makes that safe on every start. See [JSON, CSV and SQLite](/python-reference/json-csv-sqlite).

## Step 2: money is not a float

```python
>>> 0.1 + 0.2
0.30000000000000004
```

Floats can't represent most decimal fractions exactly, and the errors add up in totals. Two rules fix it:

1. **Store integer cents** in the database: `1250` means 12.50.
2. **Parse user input with `Decimal`**, which does decimal maths exactly:

```python
from decimal import Decimal, InvalidOperation

def to_cents(text: str) -> int:
    try:
        value = Decimal(text.replace(",", "").lstrip("$£€"))
    except InvalidOperation:
        raise ValueError(f"{text!r} isn't an amount") from None
    if value <= 0 or value.as_tuple().exponent < -2:
        raise ValueError(f"{text!r} must be positive, with at most 2 decimals")
    return int(value * 100)

def money(cents: int) -> str:
    return f"{cents / 100:,.2f}"     # only for display
```

> [!NOTE]
> C# has `decimal` built in as a primitive; Python's `Decimal` lives in the `decimal` module and is slower than `float`, which is why storing cents as `int` is the common choice for both.

## Step 3: rows as dataclasses

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Expense:
    id: int | None
    spent_on: date
    category: str
    amount_cents: int
    note: str = ""

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Expense":
        return cls(row["id"], date.fromisoformat(row["spent_on"]), row["category"], row["amount_cents"], row["note"])
```

`con.row_factory = sqlite3.Row` makes each row behave like a dict, so `from_row` reads columns by name.

## Step 4: always use placeholders

```python
con.execute(
    "INSERT INTO expenses (spent_on, category, amount_cents, note) VALUES (?, ?, ?, ?)",
    (e.spent_on.isoformat(), e.category, e.amount_cents, e.note),
)
```

> [!WARNING]
> Never build SQL with f-strings: `f"... WHERE category = '{cat}'"`. A category of `x' OR '1'='1` changes the meaning of your query. That's **SQL injection**, still one of the most common security bugs. With `?` placeholders the database treats values as data, never as SQL.

Filters that are optional (month, category) are built by adding fixed SQL fragments and their values to two lists, never by pasting values in:

```python
sql, params = "SELECT * FROM expenses WHERE 1=1", []
if month:
    sql += " AND spent_on LIKE ?"
    params.append(f"{month}-%")
if category:
    sql += " AND category = ?"
    params.append(category)
```

## Step 5: importing a bank export

Banks export CSV files with their own columns. Ours expects `date,description,amount`, where spending is negative:

```text
date,description,amount
2026-12-01,RENT DECEMBER,-950.00
2026-12-02,SALARY,2400.00
2026-12-03,TESCO STORES,-23.45
```

The importer skips income (positive amounts), guesses a category from keywords, and relies on the `UNIQUE` constraint with `INSERT OR IGNORE` to skip rows already imported, so importing the same file twice is harmless.

```python
RULES = {"rent": "rent", "tesco": "food", "cafe": "food", "uber": "transport", "tfl": "transport"}

def guess_category(description: str) -> str:
    words = set(re.findall(r"[a-z]+", description.lower()))
    return next((cat for word, cat in RULES.items() if word in words), "other")
```

> [!PITFALL]
> The first version of this used `if word in description.lower()`, a substring test. It filed NETFLIX under transport, because "ne**tfl**ix" contains "tfl". Matching whole words avoids that kind of surprise.

## Step 6: reports with `GROUP BY`

```sql
SELECT category, SUM(amount_cents) AS total
FROM expenses
WHERE spent_on LIKE ?
GROUP BY category
ORDER BY category
```

The bar chart is just repeated characters, scaled so the biggest category is 60 wide:

```python
width = round(total / biggest * 60)
print(f"  {category:<14} {money(total):>10}  {'█' * width}")
```

## Practice

**1.** What does `to_cents` return for `"12.5"`, `"$1,200"`, `"0.999"` and `"abc"`?

:::answer
`1250`, `120000`, a `ValueError` (three decimals), and a `ValueError` ("isn't an amount").
:::

**2.** Write the SQL for "the five biggest single expenses this year, biggest first".

:::solution
```python
rows = con.execute(
    "SELECT * FROM expenses WHERE spent_on LIKE ? ORDER BY amount_cents DESC LIMIT 5",
    (f"{date.today().year}-%",),
).fetchall()
```
:::

## Project solution

> [!PROJECT]
> Build `spend.py`:
> 1. The database path comes from `SPEND_DB` (default `~/.spend.db`).
> 2. `add AMOUNT CATEGORY [NOTE] [--date YYYY-MM-DD]`, `list [--month YYYY-MM] [--category C]`, `delete ID`.
> 3. `report [--month YYYY-MM]` shows totals per category with bars and a grand total.
> 4. `import FILE.csv` reads `date,description,amount`, skips income and duplicates, and reports the counts.
> 5. `export FILE.csv [--month]` writes `id,date,category,amount,note`.
> 6. Bad amounts, dates or files give a one-line error and exit code 1.

:::hint
Give every subcommand its own function taking `(con, args)` and register it with `sub_parser.set_defaults(handler=cmd_add)`. Then `main` is just: parse, open the database, `return args.handler(con, args)`.
:::

:::solution Project solution
```python
"""spend: a personal expense tracker on SQLite."""
import argparse
import csv
import os
import re
import sqlite3
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id           INTEGER PRIMARY KEY,
    spent_on     TEXT    NOT NULL,
    category     TEXT    NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    note         TEXT    NOT NULL DEFAULT '',
    UNIQUE (spent_on, category, amount_cents, note)
);
CREATE INDEX IF NOT EXISTS ix_expenses_spent_on ON expenses (spent_on);
"""
RULES = {"rent": "rent", "tesco": "food", "cafe": "food", "pret": "food", "uber": "transport",
         "tfl": "transport", "netflix": "subscriptions", "spotify": "subscriptions"}


@dataclass(frozen=True)
class Expense:
    id: int | None
    spent_on: date
    category: str
    amount_cents: int
    note: str = ""

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Expense":
        return cls(row["id"], date.fromisoformat(row["spent_on"]), row["category"], row["amount_cents"], row["note"])

    def line(self) -> str:
        return f"#{self.id:<4} {self.spent_on}  {self.category:<14} {money(self.amount_cents):>10}  {self.note}"


def to_cents(text: str) -> int:
    try:
        value = Decimal(text.strip().replace(",", "").lstrip("$£€"))
    except InvalidOperation:
        raise ValueError(f"{text!r} isn't an amount") from None
    if value <= 0 or value.as_tuple().exponent < -2:
        raise ValueError(f"{text!r} must be positive, with at most 2 decimals")
    return int(value * 100)


def money(cents: int) -> str:
    return f"{cents / 100:,.2f}"


def iso_date(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} isn't a date like 2026-12-21") from None


def month(text: str) -> str:
    try:
        date.fromisoformat(f"{text}-01")
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} isn't a month like 2026-12") from None
    return text


def connect(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def insert(con: sqlite3.Connection, e: Expense) -> int | None:
    cur = con.execute(
        "INSERT OR IGNORE INTO expenses (spent_on, category, amount_cents, note) VALUES (?, ?, ?, ?)",
        (e.spent_on.isoformat(), e.category.lower(), e.amount_cents, e.note),
    )
    return cur.lastrowid if cur.rowcount else None


def query(con: sqlite3.Connection, month_: str | None = None, category: str | None = None) -> list[Expense]:
    sql, params = "SELECT * FROM expenses WHERE 1=1", []
    if month_:
        sql += " AND spent_on LIKE ?"
        params.append(f"{month_}-%")
    if category:
        sql += " AND category = ?"
        params.append(category.lower())
    return [Expense.from_row(r) for r in con.execute(sql + " ORDER BY spent_on, id", params)]


def guess_category(description: str) -> str:
    words = set(re.findall(r"[a-z]+", description.lower()))
    return next((cat for word, cat in RULES.items() if word in words), "other")


def cmd_add(con, args) -> int:
    e = Expense(None, args.date, args.category, to_cents(args.amount), args.note)
    with con:
        new_id = insert(con, e)
    if new_id is None:
        print("that exact expense is already recorded")
        return 0
    print(f"added {Expense(new_id, e.spent_on, e.category.lower(), e.amount_cents, e.note).line()}")
    return 0


def cmd_list(con, args) -> int:
    rows = query(con, args.month, args.category)
    for e in rows:
        print(e.line())
    print(f"{len(rows)} expenses, {money(sum(e.amount_cents for e in rows))} in total")
    return 0


def cmd_delete(con, args) -> int:
    with con:
        deleted = con.execute("DELETE FROM expenses WHERE id = ?", (args.id,)).rowcount
    print(f"deleted #{args.id}" if deleted else f"no expense #{args.id}")
    return 0 if deleted else 1


def cmd_report(con, args) -> int:
    sql, params = "SELECT category, SUM(amount_cents) AS total FROM expenses", []
    if args.month:
        sql += " WHERE spent_on LIKE ?"
        params.append(f"{args.month}-%")
    rows = con.execute(sql + " GROUP BY category ORDER BY category", params).fetchall()
    if not rows:
        print("nothing recorded for that period")
        return 0
    title = f"{date.fromisoformat(args.month + '-01'):%B %Y}" if args.month else "All time"
    biggest = max(r["total"] for r in rows)
    print(title)
    for r in rows:
        print(f"  {r['category']:<14} {money(r['total']):>10}  {'█' * max(1, round(r['total'] / biggest * 60))}")
    print(f"  {'total':<14} {money(sum(r['total'] for r in rows)):>10}")
    return 0


def cmd_import(con, args) -> int:
    added = duplicates = income = 0
    with args.file.open(newline="", encoding="utf-8-sig") as f, con:
        for n, row in enumerate(csv.DictReader(f), start=2):
            try:
                amount = Decimal(row["amount"].replace(",", ""))
                spent_on = date.fromisoformat(row["date"].strip())
            except (KeyError, InvalidOperation, ValueError, AttributeError):
                raise ValueError(f"{args.file.name} line {n}: expected date,description,amount") from None
            if amount >= 0:
                income += 1
                continue
            e = Expense(None, spent_on, guess_category(row["description"]), to_cents(str(-amount)), row["description"].strip())
            if insert(con, e) is None:
                duplicates += 1
            else:
                added += 1
    print(f"imported {added} expenses ({duplicates} duplicates skipped, {income} income rows ignored)")
    return 0


def cmd_export(con, args) -> int:
    rows = query(con, args.month)
    with args.file.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "date", "category", "amount", "note"])
        w.writerows([e.id, e.spent_on.isoformat(), e.category, f"{e.amount_cents / 100:.2f}", e.note] for e in rows)
    print(f"exported {len(rows)} expenses to {args.file}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="spend", description="Track your spending.")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add", help="record an expense")
    a.add_argument("amount")
    a.add_argument("category")
    a.add_argument("note", nargs="?", default="")
    a.add_argument("--date", type=iso_date, default=date.today())
    a.set_defaults(handler=cmd_add)

    ls = sub.add_parser("list", help="show expenses")
    ls.add_argument("--month", type=month)
    ls.add_argument("--category")
    ls.set_defaults(handler=cmd_list)

    d = sub.add_parser("delete", help="delete an expense by id")
    d.add_argument("id", type=int)
    d.set_defaults(handler=cmd_delete)

    r = sub.add_parser("report", help="totals per category")
    r.add_argument("--month", type=month)
    r.set_defaults(handler=cmd_report)

    i = sub.add_parser("import", help="import a bank CSV (date,description,amount)")
    i.add_argument("file", type=Path)
    i.set_defaults(handler=cmd_import)

    e = sub.add_parser("export", help="write expenses to CSV")
    e.add_argument("file", type=Path)
    e.add_argument("--month", type=month)
    e.set_defaults(handler=cmd_export)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    db = Path(os.environ.get("SPEND_DB", Path.home() / ".spend.db")).expanduser()
    try:
        with connect(db) as con:
            return args.handler(con, args)
    except (ValueError, OSError, sqlite3.Error) as e:
        print(f"spend: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
```

`test_spend.py`:

```python
import csv

import pytest

from spend import guess_category, main, to_cents


@pytest.fixture(autouse=True)
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("SPEND_DB", str(tmp_path / "test.db"))


@pytest.mark.parametrize("text, cents", [("12.5", 1250), ("$1,200", 120000), ("0.01", 1), (" 7 ", 700)])
def test_to_cents(text, cents):
    assert to_cents(text) == cents


@pytest.mark.parametrize("text", ["0", "-3", "0.999", "abc", ""])
def test_bad_amounts(text):
    with pytest.raises(ValueError):
        to_cents(text)


def test_add_list_and_report(capsys):
    assert main(["add", "12.50", "Food", "lunch", "--date", "2026-12-21"]) == 0
    assert main(["add", "40", "transport", "--date", "2026-12-19"]) == 0
    assert main(["add", "9.99", "food", "--date", "2026-11-30"]) == 0
    capsys.readouterr()

    main(["list", "--month", "2026-12"])
    out = capsys.readouterr().out
    assert "2 expenses, 52.50 in total" in out and "lunch" in out

    main(["report", "--month", "2026-12"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "December 2026"
    assert lines[1].split()[:2] == ["food", "12.50"] and lines[-1].split() == ["total", "52.50"]


def test_import_skips_income_and_duplicates(tmp_path, capsys):
    bank = tmp_path / "bank.csv"
    bank.write_text("date,description,amount\n2026-12-01,RENT DECEMBER,-950.00\n"
                    "2026-12-02,SALARY,2400.00\n2026-12-03,TESCO STORES,-23.45\n", encoding="utf-8")
    assert main(["import", str(bank)]) == 0
    assert main(["import", str(bank)]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out == ["imported 2 expenses (0 duplicates skipped, 1 income rows ignored)",
                   "imported 0 expenses (2 duplicates skipped, 1 income rows ignored)"]


def test_categories_match_whole_words():
    assert [guess_category(d) for d in ["NETFLIX.COM", "TFL TRAVEL", "Tesco Stores", "Gym"]] == \
        ["subscriptions", "transport", "food", "other"]


def test_export_round_trip(tmp_path):
    main(["add", "3", "food", "tea", "--date", "2026-12-21"])
    out = tmp_path / "out.csv"
    assert main(["export", str(out)]) == 0
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows == [{"id": "1", "date": "2026-12-21", "category": "food", "amount": "3.00", "note": "tea"}]


def test_errors_are_one_line(capsys):
    assert main(["add", "lots", "food"]) == 1
    assert capsys.readouterr().err == "spend: 'lots' isn't an amount\n"
    assert main(["delete", "99"]) == 1


def test_injection_is_just_data(capsys):
    main(["add", "1", "food", "--date", "2026-12-21"])
    capsys.readouterr()
    main(["list", "--category", "x' OR '1'='1"])
    assert "0 expenses" in capsys.readouterr().out
```
:::

> [!CHALLENGE]
> Add monthly budgets: a `budgets` table (`category`, `monthly_cents`), `spend budget food 300`, and a report column that turns red (with `rich`) when a category is over budget. Then compare your code with the C# Guide's Expense Tracker: where does each language make it easier?

## Quick reference

| Need | Use |
|---|---|
| Open and create the schema | `con = sqlite3.connect(path); con.executescript(SCHEMA)` |
| Rows as dicts | `con.row_factory = sqlite3.Row` |
| Insert safely | `con.execute("… VALUES (?, ?)", (a, b))` |
| Commit or roll back | `with con: …` |
| Ignore duplicates | `INSERT OR IGNORE` + a `UNIQUE` constraint |
| Exact decimal input | `Decimal(text)`, then store `int(value * 100)` |
| Subcommands | `sub = parser.add_subparsers(required=True)`, `sub.add_parser("add").set_defaults(handler=f)` |

## Self-check

**Q1.** Why store amounts as integer cents instead of floats?

:::answer
Floats can't represent most decimal fractions exactly (0.1 + 0.2 isn't 0.3), and the tiny errors add up in totals. Integers are exact, and dividing by 100 only happens for display.
:::

**Q2.** Why does `--category "x' OR '1'='1"` find nothing?

:::answer
The value is passed as a `?` parameter, so SQLite compares the category with that literal text. It is never interpreted as SQL, so the injection attempt is harmless.
:::

**Q3.** How does importing the same file twice avoid duplicates?

:::answer
The table has a `UNIQUE (spent_on, category, amount_cents, note)` constraint and the insert uses `INSERT OR IGNORE`, so a row that already exists is skipped; `rowcount` is 0 for those, which is how the importer counts them.
:::
