---
title: "F2.2: A queue that loses nothing"
group: "Level 2: Running (smokebell)"
summary: Build a job queue in PostgreSQL that many workers share, open one alarm per attack, send messages to the outside world, and kill workers in the middle of it all.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, python, blue-team]
---
## What you'll build

Workers that take events from a queue and open alarms. Here are 8,000 ordinary events with one attack in between, and three workers that share them:

```text
$ python -m smokebell alarms
   1  burst    203.0.113.7      11:44:13 to 11:44:13  nobody
$ cat pages.log
alarm-1 burst 203.0.113.7
```

Fifteen failed logins, three workers, **one** alarm and one message.

## What you'll learn

- Why "remember the last id" loses events
- `FOR UPDATE SKIP LOCKED`, the heart of every queue in PostgreSQL
- Work inside the database, which happens exactly once, and work outside, which can't
- What to do with a job that always fails

## Break it: remember the last id

The workers have to know what's new. The obvious way is to remember the highest `id` you've seen, and ask for everything above it. It's in thousands of programs. Here eight sensors write, and one reader follows them like this:

```text
$ python -m lab.last_id
stored 40,000   seen by the reader 33,943   never seen 6,057
```

One in seven is never looked at. There was no crash and no error. This is why:

```text
connection A   takes ids 1 to 50 ................... commit
connection B       takes ids 51 to 100 ... commit
reader                                      ^ sees 51 to 100, remembers 100
                                                      ^ 1 to 50 appear, and nobody asks for them
```

An `id` is given out when a row is **written**. The row can be seen when the transaction **ends**. The two orders aren't the same. The same goes for `taken_in > :last_time`, since `now()` is the start of a transaction.

The fault shows only when several connections write at once. On your own computer, with one sensor, it works every time.

## Step 1: a line for each open job

So don't remember what you've done. Write down what's still to do:

```sql
-- One line for each event that nobody has judged yet. It's written with the event and deleted with the result.
CREATE TABLE jobs (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sensor     text        NOT NULL,
    number     bigint      NOT NULL,
    tries      integer     NOT NULL DEFAULT 0,
    not_before timestamptz NOT NULL DEFAULT now(),
    error      text
);
```

The job is written by the same statement as the event:

```python
# One statement: only events that are new get a job, and either both are stored or neither is.
STORE = """
WITH new AS (
    INSERT INTO events (sensor, number, at, kind, source, about)
    SELECT * FROM unnest(%s::text[], %s::bigint[], %s::timestamptz[], %s::text[], %s::inet[], %s::text[])
    ORDER BY 1, 2
    ON CONFLICT DO NOTHING
    RETURNING sensor, number
)
INSERT INTO jobs (sensor, number) SELECT sensor, number FROM new
```

There's no moment at which an event is stored and its job isn't. And an event that comes a second time isn't in `new`, so it gets no second job.

## Step 2: take a hundred, and pass over the rest

```python
# SKIP LOCKED: what another worker has is passed over, so nobody waits.
TAKE = """
WITH mine AS (
    SELECT id FROM jobs
    WHERE not_before <= now() AND (%(id)s::bigint IS NULL OR id = %(id)s)
    ORDER BY id LIMIT %(most)s
    FOR UPDATE SKIP LOCKED
), gone AS (
    DELETE FROM jobs USING mine WHERE jobs.id = mine.id RETURNING jobs.id, jobs.sensor, jobs.number
)
SELECT gone.id AS job, e.* FROM gone JOIN events e USING (sensor, number)
```

Read it from the inside. Find a hundred jobs that are due, lock them, and **pass over those that another worker has locked**. Delete them, and return their events.

Deleting first looks daring. But the transaction isn't over yet:

```python
def judge(conn: psycopg.Connection, most: int = 100, only: int | None = None) -> list[int]:
    """Take up to `most` jobs, and finish them in one transaction. If anything goes wrong, they're back in the queue."""
    with conn.transaction():
        events = conn.execute(TAKE, {"id": only, "most": most}).fetchall()
        found: dict[tuple[str, str], tuple] = {}
        for rule in RULES:
            for name, subject, first, last in rule(conn, events):
                before = found.get((name, subject), (first, last))
                found[name, subject] = min(first, before[0]), max(last, before[1])
        for (name, subject), (first, last) in sorted(
            found.items()
        ):  # always in the same order, or two workers can deadlock
            alarm = {"rule": name, "subject": subject, "first": first, "last": last}
            if not conn.execute(OPEN, alarm).rowcount:
                conn.execute(EXTEND, alarm)
    return [event.job for event in events]
```

Everything is one transaction: taking the jobs, the alarms and the messages. If the worker dies anywhere in it, PostgreSQL undoes all of it, and the jobs are back in the queue within a moment. **The result and the crossed-out job become visible together, or not at all.** For work that stays inside one database, that really is "exactly once".

What does `SKIP LOCKED` bring? In `lab/queues.py`, judging takes 20 ms longer, as if a rule had to look something up. With 1, 2, 4 and 8 workers:

```text
$ python -m lab.queues
waiting for the lock      3,541    3,784    3,804    3,741  jobs per second
SKIP LOCKED               3,608    7,191   13,320   22,358  jobs per second
```

Without it, everybody wants the same first hundred jobs. Eight workers stand in line and do the work of one.

## Step 3: a rule that doesn't care about the order

"Ten failed logins from one address within five minutes." A counter would be simple, if events came in the order in which they happened. They don't. A sensor was offline, or two workers are at it at once.

So the rule doesn't count along. It asks the table:

```python
# Ten failed logins from one address within five minutes. For each failure, `tenth` is the time of the one nine places
# before it. We look five minutes back and five ahead, because events don't arrive in the order in which they happened.
BURST = """
SELECT host(source) AS source, min(tenth) AS first, max(at) AS last
FROM (
    SELECT e.source, e.at, lag(e.at, 9) OVER (PARTITION BY e.source ORDER BY e.at) AS tenth
    FROM (SELECT source, min(at) AS first, max(at) AS last FROM unnest(%s::inet[], %s::timestamptz[]) AS u (source, at) GROUP BY source) new
    JOIN events e ON e.kind = 'login_failed' AND e.source = new.source
                 AND e.at BETWEEN new.first - interval '5 minutes' AND new.last + interval '5 minutes'
) f
WHERE at - tenth <= interval '5 minutes'
GROUP BY source
```

`lag(at, 9)` is the time of the failure nine places earlier. If that's at most five minutes ago, those ten are a burst. And because it looks both back and ahead, it doesn't matter which of the ten arrives last. The test throws failures at it at random times, in random order, and compares it with a simple loop:

```python
def test_the_order_of_arrival_makes_no_difference(self):
    dice = random.Random(7)
    for round_ in range(20):
        self.conn.execute("TRUNCATE events, jobs, alarms, notices")
        times = [dice.uniform(0, 1800) for _ in range(dice.randrange(10, 60))]
        batch = [event(n, at=at(t)) for n, t in enumerate(times, 1)]
        while batch:
            take_in(self.conn, batch[:7])
            batch = batch[7:]
            self.work()
        ordered = sorted(times)
        want = any(b - a <= 300 for a, b in zip(ordered, ordered[9:]))
        self.assertEqual(bool(self.alarms()), want, round_)
```

Is it safe with several workers? Yes, and here's the argument. Events and jobs become visible together. So whoever judges the last of the ten sees all ten.

## Step 4: one attack, one alarm

An attack with 5,000 failures shouldn't wake anybody 5,000 times. The database sees to that:

```sql
-- One attack is one alarm, however many events it has.
CREATE UNIQUE INDEX alarms_open ON alarms (rule, subject) WHERE closed_at IS NULL;
```

A **partial unique index**: for one rule and one subject there can be only one alarm that isn't closed. Closed ones aren't in the index, so there may be as many as you like. Two workers that find the same attack at the same moment both try to open it. One succeeds.

```python
# An alarm that somebody has closed covers everything up to that moment. A late event doesn't open it again.
OPEN = """
WITH alarm AS (
    INSERT INTO alarms (rule, subject, first_at, last_at)
    SELECT %(rule)s, %(subject)s, %(first)s, %(last)s
    WHERE NOT EXISTS (SELECT 1 FROM alarms WHERE rule = %(rule)s AND subject = %(subject)s AND closed_at >= %(last)s)
    ON CONFLICT (rule, subject) WHERE closed_at IS NULL DO NOTHING
    RETURNING id
)
INSERT INTO notices (alarm_id) SELECT id FROM alarm
```

In `judge`, the alarms are sorted before they're written. If you take `sorted` out, the test with six workers and fifty alarms fails with a deadlock: worker A has opened `ws-07` and wants `ws-14`, and worker B the other way round. It's the same reason as for the `ORDER BY` in F2.1.

## Step 5: a message to the outside

The message goes to a service that wakes people up. PostgreSQL can't undo a phone call. So other rules apply, and there are three wrong ways:

- **Call inside the transaction.** The transaction then stays open for as long as the call takes. And if the commit fails afterwards, somebody was woken up for an alarm that doesn't exist.
- **Commit first, then call.** If the program dies in between, nobody is ever called.
- **Mark it as sent, then call.** The same, with a lie in the table.

So the message is first written down, in the same transaction as the alarm. Another program sends it. This is called an **outbox**. The sender takes a message for a limited time, a **lease**:

```python
# Take one message for 30 seconds. If we die, the time runs out and somebody else gets it.
LEASE = """
UPDATE notices n SET tries = tries + 1, leased_until = now() + interval '30 seconds' * least(tries + 1, 20)
FROM alarms a
WHERE a.id = n.alarm_id AND n.id = (
    SELECT id FROM notices WHERE sent_at IS NULL AND leased_until <= now()
    ORDER BY leased_until LIMIT 1 FOR UPDATE SKIP LOCKED
)
RETURNING n.id, n.alarm_id, a.rule, a.subject
```

```python
def step(conn: psycopg.Connection) -> int:
    notice = conn.execute(LEASE).fetchone()  # a transaction of its own, over before we call anybody
    if not notice:
        return 0
    try:
        page(f"alarm-{notice.alarm_id}", f"{notice.rule} {notice.subject}")
    except OSError as err:
        print(f"pager: {err}", flush=True)  # the lease runs out, and then it's tried again
        return 1
    conn.execute("UPDATE notices SET sent_at = now() WHERE id = %s", [notice.id])
```

If the sender dies, the lease runs out, and another one takes over. If it dies **after** the call and before the last line, the message goes out twice. You can't prevent that. But both have the same key, `alarm-17`, and the service on the other side can drop the second one. Most services that take payments or send messages have a field for such a key.

> [!NOTE]
> Inside the database: exactly once. Outside: at least once, with a key. Whoever promises you "exactly once" across two systems has hidden the key somewhere, or hasn't tested it.

## Step 6: a job that always fails

One event has something in it that a rule can't handle. The batch fails and goes back to the queue. The worker takes the same hundred again. And again. **One bad event stops everything.**

```python
def one_at_a_time(conn: psycopg.Connection, most: int) -> int:
    """Something in this batch can't be judged. Find out what it is, and let the others through."""
    done = 0
    for (job,) in conn.execute("SELECT id FROM jobs WHERE not_before <= now() ORDER BY id LIMIT %s", [most]).fetchall():
        try:
            done += len(judge(conn, 1, only=job))
        except psycopg.OperationalError:
            raise
        except Exception as err:
            conn.execute(FAILED, {"id": job, "error": f"{type(err).__name__}: {err}"})
    conn.execute(GIVE_UP, [MOST_TRIES])
    return done
```

When a batch fails, the worker goes through it one by one. The 99 good ones get through. The bad one is tried again after 1, 2, 4 and 8 seconds, in case the reason goes away by itself. After five tries it moves to `stuck`, with the error next to it. There a person can look at it, and the queue is free.

`OperationalError` isn't counted as a try. That's a broken connection, and the event can't help it.

## Step 7: kill -9

```python
def test_workers_that_are_killed_lose_nothing(self):
    streams = {f"sensor-{n}": sensors.attack(f"sensor-{n}", f"198.51.100.{n}", 12) for n in range(6)}
    for name, stream in streams.items():
        sensors.send(name, stream, 4000)

    def start() -> subprocess.Popen:
        return subprocess.Popen(
            [sys.executable, "-m", "smokebell", "worker"], env={**os.environ, "SMOKEBELL_DB": db.URL}
        )

    workers, killed, dice = [start() for _ in range(3)], 0, random.Random(1)
    while self.one("SELECT count(*) FROM jobs"):
        time.sleep(0.2)
        if killed < 6:
            victim = dice.randrange(3)
            workers[victim].kill()
            workers[victim].wait()
            workers[victim], killed = start(), killed + 1
    while (
        self.one(
            "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() AND application_name = 'smokebell worker'"
        )
        < 3
    ):
        time.sleep(0.05)
    for process in workers:
        process.terminate()
    self.assertEqual([process.wait(10) for process in workers], [0, 0, 0])
    self.assertGreater(killed, 2)
    self.assertEqual(self.one("SELECT count(*) FROM stuck"), 0)
    self.assertEqual(Counter(self.alarms()), Counter(("burst", f"198.51.100.{n}") for n in range(6)))
```

`kill()` is `kill -9`. The worker can't say goodbye, close a file or finish a line. It happens again and again while 24,000 events are being judged. In the end the queue is empty, and the six attacks are six alarms.

```text
$ python -m unittest 2>&1 | tail -3
Ran 14 tests in 7.238s

OK
```

## Practice

**1.** Malware is more urgent than a failed login. How would you let urgent jobs go first, and what new problem do you get?

:::answer
Add a column `urgent` to `jobs`, set it when the event is stored, and write `ORDER BY urgent DESC, id`. An index on `(urgent DESC, id)` keeps it fast. The new problem: if urgent jobs never stop coming, the others are never judged. A simple cure is one worker that ignores the urgency, so there's always somebody for the rest.
:::

**2.** Someone has fixed the rule. Write the statement that puts the stuck jobs back into the queue.

:::solution
```sql
WITH again AS (DELETE FROM stuck RETURNING sensor, number)
INSERT INTO jobs (sensor, number) SELECT sensor, number FROM again;
```

It's one statement, so no job can be in both tables or in neither. They get new ids and start with no tries.
:::

**3.** With an empty queue, a worker asks once a second. Would `LISTEN` and `NOTIFY` be better?

:::answer
They can wake a worker at once, so an alarm comes up to a second earlier. But a notification isn't kept: whoever isn't connected at that moment never gets it. So you'd still have to ask from time to time. Build the asking first. It's what makes the system right. Then add `NOTIFY` if a second is really too long.
:::

## The files

:::solution changes/002_queue.sql
```sql
-- One line for each event that nobody has judged yet. It's written with the event and deleted with the result.
CREATE TABLE jobs (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sensor     text        NOT NULL,
    number     bigint      NOT NULL,
    tries      integer     NOT NULL DEFAULT 0,
    not_before timestamptz NOT NULL DEFAULT now(),
    error      text
);

-- Jobs that failed too often. A person has to look at them.
CREATE TABLE stuck (LIKE jobs, stuck_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (id));

CREATE TABLE alarms (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    rule      text        NOT NULL,
    subject   text        NOT NULL,             -- the address or machine it's about
    first_at  timestamptz NOT NULL,
    last_at   timestamptz NOT NULL,
    opened_at timestamptz NOT NULL DEFAULT now(),
    taken_by  text,
    closed_at timestamptz,
    verdict   text,
    CHECK ((closed_at IS NULL) = (verdict IS NULL))
);
-- One attack is one alarm, however many events it has.
CREATE UNIQUE INDEX alarms_open ON alarms (rule, subject) WHERE closed_at IS NULL;

-- Messages for the outside world. They're written with the alarm, and sent afterwards.
CREATE TABLE notices (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    alarm_id     bigint      NOT NULL UNIQUE REFERENCES alarms,
    tries        integer     NOT NULL DEFAULT 0,
    leased_until timestamptz NOT NULL DEFAULT now(),
    sent_at      timestamptz
);
CREATE INDEX notices_waiting ON notices (leased_until) WHERE sent_at IS NULL;

-- For the rule that counts failed logins from one address
CREATE INDEX events_failed ON events (source, at) WHERE kind = 'login_failed';
```
:::

:::solution smokebell/__main__.py
```python
"""python -m smokebell deploy | send [SENSORS] [EACH] | gaps | worker | pager | alarms"""

import sys

from . import pager, sensors, worker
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
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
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

# One statement: only events that are new get a job, and either both are stored or neither is.
STORE = """
WITH new AS (
    INSERT INTO events (sensor, number, at, kind, source, about)
    SELECT * FROM unnest(%s::text[], %s::bigint[], %s::timestamptz[], %s::text[], %s::inet[], %s::text[])
    ORDER BY 1, 2
    ON CONFLICT DO NOTHING
    RETURNING sensor, number
)
INSERT INTO jobs (sensor, number) SELECT sensor, number FROM new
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

:::solution smokebell/pager.py
```python
"""Tell people about new alarms. Messages leave the database here, so other rules apply."""

import os
from pathlib import Path

import psycopg

PAGES = Path(os.environ.get("SMOKEBELL_PAGES", "pages.log"))

# Take one message for 30 seconds. If we die, the time runs out and somebody else gets it.
LEASE = """
UPDATE notices n SET tries = tries + 1, leased_until = now() + interval '30 seconds' * least(tries + 1, 20)
FROM alarms a
WHERE a.id = n.alarm_id AND n.id = (
    SELECT id FROM notices WHERE sent_at IS NULL AND leased_until <= now()
    ORDER BY leased_until LIMIT 1 FOR UPDATE SKIP LOCKED
)
RETURNING n.id, n.alarm_id, a.rule, a.subject
"""


def page(key: str, text: str) -> None:
    """Stands in for the service that wakes people up. A real one drops a message whose key it has seen before."""
    with PAGES.open("a") as file:
        file.write(f"{key} {text}\n")


def step(conn: psycopg.Connection) -> int:
    notice = conn.execute(LEASE).fetchone()  # a transaction of its own, over before we call anybody
    if not notice:
        return 0
    try:
        page(f"alarm-{notice.alarm_id}", f"{notice.rule} {notice.subject}")
    except OSError as err:
        print(f"pager: {err}", flush=True)  # the lease runs out, and then it's tried again
        return 1
    conn.execute("UPDATE notices SET sent_at = now() WHERE id = %s", [notice.id])
    return 1
```
:::

:::solution smokebell/rules.py
```python
"""What's worth an alarm. Each rule gets a batch of events and returns (rule, subject, first, last) for what it found."""

from collections.abc import Iterator
from datetime import datetime

import psycopg

Found = tuple[str, str, datetime, datetime]

# Ten failed logins from one address within five minutes. For each failure, `tenth` is the time of the one nine places
# before it. We look five minutes back and five ahead, because events don't arrive in the order in which they happened.
BURST = """
SELECT host(source) AS source, min(tenth) AS first, max(at) AS last
FROM (
    SELECT e.source, e.at, lag(e.at, 9) OVER (PARTITION BY e.source ORDER BY e.at) AS tenth
    FROM (SELECT source, min(at) AS first, max(at) AS last FROM unnest(%s::inet[], %s::timestamptz[]) AS u (source, at) GROUP BY source) new
    JOIN events e ON e.kind = 'login_failed' AND e.source = new.source
                 AND e.at BETWEEN new.first - interval '5 minutes' AND new.last + interval '5 minutes'
) f
WHERE at - tenth <= interval '5 minutes'
GROUP BY source
"""


def burst(conn: psycopg.Connection, events: list) -> Iterator[Found]:
    failed = [e for e in events if e.kind == "login_failed" and e.source]
    if failed:
        for row in conn.execute(BURST, [[e.source for e in failed], [e.at for e in failed]]):
            yield "burst", row.source, row.first, row.last


def malware(conn: psycopg.Connection, events: list) -> Iterator[Found]:
    for e in events:
        if e.kind == "malware":
            yield "malware", e.about, e.at, e.at


RULES = [burst, malware]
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


def attack(sensor: str, source: str, failures: int, seed: int = 0) -> Iterator[dict]:
    """An ordinary day, with somebody at `source` who tries passwords in between."""
    for event in events(sensor, seed):
        if failures and event["number"] % 3 == 0:
            event |= {"kind": "login_failed", "source": source, "about": f"admin{failures}"}
            failures -= 1
        yield event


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

:::solution smokebell/worker.py
```python
"""Take jobs, judge the events, open alarms. Any number of workers can run at once, and any of them may die."""

import signal
import threading

import psycopg

from .db import connect
from .rules import RULES

MOST_TRIES = 5

# SKIP LOCKED: what another worker has is passed over, so nobody waits.
TAKE = """
WITH mine AS (
    SELECT id FROM jobs
    WHERE not_before <= now() AND (%(id)s::bigint IS NULL OR id = %(id)s)
    ORDER BY id LIMIT %(most)s
    FOR UPDATE SKIP LOCKED
), gone AS (
    DELETE FROM jobs USING mine WHERE jobs.id = mine.id RETURNING jobs.id, jobs.sensor, jobs.number
)
SELECT gone.id AS job, e.* FROM gone JOIN events e USING (sensor, number)
"""

# An alarm that somebody has closed covers everything up to that moment. A late event doesn't open it again.
OPEN = """
WITH alarm AS (
    INSERT INTO alarms (rule, subject, first_at, last_at)
    SELECT %(rule)s, %(subject)s, %(first)s, %(last)s
    WHERE NOT EXISTS (SELECT 1 FROM alarms WHERE rule = %(rule)s AND subject = %(subject)s AND closed_at >= %(last)s)
    ON CONFLICT (rule, subject) WHERE closed_at IS NULL DO NOTHING
    RETURNING id
)
INSERT INTO notices (alarm_id) SELECT id FROM alarm
"""

EXTEND = """
UPDATE alarms SET first_at = least(first_at, %(first)s), last_at = greatest(last_at, %(last)s)
WHERE rule = %(rule)s AND subject = %(subject)s AND closed_at IS NULL AND (first_at > %(first)s OR last_at < %(last)s)
"""

FAILED = """
UPDATE jobs SET tries = tries + 1, error = %(error)s, not_before = now() + interval '1 second' * 2 ^ tries WHERE id = %(id)s
"""

GIVE_UP = """
WITH bad AS (DELETE FROM jobs WHERE tries >= %s RETURNING *) INSERT INTO stuck SELECT * FROM bad
"""


def judge(conn: psycopg.Connection, most: int = 100, only: int | None = None) -> list[int]:
    """Take up to `most` jobs, and finish them in one transaction. If anything goes wrong, they're back in the queue."""
    with conn.transaction():
        events = conn.execute(TAKE, {"id": only, "most": most}).fetchall()
        found: dict[tuple[str, str], tuple] = {}
        for rule in RULES:
            for name, subject, first, last in rule(conn, events):
                before = found.get((name, subject), (first, last))
                found[name, subject] = min(first, before[0]), max(last, before[1])
        for (name, subject), (first, last) in sorted(
            found.items()
        ):  # always in the same order, or two workers can deadlock
            alarm = {"rule": name, "subject": subject, "first": first, "last": last}
            if not conn.execute(OPEN, alarm).rowcount:
                conn.execute(EXTEND, alarm)
    return [event.job for event in events]


def step(conn: psycopg.Connection, most: int = 100) -> int:
    """One round of work. Returns how many jobs are done."""
    try:
        return len(judge(conn, most))
    except psycopg.OperationalError:
        raise
    except Exception:
        return one_at_a_time(conn, most)


def one_at_a_time(conn: psycopg.Connection, most: int) -> int:
    """Something in this batch can't be judged. Find out what it is, and let the others through."""
    done = 0
    for (job,) in conn.execute("SELECT id FROM jobs WHERE not_before <= now() ORDER BY id LIMIT %s", [most]).fetchall():
        try:
            done += len(judge(conn, 1, only=job))
        except psycopg.OperationalError:
            raise
        except Exception as err:
            conn.execute(FAILED, {"id": job, "error": f"{type(err).__name__}: {err}"})
    conn.execute(GIVE_UP, [MOST_TRIES])
    return done


def run(work=step, name: str = "worker", stop: threading.Event | None = None) -> None:
    """Work until somebody says stop. A round that has begun is finished first."""
    if stop is None:
        stop = threading.Event()
        for sig in signal.SIGTERM, signal.SIGINT:
            signal.signal(sig, lambda *_: stop.set())
    conn, pause = None, 0.05
    while not stop.is_set():
        try:
            conn = conn or connect(name)
            if work(conn):
                pause = 0.05
                continue
        except psycopg.OperationalError as err:
            print(f"{name}: {str(err).splitlines()[0]}", flush=True)
            conn = None
        stop.wait(pause)
        pause = min(pause * 2, 1)
    if conn:
        conn.close()
```
:::

:::solution tests/test_worker.py
```python
import os
import random
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from unittest import mock

from smokebell import db, pager, rules, sensors, worker
from smokebell.intake import take_in

from . import Case, event, setUpModule  # noqa: F401

NOW = datetime.now(timezone.utc)


def at(seconds: float) -> datetime:
    return NOW - timedelta(hours=1) + timedelta(seconds=seconds)


class Worker(Case):
    def work(self) -> None:
        while worker.step(self.conn):
            pass

    def alarms(self) -> list:
        return self.conn.execute("SELECT rule, subject FROM alarms ORDER BY id").fetchall()

    def test_ten_failures_in_five_minutes_are_one_alarm(self):
        take_in(self.conn, [event(n, at=at(n * 33)) for n in range(1, 10)])
        self.work()
        self.assertEqual(self.alarms(), [])
        take_in(self.conn, [event(10, at=at(10 * 33)), event(11, at=at(11 * 33))])
        self.work()
        self.assertEqual(self.alarms(), [("burst", "203.0.113.7")])
        self.assertEqual(self.one("SELECT count(*) FROM notices"), 1)

    def test_ten_failures_over_a_longer_time_are_none(self):
        take_in(self.conn, [event(n, at=at(n * 34)) for n in range(1, 20)])
        self.work()
        self.assertEqual(self.alarms(), [])

    def test_the_order_of_arrival_makes_no_difference(self):
        dice = random.Random(7)
        for round_ in range(20):
            self.conn.execute("TRUNCATE events, jobs, alarms, notices")
            times = [dice.uniform(0, 1800) for _ in range(dice.randrange(10, 60))]
            batch = [event(n, at=at(t)) for n, t in enumerate(times, 1)]
            while batch:
                take_in(self.conn, batch[:7])
                batch = batch[7:]
                self.work()
            ordered = sorted(times)
            want = any(b - a <= 300 for a, b in zip(ordered, ordered[9:]))
            self.assertEqual(bool(self.alarms()), want, round_)

    def test_a_closed_alarm_stays_closed_for_what_was_before_it(self):
        take_in(self.conn, [event(1, kind="malware", about="ws-01", at=at(0))])
        self.work()
        self.conn.execute("UPDATE alarms SET closed_at = %s, verdict = 'cleaned'", [at(100)])
        take_in(self.conn, [event(2, kind="malware", about="ws-01", at=at(50))])
        self.work()
        self.assertEqual(len(self.alarms()), 1)
        take_in(self.conn, [event(3, kind="malware", about="ws-01", at=at(200))])
        self.work()
        self.assertEqual(len(self.alarms()), 2)

    def test_one_bad_job_does_not_stop_the_others(self):
        def picky(conn, events):
            if any(e.about == "bomb" for e in events):
                raise KeyError("bomb")
            return iter(())

        take_in(self.conn, [event(n, about="bomb" if n == 5 else "anna") for n in range(1, 11)])
        with mock.patch.object(worker, "RULES", [*rules.RULES, picky]):
            worker.step(self.conn)
            self.assertEqual(self.one("SELECT count(*) FROM jobs"), 1)
            for _ in range(worker.MOST_TRIES):
                self.conn.execute("UPDATE jobs SET not_before = now()")
                worker.step(self.conn)
        self.assertEqual(
            self.conn.execute("SELECT number, tries, error FROM stuck").fetchall(), [(5, 5, "KeyError: 'bomb'")]
        )

    def test_workers_that_are_killed_lose_nothing(self):
        streams = {f"sensor-{n}": sensors.attack(f"sensor-{n}", f"198.51.100.{n}", 12) for n in range(6)}
        for name, stream in streams.items():
            sensors.send(name, stream, 4000)

        def start() -> subprocess.Popen:
            return subprocess.Popen(
                [sys.executable, "-m", "smokebell", "worker"], env={**os.environ, "SMOKEBELL_DB": db.URL}
            )

        workers, killed, dice = [start() for _ in range(3)], 0, random.Random(1)
        while self.one("SELECT count(*) FROM jobs"):
            time.sleep(0.2)
            if killed < 6:
                victim = dice.randrange(3)
                workers[victim].kill()
                workers[victim].wait()
                workers[victim], killed = start(), killed + 1
        while (
            self.one(
                "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() AND application_name = 'smokebell worker'"
            )
            < 3
        ):
            time.sleep(0.05)
        for process in workers:
            process.terminate()
        self.assertEqual([process.wait(10) for process in workers], [0, 0, 0])
        self.assertGreater(killed, 2)
        self.assertEqual(self.one("SELECT count(*) FROM stuck"), 0)
        self.assertEqual(Counter(self.alarms()), Counter(("burst", f"198.51.100.{n}") for n in range(6)))

    def test_many_workers_and_the_same_alarms_do_not_deadlock(self):
        for sensor in "abcdef":
            take_in(self.conn, [event(n, sensor, "malware", about=f"ws-{n * 7 % 50:02}") for n in range(1, 1001)])
        errors = []

        def one() -> None:
            with db.connect() as conn:
                try:
                    while worker.judge(conn, 37):
                        pass
                except Exception as err:
                    errors.append(err)

        threads = [threading.Thread(target=one) for _ in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual((errors, len(self.alarms())), ([], 50))


class Pager(Case):
    def setUp(self) -> None:
        super().setUp()
        self.pages: list[str] = []
        self.enterContext(mock.patch.object(pager, "page", lambda key, text: self.pages.append(key)))
        take_in(self.conn, [event(n, kind="malware", about=f"ws-{n}") for n in range(1, 4)])
        worker.step(self.conn)

    def test_each_alarm_is_sent_once(self):
        while pager.step(self.conn):
            pass
        self.assertEqual(self.pages, ["alarm-1", "alarm-2", "alarm-3"])

    def test_dead_before_or_after_the_call_it_is_sent_again_with_the_same_key(self):
        self.conn.execute(pager.LEASE)  # a pager that took a message and died
        while pager.step(self.conn):
            pass
        self.assertEqual(self.pages, ["alarm-2", "alarm-3"])
        self.conn.execute("UPDATE notices SET leased_until = now() WHERE sent_at IS NULL")  # half a minute later
        while pager.step(self.conn):
            pass
        self.assertEqual(self.pages, ["alarm-2", "alarm-3", "alarm-1"])

    def test_a_service_that_is_down_is_tried_again_later(self):
        with mock.patch.object(pager, "page", side_effect=OSError("no route")):
            for _ in range(3):
                pager.step(self.conn)
        self.assertEqual(self.one("SELECT count(*) FROM notices WHERE sent_at IS NULL AND leased_until > now()"), 3)
```
:::

:::solution lab/last_id.py
```python
"""The obvious queue: remember the last id you've seen. Run it with: python -m lab.last_id"""

import threading
import time

from smokebell import db, sensors

STORE = "INSERT INTO line (sensor, number) SELECT * FROM unnest(%s::text[], %s::bigint[])"


def store(conn, events):
    with conn.transaction():
        conn.execute(STORE, [[e["sensor"] for e in events], [e["number"] for e in events]])


def reader(stop: threading.Event, seen: list[int]) -> None:
    last, rows = 0, []
    with db.connect("reader") as conn:
        while not stop.is_set() or rows:
            rows = conn.execute("SELECT id FROM line WHERE id > %s ORDER BY id LIMIT 1000", [last]).fetchall()
            seen += [row.id for row in rows]
            last = seen[-1] if seen else 0


db.create()
with db.connect() as conn:
    conn.execute("DROP TABLE IF EXISTS line; CREATE TABLE line (id bigserial PRIMARY KEY, sensor text, number bigint)")
    stop, seen = threading.Event(), []
    thread = threading.Thread(target=reader, args=[stop, seen])
    thread.start()
    sensors.crowd(8, 5000, 50, store)
    time.sleep(0.5)
    stop.set()
    thread.join()
    stored = conn.execute("SELECT count(*) FROM line").fetchone()[0]
    print(f"stored {stored:,}   seen by the reader {len(seen):,}   never seen {stored - len(seen):,}")
    conn.execute("DROP TABLE line")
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
    db.deploy(conn)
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

## Self-check

> [!CHECK]
> - Why can a row with a lower id appear after one with a higher id?
> - What happens to the jobs of a worker that's killed, and who does it?
> - Why does a message need a lease, while a job doesn't?
> - What can go wrong if one transaction locks A and then B, and another B and then A?

## Checkpoint

Events go in, alarms come out, and you can kill any worker at any time. Now people come to the desk, sixty screens show the same numbers, and one sensor goes mad. In F2.3 Redis joins in, and you'll decide what may be forgotten.
