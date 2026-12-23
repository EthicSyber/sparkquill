---
title: "P11: Code that holds up"
group: "Part 3: Building services"
summary: Break a ten-line file importer five different ways, then rebuild it so it can't be broken - strict checks at the edge, errors that name every problem, all-or-nothing saves, logs you can trust, and tests that invent their own hostile input.
decks: [python]
labs: [python-data-drills]
---
## What you'll build

`stockin`, which reads the delivery files that suppliers send and adds them to a stock database. The job is small on purpose, because this module is about something else: **what happens when the input is wrong, the disk is full, or someone runs it twice.**

```text
$ stockin stock.db files/*.csv --levels levels.csv
INFO imported file='monday.csv' deliveries=2 items=52
ERROR refused file='odd.csv' line 3: quantity '-5' should be a whole number from 1 to 99999
ERROR refused file='odd.csv' line 3: unit_cost 'nan' should look like 12.50
ERROR refused file='odd.csv' line 3: delivered 'yesterday' should be a date like 2026-12-22
ERROR refused file='odd.csv' line 4: quantity '1_000' should be a whole number from 1 to 99999
ERROR refused file='typo.csv' line 3: quantity 'ten' should be a whole number from 1 to 99999
$ echo $?
1
$ stockin stock.db files/monday.csv
WARNING skipped file='monday.csv' reason=already-imported
```

(The real log lines start with the date and time.) Good files go in completely, bad files don't go in at all, and nothing is counted twice.

## What you'll learn

- Checking input once, at the edge, and turning it into a type that can't be wrong
- Which errors to catch, where, and which ones to leave alone
- Saving all or nothing, and making a second run harmless
- Replacing a file so that nobody ever sees half of it
- Log lines that help at three in the morning, and that strangers can't fake
- **Property-based tests** with Hypothesis, which invent input you wouldn't think of
- Testing the failures themselves: a full disk, a bug, a crash half-way

## Step 1: the version that works

```bash
uv init --package stockin && cd stockin
uv add --dev hypothesis pytest pytest-cov
```

Here is the importer most people would write first. Save it as `naive.py`:

```python
import csv, sqlite3, sys

con = sqlite3.connect("naive.db", autocommit=True)
con.execute("CREATE TABLE IF NOT EXISTS deliveries (sku, quantity, unit_cost, delivered)")
for row in csv.DictReader(open(sys.argv[1])):
    con.execute("INSERT INTO deliveries VALUES (?, ?, ?, ?)",
                (row["sku"], int(row["quantity"]), float(row["unit_cost"]), row["delivered"]))
print("done,", con.execute("SELECT count(*) FROM deliveries").fetchone()[0], "deliveries in the database")
```

And a file for it, `files/monday.csv`:

```text
sku,quantity,unit_cost,delivered
TEA-1001,40,2.35,2026-12-21
CUP-2002,12,4.00,2026-12-21
```

```text
$ uv run python naive.py files/monday.csv
done, 2 deliveries in the database
```

It works, so it's finished. Or is it?

## Step 2: break it

Run the same command again, as somebody will on the first busy day:

```text
$ uv run python naive.py files/monday.csv
done, 4 deliveries in the database
```

**Problem 1: twice the stock.** Now a file with some odd values, `files/odd.csv`:

```text
sku,quantity,unit_cost,delivered
TEA-1001,20,2.35,2026-12-22
CUP-2002,-5,nan,yesterday
POT-3003,1_000,18.50,2026-12-22
```

```text
$ uv run python naive.py files/odd.csv
done, 7 deliveries in the database
```

**Problem 2: no complaint at all.** Minus five cups, delivered "yesterday", at a price of `nan`. Python's `float` accepts `nan`, `inf` and `1e400`, and `int` accepts `1_000` and `٤٠` (40 in Arabic digits). They're useful in source code and dangerous in a price list. And one with a typing mistake, `files/typo.csv`:

```text
sku,quantity,unit_cost,delivered
TEA-1001,30,2.35,2026-12-22
CUP-2002,ten,4.00,2026-12-22
POT-3003,3,18.50,2026-12-22
```

```text
$ uv run python naive.py files/typo.csv
Traceback (most recent call last):
  File "naive.py", line 7, in <module>
    (row["sku"], int(row["quantity"]), float(row["unit_cost"]), row["delivered"]))
                 ~~~^^^^^^^^^^^^^^^^^
ValueError: invalid literal for int() with base 10: 'ten'
```

**Problem 3: a message for programmers.** It doesn't say which file or which line. And what's in the database now?

```text
('TEA-1001', 40, 2.35, '2026-12-21')
('CUP-2002', 12, 4.0, '2026-12-21')
('TEA-1001', 40, 2.35, '2026-12-21')
('CUP-2002', 12, 4.0, '2026-12-21')
('TEA-1001', 20, 2.35, '2026-12-22')
('CUP-2002', -5, None, 'yesterday')
('POT-3003', 1000, 18.5, '2026-12-22')
('TEA-1001', 30, 2.35, '2026-12-22')
```

**Problem 4: half a file.** The first row of `typo.csv` was saved before the crash. Correct the file, run it again, and that row counts twice. **Problem 5** is in the sixth row: `nan` became `None`, because SQLite has no "not a number". A mistake in the input has turned into a different mistake in the database, and nobody will ever connect the two.

> [!NOTE]
> The crash is the *best* of these five results. It was loud, and it happened next to the cause. The silent ones cost more: you find them in January, when the stock count doesn't match.

## Step 3: decide what you accept

Everything that comes from outside is untrusted: files, web requests, settings, answers from other programs. The place where it comes in is the **edge** of your program. The plan is:

1. At the edge, check everything and turn it into a precise type.
2. Inside, use only that type, and don't check again.

This is often called **parse, don't validate**. A function that only answers "is this row OK?" leaves you with the same loose strings as before. A function that returns a `Delivery` leaves you with proof.

```python
MAX_BYTES = 5_000_000
MAX_ROWS = 10_000
HEADER = ["sku", "quantity", "unit_cost", "delivered"]

SKU = re.compile(r"[A-Z]{2,4}-[0-9]{3,6}")
QUANTITY = re.compile(r"[0-9]{1,5}")
COST = re.compile(r"([0-9]{1,6})\.([0-9]{2})")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


@dataclass(frozen=True, slots=True)
class Delivery:
    sku: str
    quantity: int
    cost_pence: int
    delivered: date
```

Two habits are worth copying:

- **Say what's allowed, not what's forbidden.** A list of bad values is never complete. `[0-9]{1,5}` rules out `nan`, `-5`, `1_000`, `٤٠` and everything nobody has thought of yet.
- **Limit every size.** Rows, bytes, digits, characters. Something will send you a five-gigabyte file one day, and probably by accident.

Money is kept in pence as an `int`, for the reason [P5](/tracks/python-projects/p05-expense-tracker) explains.

> [!PITFALL]
> `"40".isdigit()` looks like the obvious check for a number. But `"²".isdigit()` is also `True`, and `int("²")` raises `ValueError`. Python's text methods know every alphabet in the world. When you mean 0 to 9, write `[0-9]`. (`\d` in a regular expression has the same surprise.) And use `fullmatch`: `match` is happy with `40 or so`.

Now one row:

```python
def show(text: str) -> str:
    """Untrusted text, made safe to print: quoted, escaped and short."""
    return ascii(text if len(text) <= 40 else text[:40] + "...")


def parse_row(row: list[str], today: date) -> tuple[Delivery | None, list[str]]:
    """One row to one Delivery, or to every reason why not."""
    if len(row) != len(HEADER):
        return None, [f"expected {len(HEADER)} columns, found {len(row)}"]
    sku, quantity, cost, delivered = (cell.strip() for cell in row)
    problems = []

    if not SKU.fullmatch(sku):
        problems.append(f"sku {show(sku)} should look like AB-1234")

    if not QUANTITY.fullmatch(quantity) or int(quantity) == 0:
        problems.append(f"quantity {show(quantity)} should be a whole number from 1 to 99999")

    pounds = COST.fullmatch(cost)
    if not pounds:
        problems.append(f"unit_cost {show(cost)} should look like 12.50")

    day = None
    if DATE.fullmatch(delivered):
        try:
            day = date.fromisoformat(delivered)
        except ValueError:
            pass                                    # right shape, but no such day
    if day is None:
        problems.append(f"delivered {show(delivered)} should be a date like 2026-12-22")
    elif day > today:
        problems.append(f"delivered {show(delivered)} is in the future")

    if problems or pounds is None or day is None:
        return None, problems
    return Delivery(sku, int(quantity), int(pounds[1]) * 100 + int(pounds[2]), day), []
```

It collects **every** problem in the row instead of stopping at the first. Someone has to correct this file, and being told about one mistake per attempt is maddening.

`show` is for safety. The text comes from a stranger and is about to appear in a terminal and a log file, where invisible control characters can clear the screen or hide a line. `ascii` turns them into visible `\x1b`.

## Step 4: errors with a plan

There are three kinds of trouble, and they need three different answers:

| Trouble | Example | What to do |
|---|---|---|
| The **input** is wrong | `ten` cups | refuse it, say exactly why, carry on with the next file |
| The **world** is in the way | disk full, file missing, database busy | say what happened; trying again later may work |
| The **program** is wrong | a bug | stop, save nothing, keep the full traceback |

The common mistake is one `except Exception: print("error")` for all three. It turns bugs into "bad file", and nobody ever fixes them. So the first kind gets exceptions of its own:

```python
"""What can go wrong for reasons outside this program."""


class StockinError(Exception):
    """Base class: catch this to catch everything stockin refuses on purpose."""


class FileRefused(StockinError):
    """The file can't be imported. `problems` says why, one line each."""

    def __init__(self, problems: list[str]):
        super().__init__(f"{len(problems)} problem{'s' if len(problems) != 1 else ''}, first: {problems[0]}")
        self.problems = problems


class AlreadyImported(StockinError):
    """These exact bytes were imported before."""
```

And the function that reads a whole file makes a **promise** in its docstring:

```python
def parse_deliveries(data: bytes, today: date) -> list[Delivery]:
    """Every delivery in the file. Raises FileRefused, and nothing else, if anything is wrong."""
    if len(data) > MAX_BYTES:
        raise FileRefused([f"the file is over {MAX_BYTES:,} bytes"])
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise FileRefused([f"not UTF-8 text (byte {e.start})"]) from e

    deliveries: list[Delivery] = []
    problems: list[str] = []
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        header = next(reader, [])
        if [name.strip().lower() for name in header] != HEADER:
            raise FileRefused([f"the first line should be {','.join(HEADER)}"])
        for count, row in enumerate((r for r in reader if r), 1):
            if count > MAX_ROWS:
                raise FileRefused([f"more than {MAX_ROWS:,} rows"])
            delivery, wrong = parse_row(row, today)
            if delivery:
                deliveries.append(delivery)
            problems += [f"line {reader.line_num}: {w}" for w in wrong]
    except csv.Error as e:
        problems.append(f"line {reader.line_num}: not valid CSV ({e})")

    if not deliveries and not problems:
        problems.append("the file has no deliveries in it")
    if problems:
        raise FileRefused(problems)
    return deliveries
```

`raise ... from e` keeps the original error attached, so the traceback shows both. `utf-8-sig` accepts the invisible mark that Excel puts at the start of a file. That's a harmless difference, and refusing it would only annoy people. Be strict about **meaning** and relaxed about **form**.

## Step 5: save all of it, once

```python
def save(con: sqlite3.Connection, data: bytes, file_name: str, deliveries: list[Delivery]) -> None:
    """Store a whole file, once. Either every row is saved or none is."""
    digest = hashlib.sha256(data).hexdigest()
    with con:
        new = con.execute("INSERT INTO imports (sha256, file_name) VALUES (?, ?) ON CONFLICT DO NOTHING",
                          (digest, file_name))
        if new.rowcount == 0:
            raise AlreadyImported("the same contents were imported before")
        con.executemany(
            "INSERT INTO deliveries (sha256, sku, quantity, cost_pence, delivered) VALUES (?, ?, ?, ?, ?)",
            [(digest, d.sku, d.quantity, d.cost_pence, d.delivered.isoformat()) for d in deliveries])
```

**All or nothing.** `with con:` commits at the end, or undoes everything if an exception leaves the block. Problem 4 is gone.

**Twice is harmless.** The file's SHA-256 is the primary key of the `imports` table. The same bytes a second time, even under another name, hit that key and nothing is added. An operation you can repeat without changing the result is called **idempotent**. It's the most useful property a job can have, because the answer to "did it finish before the power went?" becomes "just run it again".

> [!PITFALL]
> It's tempting to ask first: `SELECT` to see if the hash is there, and then `INSERT`. Two copies of the program can both ask, both hear "no", and both insert. Let the database decide, in one step, with a key.

The tables check too:

```sql
CREATE TABLE IF NOT EXISTS deliveries (
    id         INTEGER PRIMARY KEY,
    sha256     TEXT NOT NULL REFERENCES imports,
    sku        TEXT NOT NULL,
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    cost_pence INTEGER NOT NULL CHECK (cost_pence >= 0),
    delivered  TEXT NOT NULL CHECK (delivered IS date(delivered))
) STRICT;
```

That looks like double work. But the parser protects against bad files, while the table protects against bad **code**: a later script, a colleague with a SQL prompt, or you in a year's time.

## Step 6: never leave half a file

`--levels` writes the stock levels to a CSV that the web shop reads. With `open(path, "w")` the old contents are gone at once. If the disk is full, the shop reads an empty file and shows everything as sold out.

```python
def write_atomic(path: Path, text: str) -> None:
    """Replace a file in one step: readers see the old version or the new one, never half."""
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with open(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())                    # on the disk before the rename
        os.replace(temp, path)
    except BaseException:
        os.unlink(temp)
        raise
```

Write everything to a temporary file **in the same folder**, make sure it's on the disk, then swap the names. `os.replace` is one step to everybody else: they see the old file or the new one. If anything fails first, the old one is untouched.

> [!PITFALL]
> `tempfile.mkstemp` makes a file that only you can read. That's a good default for secrets, but here the shop runs as another user. If others must read the file, add `os.chmod(temp, 0o644)` before the swap.

## Step 7: one place that decides

Most functions in this program catch nothing. They let errors rise to the one function that knows what to do about them:

```python
def import_one(con, path: Path, today: date) -> int:
    """Import one file and return an exit code. A problem with this file never stops the next one."""
    name = show(path.name)
    try:
        with open(path, "rb") as f:
            data = f.read(MAX_BYTES + 1)            # never more than we would accept
        deliveries = parse_deliveries(data, today)
        save(con, data, path.name, deliveries)
    except AlreadyImported:
        log.warning("skipped file=%s reason=already-imported", name)
        return OK
    except FileRefused as e:
        for problem in e.problems[:MAX_SHOWN]:
            log.error("refused file=%s %s", name, problem)
        if len(e.problems) > MAX_SHOWN:
            log.error("refused file=%s and %d more problems", name, len(e.problems) - MAX_SHOWN)
        return REFUSED
    except OSError as e:
        log.error("refused file=%s could not read it: %s", name, e.strerror)
        return REFUSED
    except Exception:
        log.exception("bug file=%s nothing from it was saved", name)
        return BROKEN
    log.info("imported file=%s deliveries=%d items=%d", name, len(deliveries), sum(d.quantity for d in deliveries))
    return OK
```

Read the `except` lines as the table from step 4. The last one catches everything, which is right **here and only here**: at the outer edge, with the traceback kept by `log.exception`, and with an exit code of its own.

About the rest:

- **`f.read(MAX_BYTES + 1)`** is the size limit. Asking for the file's size first doesn't work for everything: `/dev/zero` says it's 0 bytes and never ends.
- **The exit code** is for the script that runs this one: 0 is fine, 1 means someone must look at a file, 3 means someone must look at the program.
- **Each log line** says what happened, to which file, and with what numbers. `deliveries=2 items=52` can be searched and counted later. "Import successful!" can't.
- **Names are escaped** because file names come from strangers as well. On Linux a file name may contain a line break, and an unescaped one could write a perfect fake line into your log.
- **No customer data, passwords or keys** go into a log. More people read logs than databases.

## Step 8: tests that think of things you didn't

The ordinary tests are in the solution: one for each bad value, one for each harmless difference. They have a weakness, though. You wrote them, so they only cover what you thought of.

A **property-based test** states a rule and lets the computer look for a case that breaks it. [Hypothesis](https://hypothesis.readthedocs.io/) tries a hundred inputs per test. Here are two good rules for almost any parser.

**What you write is what you read:**

```python
@given(st.lists(deliveries, min_size=1))
def test_what_we_write_is_what_we_read(items):
    assert parse_deliveries(to_csv(items).encode(), TODAY) == items
```

**The promise holds for anything at all:**

```python
def check(data: bytes) -> None:
    """The promise in the docstring: valid deliveries, or FileRefused, and nothing else."""
    try:
        result = parse_deliveries(data, TODAY)
    except FileRefused as e:
        assert e.problems
    else:
        assert all(0 < d.quantity < 100_000 and d.cost_pence >= 0 and d.delivered <= TODAY for d in result)
```

```python
cells = st.text() | st.sampled_from(["TEA-1001", "40", "2.35", "2026-12-21", "nan", '"', "\r", "\0"])


@given(st.lists(st.lists(cells, max_size=5)))
def test_almost_a_file(rows):
    check((HEAD + "\n".join(",".join(row) for row in rows)).encode())
```

This is **fuzzing** in its simplest form: throw rubbish at it and see what falls over. Pure random bytes rarely get past the first line, so the second test builds something that's *almost* a file. The nearer the rubbish is to the real thing, the deeper it gets.

Does it find anything? Take the `except csv.Error` out of `parse_deliveries` and run it:

```text
E   _csv.Error: unexpected end of data
E   Failing test case: test_almost_a_file(
E       rows=[['"']],
E   )
```

It found that a single quotation mark breaks the promise. Hypothesis first stumbled over some longer mess and then **shrank** it to the smallest input that still fails. It also remembers the case, and tries it first next time.

> [!NOTE]
> It isn't magic. When we put the `isdigit` mistake from step 3 back in, all the tests above still passed: `²` is one of more than a hundred thousand characters, and a hundred tries didn't hit it. Aim the test and it's found at once: `st.text(st.characters(categories=["Nd", "No"]))` makes only digits and number signs. Random tests add to the examples you choose yourself. They don't replace them.

## Step 9: test the bad days

The code for a full disk runs once a year, when it matters most, and it's usually the code nobody has ever run. So cause the failure yourself:

```python
def test_a_failed_write_leaves_the_old_file(tmp_path, monkeypatch):
    target = tmp_path / "levels.csv"
    target.write_text("old")

    def no_space(fd):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(os, "fsync", no_space)
    with pytest.raises(OSError):
        store.write_atomic(target, "new")
    assert target.read_text() == "old" and list(tmp_path.iterdir()) == [target]


def test_a_failure_half_way_saves_nothing(con):
    impossible = Delivery("TEA-1001", -1, 235, date(2026, 12, 21))     # the table refuses it
    with pytest.raises(sqlite3.IntegrityError):
        store.save(con, b"file", "a.csv", [TEA, impossible])
    assert store.levels(con) == []
    store.save(con, b"file", "a.csv", [TEA])                            # so it can be tried again
```

`monkeypatch` swaps `os.fsync` for a function that fails the way a full disk does, and puts the real one back afterwards. The second test skips the parser and hands the database a delivery that can't exist. Its last lines matter as much as the first: after a failure, you can **try again**.

## Practice

**1.** For each of these, is it the input, the world or the program? What should happen? (a) the file is empty, (b) `KeyError: 'sku'` inside `levels`, (c) `database is locked`, (d) a delivery date in 2062.

:::answer
(a) Input: refuse it. An empty file is more likely a failed upload than a day without deliveries. (b) Program: nothing a supplier sends should cause that, so keep the traceback and exit with 3. (c) World: `timeout=10` already waits ten seconds, and after that it's worth running again. In this version it ends up in the "bug" branch, which practice 3 improves. (d) Input: somebody typed 2062 for 2026. The "in the future" check catches it.
:::

**2.** A supplier sends the same delivery again, but this time saved by another program, so the line endings are different. What happens? Is that right?

:::answer
The bytes are different, so the hash is different, and the delivery counts twice. The hash only protects against the same **file**. To protect against the same **delivery**, each one needs an identity of its own, such as a delivery note number with a `UNIQUE` constraint. No amount of clever code can guess whether two equal rows are a repeat or two real deliveries. That has to come from the data.
:::

**3.** Give "the database is locked" its own answer: log it as an error without a traceback and return exit code 4, "try again later".

:::hint
`sqlite3.OperationalError` covers a locked database and also a missing table, which is a bug. Look at `e.sqlite_errorcode` and compare it with `sqlite3.SQLITE_BUSY`.
:::

:::solution
```python
    except sqlite3.OperationalError as e:
        if e.sqlite_errorcode != sqlite3.SQLITE_BUSY:
            log.exception("bug file=%s nothing from it was saved", name)
            return BROKEN
        log.error("postponed file=%s the database is busy, try again later", name)
        return BUSY
```

Put it above `except Exception`, add `BUSY = 4` and `import sqlite3`. Test it by opening a second connection, running `BEGIN IMMEDIATE` on it, and connecting with a short timeout.
:::

## Project solution

:::solution pyproject.toml
```toml
[project]
name = "stockin"
version = "0.1.0"
description = "Import delivery files into a stock database, safely"
requires-python = ">=3.12"
dependencies = []

[project.scripts]
stockin = "stockin.cli:main"

[dependency-groups]
dev = ["hypothesis", "pytest", "pytest-cov"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```
:::

:::solution stockin/errors.py and stockin/parse.py
```python
"""What can go wrong for reasons outside this program."""


class StockinError(Exception):
    """Base class: catch this to catch everything stockin refuses on purpose."""


class FileRefused(StockinError):
    """The file can't be imported. `problems` says why, one line each."""

    def __init__(self, problems: list[str]):
        super().__init__(f"{len(problems)} problem{'s' if len(problems) != 1 else ''}, first: {problems[0]}")
        self.problems = problems


class AlreadyImported(StockinError):
    """These exact bytes were imported before."""
```

```python
"""Turn the bytes of a delivery file into Delivery objects, or refuse the whole file."""
import csv
import io
import re
from dataclasses import dataclass
from datetime import date

from .errors import FileRefused

MAX_BYTES = 5_000_000
MAX_ROWS = 10_000
HEADER = ["sku", "quantity", "unit_cost", "delivered"]

SKU = re.compile(r"[A-Z]{2,4}-[0-9]{3,6}")
QUANTITY = re.compile(r"[0-9]{1,5}")
COST = re.compile(r"([0-9]{1,6})\.([0-9]{2})")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


@dataclass(frozen=True, slots=True)
class Delivery:
    sku: str
    quantity: int
    cost_pence: int
    delivered: date


def show(text: str) -> str:
    """Untrusted text, made safe to print: quoted, escaped and short."""
    return ascii(text if len(text) <= 40 else text[:40] + "...")


def parse_row(row: list[str], today: date) -> tuple[Delivery | None, list[str]]:
    """One row to one Delivery, or to every reason why not."""
    if len(row) != len(HEADER):
        return None, [f"expected {len(HEADER)} columns, found {len(row)}"]
    sku, quantity, cost, delivered = (cell.strip() for cell in row)
    problems = []

    if not SKU.fullmatch(sku):
        problems.append(f"sku {show(sku)} should look like AB-1234")

    if not QUANTITY.fullmatch(quantity) or int(quantity) == 0:
        problems.append(f"quantity {show(quantity)} should be a whole number from 1 to 99999")

    pounds = COST.fullmatch(cost)
    if not pounds:
        problems.append(f"unit_cost {show(cost)} should look like 12.50")

    day = None
    if DATE.fullmatch(delivered):
        try:
            day = date.fromisoformat(delivered)
        except ValueError:
            pass                                    # right shape, but no such day
    if day is None:
        problems.append(f"delivered {show(delivered)} should be a date like 2026-12-22")
    elif day > today:
        problems.append(f"delivered {show(delivered)} is in the future")

    if problems or pounds is None or day is None:
        return None, problems
    return Delivery(sku, int(quantity), int(pounds[1]) * 100 + int(pounds[2]), day), []


def parse_deliveries(data: bytes, today: date) -> list[Delivery]:
    """Every delivery in the file. Raises FileRefused, and nothing else, if anything is wrong."""
    if len(data) > MAX_BYTES:
        raise FileRefused([f"the file is over {MAX_BYTES:,} bytes"])
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise FileRefused([f"not UTF-8 text (byte {e.start})"]) from e

    deliveries: list[Delivery] = []
    problems: list[str] = []
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        header = next(reader, [])
        if [name.strip().lower() for name in header] != HEADER:
            raise FileRefused([f"the first line should be {','.join(HEADER)}"])
        for count, row in enumerate((r for r in reader if r), 1):
            if count > MAX_ROWS:
                raise FileRefused([f"more than {MAX_ROWS:,} rows"])
            delivery, wrong = parse_row(row, today)
            if delivery:
                deliveries.append(delivery)
            problems += [f"line {reader.line_num}: {w}" for w in wrong]
    except csv.Error as e:
        problems.append(f"line {reader.line_num}: not valid CSV ({e})")

    if not deliveries and not problems:
        problems.append("the file has no deliveries in it")
    if problems:
        raise FileRefused(problems)
    return deliveries
```
:::

:::solution stockin/store.py
```python
"""The stock database, and files written so that they are never half there."""
import hashlib
import os
import sqlite3
import tempfile
from pathlib import Path

from .errors import AlreadyImported
from .parse import Delivery

SCHEMA = """
CREATE TABLE IF NOT EXISTS imports (
    sha256    TEXT PRIMARY KEY,
    file_name TEXT NOT NULL,
    imported  TEXT NOT NULL DEFAULT (datetime('now'))
) STRICT;
CREATE TABLE IF NOT EXISTS deliveries (
    id         INTEGER PRIMARY KEY,
    sha256     TEXT NOT NULL REFERENCES imports,
    sku        TEXT NOT NULL,
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    cost_pence INTEGER NOT NULL CHECK (cost_pence >= 0),
    delivered  TEXT NOT NULL CHECK (delivered IS date(delivered))
) STRICT;
"""


def connect(path: str | Path) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=10)         # wait up to 10 s if another program is writing
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def save(con: sqlite3.Connection, data: bytes, file_name: str, deliveries: list[Delivery]) -> None:
    """Store a whole file, once. Either every row is saved or none is."""
    digest = hashlib.sha256(data).hexdigest()
    with con:
        new = con.execute("INSERT INTO imports (sha256, file_name) VALUES (?, ?) ON CONFLICT DO NOTHING",
                          (digest, file_name))
        if new.rowcount == 0:
            raise AlreadyImported("the same contents were imported before")
        con.executemany(
            "INSERT INTO deliveries (sha256, sku, quantity, cost_pence, delivered) VALUES (?, ?, ?, ?, ?)",
            [(digest, d.sku, d.quantity, d.cost_pence, d.delivered.isoformat()) for d in deliveries])


def levels(con: sqlite3.Connection) -> list[tuple[str, int]]:
    return con.execute("SELECT sku, sum(quantity) FROM deliveries GROUP BY sku ORDER BY sku").fetchall()


def write_atomic(path: Path, text: str) -> None:
    """Replace a file in one step: readers see the old version or the new one, never half."""
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with open(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())                    # on the disk before the rename
        os.replace(temp, path)
    except BaseException:
        os.unlink(temp)
        raise
```
:::

:::solution stockin/cli.py
```python
"""stockin DB FILE... : import delivery files."""
import argparse
import logging
import sys
from contextlib import closing
from datetime import date
from pathlib import Path

from .errors import AlreadyImported, FileRefused
from .parse import MAX_BYTES, parse_deliveries, show
from .store import connect, levels, save, write_atomic

OK, REFUSED, BROKEN = 0, 1, 3                       # argparse itself uses 2
MAX_SHOWN = 10
log = logging.getLogger("stockin")


def import_one(con, path: Path, today: date) -> int:
    """Import one file and return an exit code. A problem with this file never stops the next one."""
    name = show(path.name)
    try:
        with open(path, "rb") as f:
            data = f.read(MAX_BYTES + 1)            # never more than we would accept
        deliveries = parse_deliveries(data, today)
        save(con, data, path.name, deliveries)
    except AlreadyImported:
        log.warning("skipped file=%s reason=already-imported", name)
        return OK
    except FileRefused as e:
        for problem in e.problems[:MAX_SHOWN]:
            log.error("refused file=%s %s", name, problem)
        if len(e.problems) > MAX_SHOWN:
            log.error("refused file=%s and %d more problems", name, len(e.problems) - MAX_SHOWN)
        return REFUSED
    except OSError as e:
        log.error("refused file=%s could not read it: %s", name, e.strerror)
        return REFUSED
    except Exception:
        log.exception("bug file=%s nothing from it was saved", name)
        return BROKEN
    log.info("imported file=%s deliveries=%d items=%d", name, len(deliveries), sum(d.quantity for d in deliveries))
    return OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="stockin", description="Import delivery files into a stock database.")
    parser.add_argument("database", type=Path)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--levels", type=Path, metavar="CSV", help="write the new stock levels to this file")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", stream=sys.stderr)

    with closing(connect(args.database)) as con:
        code = max(import_one(con, path, date.today()) for path in args.files)
        if args.levels:
            write_atomic(args.levels, "sku,quantity\n" + "".join(f"{s},{q}\n" for s, q in levels(con)))
    return code


if __name__ == "__main__":
    sys.exit(main())
```

`stockin/__init__.py` holds one docstring, and `stockin/__main__.py` makes `python -m stockin` work:

```python
import sys

from .cli import main

sys.exit(main())
```
:::

:::solution The tests
`tests/test_parse.py`:

```python
from datetime import date

import pytest

from stockin.errors import FileRefused
from stockin.parse import MAX_BYTES, Delivery, parse_deliveries

TODAY = date(2026, 12, 22)
HEAD = "sku,quantity,unit_cost,delivered\n"
GOOD = "TEA-1001,40,2.35,2026-12-21\n"


def parse(text: str) -> list[Delivery]:
    return parse_deliveries(text.encode(), TODAY)


def problems(data: str | bytes) -> list[str]:
    with pytest.raises(FileRefused) as caught:
        parse_deliveries(data if isinstance(data, bytes) else data.encode(), TODAY)
    return caught.value.problems


def test_a_good_file():
    assert parse(HEAD + GOOD) == [Delivery("TEA-1001", 40, 235, date(2026, 12, 21))]


@pytest.mark.parametrize("text", [
    "\ufeff" + HEAD + GOOD,                         # Excel's byte order mark
    (HEAD + GOOD).replace("\n", "\r\n"),            # Windows line endings
    HEAD + "\n" + GOOD + "\n\n",                    # blank lines
    HEAD + '"TEA-1001", 40 ,2.35,2026-12-21',       # quotes, spaces, no newline at the end
])
def test_harmless_differences_are_accepted(text):
    assert parse(text) == [Delivery("TEA-1001", 40, 235, date(2026, 12, 21))]


@pytest.mark.parametrize("row, word", [
    ("tea-1001,40,2.35,2026-12-21", "sku"),
    ("TEA-1001,0,2.35,2026-12-21", "quantity"),
    ("TEA-1001,-40,2.35,2026-12-21", "quantity"),
    ("TEA-1001,1_000,2.35,2026-12-21", "quantity"),
    ("TEA-1001,\u0664\u0660,2.35,2026-12-21", "quantity"),
    ("TEA-1001,40,nan,2026-12-21", "unit_cost"),
    ("TEA-1001,40,1e3,2026-12-21", "unit_cost"),
    ("TEA-1001,40,2.355,2026-12-21", "unit_cost"),
    ("TEA-1001,40,2.35,21/12/2026", "delivered"),
    ("TEA-1001,40,2.35,2026-02-30", "delivered"),
    ("TEA-1001,40,2.35,2026-12-23", "future"),
    ("TEA-1001,40,2.35", "columns"),
])
def test_bad_values_are_named(row, word):
    [problem] = problems(HEAD + GOOD + row + "\n")
    assert problem.startswith("line 3: ") and word in problem


def test_every_problem_is_reported_at_once():
    found = problems(HEAD + "x,x,x,x\n" + GOOD + "TEA-1001,none,2.35,2026-12-21\n")
    assert len(found) == 5 and found[-1].startswith("line 4: quantity")


@pytest.mark.parametrize("data, word", [
    (b"", "first line"),
    (HEAD.encode(), "no deliveries"),
    (b"quantity,sku\n", "first line"),
    (b"\xff\xfe\x00", "UTF-8"),
    (b"PK\x03\x04 an Excel file with the wrong name", "first line"),
    (HEAD.encode() + b'"TEA-1001', "not valid CSV"),
    (b"x" * (MAX_BYTES + 1), "bytes"),
    ((HEAD + GOOD * 10_001).encode(), "10,000 rows"),
])
def test_whole_files_are_refused(data, word):
    assert word in problems(data)[0]


def test_text_from_the_file_is_escaped_and_short():
    [problem] = problems(HEAD + "\x1b[2J" + "A" * 500 + ",40,2.35,2026-12-21\n")
    assert "\x1b" not in problem and len(problem) < 120
```

`tests/test_properties.py`:

```python
from datetime import date

from hypothesis import example, given
from hypothesis import strategies as st

from stockin.errors import FileRefused
from stockin.parse import HEADER, Delivery, parse_deliveries

TODAY = date(2026, 12, 22)
HEAD = ",".join(HEADER) + "\n"

deliveries = st.builds(
    Delivery,
    sku=st.from_regex(r"[A-Z]{2,4}-[0-9]{3,6}", fullmatch=True),
    quantity=st.integers(1, 99_999),
    cost_pence=st.integers(0, 99_999_999),
    delivered=st.dates(date(2000, 1, 1), TODAY),
)


def to_csv(items: list[Delivery]) -> str:
    return HEAD + "".join(
        f"{d.sku},{d.quantity},{d.cost_pence // 100}.{d.cost_pence % 100:02d},{d.delivered}\n" for d in items)


@given(st.lists(deliveries, min_size=1))
def test_what_we_write_is_what_we_read(items):
    assert parse_deliveries(to_csv(items).encode(), TODAY) == items


def check(data: bytes) -> None:
    """The promise in the docstring: valid deliveries, or FileRefused, and nothing else."""
    try:
        result = parse_deliveries(data, TODAY)
    except FileRefused as e:
        assert e.problems
    else:
        assert all(0 < d.quantity < 100_000 and d.cost_pence >= 0 and d.delivered <= TODAY for d in result)


@given(st.binary())
@example(b"")
def test_any_bytes(data):
    check(data)


cells = st.text() | st.sampled_from(["TEA-1001", "40", "2.35", "2026-12-21", "nan", '"', "\r", "\0"])


@given(st.lists(st.lists(cells, max_size=5)))
def test_almost_a_file(rows):
    check((HEAD + "\n".join(",".join(row) for row in rows)).encode())
```

`tests/test_store_cli.py`:

```python
import logging
import os
import sqlite3
from datetime import date

import pytest

from stockin import cli, store
from stockin.errors import AlreadyImported
from stockin.parse import Delivery

HEAD = "sku,quantity,unit_cost,delivered\n"
GOOD = HEAD + "TEA-1001,40,2.35,2026-12-21\nCUP-2002,12,4.00,2026-12-21\n"
TEA = Delivery("TEA-1001", 40, 235, date(2026, 12, 21))


@pytest.fixture
def con(tmp_path):
    con = store.connect(tmp_path / "stock.db")
    yield con
    con.close()


def test_the_same_file_counts_once(con):
    store.save(con, b"file", "a.csv", [TEA])
    with pytest.raises(AlreadyImported):
        store.save(con, b"file", "renamed.csv", [TEA])
    assert store.levels(con) == [("TEA-1001", 40)]


def test_a_failure_half_way_saves_nothing(con):
    impossible = Delivery("TEA-1001", -1, 235, date(2026, 12, 21))     # the table refuses it
    with pytest.raises(sqlite3.IntegrityError):
        store.save(con, b"file", "a.csv", [TEA, impossible])
    assert store.levels(con) == []
    store.save(con, b"file", "a.csv", [TEA])                            # so it can be tried again


def test_a_failed_write_leaves_the_old_file(tmp_path, monkeypatch):
    target = tmp_path / "levels.csv"
    target.write_text("old")

    def no_space(fd):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(os, "fsync", no_space)
    with pytest.raises(OSError):
        store.write_atomic(target, "new")
    assert target.read_text() == "old" and list(tmp_path.iterdir()) == [target]


def test_one_bad_file_does_not_stop_the_others(tmp_path, caplog):
    (tmp_path / "bad.csv").write_text("nonsense")
    (tmp_path / "good.csv").write_text(GOOD)
    files = [str(tmp_path / n) for n in ("missing.csv", "bad.csv", "good.csv")]
    with caplog.at_level(logging.INFO):
        code = cli.main([str(tmp_path / "s.db"), *files, "--levels", str(tmp_path / "levels.csv")])
    assert code == cli.REFUSED
    assert (tmp_path / "levels.csv").read_text() == "sku,quantity\nCUP-2002,12\nTEA-1001,40\n"
    assert "missing.csv" in caplog.text and "deliveries=2 items=52" in caplog.text


def test_a_bug_is_reported_as_a_bug(tmp_path, monkeypatch, caplog):
    (tmp_path / "good.csv").write_text(GOOD)
    monkeypatch.setattr(cli, "save", lambda *a: 1 / 0)
    assert cli.main([str(tmp_path / "s.db"), str(tmp_path / "good.csv")]) == cli.BROKEN
    assert "ZeroDivisionError" in caplog.text


def test_a_file_name_cannot_fake_a_log_line(tmp_path, caplog):
    evil = tmp_path / "a\n2026-12-22 INFO imported file='b.csv'"
    evil.write_text("nonsense")
    cli.main([str(tmp_path / "s.db"), str(evil)])
    assert all("\n" not in r.getMessage() for r in caplog.records)
```

```bash
uv run pytest
```

```text
....................................                                     [100%]
36 passed in 2.79s
```
:::

`uv init --package` puts the code in `src/stockin`, and the files above work there unchanged. Run it with `uv run stockin stock.db files/*.csv --levels levels.csv`.

> [!CHALLENGE]
> Take a program you wrote earlier in this track and do step 2 to it. Give it an empty file, a file twice, a name with a line break, a full disk (`monkeypatch` helps). Write down what happens each time **before** you fix anything. Then add one property test. [P5's bank import](/tracks/python-projects/p05-expense-tracker) is a good victim.

## Quick reference

| Need | Use |
|---|---|
| Only 0 to 9 | `re.compile(r"[0-9]{1,5}").fullmatch(text)` |
| Untrusted text in a message | `ascii(text[:40])` |
| Keep the cause of an error | `raise MyError(...) from e` |
| All or nothing in SQLite | `with con:` |
| Import once | a hash as `PRIMARY KEY`, `ON CONFLICT DO NOTHING`, check `rowcount` |
| Replace a file safely | temporary file in the same folder, `os.fsync`, `os.replace` |
| Log with the traceback | `log.exception("...")` inside `except` |
| Test a rule, not an example | `@given(strategy)` |
| Always try this one too | `@example(value)` |
| Make something fail in a test | `monkeypatch.setattr(os, "fsync", broken)` |

## Self-check

**Q1.** Why does `parse_row` return a `Delivery` instead of `True`?

:::answer
With `True`, the rest of the program still works with strings, and has to trust that somebody checked them. A `Delivery` only comes out of the parser when everything was right, so having one is the proof.
:::

**Q2.** When is `except Exception` right?

:::answer
At the outer edge of a program, where one piece of work ends and the next begins, and only if it keeps the traceback and reports a failure. Deeper inside, it hides bugs and lets the program carry on with data that may be wrong.
:::

**Q3.** The program is killed in the middle of an import. What do you have to clean up?

:::answer
Nothing. The transaction was never committed, so SQLite undoes it the next time the database is opened. Run the same command again: finished files are skipped and the rest are imported.
:::

**Q4.** Your property tests pass. Does that mean the parser is correct?

:::answer
No. It means a few hundred random inputs didn't break the rules you wrote down. A rule you forgot isn't tested, and rare cases can be missed, as `²` was. Keep the examples you know about, and add each new bug you find as one more.
:::
