---
title: "F2.1: Never lose an event"
group: "Level 2: Running (smokebell)"
summary: Take in events from many sensors at once, store each one exactly once although the network loses answers, and measure what makes storing fast.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, python, blue-team]
---
## What you'll build

cinderstock from level 1 had its nights to itself. **smokebell** never does. It's an alarm desk: sensors send it events all day and night, it decides what's worth an alarm, and people work through the alarms while the next events come in. In this lesson it learns to take events in:

```text
$ python -m smokebell deploy
new: 001_events.sql
$ python -m smokebell send 8 5000
40,000 events in 1.0 s, that's 38,311 per second, 0 batches sent again
$ python -m smokebell gaps
0 gaps
```

Eight sensors have sent 5,000 events each, all at the same time. And the program can prove that none is missing.

## What you'll learn

- Why "sent" and "stored" aren't the same, and what to do about it
- A key that makes it safe to send everything twice
- What a commit costs, and what you lose if you don't wait for it
- Tests that cut connections on purpose

## Before you start

You need Docker, and Python 3.11 or newer. The heart of each lesson is SQL. Python plays the sensors and the workers, and if you've done [the Python projects](/tracks/python-projects), you can read all of it.

```bash
mkdir smokebell && cd smokebell
python3 -m venv .venv && source .venv/bin/activate
# copy the files from the end of this lesson, then:
chmod +x lab/crash.sh
pip install -r requirements.txt
docker compose up -d
```

PostgreSQL listens on port 5529 here, so it doesn't get in the way of another one on your computer. The password `dev` is fine for a database that only your own computer can reach, and for nothing else.

## Step 1: a name for each event

A sensor sends a batch of events and waits for an answer. The answer doesn't come. What happened?

```text
sensor  ---- batch ---->  X                    lost on the way: nothing is stored
sensor  ---- batch ---->  stored
        X  <--- "ok" ---                       only the answer is lost: everything is stored
```

**From the sensor's side, the two look the same.** If it doesn't send again, events are lost in the first case. If it does, they're stored twice in the second. No clever network code gets you out of this.

The way out is to make sending twice harmless. For that, an event needs a name that stays the same however often it's sent. So each sensor numbers its events:

```sql
-- Every event comes from a sensor, and each sensor numbers its own events: 1, 2, 3, ...
-- So an event has a name that doesn't change, however often it's sent.
CREATE TABLE events (
    sensor   text        NOT NULL,
    number   bigint      NOT NULL CHECK (number > 0),
    at       timestamptz NOT NULL,              -- when it happened, by the sensor's clock
    kind     text        NOT NULL,              -- login_failed, login_ok, malware, ...
    source   inet,                              -- where it came from, if the sensor knows
    about    text        NOT NULL,              -- the account or machine it's about
    taken_in timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (sensor, number)
);
```

`PRIMARY KEY (sensor, number)` does two jobs. It keeps out what we already have. And because the numbers have no holes, a missing one shows. That's what `gaps` looks for:

```sql
SELECT sensor, last + 1 AS first_missing, number - 1 AS last_missing
FROM (SELECT sensor, number, lag(number, 1, 0::bigint) OVER (PARTITION BY sensor ORDER BY number) AS last FROM events) e
WHERE number > last + 1
ORDER BY sensor, number
```

You could give each event a random UUID instead. That keeps doubles out just as well, but it can't tell you that something is missing.

There are two times in the table, and you need both. `at` is when it happened, by the sensor's clock. `taken_in` is when we stored it, by ours. After a night without a network, they're hours apart.

## Step 2: store a batch

```python
STORE = """
INSERT INTO events (sensor, number, at, kind, source, about)
SELECT * FROM unnest(%s::text[], %s::bigint[], %s::timestamptz[], %s::text[], %s::inet[], %s::text[])
ORDER BY 1, 2
ON CONFLICT DO NOTHING
```

`unnest` turns lists into rows, so a hundred events are one statement and one trip to the server. `ON CONFLICT DO NOTHING` skips what's there.

`ORDER BY 1, 2` looks useless and isn't. Say a sensor gave up waiting and sends the same batch over a second connection, while the first one is still at work. If the two store the same events in a different order, each can end up waiting for the other: a **deadlock**. If everybody goes in the same order, that can't happen.

```python
def take_in(conn: psycopg.Connection, events: list[dict]) -> int:
    """Store a batch. When this returns, the events are safe. Returns how many of them were new."""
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

The order is the whole point. First the transaction ends, and then the function returns. **"I have it" may only be said after the commit.**

## Step 3: a sensor that doesn't give up

```python
def send(sensor: str, stream: Iterator[dict], total: int, batch: int = 100, store: Callable = take_in) -> int:
    """Send `total` events. A batch counts as sent when the answer has come, and not before. Returns the number of retries."""
    conn, retries = None, 0
    while total > 0:
        waiting = [next(stream) for _ in range(min(batch, total))]
        pause = 0.05
        while True:
            try:
                conn = conn or connect(sensor)
                store(conn, waiting)
                break
            except psycopg.OperationalError:  # the connection broke. Was it stored? Nobody knows, so send it again
                conn, retries = None, retries + 1
                time.sleep(pause * random.uniform(0.5, 1.5))
                pause = min(pause * 2, 5)
        total -= len(waiting)
    if conn:
        conn.close()
    return retries
```

Two details matter here:

- After an error, the sensor doesn't try to find out whether the batch was stored. It sends it again.
- It waits a little longer each time, and never exactly the same time as the others. If a thousand sensors lose their connection at once and all come back in the same second, they knock the server over again.

## Break it: lose one answer in twenty

`lab/lossy.py` stores each batch and then, for one in twenty, pretends that the answer got lost. Once with a table that has no key, and once with ours:

```text
$ python -m lab.lossy
no key       sent 40,000   sent again 21 batches   stored 42,100
with a key   sent 40,000   sent again 24 batches   stored 40,000
```

With no key, 21 batches are in the table twice. For a rule that counts failed logins, five failures now look like ten.

## Step 4: what can't be stored

A sensor has a wrong clock, another one sends half a line. One bad event mustn't stop the 99 others in its batch, and it mustn't vanish either:

```python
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
    return sensor, number, at, kind, str(ipaddress.ip_address(source)) if source else None, about
```

What doesn't pass goes to `refused`, with the reason. The limits aren't there to be strict. Each one keeps out something that PostgreSQL can't store, and that would make the **whole batch** fail, again and again: a text with a zero byte, half a character, an address with a zone such as `fe80::1%eth0`, or a name so long that it doesn't fit in the index.

> [!TIP]
> Values like these are found by throwing rubbish at the function: twenty thousand events with two random fields replaced by something nasty. If one of them ends in an error instead of in `refused`, you've found a batch that would have been sent forever.

## Step 5: make it fast

```python
"""Three ways to store the same 40,000 events. Run it with: python -m lab.speed"""

from smokebell import db, sensors
from smokebell.intake import take_in


def one_by_one(conn, events):
    for event in events:
        take_in(conn, [event])


db.create()
with db.connect() as conn:
    db.deploy(conn)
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

```text
$ python -m lab.speed
one event per commit                        1,190 events per second
20 events per commit                       15,716 events per second
100 events per commit                      38,899 events per second
1,000 events per commit                    61,564 events per second
one event, without waiting for the disk     1,283 events per second
```

These are from a computer with four cores, which plays the sensors as well. Yours will differ.

A commit means a trip to the server and back, and a wait until the disk really has the data. It costs the same for one event as for a hundred. So **the batch is the biggest thing you can do for speed**, by a factor of thirty here. Between 100 and 1,000 you gain less, and an event waits longer for its batch to fill up.

The last line is a setting that many guides recommend: `synchronous_commit = off`. PostgreSQL then says "done" before the data is on the disk. On this fast disk it brings 8 percent. What does it cost?

## Break it: pull the plug

`lab/crash.sh` kills PostgreSQL while a sensor is sending, starts it again and counts:

```text
$ lab/crash.sh off
the sensor was told: 3,718 events are safe
after the crash:     3,608 are there
$ lab/crash.sh on
the sensor was told: 2,277 events are safe
after the crash:     2,277 are there
```

110 events are gone, and nobody will send them again, because the sensor was told that they're safe. For a counter on a web page, that can be fine. For us, a gap at the moment of a crash is exactly what an attacker would wish for. The setting stays on.

## Step 6: tests with scissors

```python
def test_nothing_is_lost_or_stored_twice_when_connections_break(self):
    stop = threading.Event()

    def cut() -> None:
        with db.connect("scissors") as conn:
            while not stop.is_set():
                conn.execute(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name LIKE 'smokebell sensor%' ORDER BY random() LIMIT 1"
                )
                time.sleep(0.05)

    scissors = threading.Thread(target=cut)
    scissors.start()
    _, retries = sensors.crowd(4, 3000, batch=50)
    stop.set()
    scissors.join()
    self.assertGreater(retries, 0)
    self.assertEqual(self.one("SELECT count(*) FROM events"), 12000)
    self.assertEqual(
        self.one("SELECT count(*) FROM (SELECT sensor FROM events GROUP BY sensor HAVING max(number) = 3000) s"), 4
```

While four sensors send, a second thread cuts their connections, twenty times a second. In the end, all 12,000 events are there, each one once. The line `assertGreater(retries, 0)` is easy to forget: it makes sure that the scissors really cut something. **A test that breaks things has to check that something broke.**

```text
$ python -m unittest 2>&1 | tail -3
Ran 4 tests in 0.952s

OK
```

## Practice

**1.** A sensor's disk is replaced, and it starts counting at 1 again. What happens to its events, and what would you change?

:::hint
Look at `ON CONFLICT DO NOTHING`, and at what `take_in` returns.
:::

:::answer
They're thrown away without a word, because we "already have" numbers 1, 2 and 3. That's the most dangerous case in this lesson. Give each start of a counter its own name: the sensor makes up a random number when it begins to count, and sends it along. The key becomes `(sensor, run, number)`. Until then, `take_in` returns 0 for a batch it has never seen, and that's worth a line in a log.
:::

**2.** Write a query that shows for each sensor how far its clock is off, from the events of the last hour.

:::hint
An event can arrive late for many reasons, but never early. So the smallest difference between `taken_in` and `at` is the interesting one.
:::

:::solution
```sql
SELECT sensor, min(taken_in - at) AS shortest_way
FROM events
WHERE taken_in > now() - interval '1 hour'
GROUP BY sensor
ORDER BY abs(extract(epoch FROM min(taken_in - at))) DESC;
```

Below zero, the sensor's clock is ahead of ours. Well above zero, for all of its events, it's behind, or the sensor has a very slow way to us. A few milliseconds are normal.
:::

**3.** Somebody suggests that the server should answer first and store afterwards, because the sensors would wait less. What do you say?

:::answer
Then "ok" means "I've heard you", and a crash in between loses events that nobody sends again. It's the same trade as `synchronous_commit = off`, made in another place. If the sensors wait too long, let them send bigger batches, or several at once.
:::

## The files

:::solution compose.yml
```yaml
services:
  postgres:
    image: postgres:19
    command: -c shared_preload_libraries=pg_stat_statements -c max_connections=400
    environment: { POSTGRES_PASSWORD: dev }
    ports: ["127.0.0.1:5529:5432"]
    volumes: ["pgdata:/var/lib/postgresql"]
volumes:
  pgdata:
```
:::

:::solution requirements.txt
```text
psycopg[binary]>=3.2
```
:::

:::solution .gitignore
```text
__pycache__/
*.log
```
:::

:::solution changes/001_events.sql
```sql
-- Every event comes from a sensor, and each sensor numbers its own events: 1, 2, 3, ...
-- So an event has a name that doesn't change, however often it's sent.
CREATE TABLE events (
    sensor   text        NOT NULL,
    number   bigint      NOT NULL CHECK (number > 0),
    at       timestamptz NOT NULL,              -- when it happened, by the sensor's clock
    kind     text        NOT NULL,              -- login_failed, login_ok, malware, ...
    source   inet,                              -- where it came from, if the sensor knows
    about    text        NOT NULL,              -- the account or machine it's about
    taken_in timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (sensor, number)
);

-- What we couldn't use, with the reason. Nothing disappears without a trace.
CREATE TABLE refused (
    id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    taken_in timestamptz NOT NULL DEFAULT now(),
    reason   text NOT NULL,
    event    text NOT NULL                      -- not jsonb: that refuses some broken lines too
);
```
:::

`smokebell/__init__.py` is empty.

:::solution smokebell/__main__.py
```python
"""python -m smokebell deploy | send [SENSORS] [EACH] | gaps"""

import sys

from . import sensors
from .db import connect, create, deploy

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
                print("\n".join(f"new: {name}" for name in deploy(conn)) or "nothing new")
        case "send":
            count, each = int(args[0]) if args else 8, int(args[1]) if len(args) > 1 else 5000
            seconds, retries = sensors.crowd(count, each)
            print(
                f"{count * each:,} events in {seconds:.1f} s, that's {count * each / seconds:,.0f} per second, {retries} batches sent again"
            )
        case "gaps":
            with connect() as conn:
                rows = conn.execute(GAPS).fetchall()
            for row in rows:
                print(f"{row.sensor}: {row.first_missing} to {row.last_missing} never came")
            print(f"{len(rows)} gaps")
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution smokebell/db.py
```python
"""Connections, and the changes that build the database."""

import os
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


def deploy(conn: psycopg.Connection) -> list[str]:
    """Run each file in changes/ that hasn't been run here. Returns their names."""
    conn.execute("CREATE TABLE IF NOT EXISTS deployed (file text PRIMARY KEY, at timestamptz NOT NULL DEFAULT now())")
    done = {row.file for row in conn.execute("SELECT file FROM deployed")}
    new = [path for path in sorted(CHANGES.glob("*.sql")) if path.name not in done]
    for path in new:
        with conn.transaction():
            conn.execute(path.read_text())
            conn.execute("INSERT INTO deployed (file) VALUES (%s)", [path.name])
    return [path.name for path in new]
```
:::

:::solution smokebell/intake.py
```python
"""Take in events: check them, store them, and only then say that we have them."""

import ipaddress
import json
from datetime import datetime, timedelta, timezone

import psycopg

OLDEST, NEWEST = timedelta(days=3), timedelta(minutes=5)

STORE = """
INSERT INTO events (sensor, number, at, kind, source, about)
SELECT * FROM unnest(%s::text[], %s::bigint[], %s::timestamptz[], %s::text[], %s::inet[], %s::text[])
ORDER BY 1, 2
ON CONFLICT DO NOTHING
"""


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
    return sensor, number, at, kind, str(ipaddress.ip_address(source)) if source else None, about


def take_in(conn: psycopg.Connection, events: list[dict]) -> int:
    """Store a batch. When this returns, the events are safe. Returns how many of them were new."""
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

:::solution smokebell/sensors.py
```python
"""Invented sensors. They send, wait for the answer, and send again until they get one."""

import random
import threading
import time
from collections.abc import Callable, Iterator
from datetime import datetime, timezone

import psycopg

from .db import connect
from .intake import take_in

QUIET = ["login_ok"] * 6 + ["login_failed"] * 3 + ["usb_plugged"]


def events(sensor: str, seed: int = 0) -> Iterator[dict]:
    """An endless, ordinary day at one sensor."""
    dice, number = random.Random(f"{sensor}/{seed}"), 0
    while True:
        number += 1
        yield {
            "sensor": sensor,
            "number": number,
            "at": datetime.now(timezone.utc).isoformat(),
            "kind": dice.choice(QUIET),
            "source": f"10.{dice.randrange(40)}.{dice.randrange(256)}.{dice.randrange(1, 255)}",
            "about": f"user{dice.randrange(5000)}",
        }


def send(sensor: str, stream: Iterator[dict], total: int, batch: int = 100, store: Callable = take_in) -> int:
    """Send `total` events. A batch counts as sent when the answer has come, and not before. Returns the number of retries."""
    conn, retries = None, 0
    while total > 0:
        waiting = [next(stream) for _ in range(min(batch, total))]
        pause = 0.05
        while True:
            try:
                conn = conn or connect(sensor)
                store(conn, waiting)
                break
            except psycopg.OperationalError:  # the connection broke. Was it stored? Nobody knows, so send it again
                conn, retries = None, retries + 1
                time.sleep(pause * random.uniform(0.5, 1.5))
                pause = min(pause * 2, 5)
        total -= len(waiting)
    if conn:
        conn.close()
    return retries


def crowd(sensors: int, each: int, batch: int = 100, store: Callable = take_in) -> tuple[float, int]:
    """Many sensors at once. Returns the seconds it took, and how often a batch was sent again."""
    retries: list[int] = []
    threads = [
        threading.Thread(
            target=lambda name=f"sensor-{n:02}": retries.append(send(name, events(name), each, batch, store))
        )
        for n in range(1, sensors + 1)
    ]
    start = time.perf_counter()
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return time.perf_counter() - start, sum(retries)
```
:::

:::solution tests/__init__.py
```python
"""The tests use a database of their own, and every test starts with empty tables."""

import unittest
from datetime import datetime, timezone

from smokebell import db

db.URL = db.URL.rsplit("/", 1)[0] + "/smokebell_test"


def setUpModule() -> None:
    """Build the database from nothing, once for each file with tests."""
    with db.connect(url=db.URL.rsplit("/", 1)[0] + "/postgres") as conn:
        conn.execute("DROP DATABASE IF EXISTS smokebell_test WITH (FORCE)")
    db.create()
    with db.connect() as conn:
        db.deploy(conn)


class Case(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = db.connect()
        self.addCleanup(self.conn.close)
        tables = self.conn.execute(
            "SELECT string_agg(relid::regclass::text, ', ') FROM pg_stat_user_tables WHERE relname <> 'deployed'"
        ).fetchone()[0]
        self.conn.execute(f"TRUNCATE {tables} RESTART IDENTITY")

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

:::solution tests/test_intake.py
```python
import threading
import time
from datetime import datetime, timedelta, timezone

from smokebell import db, sensors
from smokebell.intake import take_in

from . import Case, event, setUpModule  # noqa: F401

NOW = datetime.now(timezone.utc)


class Intake(Case):
    def test_the_same_batch_twice_is_stored_once(self):
        batch = [event(1), event(2)]
        self.assertEqual(take_in(self.conn, batch), 2)
        self.assertEqual(take_in(self.conn, [*batch, event(3)]), 1)
        self.assertEqual(self.one("SELECT count(*) FROM events"), 3)

    def test_a_bad_event_is_kept_with_a_reason_and_the_rest_goes_in(self):
        bad = [
            event(0),
            event("2"),
            event(3, sensor=""),
            event(4, source="10.0.0.300"),
            event(5, about="a\0b"),
            event(6, at=NOW - timedelta(days=9)),
            event(7, at=NOW + timedelta(hours=1)),
            {**event(8), "at": "2026-12-24T10:00:00"},
            {**event(9), "at": "yesterday"},
            {"sensor": "gate"},
            "nonsense",
            event(11, about="x" * 9999),
            event(12, kind="\ud800"),
            event(13, source="fe80::1%eth0"),
            {**event(14), "at": "0001-01-01T00:00:00+14:00"},
            {**event(15), "source": ["10.0.0.1"]},
        ]
        self.assertEqual(take_in(self.conn, [*bad, event(10)]), 1)
        self.assertEqual(self.one("SELECT count(*) FROM refused WHERE reason <> ''"), len(bad))

    def test_two_connections_send_the_same_events_in_a_different_order(self):
        batch, errors = [event(n) for n in range(1, 3001)], []

        def one(events: list[dict]) -> None:
            try:
                with db.connect() as conn:
                    take_in(conn, events)
            except Exception as err:
                errors.append(err)

        threads = [threading.Thread(target=one, args=[events]) for events in (batch, batch[::-1]) * 3]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual((errors, self.one("SELECT count(*) FROM events")), ([], 3000))

    def test_nothing_is_lost_or_stored_twice_when_connections_break(self):
        stop = threading.Event()

        def cut() -> None:
            with db.connect("scissors") as conn:
                while not stop.is_set():
                    conn.execute(
                        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name LIKE 'smokebell sensor%' ORDER BY random() LIMIT 1"
                    )
                    time.sleep(0.05)

        scissors = threading.Thread(target=cut)
        scissors.start()
        _, retries = sensors.crowd(4, 3000, batch=50)
        stop.set()
        scissors.join()
        self.assertGreater(retries, 0)
        self.assertEqual(self.one("SELECT count(*) FROM events"), 12000)
        self.assertEqual(
            self.one("SELECT count(*) FROM (SELECT sensor FROM events GROUP BY sensor HAVING max(number) = 3000) s"), 4
        )
```
:::

:::solution lab/crash.sh
```bash
#!/usr/bin/env bash
# Kill PostgreSQL while a sensor sends, and compare what it was told with what's there. lab/crash.sh on|off
set -euo pipefail
box=$(docker compose ps -q postgres 2>/dev/null || true); box=${box:-${POSTGRES_BOX:?no container}}
sql() { docker exec -i "$box" psql -U postgres -d smokebell -Atq "$@"; }
sql -c "TRUNCATE events" -c "ALTER DATABASE smokebell SET synchronous_commit = $1"
python - <<'PY' &
import psycopg
from smokebell import db, sensors
from smokebell.intake import take_in
conn, stream, told = db.connect("crash"), sensors.events("gate"), 0
try:
    while True:
        event = next(stream)
        take_in(conn, [event])
        told = event["number"]
except psycopg.OperationalError:
    print(f"the sensor was told: {told:,} events are safe")
PY
sleep 3
docker kill -s KILL "$box" > /dev/null
wait
docker start "$box" > /dev/null
until sql -c "SELECT 1" > /dev/null 2>&1; do sleep 0.3; done
echo "after the crash:     $(sql -c "SELECT to_char(count(*), 'FM999,999') FROM events") are there"
sql -c "ALTER DATABASE smokebell RESET synchronous_commit"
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
    db.deploy(conn)
    conn.execute("DROP TABLE IF EXISTS loose; CREATE TABLE loose (sensor text, number bigint); TRUNCATE events")
    for name, store, table in ("no key", without_key, "loose"), ("with a key", with_key, "events"):
        _, retries = sensors.crowd(8, 5000, 100, store)
        rows = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        print(f"{name:12} sent 40,000   sent again {retries:>2} batches   stored {rows:,}")
    conn.execute("DROP TABLE loose; TRUNCATE events")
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
    db.deploy(conn)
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

## Self-check

> [!CHECK]
> - Why can't a sensor know whether its batch was stored?
> - What can a number per sensor do that a random UUID can't?
> - Which two things does a commit wait for?
> - Why does `ORDER BY` in an `INSERT` prevent a deadlock?

## Checkpoint

You have an entrance that never closes, stores each event exactly once, and keeps what it can't read. But nobody looks at the events yet. In F2.2, workers do, several at once, and they may die at any moment.
