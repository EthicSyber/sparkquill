---
title: "F2.5: Healthy for weeks"
group: "Level 2: Running (beaconwatch)"
summary: Stop cleanly, change the targets without a restart, fail loudly instead of silently, find memory leaks with a stress test, and hand the program to systemd.
decks: [python]
labs: [linux-admin-services]
tags: [python, linux]
---
## What you'll build

A program that you can leave alone. It reads its list again when you ask, it stops in about a second without losing anything, it tells you how it is, and it's restarted when it's stuck:

```text
$ curl localhost:8780/health
ok
$ curl localhost:8780/metrics
beaconwatch_checks_total 24
beaconwatch_failures_total 0
beaconwatch_loop_lag_seconds 0.0013
beaconwatch_seconds_since_write 0.1
beaconwatch_readers 0
beaconwatch_unsent_messages 0
```

## What you'll learn

- Why a silent failure is the worst one, and how task groups prevent it
- Taking a program apart in the right order
- Signals as messages
- Measuring your own health: loop lag, a sign of life, a watchdog
- A stress test that finds what no unit test can: a leak

## Break it: the task that died

Every long-running program has helpers that work in the background. You start one with `create_task`, and go on:

```python
"""A helper task with a bug. When do you find out?"""
import asyncio


async def compact_daily() -> None:
    await asyncio.sleep(0.1)
    raise KeyError("sample")                                # a bug that only shows at night


async def watch() -> None:
    for minute in range(5):
        print(f"minute {minute}: checking, all is well")
        await asyncio.sleep(0.1)


async def main() -> None:
    helper = asyncio.create_task(compact_daily())           # noqa: F841 - "I'll keep a reference"
    await watch()
    print("a month later: still running, and nothing has been compacted since the first night")

asyncio.run(main())
```

```text
minute 0: checking, all is well
minute 1: checking, all is well
minute 2: checking, all is well
minute 3: checking, all is well
minute 4: checking, all is well
a month later: still running, and nothing has been compacted since the first night
Task exception was never retrieved
future: <Task finished name='Task-2' coro=<compact_daily() done, ...> exception=KeyError('sample')>
```

The helper died in "minute 1". Python kept the error, in case somebody asks. Nobody asked. The message came when the program **ended**, and yours is meant to run for months. In the meantime the disk fills up.

## Step 1: fail loudly

In beaconwatch, all tasks live in one `TaskGroup`. When one of them fails with an unexpected error, the group stops the others, and the program ends with the error and exit code 1. A test drops a table while the program is running:

```python
def test_a_broken_part_ends_the_program(program):
    program.start()
    wait_for(program.seen, "the first check")
    db = sqlite3.connect(program.folder / "t.db")
    db.execute("DROP TABLE sample")
    db.close()
    _, err = program.process.communicate(timeout=10)
    assert program.process.returncode == 1 and "no such table: sample" in err
```

Isn't it better to catch the error, log it, and carry on? Think about what you know at this moment: something has happened that you hadn't thought of. You don't know which data is still right. The cleanest state you can have is that of a program that has just started, and F2.3 made sure that starting is safe at any time.

So: **what you expect, you handle where it happens** (a service that's down, a webhook that refuses). **What you don't expect ends the program**, and something outside starts it again. This idea is called *let it crash*, and telephone exchanges have been running on it since the 1980s.

## Step 2: taking it apart

Starting is easy. Stopping is where data gets lost. Look at the end of `serve`:

```python
async def serve(load: Callable[[], Settings], path: Path, show: Callable[[Event], None],
                say: Callable[[str], None]) -> None:
    settings = load()
    async with listen_for_signals() as orders, Database(path) as database, new_session() as session:
        pulse, hub = Pulse(), Hub()
        recorder = Recorder(database, pulse)
        healths = await database.run(Store.healths)
        async with asyncio.TaskGroup() as group:
            writing = group.create_task(recorder.run(), name="recorder")
            helpers = [group.create_task(compact_daily(database), name="compact"),
                       group.create_task(beat(pulse, tell_systemd), name="pulse")]
            if settings.webhook:
                send = webhook(session, settings.webhook)
                helpers.append(group.create_task(notify(database, send), name="notify"))
            watcher = Watcher(group, Checker(session), recorder, hub, pulse, healths, show)
            try:
                async with website(make_app(hub, database, pulse), "127.0.0.1", settings.port):
                    watcher.set_targets(settings.targets)
                    tell_systemd("READY=1")
                    while await orders.get() != "stop":
                        try:
                            watcher.set_targets(load().targets)
                            say("the list of targets was read again")
                        except (OSError, TargetError) as e:
                            say(f"keeping the old list: {e}")
                    tell_systemd("STOPPING=1")
                    hub.close()                 # 1. the readers, or the website would wait for them
            finally:
                watcher.stop()                  # 2. nothing new comes in
                for helper in helpers:
                    helper.cancel()
                recorder.close()                # 3. what we know reaches the disk
                await writing
```

The order follows the data. It flows from the checks to the queue to the disk, so we close it **from the source to the end**:

1. The readers get their goodbye, or the website would wait for them.
2. The checks stop. From here on, nothing new comes in.
3. The recorder is told that nothing more will come. It writes what's left, and then we wait for it.
4. Only now does `async with Database` close the database.

If you closed the database first, the last second of results would have nowhere to go. The `async with` blocks do the rest: what was opened last is closed first, also when an error comes.

## Step 3: signals are messages

`systemctl stop` sends the signal `SIGTERM`, and Ctrl+C is `SIGINT`. By an old custom, `SIGHUP` means "read your settings again".

```python
async def listen_for_signals() -> AsyncIterator[asyncio.Queue[Order]]:
    """Signals become orders in a queue, so they're handled at a quiet moment and not in the middle of a line."""
    loop, orders = asyncio.get_running_loop(), asyncio.Queue[Order]()
    meaning: dict[signal.Signals, Order] = {signal.SIGTERM: "stop", signal.SIGINT: "stop", signal.SIGHUP: "reload"}
    for number, order in meaning.items():
        loop.add_signal_handler(number, orders.put_nowait, order)
    try:
        yield orders
    finally:
        for number in meaning:
            loop.remove_signal_handler(number)
```

A signal can arrive at any point. If you do the work right there, you may be in the middle of something. So the handler only puts a word into a queue, and `serve` reads it when it has time. One more hard problem has become a queue.

Reading the targets again must not disturb those that haven't changed:

```python
def set_targets(self, targets: list[Target]) -> None:
    """Start what's new and stop what's gone. A target that hasn't changed doesn't notice."""
    for target in self._tasks.keys() - set(targets):
        self._tasks.pop(target).cancel()
    for target in targets:
        if target not in self._tasks:
            task = watch(target, self._checker, self._handle)
            self._tasks[target] = self._group.create_task(task, name=f"watch {target.name}")
    names = {target.name for target in targets}
    for name in self._healths.keys() - names:
        del self._healths[name]
    for name in self._hub.latest.keys() - names:
        self._hub.forget(name)
```

`Target` is frozen, so it can be a key, and two targets with the same values are equal. If you change the timeout of the shop, that's a different target: the old one goes, and the new one comes. The differences between two sets do all the work.

If the new file has a mistake in it, `load` raises, the program says so, and **keeps the old list**. A typing mistake must not end your monitoring. (The webhook and the port are only read at the start. Changing those needs a restart.)

## Step 4: how are you?

A program can be running and still be of no use. `beaconwatch` asks itself two questions:

```python
@dataclass(slots=True)
class Pulse:
    checks: int = 0
    failures: int = 0
    written: float = field(default_factory=time.monotonic)      # the last time the database took something
    lag: float = 0.0                                            # how late the loop was, the last time we looked

    def problems(self) -> list[str]:
        found = []
        if (quiet := time.monotonic() - self.written) > STALE:
            found.append(f"nothing written for {quiet:.0f} s")
        if self.lag > LAZY:
            found.append(f"the event loop is {self.lag:.1f} s late")
        return found
```

```python
async def beat(pulse: Pulse, tell: Callable[[str], None], every: float = 1.0) -> None:
    """Ask to be woken in a second, and see when it really happens."""
    loop = asyncio.get_running_loop()
    while True:
        due = loop.time() + every
        await asyncio.sleep(every)
        pulse.lag = loop.time() - due
        if not pulse.problems():
            tell("WATCHDOG=1")
```

**Lag** is the best single number for an asyncio program. Ask to be woken in one second, and look at how late it was. Whatever blocks the loop shows up here, and it doesn't matter which line it is.

**The last write** is the end of the whole chain. If something was written a second ago, then the checks run, the queue moves and the disk works. One number covers it all. When you look for a sign of health, look at the **end** of the chain.

`/health` answers 503 when something's wrong, so that another monitor can watch this one. Who watches the watcher? Another watcher. Two of them on different computers, with each other in their lists, are enough.

## Step 5: a month in seven minutes

Some faults only show over time. You can't wait a month, but you can fit a month's trouble into a few minutes. `lab/soak.py` starts beaconwatch with 400 targets, checked every second, and every second it does this:

- replaces 100 targets by new ones with new names, as happens with containers
- switches the shop and the webhook on or off, by chance
- opens a page that's never read

Such a test needs something to compare with. In the second column, two lines of `set_targets` are missing: the ones that forget the health and the views of targets that are gone.

| After | With `forget` | Without |
|---|---|---|
| 5 rounds | 46.8 MB | 47.1 MB |
| 80 rounds | 49.1 MB | 55.7 MB |
| 160 rounds | 49.7 MB | 63.5 MB |
| 240 rounds | 49.7 MB | 70.9 MB |

The left column grows at first, while Python and SQLite fill their caches, and then it levels off. The right column grows by the same amount in each step, for as long as you let it. That's a **leak**. In Python, it's nearly always the same thing: a dictionary or a list that something is added to and nothing is removed from.

> [!TIP]
> Don't look at the size. Look at whether it stops growing. To find out **where** the memory goes, take two snapshots with [`tracemalloc`](https://docs.python.org/3/library/tracemalloc.html), some minutes apart, and compare them. It shows the lines whose memory has grown.

Whenever you write `self._something[key] = value`, ask who'll delete it. In our program, `_tasks`, `_healths`, `latest`, `_readers` and `_waiting` all have an answer.

## Step 6: hand it over

On Linux, systemd starts programs, restarts them, and writes down what they say:

```text
[Unit]
Description=Watches services day and night
After=network-online.target
Wants=network-online.target

[Service]
Type=notify
ExecStart=/opt/beaconwatch/.venv/bin/beaconwatch /etc/beaconwatch/targets.toml --db /var/lib/beaconwatch/beaconwatch.db
ExecReload=/bin/kill -HUP $MAINPID
Restart=always
RestartSec=5
WatchdogSec=30
TimeoutStopSec=15

DynamicUser=yes
StateDirectory=beaconwatch
UMask=0077
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
MemoryMax=300M

[Install]
WantedBy=multi-user.target
```

- `Type=notify`: we're only "started" when we send `READY=1`, and that's after the port is open. If it's taken, the start fails, and you see it.
- `WatchdogSec=30`: if `WATCHDOG=1` hasn't come for 30 seconds, systemd ends the program and starts it again. We only send it when `problems()` is empty. This covers what "let it crash" can't: a program that doesn't crash, but hangs.
- `Restart=always` with `RestartSec=5`: a pause, so that a program that fails at the start doesn't do it a thousand times a minute.
- `DynamicUser` and the lines below it: an account of its own that can write to a single folder. `UMask=0077` keeps the database private.
- `MemoryMax`: if there's a leak after all, it hits this program and not the whole computer.

`systemd-analyze verify beaconwatch.service` finds mistakes in the file. In the tests, a socket plays the part of systemd. We haven't run the unit on a real server, so try it on a test machine first.

## What you have now

900 lines of Python, one dependency, and 62 tests that need ten seconds. Go through the questions that you now have an answer to:

| What if ... | then |
|---|---|
| a service never answers | timeout, after which its turn is over |
| there are 5,000 targets | 200 at once, spread over the interval |
| the disk is slow | the checks slow down, and memory doesn't grow |
| the power goes out | at most a second of measurements is missing, and no outage is forgotten |
| the receiver of messages is down | they wait, in order |
| somebody closes a laptop | after 10 seconds, that reader is dropped |
| our own code has a bug | the program ends, says why, and is started again |
| the program hangs | the watchdog |

For a program that runs alone, this table is more important than the list of features. Make one for the next service you write, **before** you write it.

## Practice

**1.** A colleague wraps the body of `compact_daily` in `try: ... except Exception: pass`, "so that it can't bring down the monitoring". What do you say?

:::answer
It would be the silent task again, this time on purpose. If compacting fails, the database grows until the disk is full, and then everything stops, at a time you don't choose. If you want the monitoring to go on without it, you need a place where the failure can be seen, such as a number in `/metrics` and a line in `problems()`.
:::

**2.** In step 2, exchange 2 and 3: first `recorder.close()` and `await writing`, then `watcher.stop()`. What gets lost, and which test could notice?

:::answer
The checks are still running while the recorder writes its last batch. Their results go into a queue that nobody reads any more. `test_a_whole_life` compares the number of checks that the program has counted with the number of rows in the database. It asks for the count a moment before the signal, so it would only notice sometimes. A test for this order would have to be a unit test, with checks that finish at exactly the wrong moment.
:::

**3.** How would you find out that beaconwatch itself isn't running, without a second computer?

:::answer
From the inside, you can't: a program that isn't running can't tell you. Something outside has to miss it. There are services that expect a call every few minutes and raise the alarm when it doesn't come, sometimes called a *dead man's switch*. A webhook "I'm alive" once a minute is all you need to add.
:::

## The files

:::solution src/beaconwatch/service.py
```python
"""Puts the parts together, and takes them apart in the right order."""
import asyncio
import signal
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from .checks import Checker, Result, new_session
from .database import Database, Recorder
from .health import Event, Health, observe
from .hub import Hub, View
from .notify import notify, webhook
from .pulse import Pulse, beat, tell_systemd
from .schedule import watch
from .store import Entry, Store
from .targets import Settings, Target, TargetError
from .web import make_app, website

type Order = Literal["stop", "reload"]


class Watcher:
    """The targets we're watching right now, and what we know about them."""
    def __init__(self, group: asyncio.TaskGroup, checker: Checker, recorder: Recorder, hub: Hub, pulse: Pulse,
                 healths: dict[str, Health], show: Callable[[Event], None]):
        self._group, self._checker, self._recorder, self._hub, self._pulse = group, checker, recorder, hub, pulse
        self._healths, self._show = healths, show
        self._tasks: dict[Target, asyncio.Task[None]] = {}

    def set_targets(self, targets: list[Target]) -> None:
        """Start what's new and stop what's gone. A target that hasn't changed doesn't notice."""
        for target in self._tasks.keys() - set(targets):
            self._tasks.pop(target).cancel()
        for target in targets:
            if target not in self._tasks:
                task = watch(target, self._checker, self._handle)
                self._tasks[target] = self._group.create_task(task, name=f"watch {target.name}")
        names = {target.name for target in targets}
        for name in self._healths.keys() - names:
            del self._healths[name]
        for name in self._hub.latest.keys() - names:
            self._hub.forget(name)

    def stop(self) -> None:
        self.set_targets([])

    async def _handle(self, result: Result) -> None:
        health, event = observe(self._healths.get(result.target, Health()), result)
        self._healths[result.target] = health
        self._pulse.checks += 1
        self._pulse.failures += not result.ok
        if event:
            self._show(event)
        self._hub.publish(View(result.target, health.state, health.since, result.at, result.ms, result.detail))
        await self._recorder.put(Entry(result, health, event))


async def serve(load: Callable[[], Settings], path: Path, show: Callable[[Event], None],
                say: Callable[[str], None]) -> None:
    settings = load()
    async with listen_for_signals() as orders, Database(path) as database, new_session() as session:
        pulse, hub = Pulse(), Hub()
        recorder = Recorder(database, pulse)
        healths = await database.run(Store.healths)
        async with asyncio.TaskGroup() as group:
            writing = group.create_task(recorder.run(), name="recorder")
            helpers = [group.create_task(compact_daily(database), name="compact"),
                       group.create_task(beat(pulse, tell_systemd), name="pulse")]
            if settings.webhook:
                send = webhook(session, settings.webhook)
                helpers.append(group.create_task(notify(database, send), name="notify"))
            watcher = Watcher(group, Checker(session), recorder, hub, pulse, healths, show)
            try:
                async with website(make_app(hub, database, pulse), "127.0.0.1", settings.port):
                    watcher.set_targets(settings.targets)
                    tell_systemd("READY=1")
                    while await orders.get() != "stop":
                        try:
                            watcher.set_targets(load().targets)
                            say("the list of targets was read again")
                        except (OSError, TargetError) as e:
                            say(f"keeping the old list: {e}")
                    tell_systemd("STOPPING=1")
                    hub.close()                 # 1. the readers, or the website would wait for them
            finally:
                watcher.stop()                  # 2. nothing new comes in
                for helper in helpers:
                    helper.cancel()
                recorder.close()                # 3. what we know reaches the disk
                await writing


@asynccontextmanager
async def listen_for_signals() -> AsyncIterator[asyncio.Queue[Order]]:
    """Signals become orders in a queue, so they're handled at a quiet moment and not in the middle of a line."""
    loop, orders = asyncio.get_running_loop(), asyncio.Queue[Order]()
    meaning: dict[signal.Signals, Order] = {signal.SIGTERM: "stop", signal.SIGINT: "stop", signal.SIGHUP: "reload"}
    for number, order in meaning.items():
        loop.add_signal_handler(number, orders.put_nowait, order)
    try:
        yield orders
    finally:
        for number in meaning:
            loop.remove_signal_handler(number)


async def compact_daily(database: Database) -> None:
    while True:
        await database.run(Store.compact, datetime.now(UTC))
        await asyncio.sleep(86400)
```
:::

:::solution src/beaconwatch/pulse.py
```python
"""Is the watcher itself well? Numbers for people, and a sign of life for systemd."""
import asyncio
import os
import socket
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

STALE = 60.0            # seconds without anything written: something's wrong
LAZY = 5.0              # seconds the loop may be late


@dataclass(slots=True)
class Pulse:
    checks: int = 0
    failures: int = 0
    written: float = field(default_factory=time.monotonic)      # the last time the database took something
    lag: float = 0.0                                            # how late the loop was, the last time we looked

    def problems(self) -> list[str]:
        found = []
        if (quiet := time.monotonic() - self.written) > STALE:
            found.append(f"nothing written for {quiet:.0f} s")
        if self.lag > LAZY:
            found.append(f"the event loop is {self.lag:.1f} s late")
        return found


async def beat(pulse: Pulse, tell: Callable[[str], None], every: float = 1.0) -> None:
    """Ask to be woken in a second, and see when it really happens."""
    loop = asyncio.get_running_loop()
    while True:
        due = loop.time() + every
        await asyncio.sleep(every)
        pulse.lag = loop.time() - due
        if not pulse.problems():
            tell("WATCHDOG=1")


def tell_systemd(message: str) -> None:
    """systemd names a socket in NOTIFY_SOCKET. Anywhere else, this does nothing."""
    address = os.environ.get("NOTIFY_SOCKET")
    if address:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM | socket.SOCK_NONBLOCK) as s:
            s.sendto(message.encode(), "\0" + address[1:] if address[0] == "@" else address)


type Count = Callable[[], Awaitable[int]]


async def metrics(pulse: Pulse, readers: int, unsent: Count) -> str:
    """The text format that Prometheus and others read."""
    numbers = {
        "checks_total": pulse.checks,
        "failures_total": pulse.failures,
        "loop_lag_seconds": round(pulse.lag, 4),
        "seconds_since_write": round(time.monotonic() - pulse.written, 1),
        "readers": readers,
        "unsent_messages": await unsent(),
    }
    return "".join(f"beaconwatch_{name} {number}\n" for name, number in numbers.items())
```
:::

:::solution src/beaconwatch/database.py
```python
"""The bridge between the event loop, which must never wait, and the database, which does."""
import asyncio
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import TracebackType
from typing import Concatenate, Self

from .pulse import Pulse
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
    def __init__(self, database: Database, pulse: Pulse, size: int = 10_000, pause: float = 1.0):
        self._database, self._pulse = database, pulse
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
                self._pulse.written = time.monotonic()
                for _ in entries:
                    self._room.release()
```
:::

:::solution src/beaconwatch/hub.py
```python
"""One source of news, any number of readers, and none of them can hold it up."""
import asyncio
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class View:
    """What a reader sees of one target."""
    target: str
    state: str
    since: datetime | None
    at: datetime
    ms: float
    detail: str

    def data(self) -> dict[str, Any]:
        return asdict(self) | {"at": self.at.isoformat(), "since": self.since.isoformat() if self.since else None}


class Reader:
    """Keeps the newest view of each target until the reader has time. A slow reader misses steps, never the end."""
    def __init__(self, views: dict[str, View]):
        self._waiting = dict(views)
        self._news = asyncio.Event()
        self._closed = False
        if views:
            self._news.set()

    def offer(self, view: View) -> None:
        self._waiting[view.target] = view
        self._news.set()

    def close(self) -> None:
        self._closed = True
        self._news.set()

    async def take(self) -> list[View] | None:
        """Everything that's new since the last time. None when it's over."""
        await self._news.wait()
        if self._closed:
            return None
        self._news.clear()
        waiting, self._waiting = self._waiting, {}
        return list(waiting.values())


class Hub:
    def __init__(self) -> None:
        self.latest: dict[str, View] = {}
        self._readers: set[Reader] = set()
        self._closed = False

    def __len__(self) -> int:
        return len(self._readers)

    def publish(self, view: View) -> None:
        """An ordinary function without await, so it can't wait for anybody."""
        self.latest[view.target] = view
        for reader in self._readers:
            reader.offer(view)

    def forget(self, target: str) -> None:
        """Readers hear once more about a target that's gone."""
        gone = replace(self.latest.pop(target), state="gone")
        for reader in self._readers:
            reader.offer(gone)

    @contextmanager
    def reader(self) -> Iterator[Reader]:
        reader = Reader(self.latest)
        if self._closed:
            reader.close()
        self._readers.add(reader)
        try:
            yield reader
        finally:
            self._readers.discard(reader)

    def close(self) -> None:
        self._closed = True
        for reader in self._readers:
            reader.close()
```
:::

:::solution src/beaconwatch/web.py
```python
"""The status page, and the data behind it."""
import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from importlib.resources import files

from aiohttp import web

from .database import Database
from .hub import Hub
from .pulse import Pulse, metrics
from .store import Store

MAX_READERS = 100
TICK = 15.0             # with no news, say so this often, and the page knows we're alive
PATIENCE = 10.0         # a reader that takes longer for one message has to connect again
LOCAL = frozenset({"127.0.0.1", "localhost"})
PAGE = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self';"
                               " frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}

type Handler = Callable[[web.Request], Awaitable[web.StreamResponse]]


def make_app(hub: Hub, database: Database, pulse: Pulse, hosts: frozenset[str] = LOCAL) -> web.Application:
    @web.middleware
    async def only_our_hosts(request: web.Request, handler: Handler) -> web.StreamResponse:
        # A foreign web page can point its own name at 127.0.0.1. Then the browser would let it read our answers.
        if request.url.host not in hosts:
            raise web.HTTPForbidden(text="unknown host")
        return await handler(request)

    async def page(request: web.Request) -> web.Response:
        name, kind = PAGE[request.path]
        body = files("beaconwatch").joinpath("page", name).read_bytes()
        return web.Response(body=body, content_type=kind, charset="utf-8", headers=HEADERS)

    async def targets(request: web.Request) -> web.Response:
        day = await database.run(Store.availability, datetime.now(UTC) - timedelta(days=1))
        views = [view.data() | {"day": day.get(name)} for name, view in sorted(hub.latest.items())]
        return web.json_response({"targets": views}, headers=HEADERS)

    async def events(request: web.Request) -> web.StreamResponse:
        if len(hub) >= MAX_READERS:
            raise web.HTTPServiceUnavailable(text="too many readers")
        response = web.StreamResponse(headers=HEADERS | {"Content-Type": "text/event-stream"})
        with hub.reader() as reader:
            await response.prepare(request)
            while True:
                try:
                    async with asyncio.timeout(TICK):
                        views = await reader.take()
                except TimeoutError:
                    views = []
                if views is None:
                    return response
                text = json.dumps([view.data() for view in views])
                try:
                    async with asyncio.timeout(PATIENCE):
                        await response.write(f"data: {text}\n\n".encode())
                except TimeoutError:
                    if request.transport:
                        request.transport.abort()
                    return response
                except ConnectionResetError:
                    return response             # the reader has closed the page

    async def health(request: web.Request) -> web.Response:
        problems = pulse.problems()
        return web.Response(status=503 if problems else 200, text="\n".join(problems or ["ok"]) + "\n", headers=HEADERS)

    async def numbers(request: web.Request) -> web.Response:
        text = await metrics(pulse, len(hub), lambda: database.run(Store.count_unsent))
        return web.Response(text=text, headers=HEADERS)

    app = web.Application(middlewares=[only_our_hosts])
    app.add_routes([web.get(path, page) for path in PAGE])
    app.add_routes([web.get("/api/targets", targets), web.get("/events", events)])
    app.add_routes([web.get("/health", health), web.get("/metrics", numbers)])
    return app


@asynccontextmanager
async def website(app: web.Application, host: str, port: int) -> AsyncIterator[None]:
    runner = web.AppRunner(app, access_log=None, shutdown_timeout=5)
    await runner.setup()
    try:
        await web.TCPSite(runner, host, port).start()
        yield
    finally:
        await runner.cleanup()
```
:::

:::solution src/beaconwatch/targets.py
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
    port: int                   # for the status page, on this computer only


def read_settings(text: str) -> Settings:
    targets = read_targets(text)
    notify = tomllib.loads(text).get("notify", {})
    if extra := notify.keys() - {"webhook"}:
        raise TargetError(f"notify: unknown: {', '.join(sorted(extra))}")
    webhook = notify.get("webhook")
    if webhook is not None:
        check_address("notify", "http", webhook)
    web = tomllib.loads(text).get("web", {})
    if extra := web.keys() - {"port"}:
        raise TargetError(f"web: unknown: {', '.join(sorted(extra))}")
    port = web.get("port", 8780)
    if type(port) is not int or not 0 < port < 65536:
        raise TargetError(f"web: {port!r} isn't a port")
    return Settings(targets, webhook, port)


def read_targets(text: str) -> list[Target]:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise TargetError(f"not a TOML file: {e}") from e
    if extra := data.keys() - {"defaults", "target", "notify", "web"}:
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
import sys
from datetime import timedelta
from pathlib import Path

from .checks import Checker, Result, check_all, new_session
from .health import Event
from .service import serve
from .targets import Settings, Target, TargetError, read_settings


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

    def load() -> Settings:
        return read_settings(args.targets.read_text(encoding="utf-8"))

    try:
        settings = load()
    except (OSError, TargetError) as e:
        print(f"{args.targets}: {e}", file=sys.stderr)
        return 2
    if not args.once:
        asyncio.run(serve(load, args.db, show, lambda text: print(text, file=sys.stderr, flush=True)))
        return 0
    results = asyncio.run(once(settings.targets))
    for r in results:
        print(f"{'ok  ' if r.ok else 'DOWN'} {r.target:<14} {r.ms:7.0f} ms  {r.detail}")
    return 0 if all(r.ok for r in results) else 1
```
:::

:::solution tests/test_service.py
```python
"""The real program in a process of its own, with real signals."""
import json
import os
import signal
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

WORLD = Path(__file__).parent.parent / "lab" / "world.py"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for(condition, what: str, seconds: float = 10):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if value := condition():
                return value
        except (OSError, sqlite3.Error):
            pass
        time.sleep(0.03)
    pytest.fail(f"waited {seconds} s for {what}")


class Program:
    """beaconwatch, a small world to watch, and a socket that plays systemd."""
    def __init__(self, folder: Path):
        self.folder, self.world_port, self.port = folder, free_port(), free_port()
        self.world = subprocess.Popen([sys.executable, WORLD, str(self.world_port)], stdout=subprocess.DEVNULL)
        self.systemd = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.systemd.bind(str(folder / "notify"))
        self.systemd.settimeout(5)
        self.write_targets("shop")
        wait_for(lambda: self.get(self.world_port, "/ok/a"), "the world")

    def write_targets(self, *names: str) -> None:
        rows = "".join(f'[[target]]\nname = "{n}"\nhttp = "http://127.0.0.1:{self.world_port}/switch/{n}"\n'
                       for n in names)
        head = f"[defaults]\nevery = 0.2\ntimeout = 0.2\n[web]\nport = {self.port}\n"
        (self.folder / "t.toml").write_text(head + rows)

    def start(self) -> None:
        self.process = subprocess.Popen(
            [sys.executable, "-c", "from beaconwatch.cli import main; raise SystemExit(main())",
             "t.toml", "--db", "t.db"],
            cwd=self.folder, env=os.environ | {"NOTIFY_SOCKET": str(self.folder / "notify")},
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def get(self, port: int, path: str) -> bytes:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=2) as response:
            return response.read()

    def seen(self) -> set[str]:
        return {t["target"] for t in json.loads(self.get(self.port, "/api/targets"))["targets"]}

    def turn(self, name: str, to: str) -> None:
        url = f"http://127.0.0.1:{self.world_port}/switch/{name}/{to}"
        urllib.request.urlopen(urllib.request.Request(url, method="POST")).close()

    def rows(self, sql: str) -> list[tuple]:
        db = sqlite3.connect(self.folder / "t.db")
        try:
            return db.execute(sql).fetchall()
        finally:
            db.close()


@pytest.fixture
def program(tmp_path):
    program = Program(tmp_path)
    yield program
    for process in (program.world, getattr(program, "process", program.world)):
        process.kill()
        process.communicate()
    program.systemd.close()


def test_a_whole_life(program):
    program.start()
    assert program.systemd.recv(100) == b"READY=1"
    wait_for(lambda: program.seen() == {"shop"}, "the first check")

    program.write_targets("shop", "mail")
    program.process.send_signal(signal.SIGHUP)
    wait_for(lambda: program.seen() == {"shop", "mail"}, "the new target")

    (program.folder / "t.toml").write_text("oh no")
    program.process.send_signal(signal.SIGHUP)
    program.write_targets("mail")
    time.sleep(0.2)
    program.process.send_signal(signal.SIGHUP)
    wait_for(lambda: program.seen() == {"mail"}, "the shop to go")

    reader = urllib.request.urlopen(f"http://127.0.0.1:{program.port}/events", timeout=5)
    reader.readline()
    checks = int(program.get(program.port, "/metrics").split()[1])
    program.process.send_signal(signal.SIGTERM)
    out, err = program.process.communicate(timeout=5)       # with a reader connected, and still no waiting
    assert program.process.returncode == 0, err
    assert "Traceback" not in err and "Traceback" not in out
    assert program.rows("SELECT count(*) FROM sample")[0][0] >= checks       # nothing was lost


def test_killed_at_a_bad_moment(program):
    program.start()
    wait_for(program.seen, "the first check")
    program.turn("shop", "off")
    wait_for(lambda: program.rows("SELECT 1 FROM event"), "the shop to be down")
    program.process.kill()
    program.process.communicate()
    program.turn("shop", "on")
    program.start()
    wait_for(lambda: len(program.rows("SELECT 1 FROM event")) == 2, "the shop to be up")
    assert program.rows("SELECT state FROM event ORDER BY id") == [("down",), ("up",)]


def test_a_broken_part_ends_the_program(program):
    program.start()
    wait_for(program.seen, "the first check")
    db = sqlite3.connect(program.folder / "t.db")
    db.execute("DROP TABLE sample")
    db.close()
    _, err = program.process.communicate(timeout=10)
    assert program.process.returncode == 1 and "no such table: sample" in err


def test_a_port_that_is_taken(program):
    with socket.socket() as s:
        s.bind(("127.0.0.1", program.port))
        s.listen()
        program.start()
        _, err = program.process.communicate(timeout=10)
    assert program.process.returncode == 1 and "address already in use" in err
```
:::

:::solution lab/soak.py
```python
"""Make life hard for beaconwatch, and watch its memory. Usage: soak.py SECONDS (starts everything itself)"""
import json
import random
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 60
WORLD, PORT = 8950, 8951
HERE = Path(__file__).parent


def targets(round_: int) -> str:
    """300 that stay, and 100 with new names in each round, like containers that come and go."""
    names = [f"stay{n}" for n in range(300)] + [f"round{round_}-{n}" for n in range(100)]
    paths = ["/ok/a", "/ok/b", "/broken", "/slow/0.2", "/slow/9", "/switch/shop"]
    rows = [f'[[target]]\nname = "{n}"\nhttp = "http://127.0.0.1:{WORLD}{paths[i % 6]}"\n' for i, n in enumerate(names)]
    return (f'[defaults]\nevery = 1\ntimeout = 0.5\n[notify]\nwebhook = "http://127.0.0.1:{WORLD}/hook"\n'
            f"[web]\nport = {PORT}\n" + "".join(rows))


def memory(pid: int) -> float:
    status = Path(f"/proc/{pid}/status").read_text()
    return int(status.split("VmRSS:")[1].split()[0]) / 1024


def number(name: str) -> float:
    text = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/metrics", timeout=5).read().decode()
    return float(text.split(f"beaconwatch_{name} ")[1].split("\n")[0])


with tempfile.TemporaryDirectory() as folder:
    file = Path(folder, "t.toml")
    file.write_text(targets(0))
    world = subprocess.Popen([sys.executable, HERE / "world.py", str(WORLD)], stdout=subprocess.DEVNULL)
    time.sleep(1)
    program = subprocess.Popen([sys.executable, "-c", "from beaconwatch.cli import main; raise SystemExit(main())",
                                file, "--db", Path(folder, "t.db")],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        start, round_, stuck = time.monotonic(), 0, []
        time.sleep(2)
        while (passed := time.monotonic() - start) < SECONDS:
            round_ += 1
            file.write_text(targets(round_))
            program.send_signal(signal.SIGHUP)
            to = random.choice(["on", "off"])
            for name in ("shop", "hook"):
                url = f"http://127.0.0.1:{WORLD}/switch/{name}/{to}"
                urllib.request.urlopen(urllib.request.Request(url, method="POST")).close()
            reader = socket.create_connection(("127.0.0.1", PORT))              # opens the page and never reads
            reader.sendall(b"GET /events HTTP/1.1\r\nHost: localhost\r\n\r\n")
            stuck.append(reader)
            if len(stuck) > 5:
                stuck.pop(0).close()
            if round_ % 5 == 0:
                print(f"{passed:4.0f} s  round {round_:3}  {memory(program.pid):6.1f} MB  "
                      f"{number('checks_total'):7.0f} checks  lag {number('loop_lag_seconds') * 1000:4.0f} ms  "
                      f"{number('readers'):.0f} readers  {number('unsent_messages'):3.0f} unsent", flush=True)
            time.sleep(1)
        for reader in stuck:
            reader.close()
        stop = time.monotonic()
        program.send_signal(signal.SIGTERM)
        code = program.wait(10)
        print(json.dumps({"exit code": code, "seconds to stop": round(time.monotonic() - stop, 2)}))
    finally:
        program.kill()
        world.kill()
```
:::

Four small changes are left. `store.py` gets `count_unsent`, `schedule.py` loses `watch_all` (its test now has its own), `app.js` removes targets that are `gone`, and the tests give a `Pulse` to `Recorder` and `make_app`:

```python
    def count_unsent(self) -> int:
        return int(self.db.execute("SELECT count(*) FROM event WHERE sent = 0").fetchone()[0])
```

```js
  if (view.state === 'gone') {
    targets.get(view.target)?.row.remove();
    targets.delete(view.target);
    return;
  }
```

## Self-check

> [!CHECK]
> - When does Python tell you that a forgotten task has failed?
> - In which order does the program take itself apart, and why?
> - What does loop lag measure?
> - How do you tell a leak from a cache that's filling up?

## Checkpoint

Level 2 is done. You've written something that others can depend on, and you know what it does when things go wrong, because you've made them go wrong.

So far you've used databases, web servers and loops that others have built. In level 3 you'll go below that line. You'll write a database: files, pages, trees, a log that survives a power cut, and SQL on top.
