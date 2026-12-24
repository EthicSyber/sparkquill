---
title: "F2.4: Change it while it's in use"
group: "Level 2: Running (smokebell)"
summary: Add a column, a rule and an index to a table with ten million rows while sensors go on writing, and measure how long the unluckiest one has to wait.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, python]
---
## What you'll build

A deploy that changes a table of ten million events, while eight sensors write to it all the time and somebody reads a long report:

```text
004_severity_todo.sql  11.8 s
005_severity_fill.sql  238.0 s
006_severity_rule.sql  0.0 s
007_severity_check.sql  1.5 s
008_severity_not_null.sql  0.0 s
009_severity_tidy.sql  0.1 s
010_events_taken_in.sql  6.0 s
python -m smokebell deploy finish                took 257.8 s   longest wait of a sensor   0.39 s
```

It took more than four minutes, and no sensor ever waited for even half a second. Done the usual way, steps like these stop everybody for seconds, and some for much longer.

## What you'll learn

- Locks, and the line that forms in front of them
- Which changes are harmless, and which ones only look it
- Three steps for every change: add, fill, tighten
- Deploying while the old version is still running

## Break it: the usual way

Level 1 could simply change its tables at night. Here there's no night. `lab/in_use.py` lets eight sensors write, makes one change after the other, and writes down how long the unluckiest sensor had to wait:

```text
$ python -m lab.in_use
nothing special                                  took   5.0 s   longest wait of a sensor   0.06 s
ADD COLUMN, while a report reads                 took   5.0 s   longest wait of a sensor   4.71 s
CREATE INDEX                                     took   3.5 s   longest wait of a sensor   3.47 s
ADD CONSTRAINT ... CHECK                         took   0.7 s   longest wait of a sensor   0.70 s
ALTER COLUMN ... TYPE                            took  19.6 s   longest wait of a sensor  19.23 s
```

This runs for about ten minutes. `python -m lab.in_use 1` does it with one million events and is much quicker.

Look at the second line, because it's the one that surprises people. Adding a column changes no row at all, and takes a millisecond. So why did the sensors wait for almost five seconds?

## Step 1: the line in front of the lock

Every statement takes a lock on the tables it uses. Most of them get along:

| Statement | Reading goes on? | Writing goes on? |
|---|---|---|
| `SELECT` | yes | yes |
| `INSERT`, `UPDATE`, `DELETE` | yes | yes |
| `CREATE INDEX CONCURRENTLY`, `VALIDATE CONSTRAINT`, `VACUUM` | yes | yes |
| `CREATE INDEX` | yes | **no** |
| most of `ALTER TABLE` | **no** | **no** |

`ALTER TABLE` gets along with nobody, so it waits until the report is done. And locks are handed out in order. Everyone who comes after it has to stand in line behind it:

```text
report        reads for 5 seconds
ALTER TABLE   waits for the report
sensor 1      waits for ALTER TABLE
sensor 2      waits for ALTER TABLE
```

The report wouldn't have disturbed the sensors. The change wouldn't have, either. **Together they stop everything.** It's why a change can go well a hundred times and then take the whole site down.

The cure is to wait only briefly, and then to leave the line:

```python
def run_patiently(conn: psycopg.Connection, path: Path, tries: int = 100) -> None:
    """Ask for the lock, but not for long: whoever comes after us in the line would have to wait too."""
    for left in reversed(range(tries)):
        try:
            with conn.transaction():
                conn.execute("SET LOCAL lock_timeout = '100ms'")
                conn.execute(path.read_text())
                note(conn, path)
            return
        except psycopg.errors.LockNotAvailable:
            if not left:
                raise
            time.sleep(random.uniform(0.2, 0.6))
```

After a tenth of a second it gives up, lets the others through, and tries again a moment later. At some point nobody is reading, and then it takes a millisecond. The test keeps a report open and checks that others don't notice:

```python
def test_a_long_report_does_not_make_the_others_wait(self):
    self.change("1", "ALTER TABLE toy ADD COLUMN a int")
    report = db.connect("report")
    self.addCleanup(report.close)
    report.execute("BEGIN; SELECT count(*) FROM toy")

    def run() -> None:
        with db.connect("deploy") as conn:
            db.deploy(conn)

    deploy = threading.Thread(target=run)
    deploy.start()
    longest, end = 0.0, time.perf_counter() + 1.5
    while time.perf_counter() < end:
        start = time.perf_counter()
        self.conn.execute("SELECT n FROM toy LIMIT 1")
        longest = max(longest, time.perf_counter() - start)
    self.assertTrue(deploy.is_alive())
    report.execute("COMMIT")
    deploy.join()
    self.assertLess(longest, 0.3)
```

## Step 2: add, fill, tighten

Each event should get a severity from 1 to 3, and it must never be missing. In one line that would be easy to say. In use, it takes three steps.

**Add.** The new column may be empty for now:

```sql
-- 1 note, 2 look at it, 3 act now. Empty for now: the version of smokebell that's running doesn't know it yet.
ALTER TABLE events ADD COLUMN severity smallint;
```

**Fill.** One big `UPDATE` would hold ten million rows until it's done, and if it's interrupted, all of it was for nothing. So do 5,000 at a time:

```sql
--! finish repeat
WITH todo AS (
    SELECT sensor, number FROM events WHERE severity IS NULL
    ORDER BY sensor, number LIMIT 5000 FOR UPDATE SKIP LOCKED
)
UPDATE events e SET severity = CASE e.kind WHEN 'malware' THEN 3 WHEN 'login_failed' THEN 2 ELSE 1 END
FROM todo WHERE (e.sensor, e.number) = (todo.sensor, todo.number);
```

The first line isn't SQL. It's for our deploy command, and says that this file runs until it has nothing left to do. How does it find the rows that are still empty without reading the whole table each time? With an index on just those rows, which gets shorter with every round:

```sql
--! finish alone
CREATE INDEX CONCURRENTLY events_severity_todo ON events (sensor, number) WHERE severity IS NULL;
```

**Tighten.** `SET NOT NULL` has to be sure that there's no gap. So it reads the whole table, and nobody can do anything meanwhile. There's a way around it, in three moves:

```sql
-- NOT VALID: it holds for every new row from now on. The old ones aren't looked at yet.
ALTER TABLE events ADD CONSTRAINT events_severity_there CHECK (severity IS NOT NULL) NOT VALID;
```

```sql
-- Reads the whole table, but with a lock that lets everybody read and write.
ALTER TABLE events VALIDATE CONSTRAINT events_severity_there;
```

```sql
-- PostgreSQL knows from the constraint that there's no NULL, so it doesn't read the table again.
ALTER TABLE events ALTER COLUMN severity SET NOT NULL;
ALTER TABLE events DROP CONSTRAINT events_severity_there;
```

First a rule that holds for new rows only. Then a check of the old ones, with a lock that disturbs nobody. And in the end PostgreSQL knows already that there's no gap, and believes itself.

## Step 3: two versions at once

There's still a trap. Between step "add" and step "tighten", the **program** has to change too: it has to write the severity. But you never replace all copies of a program at the same moment. For a few seconds or a few hours, the old one and the new one run side by side.

If the rule from file 006 came too early, every event from the old version would be refused. So the deploy stops:

```text
$ python -m smokebell deploy
001_events.sql  0.0 s
002_queue.sql  0.0 s
003_severity.sql  0.0 s
7 changes wait. When the new version runs everywhere: python -m smokebell deploy finish
$ python -m smokebell deploy finish | tail -3
008_severity_not_null.sql  0.0 s
009_severity_tidy.sql  0.0 s
010_events_taken_in.sql  0.0 s
```

The order for every release from now on:

1. `deploy`: makes room for the new version. The old one doesn't mind.
2. Start the new version everywhere.
3. `deploy finish`: what only the new version can live with.

If something goes wrong at step 2, you can go back to the old version, because the database still fits both. The same works the other way round for removing a column: first a version that doesn't use it any more, and then the column.

> [!TIP]
> Never rename a column that's in use. For the old version, renaming is the same as deleting. Add a new one, write to both, fill it, switch over, and remove the old one later.

## Step 4: an index without stopping anybody

```sql
--! finish alone
-- For the board. It holds all the columns the board needs, so the table itself isn't read.
CREATE INDEX CONCURRENTLY events_taken_in ON events (taken_in) INCLUDE (kind, severity);
```

`CONCURRENTLY` reads the table twice and waits for running transactions in between. It takes longer, and everyone can go on writing. The price: it can't run inside a transaction, so nothing is undone when it fails. A broken index stays behind. It's never used for reading, and still slows down every write.

> [!PITFALL]
> `CREATE INDEX CONCURRENTLY IF NOT EXISTS` makes it worse. On the second try, it finds the broken index, says that it's already there, and is happy.

That's why our deploy looks for broken ones first:

```python
def run_alone(conn: psycopg.Connection, path: Path) -> None:
    """For what can't be in a transaction. When building an index fails, a broken one stays behind, so tidy up first."""
    broken = conn.execute("SELECT indexrelid::regclass::text AS name FROM pg_index WHERE NOT indisvalid").fetchall()
    for index in broken:
        conn.execute(f"DROP INDEX CONCURRENTLY {index.name}")
    conn.execute(path.read_text())
    note(conn, path)
```

## Step 5: one deploy at a time

```python
def deploy(conn: psycopg.Connection, finish: bool = False, say=lambda text: None) -> list[str]:
    """Run each file in changes/ that hasn't been run here, while everybody else goes on working. Stops at the first one
    marked `finish` unless you say that the new version runs everywhere. Returns the files that are left."""
    conn.execute("CREATE TABLE IF NOT EXISTS deployed (file text PRIMARY KEY, at timestamptz NOT NULL DEFAULT now())")
    conn.execute("SELECT pg_advisory_lock(hashtext('smokebell deploy'))")  # one deploy at a time
    try:
        done = {row.file for row in conn.execute("SELECT file FROM deployed")}
        new = [path for path in sorted(CHANGES.glob("*.sql")) if path.name not in done]
        while new:
            how = words(new[0])
            if "finish" in how and not finish:
                break
            start, path = time.perf_counter(), new.pop(0)
            if "alone" in how:
                run_alone(conn, path)
            elif "repeat" in how:
                run_again_and_again(conn, path)
            else:
                run_patiently(conn, path)
            say(f"{path.name}  {time.perf_counter() - start:.1f} s")
        return [path.name for path in new]
    finally:
        conn.execute("SELECT pg_advisory_unlock(hashtext('smokebell deploy'))")
```

Two people start a deploy, or a tool starts it on three servers at once. The advisory lock from F1.5 lets one of them work, while the others wait. When it's their turn, there's nothing left to do.

And each file is noted as soon as it's done. If the deploy stops halfway, start it again, and it goes on where it was.

## What it costs

The careful way takes minutes, and most of them go into the filling. Each row is written once more, so the table also grows for a while. Being careful isn't free. You pay with time, which you have, and not with a standstill, which the others notice.

```text
$ python -m unittest 2>&1 | tail -3
Ran 27 tests in 10.419s

OK
```

## Practice

**1.** `ALTER TABLE events ADD COLUMN seen_at timestamptz DEFAULT now()` is quick, and with `DEFAULT clock_timestamp()` it takes about as long as the change of a type in the table above. Why?

:::answer
`now()` has the same value for the whole statement. PostgreSQL notes it once, and hands it out for all old rows. `clock_timestamp()` is different for each row, so every row has to be written again, while nobody else can use the table. `random()` and `gen_random_uuid()` do the same.
:::

**2.** Which steps do you need to turn `alarms.verdict` from free text into one of five words, while people are closing alarms?

:::hint
What will the old version of the desk write in the meantime?
:::

:::answer
Add a column `outcome` that may be empty, with a `CHECK` for the five words. A new version of the desk writes both columns. When it runs everywhere, fill the old rows from `verdict`, as well as that works, and use `other` for the rest. Then add the rule that a closed alarm has an outcome, `NOT VALID` first, and validate it. The old text can stay as a comment.
:::

**3.** Find out who's holding up whom right now. PostgreSQL has a function `pg_blocking_pids`.

:::solution
```sql
SELECT a.pid, a.application_name, left(a.query, 40) AS waits, now() - a.query_start AS since,
       b.pid AS because_of, b.application_name AS who, b.state
FROM pg_stat_activity a
JOIN pg_stat_activity b ON b.pid = ANY (pg_blocking_pids(a.pid));
```

If `state` is `idle in transaction`, somebody has opened a transaction and isn't doing anything. More about that in the next lesson. Now you see why each of our connections has a name.
:::

## The files

:::solution changes/003_severity.sql
```sql
-- 1 note, 2 look at it, 3 act now. Empty for now: the version of smokebell that's running doesn't know it yet.
ALTER TABLE events ADD COLUMN severity smallint;
```
:::

:::solution changes/004_severity_todo.sql
```sql
--! finish alone
CREATE INDEX CONCURRENTLY events_severity_todo ON events (sensor, number) WHERE severity IS NULL;
```
:::

:::solution changes/005_severity_fill.sql
```sql
--! finish repeat
WITH todo AS (
    SELECT sensor, number FROM events WHERE severity IS NULL
    ORDER BY sensor, number LIMIT 5000 FOR UPDATE SKIP LOCKED
)
UPDATE events e SET severity = CASE e.kind WHEN 'malware' THEN 3 WHEN 'login_failed' THEN 2 ELSE 1 END
FROM todo WHERE (e.sensor, e.number) = (todo.sensor, todo.number);
```
:::

:::solution changes/006_severity_rule.sql
```sql
--! finish
-- NOT VALID: it holds for every new row from now on. The old ones aren't looked at yet.
ALTER TABLE events ADD CONSTRAINT events_severity_there CHECK (severity IS NOT NULL) NOT VALID;
```
:::

:::solution changes/007_severity_check.sql
```sql
--! finish
-- Reads the whole table, but with a lock that lets everybody read and write.
ALTER TABLE events VALIDATE CONSTRAINT events_severity_there;
```
:::

:::solution changes/008_severity_not_null.sql
```sql
--! finish
-- PostgreSQL knows from the constraint that there's no NULL, so it doesn't read the table again.
ALTER TABLE events ALTER COLUMN severity SET NOT NULL;
ALTER TABLE events DROP CONSTRAINT events_severity_there;
```
:::

:::solution changes/009_severity_tidy.sql
```sql
--! finish alone
DROP INDEX CONCURRENTLY events_severity_todo;
```
:::

:::solution changes/010_events_taken_in.sql
```sql
--! finish alone
-- For the board. It holds all the columns the board needs, so the table itself isn't read.
CREATE INDEX CONCURRENTLY events_taken_in ON events (taken_in) INCLUDE (kind, severity);
```
:::

:::solution smokebell/__main__.py
```python
"""python -m smokebell deploy [finish] | send [SENSORS] [EACH] | gaps | worker | pager
python -m smokebell alarms | board | take ALARM WHO | close ALARM WHO VERDICT"""

import sys
from functools import partial

from . import desk, intake, pager, sensors, worker
from .db import connect, create, deploy
from .live import Live

GAPS = """
SELECT sensor, last + 1 AS first_missing, number - 1 AS last_missing
FROM (SELECT sensor, number, lag(number, 1, 0::bigint) OVER (PARTITION BY sensor ORDER BY number) AS last FROM events) e
WHERE number > last + 1
ORDER BY sensor, number
"""


def main(command: str = "", *args: str) -> None:
    match command:
        case "deploy":
            create()
            with connect() as conn:
                left = deploy(conn, finish=args == ("finish",), say=print)
            if left:
                print(
                    f"{len(left)} changes wait. When the new version runs everywhere: python -m smokebell deploy finish"
                )
        case "send":
            count, each = int(args[0]) if args else 8, int(args[1]) if len(args) > 1 else 5000
            seconds, retries = sensors.crowd(count, each, store=partial(intake.take_in, live=Live()))
            print(
                f"{count * each:,} events in {seconds:.1f} s, that's {count * each / seconds:,.0f} per second, {retries} batches sent again"
            )
        case "gaps":
            with connect() as conn:
                rows = conn.execute(GAPS).fetchall()
            for row in rows:
                print(f"{row.sensor}: {row.first_missing} to {row.last_missing} never came")
            print(f"{len(rows)} gaps")
        case "worker":
            worker.run()
        case "pager":
            worker.run(pager.step, "pager")
        case "alarms":
            with connect() as conn:
                for a in conn.execute("SELECT * FROM alarms WHERE closed_at IS NULL ORDER BY id"):
                    print(
                        f"{a.id:>4}  {a.rule:8} {a.subject:16} {a.first_at:%H:%M:%S} to {a.last_at:%H:%M:%S}  {a.taken_by or 'nobody'}"
                    )
        case "board":
            with connect() as conn:
                for name, value in desk.board(conn, Live()).items():
                    print(f"{name:8} {value}")
        case "take" | "close" if len(args) >= 2:
            alarm, who, *verdict = args
            with connect() as conn:
                others = Live().look(int(alarm), who)
                if others:
                    print(f"also looking at it: {', '.join(others)}")
                if command == "take":
                    print(f"alarm {alarm} belongs to {desk.take(conn, int(alarm), who)}")
                else:
                    print(
                        "closed"
                        if desk.close(conn, int(alarm), who, " ".join(verdict))
                        else "it isn't yours, or it's closed already"
                    )
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution smokebell/db.py
```python
"""Connections, and the changes that build the database."""

import os
import random
import time
from pathlib import Path

import psycopg
from psycopg.rows import namedtuple_row

URL = os.environ.get("SMOKEBELL_DB", "postgresql://postgres:dev@127.0.0.1:5529/smokebell")
CHANGES = Path(__file__).parent.parent / "changes"


def connect(name: str = "tool", url: str = "") -> psycopg.Connection:
    """`name` shows up in pg_stat_activity, so you can see who's doing what."""
    return psycopg.connect(
        url or URL, autocommit=True, row_factory=namedtuple_row, connect_timeout=5, application_name=f"smokebell {name}"
    )


def create(url: str = "") -> None:
    """Make the database itself, if it isn't there."""
    server, name = (url or URL).rsplit("/", 1)
    with psycopg.connect(f"{server}/postgres", autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", [name]).fetchone():
            conn.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name)))


def words(path: Path) -> set[str]:
    """What the first line of a change says about how to run it: `--! finish alone`."""
    first = path.read_text().split("\n", 1)[0]
    return set(first[3:].split()) if first.startswith("--!") else set()


def deploy(conn: psycopg.Connection, finish: bool = False, say=lambda text: None) -> list[str]:
    """Run each file in changes/ that hasn't been run here, while everybody else goes on working. Stops at the first one
    marked `finish` unless you say that the new version runs everywhere. Returns the files that are left."""
    conn.execute("CREATE TABLE IF NOT EXISTS deployed (file text PRIMARY KEY, at timestamptz NOT NULL DEFAULT now())")
    conn.execute("SELECT pg_advisory_lock(hashtext('smokebell deploy'))")  # one deploy at a time
    try:
        done = {row.file for row in conn.execute("SELECT file FROM deployed")}
        new = [path for path in sorted(CHANGES.glob("*.sql")) if path.name not in done]
        while new:
            how = words(new[0])
            if "finish" in how and not finish:
                break
            start, path = time.perf_counter(), new.pop(0)
            if "alone" in how:
                run_alone(conn, path)
            elif "repeat" in how:
                run_again_and_again(conn, path)
            else:
                run_patiently(conn, path)
            say(f"{path.name}  {time.perf_counter() - start:.1f} s")
        return [path.name for path in new]
    finally:
        conn.execute("SELECT pg_advisory_unlock(hashtext('smokebell deploy'))")


def note(conn: psycopg.Connection, path: Path) -> None:
    conn.execute("INSERT INTO deployed (file) VALUES (%s)", [path.name])


def run_patiently(conn: psycopg.Connection, path: Path, tries: int = 100) -> None:
    """Ask for the lock, but not for long: whoever comes after us in the line would have to wait too."""
    for left in reversed(range(tries)):
        try:
            with conn.transaction():
                conn.execute("SET LOCAL lock_timeout = '100ms'")
                conn.execute(path.read_text())
                note(conn, path)
            return
        except psycopg.errors.LockNotAvailable:
            if not left:
                raise
            time.sleep(random.uniform(0.2, 0.6))


def run_alone(conn: psycopg.Connection, path: Path) -> None:
    """For what can't be in a transaction. When building an index fails, a broken one stays behind, so tidy up first."""
    broken = conn.execute("SELECT indexrelid::regclass::text AS name FROM pg_index WHERE NOT indisvalid").fetchall()
    for index in broken:
        conn.execute(f"DROP INDEX CONCURRENTLY {index.name}")
    conn.execute(path.read_text())
    note(conn, path)


def run_again_and_again(conn: psycopg.Connection, path: Path) -> None:
    """Many small transactions, with a breath in between, until there's nothing left to do."""
    while conn.execute(path.read_text()).rowcount:
        time.sleep(0.01)
    note(conn, path)
```
:::

:::solution smokebell/desk.py
```python
"""What the people at the desk do. Decisions go to PostgreSQL. Comfort comes from Redis."""

import psycopg

from .live import Live

BOARD = """
SELECT (SELECT count(*) FROM jobs)                             AS waiting,
       (SELECT count(*) FROM stuck)                            AS stuck,
       (SELECT count(*) FROM alarms WHERE closed_at IS NULL)   AS open,
       (SELECT count(*) FROM events WHERE taken_in > now() - interval '5 minutes') AS events,
       (SELECT coalesce(json_object_agg(kind, n), '{}') FROM (
            SELECT kind, count(*) AS n FROM events WHERE taken_in > now() - interval '5 minutes' GROUP BY kind) k) AS kinds,
       (SELECT count(*) FROM events WHERE taken_in > now() - interval '5 minutes' AND severity = 3) AS severe
"""


def board(conn: psycopg.Connection, live: Live) -> dict:
    """The numbers on the wall. They may be two seconds old."""
    return live.remember("board", lambda: conn.execute(BOARD).fetchone()._asdict())


def take(conn: psycopg.Connection, alarm: int, who: str) -> str:
    """Take an alarm. Returns who has it now, and that isn't always you."""
    conn.execute(
        "UPDATE alarms SET taken_by = %s WHERE id = %s AND taken_by IS NULL AND closed_at IS NULL", [who, alarm]
    )
    row = conn.execute("SELECT taken_by FROM alarms WHERE id = %s", [alarm]).fetchone()
    if not row:
        raise LookupError(f"there's no alarm {alarm}")
    return row.taken_by or "nobody, it's closed"


def close(conn: psycopg.Connection, alarm: int, who: str, verdict: str) -> bool:
    """Close an alarm that's yours. Returns False if it isn't, or if it's closed already."""
    return (
        conn.execute(
            "UPDATE alarms SET closed_at = now(), verdict = %s WHERE id = %s AND taken_by = %s AND closed_at IS NULL",
            [verdict, alarm, who],
        ).rowcount
        == 1
    )
```
:::

:::solution smokebell/intake.py
```python
"""Take in events: check them, store them, and only then say that we have them."""

import ipaddress
import json
from datetime import datetime, timedelta, timezone

import psycopg

from .live import Live

OLDEST, NEWEST = timedelta(days=3), timedelta(minutes=5)
SEVERITY = {"malware": 3, "login_failed": 2}  # everything else is 1

# One statement: only events that are new get a job, and either both are stored or neither is.
STORE = """
WITH new AS (
    INSERT INTO events (sensor, number, at, kind, source, about, severity)
    SELECT * FROM unnest(%s::text[], %s::bigint[], %s::timestamptz[], %s::text[], %s::inet[], %s::text[], %s::smallint[])
    ORDER BY 1, 2
    ON CONFLICT DO NOTHING
    RETURNING sensor, number
)
INSERT INTO jobs (sensor, number) SELECT sensor, number FROM new
"""


class SlowDown(Exception):
    """Not now. The sensor keeps its events and sends them again later."""


def check(event: dict, now: datetime) -> tuple:
    """The event as a row, or a ValueError that says what's wrong with it."""
    try:
        sensor, number, kind, about = event["sensor"], event["number"], event["kind"], event["about"]
        at = datetime.fromisoformat(event["at"])
    except (KeyError, TypeError) as err:
        raise ValueError(f"missing or of the wrong type: {err}") from None
    for value in sensor, kind, about:
        if not isinstance(value, str) or not 0 < len(value) <= 200 or "\0" in value:
            raise ValueError("sensor, kind and about have to be text, at most 200 characters")
        value.encode()  # half a character, such as "\ud800", is a ValueError too
    if type(number) is not int or not 0 < number < 2**63:
        raise ValueError("number has to be a whole number above 0")
    if at.tzinfo is None:
        raise ValueError("at has no time zone")
    if not now - OLDEST <= at <= now + NEWEST:
        raise ValueError("at is too far from now: is the sensor's clock right?")
    source = event.get("source")
    if source and "%" in str(source):
        raise ValueError("source has a zone in it, and that means nothing outside of the sensor")
    return sensor, number, at, kind, str(ipaddress.ip_address(source)) if source else None, about, SEVERITY.get(kind, 1)


def take_in(conn: psycopg.Connection, events: list[dict], live: Live | None = None) -> int:
    """Store a batch. When this returns, the events are safe. Returns how many of them were new."""
    if live and events and not live.allow(str(events[0].get("sensor")), len(events)):
        raise SlowDown
    now, rows, refused = datetime.now(timezone.utc), [], []
    for event in events:
        try:
            rows.append(check(event, now))
        except ValueError as err:
            refused.append((str(err).encode("ascii", "backslashreplace").decode(), json.dumps(event)))
    with conn.transaction():
        if refused:
            conn.cursor().executemany("INSERT INTO refused (reason, event) VALUES (%s, %s)", refused)
        return conn.execute(STORE, list(map(list, zip(*rows)))).rowcount if rows else 0
```
:::

:::solution tests/__init__.py
```python
"""The tests use a database of their own, and every test starts with empty tables."""

import unittest
from datetime import datetime, timezone

from smokebell import db, live

db.URL = db.URL.rsplit("/", 1)[0] + "/smokebell_test"
live.URL = live.URL.rsplit("/", 1)[0] + "/1"


def setUpModule() -> None:
    """Build the database from nothing, once for each file with tests."""
    with db.connect(url=db.URL.rsplit("/", 1)[0] + "/postgres") as conn:
        conn.execute("DROP DATABASE IF EXISTS smokebell_test WITH (FORCE)")
    db.create()
    with db.connect() as conn:
        db.deploy(conn, finish=True)


class Case(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = db.connect()
        self.addCleanup(self.conn.close)
        tables = self.conn.execute(
            "SELECT string_agg(relid::regclass::text, ', ') FROM pg_stat_user_tables WHERE relname <> 'deployed'"
        ).fetchone()[0]
        self.conn.execute(f"TRUNCATE {tables} RESTART IDENTITY")
        self.live = live.Live()
        self.addCleanup(self.live.redis.close)
        self.addCleanup(
            lambda: self.assertEqual(self.live.asleep_until, 0, "Redis was there, and still it gave an error")
        )
        self.live.redis.flushdb()

    def one(self, query: str, *args):
        return self.conn.execute(query, args).fetchone()[0]


def event(
    number: int,
    sensor: str = "gate",
    kind: str = "login_failed",
    source: str | None = "203.0.113.7",
    about: str = "anna",
    at: datetime | None = None,
) -> dict:
    return {
        "sensor": sensor,
        "number": number,
        "at": (at or datetime.now(timezone.utc)).isoformat(),
        "kind": kind,
        "source": source,
        "about": about,
    }
```
:::

:::solution tests/test_deploy.py
```python
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

import psycopg

from smokebell import db

from . import Case, setUpModule  # noqa: F401


class Deploy(Case):
    def setUp(self) -> None:
        super().setUp()
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(db, "CHANGES", self.folder))
        self.conn.execute(
            "DROP TABLE IF EXISTS toy; CREATE TABLE toy AS SELECT n, NULL::int AS twice FROM generate_series(1, 20000) n"
        )
        self.conn.execute("DELETE FROM deployed WHERE file LIKE 'toy%'")

    def change(self, name: str, text: str) -> None:
        (self.folder / f"toy_{name}.sql").write_text(text)

    def test_it_stops_until_the_new_version_runs_everywhere(self):
        self.change("1", "ALTER TABLE toy ADD COLUMN a int")
        self.change("2", "--! finish\nALTER TABLE toy DROP COLUMN n")
        self.assertEqual(db.deploy(self.conn), ["toy_2.sql"])
        self.assertEqual(db.deploy(self.conn), ["toy_2.sql"])
        self.assertEqual(db.deploy(self.conn, finish=True), [])

    def test_a_change_that_fails_leaves_nothing(self):
        self.change("1", "ALTER TABLE toy ADD COLUMN a int; SELECT 1 / 0")
        with self.assertRaises(psycopg.errors.DivisionByZero):
            db.deploy(self.conn)
        self.assertEqual(self.one("SELECT count(*) FROM information_schema.columns WHERE table_name = 'toy'"), 2)

    def test_filling_goes_in_small_steps(self):
        self.change(
            "1",
            "--! repeat\nUPDATE toy SET twice = n * 2 WHERE ctid IN (SELECT ctid FROM toy WHERE twice IS NULL LIMIT 3000)",
        )
        db.deploy(self.conn)
        self.assertEqual(self.one("SELECT count(*) FROM toy WHERE twice = n * 2"), 20000)
        self.assertEqual(self.one("SELECT count(DISTINCT xmin::text) FROM toy"), 7)

    def test_a_broken_index_is_replaced(self):
        self.conn.execute("INSERT INTO toy VALUES (1)")
        self.change("1", "--! alone\nCREATE UNIQUE INDEX CONCURRENTLY toy_n ON toy (n)")
        with self.assertRaises(psycopg.errors.UniqueViolation):
            db.deploy(self.conn)
        self.assertEqual(self.one("SELECT count(*) FROM pg_index WHERE NOT indisvalid"), 1)
        self.conn.execute("DELETE FROM toy WHERE twice IS NULL AND ctid = (SELECT max(ctid) FROM toy)")
        db.deploy(self.conn)
        self.assertEqual(self.one("SELECT count(*) FROM pg_index WHERE NOT indisvalid"), 0)

    def test_a_long_report_does_not_make_the_others_wait(self):
        self.change("1", "ALTER TABLE toy ADD COLUMN a int")
        report = db.connect("report")
        self.addCleanup(report.close)
        report.execute("BEGIN; SELECT count(*) FROM toy")

        def run() -> None:
            with db.connect("deploy") as conn:
                db.deploy(conn)

        deploy = threading.Thread(target=run)
        deploy.start()
        longest, end = 0.0, time.perf_counter() + 1.5
        while time.perf_counter() < end:
            start = time.perf_counter()
            self.conn.execute("SELECT n FROM toy LIMIT 1")
            longest = max(longest, time.perf_counter() - start)
        self.assertTrue(deploy.is_alive())
        report.execute("COMMIT")
        deploy.join()
        self.assertLess(longest, 0.3)
        self.assertEqual(self.one("SELECT count(*) FROM information_schema.columns WHERE table_name = 'toy'"), 3)
```
:::

:::solution lab/in_use.py
```python
"""Change a big table while eight sensors go on sending. Run it with: python -m lab.in_use [MILLIONS]

It makes the database smokebell from nothing. Ten million events need about 5 GB of disk and ten minutes."""

import contextlib
import sys
import threading
import time

from smokebell import db, sensors
from smokebell.intake import take_in

FILL = """
INSERT INTO events (sensor, number, at, kind, source, about, taken_in)
SELECT 'old-' || n %% 10, n / 10 + 1, t, (ARRAY['login_ok', 'login_failed', 'usb_plugged'])[1 + n %% 3],
       '10.0.0.0'::inet + n %% 200000, 'user' || n %% 5000, t
FROM (SELECT n, now() - interval '40 hours' + n * interval '14 milliseconds' AS t FROM generate_series(0, %s) n) x
"""


@contextlib.contextmanager
def traffic(name: str):
    """Sensors that send twenty events, fifty times a second. Afterwards we know how long one of them had to wait."""
    stop, waits = threading.Event(), []

    def one(n: int) -> None:
        stream = sensors.events(f"live-{n}", seed=time.time_ns())
        with db.connect("live") as conn:
            first = conn.execute(
                "SELECT coalesce(max(number), 0) FROM events WHERE sensor = %s", [f"live-{n}"]
            ).fetchone()[0]
            while not stop.is_set():
                batch = [event | {"number": event["number"] + first} for event in (next(stream) for _ in range(20))]
                start = time.perf_counter()
                take_in(conn, batch)
                waits.append(time.perf_counter() - start)
                time.sleep(0.02)

    threads = [threading.Thread(target=one, args=[n]) for n in range(8)]
    for thread in threads:
        thread.start()
    time.sleep(1)
    start = time.perf_counter()
    yield
    seconds = time.perf_counter() - start
    time.sleep(0.5)
    stop.set()
    for thread in threads:
        thread.join()
    print(f"{name:48} took {seconds:>5.1f} s   longest wait of a sensor {max(waits):>6.2f} s", flush=True)


def report() -> threading.Thread:
    """Somebody's report that reads for five seconds."""

    def read() -> None:
        with db.connect("report") as conn, conn.transaction():
            conn.execute("SELECT count(*) FROM (SELECT FROM events LIMIT 1) e, pg_sleep(5)")

    thread = threading.Thread(target=read)
    thread.start()
    time.sleep(0.3)
    return thread


if __name__ == "__main__":
    with db.connect(url=db.URL.rsplit("/", 1)[0] + "/postgres") as conn:
        conn.execute("DROP DATABASE IF EXISTS smokebell WITH (FORCE)")
    db.create()
    with db.connect("lab") as conn:
        db.deploy(conn)
        conn.execute(FILL, [int(sys.argv[1] if len(sys.argv) > 1 else 10) * 1_000_000 - 1])
        conn.execute("VACUUM ANALYZE events")
        with traffic("nothing special"):
            time.sleep(5)
        with traffic("ADD COLUMN, while a report reads"):
            reading = report()
            conn.execute("ALTER TABLE events ADD COLUMN toy int")
        reading.join()
        with traffic("CREATE INDEX"):
            conn.execute("CREATE INDEX toy ON events (taken_in) INCLUDE (kind, severity)")
        conn.execute("DROP INDEX toy")
        with traffic("ADD CONSTRAINT ... CHECK"):
            conn.execute("ALTER TABLE events ADD CONSTRAINT toy CHECK (about <> '')")
        with traffic("ALTER COLUMN ... TYPE"):
            conn.execute("ALTER TABLE events ALTER COLUMN toy TYPE bigint")
        conn.execute("ALTER TABLE events DROP COLUMN toy, DROP CONSTRAINT toy")
        conn.execute("VACUUM ANALYZE events")
        print()
        with traffic("python -m smokebell deploy finish"):
            reading = report()
            db.deploy(conn, finish=True, say=print)
        reading.join()
```
:::

:::solution lab/lossy.py
```python
"""A network that loses one answer in twenty, after the events were stored. Run it with: python -m lab.lossy"""

import random

import psycopg

from smokebell import db, sensors
from smokebell.intake import take_in

NO_KEY = """
INSERT INTO loose SELECT * FROM unnest(%s::text[], %s::bigint[])
"""


def answer_lost() -> None:
    if random.random() < 0.05:
        raise psycopg.OperationalError("connection reset")


def without_key(conn, events):
    conn.execute(NO_KEY, [[e["sensor"] for e in events], [e["number"] for e in events]])
    answer_lost()


def with_key(conn, events):
    take_in(conn, events)
    answer_lost()


db.create()
with db.connect() as conn:
    db.deploy(conn, finish=True)
    conn.execute("DROP TABLE IF EXISTS loose; CREATE TABLE loose (sensor text, number bigint); TRUNCATE events")
    for name, store, table in ("no key", without_key, "loose"), ("with a key", with_key, "events"):
        _, retries = sensors.crowd(8, 5000, 100, store)
        rows = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        print(f"{name:12} sent 40,000   sent again {retries:>2} batches   stored {rows:,}")
    conn.execute("DROP TABLE loose; TRUNCATE events")
```
:::

:::solution lab/queues.py
```python
"""How fast do 1, 2, 4 and 8 workers empty the queue, with and without SKIP LOCKED? Run it with: python -m lab.queues

Judging a batch takes 20 ms longer here, as if a rule had to look something up."""

import threading
import time

from smokebell import db, sensors, worker


def slow_rule(conn, events):
    time.sleep(0.02)
    return iter(())


def race(workers: int) -> float:
    def one() -> None:
        with db.connect("racer") as conn:
            while conn.execute("SELECT EXISTS (SELECT FROM jobs)").fetchone()[0]:
                worker.judge(conn)

    threads = [threading.Thread(target=one) for _ in range(workers)]
    start = time.perf_counter()
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return 16_000 / (time.perf_counter() - start)


db.create()
with db.connect() as conn:
    db.deploy(conn, finish=True)
    good = worker.TAKE
    worker.RULES.append(slow_rule)
    for name, take in ("waiting for the lock", good.replace(" SKIP LOCKED", "")), ("SKIP LOCKED", good):
        worker.TAKE, speeds = take, []
        for workers in 1, 2, 4, 8:
            conn.execute("TRUNCATE events, jobs, alarms, notices")
            sensors.crowd(8, 2000, 1000)
            conn.execute("ANALYZE events, jobs")
            speeds.append(f"{race(workers):>8,.0f}")
        print(f"{name:22}", *speeds, " jobs per second")
    conn.execute("TRUNCATE events, jobs, alarms, notices")
```
:::

:::solution lab/speed.py
```python
"""Three ways to store the same 40,000 events. Run it with: python -m lab.speed"""

from smokebell import db, sensors
from smokebell.intake import take_in


def one_by_one(conn, events):
    for event in events:
        take_in(conn, [event])


db.create()
with db.connect() as conn:
    db.deploy(conn, finish=True)
    for name, store, batch, setting in [
        ("one event per commit", one_by_one, 1, "on"),
        ("20 events per commit", take_in, 20, "on"),
        ("100 events per commit", take_in, 100, "on"),
        ("1,000 events per commit", take_in, 1000, "on"),
        ("one event, without waiting for the disk", one_by_one, 1, "off"),
    ]:
        conn.execute("TRUNCATE events")
        conn.execute(f"ALTER DATABASE smokebell SET synchronous_commit = {setting}")
        seconds, _ = sensors.crowd(8, 5000, batch, store)
        print(f"{name:40} {40_000 / seconds:>8,.0f} events per second")
    conn.execute("ALTER DATABASE smokebell RESET synchronous_commit")
    conn.execute("TRUNCATE events")
```
:::

:::solution lab/stampede.py
```python
"""Sixty screens show the board and ask again every second, for ten seconds. Run it with: python -m lab.stampede"""

import threading
import time

from smokebell import db, desk, sensors
from smokebell.live import Live


def simple_cache(live: Live, work) -> dict:
    """What you'd write first: look, and if there's nothing, work it out and keep it for two seconds."""
    if live.redis.get("simple"):
        return {}
    value = work()
    live.redis.set("simple", "1", ex=2)
    return value


def screens(show) -> None:
    waits, queries = [], []

    def one() -> None:
        live = Live()
        with db.connect("screen") as conn:

            def work() -> dict:
                queries.append(1)
                return conn.execute(desk.BOARD).fetchone()._asdict()

            for _ in range(10):
                start = time.perf_counter()
                show(live, work)
                waits.append(time.perf_counter() - start)
                time.sleep(max(0, 1 - waits[-1]))

    threads = [threading.Thread(target=one) for _ in range(60)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    waits.sort()
    print(
        f"{len(queries):>4} queries   half of the answers within {waits[len(waits) // 2] * 1000:>4.0f} ms   the slowest took {waits[-1] * 1000:>5.0f} ms"
    )


db.create()
with db.connect() as conn:
    db.deploy(conn, finish=True)
    conn.execute("TRUNCATE events, jobs")
    sensors.crowd(8, 125_000, 1000)
    conn.execute("VACUUM ANALYZE events, jobs")
for name, show in {
    "no cache": lambda live, work: work(),
    "simple cache": simple_cache,
    "smokebell": lambda live, work: live.remember("lab", work),
}.items():
    print(f"{name:14}", end="", flush=True)
    screens(show)
```
:::

## Self-check

> [!CHECK]
> - Why can a change that takes a millisecond stop everything for minutes?
> - What are the three steps for a new column that mustn't be empty?
> - Why does the deploy stop between `deploy` and `deploy finish`?
> - What stays behind when `CREATE INDEX CONCURRENTLY` fails?

## Checkpoint

You can change a table of any size without anybody noticing. You'll need that right away. The table grows by millions of rows a day, and old events have to go. In F2.5 you'll see why `DELETE` isn't the answer, and turn the table into one table per day while it's in use.
