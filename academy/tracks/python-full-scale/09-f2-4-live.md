---
title: "F2.4: Live for everyone"
group: "Level 2: Running (beaconwatch)"
summary: Show every result on a web page the moment it arrives, and make sure that one stuck reader can never hold up the others or the program.
decks: [python]
labs: [python-security-toolkit]
tags: [python]
---
## What you'll build

A status page at `http://localhost:8780/` that changes by itself. Behind it there's a stream that you can also read with `curl`:

```text
$ curl -N localhost:8780/events
data: [{"target": "shop", "state": "up", ...}, {"target": "search", "state": "up", ...}]

data: [{"target": "shop", "state": "up", "ms": 1.94, "detail": "status 503", ...}]

data: [{"target": "search", "state": "up", "ms": 21.8, "detail": "status 200", ...}]
```

And when the connection breaks, the page says so. A status page that shows old data as if it were new is worse than none.

## What you'll learn

- **Server-sent events**: a stream from the server to the page, in 20 lines
- One source, many readers, and why the obvious way ends in a standstill
- Merging news for slow readers, so that memory has a limit
- Protecting a page that only runs on your own computer

## Break it: the closed laptop

You have a list of connected readers. When there's news, you write it to each one:

```python
async def publish(data: bytes) -> None:
    for reader in readers:
        reader.write(data)
        await reader.drain()        # wait until this one has room
```

It works in every test. Then somebody opens the page on a laptop, and closes the lid. The connection is still there, but nobody reads. The operating system collects what we send, up to a few megabytes. After that, `drain` waits until there's room, and there never will be.

`stuck.py`, in [the files](#the-files), tries to send news 50 times a second to one good reader and one like this:

```text
naive: 58 rounds of news in 5 seconds, the good reader has heard 59
ours: 213 rounds of news in 5 seconds, the good reader has heard 213
```

The naive version didn't get slow. After about a second it **stopped**, for ever. And since our checks would call `publish`, all the checks would stand still as well. A stranger with a laptop has switched off your monitoring.

Without `drain`, nothing would wait. Python would collect everything for the sleeping reader, until the memory is full.

You know this question from F2.3: what gives way? For results we made the producer wait. Here that would be wrong. No reader is important enough to hold up the checks.

## Step 1: what does a slow reader need?

Think about what's in the stream: "the shop is up", "the shop is up", "the shop is down", "the shop is up". If a reader has missed the first three, does it need them? No. It needs to know how things are **now**.

So for each reader we don't keep a list of all news, but the newest view of each target:

```python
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
```

- `offer` puts a view into a dictionary. If an older one about the same target is waiting, it's replaced.
- `take` waits until there's something, and takes everything at once.
- A fast reader gets every step. A slow one gets fewer messages with more in them. **All of them end up with the truth.**
- The memory for each reader has a limit: one view for each target, however long the laptop sleeps.

This is called **conflation**. Stock exchanges do it with prices, and games do it with positions.

```python
def publish(self, view: View) -> None:
    """An ordinary function without await, so it can't wait for anybody."""
    self.latest[view.target] = view
    for reader in self._readers:
        reader.offer(view)
```

`publish` is a normal function. Without `async`, it **can't** wait for anybody, and that's a promise you can see in the first line. When something must never block, leave out the `async`, and nobody can add an `await` later without noticing.

## Step 2: new readers

A page that has just been opened needs everything, not only the next change. So a new reader starts with a copy of all the latest views. In `Reader.__init__`, `_waiting` is filled and `_news` is set, and the first `take` returns the whole picture.

Nothing can slip through between the picture and the news. There's no `await` between copying the views and joining the list.

`reader()` is a context manager, so a reader is taken off the list however the connection ends:

```python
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
```

## Step 3: the stream

Server-sent events are the simplest way to send news to a page. It's a normal answer that never ends. Each message is a line that starts with `data:`, followed by an empty line. In the browser, `EventSource` reads it and connects again by itself when the connection breaks.

```python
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
```

Look at what's limited here:

- `MAX_READERS`: nobody can fill the program with connections.
- `PATIENCE`: a reader that doesn't take a message within 10 seconds is thrown out. If the laptop wakes up, `EventSource` connects again and gets the whole picture. Losing the connection costs nothing, and that's what makes it safe to be strict.
- `TICK`: when there's no news for 15 seconds, an empty list goes out.

Why the last one? On the page, "no news" can mean that all is quiet, or that the cable is unplugged. The tick is the difference:

```js
function summarise() {
  const quiet = (Date.now() - heard) / 1000;
  document.body.classList.toggle('stale', quiet > 40);
  if (quiet > 40) {
    summary.textContent = heard ? `No news for ${Math.round(quiet)} seconds. What you see is old.` : 'Connecting …';
    return;
  }
  const down = [...targets.values()].filter(({ view }) => view.state === 'down').map(({ view }) => view.target);
  summary.textContent = down.length ? `Down: ${down.join(', ')}` : `All ${targets.size} targets are well`;
}
```

After 40 seconds without a word, the table fades, and the page says "What you see is old." You've seen this thought in every lesson so far: **I don't know** must never look like **all is well**.

> [!NOTE]
> The version from the first draft of this lesson crashed when a reader closed the page at the wrong moment, with a page-long error in the log. The tests hadn't found it, since they always say goodbye properly. `curl` with `timeout 2` found it in the first minute. Try your program with tools that behave badly.

## Step 4: a page that's safe

The page shows `detail`, and that comes from servers that aren't ours. With `innerHTML`, any of them could put a script into your status page. `textContent` can't do that. A second line of defence is the `Content-Security-Policy` header: even if a script got in, the browser wouldn't run it, because it may only run files from our own address.

And then there's something that surprises many people:

```python
async def only_our_hosts(request: web.Request, handler: Handler) -> web.StreamResponse:
    # A foreign web page can point its own name at 127.0.0.1. Then the browser would let it read our answers.
    if request.url.host not in hosts:
        raise web.HTTPForbidden(text="unknown host")
    return await handler(request)
```

The page listens on `127.0.0.1`, so nobody else can reach it. **But your browser can**, and your browser runs the scripts of every page you open. A page at `evil.example` can change its own address to `127.0.0.1` after it has been loaded. For the browser it's still the same site, and it lets the script read our answers. This is called **DNS rebinding**. It has one weak point: the browser still sends `Host: evil.example`. So we look at the name.

There's no login. For more people than you, put a web server with a login and HTTPS in front, such as Caddy or nginx, and add its name to `hosts`. Don't open the port to the network as it is.

## Step 5: closing time

A stream that never ends is a problem when the program wants to stop. The website would politely wait for all its readers. So `hub.close()` tells each one that it's over, `take` returns `None`, and the streams end by themselves:

```python
async with asyncio.TaskGroup() as group:
    writing = group.create_task(recorder.run())
    helpers = [group.create_task(compact_daily(database))]
    if settings.webhook:
        helpers.append(group.create_task(notify(database, webhook(session, settings.webhook))))
    try:
        async with website(make_app(hub, database), "127.0.0.1", settings.port):
            try:
                await watch_all(settings.targets, Checker(session), handle)
            finally:
                hub.close()             # tell the readers, or the website would wait for them
    finally:
        for helper in helpers:
            helper.cancel()
        recorder.close()          # what we know must reach the disk
        await writing
```

This order isn't an accident. The next lesson is about it.

## Practice

**1.** `take` swaps the dictionary for a new one. Why not `views = list(self._waiting.values())`, then send them, then `self._waiting.clear()`?

:::answer
Sending has an `await` in it. While we wait, new views arrive in the dictionary, and `clear` would throw them away unsent. If one of them was "the shop is down", this reader would show "up" until the next change. Swapping happens in one line without an `await`, so nothing can get in between.
:::

**2.** In `test_a_slow_reader_misses_steps_and_never_the_end`, 100,000 views are published. How many does the reader get, and what would you have to see if there were a bug?

:::answer
Three, one for each target, with the newest numbers. If it got more, the memory for slow readers would have no limit. If the numbers weren't the last ones, a slow reader would show an old state for good.
:::

**3.** Add the availability of the last 24 hours to the page. `/api/targets` already has it, as `day`.

:::hint
The page can ask `/api/targets` when it loads, and once a minute after that. Ask yourself why it isn't in the stream.
:::

:::solution
Add a column to the table in `index.html` and one more cell in `rowFor`, and in `app.js`:

```js
async function availability() {
  const answer = await fetch('api/targets');
  if (!answer.ok) return;
  for (const { target, day } of (await answer.json()).targets) {
    if (day !== null) rowFor(target).row.cells[5].textContent = `${(day * 100).toFixed(2)} %`;
  }
}
availability();
setInterval(availability, 60_000);
```

In the stream, we'd have to ask the database at every result, and for a number that hardly changes. Different data gets old at a different pace, so it may travel in a different way.
:::

## The files

:::solution src/beaconwatch/hub.py
```python
"""One source of news, any number of readers, and none of them can hold it up."""
import asyncio
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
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


def make_app(hub: Hub, database: Database, hosts: frozenset[str] = LOCAL) -> web.Application:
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

    app = web.Application(middlewares=[only_our_hosts])
    app.add_routes([web.get(path, page) for path in PAGE])
    app.add_routes([web.get("/api/targets", targets), web.get("/events", events)])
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

:::solution src/beaconwatch/page/index.html
```html
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<title>beaconwatch</title>
<link rel="stylesheet" href="style.css">
<main>
  <h1>beaconwatch</h1>
  <p id="summary" role="status">Connecting …</p>
  <table>
    <thead><tr><th>Target<th>State<th>Since<th>Took<th>Last answer</thead>
    <tbody id="rows"></tbody>
  </table>
</main>
<script type="module" src="app.js"></script>
```
:::

:::solution src/beaconwatch/page/app.js
```js
const rows = document.getElementById('rows');
const summary = document.getElementById('summary');
const targets = new Map(); // name -> {view, row}
let heard = 0; // when the server last said anything

function rowFor(name) {
  if (!targets.has(name)) {
    const row = document.createElement('tr');
    for (let n = 0; n < 5; n++) row.append(document.createElement('td'));
    const next = [...targets.keys()].filter((other) => other > name).sort()[0];
    rows.insertBefore(row, next ? targets.get(next).row : null);
    targets.set(name, { row });
  }
  return targets.get(name);
}

function show(view) {
  const entry = rowFor(view.target);
  entry.view = view;
  const since = view.since ? new Date(view.since).toLocaleString() : '';
  const cells = [view.target, view.state, since, `${Math.round(view.ms)} ms`, view.detail];
  // textContent, never innerHTML: the detail comes from a server that we don't control.
  cells.forEach((text, n) => (entry.row.cells[n].textContent = text));
  entry.row.className = view.state;
}

function summarise() {
  const quiet = (Date.now() - heard) / 1000;
  document.body.classList.toggle('stale', quiet > 40);
  if (quiet > 40) {
    summary.textContent = heard ? `No news for ${Math.round(quiet)} seconds. What you see is old.` : 'Connecting …';
    return;
  }
  const down = [...targets.values()].filter(({ view }) => view.state === 'down').map(({ view }) => view.target);
  summary.textContent = down.length ? `Down: ${down.join(', ')}` : `All ${targets.size} targets are well`;
}

const events = new EventSource('events'); // the browser connects again by itself
events.onmessage = (message) => {
  heard = Date.now();
  JSON.parse(message.data).forEach(show);
  summarise();
};
setInterval(summarise, 1000);
```
:::

:::solution src/beaconwatch/page/style.css
```css
body { font: 16px/1.5 system-ui, sans-serif; background: #0b0f14; color: #d8e1ea; }
main { max-width: 60rem; margin: 2rem auto; padding: 0 1rem; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: .4rem .8rem .4rem 0; border-bottom: 1px solid #24303c; }
#summary { font-size: 1.2rem; }
.up td:nth-child(2) { color: #5fe08a; }
.down td:nth-child(2) { color: #ff8080; font-weight: bold; }
.unknown td:nth-child(2) { color: #ffd166; }
.stale table { opacity: .4; }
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
from .hub import Hub, View
from .notify import notify, webhook
from .schedule import watch_all
from .store import Entry, Store
from .targets import Settings
from .web import make_app, website


async def serve(settings: Settings, path: Path, show: Callable[[Event], None]) -> None:
    async with Database(path) as database, new_session() as session:
        healths = await database.run(Store.healths)
        recorder, hub = Recorder(database), Hub()

        async def handle(result: Result) -> None:
            health, event = observe(healths.get(result.target, Health()), result)
            healths[result.target] = health
            if event:
                show(event)
            hub.publish(View(result.target, health.state, health.since, result.at, result.ms, result.detail))
            await recorder.put(Entry(result, health, event))

        async with asyncio.TaskGroup() as group:
            writing = group.create_task(recorder.run())
            helpers = [group.create_task(compact_daily(database))]
            if settings.webhook:
                helpers.append(group.create_task(notify(database, webhook(session, settings.webhook))))
            try:
                async with website(make_app(hub, database), "127.0.0.1", settings.port):
                    try:
                        await watch_all(settings.targets, Checker(session), handle)
                    finally:
                        hub.close()             # tell the readers, or the website would wait for them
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

:::solution tests/test_web.py
```python
import asyncio
import json
from datetime import UTC, datetime

import aiohttp
import pytest
from aiohttp.test_utils import TestClient, TestServer

from beaconwatch import web as web_module
from beaconwatch.database import Database
from beaconwatch.hub import Hub, View
from beaconwatch.web import make_app

NOW = datetime(2026, 12, 7, tzinfo=UTC)


def view(target: str, ms: float = 1) -> View:
    return View(target, "up", NOW, NOW, ms, "status 200")


def test_a_reader_gets_everything_first_and_then_the_news():
    async def main():
        hub = Hub()
        hub.publish(view("a"))
        hub.publish(view("b"))
        with hub.reader() as reader:
            assert [v.target for v in await reader.take()] == ["a", "b"]
            hub.publish(view("a", 2))
            assert await reader.take() == [view("a", 2)]
        assert len(hub) == 0
    asyncio.run(main())


def test_a_slow_reader_misses_steps_and_never_the_end():
    async def main():
        hub = Hub()
        with hub.reader() as slow:
            for n in range(100_000):
                hub.publish(view(f"t{n % 3}", n))
            return [v.ms for v in await slow.take()]
    assert asyncio.run(main()) == [99_999, 99_997, 99_998]


def with_client(tmp_path, test):
    async def main():
        hub = Hub()
        async with Database(tmp_path / "t.db") as database, TestClient(TestServer(make_app(hub, database))) as client:
            await test(hub, client)
    asyncio.run(main())


async def next_message(response: aiohttp.ClientResponse):
    line = await asyncio.wait_for(response.content.readline(), 5)
    await response.content.readline()
    return json.loads(line.removeprefix(b"data: "))


def test_live_news_over_http(tmp_path):
    async def test(hub, client):
        hub.publish(view("a"))
        async with client.get("/events") as response:
            assert response.content_type == "text/event-stream"
            assert [v["target"] for v in await next_message(response)] == ["a"]
            hub.publish(view("b", 7))
            assert [(v["target"], v["ms"]) for v in await next_message(response)] == [("b", 7)]
            hub.close()
            assert await response.content.read() == b""         # the server ends it, and nobody waits
    with_client(tmp_path, test)


def test_when_nothing_happens_the_page_hears_that_too(tmp_path, monkeypatch):
    monkeypatch.setattr(web_module, "TICK", 0.05)

    async def test(hub, client):
        async with client.get("/events") as response:
            assert await next_message(response) == []
    with_client(tmp_path, test)


def test_a_reader_that_goes_away_is_forgotten(tmp_path, monkeypatch):
    monkeypatch.setattr(web_module, "TICK", 0.02)

    async def test(hub, client):
        async with client.get("/events") as response:
            await next_message(response)
            assert len(hub) == 1
        for _ in range(100):
            if not len(hub):
                return
            await asyncio.sleep(0.02)
        pytest.fail("the reader is still there")
    with_client(tmp_path, test)


def test_not_too_many_readers(tmp_path, monkeypatch):
    monkeypatch.setattr(web_module, "MAX_READERS", 1)

    async def test(hub, client):
        hub.publish(view("a"))
        async with client.get("/events") as first:
            await next_message(first)
            async with client.get("/events") as second:
                assert second.status == 503
    with_client(tmp_path, test)


def test_the_page_and_its_headers(tmp_path):
    async def test(hub, client):
        for path in ("/", "/app.js", "/style.css"):
            async with client.get(path) as response:
                assert response.status == 200
                assert "default-src 'none'" in response.headers["Content-Security-Policy"]
        async with client.get("/../store.py") as response:
            assert response.status == 404
        async with client.get("/", headers={"Host": "evil.example"}) as response:
            assert response.status == 403
    with_client(tmp_path, test)


def test_the_data(tmp_path):
    async def test(hub, client):
        hub.publish(view("a"))
        async with client.get("/api/targets") as response:
            [target] = (await response.json())["targets"]
        assert (target["target"], target["state"], target["day"]) == ("a", "up", None)
    with_client(tmp_path, test)
```
:::

:::solution The experiment: stuck.py
```python
"""One reader works, and one opened the page on a laptop and closed the lid. How much news gets through?"""
import asyncio
import json
import time
from datetime import UTC, datetime

from beaconwatch.hub import Hub, View

NOW = datetime(2026, 12, 7, tzinfo=UTC)
TARGETS = 500


async def experiment(kind: str) -> None:
    hub, writers, longest = Hub(), [], 0.0

    async def naive(reader, writer):
        writers.append(writer)
        await asyncio.Event().wait()

    async def ours(reader, writer):
        with hub.reader() as news:
            while (views := await news.take()) is not None:
                writer.write(json.dumps([v.data() for v in views]).encode() + b"\n")
                await writer.drain()

    server = await asyncio.start_server(naive if kind == "naive" else ours, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    good, _ = await asyncio.open_connection("127.0.0.1", port, limit=2**24)
    lid_closed = await asyncio.open_connection("127.0.0.1", port, limit=1024)       # never reads
    await asyncio.sleep(0.1)
    heard = 0

    async def listen():
        nonlocal heard
        while line := await good.readline():
            heard = max(heard, round(max(v["ms"] for v in json.loads(line))))

    async def publish():
        nonlocal longest
        for number in range(1, 10_000):
            start = time.perf_counter()
            views = [View(f"t{n}", "up", NOW, NOW, number, "status 200") for n in range(TARGETS)]
            if kind == "naive":
                data = json.dumps([v.data() for v in views]).encode() + b"\n"
                for writer in writers:
                    writer.write(data)
                    await writer.drain()            # waits until this reader has room
            else:
                for view in views:
                    hub.publish(view)
            longest = max(longest, time.perf_counter() - start)
            sent[0] = number
            await asyncio.sleep(0.02)

    sent = [0]
    tasks = [asyncio.create_task(listen()), asyncio.create_task(publish())]
    await asyncio.sleep(5)
    print(f"{kind}: {sent[0]} rounds of news in 5 seconds, the good reader has heard {heard}")
    for task in tasks:
        task.cancel()
    del lid_closed


for kind in ("naive", "ours"):
    try:
        asyncio.run(experiment(kind))
    except Exception as e:
        print(type(e), e)
```
:::

`Settings` in `targets.py` gets a field `port`, read from `[web]` in the same way as the webhook. You'll find it in the full file of the next lesson.

## Self-check

> [!CHECK]
> - How can a closed laptop stop a whole program?
> - Why does a slow reader still end up with the right picture?
> - What tells the page the difference between "nothing new" and "no connection"?
> - Why does a page on `127.0.0.1` have to check the `Host` header?

## Checkpoint

Everybody can watch, and nobody can get in the way. One question is left, and it's the hardest: does it still work in a month? Next: [F2.5: Healthy for weeks](/tracks/python-full-scale/f2-5-weeks).
