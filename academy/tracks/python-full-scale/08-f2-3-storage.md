---
title: "F2.3: Nothing gets lost"
group: "Level 2: Running (beaconwatch)"
summary: Bring a blocking database into an asyncio program, write in batches, survive kill -9 without forgetting an outage, and deliver every message at least once.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

You'll be able to kill beaconwatch at any moment, with no chance to clean up. It starts again and carries on in the middle of its story:

```text
09:18:52 shop is down after 0:00:02: status 503
kill -9
shop is on
started again
09:18:57 shop is up after 0:00:05: status 200
```

And each event goes to a **webhook**, an address where a chat, a phone service or your own program takes messages.

## What you'll learn

- Using a database that blocks in a program that mustn't
- **Back pressure**: what should give way when something is too slow
- Storing things together that belong together
- The **outbox**: messages that arrive even if everybody falls over once
- Keeping data for years without keeping all of it

## Break it: a memory made of memory

In F2.2, the health of each target lives in a dictionary. The version from that lesson, treated the same way, says this:

```text
09:18:41 shop is down after 0:00:02: status 503
kill -9
shop is on
started again
```

And then nothing. For the new process, the shop was `unknown` and then `up`, and nobody wants a message for that. So the last thing you ever heard is that the shop is down. An update, a crash or a power cut in the wrong minute is enough.

The program has to know tomorrow what it knew today. That means a database, and there the trouble starts.

## Step 1: a thread for the database

SQLite blocks. You've seen in F2.1 what one blocking line does to the loop. So the database gets a thread of its own:

```python
class Database:
    """All database work happens in one thread of its own, one job after the other."""
    def __init__(self, path: Path):
        self._path = path
        self._thread = ThreadPoolExecutor(max_workers=1, thread_name_prefix="database")

    async def __aenter__(self) -> Self:
        self._store = await self._in_thread(lambda: Store(self._path))
        return self

    async def __aexit__(self, kind: type[BaseException] | None, e: BaseException | None,
                        tb: TracebackType | None) -> None:
        await self._in_thread(self._store.close)
        self._thread.shutdown()

    async def _in_thread[T](self, job: Callable[[], T]) -> T:
        return await asyncio.get_running_loop().run_in_executor(self._thread, job)

    async def run[**P, T](self, method: Callable[Concatenate[Store, P], T], *args: P.args, **kwargs: P.kwargs) -> T:
        """`await database.run(Store.write, entries)` runs `store.write(entries)` in the thread."""
        return await self._in_thread(lambda: method(self._store, *args, **kwargs))
```

`run_in_executor` hands a function to the thread and gives you something to `await`. While the disk is busy, the loop goes on.

**Exactly one** thread is important. SQLite connections don't like to be shared, and with one worker, all jobs line up by themselves. `store.py` stays ordinary code that knows nothing about asyncio. You can test it without a loop, and read it without thinking about concurrency.

The type of `run` looks frightening. It says: "give me a method of `Store`, and the arguments that it takes". With that, mypy checks `await database.run(Store.mark_sent, message.id)` as strictly as a normal call.

## Step 2: many results in one go

Every transaction waits until the disk has really written it. This is what 2,000 results cost here, in a virtual machine with a fast disk:

```text
    1 in each transaction:   0.25 s
   10 in each transaction:   0.04 s
  100 in each transaction:   0.01 s
 1000 in each transaction:   0.00 s
```

On the slow disk of a small computer, each transaction can take 10 ms or more, and one at a time wouldn't keep up with 200 results in a second. So we collect:

```python
class Recorder:
    """Collects entries, and writes many of them in one transaction."""
    def __init__(self, database: Database, size: int = 10_000, pause: float = 1.0):
        self._database = database
        self._queue: asyncio.Queue[Entry | None] = asyncio.Queue()
        self._room = asyncio.Semaphore(size)
        self._pause = pause

    async def put(self, entry: Entry) -> None:
        """Waits when there's no room, so a slow disk slows the checks down and never fills the memory."""
        await self._room.acquire()
        self._queue.put_nowait(entry)

    def close(self) -> None:
        """Nothing comes after this. `run` writes what's left, and ends. Never waits, even when there's no room."""
        self._queue.put_nowait(None)

    async def run(self) -> None:
        going = True
        while going:
            batch = [await self._queue.get()]
            if batch[0] is not None and self._queue.empty():
                await asyncio.sleep(self._pause)            # a moment for more to come
            while len(batch) < 1000 and not self._queue.empty():
                batch.append(self._queue.get_nowait())
            going = None not in batch
            if entries := [entry for entry in batch if entry is not None]:
                await self._database.run(Store.write, entries)
                for _ in entries:
                    self._room.release()
```

The tasks that check **put** entries in, and one task **writes** them. It waits for the first, gives others a second to join, and writes them all in one transaction.

### When the disk is too slow

Suppose the disk hangs for ten minutes. The results keep coming. Something has to give way, and there are only three choices:

| | What happens | Good for |
|---|---|---|
| let the queue grow | memory fills up, and at some point the system kills the program | nothing |
| throw results away | gaps in the data | measurements that nobody will miss |
| make the producers wait | the checks slow down | everything else |

We make them wait. `put` first needs a place, and there are 10,000. When they're taken, it waits, the check that called it waits, and that target leaves out turns, just as F2.2 taught it. This is called **back pressure**. No part of the program can be flooded by another.

> [!PITFALL]
> `asyncio.Queue()` without a size grows for ever. It works in every test, and in every demonstration. Whenever you make a queue, ask how it gets full, and what happens then.

`close` doesn't need a place. At the end, when the queue may be full and the writer may already be gone, nothing should have to wait for anybody.

## Step 3: together or not at all

Look at what's stored:

```python
@dataclass(frozen=True, slots=True)
class Entry:
    """One result, and what it did to the health of its target. Stored together or not at all."""
    result: Result
    health: Health
    event: Event | None
```

```python
def write(self, entries: Iterable[Entry]) -> None:
    entries = list(entries)
    latest = {e.result.target: e.health for e in entries}
    with self._transaction():
        self.db.executemany("INSERT OR REPLACE INTO sample VALUES (?, ?, ?, ?)",
                            [(e.result.target, e.result.at.timestamp(), e.result.ok, e.result.ms) for e in entries])
        self.db.executemany("INSERT OR REPLACE INTO health VALUES (?, ?, ?, ?, ?)",
                            [(target, h.state, stamp(h.since), h.streak, stamp(h.streak_began))
                             for target, h in latest.items()])
        self.db.executemany("INSERT INTO event (target, state, at, detail, lasted) VALUES (?, ?, ?, ?, ?)",
                            [(e.event.target, e.event.state, e.event.at.timestamp(), e.event.detail, e.event.lasted)
                             for e in entries if e.event])
```

The result, the new health and the event are written in **one transaction**. Try to break it in your head, with a crash at each point:

- **Before it:** the result, the health and the event are all missing. After the restart, the health is the old one, the shop is still down, and the event is found again.
- **After it:** all three are there.

There's no moment at which the health says "down, and I've reported it", while the event is lost. If you stored them one after the other, there would be one, and one night you'd meet it.

At most a second of measurements is lost. That's the price for writing in batches, and we've chosen it.

## Step 4: the outbox

Now the message has to go out. The simple way is to send it when the event happens. Suppose the receiver is restarting at that moment: the message is lost. Suppose we crash after storing and before sending: lost as well.

So **nobody sends anything when the event happens**. It's stored, with `sent = 0`. That's the outbox. A separate task looks into it:

```python
async def notify(database: Database, send: Send, every: float = 1.0) -> None:
    while True:
        for message in await database.run(Store.to_send, datetime.now(UTC)):
            try:
                await send(message)
            except SendFailed:
                await database.run(Store.try_later, message.id, datetime.now(UTC) + pause_after(message.tries))
            else:
                await database.run(Store.mark_sent, message.id)
        await asyncio.sleep(every)
```

Only when the receiver has answered with success is the event marked as sent. If anything goes wrong, it's still in the outbox, even after a restart. Here the receiver was switched off while the shop went down and came back:

```text
hook is off
shop is off
09:26:45 shop is down after 0:00:02: status 503
shop is on
09:26:51 shop is up after 0:00:06: status 200
hook is on
{"id": 1, "target": "shop", "state": "down", "at": "2026-12-24T09:26:45...", "detail": "status 503", ...}
{"id": 2, "target": "shop", "state": "up", "at": "2026-12-24T09:26:51...", "detail": "status 200", ...}
```

Both arrived, in the right order. That isn't luck. Look at the `NOT EXISTS` in `to_send`: an event has to wait as long as an older one about the same target is unsent. Otherwise "up" could overtake "down", and the last thing people read would be wrong.

### At least once

What if we crash **after** the receiver took the message, and before we've marked it? Then it's sent again. There's no way round this. Between two computers you can choose:

- **at most once**: mark first, then send. A message can get lost.
- **at least once**: send first, then mark. A message can come twice.

"Exactly once" doesn't exist, whatever a product promises. For alarms, twice is better than never. And so that the receiver can notice, each message has an `id` that stays the same.

### When to try again

```python
def pause_after(tries: int) -> timedelta:
    """5 s, 10 s, 20 s ... up to an hour, and never quite the same."""
    return timedelta(seconds=min(3600, 5 * 2 ** min(tries, 20)) * random.uniform(0.5, 1))
```

The pause doubles each time, since a receiver that has been down for an hour won't be saved by a message each second. The random part matters when there are many senders. After an outage they'd all come back in the same moment, and knock the receiver over again.

## Step 5: years of data

200 targets every 30 seconds make 576,000 results in a day, and 210 million in a year. Who needs to know how long one check took on a Tuesday two years ago? You'll want to know what the shop's availability was that month.

```python
def compact(self, now: datetime) -> int:
    """Turn old samples into one row for each hour. Returns how many samples went."""
    before = (now - KEEP_SAMPLES).timestamp() // 3600 * 3600        # whole hours only
    with self._transaction():
        self.db.execute("""
            INSERT INTO hour SELECT target, at - at % 3600, count(*), sum(ok), avg(ms) FROM sample
            WHERE at < ? GROUP BY 1, 2
            ON CONFLICT DO UPDATE SET checks = checks + excluded.checks, good = good + excluded.good""", (before,))
        gone = self.db.execute("DELETE FROM sample WHERE at < ?", (before,)).rowcount
        self.db.execute("DELETE FROM hour WHERE at < ?", ((now - KEEP_HOURS).timestamp(),))
    return gone
```

After a week, the 120 samples of an hour become one row with the counts. `availability` adds up both tables. The test checks what matters: **the answer is the same before and after**.

```python
def test_compacting_changes_the_size_and_not_the_answer(store):
    store.write(entries(("." * 9 + "x") * 288))                     # a day, one in ten is bad
    before = store.availability(START)
    assert before == {"shop": pytest.approx(0.9)}
    assert store.compact(START + timedelta(days=7, hours=12, minutes=20)) == 1440
    assert store.db.execute("SELECT count(*) FROM hour").fetchone() == (12,)
    assert store.availability(START) == before
    assert store.compact(START + timedelta(days=7, hours=12, minutes=20)) == 0
    store.compact(START + timedelta(days=500))
    assert store.availability(START) == {}
```

`// 3600 * 3600` cuts at a full hour. If you cut in the middle of one, that hour would be summed up in two parts, on two days. And in case that happens after all, because somebody set the clock back, `ON CONFLICT` adds to the row instead of failing.

> [!TIP]
> Store counts and not percentages. You can add up "118 of 120" and "60 of 60". You can't average 98.3% and 100% and be right.

## Practice

**1.** Why does `_transaction` in the store have no `await`, although the whole program is asynchronous?

:::answer
It runs in the database's own thread, as a normal function from `BEGIN` to `COMMIT`. If there were an `await` in the middle, another task could run while the transaction is open, and its changes would become a part of it.
:::

**2.** You write the program that receives the messages. How do you make sure that nobody gets the same alarm twice?

:::answer
Remember the `id` of each message that you've dealt with, in the same transaction as what you did with it. If an `id` comes again, answer with success and do nothing. Answering with an error would be wrong, since the sender would then try for ever.
:::

**3.** `test_an_event_is_stored_with_the_health_that_belongs_to_it_or_not_at_all` tries to store text as a number. Why does this fail at all? SQLite is known for storing anything anywhere.

:::answer
The tables are `STRICT`. Without that word, SQLite would put the text into the column without a complaint, and you'd find it a year later, when `avg(ms)` is wrong. `STRICT` costs nothing. Use it for each new table.
:::

## The files

:::solution src/beaconwatch/store.py
```python
"""Results, health and events in one SQLite file. Everything here is ordinary code that blocks."""
import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .checks import Result
from .health import Event, Health

KEEP_SAMPLES = timedelta(days=7)
KEEP_HOURS = timedelta(days=400)

SCHEMA = """
CREATE TABLE sample (target TEXT, at REAL, ok INTEGER, ms REAL, PRIMARY KEY (target, at)) STRICT, WITHOUT ROWID;
CREATE TABLE hour (target TEXT, at REAL, checks INTEGER, good INTEGER, ms REAL, PRIMARY KEY (target, at))
    STRICT, WITHOUT ROWID;
CREATE TABLE health (target TEXT PRIMARY KEY, state TEXT, since REAL, streak INTEGER, streak_began REAL) STRICT;
CREATE TABLE event (id INTEGER PRIMARY KEY, target TEXT, state TEXT, at REAL, detail TEXT, lasted REAL,
    sent INTEGER NOT NULL DEFAULT 0, tries INTEGER NOT NULL DEFAULT 0, next_try REAL NOT NULL DEFAULT 0) STRICT;
CREATE INDEX event_to_send ON event (next_try) WHERE sent = 0;
"""


@dataclass(frozen=True, slots=True)
class Entry:
    """One result, and what it did to the health of its target. Stored together or not at all."""
    result: Result
    health: Health
    event: Event | None


@dataclass(frozen=True, slots=True)
class Message:
    id: int
    tries: int
    event: Event


class Store:
    def __init__(self, path: Path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.execute("PRAGMA synchronous = FULL")
        with self._transaction():
            if self.db.execute("PRAGMA user_version").fetchone()[0] == 0:
                for statement in filter(str.strip, SCHEMA.split(";")):
                    self.db.execute(statement)
                self.db.execute("PRAGMA user_version = 1")

    def close(self) -> None:
        self.db.close()

    @contextmanager
    def _transaction(self) -> Iterator[None]:
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    def write(self, entries: Iterable[Entry]) -> None:
        entries = list(entries)
        latest = {e.result.target: e.health for e in entries}
        with self._transaction():
            self.db.executemany("INSERT OR REPLACE INTO sample VALUES (?, ?, ?, ?)",
                                [(e.result.target, e.result.at.timestamp(), e.result.ok, e.result.ms) for e in entries])
            self.db.executemany("INSERT OR REPLACE INTO health VALUES (?, ?, ?, ?, ?)",
                                [(target, h.state, stamp(h.since), h.streak, stamp(h.streak_began))
                                 for target, h in latest.items()])
            self.db.executemany("INSERT INTO event (target, state, at, detail, lasted) VALUES (?, ?, ?, ?, ?)",
                                [(e.event.target, e.event.state, e.event.at.timestamp(), e.event.detail, e.event.lasted)
                                 for e in entries if e.event])

    def healths(self) -> dict[str, Health]:
        """What we knew when we stopped."""
        return {target: Health(state, moment(since), streak, moment(began))
                for target, state, since, streak, began in self.db.execute("SELECT * FROM health")}

    def to_send(self, now: datetime, limit: int = 20) -> list[Message]:
        """The oldest first. An event waits while an older one about the same target is still unsent."""
        rows = self.db.execute("""
            SELECT id, tries, target, state, at, detail, lasted FROM event AS e
            WHERE sent = 0 AND next_try <= ? AND NOT EXISTS
                (SELECT 1 FROM event AS older WHERE older.sent = 0 AND older.target = e.target AND older.id < e.id)
            ORDER BY id LIMIT ?""", (now.timestamp(), limit))
        return [Message(id, tries, Event(target, state, datetime.fromtimestamp(at, UTC), detail, lasted))
                for id, tries, target, state, at, detail, lasted in rows]

    def mark_sent(self, id: int) -> None:
        self.db.execute("UPDATE event SET sent = 1 WHERE id = ?", (id,))

    def try_later(self, id: int, when: datetime) -> None:
        self.db.execute("UPDATE event SET tries = tries + 1, next_try = ? WHERE id = ?", (when.timestamp(), id))

    def compact(self, now: datetime) -> int:
        """Turn old samples into one row for each hour. Returns how many samples went."""
        before = (now - KEEP_SAMPLES).timestamp() // 3600 * 3600        # whole hours only
        with self._transaction():
            self.db.execute("""
                INSERT INTO hour SELECT target, at - at % 3600, count(*), sum(ok), avg(ms) FROM sample
                WHERE at < ? GROUP BY 1, 2
                ON CONFLICT DO UPDATE SET checks = checks + excluded.checks, good = good + excluded.good""", (before,))
            gone = self.db.execute("DELETE FROM sample WHERE at < ?", (before,)).rowcount
            self.db.execute("DELETE FROM hour WHERE at < ?", ((now - KEEP_HOURS).timestamp(),))
        return gone

    def availability(self, since: datetime) -> dict[str, float]:
        """For each target, which part of its checks was good."""
        start = since.timestamp()
        return dict(self.db.execute("""
            SELECT target, 1.0 * sum(good) / sum(checks) FROM (
                SELECT target, 1 AS checks, ok AS good FROM sample WHERE at >= ?
                UNION ALL SELECT target, checks, good FROM hour WHERE at >= ?)
            GROUP BY target""", (start, start)))


def stamp(moment: datetime | None) -> float | None:
    return moment.timestamp() if moment else None


def moment(stamp: float | None) -> datetime | None:
    return datetime.fromtimestamp(stamp, UTC) if stamp is not None else None
```
:::

:::solution src/beaconwatch/database.py
```python
"""The bridge between the event loop, which must never wait, and the database, which does."""
import asyncio
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import TracebackType
from typing import Concatenate, Self

from .store import Entry, Store


class Database:
    """All database work happens in one thread of its own, one job after the other."""
    def __init__(self, path: Path):
        self._path = path
        self._thread = ThreadPoolExecutor(max_workers=1, thread_name_prefix="database")

    async def __aenter__(self) -> Self:
        self._store = await self._in_thread(lambda: Store(self._path))
        return self

    async def __aexit__(self, kind: type[BaseException] | None, e: BaseException | None,
                        tb: TracebackType | None) -> None:
        await self._in_thread(self._store.close)
        self._thread.shutdown()

    async def _in_thread[T](self, job: Callable[[], T]) -> T:
        return await asyncio.get_running_loop().run_in_executor(self._thread, job)

    async def run[**P, T](self, method: Callable[Concatenate[Store, P], T], *args: P.args, **kwargs: P.kwargs) -> T:
        """`await database.run(Store.write, entries)` runs `store.write(entries)` in the thread."""
        return await self._in_thread(lambda: method(self._store, *args, **kwargs))


class Recorder:
    """Collects entries, and writes many of them in one transaction."""
    def __init__(self, database: Database, size: int = 10_000, pause: float = 1.0):
        self._database = database
        self._queue: asyncio.Queue[Entry | None] = asyncio.Queue()
        self._room = asyncio.Semaphore(size)
        self._pause = pause

    async def put(self, entry: Entry) -> None:
        """Waits when there's no room, so a slow disk slows the checks down and never fills the memory."""
        await self._room.acquire()
        self._queue.put_nowait(entry)

    def close(self) -> None:
        """Nothing comes after this. `run` writes what's left, and ends. Never waits, even when there's no room."""
        self._queue.put_nowait(None)

    async def run(self) -> None:
        going = True
        while going:
            batch = [await self._queue.get()]
            if batch[0] is not None and self._queue.empty():
                await asyncio.sleep(self._pause)            # a moment for more to come
            while len(batch) < 1000 and not self._queue.empty():
                batch.append(self._queue.get_nowait())
            going = None not in batch
            if entries := [entry for entry in batch if entry is not None]:
                await self._database.run(Store.write, entries)
                for _ in entries:
                    self._room.release()
```
:::

:::solution src/beaconwatch/notify.py
```python
"""Telling people. Every event is sent at least once, however often we or the receiver fall over."""
import asyncio
import random
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

import aiohttp

from .database import Database
from .store import Message, Store

type Send = Callable[[Message], Awaitable[None]]


class SendFailed(Exception):
    pass


def webhook(session: aiohttp.ClientSession, url: str) -> Send:
    async def send(message: Message) -> None:
        e = message.event
        data = {"id": message.id, "target": e.target, "state": e.state, "at": e.at.isoformat(), "detail": e.detail,
                "lasted": e.lasted}
        try:
            async with session.post(url, json=data, timeout=aiohttp.ClientTimeout(10)) as response:
                if response.status >= 300:
                    raise SendFailed(f"status {response.status}")
        except (aiohttp.ClientError, TimeoutError, OSError) as error:
            raise SendFailed(str(error) or type(error).__name__) from error
    return send


def pause_after(tries: int) -> timedelta:
    """5 s, 10 s, 20 s ... up to an hour, and never quite the same."""
    return timedelta(seconds=min(3600, 5 * 2 ** min(tries, 20)) * random.uniform(0.5, 1))


async def notify(database: Database, send: Send, every: float = 1.0) -> None:
    while True:
        for message in await database.run(Store.to_send, datetime.now(UTC)):
            try:
                await send(message)
            except SendFailed:
                await database.run(Store.try_later, message.id, datetime.now(UTC) + pause_after(message.tries))
            else:
                await database.run(Store.mark_sent, message.id)
        await asyncio.sleep(every)
```
:::

:::solution src/beaconwatch/service.py
```python
"""Puts the parts together."""
import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from .checks import Checker, Result, new_session
from .database import Database, Recorder
from .health import Event, Health, observe
from .notify import notify, webhook
from .schedule import watch_all
from .store import Entry, Store
from .targets import Settings


async def serve(settings: Settings, path: Path, show: Callable[[Event], None]) -> None:
    async with Database(path) as database, new_session() as session:
        healths = await database.run(Store.healths)
        recorder = Recorder(database)

        async def handle(result: Result) -> None:
            health, event = observe(healths.get(result.target, Health()), result)
            healths[result.target] = health
            if event:
                show(event)
            await recorder.put(Entry(result, health, event))

        async with asyncio.TaskGroup() as group:
            writing = group.create_task(recorder.run())
            helpers = [group.create_task(compact_daily(database))]
            if settings.webhook:
                helpers.append(group.create_task(notify(database, webhook(session, settings.webhook))))
            try:
                await watch_all(settings.targets, Checker(session), handle)
            finally:
                for helper in helpers:
                    helper.cancel()
                recorder.close()          # what we know must reach the disk
                await writing


async def compact_daily(database: Database) -> None:
    while True:
        await database.run(Store.compact, datetime.now(UTC))
        await asyncio.sleep(86400)
```
:::

:::solution src/beaconwatch/targets.py, with the settings
```python
"""What to watch, read from a TOML file."""
import tomllib
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import urlsplit

type Kind = Literal["http", "tcp", "tls"]
KINDS: tuple[Kind, ...] = ("http", "tcp", "tls")
DEFAULTS = {"every": 30.0, "timeout": 10.0, "contains": "", "days": 14}


class TargetError(ValueError):
    """The list of targets has a mistake in it."""


@dataclass(frozen=True, slots=True)
class Target:
    name: str
    kind: Kind
    address: str            # a URL for http, host:port for the others
    every: float            # seconds from one check to the next
    timeout: float
    contains: str           # http: this text must be in the answer
    days: int               # tls: the certificate must be good for this long


@dataclass(frozen=True, slots=True)
class Settings:
    targets: list[Target]
    webhook: str | None         # events are sent there


def read_settings(text: str) -> Settings:
    targets = read_targets(text)
    notify = tomllib.loads(text).get("notify", {})
    if extra := notify.keys() - {"webhook"}:
        raise TargetError(f"notify: unknown: {', '.join(sorted(extra))}")
    webhook = notify.get("webhook")
    if webhook is not None:
        check_address("notify", "http", webhook)
    return Settings(targets, webhook)


def read_targets(text: str) -> list[Target]:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise TargetError(f"not a TOML file: {e}") from e
    if extra := data.keys() - {"defaults", "target", "notify"}:
        raise TargetError(f"unknown: {', '.join(sorted(extra))}")
    defaults = DEFAULTS | data.get("defaults", {})
    targets = [read_target(defaults | row) for row in data.get("target", [])]
    if not targets:
        raise TargetError("there's no [[target]] to watch")
    names = [t.name for t in targets]
    if twice := {n for n in names if names.count(n) > 1}:
        raise TargetError(f"listed twice: {', '.join(sorted(twice))}")
    return targets


def read_target(row: dict[str, Any]) -> Target:
    name = row.pop("name", None)
    if not isinstance(name, str) or not name:
        raise TargetError(f"a target has no name: {row}")
    kinds = [kind for kind in KINDS if kind in row]
    if len(kinds) != 1:
        raise TargetError(f"{name}: give exactly one of {', '.join(KINDS)}")
    kind = kinds[0]
    address = row.pop(kind)
    if extra := row.keys() - DEFAULTS.keys():
        raise TargetError(f"{name}: unknown: {', '.join(sorted(extra))}")
    check_address(name, kind, address)
    if not 0 < row["timeout"] <= row["every"]:
        raise TargetError(f"{name}: the timeout must be more than 0, and no longer than 'every'")
    return Target(name, kind, address, float(row["every"]), float(row["timeout"]), row["contains"], row["days"])


def check_address(name: str, kind: Kind, address: Any) -> None:
    try:
        parts = urlsplit(address if kind == "http" else f"//{address}")
        good = bool(parts.hostname) and (parts.scheme in ("http", "https") if kind == "http" else bool(parts.port))
    except (ValueError, TypeError, AttributeError):
        good = False
    if not good:
        raise TargetError(f"{name}: {address!r} isn't {'a web address' if kind == 'http' else 'host:port'}")
```
:::

:::solution src/beaconwatch/cli.py
```python
import argparse
import asyncio
import contextlib
import sys
from datetime import timedelta
from pathlib import Path

from .checks import Checker, Result, check_all, new_session
from .health import Event
from .service import serve
from .targets import Target, TargetError, read_settings


async def once(targets: list[Target]) -> list[Result]:
    async with new_session() as session:
        return await check_all(targets, Checker(session))


def show(e: Event) -> None:
    after = f" after {timedelta(seconds=round(e.lasted))}" if e.lasted is not None else ""
    print(f"{e.at.astimezone():%H:%M:%S} {e.target} is {e.state}{after}: {e.detail}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="beaconwatch", description="Watch services day and night.")
    parser.add_argument("targets", type=Path, help="a TOML file")
    parser.add_argument("--once", action="store_true", help="check everything once, and stop")
    parser.add_argument("--db", type=Path, default=Path("beaconwatch.db"))
    args = parser.parse_args(argv)
    try:
        settings = read_settings(args.targets.read_text(encoding="utf-8"))
    except (OSError, TargetError) as e:
        print(f"{args.targets}: {e}", file=sys.stderr)
        return 2
    if not args.once:
        with contextlib.suppress(KeyboardInterrupt):
            asyncio.run(serve(settings, args.db, show))
        return 0
    results = asyncio.run(once(settings.targets))
    for r in results:
        print(f"{'ok  ' if r.ok else 'DOWN'} {r.target:<14} {r.ms:7.0f} ms  {r.detail}")
    return 0 if all(r.ok for r in results) else 1
```
:::

:::solution tests/test_store.py
```python
import asyncio
import threading
from datetime import UTC, datetime, timedelta

import pytest

from beaconwatch.checks import Result
from beaconwatch.database import Database, Recorder
from beaconwatch.health import Event, Health, observe
from beaconwatch.notify import SendFailed, notify, pause_after
from beaconwatch.store import Entry, Store

START = datetime(2026, 12, 7, tzinfo=UTC)


def entries(pattern: str, target: str = "shop", every: int = 30, start: datetime = START) -> list[Entry]:
    health, found = Health(), []
    for n, c in enumerate(pattern):
        result = Result(target, start + timedelta(seconds=every * n), c == ".", 20, "")
        health, event = observe(health, result)
        found.append(Entry(result, health, event))
    return found


@pytest.fixture
def store(tmp_path):
    store = Store(tmp_path / "t.db")
    yield store
    store.close()


def test_health_survives_a_restart(tmp_path, store):
    written = entries("..xxx.")
    store.write(written)
    store.close()
    again = Store(tmp_path / "t.db")
    assert again.healths() == {"shop": written[-1].health}
    store.db = again.db                     # so that the fixture closes it


def test_an_event_is_stored_with_the_health_that_belongs_to_it_or_not_at_all(store):
    good = entries("..xx")
    store.write(good)
    bad = entries("..xxx")[-1]
    broken = Entry(Result("shop", bad.result.at, False, "not a number", ""), bad.health, bad.event)
    with pytest.raises(Exception, match="cannot store TEXT value in REAL column"):
        store.write([broken])
    assert store.healths()["shop"].state == "up" and store.to_send(START + timedelta(1)) == []


def test_messages_about_one_target_keep_their_order(store):
    store.write(entries("..xxx..") + entries("xxx", "mail"))
    first = store.to_send(START)
    assert [(m.event.target, m.event.state) for m in first] == [("shop", "down"), ("mail", "down")]
    store.try_later(first[0].id, START + timedelta(minutes=5))
    store.mark_sent(first[1].id)
    assert store.to_send(START) == []                               # "up" must not overtake "down"
    [again] = store.to_send(START + timedelta(minutes=5))
    assert (again.id, again.tries) == (first[0].id, 1)
    store.mark_sent(again.id)
    [up] = store.to_send(START)
    assert up.event.state == "up"


def test_compacting_changes_the_size_and_not_the_answer(store):
    store.write(entries(("." * 9 + "x") * 288))                     # a day, one in ten is bad
    before = store.availability(START)
    assert before == {"shop": pytest.approx(0.9)}
    assert store.compact(START + timedelta(days=7, hours=12, minutes=20)) == 1440
    assert store.db.execute("SELECT count(*) FROM hour").fetchone() == (12,)
    assert store.availability(START) == before
    assert store.compact(START + timedelta(days=7, hours=12, minutes=20)) == 0
    store.compact(START + timedelta(days=500))
    assert store.availability(START) == {}


def test_the_recorder_writes_batches_and_everything_at_the_end(tmp_path):
    sizes = []

    async def main():
        async with Database(tmp_path / "t.db") as database:
            real = database.run

            async def run(method, *args):
                sizes.append(len(args[0]))
                return await real(method, *args)
            database.run = run
            recorder = Recorder(database, pause=0.05)
            async with asyncio.TaskGroup() as group:
                group.create_task(recorder.run())
                for entry in entries("." * 300):
                    await recorder.put(entry)
                await asyncio.sleep(0.2)
                await recorder.put(entries("." * 301)[-1])
                recorder.close()
            return await real(lambda store: store.db.execute("SELECT count(*) FROM sample").fetchone()[0])
    assert asyncio.run(main()) == 301 and sizes == [300, 1]


def test_a_slow_disk_slows_the_checks_down(tmp_path):
    async def main():
        async with Database(tmp_path / "t.db") as database:
            recorder = Recorder(database, size=10)                  # and nobody runs it
            put = 0
            with pytest.raises(TimeoutError):
                async with asyncio.timeout(0.05):
                    for entry in entries("." * 50):
                        await recorder.put(entry)
                        put += 1
            return put
    assert asyncio.run(main()) == 10


def test_the_database_has_a_thread_of_its_own(tmp_path):
    async def main():
        async with Database(tmp_path / "t.db") as database:
            return {await database.run(lambda store: threading.current_thread().name) for _ in range(5)}
    assert asyncio.run(main()) == {"database_0"}


def test_a_message_is_tried_until_it_arrives(tmp_path, monkeypatch):
    monkeypatch.setattr("beaconwatch.notify.pause_after", lambda tries: timedelta(0))
    calls: list[str] = []

    async def send(message):
        calls.append(message.event.state)
        if len(calls) < 3:
            raise SendFailed

    async def main():
        async with Database(tmp_path / "t.db") as database:
            await database.run(Store.write, entries("..xxx.."))
            with pytest.raises(TimeoutError):
                async with asyncio.timeout(0.3):
                    await notify(database, send, every=0.01)
    asyncio.run(main())
    assert calls == ["down", "down", "down", "up"]


def test_the_pause_grows_up_to_an_hour():
    assert 2.5 <= pause_after(0).total_seconds() <= 5
    assert 1800 <= pause_after(1000).total_seconds() <= 3600


def test_event_times_come_back_as_they_were(store):
    store.write(entries("xxx"))
    assert store.to_send(START)[0].event == Event("shop", "down", START, "", None)
```
:::

:::solution The measurement: commits.py
```python
"""What does it cost to store 2,000 results, one at a time and in batches?"""
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from beaconwatch.checks import Result
from beaconwatch.health import Health
from beaconwatch.store import Entry, Store

START = datetime(2026, 12, 7, tzinfo=UTC)
entries = [Entry(Result("shop", START + timedelta(seconds=n), True, 20, ""), Health("up", START), None)
           for n in range(2000)]
for size in (1, 10, 100, 1000):
    with tempfile.TemporaryDirectory(dir=".") as folder:
        store = Store(Path(folder) / "t.db")
        start = time.perf_counter()
        for n in range(0, len(entries), size):
            store.write(entries[n:n + size])
        print(f"{size:5} in each transaction: {time.perf_counter() - start:6.2f} s")
        store.close()
```
:::

Add this to `lab/quick.toml` to try the webhook. `lab/world.py` prints what arrives:

```toml
[notify]
webhook = "http://127.0.0.1:8900/hook"
```

## Self-check

> [!CHECK]
> - How can a program use a blocking database without blocking?
> - What are the three choices when a queue is full?
> - Which three things are stored in one transaction, and what could happen if they weren't?
> - Why can a message arrive twice, and what's the `id` for?

## Checkpoint

You can pull the plug, and nothing important is lost. Next: [F2.4: Live for everyone](/tracks/python-full-scale/f2-4-live) shows it all on a page, without a single slow reader spoiling it for the rest.
