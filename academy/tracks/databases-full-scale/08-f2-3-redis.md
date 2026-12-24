---
title: "F2.3: What may be forgotten"
group: "Level 2: Running (smokebell)"
summary: Put Redis next to PostgreSQL for what's needed often and may be lost - numbers on a wall, who's looking, a limit per sensor - and keep working when it's gone.
decks: [sql, nosql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, redis, python, blue-team]
---
## What you'll build

The desk itself: people take alarms and close them, and see who else is looking.

```text
$ python -m smokebell board
waiting  0
stuck    0
open     1
events   8000
kinds    {'login_failed': 2352, 'login_ok': 4831, 'usb_plugged': 817}
$ python -m smokebell take 1 farah
alarm 1 belongs to farah
$ python -m smokebell take 1 ben
also looking at it: farah
alarm 1 belongs to farah
$ python -m smokebell close 1 farah "blocked at the firewall"
also looking at it: ben
closed
```

And then the same with Redis switched off:

```text
$ python -m smokebell take 1 ben
alarm 1 belongs to farah
$ python -m smokebell board | head -3
waiting  0
stuck    0
open     0
```

Ben doesn't see any more who else is looking. Everything else still works, and it's still right.

## What you'll learn

- One question that tells you where data belongs
- A race between two people, decided by the database
- A cache that doesn't fall over at the moment it's needed most
- Living without Redis, and testing that

## Step 1: may it be forgotten?

Redis keeps its data in memory and answers in a fraction of a millisecond. It's tempting to put the queue in there too. Many people do. Before that, ask one question about each piece of data: **what happens if it's gone?**

| What | If it's gone | Where |
|---|---|---|
| events, alarms, who took one | we've lost evidence, or two people do the same work | PostgreSQL |
| the queue | attacks that nobody ever judges | PostgreSQL |
| the numbers on the wall | they're worked out again | Redis |
| who's looking at an alarm | it's back within seconds | Redis |
| how much a sensor has sent just now | it may send a bit too much, once | Redis |

## Break it: the queue in Redis

`lab/forgetful.sh` (make it executable with `chmod +x`) puts jobs into a list in Redis until Redis is killed, starts it again and counts. Three settings give three answers:

```text
$ lab/forgetful.sh
told:  20,492   there:       0   redis-server
told:  18,076   there:   18076   redis-server --appendonly yes
told:   5,833   there:    5833   redis-server --appendonly yes --appendfsync always
```

As it comes, Redis saves a picture of its data once in a while. Everything after the last one is gone, here all of it. The second line looks good, but only because the **program** died and the computer didn't. In that setting Redis writes to the disk once a second, so a power cut takes up to a second with it. Only the third setting keeps the promise that PostgreSQL makes by default, and then Redis isn't that fast any more.

There's a second reason, and no setting helps with it. The event is in PostgreSQL and the job would be in Redis. **No transaction covers both.** If the program dies between the two, you have an event without a job.

So this Redis is set up to forget. It has 100 MB, throws away what nobody has asked for lately, and saves nothing. After you've changed the file, `docker compose up -d` starts it, and `pip install -r requirements.txt` gets the package for Python:

```yaml
redis:
  image: redis:8
  command: --maxmemory 100mb --maxmemory-policy allkeys-lru --save ""
  ports: ["127.0.0.1:6389:6379"]
```

## Step 2: two people, one alarm

This is about work, so it belongs in PostgreSQL. The version you'd write first looks whether the alarm is free, and then takes it. Between the two, somebody else can take it as well. Do both in one statement:

```python
def take(conn: psycopg.Connection, alarm: int, who: str) -> str:
    """Take an alarm. Returns who has it now, and that isn't always you."""
    conn.execute(
        "UPDATE alarms SET taken_by = %s WHERE id = %s AND taken_by IS NULL AND closed_at IS NULL", [who, alarm]
    )
    row = conn.execute("SELECT taken_by FROM alarms WHERE id = %s", [alarm]).fetchone()
    if not row:
        raise LookupError(f"there's no alarm {alarm}")
    return row.taken_by or "nobody, it's closed"
```

The `WHERE` is checked when the row is locked. Of twenty people who click at the same moment, one changes the row, and for the nineteen others `taken_by IS NULL` isn't true any more. Everybody gets the same answer: the name of the one who has it. The test does just that, with twenty threads.

## Step 3: who else is looking?

Two people reading the same alarm should know about each other. That changes every few seconds, for everyone, and nobody needs it tomorrow. A sorted set in Redis fits well: the names, each with the time when they last said "still here".

```python
def look(self, alarm: int, who: str, seconds: int = 15) -> list[str]:
    """`who` has this alarm on the screen now. Returns who else does."""
    now = time.time()

    def question(r: redis.Redis) -> list[str]:
        with r.pipeline() as pipe:  # MULTI and EXEC: all of it or nothing
            pipe.zadd(f"looking:{alarm}", {who: now})
            pipe.zremrangebyscore(f"looking:{alarm}", 0, now - seconds)
            pipe.pexpire(f"looking:{alarm}", int(seconds * 1000))
            pipe.zrange(f"looking:{alarm}", 0, -1)
            return [name for name in pipe.execute()[-1] if name != who]

    return self.ask(question, [])
```

Nobody has to log out. Whoever closes their laptop is gone after 15 seconds, because their time gets old. And if nobody looks any more, the whole key goes away by itself. **Give everything in Redis an end**, or it fills up with things that nobody remembers putting there.

## Step 4: sixty screens

The board counts the events of the last five minutes. With a million of them, that takes about 0.4 seconds. Sixty screens ask every second:

```text
$ python -m lab.stampede
no cache       600 queries   half of the answers within 9370 ms   the slowest took 13632 ms
simple cache   133 queries   half of the answers within    1 ms   the slowest took  9728 ms
smokebell        5 queries   half of the answers within    1 ms   the slowest took   437 ms
```

The first line is a database on its knees. The second is what everybody writes: look in the cache, and if there's nothing, work it out and keep it for two seconds. Half of the answers are fast now. But why 133 queries in ten seconds, and not five?

Because at the moment when the number expires, **all sixty** see that it's gone, and all sixty work it out. This is called a **stampede**. The busier the page is, the worse it gets.

```python
def remember(self, name: str, work: Callable[[], dict], fresh: float = 2, usable: float = 60) -> dict:
    """The result of `work`, at most `fresh` seconds old if possible. When it gets old, one caller works it out again
    and the others get the old one meanwhile."""
    kept = self.ask(lambda r: r.get(f"kept:{name}"), None)
    if kept:
        kept = json.loads(kept)
        if time.time() - kept["at"] < fresh:
            return kept["value"]
    key, mine = f"making:{name}", uuid.uuid4().hex
    first = self.ask(lambda r: r.set(key, mine, nx=True, px=10_000), True)
    if not first:
        if kept:
            return kept["value"]
        for _ in range(100):  # nothing old to show, so wait for the one who's working
            time.sleep(0.05)
            if kept := self.ask(lambda r: r.get(f"kept:{name}"), None):
                return json.loads(kept)["value"]
    try:
        value = work()
        text = json.dumps({"at": time.time(), "value": value})
        self.ask(lambda r: r.set(f"kept:{name}", text, ex=int(usable)), None)
        return value
    finally:
        self.ask(lambda r: r.eval(UNLOCK, 1, key, mine), None)
```

Two ideas make the difference:

- `SET ... NX` succeeds for one caller only. That one does the work.
- The old number isn't deleted when it gets old. The others go on showing it for the half second. **A number that's three seconds old now is better than the right one in ten seconds.**

The lock has an end too, so it doesn't stay forever if its owner dies. And only the owner may take it away. Otherwise a slow one would delete the lock of the next.

## Step 5: a sensor that's gone mad

A broken sensor sends the same thing ten thousand times a second. It mustn't take the place of the others. So each one has a limit: 20,000 events in ten seconds.

```python
# Count and set the end of the window in one step. Two commands could be cut in half, and then the key would stay forever.
LIMIT = """
local n = redis.call('INCRBY', KEYS[1], ARGV[1])
if n == tonumber(ARGV[1]) then redis.call('PEXPIRE', KEYS[1], ARGV[2]) end
return n
"""
```

Why a script and not two commands? If the program dies between `INCRBY` and `PEXPIRE`, the counter stays forever. A script runs as a whole.

What do we do with what's too much? Throwing it away would be easy, and we'd be blind at the very sensor where something is going on. We say **"later"**:

```python
except SlowDown:  # we send too much. The events stay here, and we try again in a moment
    retries += 1
    time.sleep(random.uniform(0.5, 1.5))
```

The events stay with the sensor, which sends them again. Nothing is lost, it just takes longer. This is called **backpressure**: whoever is too fast has to wait at their own place, not in ours.

## Step 6: when Redis is gone

All questions go through one function:

```python
def ask(self, question: Callable, otherwise):
    """The answer from Redis. If there is none, `otherwise`, and we leave Redis alone for a while."""
    if time.monotonic() < self.asleep_until:
        return otherwise
```

It appears three times above, and each time the caller says what holds without Redis: nobody else is looking, the sensor may send, there's no cached number. The timeout is 0.2 seconds. And after a failure, Redis is left alone for five seconds. Otherwise every single request would wait those 0.2 seconds.

> [!PITFALL]
> `ask` swallows errors, and that's dangerous. The first version of `look` had a mistake: it gave Redis a time of 0.01 seconds, where Redis wants a whole number. Redis refused, `ask` returned an empty list, and the test that expected an empty list was happy. Now every test checks at the end that Redis was never asked in vain.

```python
class WithoutRedis(Case):
    def test_everything_still_works(self):
        live = Live(NOWHERE)
        take_in(self.conn, [event(1, kind="malware", about="ws-01")], live)
        worker.step(self.conn)
        self.assertEqual(live.look(1, "farah"), [])
        self.assertEqual(desk.take(self.conn, 1, "farah"), "farah")
        self.assertEqual(desk.board(self.conn, live)["open"], 1)
```

`NOWHERE` is an address where nobody listens. Test what happens without Redis before it happens by itself.

```text
$ python -m unittest 2>&1 | tail -3
Ran 22 tests in 7.480s

OK
```

## Practice

**1.** A colleague wants the number of failed logins per address in Redis as well, with `INCR`, so that the burst rule doesn't have to ask PostgreSQL. What goes wrong when a worker is killed?

:::answer
The worker counts, and dies before its transaction ends. The jobs go back to the queue, and another worker counts the same events again. Seven failures become fourteen, and somebody is woken up for nothing. A set with the event's name as member would survive this, since adding the same name twice changes nothing. But then Redis would have to hold what an alarm depends on. And after a restart it would be empty, and the attack that's going on would be missed.
:::

**2.** The limit counts in windows of ten seconds. How much can a sensor send within ten seconds if it wants to, and does it matter?

:::answer
Up to twice as much: 20,000 at the end of one window, and 20,000 at the beginning of the next. For a protection against broken sensors that's fine. If the limit is about money, use a window that moves, for example a sorted set with a time for each batch.
:::

**3.** Write a function `away(live, alarm, who)` for somebody who closes the page, so that they're gone at once and not after 15 seconds.

:::solution
```python
def away(live: Live, alarm: int, who: str) -> None:
    live.ask(lambda r: r.zrem(f"looking:{alarm}", who), None)
```

It's only for comfort. The 15 seconds have to stay, because a laptop that's closed doesn't call this function.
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
  redis:
    image: redis:8
    command: --maxmemory 100mb --maxmemory-policy allkeys-lru --save ""
    ports: ["127.0.0.1:6389:6379"]
volumes:
  pgdata:
```
:::

:::solution requirements.txt
```text
psycopg[binary]>=3.2
redis>=5
```
:::

:::solution smokebell/__main__.py
```python
"""python -m smokebell deploy | send [SENSORS] [EACH] | gaps | worker | pager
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
                print("\n".join(f"new: {name}" for name in deploy(conn)) or "nothing new")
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
            SELECT kind, count(*) AS n FROM events WHERE taken_in > now() - interval '5 minutes' GROUP BY kind) k) AS kinds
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
    return sensor, number, at, kind, str(ipaddress.ip_address(source)) if source else None, about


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

:::solution smokebell/live.py
```python
"""Everything here may be forgotten. When Redis is gone, the desk gets slower and less comfortable, and stays right."""

import json
import os
import time
import uuid
from collections.abc import Callable

import redis

URL = os.environ.get("SMOKEBELL_REDIS", "redis://127.0.0.1:6389/0")

# Count and set the end of the window in one step. Two commands could be cut in half, and then the key would stay forever.
LIMIT = """
local n = redis.call('INCRBY', KEYS[1], ARGV[1])
if n == tonumber(ARGV[1]) then redis.call('PEXPIRE', KEYS[1], ARGV[2]) end
return n
"""

# Give back a lock, but only if it's still ours.
UNLOCK = """
if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end
"""


class Live:
    def __init__(self, url: str = "", rest: float = 5) -> None:
        self.redis = redis.Redis.from_url(
            url or URL, decode_responses=True, socket_timeout=0.2, socket_connect_timeout=0.2
        )
        self.rest, self.asleep_until = rest, 0.0

    def ask(self, question: Callable, otherwise):
        """The answer from Redis. If there is none, `otherwise`, and we leave Redis alone for a while."""
        if time.monotonic() < self.asleep_until:
            return otherwise
        try:
            return question(self.redis)
        except redis.RedisError:
            self.asleep_until = time.monotonic() + self.rest
            return otherwise

    def allow(self, sensor: str, events: int, most: int = 20_000, window_ms: int = 10_000) -> bool:
        """May this sensor send so many more events now? Without Redis, everybody may."""
        window = int(time.time() * 1000) // window_ms
        return self.ask(lambda r: r.eval(LIMIT, 1, f"sent:{sensor}:{window}", events, window_ms) <= most, True)

    def look(self, alarm: int, who: str, seconds: int = 15) -> list[str]:
        """`who` has this alarm on the screen now. Returns who else does."""
        now = time.time()

        def question(r: redis.Redis) -> list[str]:
            with r.pipeline() as pipe:  # MULTI and EXEC: all of it or nothing
                pipe.zadd(f"looking:{alarm}", {who: now})
                pipe.zremrangebyscore(f"looking:{alarm}", 0, now - seconds)
                pipe.pexpire(f"looking:{alarm}", int(seconds * 1000))
                pipe.zrange(f"looking:{alarm}", 0, -1)
                return [name for name in pipe.execute()[-1] if name != who]

        return self.ask(question, [])

    def remember(self, name: str, work: Callable[[], dict], fresh: float = 2, usable: float = 60) -> dict:
        """The result of `work`, at most `fresh` seconds old if possible. When it gets old, one caller works it out again
        and the others get the old one meanwhile."""
        kept = self.ask(lambda r: r.get(f"kept:{name}"), None)
        if kept:
            kept = json.loads(kept)
            if time.time() - kept["at"] < fresh:
                return kept["value"]
        key, mine = f"making:{name}", uuid.uuid4().hex
        first = self.ask(lambda r: r.set(key, mine, nx=True, px=10_000), True)
        if not first:
            if kept:
                return kept["value"]
            for _ in range(100):  # nothing old to show, so wait for the one who's working
                time.sleep(0.05)
                if kept := self.ask(lambda r: r.get(f"kept:{name}"), None):
                    return json.loads(kept)["value"]
        try:
            value = work()
            text = json.dumps({"at": time.time(), "value": value})
            self.ask(lambda r: r.set(f"kept:{name}", text, ex=int(usable)), None)
            return value
        finally:
            self.ask(lambda r: r.eval(UNLOCK, 1, key, mine), None)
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
from .intake import SlowDown, take_in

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
            except SlowDown:  # we send too much. The events stay here, and we try again in a moment
                retries += 1
                time.sleep(random.uniform(0.5, 1.5))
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

from smokebell import db, live

db.URL = db.URL.rsplit("/", 1)[0] + "/smokebell_test"
live.URL = live.URL.rsplit("/", 1)[0] + "/1"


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

:::solution tests/test_desk.py
```python
import threading
import time

from smokebell import db, desk, worker
from smokebell.intake import SlowDown, take_in
from smokebell.live import Live

from . import Case, event, setUpModule  # noqa: F401

NOWHERE = "redis://127.0.0.1:1/0"


def together(work, count: int) -> list:
    """Run `work(n)` in many threads that start at the same moment."""
    results, gate = [], threading.Barrier(count)

    def one(n: int) -> None:
        gate.wait()
        results.append(work(n))

    threads = [threading.Thread(target=one, args=[n]) for n in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


class Desk(Case):
    def setUp(self) -> None:
        super().setUp()
        take_in(self.conn, [event(1, kind="malware", about="ws-01")])
        worker.step(self.conn)

    def test_only_one_person_gets_an_alarm(self):
        def grab(n: int) -> str:
            with db.connect() as conn:
                return desk.take(conn, 1, f"person-{n}")

        self.assertEqual(len(set(together(grab, 20))), 1)

    def test_only_the_owner_closes_it_and_only_once(self):
        desk.take(self.conn, 1, "farah")
        self.assertFalse(desk.close(self.conn, 1, "ben", "nothing"))
        self.assertTrue(desk.close(self.conn, 1, "farah", "cleaned"))
        self.assertFalse(desk.close(self.conn, 1, "farah", "cleaned"))
        self.assertEqual(desk.take(self.conn, 1, "ben"), "farah")

    def test_you_see_who_else_is_looking(self):
        self.assertEqual(self.live.look(1, "farah"), [])
        self.assertEqual(self.live.look(1, "ben", seconds=15), ["farah"])
        time.sleep(0.02)
        self.assertEqual(self.live.look(1, "ben", seconds=0.01), [])


class Board(Case):
    def test_fifty_people_cost_one_query(self):
        calls = []

        def work() -> dict:
            calls.append(1)
            time.sleep(0.3)
            return {"events": 7}

        self.assertEqual(together(lambda _: Live().remember("x", work), 50), [{"events": 7}] * 50)
        self.assertEqual(len(calls), 1)

    def test_old_numbers_are_better_than_waiting(self):
        self.live.remember("x", lambda: {"n": 1})
        self.live.redis.set("making:x", "somebody else")
        start = time.perf_counter()
        self.assertEqual(self.live.remember("x", lambda: {"n": 2}, fresh=0), {"n": 1})
        self.assertLess(time.perf_counter() - start, 0.1)


class Limit(Case):
    def test_too_much_is_sent_back_and_not_lost(self):
        self.assertTrue(self.live.allow("gate", 15_000, window_ms=3_600_000))
        self.assertFalse(self.live.allow("gate", 15_000, window_ms=3_600_000))
        self.assertTrue(self.live.allow("door", 15_000, window_ms=3_600_000))
        self.live.allow = lambda *_: False
        with self.assertRaises(SlowDown):
            take_in(self.conn, [event(1)], self.live)
        self.assertEqual(self.one("SELECT count(*) FROM events"), 0)


class WithoutRedis(Case):
    def test_everything_still_works(self):
        live = Live(NOWHERE)
        take_in(self.conn, [event(1, kind="malware", about="ws-01")], live)
        worker.step(self.conn)
        self.assertEqual(live.look(1, "farah"), [])
        self.assertEqual(desk.take(self.conn, 1, "farah"), "farah")
        self.assertEqual(desk.board(self.conn, live)["open"], 1)

    def test_it_is_not_asked_again_right_away(self):
        live = Live(NOWHERE, rest=0.2)
        live.look(1, "farah")
        live.redis = self.live.redis
        self.live.look(1, "ben")
        self.assertEqual(live.look(1, "farah"), [])
        time.sleep(0.2)
        self.assertEqual(live.look(1, "farah"), ["ben"])
```
:::

:::solution lab/forgetful.sh
```bash
#!/usr/bin/env bash
# A queue in Redis. We put jobs in until Redis is killed, start it again, and count. Three settings, three answers.
set -euo pipefail
for setting in "" "--appendonly yes" "--appendonly yes --appendfsync always"; do
    docker rm -f forgetful > /dev/null 2>&1 || true
    # shellcheck disable=SC2086
    docker run -d --name forgetful -p 127.0.0.1:6390:6379 redis:8 $setting > /dev/null
    sleep 1
    python - <<'PY' &
import redis
r, told = redis.Redis(port=6390), 0
try:
    while True:
        told = r.rpush("jobs", "x")
except redis.RedisError:
    print(f"told: {told:>7,}", end="   ")
PY
    sleep 4
    docker kill -s KILL forgetful > /dev/null
    wait
    docker start forgetful > /dev/null
    sleep 1
    printf "there: %'7d   redis-server %s\n" "$(docker exec forgetful redis-cli llen jobs)" "$setting"
done
docker rm -f forgetful > /dev/null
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
    db.deploy(conn)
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
> - Which question decides whether something belongs in Redis?
> - Why is a queue in Redis not safe, even if Redis writes everything to the disk?
> - What's a stampede, and which two ideas stop it?
> - Why does a sensor get "later" instead of having its events thrown away?

## Checkpoint

The desk works, with Redis and without. Did you notice that the board counts through the whole table? It needs an index, and the table needs a new column. But it has ten million rows, and somebody writes to it every few milliseconds. In F2.4 you'll change it anyway.
