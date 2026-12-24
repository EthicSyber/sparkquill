---
title: "F2.6: A minute of storm"
group: "Level 2: Running (smokebell)"
summary: Give five hundred sensors one door, watch the numbers that matter, stop without losing anything, and then kill every part within a minute and count.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, redis, python, monitoring]
---
## What you'll build

The end of level 2 is a test that hardly any program gets to see. Forty sensors send, twelve attacks are hidden among them, and within a minute **every part is killed at least once**, PostgreSQL included:

```text
$ python -m lab.storm
  6.2 s  kill -9 worker
  6.2 s  kill -9 pager
 12.5 s  kill -9 Redis
 18.5 s  kill -9 server
 24.8 s  kill -9 PostgreSQL
 31.1 s  PostgreSQL starts again
 37.3 s  Redis starts again, empty
 43.3 s  kill -9 worker
 43.3 s  kill -9 pager
 49.3 s  kill -9 server
 60.2 s  the sensors have stopped
 60.2 s  everything is judged and sent

12 starts for 6 parts
ok   270,475 events were promised to be safe, and each is there exactly once
ok   12 alarms, the same as the slow and simple way finds
ok   every alarm was sent, 0 of them twice with the same key
ok   no job is stuck
ok   every part stopped by itself when asked
```

## What you'll learn

- Why hundreds of connections are a problem, and what a pool does
- Which few numbers tell you how a database is doing
- Stopping without dropping what's in your hands
- Testing a whole system by breaking it

## Break it: a connection for each sensor

Up to now, each sensor had its own connection to PostgreSQL. With eight that's fine. `lab/connections.py` tries it with 500 sensors that stay connected and send something every two seconds:

```text
$ python -m lab.connections
a connection for each  399 connections   2961 refused   half within   4 ms, 99 % within  14781 ms
    server at "127.0.0.1", port 5529 failed: FATAL:  sorry, too many clients already
through the server      15 connections      0 refused   half within   5 ms, 99 % within     32 ms
```

At 400 it's over, and whoever comes late stays outside. That includes you, when you want to find out what's wrong. You could raise the limit. But for each connection PostgreSQL has a process of its own, which needs memory, and most of them do nothing most of the time.

Those 500 sensors need the database for a few milliseconds each. Taking turns, **15 connections were enough for all of them**.

## Step 1: one door

```python
def events(self) -> tuple[int, str]:
    size = int(self.headers.get("Content-Length") or 0)
    if size > MOST_BYTES:
        self.close_connection = True
        return 413, "too much at once\n"
    try:
        batch = json.loads(self.rfile.read(size))
        if not isinstance(batch, list) or not all(isinstance(event, dict) for event in batch):
            raise ValueError
    except ValueError:
        return 400, "send a JSON list of events\n"
    try:
        with self.server.pool.connection() as conn:
            return 200, f"{take_in(conn, batch, self.server.live)}\n"
    except SlowDown:
        return 429, "later, please\n"
    except (psycopg.OperationalError, PoolTimeout):
        return 503, "not stored, send it again\n"
```

The pool is an extra package, so run `pip install -r requirements.txt` once more. The server holds a **pool** of at most 16 connections. A request borrows one, uses it, and gives it back. If none is free for two seconds, the sensor hears "not stored, send it again". That's better than letting it wait forever. A long line inside the server helps nobody.

The answers are the ones you know from the web, and each has one meaning for the sensor:

| Answer | What it means | What the sensor does |
|---|---|---|
| 200 | it's stored | goes on |
| 429 | you're sending too much | keeps the events, waits, sends again |
| 503 | not stored, or we don't know | keeps the events, waits, sends again |
| 400 | that's not a list of events | tells a person, because sending it again won't help |

How big should a pool be? Smaller than you think. The database has four cores here, so only about four queries can really run at a time. Twice to four times the number of cores is a good start. Then measure.

> [!WARNING]
> This server listens on your own computer only, and lets everybody in. In the real world it needs encryption and a key for each sensor, or an attacker sends you events of their own. [A11 of the ASP.NET track](/tracks/aspnet/a11-authentication) shows how a server finds out who's calling.

## Step 2: stop, but finish

A new version means that every server stops once. What happens to the batch it's holding?

```python
def finish(self, most: float = 10) -> None:
    """Take nobody new, let those who are in the middle finish, and go."""
    self.closing = True
    self.shutdown()
    end = time.monotonic() + most
    while self.busy and time.monotonic() < end:
        time.sleep(0.01)
    self.server_close()
    self.pool.close()
```

First, no new requests. Then those that are being worked on may finish, for ten seconds at most. The workers do the same since F2.2: `SIGTERM` sets a flag, and the round that has begun is finished.

It's a courtesy, not a protection. If a server is killed in the middle, the sensor gets no answer and sends again. **The system has to be right without a clean end. A clean end only makes it faster.**

## Step 3: eight numbers

```text
$ python -m smokebell status; echo "ended with $?"
BAD  oldest_job_seconds               95.2   at most 30
ok   stuck_jobs                        0.0   at most 0
ok   oldest_notice_seconds             0.0   at most 120
ok   longest_transaction_seconds       0.0   at most 60
ok   connections_percent               2.0   at most 80
ok   transaction_ids_percent           0.0   at most 50
ok   broken_indexes                    0.0   at most 0
ok   days_ahead                        3.0   at least 2
ended with 1
```

You could collect a hundred numbers about PostgreSQL, and nobody would look at them. These eight each stand for something that will hurt soon:

- **The age of the oldest job**, and not the number of jobs. 5,000 jobs can be a quarter of a second of work. But if the oldest is 95 seconds old, the workers are too slow, or there are none. Here nobody is running one.
- **The oldest message** that hasn't gone out.
- **The longest transaction**: the lunch break from F2.5.
- **Connections**, in percent of what's allowed.
- **Transaction numbers**: PostgreSQL counts transactions, and has to clean up before it runs out of numbers. If this goes over 50 percent, autovacuum has been stuck for a long time. In the worst case, PostgreSQL stops accepting anything new.
- **Broken indexes**, from F2.4, and **days ahead**, from F2.5.

`status` ends with 1 if something's wrong, so any script can use it. And `http://127.0.0.1:8640/metrics` shows the same numbers in the format that Prometheus reads.

> [!TIP]
> Who tells you when smokebell itself is dead? Not smokebell. Something on **another** computer has to ask for `/metrics` and make noise when there's no answer.

## Step 4: the storm

`lab/storm.py` has three parts. The first one starts every program again when it dies. In real life that's what systemd or Kubernetes does:

```python
def watch(self) -> None:
    while not self.stop.is_set():
        for n, part in enumerate(PARTS):
            if n not in self.running or self.running[n].poll() is not None:
                self.starts += 1
                self.running[n] = subprocess.Popen(
                    [sys.executable, "-m", "smokebell", part],
                    env={**os.environ, "SMOKEBELL_PAGES": str(PAGES)},
                    stdout=self.log,
                    stderr=self.log,
                )
        time.sleep(0.2)
```

The second one kills. And the third one counts. It believes nobody: it takes what the sensors were **promised**, and compares it with what's there.

```python
results = {
    f"{sum(sent.values()):,} events were promised to be safe, and each is there exactly once": all(
        sorted(stored[name]) == list(range(1, count + 1)) for name, count in sent.items()
    ),
    f"{len(alarms)} alarms, the same as the slow and simple way finds": sorted((a.rule, a.subject) for a in alarms)
    == sorted(truth(rows)),
    f"every alarm was sent, {len(lines) - len(set(lines))} of them twice with the same key": set(lines)
    == {f"alarm-{a.id}" for a in alarms},
    "no job is stuck": stuck == 0,
    "every part stopped by itself when asked": set(codes) == {0},
}
```

Which alarms there should be is worked out a second time, by a function that's slow and so simple that you can check it by reading it:

```python
def truth(rows: list) -> set[tuple[str, str]]:
    """What should have been found, worked out once more in the slow and simple way."""
    failures, want = defaultdict(list), set()
    for row in rows:
        if row.kind == "malware":
            want.add(("malware", row.about))
        elif row.kind == "login_failed":
            failures[str(row.source)].append(row.at)
    for source, times in failures.items():
        times.sort()
        if any(later - first <= timedelta(minutes=5) for first, later in zip(times, times[9:])):
            want.add(("burst", source))
    return want
```

Two different ways to the same answer are worth more than a hundred tests of one.

## Break it: a careless sensor

Does the storm notice when something's wrong? Let's try. We change one line, so that a sensor takes **any** answer for a yes, 503 included:

```text
$ python -m lab.storm
FAIL 334,300 events were promised to be safe, and each is there exactly once
ok   11 alarms, the same as the slow and simple way finds
ok   every alarm was sent, 0 of them twice with the same key
ok   no job is stuck
ok   every part stopped by itself when asked
```

The first line catches it. But look at the second one. There were **twelve** attacks, and it's content with eleven. One attack fell completely into the seconds when PostgreSQL was down. No event of it was stored, so nobody misses it.

**What you never received, you can't find by looking at what you have.** You find it only because the sensors number their events. That small decision in the first lesson is what makes the loss visible in the last one.

## Step 5: ship it

```bash
#!/usr/bin/env bash
# Everything that has to be right before a release: the tests, the changes from nothing, and half a minute of storm.
set -euo pipefail
cd "$(dirname "$0")"
# A database of its own, so that nothing left over from your experiments gets in the way
export SMOKEBELL_DB=${SMOKEBELL_DB:-postgresql://postgres:dev@127.0.0.1:5529/smokebell_check}
python -m unittest
python -m smokebell deploy finish
python -m smokebell status
python -m lab.storm 30
```

Make it executable with `chmod +x check.sh`. The same runs in CI, on four versions of PostgreSQL. The storm kills containers there too:

```yaml
name: check
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    strategy:
      fail-fast: false
      matrix:
        postgres: ["16", "17", "18", "19"]
    services:
      postgres:
        image: postgres:${{ matrix.postgres }}
        env: { POSTGRES_PASSWORD: dev }
        ports: ["5529:5432"]
        options: --health-cmd "pg_isready -U postgres" --health-interval 2s --health-retries 30
      redis:
        image: redis:8
        ports: ["6389:6379"]
    env:
      POSTGRES_BOX: ${{ job.services.postgres.id }}
      REDIS_BOX: ${{ job.services.redis.id }}
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - run: pip install -r requirements.txt
      - run: ./check.sh
```

Before you put something like this to real use, three things are still missing, and you should know about them:

- **Backups.** The storm kills programs, not disks. See [S9 of the SQL track](/tracks/sql-foundations/s09-ship-it) for backups that are tested by restoring them.
- **A second server.** While PostgreSQL was down, the sensors waited. Nothing was lost, but nobody was warned either. That's what level 4 is about.
- **Keys and encryption**, as said above.

## Practice

**1.** The storm needs a minute. What could go wrong that it would never show?

:::answer
Everything that takes longer: a disk that fills up, a table that isn't cleaned, transaction numbers that run out, a day that's missing at midnight, memory that a server never gives back. For these you need the numbers from step 3, and a test that runs for days. The storm also never cuts the network in half, and never gives two parts different clocks.
:::

**2.** `status` says that the oldest job is 400 seconds old. In which order do you look for the reason?

:::answer
Are there any workers at all? `SELECT application_name, state, query FROM pg_stat_activity` shows them by name. Is one waiting for a lock? The query with `pg_blocking_pids` from F2.4 tells you. Is there an old transaction, so that the queue is full of dead rows? That's another line in `status`. If it's none of these, there's simply too much to do: start two more workers, and see whether the age goes down.
:::

**3.** Build a second kind of storm: every sensor sends each batch to **two** servers at once. Which promise do you expect to break?

:::hint
You need a second port. `Server(port=8641)` works.
:::

:::answer
None. The key keeps out doubles, `ORDER BY` prevents the deadlock, and only the new events get a job. That's the test from F2.1 with two connections, only bigger. If you'd expected trouble: that feeling is right in most systems. Here you've removed the reason.
:::

## The files

:::solution requirements.txt
```text
psycopg[binary,pool]>=3.2
redis>=5
```
:::

:::solution smokebell/__main__.py
```python
"""python -m smokebell deploy [finish] | server | worker | pager | days [KEEP] | status
python -m smokebell send [SENSORS] [EACH] | gaps
python -m smokebell alarms | board | take ALARM WHO | close ALARM WHO VERDICT"""

import sys

from . import days, desk, pager, sensors, server, status, worker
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
            seconds, retries = sensors.crowd(count, each, store=sensors.post, open_=sensors.dial)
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
        case "server":
            server.run()
        case "status":
            with connect() as conn:
                checks = status.look(conn)
            print(*checks, sep="\n")
            sys.exit(not all(check.ok for check in checks))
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

:::solution smokebell/sensors.py
```python
"""Invented sensors. They send, wait for the answer, and send again until they get one."""

import http.client
import json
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


def post(conn: http.client.HTTPConnection, batch: list[dict]) -> int:
    """Send a batch to the server, as a sensor in the real world would. For `send`, any other answer than 200 is a broken connection."""
    try:
        conn.request("POST", "/events", json.dumps(batch))
        answer = conn.getresponse()
        text = answer.read()
    except (OSError, http.client.HTTPException) as err:
        conn.close()
        raise psycopg.OperationalError(str(err)) from None
    if answer.status == 429:
        raise SlowDown
    if answer.status != 200:
        raise psycopg.OperationalError(f"{answer.status} {text!r}")
    return int(text)


def dial(_: str) -> http.client.HTTPConnection:
    return http.client.HTTPConnection("127.0.0.1", 8640, timeout=10)


def send(
    sensor: str,
    stream: Iterator[dict],
    total: int,
    batch: int = 100,
    store: Callable = take_in,
    open_: Callable = connect,
) -> int:
    """Send `total` events. A batch counts as sent when the answer has come, and not before. Returns the number of retries."""
    conn, retries = None, 0
    while total > 0:
        waiting = [next(stream) for _ in range(min(batch, total))]
        pause = 0.05
        while True:
            try:
                conn = conn or open_(sensor)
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


def crowd(
    sensors: int, each: int, batch: int = 100, store: Callable = take_in, open_: Callable = connect
) -> tuple[float, int]:
    """Many sensors at once. Returns the seconds it took, and how often a batch was sent again."""
    retries: list[int] = []
    threads = [
        threading.Thread(
            target=lambda name=f"sensor-{n:02}": retries.append(send(name, events(name), each, batch, store, open_))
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

:::solution smokebell/server.py
```python
"""The door for the sensors: POST /events. Hundreds of them share a few connections to PostgreSQL."""

import json
import signal
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg
from psycopg.rows import namedtuple_row
from psycopg_pool import ConnectionPool, PoolTimeout

from . import db, status
from .intake import SlowDown, take_in
from .live import Live

MOST_BYTES = 5_000_000


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 512

    def __init__(self, port: int = 8640, size: int = 16) -> None:
        self.live, self.closing, self.busy, self.lock = Live(), False, 0, threading.Lock()
        self.pool = ConnectionPool(
            db.URL,
            min_size=2,
            max_size=size,
            timeout=2,
            open=True,
            kwargs={
                "autocommit": True,
                "row_factory": namedtuple_row,
                "connect_timeout": 5,
                "application_name": "smokebell server",
            },
        )
        super().__init__(("127.0.0.1", port), Handler)

    def handle_error(self, request, client_address) -> None:
        pass  # a sensor that hung up in the middle. It sends again

    def finish(self, most: float = 10) -> None:
        """Take nobody new, let those who are in the middle finish, and go."""
        self.closing = True
        self.shutdown()
        end = time.monotonic() + most
        while self.busy and time.monotonic() < end:
            time.sleep(0.01)
        self.server_close()
        self.pool.close()


class Handler(BaseHTTPRequestHandler):
    server: Server
    protocol_version = "HTTP/1.1"
    timeout = 60

    def log_message(self, *args) -> None:
        pass

    def reply(self, code: int, text: str) -> None:
        body = text.encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        if self.server.closing:
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        with self.server.lock:
            self.server.busy += 1
        try:
            self.reply(*self.events())
        finally:
            with self.server.lock:
                self.server.busy -= 1

    def events(self) -> tuple[int, str]:
        size = int(self.headers.get("Content-Length") or 0)
        if size > MOST_BYTES:
            self.close_connection = True
            return 413, "too much at once\n"
        try:
            batch = json.loads(self.rfile.read(size))
            if not isinstance(batch, list) or not all(isinstance(event, dict) for event in batch):
                raise ValueError
        except ValueError:
            return 400, "send a JSON list of events\n"
        try:
            with self.server.pool.connection() as conn:
                return 200, f"{take_in(conn, batch, self.server.live)}\n"
        except SlowDown:
            return 429, "later, please\n"
        except (psycopg.OperationalError, PoolTimeout):
            return 503, "not stored, send it again\n"

    def do_GET(self) -> None:
        try:
            with self.server.pool.connection() as conn:
                checks = status.look(conn)
        except (psycopg.OperationalError, PoolTimeout):
            self.reply(503, "no database\n")
            return
        if self.path == "/metrics":
            self.reply(200, "".join(f"smokebell_{check.name} {check.value:g}\n" for check in checks))
        else:
            self.reply(200, "".join(f"{check}\n" for check in checks))


def run() -> None:
    server, stop = Server(), threading.Event()
    for sig in signal.SIGTERM, signal.SIGINT:
        signal.signal(sig, lambda *_: stop.set())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print("listening on http://127.0.0.1:8640", flush=True)
    stop.wait()
    server.finish()
```
:::

:::solution smokebell/status.py
```python
"""Is everything all right? Each number has a limit, and beyond it somebody should look."""

from dataclasses import dataclass

import psycopg

from . import days

NUMBERS = """
SELECT (SELECT coalesce(extract(epoch FROM now() - min(not_before)), 0) FROM jobs WHERE not_before <= now()) AS oldest_job_seconds,
       (SELECT count(*) FROM stuck)                                                                AS stuck_jobs,
       (SELECT coalesce(extract(epoch FROM now() - min(a.opened_at)), 0)
          FROM notices n JOIN alarms a ON a.id = n.alarm_id WHERE n.sent_at IS NULL)               AS oldest_notice_seconds,
       (SELECT coalesce(extract(epoch FROM max(now() - xact_start)), 0)
          FROM pg_stat_activity WHERE datname = current_database() AND backend_type = 'client backend') AS longest_transaction_seconds,
       (SELECT 100.0 * count(*) / current_setting('max_connections')::int FROM pg_stat_activity)   AS connections_percent,
       (SELECT coalesce(max(100.0 * age(relfrozenxid) / 2000000000), 0) FROM pg_class WHERE relkind = 'r') AS transaction_ids_percent,
       (SELECT count(*) FROM pg_index WHERE NOT indisvalid)                                        AS broken_indexes
"""

MOST = {
    "oldest_job_seconds": 30,
    "stuck_jobs": 0,
    "oldest_notice_seconds": 120,
    "longest_transaction_seconds": 60,
    "connections_percent": 80,
    "transaction_ids_percent": 50,
    "broken_indexes": 0,
}


@dataclass
class Check:
    name: str
    value: float
    ok: bool
    limit: str

    def __str__(self) -> str:
        return f"{'ok ' if self.ok else 'BAD'}  {self.name:28} {self.value:>8.1f}   {self.limit}"


def look(conn: psycopg.Connection) -> list[Check]:
    row = conn.execute(NUMBERS).fetchone()._asdict()
    checks = [Check(name, float(row[name]), row[name] <= most, f"at most {most}") for name, most in MOST.items()]
    room = days.ahead(conn)
    return [*checks, Check("days_ahead", room, room >= 2, "at least 2")]
```
:::

:::solution tests/test_server.py
```python
import http.client
import json
import threading
import time
from unittest import mock

import psycopg

from smokebell import intake, sensors, server, status

from . import Case, event, setUpModule  # noqa: F401


class Serving(Case):
    def setUp(self) -> None:
        super().setUp()
        self.server = server.Server(port=0, size=4)
        self.server.live = self.live
        self.port = self.server.server_address[1]
        thread = threading.Thread(target=self.server.serve_forever)
        thread.start()
        self.addCleanup(lambda: self.server.closing or self.server.finish())

    def call(self, body: str, method: str = "POST", path: str = "/events") -> tuple[int, str]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request(method, path, body)
        answer = conn.getresponse()
        self.addCleanup(conn.close)
        return answer.status, answer.read().decode()

    def test_a_batch_goes_in_once(self):
        body = json.dumps([event(1), event(2)])
        self.assertEqual([self.call(body), self.call(body)], [(200, "2\n"), (200, "0\n")])

    def test_nonsense_is_refused(self):
        self.assertEqual([self.call(body)[0] for body in ("", "{", "{}", "[1]", "null")], [400] * 5)

    def test_a_hundred_sensors_share_four_connections(self):
        dial = lambda _: http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)  # noqa: E731
        _, retries = sensors.crowd(100, 200, 50, sensors.post, dial)
        self.assertEqual((retries, self.one("SELECT count(*) FROM events")), (0, 20_000))
        self.assertLessEqual(
            self.one("SELECT count(*) FROM pg_stat_activity WHERE application_name = 'smokebell server'"), 4
        )

    def test_no_database_means_not_stored(self):
        with mock.patch.object(server, "take_in", side_effect=psycopg.OperationalError):
            self.assertEqual(self.call(json.dumps([event(1)]))[0], 503)

    def test_stopping_lets_the_last_batch_finish(self):
        def slow(*args):
            time.sleep(0.5)
            return intake.take_in(*args)

        answers = []
        with mock.patch.object(server, "take_in", slow):
            caller = threading.Thread(target=lambda: answers.append(self.call(json.dumps([event(1)]))))
            caller.start()
            time.sleep(0.2)
            self.server.finish()
            caller.join()
        self.assertEqual((answers, self.one("SELECT count(*) FROM events")), ([(200, "1\n")], 1))

    def test_the_status_sees_what_is_wrong(self):
        def bad() -> list[str]:
            return [check.name for check in status.look(self.conn) if not check.ok]

        self.assertEqual(bad(), [])
        self.conn.execute(
            "INSERT INTO jobs (sensor, number, not_before) VALUES ('gate', 1, now() - interval '1 minute')"
        )
        self.conn.execute("INSERT INTO stuck SELECT * FROM jobs")
        self.assertEqual(bad(), ["oldest_job_seconds", "stuck_jobs"])
        self.assertIn("smokebell_stuck_jobs 1\n", self.call("", "GET", "/metrics")[1])
```
:::

:::solution lab/connections.py
```python
"""Five hundred sensors that stay connected and send something every two seconds. Run it with: python -m lab.connections"""

import random
import subprocess
import sys
import threading
import time

import psycopg

from smokebell import db, sensors
from smokebell.intake import take_in

SENSORS, ROUNDS, PAUSE = 500, 8, 2
OPEN = "SELECT count(*) FROM pg_stat_activity WHERE application_name LIKE 'smokebell c-%%' OR application_name = 'smokebell server'"


def sensor(n: int, dial, store, waits: list[float], failed: list[str]) -> None:
    stream, conn = sensors.events(f"c-{n}"), None
    time.sleep(random.uniform(0, PAUSE))
    for _ in range(ROUNDS):
        batch, start = [next(stream) for _ in range(20)], time.perf_counter()
        while True:
            try:
                conn = conn or dial(f"c-{n}")
                store(conn, batch)
                break
            except psycopg.OperationalError as err:
                failed.append(str(err))
                conn = None
                time.sleep(0.5)
        waits.append(time.perf_counter() - start)
        time.sleep(max(0, PAUSE - waits[-1]))
    if conn:
        conn.close()


with db.connect("lab") as conn:
    server = subprocess.Popen([sys.executable, "-m", "smokebell", "server"], stdout=subprocess.PIPE)
    server.stdout.readline()
    for name, dial, store in (
        ("a connection for each", db.connect, take_in),
        ("through the server", sensors.dial, sensors.post),
    ):
        conn.execute("TRUNCATE events, jobs")
        waits, failed, most = [], [], 0
        threads = [threading.Thread(target=sensor, args=[n, dial, store, waits, failed]) for n in range(SENSORS)]
        for thread in threads:
            thread.start()
        while any(thread.is_alive() for thread in threads):
            most = max(most, conn.execute(OPEN).fetchone()[0])
            time.sleep(0.2)
        waits.sort()
        half, most_of_them = (waits[len(waits) * n // 100] * 1000 for n in (50, 99))
        print(
            f"{name:22} {most:>3} connections  {len(failed):>5} refused   half within {half:>3.0f} ms, 99 % within {most_of_them:>6.0f} ms"
        )
        if failed:
            print("   ", failed[0].splitlines()[0][-80:])
    server.terminate()
    server.wait()
```
:::

:::solution lab/storm.py
```python
"""A minute in which everything dies at least once. Afterwards we count. Run it with: python -m lab.storm [SECONDS]

It empties the tables of smokebell, and it kills the containers of PostgreSQL and Redis on purpose."""

import os
import random
import subprocess
import sys
import threading
import time
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

from smokebell import days, db, sensors

PAGES = Path("storm-pages.log")
PARTS = ["server", "worker", "worker", "worker", "pager", "pager"]
SENSORS, ATTACKS = 40, 12


def box(service: str) -> str:
    """The container: named in the environment, or the one that docker compose started."""
    return (
        os.environ.get(f"{service.upper()}_BOX")
        or subprocess.run(
            ["docker", "compose", "ps", "-aq", service], capture_output=True, text=True, check=True
        ).stdout.strip()
    )


def docker(*args: str) -> None:
    subprocess.run(["docker", *args], check=True, stdout=subprocess.DEVNULL)


class Crew:
    """Starts every part of smokebell again when it dies, as systemd or Kubernetes would."""

    def __init__(self) -> None:
        self.stop, self.starts, self.running = threading.Event(), 0, {}
        self.log = open("storm.log", "w")
        threading.Thread(target=self.watch).start()

    def watch(self) -> None:
        while not self.stop.is_set():
            for n, part in enumerate(PARTS):
                if n not in self.running or self.running[n].poll() is not None:
                    self.starts += 1
                    self.running[n] = subprocess.Popen(
                        [sys.executable, "-m", "smokebell", part],
                        env={**os.environ, "SMOKEBELL_PAGES": str(PAGES)},
                        stdout=self.log,
                        stderr=self.log,
                    )
            time.sleep(0.2)

    def finish(self) -> list[int]:
        self.stop.set()
        time.sleep(0.5)
        for process in self.running.values():
            process.terminate()
        return [process.wait(20) for process in self.running.values()]


def stream(n: int, seconds: float):
    """An ordinary day. At some of the sensors an attack begins, each at another moment of the storm."""
    begin, left = time.monotonic() + seconds * (n + 1) / (ATTACKS + 1), 15 if n < ATTACKS else 0
    for event in sensors.events(f"storm-{n:02}"):
        if left and event["number"] % 3 == 0 and time.monotonic() > begin:
            event |= {"kind": "login_failed", "source": f"198.51.100.{n}", "about": f"admin{left}"}
            left -= 1
        yield event


def sensor(n: int, until: float, sent: dict[str, int]) -> None:
    """Sends until the time is up, in batches of 25, and remembers what it was told is safe."""
    name, events, done = f"storm-{n:02}", stream(n, until - time.monotonic()), 0
    while time.monotonic() < until:
        sensors.send(name, events, 25, 25, sensors.post, sensors.dial)
        done += 25
        time.sleep(random.uniform(0.05, 0.15))
    sent[name] = done


def truth(rows: list) -> set[tuple[str, str]]:
    """What should have been found, worked out once more in the slow and simple way."""
    failures, want = defaultdict(list), set()
    for row in rows:
        if row.kind == "malware":
            want.add(("malware", row.about))
        elif row.kind == "login_failed":
            failures[str(row.source)].append(row.at)
    for source, times in failures.items():
        times.sort()
        if any(later - first <= timedelta(minutes=5) for first, later in zip(times, times[9:])):
            want.add(("burst", source))
    return want


def main(seconds: int = 60) -> None:
    with db.connect("storm") as conn:
        days.tidy(conn)
        conn.execute("TRUNCATE events, jobs, stuck, alarms, notices RESTART IDENTITY")
    PAGES.write_text("")
    postgres, redis = box("postgres"), box("redis")
    crew, dice, sent = Crew(), random.Random(), {}
    start = time.monotonic()
    threads = [threading.Thread(target=sensor, args=[n, start + seconds, sent]) for n in range(SENSORS)]
    for thread in threads:
        thread.start()

    def say(text: str) -> None:
        print(f"{time.monotonic() - start:>5.1f} s  {text}", flush=True)

    def kill(n: int) -> None:
        crew.running[n].kill()
        say(f"kill -9 {PARTS[n]}")

    time.sleep(seconds * 0.1)
    for act in (
        lambda: (kill(1), kill(4)),
        lambda: (docker("kill", "-s", "KILL", redis), say("kill -9 Redis")),
        lambda: kill(0),
        lambda: (docker("kill", "-s", "KILL", postgres), say("kill -9 PostgreSQL")),
        lambda: (docker("start", postgres), say("PostgreSQL starts again")),
        lambda: (docker("start", redis), say("Redis starts again, empty")),
        lambda: (kill(dice.choice([1, 2, 3])), kill(dice.choice([4, 5]))),
        lambda: kill(0),
    ):
        act()
        time.sleep(seconds * 0.1)
    for thread in threads:
        thread.join()
    say("the sensors have stopped")
    with db.connect("storm") as conn:
        while conn.execute(
            "SELECT EXISTS (SELECT FROM jobs) OR EXISTS (SELECT FROM notices WHERE sent_at IS NULL)"
        ).fetchone()[0]:
            time.sleep(0.5)
        say("everything is judged and sent")
        codes = crew.finish()
        rows = conn.execute("SELECT sensor, number, kind, source, about, at FROM events").fetchall()
        alarms = conn.execute("SELECT id, rule, subject FROM alarms").fetchall()
        stuck = conn.execute("SELECT count(*) FROM stuck").fetchone()[0]
    stored = defaultdict(list)
    for row in rows:
        stored[row.sensor].append(row.number)
    lines = [line.split()[0] for line in PAGES.read_text().splitlines()]
    results = {
        f"{sum(sent.values()):,} events were promised to be safe, and each is there exactly once": all(
            sorted(stored[name]) == list(range(1, count + 1)) for name, count in sent.items()
        ),
        f"{len(alarms)} alarms, the same as the slow and simple way finds": sorted((a.rule, a.subject) for a in alarms)
        == sorted(truth(rows)),
        f"every alarm was sent, {len(lines) - len(set(lines))} of them twice with the same key": set(lines)
        == {f"alarm-{a.id}" for a in alarms},
        "no job is stuck": stuck == 0,
        "every part stopped by itself when asked": set(codes) == {0},
    }
    print(f"\n{crew.starts} starts for {len(PARTS)} parts")
    for text, ok in results.items():
        print("ok  " if ok else "FAIL", text)
    sys.exit(not all(results.values()))


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# Everything that has to be right before a release: the tests, the changes from nothing, and half a minute of storm.
set -euo pipefail
cd "$(dirname "$0")"
# A database of its own, so that nothing left over from your experiments gets in the way
export SMOKEBELL_DB=${SMOKEBELL_DB:-postgresql://postgres:dev@127.0.0.1:5529/smokebell_check}
python -m unittest
python -m smokebell deploy finish
python -m smokebell status
python -m lab.storm 30
```
:::

:::solution .github/workflows/ci.yml
```yaml
name: check
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    strategy:
      fail-fast: false
      matrix:
        postgres: ["16", "17", "18", "19"]
    services:
      postgres:
        image: postgres:${{ matrix.postgres }}
        env: { POSTGRES_PASSWORD: dev }
        ports: ["5529:5432"]
        options: --health-cmd "pg_isready -U postgres" --health-interval 2s --health-retries 30
      redis:
        image: redis:8
        ports: ["6389:6379"]
    env:
      POSTGRES_BOX: ${{ job.services.postgres.id }}
      REDIS_BOX: ${{ job.services.redis.id }}
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - run: pip install -r requirements.txt
      - run: ./check.sh
```
:::

## Self-check

> [!CHECK]
> - Why do 500 sensors need only a few connections to the database?
> - Why is the age of the oldest job a better number than how many there are?
> - How does the storm know that an event is missing?
> - Which of the parts could you leave out, and the desk would still be right?

## Checkpoint

That's level 2. You've built a system that runs day and night, that you can change while it's in use, and that keeps its promises while its parts die. You also know what it doesn't survive.

Level 3 goes inside the languages themselves. You'll write one detection rule, and a tool of your own translates it into SQL, KQL and MongoDB. A machine then checks that all three say the same.
