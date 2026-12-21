---
title: "S5: Migrations and a data layer"
group: "Part 3: SQL in applications"
summary: Grow the library schema with numbered migration files and a small runner, then put a Python data layer in front of it with parameters, transactions and tests.
---
## What you'll build

Until now you've rebuilt the library from one big script whenever something changed. A real database can't be thrown away: it holds loans that happened yesterday. In this module the library becomes **libdesk**, a small program for the front desk, and its schema grows through **migrations**: numbered files that each make one change, applied once, in order, and recorded.

```text
$ python3 migrate.py library.db
applied 0001_catalogue.sql
applied 0002_members_and_loans.sql
applied 0003_starting_data.sql
applied 0004_renewals.sql
applied 0005_member_email_nocase.sql
applied 0006_loans_indexes.sql
6 migration(s) applied

$ python3 -m libdesk --today 2026-03-15 lend SF-STE-01 leo@example.org
libdesk: Leo Park has an overdue book; return it first
$ python3 -m libdesk --today 2026-03-15 return SF-STE-01 leo@example.org
returned SF-STE-01, 12 days late
```

In front of the database sits a **data layer**: one Python module that opens connections, sends every value as a parameter, wraps each change in a transaction, and is covered by tests that build a fresh database from the same migrations.

## What you'll learn

- Why a schema needs **migrations**, and how to number and record them
- A migration runner that applies each file **in a transaction** and refuses files that were edited after they ran
- What SQLite's `ALTER TABLE` can do, and the **table rebuild** recipe for what it can't
- `PRAGMA foreign_key_check` to prove a change left no broken references
- A **data layer**: connection settings, `BEGIN IMMEDIATE`, `?` parameters, and errors a person can read
- Testing database code against a **fresh database per test**

You need SQLite 3.37 or newer and **Python 3.12 or newer** (`python3 --version`). Every file in this module is complete and commented, so you can follow it even if Python is new to you. Everything here uses only Python's standard library.

> [!NOTE]
> This module uses SQLite. The next one, [S6](/tracks/sql-foundations/s06-postgresql-for-apps), moves the library to PostgreSQL, where the same ideas apply with a few differences that this page points out as it goes.

## Step 1: why a script isn't enough

Run the S1 catalogue script twice against the same file and see what happens:

```text
$ sqlite3 library.db < 0001_catalogue.sql
$ sqlite3 library.db < 0001_catalogue.sql
Parse error near line 3: table authors already exists
  CREATE TABLE authors (     id    INTEGER PRIMARY KEY,     name  TEXT NOT NULL
               ^--- error here
Parse error near line 9: table books already exists
  CREATE TABLE books (     id         INTEGER PRIMARY KEY,     title      TEXT N
               ^--- error here
```

A schema script describes the database **from nothing**. Once the library has real loans in it, you can't start from nothing again, so every later change has to be a separate step that turns *yesterday's* database into *today's*. Those steps are migrations, and they need three things:

1. **An order.** `0004` assumes `0003` ran. Numbers in the file names make the order obvious.
2. **A record.** The database itself remembers which steps it has had, in a table, so a second run skips them.
3. **All or nothing.** A step that fails halfway must leave the database exactly as it was, or the record and the schema disagree.

> [!TIP]
> Never edit a migration after it has run anywhere that matters (a teammate's machine, a server). The database already has that step; changing the file changes nothing there but makes your copy different from theirs. Write a new migration instead. The runner in Step 3 enforces this.

## Step 2: the migration files

Make a folder for the project and split the S1 and S2 scripts into the first three migrations:

```text
libdesk/
├── migrations/
│   ├── 0001_catalogue.sql           authors and books (CREATE TABLE only)
│   ├── 0002_members_and_loans.sql   members and loans
│   └── 0003_starting_data.sql       the rows from S1 and S2
└── migrate.py                       the runner (Step 3)
```

Each file starts with a comment that says what it does. Schema and data are separate steps, so you can tell from the list which files only add rows:

```sql
-- 0002: members and loans (S2)

CREATE TABLE members (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL,
    email   TEXT NOT NULL UNIQUE,
    joined  TEXT NOT NULL                  -- 'YYYY-MM-DD'
) STRICT;

CREATE TABLE loans (
    id           INTEGER PRIMARY KEY,
    book_id      INTEGER NOT NULL REFERENCES books(id),
    member_id    INTEGER NOT NULL REFERENCES members(id),
    loaned_on    TEXT NOT NULL,
    due_on       TEXT NOT NULL,
    returned_on  TEXT,                     -- NULL while the book is out
    CHECK (due_on > loaned_on),
    CHECK (returned_on IS NULL OR returned_on >= loaned_on)
) STRICT;
```

The file names follow one pattern: four digits, an underscore, and a short name in lowercase. Four digits sort correctly as text up to 9999 migrations, which is more than any project needs.

> [!NOTE]
> Some teams name migrations with a timestamp (`20260315_0912_renewals.sql`) so two people working at once never pick the same number. Numbers are easier to read; timestamps avoid clashes. The runner only needs the names to sort in the right order.

## Step 3: the runner

The runner is about a hundred lines of Python. Here is what it does, in order:

1. Create `schema_migrations` if it doesn't exist. Each row is one applied migration: its number, its name, a **checksum** of the file (SHA-256 of its bytes) and when it ran.
2. Read the folder, check every name matches `NNNN_name.sql`, and refuse duplicate numbers.
3. Compare with `schema_migrations`. An applied migration whose file is **missing** or whose checksum **changed** is an error.
4. For each pending file, in order: begin a transaction, run the file, check foreign keys, insert its row into `schema_migrations`, commit. If anything fails, roll back and stop.

The heart of it is `apply`:

```python
def apply(conn, version, name, path):
    """Run one migration file and record it, all in one transaction."""
    sql = path.read_text(encoding="utf-8")
    # Foreign keys must be off for a table rebuild, and the pragma does nothing inside
    # a transaction, so set it first. foreign_key_check below catches anything broken.
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.executescript(sql)
        broken = conn.execute("PRAGMA foreign_key_check").fetchall()
        if broken:
            raise MigrationError(f"{path.name} leaves {len(broken)} rows with a broken foreign key")
        conn.execute("INSERT INTO schema_migrations VALUES (?, ?, ?, ?)",
                     (version, name, checksum(path), datetime.now(timezone.utc).isoformat(timespec="seconds")))
        conn.execute("COMMIT")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON")
```

Three details matter:

- **The record is inside the same transaction as the change.** If the migration commits, so does its row in `schema_migrations`; if it rolls back, so does the row. The two can never disagree.
- **`sqlite3.connect(path, autocommit=True)`.** Python's `sqlite3` module normally opens transactions for you behind the scenes, and `executescript` would commit them early. With `autocommit=True` (Python 3.12+) it does neither: SQLite runs each statement as written, and the runner's own `BEGIN` and `COMMIT` are the only transaction.
- **SQLite can roll back schema changes.** `CREATE TABLE`, `ALTER TABLE` and `DROP TABLE` are part of the transaction, so a failed migration leaves no half-made table behind. PostgreSQL works the same way. (MySQL doesn't: there, most schema changes commit on their own, which is why its migration tools are more careful.)

Run it with only the first three files in the folder:

```text
$ python3 migrate.py library.db
applied 0001_catalogue.sql
applied 0002_members_and_loans.sql
applied 0003_starting_data.sql
3 migration(s) applied
$ python3 migrate.py library.db
database is up to date
```

The second run does nothing, because every file is already recorded. Add the next three files from Steps 4 to 6 and `--status` shows what's waiting:

```text
$ python3 migrate.py library.db --status
applied  0001_catalogue.sql
applied  0002_members_and_loans.sql
applied  0003_starting_data.sql
pending  0004_renewals.sql
pending  0005_member_email_nocase.sql
pending  0006_loans_indexes.sql
```

And after a full run the history is in the database itself:

```text
$ sqlite3 -box library.db "SELECT version, name, applied_at FROM schema_migrations"
┌─────────┬─────────────────────┬───────────────────────────┐
│ version │        name         │        applied_at         │
├─────────┼─────────────────────┼───────────────────────────┤
│ 1       │ catalogue           │ 2026-12-21T09:07:48+00:00 │
│ 2       │ members_and_loans   │ 2026-12-21T09:07:48+00:00 │
│ 3       │ starting_data       │ 2026-12-21T09:07:48+00:00 │
│ 4       │ renewals            │ 2026-12-21T09:07:48+00:00 │
│ 5       │ member_email_nocase │ 2026-12-21T09:07:48+00:00 │
│ 6       │ loans_indexes       │ 2026-12-21T09:07:48+00:00 │
└─────────┴─────────────────────┴───────────────────────────┘
```

(Your times will be different.) The whole runner is in the project solution at the end of the page.

## Step 4: adding a column

The desk wants loans to be renewable, at most twice. That's a new column with a default, which SQLite's `ALTER TABLE` handles directly:

```sql
-- 0004: a loan can be renewed up to twice
-- ADD COLUMN can add a column with a constant default and a CHECK, so no rebuild is needed.

ALTER TABLE loans ADD COLUMN renewals INTEGER NOT NULL DEFAULT 0 CHECK (renewals BETWEEN 0 AND 2);
```

Existing loans get `renewals = 0` from the default; the `CHECK` applies to every row from now on.

`ALTER TABLE ... ADD COLUMN` is cheap in SQLite: it only rewrites the table's definition, not its rows. That speed comes with limits. On a table that already has rows, these all fail:

```text
sqlite> ALTER TABLE m ADD COLUMN joined TEXT NOT NULL;
Error: stepping, Cannot add a NOT NULL column with default value NULL
sqlite> ALTER TABLE m ADD COLUMN added TEXT NOT NULL DEFAULT CURRENT_DATE;
Error: stepping, Cannot add a column with non-constant default
sqlite> ALTER TABLE m ADD COLUMN phone TEXT UNIQUE;
Error: in prepare, Cannot add a UNIQUE column
```

What SQLite's `ALTER TABLE` can do is short:

| Change | SQLite |
|---|---|
| add a column (nullable, or with a constant default) | `ALTER TABLE t ADD COLUMN ...` |
| rename a column | `ALTER TABLE t RENAME COLUMN a TO b` (3.25+) |
| rename a table | `ALTER TABLE t RENAME TO u` |
| drop a column that isn't a key, indexed, or in a constraint | `ALTER TABLE t DROP COLUMN c` (3.35+) |
| add an index | `CREATE INDEX` (not an `ALTER`) |
| **anything else**: change a type, a constraint, a default, a collation, add a foreign key | rebuild the table (Step 5) |

PostgreSQL's `ALTER TABLE` can do nearly all of these in place (`ALTER COLUMN ... TYPE`, `SET NOT NULL`, `ADD CONSTRAINT`), which you'll use in [S6](/tracks/sql-foundations/s06-postgresql-for-apps).

## Step 5: the table rebuild

Members sign up with their email, and people type it however they like. `Nadia@Example.org` and `nadia@example.org` are the same mailbox, but the `UNIQUE` constraint on `email` treats them as different, so the same person could join twice. The fix is to compare emails **without case**, with `COLLATE NOCASE` on the column. SQLite can't change a column's collation in place:

```text
sqlite> ALTER TABLE m ALTER COLUMN email SET COLLATE NOCASE;
Error: in prepare, near "ALTER": syntax error
```

So you rebuild the table. This is the recipe from SQLite's own documentation, in the order that keeps everything safe:

1. Turn foreign keys **off** (outside the transaction: the runner does this).
2. Begin a transaction (the runner).
3. `CREATE TABLE members_new` with the shape you want.
4. Copy the rows across with `INSERT INTO members_new SELECT ... FROM members`.
5. `DROP TABLE members`.
6. `ALTER TABLE members_new RENAME TO members`.
7. Recreate any indexes, triggers and views that used the old table.
8. Run `PRAGMA foreign_key_check` and stop if it returns anything (the runner).
9. Commit, and turn foreign keys back on (the runner).

```sql
-- 0005: emails are unique whatever their case (Nadia@Example.org is nadia@example.org)
-- SQLite can't change a column's constraints in place, so this rebuilds the table:
-- create the new shape, copy the rows, drop the old table, rename the new one.
-- The runner turns foreign keys off for the rebuild and runs PRAGMA foreign_key_check before it commits.

CREATE TABLE members_new (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL,
    email   TEXT NOT NULL UNIQUE COLLATE NOCASE,
    joined  TEXT NOT NULL                  -- 'YYYY-MM-DD'
) STRICT;

INSERT INTO members_new (id, name, email, joined)
SELECT id, name, lower(email), joined FROM members;

DROP TABLE members;
ALTER TABLE members_new RENAME TO members;
```

Why foreign keys must be off: `loans.member_id` points at `members`. With enforcement on, `DROP TABLE members` would first delete every member, which either fails or (with `ON DELETE CASCADE`) deletes their loans too. With it off, the drop leaves `loans` pointing at a name that briefly doesn't exist, and the rename makes it valid again. `PRAGMA foreign_key_check` then proves every `member_id` still matches a member; it returns one row per broken reference, and nothing when all is well.

The copy step lowercases the emails as it goes, so old data matches the new rule. Check the result:

```text
$ sqlite3 library.db ".schema members"
CREATE TABLE IF NOT EXISTS "members" (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL,
    email   TEXT NOT NULL UNIQUE COLLATE NOCASE,
    joined  TEXT NOT NULL                  -- 'YYYY-MM-DD'
) STRICT;
```

The quoted name and `IF NOT EXISTS` are how SQLite writes a renamed table's definition; they don't change anything. Now `WHERE email = 'Nadia@Example.org'` finds Nadia, and a second sign-up with any capitalisation of her address fails the `UNIQUE` check.

> [!PITFALL]
> If a rebuilt table had indexes or triggers, `DROP TABLE` removed them along with the old table. Recreate them in the same migration (step 7 of the recipe). `members` has none apart from the automatic one behind `UNIQUE`, which comes back with the new table.

The last migration adds the two indexes the desk needs. They're **partial** indexes: they only hold open loans (`WHERE returned_on IS NULL`), which is what the desk asks about, so they stay small however many old loans pile up:

```sql
-- 0006: the desk looks loans up by member and by book, usually only the open ones

CREATE INDEX loans_member_open ON loans (member_id) WHERE returned_on IS NULL;
CREATE INDEX loans_book_open ON loans (book_id) WHERE returned_on IS NULL;
```

## Step 6: when a migration goes wrong

Here's a migration with a typo: it adds `notes` and then updates `note`.

```sql
-- 0007: a typo

ALTER TABLE loans ADD COLUMN notes TEXT;
UPDATE loans SET note = 'checked';
```

```text
$ python3 migrate.py library.db
migrate: 0007_loan_notes.sql failed and was rolled back: no such column: note
$ echo $?
1
$ sqlite3 library.db "SELECT max(version) FROM schema_migrations; SELECT count(*) FROM pragma_table_info('loans') WHERE name = 'notes';"
6
0
```

The `ADD COLUMN` that worked was rolled back with the rest: no `notes` column, and the history still ends at 6. Fix the file and run again; nothing else needs cleaning up.

Now try editing a migration that has already run, say by adding a comment to `0004`:

```text
$ python3 migrate.py library.db
migrate: 0004_renewals.sql was edited after it was applied; write a new migration instead
```

The checksum caught it. Undo the edit (or, if the change is real, put it in a new file).

> [!TIP]
> Before running migrations on a database you care about, copy it first. For SQLite, `sqlite3 library.db ".backup before-0007.db"` makes a consistent copy even while the database is in use. [S9](/tracks/sql-foundations/s09-ship-it) turns this into a tested backup and restore.

## Step 7: the data layer

The desk's program needs to lend, return and renew books, and list what's overdue. All of the SQL lives in **one module**, `libdesk/db.py`. Nothing else in the program writes SQL or opens the database file. That gives you one place to read every query, one place to set connection options, and one thing to test.

### Connecting

```python
def connect(path):
    """Open the library database with the settings every connection needs."""
    conn = sqlite3.connect(path, autocommit=True)  # transactions are explicit: see transaction()
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")       # off by default, per connection
    conn.execute("PRAGMA busy_timeout = 5000")     # wait up to 5 s for another writer
    return conn
```

- `foreign_keys` is **off by default** in SQLite and has to be turned on for every connection. Forget it and `REFERENCES` does nothing.
- `busy_timeout` makes a connection wait for another writer instead of failing at once with "database is locked".
- `sqlite3.Row` lets the code read columns by name: `row["title"]`.

### One transaction per action

Lending a book is several statements: find the book, find the member, count the copies out, check the member has nothing overdue, insert the loan. They must all see the same data, and the insert must happen only if every check passed. A small helper makes that easy:

```python
@contextmanager
def transaction(conn):
    """BEGIN IMMEDIATE ... COMMIT, or ROLLBACK if anything inside raises."""
    conn.execute("BEGIN IMMEDIATE")  # take the write lock now, so the checks and the change see the same data
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")
```

`BEGIN IMMEDIATE` takes SQLite's write lock at the start. With a plain `BEGIN`, two desks could both count "one copy free", both insert a loan, and lend the same copy twice. With `IMMEDIATE`, the second desk waits (thanks to `busy_timeout`) until the first commits, then sees the new loan.

### Every value is a parameter

Here is `lend`:

```python
def lend(conn, shelf, email, today):
    """Lend the book on `shelf` to the member with `email`; return the due date."""
    with transaction(conn):
        book = _book(conn, shelf)
        member = _member(conn, email)
        out = conn.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_on IS NULL",
                           (book["id"],)).fetchone()[0]
        if out >= book["copies"]:
            raise DeskError(f"every copy of {book['title']} is out")
        overdue = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_on IS NULL AND due_on < ?",
                               (member["id"], _iso(today))).fetchone()[0]
        if overdue:
            raise DeskError(f"{member['name']} has an overdue book; return it first")
        open_loans = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_on IS NULL",
                                  (member["id"],)).fetchone()[0]
        if open_loans >= MAX_OPEN_LOANS:
            raise DeskError(f"{member['name']} already has {MAX_OPEN_LOANS} books out")
        due = today + timedelta(days=LOAN_DAYS)
        conn.execute("INSERT INTO loans (book_id, member_id, loaned_on, due_on) VALUES (?, ?, ?, ?)",
                     (book["id"], member["id"], _iso(today), _iso(due)))
        return due
```

Every `?` is a **parameter**: the SQL text and the values travel to SQLite separately, so a value can never change what the statement does. Compare building the SQL by gluing text together, with an "email" someone typed on purpose:

```python
email = "x' OR '1'='1"
conn.execute(f"SELECT count(*) FROM m WHERE email = '{email}'").fetchone()   # (1,)  matched everyone
conn.execute("SELECT count(*) FROM m WHERE email = ?", (email,)).fetchone()  # (0,)  matched no one
```

The first query became `... WHERE email = 'x' OR '1'='1'`, which is true for every row. That is **SQL injection**; the [SQL injection page](/sql-reference/sql-injection-and-parameters) shows how far it goes. The rule in the data layer is simple: values go in parameters, always, even when they "can't" come from a user.

> [!NOTE]
> A `DeskError` raised inside `with transaction(conn):` rolls the transaction back, so a refused loan changes nothing. The checks in Python give the person a clear message; the `CHECK` and `REFERENCES` constraints in the schema are still there as the last line of defence, in case some other program writes to the database.

`return_book`, `renew`, `overdue` and `loans_for` follow the same pattern. The whole module is in the project solution.

## Step 8: the command line

`libdesk/cli.py` turns arguments into calls to the data layer and prints the results. It has no SQL in it at all. `--today` lets you pretend it's a given day, which makes the output repeatable (the S2 data is from March 2026):

```text
$ python3 -m libdesk --today 2026-03-15 overdue
2026-03-03   12 days  Leo Park       Snow Crash
2026-03-13    2 days  Tom Okafor     Stories of Your Life and Others
$ python3 -m libdesk --today 2026-03-15 lend SF-STE-01 Mina@Example.org
libdesk: every copy of Snow Crash is out
$ python3 -m libdesk --today 2026-03-15 return SF-STE-01 leo@example.org
returned SF-STE-01, 12 days late
$ python3 -m libdesk --today 2026-03-15 lend SF-STE-01 Mina@Example.org
lent SF-STE-01 to Mina@Example.org, due 2026-04-05
$ python3 -m libdesk --today 2026-03-15 renew SF-GIB-01 leo@example.org
renewed SF-GIB-01, now due 2026-04-16
$ python3 -m libdesk --today 2026-03-15 loans leo@example.org
2026-04-16  SF-GIB-01  Neuromancer  (renewed 1x)
```

`Mina@Example.org` worked because of the `COLLATE NOCASE` rebuild in Step 5. Errors go to standard error with exit status 1, so scripts can tell success from failure.

## Step 9: tests on a fresh database

Database code is only trustworthy if it's tested against a real database, built the same way production is. Each test here gets its **own** database in a temporary folder, made by the real migrations:

```python
class DeskTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = Path(self.tmp.name) / "test.db"
        migrate.migrate(path, out=lambda line: None)
        self.conn = db.connect(path)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_a_refused_loan_changes_nothing(self):
        before = self.conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        with self.assertRaises(db.DeskError):
            db.lend(self.conn, "SF-STE-01", "mina@example.org", TODAY)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0], before)
        self.assertFalse(self.conn.in_transaction)
```

A fresh database per test means tests can't affect each other, and it also tests the migrations every time: if a migration breaks, every test fails. Building six migrations on a tiny database takes a few milliseconds, so this stays fast. The tests cover the rules (no copy free, overdue first, renewal limit), the email collation, parameters, the schema's own constraints, and the runner itself (a failing migration rolls back, an edited one is refused):

```text
$ python3 -m unittest
.............
----------------------------------------------------------------------
Ran 13 tests in 0.086s

OK
```

> [!TIP]
> Test the **database's** rules too, not just the Python ones. `test_the_database_still_enforces_its_rules` updates `renewals` to 3 directly and expects `sqlite3.IntegrityError` from the `CHECK`. If someone later drops that constraint in a migration, this test catches it.

## Practice

**1.** The desk wants to keep an optional phone number for each member. Write migration `0007`, check `--status` before running it, then run it.

:::hint
A nullable column with no default is something `ADD COLUMN` can do directly. No rebuild needed.
:::

:::solution
`migrations/0007_member_phone.sql`:

```sql
-- 0007: members can leave a phone number (optional)

ALTER TABLE members ADD COLUMN phone TEXT;
```

```text
$ python3 migrate.py library.db --status
applied  0001_catalogue.sql
applied  0002_members_and_loans.sql
applied  0003_starting_data.sql
applied  0004_renewals.sql
applied  0005_member_email_nocase.sql
applied  0006_loans_indexes.sql
pending  0007_member_phone.sql
$ python3 migrate.py library.db
applied 0007_member_phone.sql
1 migration(s) applied
```

Existing members have `phone` NULL. If you also wanted phone numbers to be unique, `ADD COLUMN ... UNIQUE` is refused; add the column, then `CREATE UNIQUE INDEX members_phone ON members (phone)` in the same migration (NULLs don't clash in a unique index).
:::

**2.** `authors.born` holds a year. Rename it to `born_year` with a migration. Does it need a rebuild?

:::solution
No: renaming a column is one of the things SQLite's `ALTER TABLE` does in place (since 3.25), and it also updates any index, view or trigger that mentions the column.

```sql
-- 0008: say what the number means

ALTER TABLE authors RENAME COLUMN born TO born_year;
```

```text
$ python3 migrate.py library.db
applied 0008_rename_born.sql
1 migration(s) applied
$ sqlite3 library.db ".schema authors"
CREATE TABLE authors (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    born_year  INTEGER
) STRICT;
```

Any **program** that reads `born` breaks, though. In a real app you'd change the code in the same release as the migration.
:::

**3.** Add `none_on_shelf(conn)` to the data layer: the S2 report of books whose every copy is out, as `(title, copies)` pairs sorted by title. Then write a test for it, including what happens after a return.

:::hint
Reuse S2's correlated subquery: a book has none on the shelf when `copies <=` the number of its open loans.
:::

:::solution
In `libdesk/db.py`:

```python
def none_on_shelf(conn):
    """Books whose every copy is out: (title, copies)."""
    return [tuple(r) for r in conn.execute(
        """SELECT b.title, b.copies
           FROM books AS b
           WHERE b.copies <= (SELECT COUNT(*) FROM loans AS l
                              WHERE l.book_id = b.id AND l.returned_on IS NULL)
           ORDER BY b.title""")]
```

In `tests/test_db.py`, inside `DeskTest`:

```python
    def test_none_on_shelf(self):
        self.assertEqual(db.none_on_shelf(self.conn),
                         [("Frankenstein", 1), ("Snow Crash", 1), ("The Dispossessed", 1)])
        db.return_book(self.conn, "SF-STE-01", "leo@example.org", TODAY)
        self.assertEqual(db.none_on_shelf(self.conn), [("Frankenstein", 1), ("The Dispossessed", 1)])
```

```text
$ python3 -m unittest
..............
----------------------------------------------------------------------
Ran 14 tests in 0.089s

OK
```

There's no parameter here because the query has no values in it. As soon as it gets one (say, a shelf prefix), it goes in a `?`.
:::

## Project solution

> [!PROJECT]
> Build **libdesk**: the six migrations, `migrate.py`, the data layer, the command line, the tests, and a `check.sh` that applies the migrations twice, runs the tests, and replays a scripted day at the desk against `expected.txt`.

:::hint
Write the migrations and the runner first, and check `--status` after each new file. Then the data layer one function at a time, each with a test. The command line comes last and is the easy part.
:::

:::solution Project solution
The layout:

```text
libdesk/
├── check.sh
├── expected.txt
├── session.sh
├── migrate.py
├── migrations/
│   ├── 0001_catalogue.sql
│   ├── 0002_members_and_loans.sql
│   ├── 0003_starting_data.sql
│   ├── 0004_renewals.sql
│   ├── 0005_member_email_nocase.sql
│   └── 0006_loans_indexes.sql
├── libdesk/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   └── db.py
└── tests/
    ├── __init__.py   (empty)
    └── test_db.py
```

`0001_catalogue.sql`:

```sql
-- 0001: authors and books (the S1 catalogue)

CREATE TABLE authors (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    born  INTEGER
) STRICT;

CREATE TABLE books (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    author_id  INTEGER NOT NULL REFERENCES authors(id),
    year       INTEGER NOT NULL CHECK (year BETWEEN 1450 AND 2100),
    shelf      TEXT NOT NULL UNIQUE,
    copies     INTEGER NOT NULL DEFAULT 1 CHECK (copies >= 0)
) STRICT;
```

`0003_starting_data.sql`:

```sql
-- 0003: the catalogue, members and loans from S1 and S2

INSERT INTO authors (name, born) VALUES
    ('Ursula K. Le Guin', 1929),
    ('Isaac Asimov', 1920),
    ('Octavia E. Butler', 1947),
    ('William Gibson', 1948),
    ('Mary Shelley', 1797),
    ('Neal Stephenson', 1959),
    ('Ted Chiang', 1967);

INSERT INTO books (title, author_id, year, shelf, copies) VALUES
    ('A Wizard of Earthsea', 1, 1968, 'SF-LEG-01', 2),
    ('The Left Hand of Darkness', 1, 1969, 'SF-LEG-02', 1),
    ('The Dispossessed', 1, 1974, 'SF-LEG-03', 1),
    ('Foundation', 2, 1951, 'SF-ASI-01', 3),
    ('I, Robot', 2, 1950, 'SF-ASI-02', 2),
    ('Kindred', 3, 1979, 'SF-BUT-01', 2),
    ('Parable of the Sower', 3, 1993, 'SF-BUT-02', 1),
    ('Neuromancer', 4, 1984, 'SF-GIB-01', 2),
    ('Frankenstein', 5, 1818, 'SF-SHE-01', 1),
    ('Snow Crash', 6, 1992, 'SF-STE-01', 1),
    ('Cryptonomicon', 6, 1999, 'SF-STE-02', 1),
    ('Stories of Your Life and Others', 7, 2002, 'SF-CHI-01', 2);

-- the S1 Step 6 changes
UPDATE books SET copies = copies + 2 WHERE shelf = 'SF-GIB-01';
UPDATE authors SET born = NULL WHERE name = 'Ted Chiang';

INSERT INTO members (name, email, joined) VALUES
    ('Nadia Rahman', 'nadia@example.org', '2025-11-02'),
    ('Leo Park', 'leo@example.org', '2025-12-14'),
    ('Sofia Alvarez', 'sofia@example.org', '2026-01-03'),
    ('Tom Okafor', 'tom@example.org', '2026-01-20'),
    ('Mina Sato', 'mina@example.org', '2026-03-01');

INSERT INTO loans (book_id, member_id, loaned_on, due_on, returned_on) VALUES
    (4, 1, '2026-01-05', '2026-01-26', '2026-01-20'),
    (2, 2, '2026-01-08', '2026-01-29', '2026-02-02'),
    (4, 3, '2026-01-15', '2026-02-05', '2026-02-03'),
    (8, 1, '2026-02-02', '2026-02-23', '2026-02-21'),
    (10, 2, '2026-02-10', '2026-03-03', NULL),
    (1, 3, '2026-02-14', '2026-03-07', '2026-03-01'),
    (12, 4, '2026-02-20', '2026-03-13', NULL),
    (6, 3, '2026-03-01', '2026-03-22', NULL),
    (3, 4, '2026-03-02', '2026-03-23', NULL),
    (8, 2, '2026-03-05', '2026-03-26', NULL),
    (9, 1, '2026-03-10', '2026-03-31', NULL);
```

`0002`, `0004`, `0005` and `0006` are shown in full in Steps 2, 4 and 5.

`migrate.py`:

```python
"""migrate.py: bring a SQLite database up to date with the files in migrations/.

    python3 migrate.py library.db            apply every pending migration
    python3 migrate.py library.db --status   list what's applied and what's pending

Each migration is a file named NNNN_what_it_does.sql. It runs once, inside its own
transaction, and is recorded in schema_migrations with a checksum, so a file that
was edited after it ran is caught instead of silently ignored. Needs Python 3.12+.
"""
import argparse
import hashlib
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = re.compile(r"^(\d{4})_([a-z0-9_]+)\.sql$")


class MigrationError(Exception):
    """A migration can't be applied, or the history doesn't match the files."""


def find_migrations(folder):
    """[(version, name, path)] sorted by version; refuses badly named files and duplicate numbers."""
    found = {}
    for path in sorted(Path(folder).glob("*.sql")):
        m = NAME.match(path.name)
        if not m:
            raise MigrationError(f"{path.name}: name it NNNN_what_it_does.sql")
        version = int(m.group(1))
        if version in found:
            raise MigrationError(f"{path.name}: version {version} is used twice")
        found[version] = (version, m.group(2), path)
    return [found[v] for v in sorted(found)]


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def connect(db_path):
    conn = sqlite3.connect(db_path, autocommit=True)  # we write BEGIN and COMMIT ourselves
    conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
        version     INTEGER PRIMARY KEY,
        name        TEXT NOT NULL,
        checksum    TEXT NOT NULL,
        applied_at  TEXT NOT NULL
    ) STRICT""")
    return conn


def applied(conn):
    return {v: (name, digest) for v, name, digest in
            conn.execute("SELECT version, name, checksum FROM schema_migrations")}


def pending(conn, migrations):
    """The migrations still to run. Raises if an applied one was edited or deleted."""
    done = applied(conn)
    by_version = {v: (name, path) for v, name, path in migrations}
    for version, (name, digest) in sorted(done.items()):
        if version not in by_version:
            raise MigrationError(f"{version:04d}_{name}.sql was applied but the file is gone")
        if checksum(by_version[version][1]) != digest:
            raise MigrationError(f"{version:04d}_{name}.sql was edited after it was applied; "
                                 "write a new migration instead")
    return [m for m in migrations if m[0] not in done]


def apply(conn, version, name, path):
    """Run one migration file and record it, all in one transaction."""
    sql = path.read_text(encoding="utf-8")
    # Foreign keys must be off for a table rebuild, and the pragma does nothing inside
    # a transaction, so set it first. foreign_key_check below catches anything broken.
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.executescript(sql)
        broken = conn.execute("PRAGMA foreign_key_check").fetchall()
        if broken:
            raise MigrationError(f"{path.name} leaves {len(broken)} rows with a broken foreign key")
        conn.execute("INSERT INTO schema_migrations VALUES (?, ?, ?, ?)",
                     (version, name, checksum(path), datetime.now(timezone.utc).isoformat(timespec="seconds")))
        conn.execute("COMMIT")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def migrate(db_path, folder=HERE / "migrations", out=print):
    """Apply every pending migration in order; return how many ran."""
    conn = connect(db_path)
    try:
        todo = pending(conn, find_migrations(folder))
        for version, name, path in todo:
            try:
                apply(conn, version, name, path)
            except sqlite3.Error as err:
                raise MigrationError(f"{path.name} failed and was rolled back: {err}") from err
            out(f"applied {path.name}")
        return len(todo)
    finally:
        conn.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("db")
    parser.add_argument("--dir", default=HERE / "migrations", type=Path)
    parser.add_argument("--status", action="store_true", help="list migrations without applying any")
    args = parser.parse_args(argv)
    try:
        if args.status:
            conn = connect(args.db)
            todo = {m[0] for m in pending(conn, find_migrations(args.dir))}
            conn.close()
            for version, name, path in find_migrations(args.dir):
                print(f"{'pending' if version in todo else 'applied'}  {path.name}")
            return 0
        count = migrate(args.db, args.dir)
        print("database is up to date" if count == 0 else f"{count} migration(s) applied")
        return 0
    except MigrationError as err:
        print(f"migrate: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
```

`libdesk/db.py`:

```python
"""The data layer: the only module that talks to the database.

Every function takes an open connection and plain Python values, uses ? parameters
for every value, and wraps each change in one transaction. Rules the desk enforces
(a copy must be on the shelf, renewals are limited) raise DeskError with a message
a person can read.
"""
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, timedelta

LOAN_DAYS = 21
MAX_RENEWALS = 2
MAX_OPEN_LOANS = 3


class DeskError(Exception):
    """The desk can't do what was asked (unknown book, no copy free, ...)."""


@dataclass(frozen=True)
class Loan:
    id: int
    member: str
    title: str
    shelf: str
    loaned_on: str
    due_on: str
    renewals: int


def connect(path):
    """Open the library database with the settings every connection needs."""
    conn = sqlite3.connect(path, autocommit=True)  # transactions are explicit: see transaction()
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")       # off by default, per connection
    conn.execute("PRAGMA busy_timeout = 5000")     # wait up to 5 s for another writer
    return conn


@contextmanager
def transaction(conn):
    """BEGIN IMMEDIATE ... COMMIT, or ROLLBACK if anything inside raises."""
    conn.execute("BEGIN IMMEDIATE")  # take the write lock now, so the checks and the change see the same data
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def _book(conn, shelf):
    row = conn.execute("SELECT id, title, copies FROM books WHERE shelf = ?", (shelf,)).fetchone()
    if row is None:
        raise DeskError(f"no book on shelf {shelf}")
    return row


def _member(conn, email):
    row = conn.execute("SELECT id, name FROM members WHERE email = ?", (email,)).fetchone()
    if row is None:
        raise DeskError(f"no member with email {email}")
    return row


def _iso(day):
    return day.isoformat()


def lend(conn, shelf, email, today):
    """Lend the book on `shelf` to the member with `email`; return the due date."""
    with transaction(conn):
        book = _book(conn, shelf)
        member = _member(conn, email)
        out = conn.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned_on IS NULL",
                           (book["id"],)).fetchone()[0]
        if out >= book["copies"]:
            raise DeskError(f"every copy of {book['title']} is out")
        overdue = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_on IS NULL AND due_on < ?",
                               (member["id"], _iso(today))).fetchone()[0]
        if overdue:
            raise DeskError(f"{member['name']} has an overdue book; return it first")
        open_loans = conn.execute("SELECT COUNT(*) FROM loans WHERE member_id = ? AND returned_on IS NULL",
                                  (member["id"],)).fetchone()[0]
        if open_loans >= MAX_OPEN_LOANS:
            raise DeskError(f"{member['name']} already has {MAX_OPEN_LOANS} books out")
        due = today + timedelta(days=LOAN_DAYS)
        conn.execute("INSERT INTO loans (book_id, member_id, loaned_on, due_on) VALUES (?, ?, ?, ?)",
                     (book["id"], member["id"], _iso(today), _iso(due)))
        return due


def _open_loan(conn, shelf, email):
    row = conn.execute(
        """SELECT l.id, l.due_on, l.renewals, b.title
           FROM loans AS l
           JOIN books AS b ON b.id = l.book_id
           JOIN members AS m ON m.id = l.member_id
           WHERE b.shelf = ? AND m.email = ? AND l.returned_on IS NULL""",
        (shelf, email)).fetchone()
    if row is None:
        raise DeskError(f"{email} has no open loan for shelf {shelf}")
    return row


def return_book(conn, shelf, email, today):
    """Record a return; return the number of days it was late (0 if on time)."""
    with transaction(conn):
        loan = _open_loan(conn, shelf, email)
        conn.execute("UPDATE loans SET returned_on = ? WHERE id = ?", (_iso(today), loan["id"]))
        return max(0, (today - date.fromisoformat(loan["due_on"])).days)


def renew(conn, shelf, email, today):
    """Push the due date back LOAN_DAYS more days; return the new due date."""
    with transaction(conn):
        loan = _open_loan(conn, shelf, email)
        if loan["renewals"] >= MAX_RENEWALS:
            raise DeskError(f"{loan['title']} has been renewed {MAX_RENEWALS} times already")
        if loan["due_on"] < _iso(today):
            raise DeskError(f"{loan['title']} is overdue and can't be renewed")
        due = date.fromisoformat(loan["due_on"]) + timedelta(days=LOAN_DAYS)
        conn.execute("UPDATE loans SET due_on = ?, renewals = renewals + 1 WHERE id = ?",
                     (_iso(due), loan["id"]))
        return due


def overdue(conn, today):
    """Open loans past their due date, most overdue first."""
    rows = conn.execute(
        """SELECT l.id, m.name AS member, b.title, b.shelf, l.loaned_on, l.due_on, l.renewals
           FROM loans AS l
           JOIN books AS b ON b.id = l.book_id
           JOIN members AS m ON m.id = l.member_id
           WHERE l.returned_on IS NULL AND l.due_on < ?
           ORDER BY l.due_on, m.name""",
        (_iso(today),)).fetchall()
    return [Loan(**dict(r)) for r in rows]


def loans_for(conn, email):
    """A member's open loans, soonest due first."""
    member = _member(conn, email)
    rows = conn.execute(
        """SELECT l.id, ? AS member, b.title, b.shelf, l.loaned_on, l.due_on, l.renewals
           FROM loans AS l JOIN books AS b ON b.id = l.book_id
           WHERE l.member_id = ? AND l.returned_on IS NULL
           ORDER BY l.due_on, b.title""",
        (member["name"], member["id"])).fetchall()
    return [Loan(**dict(r)) for r in rows]
```

`libdesk/cli.py`:

```python
"""Command line: python3 -m libdesk [--db library.db] [--today YYYY-MM-DD] COMMAND ..."""
import argparse
import sys
from datetime import date

from . import db


def main(argv=None):
    parser = argparse.ArgumentParser(prog="libdesk", description="The library's front desk.")
    parser.add_argument("--db", default="library.db", help="database file (default: library.db)")
    parser.add_argument("--today", type=date.fromisoformat, default=date.today(),
                        help="pretend today is this date (YYYY-MM-DD)")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("lend", "lend a book"), ("return", "take a book back"), ("renew", "renew a loan")):
        p = sub.add_parser(name, help=text)
        p.add_argument("shelf")
        p.add_argument("email")
    sub.add_parser("overdue", help="list overdue loans")
    p = sub.add_parser("loans", help="list a member's open loans")
    p.add_argument("email")
    args = parser.parse_args(argv)

    conn = db.connect(args.db)
    try:
        if args.command == "lend":
            due = db.lend(conn, args.shelf, args.email, args.today)
            print(f"lent {args.shelf} to {args.email}, due {due}")
        elif args.command == "return":
            late = db.return_book(conn, args.shelf, args.email, args.today)
            print(f"returned {args.shelf}" + (f", {late} days late" if late else ", on time"))
        elif args.command == "renew":
            due = db.renew(conn, args.shelf, args.email, args.today)
            print(f"renewed {args.shelf}, now due {due}")
        elif args.command == "overdue":
            for loan in db.overdue(conn, args.today):
                days = (args.today - date.fromisoformat(loan.due_on)).days
                print(f"{loan.due_on}  {days:>3} days  {loan.member:<14} {loan.title}")
        elif args.command == "loans":
            for loan in db.loans_for(conn, args.email):
                print(f"{loan.due_on}  {loan.shelf:<10} {loan.title}" + (f"  (renewed {loan.renewals}x)" if loan.renewals else ""))
        return 0
    except db.DeskError as err:
        print(f"libdesk: {err}", file=sys.stderr)
        return 1
    finally:
        conn.close()
```

`libdesk/__init__.py` and `libdesk/__main__.py`:

```python
"""libdesk: the library's front desk (S5 of SQL from the ground up)."""
```

```python
import sys

from .cli import main

sys.exit(main())
```

`tests/test_db.py`:

```python
"""Tests for the data layer, each on a fresh database built by the real migrations."""
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

import migrate
from libdesk import db

TODAY = date(2026, 3, 15)


class DeskTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = Path(self.tmp.name) / "test.db"
        migrate.migrate(path, out=lambda line: None)
        self.conn = db.connect(path)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def open_loans(self, shelf):
        return self.conn.execute("SELECT COUNT(*) FROM loans JOIN books ON books.id = loans.book_id "
                                 "WHERE shelf = ? AND returned_on IS NULL", (shelf,)).fetchone()[0]

    def test_lend_sets_the_due_date(self):
        self.assertEqual(db.lend(self.conn, "SF-LEG-02", "mina@example.org", TODAY), date(2026, 4, 5))
        self.assertEqual(self.open_loans("SF-LEG-02"), 1)

    def test_email_case_does_not_matter(self):
        db.lend(self.conn, "SF-LEG-02", "Mina@Example.ORG", TODAY)
        self.assertEqual(len(db.loans_for(self.conn, "mina@example.org")), 1)

    def test_cannot_lend_the_last_copy_twice(self):
        with self.assertRaisesRegex(db.DeskError, "every copy of Snow Crash is out"):
            db.lend(self.conn, "SF-STE-01", "mina@example.org", TODAY)

    def test_a_refused_loan_changes_nothing(self):
        before = self.conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        with self.assertRaises(db.DeskError):
            db.lend(self.conn, "SF-STE-01", "mina@example.org", TODAY)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0], before)
        self.assertFalse(self.conn.in_transaction)

    def test_overdue_members_must_return_first(self):
        with self.assertRaisesRegex(db.DeskError, "Leo Park has an overdue book"):
            db.lend(self.conn, "SF-ASI-01", "leo@example.org", TODAY)

    def test_return_reports_days_late(self):
        self.assertEqual(db.return_book(self.conn, "SF-STE-01", "leo@example.org", TODAY), 12)
        self.assertEqual(db.return_book(self.conn, "SF-GIB-01", "leo@example.org", TODAY), 0)
        self.assertEqual(self.open_loans("SF-STE-01"), 0)

    def test_renew_twice_then_stop(self):
        self.assertEqual(db.renew(self.conn, "SF-GIB-01", "leo@example.org", TODAY), date(2026, 4, 16))
        self.assertEqual(db.renew(self.conn, "SF-GIB-01", "leo@example.org", TODAY), date(2026, 5, 7))
        with self.assertRaisesRegex(db.DeskError, "renewed 2 times already"):
            db.renew(self.conn, "SF-GIB-01", "leo@example.org", TODAY)

    def test_overdue_list(self):
        self.assertEqual([(l.member, l.title) for l in db.overdue(self.conn, TODAY)],
                         [("Leo Park", "Snow Crash"), ("Tom Okafor", "Stories of Your Life and Others")])

    def test_values_are_parameters_not_sql(self):
        with self.assertRaisesRegex(db.DeskError, "no member"):
            db.lend(self.conn, "SF-LEG-02", "x' OR '1'='1", TODAY)

    def test_the_database_still_enforces_its_rules(self):
        """The data layer checks first, but the constraints are the last line of defence."""
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("UPDATE loans SET renewals = 3 WHERE id = 1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO loans (book_id, member_id, loaned_on, due_on) VALUES (99, 1, '2026-03-15', '2026-04-05')")


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.db = self.dir / "m.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_running_twice_applies_nothing_the_second_time(self):
        self.assertEqual(migrate.migrate(self.db, out=lambda line: None), 6)
        self.assertEqual(migrate.migrate(self.db, out=lambda line: None), 0)

    def test_a_failing_migration_is_rolled_back(self):
        folder = self.dir / "migrations"
        folder.mkdir()
        (folder / "0001_ok.sql").write_text("CREATE TABLE a (x INTEGER) STRICT;")
        (folder / "0002_broken.sql").write_text("CREATE TABLE b (x INTEGER) STRICT;\nINSERT INTO nope VALUES (1);")
        with self.assertRaisesRegex(migrate.MigrationError, "0002_broken.sql failed and was rolled back: no such table: nope"):
            migrate.migrate(self.db, folder, out=lambda line: None)
        conn = sqlite3.connect(self.db)
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_schema WHERE type = 'table'")}
        conn.close()
        self.assertEqual(tables, {"schema_migrations", "a"})  # b was rolled back with the rest of 0002

    def test_an_edited_migration_is_refused(self):
        folder = self.dir / "migrations"
        folder.mkdir()
        f = folder / "0001_ok.sql"
        f.write_text("CREATE TABLE a (x INTEGER) STRICT;")
        migrate.migrate(self.db, folder, out=lambda line: None)
        f.write_text("CREATE TABLE a (x INTEGER, y TEXT) STRICT;")
        with self.assertRaisesRegex(migrate.MigrationError, "edited after it was applied"):
            migrate.migrate(self.db, folder, out=lambda line: None)


if __name__ == "__main__":
    unittest.main()
```

`session.sh`, a scripted day at the desk:

```bash
#!/bin/sh
# session.sh - a day at the desk on 2026-03-15, against a fresh database
desk() { python3 -m libdesk --db session.db --today 2026-03-15 "$@" 2>&1; }
rm -f session.db
python3 migrate.py session.db > /dev/null
echo "== overdue";                    desk overdue
echo "== Leo returns Snow Crash";     desk return SF-STE-01 leo@example.org
echo "== Mina borrows Snow Crash";    desk lend SF-STE-01 Mina@Example.org
echo "== and again";                  desk lend SF-STE-01 mina@example.org
echo "== Tom is overdue";             desk lend SF-ASI-01 tom@example.org
echo "== Leo renews Neuromancer";     desk renew SF-GIB-01 leo@example.org
desk renew SF-GIB-01 leo@example.org
desk renew SF-GIB-01 leo@example.org
echo "== Leo's loans";                desk loans leo@example.org
echo "== unknown shelf";              desk lend SF-XXX-99 leo@example.org
rm -f session.db
```

`expected.txt`:

```text
== overdue
2026-03-03   12 days  Leo Park       Snow Crash
2026-03-13    2 days  Tom Okafor     Stories of Your Life and Others
== Leo returns Snow Crash
returned SF-STE-01, 12 days late
== Mina borrows Snow Crash
lent SF-STE-01 to Mina@Example.org, due 2026-04-05
== and again
libdesk: every copy of Snow Crash is out
== Tom is overdue
libdesk: Tom Okafor has an overdue book; return it first
== Leo renews Neuromancer
renewed SF-GIB-01, now due 2026-04-16
renewed SF-GIB-01, now due 2026-05-07
libdesk: Neuromancer has been renewed 2 times already
== Leo's loans
2026-05-07  SF-GIB-01  Neuromancer  (renewed 2x)
== unknown shelf
libdesk: no book on shelf SF-XXX-99
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - migrations, tests and a scripted desk session: sh check.sh
set -eu
cd "$(dirname "$0")"
rm -f check.db
python3 migrate.py check.db > /dev/null
python3 migrate.py check.db | grep -qx "database is up to date"
echo "migrations: all 6 apply, and a second run changes nothing"
if ! out=$(python3 -m unittest -q 2>&1); then
    echo "$out" >&2
    exit 1
fi
echo "tests: $(echo "$out" | grep '^Ran'), all passed"
sh session.sh > actual.txt
if diff -u expected.txt actual.txt; then
    echo "session: output matches"
else
    echo "session: output differs (see above)" >&2
    exit 1
fi
rm -f check.db actual.txt
```

```text
$ sh check.sh
migrations: all 6 apply, and a second run changes nothing
tests: Ran 13 tests in 0.088s, all passed
session: output matches
```
:::

> [!CHALLENGE]
> Add **reservations**: a member can reserve a book whose every copy is out, and when a copy comes back the desk lends it to the first person in the queue. You'll need a migration (a `reservations` table with a `UNIQUE (book_id, member_id)` and a `created_at` for the queue order), `reserve` and `cancel` in the data layer, a change to `return_book` that reports who's next, and tests for each. Do it without editing any existing migration.

## Quick reference

| Task | How |
|---|---|
| name a migration | `NNNN_what_it_does.sql`, never renamed or edited after it runs |
| record what ran | `schema_migrations (version, name, checksum, applied_at)`, written in the same transaction |
| Python transactions you control | `sqlite3.connect(path, autocommit=True)`, then `BEGIN` / `COMMIT` / `ROLLBACK` |
| add a nullable column, or one with a constant default | `ALTER TABLE t ADD COLUMN c TYPE DEFAULT v` |
| rename a column | `ALTER TABLE t RENAME COLUMN a TO b` |
| anything else | rebuild: new table, copy, drop, rename, recreate indexes, `PRAGMA foreign_key_check` |
| check references | `PRAGMA foreign_key_check` (no rows means none broken) |
| case-insensitive text | `COLLATE NOCASE` on the column |
| index only open loans | `CREATE INDEX ... WHERE returned_on IS NULL` |
| per-connection settings | `PRAGMA foreign_keys = ON`, `PRAGMA busy_timeout = 5000` |
| lock before checking | `BEGIN IMMEDIATE` |
| values in SQL | `?` parameters, always |
| test database code | a fresh database per test, built by the real migrations |

## Self-check

1. Why does the runner insert the `schema_migrations` row inside the migration's transaction instead of after it?

:::answer
So the change and its record commit or roll back together. If the row were written afterwards and the program crashed in between, the database would have the change but no record, and the next run would try to apply it again.
:::

2. Why must foreign keys be off during a table rebuild, and how do you know nothing broke?

:::answer
With enforcement on, dropping the old table would affect the rows that reference it (fail, or cascade-delete them). Turned off, the references briefly point at a missing table and become valid again after the rename. `PRAGMA foreign_key_check` before committing returns a row for every broken reference, so an empty result proves the rebuild kept them all.
:::

3. What could go wrong if `lend` started with a plain `BEGIN` instead of `BEGIN IMMEDIATE`?

:::answer
Two desks could both read "one copy free" before either writes, then both insert a loan, lending one copy twice (or one of them fails with "database is locked" when it tries to write). `BEGIN IMMEDIATE` takes the write lock first, so the second desk waits and then sees the first desk's loan.
:::

4. You find a mistake in `0004_renewals.sql`, which has already run on the library's server. What do you do?

:::answer
Leave `0004` alone and write `0007` (or the next free number) that corrects it. The server already has `0004`'s change; editing the file wouldn't change the server, would make the checksum fail, and would make a fresh database different from the real one.
:::
