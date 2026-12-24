---
title: "F4.2: Promises, and a program that checks them"
group: "Level 4: Expert (kilnvault)"
summary: Number and seal the entries of a case so that every change shows, choose the right isolation level by breaking the wrong ones, and write a checker that compares what people were told with what's there.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, python, blue-team]
---
## What you'll build

From here on, kilnvault makes promises, and there's a program that checks them:

```text
$ python -m kilnvault check
all promises kept
looked at 3 entries in 2 cases
```

Now somebody with full rights changes a word in an old entry, "just quickly":

```text
postgres=# UPDATE entries SET what = 'Saved nothing' WHERE customer = 1 AND number = 2;
UPDATE 1
```
```text
$ python -m kilnvault check
customer 1, case 1, entry 2: doesn't fit its seal
looked at 3 entries in 2 cases
```

## What you'll learn

- A chain of hashes in a table
- What the isolation levels really let through, with numbers
- What to do when there's no answer
- Writing down a history, and checking it by machine

## Step 1: say what you promise

"The data is correct" can't be checked. These can:

1. The entries of a case are numbered 1, 2, 3, without a gap.
2. Each entry is sealed together with the one before. Whoever changes one breaks the seal.
3. What was confirmed is there, exactly once.
4. An open case always has at least one person who keeps it.

Everything in this level is about keeping these four, while more and more goes wrong.

## Step 2: the chain

```sql
CREATE FUNCTION seal(e entries, before bytea) RETURNS bytea LANGUAGE sql IMMUTABLE
    RETURN sha256(before || convert_to(
        e.customer || E'\n' || e.case_no || E'\n' || e.number || E'\n' ||
        (extract(epoch FROM e.at) * 1000000)::bigint || E'\n' || e.person || E'\n' || e.what, 'UTF8'));
```

`before` is the seal of the entry before. So the seal of entry 50 depends on all 49 before it. If somebody changes entry 7 and wants to hide it, they have to work out all seals again from 7 on, and also change `head` in the case.

> [!NOTE]
> Somebody with full rights on the server can do exactly that. The chain protects against mistakes and against people who don't have much time. To protect yourself against the administrator too, give the last seal to somebody else, for example in a daily mail to the customer. Then the whole chain is fixed by 64 characters that you don't control.

The database does the numbering and sealing itself, in a trigger. The program can't hand in a number at all, because it has no right to that column:

```sql
-- Whoever wants to add to this case waits here until the one before has finished.
SELECT * INTO c FROM cases WHERE (customer, case_no) = (NEW.customer, NEW.case_no) FOR UPDATE;
IF NOT FOUND THEN
    RAISE EXCEPTION 'no such case' USING ERRCODE = 'foreign_key_violation';
END IF;
-- The same entry again? This comes before the number is given out, or there'd be a gap.
IF EXISTS (SELECT FROM entries WHERE (customer, case_no, key) = (NEW.customer, NEW.case_no, NEW.key)) THEN
    RETURN NULL;
END IF;
IF NOT c.open THEN
    RAISE EXCEPTION 'case % is closed', NEW.case_no USING ERRCODE = 'KV001';
END IF;
NEW.number := c.last + 1;
NEW.at := clock_timestamp();
NEW.hash := seal(NEW, c.head);
UPDATE cases SET last = NEW.number, head = NEW.hash WHERE (customer, case_no) = (NEW.customer, NEW.case_no);
RETURN NEW;
```

## Break it: who gets number 5?

The obvious way to number is `max(number) + 1`. Eight people write 400 entries, and two people who keep the same case leave it at the same moment, after checking that the other one is still there:

```text
$ python -m lab.races
max + 1                            259 numbers given twice,   400 attempts,    359 ms
max + 1, REPEATABLE READ           261 numbers given twice,   400 attempts,    427 ms
max + 1, and a primary key           0 numbers given twice,  1130 attempts,  1,090 ms
max + 1, SERIALIZABLE                0 numbers given twice,  1124 attempts,  1,299 ms
our trigger with FOR UPDATE          0 numbers given twice,   400 attempts,    471 ms

READ COMMITTED     100 of 100 cases have no keeper any more, 0 times PostgreSQL said: try again
REPEATABLE READ    100 of 100 cases have no keeper any more, 0 times PostgreSQL said: try again
SERIALIZABLE         0 of 100 cases have no keeper any more, 100 times PostgreSQL said: try again
```

**The numbers.** Everybody reads the same maximum and adds one. `REPEATABLE READ` sounds as if it would help, and it doesn't: everybody has a picture that doesn't change, but it's the *same* picture. With a primary key, or with `SERIALIZABLE`, the second one is refused and has to try again. That's correct, and it takes almost three attempts for each entry.

Our trigger uses `FOR UPDATE`. Whoever comes second **waits** and then sees the right number. If you know that everybody wants the same thing, let them queue up.

**The keepers.** Here's the same trap in a form that a primary key can't catch. Each one changes *their own* row, so there's no conflict anywhere. Each check was right when it was made. And still, the case is left alone, in **every single one** of 100 attempts. This is called **write skew**.

`SERIALIZABLE` notices that both have read what the other one changed. It ends one of the two with "could not serialize access", and the program does that one again. The second time it sees the truth.

| Use | When |
|---|---|
| `FOR UPDATE` | you know the row that everybody wants |
| `SERIALIZABLE` and trying again | the rule is about rows that you only read, or that aren't there yet |

## Step 3: no answer

The program sends `COMMIT`, and then the line breaks. Was it stored? **There's no way of knowing.** `lab/wire.py` is a piece of wire that breaks exactly at that moment:

```text
$ python -m lab.unknown
an error means it failed         34 cuts:   0 entries twice,  34 told "failed" and stored all the same
try again                        24 cuts:  24 entries twice,   0 told "failed" and stored all the same
try again with the same key      35 cuts:   0 entries twice,   0 told "failed" and stored all the same
```

Those who believe an error lie to their users. Those who simply try again store it twice. What works is a **key** that the program chooses before the first attempt:

```python
def add_entry(conn: psycopg.Connection, case_no: int, person: str, what: str, key: uuid.UUID) -> int:
    """The number of the entry. With a key that has been here before, it's the number from back then."""
    new = conn.execute(
        """INSERT INTO entries (customer, case_no, key, person, what) VALUES (me(), %s, %s, %s, %s) RETURNING number""",
        [case_no, key, person, what],
    ).fetchone()
    return (new or conn.execute("SELECT number FROM entries WHERE key = %s", [key]).fetchone())[0]
```

And with that, `run` can try again as often as it likes:

```python
def run(self, customer: int, work: Callable, *args, strict: bool = False, patience: float = 10):
    """Do it, again and again if necessary. That's only allowed because all the work bears being done twice."""
    end, wait = time.monotonic() + patience, 0.01
    while True:
        try:
            with self.customer(customer, "SERIALIZABLE" if strict else "READ COMMITTED") as conn:
                return work(conn, *args)
        except (errors.SerializationFailure, errors.DeadlockDetected) as err:
            trouble = err  # PostgreSQL has undone everything and asks us to do it again
        except (psycopg.OperationalError, PoolTimeout) as err:
            trouble = err  # the connection is gone, and so is the answer
        if time.monotonic() > end:
            raise Unknown(str(trouble).strip()) from trouble
        time.sleep(wait * random.random())
        wait = min(wait * 2, 0.5)
```

If time runs out, it doesn't say "failed". It says `Unknown`. **"I don't know" is a proper answer**, and in this level it's the most important one.

> [!WARNING]
> The trigger looks for the key **before** it gives out a number. My first thought was `ON CONFLICT DO NOTHING`. But triggers run before the conflict is noticed. So the number would have been used up, and there'd be a gap in the chain, caused by the very thing that was meant to make it safe.

## Step 4: write down what people were told

How do you check promise 3 when eight people work at once and the lines keep breaking? You can't look at the database alone, because it doesn't know what it said to whom. So everybody keeps a diary:

```python
def note(self, op: str, customer: int, case: int, act, **more) -> None:
    """Do it, and write down when it was asked, when it was answered, and what."""
    line = {"op": op, "customer": customer, "case": case, **more, "from": time.monotonic()}
    try:
        line |= {"number": act(), "result": "ok"}
    except Unknown:
        line["result"] = "unknown"
    self.lines.append(line | {"to": time.monotonic()})
```

Each question has a moment when it was asked and one when it was answered. The checker then compares:

- **confirmed** means it has to be there, with this number, exactly once
- **unknown** means it may be there or not, but never twice
- if the answer to A came before B was even asked, B must have the higher number
- whoever reads must see at least everything that was confirmed before they asked

```python
for ops in by_case.values():
    ended, newest = sorted((op for op in ops if op["op"] == "add"), key=lambda op: op["to"]), 0
    for op in sorted(ops, key=lambda op: op["from"]):
        while ended and ended[0]["to"] < op["from"]:  # confirmed before this one was even asked
            newest = max(newest, ended.pop(0)["number"])
        if op["number"] < newest or op["op"] == "add" and op["number"] == newest:
            word = "old answer" if op["op"] == "read" else "wrong order"
```

The last two rules have a name: **linearizable**. It means that many servers and many people look from the outside like one single notebook, in which one thing is written after the other. For now that's easy, as we have only one server.

```text
$ python -m unittest 2>&1 | tail -3
Ran 20 tests in 4.461s

OK
```

The checker has tests of its own, with histories that are false on purpose. A checker that never complains looks exactly like a system without mistakes.

## Practice

**1.** `check.py` works out the seals in Python, although the database has a function for it. Isn't that the same thing twice?

:::answer
Yes, and on purpose. If the function in the database has a mistake, or if somebody changes it, a check that uses the same function would agree with it happily. Two versions that have nothing in common have to be wrong in the same way to fool you.
:::

**2.** Promise 4 could also be kept with a lock. How?

:::solution
Lock the case, because that's what both of them have in common:

```python
conn.execute("SELECT FROM cases WHERE case_no = %s FOR UPDATE", [case_no])
```

If that's the first line of `leave_case`, the second one waits, and then sees that they're alone. It works, but only as long as **everybody** who touches keepers does it. `SERIALIZABLE` doesn't need that everybody remembers a rule, only that everybody uses the level.
:::

**3.** Eight people add to the same case, and they wait for each other. How would you make it faster if one case had 10,000 entries per second?

:::answer
You can't, as long as each entry depends on the one before. That's the price of a chain: one after the other. What helps is many chains, one for each source in the case, and once a minute an entry that seals the ends of all of them together. Or you collect: 100 entries per transaction. Remember how much that brought in F2.1.
:::

## The files

:::solution changes/002-chain.sql
```sql
-- From here on, the database itself numbers the entries and chains them. The program can only hand in what happened.
ALTER TABLE cases ADD last int NOT NULL DEFAULT 0, ADD head bytea NOT NULL DEFAULT '\x';
ALTER TABLE people ADD CHECK (person !~ '\n');

CREATE TABLE keepers (
    customer int  NOT NULL,
    case_no  int  NOT NULL,
    person   text NOT NULL,
    PRIMARY KEY (customer, case_no, person),
    FOREIGN KEY (customer, case_no) REFERENCES cases,
    FOREIGN KEY (customer, person) REFERENCES people
);
ALTER TABLE keepers ENABLE ROW LEVEL SECURITY;
ALTER TABLE keepers FORCE ROW LEVEL SECURITY;
CREATE POLICY own ON keepers USING (customer = me());

-- The person has no line break in it, so nobody can move a piece of one field into the next and keep the hash.
CREATE FUNCTION seal(e entries, before bytea) RETURNS bytea LANGUAGE sql IMMUTABLE
    RETURN sha256(before || convert_to(
        e.customer || E'\n' || e.case_no || E'\n' || e.number || E'\n' ||
        (extract(epoch FROM e.at) * 1000000)::bigint || E'\n' || e.person || E'\n' || e.what, 'UTF8'));

ALTER TABLE entries ADD key uuid, ADD hash bytea;

-- What's there already gets its place in the chain, and nobody else may write in the meantime.
DO $$
DECLARE e entries; head bytea;
BEGIN
    LOCK TABLE entries, cases;
    FOR e IN SELECT * FROM entries ORDER BY customer, case_no, number LOOP
        SELECT cases.head INTO head FROM cases WHERE (customer, case_no) = (e.customer, e.case_no);
        UPDATE entries SET key = gen_random_uuid(), hash = seal(e, head)
        WHERE (customer, case_no, number) = (e.customer, e.case_no, e.number);
        UPDATE cases SET last = e.number, head = seal(e, cases.head) WHERE (customer, case_no) = (e.customer, e.case_no);
    END LOOP;
END $$;
ALTER TABLE entries ALTER key SET NOT NULL, ALTER hash SET NOT NULL, ADD UNIQUE (customer, key);

-- Runs with the rights of its owner, whom the policies don't stop. So it has to check the customer by itself.
CREATE FUNCTION link() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE c cases;
BEGIN
    IF NEW.customer IS DISTINCT FROM me() THEN
        RAISE EXCEPTION 'this is not your case' USING ERRCODE = 'insufficient_privilege';
    END IF;
    -- Whoever wants to add to this case waits here until the one before has finished.
    SELECT * INTO c FROM cases WHERE (customer, case_no) = (NEW.customer, NEW.case_no) FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'no such case' USING ERRCODE = 'foreign_key_violation';
    END IF;
    -- The same entry again? This comes before the number is given out, or there'd be a gap.
    IF EXISTS (SELECT FROM entries WHERE (customer, case_no, key) = (NEW.customer, NEW.case_no, NEW.key)) THEN
        RETURN NULL;
    END IF;
    IF NOT c.open THEN
        RAISE EXCEPTION 'case % is closed', NEW.case_no USING ERRCODE = 'KV001';
    END IF;
    NEW.number := c.last + 1;
    NEW.at := clock_timestamp();
    NEW.hash := seal(NEW, c.head);
    UPDATE cases SET last = NEW.number, head = NEW.hash WHERE (customer, case_no) = (NEW.customer, NEW.case_no);
    RETURN NEW;
END $$;
CREATE TRIGGER link BEFORE INSERT ON entries FOR EACH ROW EXECUTE FUNCTION link();

REVOKE INSERT ON cases, entries FROM kiln_app;
GRANT INSERT (customer, case_no, title) ON cases TO kiln_app;
GRANT INSERT (customer, case_no, key, person, what) ON entries TO kiln_app;
GRANT SELECT, INSERT, DELETE ON keepers TO kiln_app;
```
:::

:::solution kilnvault/__main__.py
```python
"""python -m kilnvault build | demo | show CUSTOMER [CASE] | check [HISTORY.jsonl]"""

import sys

from . import cases, check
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
        case "check", [] | [_]:
            sys.exit(check.main(*args))
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution kilnvault/cases.py
```python
"""What people do with the vault. Each function runs in one transaction, and may run more than once."""

import uuid

import psycopg


class OnlyKeeper(Exception):
    """An open case always has somebody who's responsible for it."""


def open_case(conn: psycopg.Connection, title: str, keepers: list[str]) -> int:
    number = conn.execute(
        """INSERT INTO cases (customer, case_no, title)
           SELECT me(), coalesce(max(case_no), 0) + 1, %s FROM cases RETURNING case_no""",
        [title],
    ).fetchone()[0]
    for person in keepers:
        conn.execute("INSERT INTO keepers VALUES (me(), %s, %s)", [number, person])
    return number


def add_entry(conn: psycopg.Connection, case_no: int, person: str, what: str, key: uuid.UUID) -> int:
    """The number of the entry. With a key that has been here before, it's the number from back then."""
    new = conn.execute(
        """INSERT INTO entries (customer, case_no, key, person, what) VALUES (me(), %s, %s, %s, %s) RETURNING number""",
        [case_no, key, person, what],
    ).fetchone()
    return (new or conn.execute("SELECT number FROM entries WHERE key = %s", [key]).fetchone())[0]


def leave_case(conn: psycopg.Connection, case_no: int, person: str) -> None:
    """Needs SERIALIZABLE: two people who leave at the same moment each see the other one still there."""
    others = conn.execute(
        "SELECT count(*) FROM keepers WHERE case_no = %s AND person <> %s", [case_no, person]
    ).fetchone()[0]
    if not others:
        raise OnlyKeeper(f"{person} is the only keeper of case {case_no}")
    conn.execute("DELETE FROM keepers WHERE case_no = %s AND person = %s", [case_no, person])


def overview(conn: psycopg.Connection) -> list[tuple]:
    return conn.execute("SELECT case_no, title, open, entries FROM overview ORDER BY case_no").fetchall()


def entries(conn: psycopg.Connection, case_no: int) -> list[tuple]:
    return conn.execute(
        "SELECT number, at, person, what FROM entries WHERE case_no = %s ORDER BY number", [case_no]
    ).fetchall()
```
:::

:::solution kilnvault/check.py
```python
"""Did we keep our promises? This reads everything from the database and trusts nothing that's calculated there."""

import hashlib
import json
from datetime import datetime, timedelta, timezone

import psycopg

from .db import ADMIN

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def seal(before: bytes, customer: int, case_no: int, number: int, at: datetime, person: str, what: str) -> bytes:
    """The same as seal() in the database, written a second time."""
    micros = (at - EPOCH) // timedelta(microseconds=1)
    return hashlib.sha256(before + f"{customer}\n{case_no}\n{number}\n{micros}\n{person}\n{what}".encode()).digest()


def chains(conn: psycopg.Connection) -> list[str]:
    """Each case: 1, 2, 3 without a gap, and each entry sealed together with the one before."""
    bad = []
    ends = {
        (c, n): (last, head) for c, n, last, head in conn.execute("SELECT customer, case_no, last, head FROM cases")
    }
    now: dict[tuple, tuple] = dict.fromkeys(ends, (0, b""))
    for customer, case_no, number, at, person, what, stored in conn.execute(
        "SELECT customer, case_no, number, at, person, what, hash FROM entries ORDER BY customer, case_no, number"
    ):
        place, (last, head) = f"customer {customer}, case {case_no}, entry {number}", now[customer, case_no]
        if number != last + 1:
            bad.append(f"{place}: comes after entry {last}")
        elif stored != seal(head, customer, case_no, number, at, person, what):
            bad.append(f"{place}: doesn't fit its seal")
        now[customer, case_no] = number, stored
    bad += [
        f"customer {c}, case {n}: ends at entry {now[c, n][0]}, and should end at {ends[c, n][0]}"
        for c, n in ends
        if now[c, n] != ends[c, n]
    ]
    bad += [
        f"customer {c}, case {n}: open, and nobody keeps it"
        for c, n in conn.execute(
            "SELECT customer, case_no FROM cases WHERE open AND NOT EXISTS (SELECT FROM keepers k WHERE (k.customer, k.case_no) = (cases.customer, cases.case_no))"
        )
    ]
    return bad


def promises(conn: psycopg.Connection, history: list[dict]) -> list[str]:
    """What the people were told, against what's there. `from` and `to` are the moments of the question and of the answer."""
    bad = []
    there = {
        (customer, str(key)): (case_no, number)
        for customer, key, case_no, number in conn.execute("SELECT customer, key, case_no, number FROM entries")
    }
    texts: dict[tuple, int] = {}
    for customer, what in conn.execute("SELECT customer, what FROM entries"):
        texts[customer, what] = texts.get((customer, what), 0) + 1
    adds = [op for op in history if op["op"] == "add"]
    for op in adds:
        name, found = f"{op['what']!r} of customer {op['customer']}", there.get((op["customer"], op["key"]))
        if op["result"] == "ok" and found != (op["case"], op["number"]):
            bad.append(f"lost: {name} was confirmed as entry {op['number']} of case {op['case']}, and there is {found}")
        if texts.get((op["customer"], op["what"]), 0) > 1:
            bad.append(f"twice: {name}")
    by_case: dict[tuple, list[dict]] = {}
    for op in history:
        if op["result"] == "ok":
            by_case.setdefault((op["customer"], op["case"]), []).append(op)
    for ops in by_case.values():
        ended, newest = sorted((op for op in ops if op["op"] == "add"), key=lambda op: op["to"]), 0
        for op in sorted(ops, key=lambda op: op["from"]):
            while ended and ended[0]["to"] < op["from"]:  # confirmed before this one was even asked
                newest = max(newest, ended.pop(0)["number"])
            if op["number"] < newest or op["op"] == "add" and op["number"] == newest:
                word = "old answer" if op["op"] == "read" else "wrong order"
                bad.append(
                    f"{word}: customer {op['customer']}, case {op['case']}: {op['number']}, after {newest} was confirmed"
                )
    return bad


def main(file: str = "") -> bool:
    history = [json.loads(line) for line in open(file, encoding="utf-8")] if file else []
    with psycopg.connect(ADMIN) as conn:
        bad = chains(conn) + promises(conn, history)
        entries, cases = conn.execute("SELECT (SELECT count(*) FROM entries), (SELECT count(*) FROM cases)").fetchone()
    print("\n".join(bad[:10] + ([f"... and {len(bad) - 10} more"] if len(bad) > 10 else [])) or "all promises kept")
    results = [op["result"] for op in history]
    told = f", and {results.count('ok'):,} confirmed and {results.count('unknown')} unknown answers" if file else ""
    print(f"looked at {entries:,} entries in {cases:,} cases{told}")
    return bool(bad)
```
:::

:::solution kilnvault/db.py
```python
"""Connections. Nobody gets one without saying for which customer."""

import logging
import os
import random
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg import errors
from psycopg_pool import ConnectionPool, PoolTimeout

ADMIN = os.environ.get("KILN_ADMIN", "postgresql://postgres:dev@127.0.0.1:5541/postgres")
APP = os.environ.get("KILN_APP", "postgresql://kiln_app:dev@127.0.0.1:5541/postgres")

logging.getLogger("psycopg.pool").setLevel(logging.CRITICAL)  # lost connections are our daily bread here


class Unknown(Exception):
    """No answer in time. It may have happened, and it may not."""


class Vault:
    def __init__(self, url: str = APP, size: int = 8) -> None:
        self.pool = ConnectionPool(url, min_size=1, max_size=size, open=True, timeout=1)

    def run(self, customer: int, work: Callable, *args, strict: bool = False, patience: float = 10):
        """Do it, again and again if necessary. That's only allowed because all the work bears being done twice."""
        end, wait = time.monotonic() + patience, 0.01
        while True:
            try:
                with self.customer(customer, "SERIALIZABLE" if strict else "READ COMMITTED") as conn:
                    return work(conn, *args)
            except (errors.SerializationFailure, errors.DeadlockDetected) as err:
                trouble = err  # PostgreSQL has undone everything and asks us to do it again
            except (psycopg.OperationalError, PoolTimeout) as err:
                trouble = err  # the connection is gone, and so is the answer
            if time.monotonic() > end:
                raise Unknown(str(trouble).strip()) from trouble
            time.sleep(wait * random.random())
            wait = min(wait * 2, 0.5)

    @contextmanager
    def customer(self, customer: int, level: str = "READ COMMITTED") -> Iterator[psycopg.Connection]:
        """One transaction for one customer. `true` means that the setting ends with the transaction."""
        with self.pool.connection() as conn, conn.transaction():
            conn.execute(f"SET TRANSACTION ISOLATION LEVEL {level}")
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

import uuid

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
    for customer, title, entries in (
        (
            1,
            "Ransom note on the x-ray computer",
            [("ines", "Took the computer off the network"), ("tomas", "Saved the memory, 32 GB")],
        ),
        (2, "Payment to an unknown account", [("wren", "Asked the other bank to stop it")]),
    ):
        with vault.customer(customer) as conn:
            case = cases.open_case(conn, title, CUSTOMERS[customer][1])
            for person, what in entries:
                cases.add_entry(conn, case, person, what, uuid.uuid4())
    vault.close()
```
:::

:::solution kilnvault/work.py
```python
"""Many people at once, and a record of everything they were told."""

import json
import random
import threading
import time
import uuid

from . import cases
from .db import Unknown, Vault


class History:
    def __init__(self) -> None:
        self.lines: list[dict] = []

    def note(self, op: str, customer: int, case: int, act, **more) -> None:
        """Do it, and write down when it was asked, when it was answered, and what."""
        line = {"op": op, "customer": customer, "case": case, **more, "from": time.monotonic()}
        try:
            line |= {"number": act(), "result": "ok"}
        except Unknown:
            line["result"] = "unknown"
        self.lines.append(line | {"to": time.monotonic()})

    def save(self, file: str) -> None:
        with open(file, "w", encoding="utf-8") as out:
            out.writelines(json.dumps(line) + "\n" for line in self.lines)


def last(conn, case_no: int) -> int:
    return conn.execute("SELECT last FROM cases WHERE case_no = %s", [case_no]).fetchone()[0]


def person(vault: Vault, history: History, number: int, stop: threading.Event, customers: int, each: int) -> None:
    dice, count = random.Random(number), 0
    while not stop.is_set():
        customer, case = dice.randint(1, customers), dice.randint(1, each)
        if dice.random() < 0.3:
            history.note("read", customer, case, lambda: vault.run(customer, last, case))
            continue
        count += 1
        key = uuid.uuid4()
        what = f"person {number}, entry {count} ({key.hex[:8]})"
        history.note(
            "add",
            customer,
            case,
            lambda: vault.run(customer, cases.add_entry, case, "ines", what, key),
            what=what,
            key=str(key),
        )


def work(vault: Vault, seconds: float, people: int = 8, customers: int = 3, each: int = 2, during=None) -> History:
    """`during` runs in the meantime. That's the place for accidents."""
    history, stop = History(), threading.Event()
    threads = [
        threading.Thread(target=person, args=(vault, history, n, stop, customers, each), daemon=True)
        for n in range(people)
    ]
    for thread in threads:
        thread.start()
    start = time.monotonic()
    if during:
        during()
    time.sleep(max(0, seconds - (time.monotonic() - start)))
    stop.set()
    for thread in threads:
        thread.join()
    return history
```
:::

:::solution tests/test_chain.py
```python
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

import psycopg

from kilnvault import cases
from kilnvault.check import chains, promises
from kilnvault.db import ADMIN, APP, Vault
from kilnvault.work import work
from lab.wire import Wire

from .base import Case


class Chain(Case):
    def setUp(self) -> None:
        super().setUp()
        for customer in 1, 2:
            self.vault.run(customer, cases.open_case, "case", ["ines", "wren"])

    def add(self, what: str, key: uuid.UUID | None = None, customer: int = 1) -> int:
        return self.vault.run(customer, cases.add_entry, 1, "ines", what, key or uuid.uuid4())

    def test_numbers_without_gaps_and_a_chain_that_fits(self):
        with ThreadPoolExecutor(8) as pool:
            got = list(pool.map(lambda n: self.add(f"{n}"), range(80)))
        self.assertEqual(sorted(got), list(range(1, 81)))
        self.assertEqual(chains(self.admin), [])

    def test_the_same_key_gives_the_same_number_and_no_gap(self):
        key = uuid.uuid4()
        self.assertEqual([self.add("a", key), self.add("a", key), self.add("b")], [1, 1, 2])
        with ThreadPoolExecutor(8) as pool:
            self.assertEqual(set(pool.map(lambda _: self.add("c", key), range(16))), {1})
        self.assertEqual(chains(self.admin), [])

    def test_even_the_administrator_leaves_traces(self):
        for n in range(4):
            self.add(f"{n}")
        for text, trace in (
            ("UPDATE entries SET what = 'nothing happened' WHERE number = 2", "entry 2: doesn't fit its seal"),
            ("UPDATE entries SET at = at - interval '1 hour' WHERE number = 3", "entry 3: doesn't fit its seal"),
            ("DELETE FROM entries WHERE number = 2", "entry 3: comes after entry 1"),
            ("DELETE FROM entries WHERE number = 4", "ends at entry 3, and should end at 4"),
        ):
            with self.subTest(text), psycopg.connect(ADMIN) as conn:
                conn.execute(text)
                self.assertIn(trace, chains(conn)[0])
                conn.rollback()

    def test_a_closed_case_takes_nothing_new_but_still_answers(self):
        key = uuid.uuid4()
        self.add("a", key)
        with self.vault.customer(1) as conn:
            conn.execute("UPDATE cases SET open = false")
        with self.assertRaisesRegex(psycopg.Error, "closed"):
            self.add("b")
        self.assertEqual(self.add("a", key), 1)

    def test_one_keeper_always_stays(self):
        for _ in range(10):
            together, left = threading.Barrier(2), []

            def leave(person: str) -> None:
                together.wait()
                try:
                    self.vault.run(2, cases.leave_case, 1, person, strict=True)
                    left.append(person)
                except cases.OnlyKeeper:
                    pass

            with ThreadPoolExecutor(2) as pool:
                list(pool.map(leave, ["ines", "wren"]))
            self.assertEqual(len(left), 1)
            self.admin.execute("INSERT INTO keepers VALUES (2, 1, %s)", left)

    def test_a_broken_wire_loses_and_doubles_nothing(self):
        self.vault.run(1, cases.open_case, "case", ["ines"])
        self.vault.run(2, cases.open_case, "case", ["ines"])
        with self.admin.cursor() as cursor:
            port = cursor.connection.info.port
        wire = Wire(0, port, 0.2)
        vault = Vault(APP.replace(str(port), str(wire.listener.getsockname()[1])))
        history = work(vault, 2, customers=2)
        vault.close()
        self.assertGreater(wire.cuts, 5)
        self.assertEqual(chains(self.admin) + promises(self.admin, history.lines), [])


class Checker(Case):
    """Does the checker find what it's there for? A history that isn't true, and one that is."""

    def setUp(self) -> None:
        super().setUp()
        self.vault.run(1, cases.open_case, "case", ["ines"])
        self.keys = [str(uuid.uuid4()) for _ in range(3)]
        for n, key in enumerate(self.keys, 1):
            self.vault.run(1, cases.add_entry, 1, "ines", f"entry {n}", key)

    def add(self, n: int, start: float, end: float, result: str = "ok", **more) -> dict:
        line = {"op": "add", "customer": 1, "case": 1, "what": f"entry {n}", "key": self.keys[n - 1], "number": n}
        return line | {"from": start, "to": end, "result": result} | more

    def read(self, number: int, start: float, end: float) -> dict:
        return {"op": "read", "customer": 1, "case": 1, "number": number, "from": start, "to": end, "result": "ok"}

    def test_a_true_history(self):
        history = [self.add(1, 0, 1), self.add(3, 2, 5), self.add(2, 2, 4), self.read(1, 2, 3), self.read(3, 6, 7)]
        self.assertEqual(promises(self.admin, history), [])

    def test_lost(self):
        history = [self.add(1, 0, 1, key=str(uuid.uuid4()))]
        self.assertIn("lost", promises(self.admin, history)[0])

    def test_unknown_may_be_there_or_not(self):
        history = [self.add(1, 0, 1, "unknown"), self.add(2, 0, 1, "unknown", key=str(uuid.uuid4()), what="x")]
        self.assertEqual(promises(self.admin, history), [])

    def test_old_answer(self):
        self.assertIn("old answer", promises(self.admin, [self.add(2, 0, 1), self.read(1, 2, 3)])[0])

    def test_wrong_order(self):
        self.assertIn("wrong order", promises(self.admin, [self.add(3, 0, 1), self.add(2, 2, 3)])[0])

    def test_twice(self):
        self.vault.run(1, cases.add_entry, 1, "ines", "entry 1", uuid.uuid4())
        self.assertIn("twice", promises(self.admin, [self.add(1, 0, 1)])[0])
```
:::

:::solution tests/test_customers.py
```python
import uuid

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
                case = cases.open_case(conn, f"secret of {customer}", ["ines"])
                cases.add_entry(conn, case, "ines", f"entry of {customer}", uuid.uuid4())

    def names(self) -> list[str]:
        """From the catalog and not from a list, so that a table that's added next year is tested too."""
        rows = self.admin.execute(
            "SELECT relname FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind IN ('r', 'v', 'm', 'p')"
        )
        return [name for (name,) in rows if name not in SHARED]

    def test_everything_shows_a_customer_only_their_own(self):
        self.assertGreaterEqual(len(self.names()), 6)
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

    def test_the_trigger_does_not_open_a_side_door(self):
        with self.assertRaises(errors.InsufficientPrivilege), self.vault.customer(1) as conn:
            conn.execute(
                "INSERT INTO entries (customer, case_no, key, person, what) VALUES (2, 1, %s, 'ines', 'planted')",
                [uuid.uuid4()],
            )

    def test_an_entry_cannot_name_a_person_of_another_customer(self):
        self.admin.execute("INSERT INTO people VALUES (2, 'only-at-2')")
        with self.assertRaises(errors.ForeignKeyViolation), self.vault.customer(1) as conn:
            cases.add_entry(conn, 1, "only-at-2", "x", uuid.uuid4())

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

:::solution lab/races.py
```python
"""Eight people and one case. Who gets which number? And: two keepers leave at the same moment. python -m lab.races"""

import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import psycopg
from psycopg import errors

from kilnvault import cases
from kilnvault.db import ADMIN

from .start import fresh

NAIVE = "INSERT INTO plain SELECT coalesce(max(number), 0) + 1, %s FROM plain"


def numbers(name: str, index: str, level: str) -> None:
    """400 entries by eight people, with max(number) + 1."""
    with psycopg.connect(ADMIN, autocommit=True) as conn:
        conn.execute(f"DROP TABLE IF EXISTS plain; CREATE TABLE plain (number int {index}, what text)")
    tries = []

    def one(n: int) -> None:
        with psycopg.connect(ADMIN, autocommit=True) as conn:
            for k in range(50):
                while True:
                    tries.append(1)
                    try:
                        with conn.transaction():
                            conn.execute(f"SET TRANSACTION ISOLATION LEVEL {level}")
                            conn.execute(NAIVE, [f"{n} {k}"])
                        break
                    except (errors.UniqueViolation, errors.SerializationFailure):
                        pass

    start = time.perf_counter()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(one, range(8)))
    took = time.perf_counter() - start
    with psycopg.connect(ADMIN) as conn:
        double = conn.execute("SELECT count(*) - count(DISTINCT number) FROM plain").fetchone()[0]
    print(f"{name:34}{double:>4} numbers given twice, {len(tries):>5} attempts, {took * 1000:>6,.0f} ms")


def locked() -> None:
    vault, start = fresh(1, 1), time.perf_counter()
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda n: vault.run(1, cases.add_entry, 1, "ines", f"{n}", uuid.uuid4()), range(400)))
    took = time.perf_counter() - start
    print(
        f"{'our trigger with FOR UPDATE':34}{400 - len(set(got)):>4} numbers given twice,   400 attempts, {took * 1000:>6,.0f} ms"
    )
    vault.close()


def leaving(level: str) -> None:
    """100 cases with two keepers each. Both leave at the same moment, and each one looks first whether the other is there."""
    vault, together, refused = fresh(1, 100), threading.Barrier(2), []

    def leave(case: int, person: str) -> None:
        together.wait()
        try:
            with vault.customer(1, level) as conn:
                cases.leave_case(conn, case, person)
        except (cases.OnlyKeeper, errors.SerializationFailure) as err:
            refused.append(type(err).__name__)

    with ThreadPoolExecutor(2) as pool:
        for case in range(1, 101):
            list(pool.map(leave, [case, case], ["ines", "wren"]))
    with psycopg.connect(ADMIN) as conn:
        alone = conn.execute("SELECT 100 - count(DISTINCT case_no) FROM keepers").fetchone()[0]
    again = refused.count("SerializationFailure")
    print(f"{level:18}{alone:>4} of 100 cases have no keeper any more, {again} times PostgreSQL said: try again")
    vault.close()


if __name__ == "__main__":
    numbers("max + 1", "", "READ COMMITTED")
    numbers("max + 1, REPEATABLE READ", "", "REPEATABLE READ")
    numbers("max + 1, and a primary key", "PRIMARY KEY", "READ COMMITTED")
    numbers("max + 1, SERIALIZABLE", "", "SERIALIZABLE")
    locked()
    print()
    for level in "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE":
        leaving(level)
```
:::

:::solution lab/start.py
```python
"""A clean vault with a few customers, for the experiments."""

import psycopg

from kilnvault import cases
from kilnvault.db import ADMIN, Vault, build, wipe


def fresh(customers: int = 3, each: int = 2) -> Vault:
    wipe()
    build()
    with psycopg.connect(ADMIN) as conn:
        for customer in range(1, customers + 1):
            conn.execute("INSERT INTO customers VALUES (%s, %s)", [customer, f"customer {customer}"])
            conn.execute("INSERT INTO people VALUES (%s, 'ines'), (%s, 'wren')", [customer, customer])
    vault = Vault()
    for customer in range(1, customers + 1):
        for _ in range(each):
            vault.run(customer, cases.open_case, "a case", ["ines", "wren"])
    return vault
```
:::

:::solution lab/unknown.py
```python
"""The wire breaks right after a COMMIT. What does the program do without an answer? python -m lab.unknown"""

import uuid

import psycopg

from kilnvault import cases
from kilnvault.db import ADMIN, APP, Vault

from .start import fresh
from .wire import Wire

wire = Wire(5599, 5541, 0.1)


def try_it(name: str, send) -> None:
    fresh(1, 1).close()
    vault, told, before = Vault(APP.replace("5541", "5599"), size=1), [], wire.cuts
    for n in range(300):
        key, what = str(uuid.uuid4()), f"entry {n}"
        ok = send(vault, what, key)
        told.append(
            {"op": "add", "customer": 1, "case": 1, "what": what, "key": key, "result": "ok" if ok else "failed"}
        )
    vault.close()
    with psycopg.connect(ADMIN) as conn:
        texts = [what for (what,) in conn.execute("SELECT what FROM entries")]
    wrong = sum(op["result"] == "failed" and op["what"] in texts for op in told)
    print(
        f'{name:32}{wire.cuts - before:>3} cuts: {len(texts) - len(set(texts)):>3} entries twice, {wrong:>3} told "failed" and stored all the same'
    )


def gives_up(vault: Vault, what: str, key: str) -> bool:
    try:
        with vault.customer(1) as conn:
            cases.add_entry(conn, 1, "ines", what, key)
        return True
    except psycopg.OperationalError:
        return False


def again(vault: Vault, what: str, key: str) -> bool:
    while not gives_up(vault, what, str(uuid.uuid4())):
        pass
    return True


try_it("an error means it failed", gives_up)
try_it("try again", again)
try_it("try again with the same key", lambda vault, what, key: vault.run(1, cases.add_entry, 1, "ines", what, key))
```
:::

:::solution lab/wire.py
```python
"""A piece of wire between the program and the database that breaks at the worst moment: right after a COMMIT went through."""

import random
import socket
import threading


class Wire:
    def __init__(self, port: int, to: int, chance: float) -> None:
        self.to, self.chance, self.cuts, self.dice = to, chance, 0, random.Random(1)
        self.listener = socket.create_server(("127.0.0.1", port))
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self) -> None:
        while True:
            client, _ = self.listener.accept()
            threading.Thread(target=self.connect, args=(client,), daemon=True).start()

    def connect(self, client: socket.socket) -> None:
        with client, socket.create_connection(("127.0.0.1", self.to)) as server:
            back = threading.Thread(target=self.carry, args=(server, client), daemon=True)
            back.start()
            self.carry(client, server, asking=True)
            back.join()
            while server.recv(65536):  # whoever hangs up without listening to the end may tear down the COMMIT too
                pass

    def carry(self, source: socket.socket, target: socket.socket, asking: bool = False) -> None:
        try:
            while data := source.recv(65536):
                if asking and b"COMMIT\0" in data and self.dice.random() < self.chance:
                    self.cuts += 1
                    source.shutdown(socket.SHUT_RDWR)  # the program hears nothing more
                    target.sendall(data)  # and the database gets its COMMIT all the same
                    break
                target.sendall(data)
            target.shutdown(socket.SHUT_WR)
        except OSError:
            pass
```
:::

## Self-check

> [!CHECK]
> - Why doesn't `REPEATABLE READ` help against two equal numbers?
> - What's write skew, and why doesn't a primary key find it?
> - Which three things can be true after an error during `COMMIT`?
> - What does the checker know that the database doesn't?

## Checkpoint

One server keeps its promises, even when lines break and people race. But it's one server, with one disk. In F4.3 there are three.
