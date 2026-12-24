---
title: "F2.5: Throw old days away"
group: "Level 2: Running (smokebell)"
summary: Turn a big table into one table per day while it's in use, drop old days in milliseconds, and see how one forgotten transaction slows down everybody else.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, python]
---
## What you'll build

A table that consists of one table for each day. New days are made ahead of time, and old ones disappear whole:

```text
$ python -m smokebell days
nothing to do
events_before    until 2026-12-26 00:00      37.6 MB
events_20261226  until 2026-12-27 00:00       0.0 MB
events_20261227  until 2026-12-28 00:00       0.0 MB
```

## What you'll learn

- What `DELETE` really does, and who cleans up behind it
- Partitions: a table made of tables
- Turning a big table into parts without moving a single row
- Why one open transaction can slow down a whole system

## Break it: delete a million rows

Events are kept for 30 days. With millions a day, about as many have to go each night. `lab/old_days.py` goes on with the ten million events from F2.4, and deletes one million of them:

```text
$ python -m lab.old_days
DELETE of a million rows                         took   9.2 s   longest wait of a sensor   0.02 s
    written to the log 232 MB, the database went from 2,756 to 2,773 MB
```

It took nine seconds and wrote 232 MB, to make the database **bigger**.

`DELETE` doesn't remove anything. It marks each row as "gone from now on", because somebody else may still need it: a report that began earlier must go on seeing the old state. Later, when nobody can see the dead rows any more, `VACUUM` makes their space free for new ones. PostgreSQL starts it by itself, and that's called **autovacuum**. The file on the disk normally stays as big as it was.

So every row is written twice and cleaned up once, to end up with nothing.

## Step 1: one table for each day

```sql
--! finish
-- The new table, still empty and under another name. The old one becomes its first part, for everything before `cut`.
CREATE TABLE days_cut AS SELECT date_trunc('day', now(), 'UTC') + interval '2 days' AS cut;

CREATE TABLE events_new (LIKE events INCLUDING DEFAULTS INCLUDING CONSTRAINTS, PRIMARY KEY (sensor, number, at)) PARTITION BY RANGE (at);
CREATE INDEX events_new_failed ON events_new (source, at) WHERE kind = 'login_failed';
CREATE INDEX events_new_taken_in ON events_new (taken_in) INCLUDE (kind, severity);

DO $$ BEGIN
    EXECUTE format('ALTER TABLE events ADD CONSTRAINT events_before_cut CHECK (at < %L) NOT VALID', (SELECT cut FROM days_cut));
END $$;
```

`PARTITION BY RANGE (at)` makes a table that has no rows of its own. It only knows which part each row belongs to. You write `INSERT INTO events` as before, and PostgreSQL finds the right one.

The day has to be in the key now. PostgreSQL checks that a key is unique inside each part, and only with the day in the key is it certain that the same event can't be in two of them. Is an event that's sent twice still found? Yes, because `at` is the time at which it happened. **It's the same each time it's sent.** With `taken_in`, an event sent again after midnight would be stored twice.

## Step 2: ten million rows that don't move

You could copy all rows into the new table. That would take minutes, and in the meantime new ones arrive. It's better to leave the old table as it is, and to make it the first part, for everything before a certain day.

For that, PostgreSQL has to know that the old table has nothing from after that day. If it doesn't know, it reads the whole table while everybody waits. You've learned in F2.4 how to tell it: a rule with `NOT VALID`, then `VALIDATE`. The day lies in the future, so there's time for it. And then:

```sql
--! finish
-- Only names and notes in the catalog change here. No row is moved or read, so it takes milliseconds.
ALTER TABLE events DROP CONSTRAINT events_pkey;
ALTER TABLE events ADD CONSTRAINT events_before_pkey PRIMARY KEY USING INDEX events_key;
ALTER TABLE events RENAME TO events_before;
ALTER TABLE events_new RENAME TO events;
DO $$ BEGIN
    EXECUTE format('ALTER TABLE events ATTACH PARTITION events_before FOR VALUES FROM (MINVALUE) TO (%L)', (SELECT cut FROM days_cut));
END $$;
ALTER TABLE events_before DROP CONSTRAINT events_before_cut;
DROP TABLE days_cut;
```

```text
011_days_key.sql  10.9 s
012_days_empty.sql  0.0 s
013_days_check.sql  1.0 s
014_days_swap.sql  0.2 s
015_tidy.sql  0.0 s
new   events_20261226
new   events_20261227
python -m smokebell deploy finish                took  12.1 s   longest wait of a sensor   0.07 s
```

Nine million events have changed their table in 0.2 seconds, while eight sensors were writing. The new key had been built beforehand, the check was done, and what's left are a few lines in PostgreSQL's own lists. The programs haven't changed at all. For them it's still `events`.

## Step 3: make a day, drop a day

```python
def add(conn: psycopg.Connection, day: datetime) -> str:
    """Make the table for one day beside the others, and attach it when it's done. That stops nobody."""
    name = f"events_{day:%Y%m%d}"
    with conn.transaction():
        conn.execute(f"CREATE TABLE {name} (LIKE events INCLUDING DEFAULTS INCLUDING CONSTRAINTS)")
        conn.execute(
            f"ALTER TABLE events ATTACH PARTITION {name} FOR VALUES FROM ('{day.isoformat()}') TO ('{(day + DAY).isoformat()}')"
        )
    return name
```

The short way would be `CREATE TABLE ... PARTITION OF events`. It takes the lock that gets along with nobody, and you know what that means. Making the table first and attaching it then disturbs nobody.

```python
def tidy(conn: psycopg.Connection, keep: int = 30, room: int = 3) -> list[str]:
    """Room for the next days, and nothing older than `keep` days. Run it every day; twice does no harm."""
    done, first = [], max(part.until for part in parts(conn))
    while first <= today() + room * DAY:
        done.append(f"new   {add(conn, first)}")
        first += DAY
    for part in parts(conn):
        if part.half_gone:  # a DETACH that was interrupted
            conn.execute(f"ALTER TABLE events DETACH PARTITION {part.name} FINALIZE")
        elif part.until <= today() - keep * DAY:
            conn.execute(f"ALTER TABLE events DETACH PARTITION {part.name} CONCURRENTLY")
        else:
            continue
        conn.execute(f"DROP TABLE {part.name}")
        done.append(f"gone  {part.name}")
    return done
```

`DETACH ... CONCURRENTLY` takes a day out without stopping anyone. If it's interrupted, the part is left half detached, and `FINALIZE` brings that to an end. The test does it for real: it lets a report hold up the `DETACH`, cuts it off, and then calls `tidy`.

And this is what a whole day with a million events costs now:

```text
events_20261228: 214 MB
a whole day: DETACH and DROP                     took   0.1 s   longest wait of a sensor   0.01 s
    written to the log 15 MB, the database went from 2,771 to 2,560 MB
```

A tenth of a second instead of nine. The space goes back to the disk at once, and there's nothing to clean up. The sensors were at work all the time, so a part of those 15 MB is theirs.

## Break it: midnight

What if nobody makes the next day?

```text
CheckViolation: no partition of relation "events" found for row
DETAIL:  Partition key of the failing row contains (at) = (2026-12-24 11:26:25.195656+00).
```

At midnight, every batch fails. A table for tomorrow is as important as the disk it's on. So `tidy` runs every day, makes room for **three** days, and can miss two nights before anything happens. In F2.6 an alarm goes off when there's less than that.

```text
10 1 * * *  cd /srv/smokebell && .venv/bin/python -m smokebell days 30
```

> [!NOTE]
> There are also `DEFAULT` partitions, which take whatever fits nowhere else. It sounds safe, but then `DETACH ... CONCURRENTLY` isn't allowed, and every new day has to look through the default part first. We keep out nonsense at the door instead: `take_in` accepts nothing older than three days, and nothing from the future.

## Step 4: a transaction goes to lunch

The table `jobs` is almost always empty. But each event makes a row in it, which is deleted right after. Five thousand events a second leave five thousand dead rows a second. Autovacuum clears them away, as long as it may.

Now somebody opens a transaction, looks at something, and goes to lunch. `lab/lunch.py` shows what the workers notice of it:

```text
$ python -m lab.lunch
  10 s   a batch takes   4.6 ms   dead lines         0   jobs has   2 MB
  20 s   a batch takes   5.1 ms   dead lines    52,050   jobs has   5 MB
  30 s   a batch takes   5.4 ms   dead lines   102,550   jobs has   7 MB
  40 s   a batch takes   8.4 ms   dead lines   154,650   jobs has  12 MB   at lunch
  50 s   a batch takes  13.2 ms   dead lines   207,550   jobs has  17 MB   at lunch
  60 s   a batch takes  20.1 ms   dead lines   155,950   jobs has  18 MB   at lunch
  70 s   a batch takes  26.0 ms   dead lines   208,700   jobs has  19 MB   at lunch
  80 s   a batch takes  32.2 ms   dead lines   260,200   jobs has  22 MB   at lunch
  90 s   a batch takes  35.3 ms   dead lines   311,800   jobs has  27 MB   at lunch
 100 s   a batch takes  45.5 ms   dead lines   347,300   jobs has  31 MB   at lunch
 110 s   a batch takes   6.9 ms   dead lines   415,803   jobs has  34 MB
 120 s   a batch takes   5.2 ms   dead lines    43,177   jobs has  35 MB
```

The transaction does **nothing**, and it doesn't even touch `jobs`. It asked for a fixed view of the database, though, and so PostgreSQL has to keep every row that this view could still show. No dead row may go. Each time a worker looks for the oldest jobs, it has to walk past all the dead ones first. After 70 seconds a batch takes ten times as long. And it goes on getting worse for as long as lunch lasts.

As soon as the transaction ends, it's all over. There are two protections:

```sql
--! finish
-- `jobs` is small, but every line in it is written and deleted. Clean up after 1,000 dead lines, not after 20 percent.
ALTER TABLE jobs SET (autovacuum_vacuum_scale_factor = 0, autovacuum_vacuum_threshold = 1000, autovacuum_vacuum_cost_delay = 0);

-- Someone who opened a transaction and went to lunch holds up the cleaning of every table.
DO $$ BEGIN
    EXECUTE format('ALTER DATABASE %I SET idle_in_transaction_session_timeout = ''60s''', current_database());
END $$;
```

A connection that has a transaction open and does nothing for a minute is cut off. That hurts one person, and not everybody. By the way, this is why `pager.py` ends its transaction before it calls anybody.

> [!PITFALL]
> `idle_in_transaction_session_timeout` only catches those who do **nothing**. A report that calculates for three hours holds up the cleaning just as much. Run long reports on a copy of the database, or give them a `statement_timeout`.

```text
$ python -m unittest 2>&1 | tail -3
Ran 31 tests in 12.253s

OK
```

## Practice

**1.** `jobs` holds the sensor and the number, but not `at`. What does that cost, now that there are 30 parts, and how would you change it while it's in use?

:::hint
How can PostgreSQL know which part to look in?
:::

:::answer
It can't, so for each job it looks into the key of every part: 30 small searches instead of one. With 100 jobs in a batch that's 3,000. The cure is a column `at` in `jobs`. Add it empty, let the new version write it, and join on all three columns. No filling is needed: the queue empties itself within seconds, and with it the rows without `at`. Then make it `NOT NULL`.
:::

**2.** The law says that events about a certain person have to go today, not in 30 days. Does `DROP` help?

:::answer
No, since that person's events are spread over all days. This is where `DELETE` is the right tool: a few rows, in small steps, found by an index on `about`. Partitions help when everything of an age goes at once.
:::

**3.** How many events are there per day? Write the query, and then look with `EXPLAIN` at how many parts a query for **the day after tomorrow** reads.

:::solution
```sql
SELECT date_trunc('day', at, 'UTC') AS day, count(*) FROM events GROUP BY 1 ORDER BY 1;

EXPLAIN SELECT count(*) FROM events WHERE at >= date_trunc('day', now(), 'UTC') + interval '2 days';
```

Look for `Subplans Removed` in the plan. The parts that end before that day aren't even opened. Now try it with `WHERE date_trunc('day', at, 'UTC') = ...`. PostgreSQL can't see through the function, and reads them all.
:::

## The files

:::solution changes/011_days_key.sql
```sql
--! finish alone
-- A table in parts needs the day in its key. Built beside the old key, while everybody works.
CREATE UNIQUE INDEX CONCURRENTLY events_key ON events (sensor, number, at);
```
:::

:::solution changes/012_days_empty.sql
```sql
--! finish
-- The new table, still empty and under another name. The old one becomes its first part, for everything before `cut`.
CREATE TABLE days_cut AS SELECT date_trunc('day', now(), 'UTC') + interval '2 days' AS cut;

CREATE TABLE events_new (LIKE events INCLUDING DEFAULTS INCLUDING CONSTRAINTS, PRIMARY KEY (sensor, number, at)) PARTITION BY RANGE (at);
CREATE INDEX events_new_failed ON events_new (source, at) WHERE kind = 'login_failed';
CREATE INDEX events_new_taken_in ON events_new (taken_in) INCLUDE (kind, severity);

DO $$ BEGIN
    EXECUTE format('ALTER TABLE events ADD CONSTRAINT events_before_cut CHECK (at < %L) NOT VALID', (SELECT cut FROM days_cut));
END $$;
```
:::

:::solution changes/013_days_check.sql
```sql
--! finish
ALTER TABLE events VALIDATE CONSTRAINT events_before_cut;
```
:::

:::solution changes/014_days_swap.sql
```sql
--! finish
-- Only names and notes in the catalog change here. No row is moved or read, so it takes milliseconds.
ALTER TABLE events DROP CONSTRAINT events_pkey;
ALTER TABLE events ADD CONSTRAINT events_before_pkey PRIMARY KEY USING INDEX events_key;
ALTER TABLE events RENAME TO events_before;
ALTER TABLE events_new RENAME TO events;
DO $$ BEGIN
    EXECUTE format('ALTER TABLE events ATTACH PARTITION events_before FOR VALUES FROM (MINVALUE) TO (%L)', (SELECT cut FROM days_cut));
END $$;
ALTER TABLE events_before DROP CONSTRAINT events_before_cut;
DROP TABLE days_cut;
```
:::

:::solution changes/015_tidy.sql
```sql
--! finish
-- `jobs` is small, but every line in it is written and deleted. Clean up after 1,000 dead lines, not after 20 percent.
ALTER TABLE jobs SET (autovacuum_vacuum_scale_factor = 0, autovacuum_vacuum_threshold = 1000, autovacuum_vacuum_cost_delay = 0);

-- Someone who opened a transaction and went to lunch holds up the cleaning of every table.
DO $$ BEGIN
    EXECUTE format('ALTER DATABASE %I SET idle_in_transaction_session_timeout = ''60s''', current_database());
END $$;
```
:::

:::solution smokebell/__main__.py
```python
"""python -m smokebell deploy [finish] | send [SENSORS] [EACH] | gaps | worker | pager | days [KEEP]
python -m smokebell alarms | board | take ALARM WHO | close ALARM WHO VERDICT"""

import sys
from functools import partial

from . import days, desk, intake, pager, sensors, worker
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
                if not left:
                    days.tidy(conn)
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
        case "days":
            with connect() as conn:
                print("\n".join(days.tidy(conn, *map(int, args))) or "nothing to do")
                for part in days.parts(conn):
                    print(f"{part.name:16} until {part.until:%Y-%m-%d %H:%M}  {part.bytes / 2**20:>8,.1f} MB")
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

:::solution smokebell/days.py
```python
"""One table per day. New days are made ahead of time, and old ones are dropped whole."""

from datetime import datetime, timedelta, timezone

import psycopg

DAY = timedelta(days=1)

PARTS = """
SELECT c.relname AS name, i.inhdetachpending AS half_gone, pg_total_relation_size(c.oid) AS bytes,
       substring(pg_get_expr(c.relpartbound, c.oid) FROM $$FROM \\('(.+?)'\\)$$)::timestamptz AS first,
       substring(pg_get_expr(c.relpartbound, c.oid) FROM $$TO \\('(.+?)'\\)$$)::timestamptz AS until
FROM pg_inherits i JOIN pg_class c ON c.oid = i.inhrelid
WHERE i.inhparent = 'events'::regclass
ORDER BY until
"""


def today() -> datetime:
    return datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)


def parts(conn: psycopg.Connection) -> list:
    return conn.execute(PARTS).fetchall()


def ahead(conn: psycopg.Connection) -> int:
    """For how many whole days after today is there room?"""
    return (max(part.until for part in parts(conn)) - today()).days - 1


def add(conn: psycopg.Connection, day: datetime) -> str:
    """Make the table for one day beside the others, and attach it when it's done. That stops nobody."""
    name = f"events_{day:%Y%m%d}"
    with conn.transaction():
        conn.execute(f"CREATE TABLE {name} (LIKE events INCLUDING DEFAULTS INCLUDING CONSTRAINTS)")
        conn.execute(
            f"ALTER TABLE events ATTACH PARTITION {name} FOR VALUES FROM ('{day.isoformat()}') TO ('{(day + DAY).isoformat()}')"
        )
    return name


def tidy(conn: psycopg.Connection, keep: int = 30, room: int = 3) -> list[str]:
    """Room for the next days, and nothing older than `keep` days. Run it every day; twice does no harm."""
    done, first = [], max(part.until for part in parts(conn))
    while first <= today() + room * DAY:
        done.append(f"new   {add(conn, first)}")
        first += DAY
    for part in parts(conn):
        if part.half_gone:  # a DETACH that was interrupted
            conn.execute(f"ALTER TABLE events DETACH PARTITION {part.name} FINALIZE")
        elif part.until <= today() - keep * DAY:
            conn.execute(f"ALTER TABLE events DETACH PARTITION {part.name} CONCURRENTLY")
        else:
            continue
        conn.execute(f"DROP TABLE {part.name}")
        done.append(f"gone  {part.name}")
    return done
```
:::

:::solution tests/__init__.py
```python
"""The tests use a database of their own, and every test starts with empty tables."""

import unittest
from datetime import datetime, timezone

from smokebell import days, db, live

db.URL = db.URL.rsplit("/", 1)[0] + "/smokebell_test"
live.URL = live.URL.rsplit("/", 1)[0] + "/1"


def setUpModule() -> None:
    """Build the database from nothing, once for each file with tests."""
    with db.connect(url=db.URL.rsplit("/", 1)[0] + "/postgres") as conn:
        conn.execute("DROP DATABASE IF EXISTS smokebell_test WITH (FORCE)")
    db.create()
    with db.connect() as conn:
        db.deploy(conn, finish=True)
        days.tidy(conn)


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

:::solution tests/test_days.py
```python
from unittest import mock

import psycopg

from smokebell import days, db, worker
from smokebell.intake import take_in

from . import Case, event, setUpModule  # noqa: F401


class Days(Case):
    def names(self) -> list[str]:
        return [part.name for part in days.parts(self.conn)]

    def test_there_is_room_for_three_days(self):
        self.assertGreaterEqual(days.ahead(self.conn), 3)
        self.assertEqual(days.tidy(self.conn), [])

    def test_the_same_event_twice_is_stored_once_in_parts_too(self):
        batch = [event(1), event(2, kind="malware")]
        self.assertEqual((take_in(self.conn, batch), take_in(self.conn, batch)), (2, 0))
        self.assertEqual(worker.step(self.conn), 2)

    def test_forty_days_come_and_go(self):
        real = days.today()
        for later in range(1, 40):
            with mock.patch.object(days, "today", lambda: real + later * days.DAY):
                days.tidy(self.conn, keep=5)
                self.assertGreaterEqual(days.ahead(self.conn), 3)
                self.assertLessEqual(len(self.names()), 10)
        self.assertNotIn("events_before", self.names())
        setUpModule()

    def test_a_detach_that_was_interrupted_is_finished(self):
        first = max(part.until for part in days.parts(self.conn))
        name = days.add(self.conn, first)
        with db.connect("report") as report, report.transaction():
            report.execute("SELECT count(*) FROM events")  # DETACH ... CONCURRENTLY waits for this one
            with self.assertRaises(psycopg.errors.QueryCanceled):
                self.conn.execute("SET statement_timeout = '300ms'")
                self.conn.execute(f"ALTER TABLE events DETACH PARTITION {name} CONCURRENTLY")
        self.conn.execute("RESET statement_timeout")
        self.assertEqual(days.tidy(self.conn), [f"gone  {name}"])
```
:::

:::solution lab/lunch.py
```python
"""Somebody opens a transaction and goes to lunch. What does the queue do? Run it with: python -m lab.lunch"""

import statistics
import threading
import time

from smokebell import db, sensors, worker
from smokebell.intake import take_in

STATE = "SELECT n_dead_tup, pg_total_relation_size('jobs') / 1048576 FROM pg_stat_user_tables WHERE relname = 'jobs'"


def main() -> None:
    stop, rounds = threading.Event(), []

    def sender(n: int) -> None:
        stream = sensors.events(f"lunch-{n}", seed=time.time_ns())
        with db.connect("lunch") as conn:
            first = time.time_ns()
            while not stop.is_set():
                take_in(
                    conn, [event | {"number": event["number"] + first} for event in (next(stream) for _ in range(50))]
                )
                time.sleep(0.03)

    def judge() -> None:
        with db.connect("judge") as conn:
            while not stop.is_set():
                start = time.perf_counter()
                if worker.judge(conn):
                    rounds.append(time.perf_counter() - start)
                time.sleep(0.002)

    threads = [threading.Thread(target=sender, args=[n]) for n in range(4)] + [
        threading.Thread(target=judge) for _ in range(2)
    ]
    with db.connect("lab") as conn, db.connect("lunch break") as lunch:
        conn.execute("TRUNCATE jobs")
        for thread in threads:
            thread.start()
        lunch.execute("SET idle_in_transaction_session_timeout = 0")
        for second in range(0, 150, 10):
            if second == 30:
                lunch.execute("BEGIN ISOLATION LEVEL REPEATABLE READ; SELECT 1 FROM deployed")
            if second == 100:
                lunch.execute("COMMIT")
            rounds.clear()
            time.sleep(10)
            dead, size = conn.execute(STATE).fetchone()
            who = "at lunch" if 30 <= second < 100 else ""
            print(
                f"{second + 10:>4} s   a batch takes {statistics.median(rounds) * 1000:>5.1f} ms   dead lines {dead:>9,}   jobs has {size:>3} MB   {who}",
                flush=True,
            )
        stop.set()
        for thread in threads:
            thread.join()


if __name__ == "__main__":
    main()
```
:::

:::solution lab/old_days.py
```python
"""Throw away a million old events, row by row and as a whole day. It goes on where python -m lab.in_use stopped."""

import time

from smokebell import days, db

from .in_use import traffic

ONE_DAY = """
INSERT INTO events (sensor, number, at, kind, source, about, severity)
SELECT 'big', n, %s + n * interval '80 milliseconds', 'login_failed', '10.0.0.0'::inet + n %% 200000, 'user' || n %% 5000, 2
FROM generate_series(1, 1000000) n
"""


def measure(conn, name: str, work) -> None:
    def state():
        return conn.execute("SELECT pg_current_wal_lsn() - '0/0', pg_database_size(current_database())").fetchone()

    log, size = state()
    with traffic(name):
        work()
    log_after, size_after = state()
    print(
        f"    written to the log {(log_after - log) / 2**20:,.0f} MB, the database went from {size / 2**20:,.0f} to {size_after / 2**20:,.0f} MB"
    )


if __name__ == "__main__":
    with db.connect("lab") as conn:
        measure(
            conn,
            "DELETE of a million rows",
            lambda: conn.execute(
                "DELETE FROM events WHERE (sensor, number) IN (SELECT sensor, number FROM events WHERE sensor LIKE 'old-%%' ORDER BY number LIMIT 1000000)"
            ),
        )
        with traffic("python -m smokebell deploy finish"):
            db.deploy(conn, finish=True, say=print)
            print("\n".join(days.tidy(conn)))
        first = max(part.until for part in days.parts(conn))
        name = days.add(conn, first)
        conn.execute(ONE_DAY, [first])
        conn.execute("CHECKPOINT")
        time.sleep(1)

        def drop() -> None:
            conn.execute(f"ALTER TABLE events DETACH PARTITION {name} CONCURRENTLY")
            conn.execute(f"DROP TABLE {name}")

        print()
        print(
            f"{name}: {conn.execute('SELECT pg_size_pretty(pg_total_relation_size(%s::regclass))', [name]).fetchone()[0]}"
        )
        measure(conn, "a whole day: DETACH and DROP", drop)
```
:::

## Self-check

> [!CHECK]
> - Why doesn't a table get smaller when you delete rows?
> - Why does the key of a table in parts need the column that divides it?
> - How do ten million rows get into a new table without being moved?
> - How can a transaction that does nothing slow down a table that it never touched?

## Checkpoint

The desk could run for years now without filling up its disk. What's missing is what a running system needs around it: a door for hundreds of sensors, numbers that tell you how it's doing, and proof that it survives a bad day. That's F2.6, the last lesson of this level.
