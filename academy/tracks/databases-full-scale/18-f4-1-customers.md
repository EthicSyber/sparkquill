---
title: "F4.1: Many customers, one database"
group: "Level 4: Expert (kilnvault)"
summary: Keep the evidence of many customers in the same tables, let the database itself keep them apart, and find four ways in which they'd still see each other.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, python, blue-team]
---
## What you'll build

A security company looks after hundreds of customers. When something happens at one of them, there's a **case**, and everything that's found and done becomes an **entry** in it. Later, a court may want to see it. So nothing may be lost, nothing may be changed, and above all, no customer may ever see the case of another one.

That's **kilnvault**. In seven lessons it grows from one database to eleven servers, and at the end you'll kill them one after the other while people are working.

```text
$ python -m kilnvault build
001-customers
$ python -m kilnvault demo
$ python -m kilnvault show 1
case 1  open    2 entries  Ransom note on the x-ray computer
$ python -m kilnvault show 2
case 1  open    1 entries  Payment to an unknown account
```

Same tables, same question, two customers. And the code that asks looks like this:

```python
def overview(conn: psycopg.Connection) -> list[tuple]:
    return conn.execute("SELECT case_no, title, open, entries FROM overview ORDER BY case_no").fetchall()
```

There's no customer in it. Nobody can forget a `WHERE` that isn't needed.

## What you'll learn

- Row level security: the database adds the condition by itself
- Keys that make a mix-up impossible
- A connection pool that remembers too much, and other holes
- Tests that also check the tables of next year

## Before you start

You need Docker, Python 3.11 or newer, and what [levels 1 and 2](/tracks/databases-full-scale) taught you about transactions, keys and locks. Level 3 isn't necessary.

```bash
mkdir kilnvault && cd kilnvault
python3 -m venv .venv && source .venv/bin/activate
# copy the files from the end of this lesson, then:
docker compose up -d
pip install -r requirements.txt
```

## Step 1: three ways to live together

| | Good | Bad |
|---|---|---|
| A database for each customer | hard to mix up | 500 databases to change, to back up and to watch |
| A schema for each customer | one server | 500 times every table, and the catalog gets slow |
| **The same tables for all** | one change, one backup | **one forgotten `WHERE` and it's in the newspaper** |

Most companies end up with the third way, because it's the only one that works for 5,000 customers as well as for 5. So we need something against the forgotten `WHERE`.

## Step 2: the customer is part of every key

```sql
CREATE TABLE entries (
    customer int         NOT NULL,
    case_no  int         NOT NULL,
    number   int         NOT NULL CHECK (number > 0),
    at       timestamptz NOT NULL DEFAULT clock_timestamp(),
    person   text        NOT NULL,
    what     text        NOT NULL,
    PRIMARY KEY (customer, case_no, number),
    FOREIGN KEY (customer, case_no) REFERENCES cases,
    FOREIGN KEY (customer, person) REFERENCES people
);
```

Look at the last two lines. An entry points to `(customer, person)`, and not just to a person. So an entry of customer 1 **can't** name somebody who works for customer 2. That isn't checked by a program, but by the foreign key.

It helps with speed as well. The primary key begins with the customer, so all rows of one customer lie next to each other in the index.

## Step 3: the database adds the condition

```sql
-- Who's asking? The program says so at the start of each transaction. If it forgets, the answer is NULL, and NULL finds nothing.
CREATE FUNCTION me() RETURNS int LANGUAGE sql STABLE
    RETURN nullif(current_setting('kiln.customer', true), '')::int;

DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['customers', 'people', 'cases', 'entries'] LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
        EXECUTE format('CREATE POLICY own ON %I USING (customer = me())', t);
    END LOOP;
END $$;
```

A **policy** is a condition that PostgreSQL adds to every query on this table. `me()` reads a setting that our program makes at the start of each transaction:

```python
@contextmanager
def customer(self, customer: int) -> Iterator[psycopg.Connection]:
    """One transaction for one customer. `true` means that the setting ends with the transaction."""
    with self.pool.connection() as conn, conn.transaction():
        conn.execute("SELECT set_config('kiln.customer', %s, true)", [str(customer)])
        yield conn
```

If the program forgets to say who it is, `me()` is NULL. `customer = NULL` is never true, so it sees nothing at all. **The mistake leads to an empty page and not to somebody else's data.** That's how you want it: if in doubt, closed.

Three more things belong to it, and people often miss the first two:

- **`FORCE`.** Without it, the owner of a table isn't affected by its policies.
- **A role of its own.** A superuser is *never* affected, not even with `FORCE`. So the program logs in as `kiln_app`, and that's an ordinary role.
- **Few rights.** `kiln_app` can read and add entries. It has no right to change or delete one. An attacker who takes over the program doesn't have it either.

## Break it: four holes

`lab/leaks.py` builds four things that look harmless:

```text
$ python -m lab.leaks
1. A setting for the connection, and a pool. We asked for customer 1, and now we don't say who we are:
   customer 1: 2 rows
2. An ordinary view. Customer 1 asks:
   customer 1: 1 rows, customer 2: 1 rows
3. A new table, and nobody thought of the policy. Customer 1 asks:
   customer 1: 1 rows, customer 2: 1 rows
4. A name that has to be unique. Customer 1 can't see customer 2, but asks:
   nothing
   duplicate key value violates unique constraint "logins_email_key"
```

**1. The pool.** A connection pool lends the same connection to one person after the other. `SET` lasts until the connection is closed, and here it's never closed. So the next one is still customer 1. That's the reason for `true` in `set_config(..., true)`: the setting ends with the transaction.

**2. The view.** A view looks at the tables with the eyes of its **owner**, and that's a superuser here. `security_invoker` makes it look with the eyes of the person who asks.

**3. The new table.** It works, the tests are green, and nobody thinks of the policy.

**4. The unique name.** The policy hides the row, but not the fact that there is one. Customer 1 tries addresses and learns who is at another customer. So the customer belongs in `UNIQUE` too: `UNIQUE (customer, email)`.

## Step 4: a test for next year

The third hole can't be closed by being careful. So the test doesn't have a list of tables. It asks the catalog:

```python
def names(self) -> list[str]:
    """From the catalog and not from a list, so that a table that's added next year is tested too."""
    rows = self.admin.execute(
        "SELECT relname FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind IN ('r', 'v', 'm', 'p')"
    )
    return [name for (name,) in rows if name not in SHARED]

def test_everything_shows_a_customer_only_their_own(self):
    self.assertGreaterEqual(len(self.names()), 5)
    for name in self.names():
        for customer in 1, 2:
            with self.subTest(name=name, customer=customer), self.vault.customer(customer) as conn:
                rows = conn.execute(sql.SQL("SELECT DISTINCT customer FROM {}").format(sql.Identifier(name)))
                self.assertEqual(rows.fetchall(), [(customer,)])
```

Whoever adds a table and forgets the policy gets a red test, even if it's three years from now and they've never heard of this lesson. If a table really belongs to all, its name goes into `SHARED`, and somebody sees that in the review.

```text
$ python -m unittest 2>&1 | tail -3
Ran 7 tests in 0.541s

OK
```

## Step 5: what does it cost?

1,000 customers, a million entries, and the question "how many entries do I have?":

```text
$ python -m lab.speed
by hand, WHERE customer = 7                   0.50 ms
with the policy                               0.38 ms
with the policy, and a transaction each       0.89 ms
Aggregate  (cost=36.32..36.33 rows=1 width=8)
  ->  Index Only Scan using entries_pkey on entries  (cost=0.43..33.83 rows=994 width=0)
        Index Cond: (customer = (NULLIF(current_setting('kiln.customer'::text, true), ''::text))::integer)
```

The policy costs nothing that you could measure, because its condition is in the index: `Index Cond`. What you do see is the price of a transaction for each question. That's three trips to the server in place of one.

> [!WARNING]
> That's only so because the key begins with the customer. Without such an index, the policy means that every question reads the rows of all customers.

## Practice

**1.** An employee of the security company has to see the cases of three customers at once. How would you do it, without `BYPASSRLS`?

:::hint
What does the policy compare with?
:::

:::solution
Let the setting be a list:

```sql
CREATE FUNCTION mine() RETURNS int[] LANGUAGE sql STABLE
    RETURN string_to_array(nullif(current_setting('kiln.customers', true), ''), ',')::int[];
CREATE POLICY staff ON cases FOR SELECT USING (customer = ANY (mine()));
```

Several policies for one table are joined with `OR`. This one is `FOR SELECT` only, so employees read across customers but still write for exactly one.
:::

**2.** Who may set `kiln.customer`? What does that mean when an attacker can run any SQL as `kiln_app`?

:::answer
Everybody who's connected can set it. So the policy protects you from **mistakes** in the program, and not from somebody who runs SQL of their own: they just say that they're customer 2. Against that, only parameters in all queries help, so that nobody gets to run their own SQL. If you need more, give each customer a role of their own and use `current_user` in the policy.
:::

**3.** Customer 1 has two million entries, and all the others have a hundred each. What could go wrong?

:::answer
PostgreSQL makes one plan for "customer = something" and may keep it. The plan that's right for a hundred rows can be terrible for two million. Look at big customers separately with `EXPLAIN`, and if necessary set `plan_cache_mode = force_custom_plan`. In the end, the largest customer may get a partition of their own.
:::

## The files

:::solution compose.yml
```yaml
name: kiln
services:
  a:
    image: postgres:19
    environment: { POSTGRES_PASSWORD: dev }
    ports: ["127.0.0.1:5541:5432"]
```
:::

:::solution requirements.txt
```text
psycopg[binary,pool]>=3.2
```
:::

:::solution .gitignore
```text
.venv/
__pycache__/
*.jsonl
```
:::

:::solution changes/001-customers.sql
```sql
-- Every table that belongs to a customer begins its key with the customer.
CREATE TABLE customers (
    customer int PRIMARY KEY,
    name     text NOT NULL UNIQUE
);

CREATE TABLE people (
    customer int  NOT NULL REFERENCES customers,
    person   text NOT NULL,
    PRIMARY KEY (customer, person)
);

CREATE TABLE cases (
    customer int  NOT NULL REFERENCES customers,
    case_no  int  NOT NULL,
    title    text NOT NULL,
    open     bool NOT NULL DEFAULT true,
    PRIMARY KEY (customer, case_no)
);

CREATE TABLE entries (
    customer int         NOT NULL,
    case_no  int         NOT NULL,
    number   int         NOT NULL CHECK (number > 0),
    at       timestamptz NOT NULL DEFAULT clock_timestamp(),
    person   text        NOT NULL,
    what     text        NOT NULL,
    PRIMARY KEY (customer, case_no, number),
    FOREIGN KEY (customer, case_no) REFERENCES cases,
    FOREIGN KEY (customer, person) REFERENCES people
);

-- Who's asking? The program says so at the start of each transaction. If it forgets, the answer is NULL, and NULL finds nothing.
CREATE FUNCTION me() RETURNS int LANGUAGE sql STABLE
    RETURN nullif(current_setting('kiln.customer', true), '')::int;

DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['customers', 'people', 'cases', 'entries'] LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
        EXECUTE format('CREATE POLICY own ON %I USING (customer = me())', t);
    END LOOP;
END $$;

-- security_invoker: the view looks with the eyes of the person who asks, and not with those of its owner.
CREATE VIEW overview WITH (security_invoker) AS
    SELECT customer, case_no, title, open, count(number) AS entries, max(at) AS last
    FROM cases LEFT JOIN entries USING (customer, case_no)
    GROUP BY customer, case_no;

-- The program can read and add. It can't change or delete an entry, and it can't switch the policies off.
DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'kiln_app') THEN
        CREATE ROLE kiln_app LOGIN PASSWORD 'dev' NOSUPERUSER NOBYPASSRLS;
    END IF;
END $$;
GRANT SELECT ON customers, people, cases, entries, overview TO kiln_app;
GRANT INSERT ON people, cases, entries TO kiln_app;
GRANT UPDATE (open) ON cases TO kiln_app;
```
:::

`kilnvault/__init__.py` is empty.

:::solution kilnvault/__main__.py
```python
"""python -m kilnvault build | demo | show CUSTOMER [CASE]"""

import sys

from . import cases
from .db import Vault, build
from .demo import demo


def main(command: str = "", *args: str) -> None:
    match command, args:
        case "build", []:
            print("\n".join(build()) or "nothing to do")
        case "demo", []:
            demo()
        case "show", [customer, *case]:
            vault = Vault(size=1)
            with vault.customer(int(customer)) as conn:
                if case:
                    for number, at, person, what in cases.entries(conn, int(case[0])):
                        print(f"{number:>3}  {at:%H:%M:%S}  {person:8} {what}")
                else:
                    for number, title, is_open, entries in cases.overview(conn):
                        print(f"case {number}  {'open  ' if is_open else 'closed'}  {entries} entries  {title}")
            vault.close()
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution kilnvault/cases.py
```python
"""What people do with the vault. No function here mentions the customer in a WHERE, because it doesn't have to."""

import psycopg


def open_case(conn: psycopg.Connection, title: str) -> int:
    return conn.execute(
        """INSERT INTO cases (customer, case_no, title)
           SELECT me(), coalesce(max(case_no), 0) + 1, %s FROM cases RETURNING case_no""",
        [title],
    ).fetchone()[0]


def add_entry(conn: psycopg.Connection, case_no: int, person: str, what: str) -> int:
    return conn.execute(
        """INSERT INTO entries (customer, case_no, number, person, what)
           SELECT me(), %(case)s, coalesce(max(number), 0) + 1, %(person)s, %(what)s
           FROM entries WHERE case_no = %(case)s RETURNING number""",
        {"case": case_no, "person": person, "what": what},
    ).fetchone()[0]


def overview(conn: psycopg.Connection) -> list[tuple]:
    return conn.execute("SELECT case_no, title, open, entries FROM overview ORDER BY case_no").fetchall()


def entries(conn: psycopg.Connection, case_no: int) -> list[tuple]:
    return conn.execute(
        "SELECT number, at, person, what FROM entries WHERE case_no = %s ORDER BY number", [case_no]
    ).fetchall()
```
:::

:::solution kilnvault/db.py
```python
"""Connections. Nobody gets one without saying for which customer."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg_pool import ConnectionPool

ADMIN = os.environ.get("KILN_ADMIN", "postgresql://postgres:dev@127.0.0.1:5541/postgres")
APP = os.environ.get("KILN_APP", "postgresql://kiln_app:dev@127.0.0.1:5541/postgres")


class Vault:
    def __init__(self, url: str = APP, size: int = 8) -> None:
        self.pool = ConnectionPool(url, min_size=1, max_size=size, open=True)

    @contextmanager
    def customer(self, customer: int) -> Iterator[psycopg.Connection]:
        """One transaction for one customer. `true` means that the setting ends with the transaction."""
        with self.pool.connection() as conn, conn.transaction():
            conn.execute("SELECT set_config('kiln.customer', %s, true)", [str(customer)])
            yield conn

    def close(self) -> None:
        self.pool.close()


def build(url: str = ADMIN) -> list[str]:
    """Run the files in changes/ that haven't been run yet, all of them in one transaction."""
    done = []
    with psycopg.connect(url) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(4711)")
        conn.execute("CREATE TABLE IF NOT EXISTS changes (name text PRIMARY KEY, at timestamptz DEFAULT now())")
        have = {name for (name,) in conn.execute("SELECT name FROM changes")}
        for file in sorted(Path("changes").glob("*.sql")):
            if file.stem not in have:
                conn.execute(file.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO changes (name) VALUES (%s)", [file.stem])
                done.append(file.stem)
    return done


def wipe(url: str = ADMIN) -> None:
    with psycopg.connect(url) as conn:
        conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public; GRANT USAGE ON SCHEMA public TO public")
```
:::

:::solution kilnvault/demo.py
```python
"""Two customers, and a case for each."""

import psycopg

from . import cases
from .db import ADMIN, Vault

CUSTOMERS = {1: ("Northwind Clinic", ["ines", "tomas"]), 2: ("Harbor Bank", ["ines", "wren"])}


def demo() -> None:
    with psycopg.connect(ADMIN) as conn:
        for number, (name, people) in CUSTOMERS.items():
            conn.execute("INSERT INTO customers VALUES (%s, %s) ON CONFLICT DO NOTHING", [number, name])
            for person in people:
                conn.execute("INSERT INTO people VALUES (%s, %s) ON CONFLICT DO NOTHING", [number, person])
    vault = Vault()
    with vault.customer(1) as conn:
        case = cases.open_case(conn, "Ransom note on the x-ray computer")
        cases.add_entry(conn, case, "ines", "Took the computer off the network")
        cases.add_entry(conn, case, "tomas", "Saved the memory, 32 GB")
    with vault.customer(2) as conn:
        case = cases.open_case(conn, "Payment to an unknown account")
        cases.add_entry(conn, case, "wren", "Asked the other bank to stop it")
    vault.close()
```
:::

`tests/__init__.py` is empty.

:::solution tests/base.py
```python
"""A clean vault for each test, with two customers that have the same names in them."""

import unittest

import psycopg

from kilnvault.db import ADMIN, Vault, build, wipe


class Case(unittest.TestCase):
    def setUp(self) -> None:
        wipe()
        build()
        self.admin = psycopg.connect(ADMIN, autocommit=True)
        self.addCleanup(self.admin.close)
        self.vault = Vault()
        self.addCleanup(self.vault.close)
        for customer in 1, 2:
            self.admin.execute("INSERT INTO customers VALUES (%s, %s)", [customer, f"customer {customer}"])
            self.admin.execute("INSERT INTO people VALUES (%s, 'ines'), (%s, 'wren')", [customer, customer])
```
:::

:::solution tests/test_customers.py
```python
import psycopg
from psycopg import errors, sql

from kilnvault import cases
from kilnvault.db import APP

from .base import Case

# Tables and views that belong to nobody in particular. Everything else has to keep the customers apart.
SHARED = {"changes"}


class Customers(Case):
    def setUp(self) -> None:
        super().setUp()
        for customer in 1, 2:
            with self.vault.customer(customer) as conn:
                case = cases.open_case(conn, f"secret of {customer}")
                cases.add_entry(conn, case, "ines", f"entry of {customer}")

    def names(self) -> list[str]:
        """From the catalog and not from a list, so that a table that's added next year is tested too."""
        rows = self.admin.execute(
            "SELECT relname FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind IN ('r', 'v', 'm', 'p')"
        )
        return [name for (name,) in rows if name not in SHARED]

    def test_everything_shows_a_customer_only_their_own(self):
        self.assertGreaterEqual(len(self.names()), 5)
        for name in self.names():
            for customer in 1, 2:
                with self.subTest(name=name, customer=customer), self.vault.customer(customer) as conn:
                    rows = conn.execute(sql.SQL("SELECT DISTINCT customer FROM {}").format(sql.Identifier(name)))
                    self.assertEqual(rows.fetchall(), [(customer,)])

    def test_whoever_does_not_say_who_they_are_sees_nothing(self):
        with psycopg.connect(APP) as conn:
            for name in self.names():
                rows = conn.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(name)))
                self.assertEqual(rows.fetchone(), (0,), name)

    def test_nothing_is_left_in_the_connection(self):
        with self.vault.customer(1):
            pass
        with self.vault.pool.connection() as conn:
            self.assertEqual(conn.execute("SELECT me(), (SELECT count(*) FROM cases)").fetchone(), (None, 0))

    def test_nobody_can_write_for_somebody_else(self):
        with self.assertRaises(errors.InsufficientPrivilege), self.vault.customer(1) as conn:
            conn.execute("INSERT INTO cases (customer, case_no, title) VALUES (2, 99, 'planted')")

    def test_an_entry_cannot_name_a_person_of_another_customer(self):
        self.admin.execute("INSERT INTO people VALUES (2, 'only-at-2')")
        with self.assertRaises(errors.ForeignKeyViolation), self.vault.customer(1) as conn:
            cases.add_entry(conn, 1, "only-at-2", "x")

    def test_the_program_cannot_change_or_delete_an_entry(self):
        for text in "UPDATE entries SET what = 'x'", "DELETE FROM entries", "TRUNCATE entries":
            with self.subTest(text), self.assertRaises(errors.InsufficientPrivilege), self.vault.customer(1) as conn:
                conn.execute(text)

    def test_the_program_cannot_open_the_door_itself(self):
        for text in "ALTER TABLE entries DISABLE ROW LEVEL SECURITY", "SET ROLE postgres", "DROP POLICY own ON entries":
            with self.subTest(text), self.assertRaises(errors.InsufficientPrivilege), self.vault.customer(1) as conn:
                conn.execute(text)
```
:::

`lab/__init__.py` is empty.

:::solution lab/leaks.py
```python
"""Ways in which one customer sees the data of another. Each one looks harmless. python -m lab.leaks"""

import psycopg
from psycopg_pool import ConnectionPool

from kilnvault.db import ADMIN, APP, build, wipe
from kilnvault.demo import demo

wipe()
build()
demo()
admin = psycopg.connect(ADMIN, autocommit=True)


def seen(conn: psycopg.Connection, query: str) -> str:
    return ", ".join(f"customer {number}: {rows} rows" for number, rows in conn.execute(query)) or "nothing"


PER_CUSTOMER = "SELECT customer, count(*) FROM {} GROUP BY 1 ORDER BY 1"

print("1. A setting for the connection, and a pool. We asked for customer 1, and now we don't say who we are:")
with ConnectionPool(APP, min_size=1, max_size=1, open=True) as pool:
    with pool.connection() as conn:
        conn.execute("SELECT set_config('kiln.customer', '1', false)")
    with pool.connection() as conn:
        print("  ", seen(conn, PER_CUSTOMER.format("entries")))

print("2. An ordinary view. Customer 1 asks:")
admin.execute(
    "CREATE VIEW latest AS SELECT customer, case_no, max(at) FROM entries GROUP BY 1, 2; GRANT SELECT ON latest TO kiln_app"
)
with psycopg.connect(APP) as conn:
    conn.execute("SELECT set_config('kiln.customer', '1', false)")
    print("  ", seen(conn, PER_CUSTOMER.format("latest")))

print("3. A new table, and nobody thought of the policy. Customer 1 asks:")
admin.execute(
    "CREATE TABLE files (customer int, name text); INSERT INTO files VALUES (1, 'a'), (2, 'b'); GRANT SELECT ON files TO kiln_app"
)
with psycopg.connect(APP) as conn:
    conn.execute("SELECT set_config('kiln.customer', '1', false)")
    print("  ", seen(conn, PER_CUSTOMER.format("files")))

print("4. A name that has to be unique. Customer 1 can't see customer 2, but asks:")
admin.execute("CREATE TABLE logins (customer int, email text UNIQUE); ALTER TABLE logins ENABLE ROW LEVEL SECURITY")
admin.execute("CREATE POLICY own ON logins USING (customer = me()); GRANT SELECT, INSERT ON logins TO kiln_app")
admin.execute("INSERT INTO logins VALUES (2, 'wren@bank.example')")
with psycopg.connect(APP) as conn:
    conn.execute("SELECT set_config('kiln.customer', '1', false)")
    print("  ", seen(conn, PER_CUSTOMER.format("logins")))
    try:
        conn.execute("INSERT INTO logins VALUES (1, 'wren@bank.example')")
    except psycopg.Error as err:
        print("  ", str(err).splitlines()[0])
```
:::

:::solution lab/speed.py
```python
"""What do the policies cost? 1,000 customers and a million entries. python -m lab.speed"""

import statistics
import time

import psycopg

from kilnvault.db import ADMIN, Vault, build, wipe

wipe()
build()
with psycopg.connect(ADMIN, autocommit=True) as conn:
    conn.execute("INSERT INTO customers SELECT n, 'customer ' || n FROM generate_series(1, 1000) n")
    conn.execute("INSERT INTO people SELECT n, 'ines' FROM generate_series(1, 1000) n")
    conn.execute("INSERT INTO cases SELECT n, c, 'case' FROM generate_series(1, 1000) n, generate_series(1, 20) c")
    conn.execute("""INSERT INTO entries (customer, case_no, number, person, what)
                    SELECT n, c, e, 'ines', 'did something' FROM generate_series(1, 1000) n, generate_series(1, 20) c, generate_series(1, 50) e""")
    conn.execute("VACUUM ANALYZE")


def measure(name: str, ask) -> None:
    times = []
    for _ in range(300):
        start = time.perf_counter()
        ask()
        times.append((time.perf_counter() - start) * 1000)
    print(f"{name:42}{statistics.median(times):8.2f} ms")


vault = Vault()
with psycopg.connect(ADMIN, autocommit=True) as admin:
    measure(
        "by hand, WHERE customer = 7",
        lambda: admin.execute("SELECT count(*) FROM entries WHERE customer = 7").fetchone(),
    )
    with vault.customer(7) as conn:
        measure("with the policy", lambda: conn.execute("SELECT count(*) FROM entries").fetchone())

    def whole() -> None:
        with vault.customer(7) as conn:
            conn.execute("SELECT count(*) FROM entries").fetchone()

    measure("with the policy, and a transaction each", whole)
with vault.customer(7) as conn:
    print("\n".join(line for (line,) in conn.execute("EXPLAIN SELECT count(*) FROM entries")))
vault.close()
```
:::

## Self-check

> [!CHECK]
> - What does somebody see who forgets to say which customer they are?
> - Why does the program log in with a role of its own?
> - Which connection setting survives in a pool, and which one doesn't?
> - Why does the test ask the catalog for the names of the tables?

## Checkpoint

The customers can't see each other. But an entry is still just a row, and two people who write at the same time get in each other's way. In F4.2 the entries become a chain that shows every change.
