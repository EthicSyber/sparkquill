---
title: "F2.1: A thousand checks at once"
group: "Level 2: Running (beaconwatch)"
summary: Start a monitoring service with asyncio - check web pages, ports and certificates at the same time, give everything a timeout, and see what a single blocking line does.
decks: [python]
labs: [python-functions, python-security-toolkit]
tags: [python]
---
## What you'll build

flintcheck from level 1 starts, works and ends. **beaconwatch** starts, and then it stays: it watches your services day and night, tells you when one goes down, and shows everything on a live page. In this lesson it learns to ask:

```text
$ beaconwatch targets.toml
ok   shop                24 ms  status 200
ok   search             304 ms  status 200
DOWN reports           2003 ms  no answer after 2 s
DOWN billing              2 ms  status 500
ok   database             1 ms  connected
DOWN old-mail             1 ms  [Errno 111] Connect call failed ('127.0.0.1', 8925)
```

Look at the times. Together they make 2.3 seconds, and that's how long the program took for the slowest one alone, start included. All six were checked **at the same time**, in one thread.

## What you'll learn

- How `asyncio` does many things at once with a single thread
- What `await` really says, and what happens when you forget it
- Task groups, timeouts and limits
- Catching errors without catching a cancellation

## Step 1: one thread, many conversations

In F1.4 you used a thread for each device. That's fine for 16. For 5,000 connections that stay open for weeks, threads get expensive, and every piece of shared data becomes a risk.

asyncio works differently. There's one thread with a **loop**. A task runs until it reaches an `await` on something that isn't ready, such as an answer from the network. Then it goes to sleep, and the loop runs another one.

```text
task A   ask the shop ....................... answer!  store it
task B            ask billing ... answer!  store it
task C                      ask the database .............. answer!
         ^ only one of them runs at any moment; the dots are waiting, and cost nothing
```

It follows that **between two `await`s, nothing else runs**. That's the good news and the bad news:

- Good: nobody can change your data in the middle of a line. Most problems with threads don't exist here.
- Bad: a task that doesn't `await` holds up everything.

## Break it: one blocking line

`lab/world.py`, in [the files](#the-files), is a small internet on your own computer, with services that work, fail, or take their time. Start it in a second terminal:

```bash
uv init --package beaconwatch && cd beaconwatch
uv add aiohttp
uv add --dev pytest mypy ruff
uv run python lab/world.py
```

This script does 30 checks of 0.3 seconds each, once with `urllib`, which blocks, and once with `aiohttp`, which waits properly. Next to them runs a heartbeat that should come every 0.1 seconds:

```python
async def heartbeat(gaps: list[float]) -> None:
    while True:
        start = time.perf_counter()
        await asyncio.sleep(0.1)
        gaps.append(time.perf_counter() - start)


async def blocking() -> None:
    urllib.request.urlopen(URL).read()          # no await: nothing else can run


async def waiting() -> None:
    async with aiohttp.ClientSession() as session, session.get(URL) as response:
        await response.read()
```

```text
blocking: 9.1 s in all, longest gap between two heartbeats 9.1 s
waiting: 0.3 s in all, longest gap between two heartbeats 0.1 s
```

`async def` alone makes nothing asynchronous. In the first version the checks ran one after the other, and for nine seconds **the whole program was dead**: no heartbeat, no status page, no reaction to Ctrl+C.

> [!PITFALL]
> Nothing warns you. The usual suspects are `requests`, `time.sleep`, `sqlite3`, reading big files, and long calculations. In F2.3 you'll see what to do with things that have to block. ruff finds some of them with the `ASYNC` rules, which are switched on in our `pyproject.toml`.

## Step 2: what to check

```python
@dataclass(frozen=True, slots=True)
class Target:
    name: str
    kind: Kind
    address: str            # a URL for http, host:port for the others
    every: float            # seconds from one check to the next
    timeout: float
    contains: str           # http: this text must be in the answer
    days: int               # tls: the certificate must be good for this long
```

`targets.py` reads these from a TOML file, and refuses unknown names and impossible values, as in F1.2. One rule is new: **a timeout can't be longer than the interval**. Otherwise a second check of the same target would be due while the first one is still waiting.

## Step 3: ask, and always get an answer

```python
class Checker:
    """Checks a target, and waits first when `limit` others are being checked."""
    def __init__(self, session: aiohttp.ClientSession, limit: int = 200):
        self._session = session
        self._limit = asyncio.Semaphore(limit)

    async def __call__(self, target: Target) -> Result:
        async with self._limit:
            loop = asyncio.get_running_loop()
            at, start = datetime.now(UTC), loop.time()
            try:
                async with asyncio.timeout(target.timeout):
                    detail = await self._ask(target)
                ok = True
            except TimeoutError:
                ok, detail = False, f"no answer after {target.timeout:g} s"
            except (CheckFailed, aiohttp.ClientError, OSError) as e:
                ok, detail = False, str(e) or type(e).__name__
            return Result(target.name, at, ok, (loop.time() - start) * 1000, detail)
```

A check has only two ends, good or bad, so it always returns a `Result`. Read the parts slowly, because each one is there for a reason:

**`asyncio.timeout`** covers everything inside: finding the address, connecting, waiting and reading. A server can accept a connection and then say nothing for an hour. Without a timeout, you'd wait for that hour.

**The `except` lines name what they catch.** You might be tempted to write `except Exception`. But then a typing mistake in our own code would be reported as "the shop is down". A bug should look like a bug.

**`CancelledError` isn't in the list.** When the program stops, asyncio throws this exception into every task, at its `await`. If you catch it and go on, the task can't be stopped any more. It isn't an `Exception` but a `BaseException`, so that it isn't caught by accident.

**`loop.time()` measures, `datetime.now` dates.** The clock on the wall can jump, for example when the computer corrects its time. The loop's clock only ever goes forward, at an even pace. Use it for every duration.

The three kinds of check are short. The TLS one connects, and looks at how long the certificate is good for:

```python
async def _tls(self, target: Target) -> str:
    host, port = split_address(target)
    _, writer = await asyncio.open_connection(host, port, ssl=ssl.create_default_context())
    try:
        certificate = writer.get_extra_info("peercert")
    finally:
        writer.close()
    left = (ssl.cert_time_to_seconds(certificate["notAfter"]) - datetime.now(UTC).timestamp()) / 86400
    if left < target.days:
        raise CheckFailed(f"the certificate runs out in {left:.0f} days")
    return f"certificate good for {left:.0f} days"
```

A certificate that has run out is among the most common reasons why a site goes down, and it's the only one that you can know weeks ahead.

## Step 4: all of them

```python
async def check_all(targets: Iterable[Target], check: Check) -> list[Result]:
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(check(target)) for target in targets]
    return [task.result() for task in tasks]
```

`create_task` starts the work, and the `async with` ends when all tasks are done. If one of them raises an exception, the group cancels the others and passes the exception on. No task can get lost, and none keeps running when you've left the block.

## Step 5: not all of them

A loop can start 5,000 checks in a moment. Should it? Take the limit away, on a computer that allows 1,024 open files for each program:

```text
limit 5000: 0.6 s
   3983 DOWN 1:8900 ssl:default [Too many open files]
   1017 ok   status 200
  slowest 554 ms
```

Every connection is an open file. So beaconwatch reported 3,983 services as down, and **all of them were fine**. The monitor itself was broken, and blamed the world.

Even without that error, a crowd makes every measurement wrong:

| At most | All 5,000 done after | Slowest answer |
|---|---|---|
| 1,000 | 1.4 s | 313 ms |
| 200 | 1.3 s | 75 ms |
| 50 | 2.7 s | 86 ms |

The service always answers after 20 ms. With 1,000 at once, we measure our own crowd. With 200, we're just as fast, and the numbers mean something.

That's what the `Semaphore` is for. It has 200 places. `async with self._limit` takes one, or waits until one is free. Note where the clock starts: **after** we have a place. Waiting for our own turn isn't the service's fault.

## Step 6: test against a real server

The tests start the small world on a free port, inside the test itself:

```python
def ask(*make, limit: int = 200) -> list[Result]:
    """Start the small world, and check targets whose address is made from its port."""
    async def main():
        async with TestServer(world()) as server, new_session() as session:
            return await check_all([m(server.port) for m in make], Checker(session, limit))
    return asyncio.run(main())
```

```python
@pytest.mark.parametrize("make, ok, detail", [
    (http("/ok/a"), True, "status 200"),
    (http("/ok/a", contains="Welcome"), True, "status 200"),
    (http("/ok/a", contains="Goodbye"), False, "'Goodbye' isn't in the answer"),
    (http("/broken"), False, "status 500"),
    (http("/slow/3", timeout=0.1), False, "no answer after 0.1 s"),
    (lambda port: target("a", "tcp", f"127.0.0.1:{port}"), True, "connected"),
    (lambda port: target("a", "tls", f"127.0.0.1:{port}"), False, "SSL"),
])
def test_one_check(make, ok, detail):
    [result] = ask(make)
    assert result.ok is ok and detail in result.detail
```

This tests our code, `aiohttp` and the network of the operating system together, and takes less than half a second. And there's one test for what's so easily forgotten:

```python
def test_cancelling_gets_through():
    async def main():
        async with TestServer(world()) as server, new_session() as session:
            task = asyncio.create_task(Checker(session)(http("/slow/9", timeout=20)(server.port)))
            await asyncio.sleep(0.05)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
    asyncio.run(main())
```

## Practice

**1.** Someone changes `except TimeoutError` to `except BaseException`, "to be safe". What happens when you press Ctrl+C?

:::answer
asyncio cancels the tasks. Each one catches its `CancelledError` and turns it into "DOWN", and in a service that runs for ever it goes on with the next check. The program can't be stopped except with `kill -9`, and your last results are all wrong.
:::

**2.** Write a check for a name: does `shop.example` have an address, and is it the one you expect?

:::hint
`socket.getaddrinfo` blocks. The loop has a method of the same name that you can `await`.
:::

:::solution
```python
import asyncio
import socket

from beaconwatch.checks import CheckFailed


async def check_name(name: str, expected: str = "") -> str:
    """Does the name have an address, and is it the one we expect?"""
    loop = asyncio.get_running_loop()
    try:
        found = await loop.getaddrinfo(name, None, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise CheckFailed(f"{name} has no address") from e
    addresses = sorted({str(address[0]) for *_, address in found})
    if expected and expected not in addresses:
        raise CheckFailed(f"{name} is {', '.join(addresses)}, not {expected}")
    return ", ".join(addresses)
```

The loop runs the blocking function in a thread and wakes you when it's done. To use the check, add a kind `dns` to `targets.py`, and a `case` to `_ask`. mypy reminds you of the second when you've done the first: `_ask` would no longer return something in every case.
:::

**3.** Why does `new_session` switch off cookies, and close every connection after use?

:::answer
We want to know what a new visitor sees. With a connection that's still open from the last check, the shop would look healthy even when no new visitor can connect. And a cookie could show us the page of somebody who's logged in. A check has to do what a real user does, or it answers a different question.
:::

## The files

:::solution pyproject.toml
```toml
[project]
name = "beaconwatch"
version = "0.1.0"
description = "Watches services day and night, and tells you when one goes down"
requires-python = ">=3.12"
dependencies = ["aiohttp>=3.13"]

[project.scripts]
beaconwatch = "beaconwatch.cli:main"

[dependency-groups]
dev = ["pytest>=9", "mypy>=1.19", "ruff>=0.14"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.mypy]
strict = true
files = ["src"]

[tool.ruff]
line-length = 120

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP", "SIM", "RUF", "ASYNC"]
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


def read_targets(text: str) -> list[Target]:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise TargetError(f"not a TOML file: {e}") from e
    if extra := data.keys() - {"defaults", "target"}:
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

:::solution src/beaconwatch/checks.py
```python
"""Asking a service how it is. Whatever goes wrong becomes a Result; only cancelling gets through."""
import asyncio
import ssl
from collections.abc import Callable, Coroutine, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

import aiohttp

from .targets import Target

MAX_BODY = 256 * 1024


@dataclass(frozen=True, slots=True)
class Result:
    target: str
    at: datetime
    ok: bool
    ms: float
    detail: str


type Check = Callable[[Target], Coroutine[Any, Any, Result]]


class CheckFailed(Exception):
    """The service answered, and the answer is wrong."""


class Checker:
    """Checks a target, and waits first when `limit` others are being checked."""
    def __init__(self, session: aiohttp.ClientSession, limit: int = 200):
        self._session = session
        self._limit = asyncio.Semaphore(limit)

    async def __call__(self, target: Target) -> Result:
        async with self._limit:
            loop = asyncio.get_running_loop()
            at, start = datetime.now(UTC), loop.time()
            try:
                async with asyncio.timeout(target.timeout):
                    detail = await self._ask(target)
                ok = True
            except TimeoutError:
                ok, detail = False, f"no answer after {target.timeout:g} s"
            except (CheckFailed, aiohttp.ClientError, OSError) as e:
                ok, detail = False, str(e) or type(e).__name__
            return Result(target.name, at, ok, (loop.time() - start) * 1000, detail)

    async def _ask(self, target: Target) -> str:
        match target.kind:
            case "http":
                return await self._http(target)
            case "tcp":
                return await self._tcp(target)
            case "tls":
                return await self._tls(target)

    async def _http(self, target: Target) -> str:
        async with self._session.get(target.address) as response:
            if response.status != 200:
                raise CheckFailed(f"status {response.status}")
            if target.contains:
                body = await response.content.read(MAX_BODY)
                if target.contains.encode() not in body:
                    raise CheckFailed(f"{target.contains!r} isn't in the answer")
            return f"status {response.status}"

    async def _tcp(self, target: Target) -> str:
        host, port = split_address(target)
        _, writer = await asyncio.open_connection(host, port)
        writer.close()
        return "connected"

    async def _tls(self, target: Target) -> str:
        host, port = split_address(target)
        _, writer = await asyncio.open_connection(host, port, ssl=ssl.create_default_context())
        try:
            certificate = writer.get_extra_info("peercert")
        finally:
            writer.close()
        left = (ssl.cert_time_to_seconds(certificate["notAfter"]) - datetime.now(UTC).timestamp()) / 86400
        if left < target.days:
            raise CheckFailed(f"the certificate runs out in {left:.0f} days")
        return f"certificate good for {left:.0f} days"


def split_address(target: Target) -> tuple[str, int]:
    parts = urlsplit(f"//{target.address}")
    return str(parts.hostname), int(parts.port or 0)


async def check_all(targets: Iterable[Target], check: Check) -> list[Result]:
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(check(target)) for target in targets]
    return [task.result() for task in tasks]


def new_session() -> aiohttp.ClientSession:
    # No cookies and no reused connections: every check starts like a new visitor.
    return aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=0, force_close=True),
                                 cookie_jar=aiohttp.DummyCookieJar(), headers={"User-Agent": "beaconwatch"})
```
:::

:::solution src/beaconwatch/cli.py
```python
import argparse
import asyncio
import sys
from pathlib import Path

from .checks import Checker, Result, check_all, new_session
from .targets import Target, TargetError, read_targets


async def once(targets: list[Target]) -> list[Result]:
    async with new_session() as session:
        return await check_all(targets, Checker(session))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="beaconwatch", description="Watch services day and night.")
    parser.add_argument("targets", type=Path, help="a TOML file")
    args = parser.parse_args(argv)
    try:
        targets = read_targets(args.targets.read_text(encoding="utf-8"))
    except (OSError, TargetError) as e:
        print(f"{args.targets}: {e}", file=sys.stderr)
        return 2
    results = asyncio.run(once(targets))
    for r in results:
        print(f"{'ok  ' if r.ok else 'DOWN'} {r.target:<14} {r.ms:7.0f} ms  {r.detail}")
    return 0 if all(r.ok for r in results) else 1
```
:::

:::solution lab/world.py
```python
"""A small internet on port 8900, with services that behave well, badly, and in between.

GET /ok/<anything>       answers in 20 ms
GET /slow/<seconds>      takes its time
GET /broken              status 500
GET /switch/<name>       works until you turn it off:   curl -X POST localhost:8900/switch/<name>/off   (or /on)
POST /hook               takes messages, and prints them
"""
import asyncio
import sys

from aiohttp import web

off: set[str] = set()


async def ok(request: web.Request) -> web.Response:
    await asyncio.sleep(0.02)
    return web.Response(text="Welcome to the shop")


async def slow(request: web.Request) -> web.Response:
    await asyncio.sleep(float(request.match_info["seconds"]))
    return web.Response(text="finally")


async def broken(request: web.Request) -> web.Response:
    return web.Response(status=500)


async def switch(request: web.Request) -> web.Response:
    return web.Response(status=503 if request.match_info["name"] in off else 200)


async def turn(request: web.Request) -> web.Response:
    name = request.match_info["name"]
    if request.match_info["to"] == "off":
        off.add(name)
    else:
        off.discard(name)
    return web.Response(text=f"{name} is {request.match_info['to']}\n")


async def hook(request: web.Request) -> web.Response:
    if "hook" in off:
        return web.Response(status=503)
    print(await request.text(), flush=True)
    return web.Response()


def world() -> web.Application:
    app = web.Application()
    app.add_routes([
        web.get("/ok/{name}", ok), web.get("/slow/{seconds}", slow), web.get("/broken", broken),
        web.get("/switch/{name}", switch), web.post("/switch/{name}/{to:on|off}", turn), web.post("/hook", hook),
    ])
    return app


if __name__ == "__main__":
    web.run_app(world(), host="127.0.0.1", port=int(sys.argv[1]) if len(sys.argv) > 1 else 8900,
                print=lambda *_: print("the world is on port 8900", flush=True), access_log=None)
```
:::

:::solution targets.toml
```toml
[defaults]
every = 30
timeout = 2

[[target]]
name = "shop"
http = "http://127.0.0.1:8900/ok/shop"
contains = "Welcome"

[[target]]
name = "search"
http = "http://127.0.0.1:8900/slow/0.3"

[[target]]
name = "reports"
http = "http://127.0.0.1:8900/slow/5"

[[target]]
name = "billing"
http = "http://127.0.0.1:8900/broken"

[[target]]
name = "database"
tcp = "127.0.0.1:8900"

[[target]]
name = "old-mail"
tcp = "127.0.0.1:8925"
```
:::

:::solution tests/conftest.py and tests/test_checks.py
```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "lab"))
```

```python
import asyncio
import socket

import pytest
from aiohttp.test_utils import TestServer
from world import world

from beaconwatch.checks import Checker, Result, check_all, new_session
from beaconwatch.targets import Target


def target(name: str, kind: str, address: str, timeout: float = 5, contains: str = "") -> Target:
    return Target(name, kind, address, 30, timeout, contains, 14)


def ask(*make, limit: int = 200) -> list[Result]:
    """Start the small world, and check targets whose address is made from its port."""
    async def main():
        async with TestServer(world()) as server, new_session() as session:
            return await check_all([m(server.port) for m in make], Checker(session, limit))
    return asyncio.run(main())


def http(path: str, **more):
    return lambda port: target(path, "http", f"http://127.0.0.1:{port}{path}", **more)


@pytest.mark.parametrize("make, ok, detail", [
    (http("/ok/a"), True, "status 200"),
    (http("/ok/a", contains="Welcome"), True, "status 200"),
    (http("/ok/a", contains="Goodbye"), False, "'Goodbye' isn't in the answer"),
    (http("/broken"), False, "status 500"),
    (http("/slow/3", timeout=0.1), False, "no answer after 0.1 s"),
    (lambda port: target("a", "tcp", f"127.0.0.1:{port}"), True, "connected"),
    (lambda port: target("a", "tls", f"127.0.0.1:{port}"), False, "SSL"),
])
def test_one_check(make, ok, detail):
    [result] = ask(make)
    assert result.ok is ok and detail in result.detail


def test_nobody_listens():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))        # taken, and nobody accepts connections
        [result] = ask(lambda _: target("a", "tcp", f"127.0.0.1:{s.getsockname()[1]}"))
    assert not result.ok and "Connect call failed" in result.detail


def test_never_more_than_the_limit_at_once():
    now = most = 0

    class Counting(Checker):
        async def _ask(self, target: Target) -> str:
            nonlocal now, most
            now += 1
            most = max(most, now)
            await asyncio.sleep(0.001)
            now -= 1
            return ""

    async def main():
        await check_all([target(f"t{n}", "tcp", "a:1") for n in range(100)], Counting(None, limit=7))
    asyncio.run(main())
    assert most == 7


def test_cancelling_gets_through():
    async def main():
        async with TestServer(world()) as server, new_session() as session:
            task = asyncio.create_task(Checker(session)(http("/slow/9", timeout=20)(server.port)))
            await asyncio.sleep(0.05)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
    asyncio.run(main())
```
:::

:::solution tests/test_targets.py
```python
import pytest

from beaconwatch.targets import TargetError, read_targets


def test_defaults_can_be_changed_for_one_target():
    shop, mail = read_targets('[defaults]\nevery = 60\n[[target]]\nname = "shop"\nhttp = "https://shop.example"\n'
                              '[[target]]\nname = "mail"\ntcp = "[2001:db8::1]:25"\nevery = 10\n')
    assert (shop.kind, shop.every, shop.timeout) == ("http", 60, 10)
    assert (mail.kind, mail.address, mail.every) == ("tcp", "[2001:db8::1]:25", 10)


@pytest.mark.parametrize("text, message", [
    ("", "no .*target.* to watch"),
    ("[[target]]\nname = 1", "has no name"),
    ('[[target]]\nname = "a"', "exactly one of"),
    ('[[target]]\nname = "a"\nhttp = "http://a.example"\ntcp = "a:1"', "exactly one of"),
    ('[[target]]\nname = "a"\nhttp = "a.example"', "isn't a web address"),
    ('[[target]]\nname = "a"\nhttp = "file:///etc/passwd"', "isn't a web address"),
    ('[[target]]\nname = "a"\ntcp = "a.example"', "isn't host:port"),
    ('[[target]]\nname = "a"\ntcp = "a:99999"', "isn't host:port"),
    ('[[target]]\nname = "a"\ntcp = "a:1"\nevry = 5', "a: unknown: evry"),
    ('[[target]]\nname = "a"\ntcp = "a:1"\nevery = 5\ntimeout = 9', "no longer than 'every'"),
    ('[[target]]\nname = "a"\ntcp = "a:1"\n[[target]]\nname = "a"\ntcp = "b:1"', "listed twice: a"),
])
def test_mistakes(text, message):
    with pytest.raises(TargetError, match=message):
        read_targets(text)
```
:::

:::solution The measurements: blocking.py and crowd.py
```python
"""30 checks of 0.3 s, and a heartbeat that should come every 0.1 s."""
import asyncio
import time
import urllib.request

import aiohttp

URL = "http://127.0.0.1:8900/slow/0.3"


async def heartbeat(gaps: list[float]) -> None:
    while True:
        start = time.perf_counter()
        await asyncio.sleep(0.1)
        gaps.append(time.perf_counter() - start)


async def blocking() -> None:
    urllib.request.urlopen(URL).read()          # no await: nothing else can run


async def waiting() -> None:
    async with aiohttp.ClientSession() as session, session.get(URL) as response:
        await response.read()


async def measure(check) -> None:
    gaps: list[float] = []
    beat = asyncio.create_task(heartbeat(gaps))
    start = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        for _ in range(30):
            group.create_task(check())
    total = time.perf_counter() - start
    await asyncio.sleep(0.15)
    beat.cancel()
    print(f"{check.__name__}: {total:.1f} s in all, longest gap between two heartbeats {max(gaps):.1f} s")


asyncio.run(measure(blocking))
asyncio.run(measure(waiting))
```

```python
"""Check 5,000 targets, with and without a limit."""
import asyncio
import sys
import time
from collections import Counter

from beaconwatch.checks import Checker, check_all, new_session
from beaconwatch.targets import Target

TARGETS = [Target(f"t{n}", "http", f"http://127.0.0.1:8900/ok/{n}", 30, 10, "", 14) for n in range(5000)]


async def main(limit: int) -> None:
    async with new_session() as session:
        start = time.perf_counter()
        results = await check_all(TARGETS, Checker(session, limit))
        print(f"limit {limit}: {time.perf_counter() - start:.1f} s")
        for (ok, detail), count in Counter((r.ok, r.detail[-40:]) for r in results).most_common(3):
            print(f"  {count:5} {'ok  ' if ok else 'DOWN'} {detail}")
        print(f"  slowest {max(r.ms for r in results):.0f} ms")


asyncio.run(main(int(sys.argv[1])))
```
:::

## Self-check

> [!CHECK]
> - What can happen between two `await`s, and what can't?
> - Why does a check catch some exceptions, but neither all of them nor `CancelledError`?
> - Why did 3,983 healthy services look as if they were down?
> - Which clock do you use for a duration, and why?

## Checkpoint

beaconwatch can ask 5,000 services in little more than a second. Now it has to do that again and again, at the right moment, and know when a failure is worth waking somebody. Next: [F2.2: Time is an input](/tracks/python-full-scale/f2-2-time).
