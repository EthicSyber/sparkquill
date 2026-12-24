---
title: "D16: Live updates"
group: "Part 2: Emberdesk, built to last"
summary: "New messages appear by themselves, for many visitors at once, with async views and one long answer from the server."
decks: [python, sql]
---
## What you'll build

Grace takes a ticket, and it moves on Linus's screen before she has let go of the mouse. Ada sees an answer to her ticket the moment it's written. Then you open 500 pages at once, and see what breaks.

## What you'll learn

- What async is good for in a web app, and what it isn't
- Server-sent events: one answer that never quite ends
- Telling all the processes of your site that something has changed
- What happens when a connection drops, and it will
- A limit on connections to the database

## Why not keep asking?

Since D10 the board asks every 15 seconds: "Anything new?" With 200 agents that's 13 requests a second, all day, and the answer is nearly always "no". And when something does happen, it still takes 7 seconds on average until they see it.

Turn it around: the page asks **once**, and the server answers when there's something to say.

| Way | How it works | Good for |
|---|---|---|
| Polling | the page asks again and again | news that may be a minute old. Very simple |
| **Server-sent events** | one ordinary request with an answer that stays open | news from the server to the page |
| WebSockets | a line that both sides can talk on | games, drawing together, typing in one document |

A help desk only needs news in one direction. For the other one there are forms, and you already have those. So: server-sent events. They're plain HTTP, the browser connects again by itself, and cookies and permissions work as always.

## Step 1: say that something has changed

A real site runs as several processes. Grace's request arrives in one of them, and Linus's page hangs on another. They don't share any memory. But all of them share PostgreSQL, and it has a loudspeaker built in:

```text
$ docker compose exec -T db psql -qU emberdesk -c "LISTEN desk" -c "SELECT pg_notify('desk', 'ticket-7')" -c "SELECT 'done'"
 pg_notify 
-----------
 
(1 row)

Asynchronous notification "desk" with payload "ticket-7" received from server process with PID 10406.
 ?column? 
----------
 done
(1 row)
```

Whoever has said `LISTEN desk` gets every message on that channel. The best part: a message that's sent inside a **transaction** goes out when the transaction is saved. If it's taken back, nobody hears anything. So nobody is told about something that didn't happen, and nobody looks too early.

The start of `desk/live.py`:

```python
"""Tell open pages that something has changed. PostgreSQL carries the news between the processes."""

import asyncio
import logging
from collections import defaultdict
from contextlib import contextmanager

import psycopg
from django.db import connection

log = logging.getLogger("emberdesk.live")
CHANNEL = "desk"
STILL_HERE = 20  # seconds
LONGEST = 600  # then the browser connects again, and has to show who it is


def tell(*topics):
    """Goes out when the transaction is saved, and not at all if it's taken back."""
    with connection.cursor() as cursor:
        for topic in topics:
            cursor.execute("SELECT pg_notify(%s, %s)", [CHANNEL, topic])
```

`desk/steps.py` is the only place that changes a ticket. That pays off now, because three lines are enough. With `from .live import tell`:

| In | Before the `return` |
|---|---|
| `send` | `tell("board")` |
| `move` | `tell("board", f"ticket-{ticket.pk}")` |
| `reply` | `tell(f"ticket-{pk}")`, as the last line |

`take_next` uses `move`, so it's covered.

> [!TIP]
> The message only says **that** ticket 7 has changed, never what. The page then fetches it in the usual way, and all the checks from D10 apply: a customer doesn't get internal notes. If you sent the reply itself through the loudspeaker, you'd have to do all those checks a second time, somewhere else.

## Step 2: wait for many at once

Until now, each request had a thread to itself. A thread that waits for ten minutes does nothing, but it's taken. With 500 open pages you'd need 500 of them, just for waiting.

**Async** is made for this. An `async` function can say `await`: "I'm waiting, do something else until then." One thread can look after thousands of functions that wait. It doesn't make anything *faster*. If your code calculates, or asks the database one thing after another, async gains you nothing. It's for **waiting a lot, for many, at the same time**.

The rest of `desk/live.py`:

```python
class Hub:
    """One connection to PostgreSQL for all the open pages of this process."""

    def __init__(self):
        self.pages = defaultdict(set)
        self.task = None

    @contextmanager
    def subscribe(self, topic):
        changed = asyncio.Event()
        changed.set()  # look once now: something may have happened since the page was made
        self.pages[topic].add(changed)
        if self.task is None or self.task.done():
            self.task = asyncio.create_task(self.listen())
        try:
            yield changed
        finally:
            self.pages[topic].discard(changed)
            if not self.pages[topic]:
                del self.pages[topic]
            if not self.pages:
                self.task.cancel()
                self.task = None

    def wake(self, topic=None):
        for name in [topic] if topic else list(self.pages):
            for changed in self.pages.get(name, ()):
                changed.set()

    async def listen(self):
        settings = connection.get_connection_params()
        address = {name: settings[name] for name in ("host", "port", "user", "password", "dbname")}
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(**address, autocommit=True) as news:
                    await news.execute(f"LISTEN {CHANNEL}")
                    self.wake()  # whatever happened before we could hear it
                    async for message in news.notifies():
                        self.wake(message.payload)
            except psycopg.OperationalError as error:
                log.warning("no news from the database: %s", error)
                await asyncio.sleep(2)


hub = Hub()


async def stream(topic):
    """Server-sent events: "change" when it's time to look again, and a sign of life in between."""
    end = asyncio.get_running_loop().time() + LONGEST
    with hub.subscribe(topic) as changed:
        yield "retry: 3000\n\n"
        while asyncio.get_running_loop().time() < end:
            try:
                await asyncio.wait_for(changed.wait(), STILL_HERE)
            except TimeoutError:
                yield ": still here\n\n"
            else:
                changed.clear()
                yield "event: change\ndata: 1\n\n"
```

`Hub` has one connection to PostgreSQL for the whole process, however many pages are open. Each page gets an `asyncio.Event`, a little flag that somebody can raise and somebody else can wait for. When a message comes in, the hub raises the flags of all the pages that care about this subject.

In `stream`, each `yield` goes to the browser at once. The format is as simple as it gets: lines of `name: value`, and an empty line after each message.

Five things can go wrong here, and each has its line:

| What goes wrong | What the code does |
|---|---|
| Something changes after the page was made, but before it listens | the flag is raised from the start: look once |
| The connection to PostgreSQL breaks | connect again, and wake everyone, because they may have missed something |
| A browser disappears without a word | the "still here" line can't be delivered, and the server notices |
| A proxy closes lines on which nothing happens, often after 60 seconds | "still here" every 20 seconds |
| Somebody is signed out, or loses the right to see a ticket | after ten minutes the line ends. The browser connects again, and is checked again |

Five changes in a row raise the same flag five times, and that's one look. It's exactly what we want: the page needs to be up to date, not to relive each moment.

## Step 3: a view that takes its time

In `desk/views.py`:

```python
from asgiref.sync import sync_to_async
from django.db import connection
from django.http import FileResponse, Http404, JsonResponse, StreamingHttpResponse

from . import live, numbers, steps


@never_cache
@require_safe
async def news(request, pk=None):
    """Says when the board, or one ticket, has changed. Not what: the page asks for that itself."""
    user = await request.auser()
    if pk is None:
        if not user.is_agent:
            raise PermissionDenied
    elif not await Ticket.objects.visible_to(user).filter(pk=pk).aexists():
        raise Http404
    await sync_to_async(lambda: connection.close())()  # this request can last ten minutes
    response = StreamingHttpResponse(
        live.stream("board" if pk is None else f"ticket-{pk}"), content_type="text/event-stream"
    )
    response["X-Accel-Buffering"] = "no"  # for nginx: pass it on at once
    return response
```

Everything that asks the database has an `a` in front now: `auser()`, `aexists()`, and so on for `aget`, `acount`, `asave`. You `await` them. Things without such a twin go through `sync_to_async`.

The line with `close()` is easy to forget. Django keeps the connection to the database until the request is over, and that's usually a blink. Here it would be ten minutes, for each open page.

Two addresses in `desk/urls.py`:

```python
path("board/news/", views.news, name="board-news"),
path("tickets/<int:pk>/news/", views.news, name="ticket-news"),
```

## Step 4: the page listens

In `board.html`, the part gets a second way to stay fresh:

```html
<div data-part="columns" data-from="{% url 'desk:board' %}" data-every="60" data-news="{% url 'desk:board-news' %}" tabindex="-1">
```

And the same in `ticket_detail.html`:

```html
<div data-part="ticket" data-from="{{ ticket.get_absolute_url }}" data-every="60" data-news="{% url 'desk:ticket-news' ticket.pk %}" tabindex="-1">
```

It still asks once a minute, in case all else fails. In `parts.js`, this replaces everything from `// A part with data-every` on:

```javascript
// Parts that keep themselves fresh: at once when the server says so (data-news), and now and then in any case

for (const { dataset } of document.querySelectorAll("[data-part][data-every]")) {
  let late = false; // there's news, but somebody is using the part
  let timer = null;
  let source = null;

  async function look() {
    const part = document.querySelector(`[data-part="${dataset.part}"]`);
    const here = document.activeElement;
    late = part.ariaBusy === "true" || (part !== here && part.contains(here)) || typed(part);
    if (typed(part)) alertInside(part, "There may be something new here. You'll see it when your reply is sent.");
    if (late || document.hidden) return;
    const fresh = await load(part, dataset.from).catch(() => null);
    if (!fresh) return;
    // "Reply sent" would be gone after half a second, because our own reply is news as well
    const said = [...part.querySelectorAll(".message:not([role], [data-kept])")];
    for (const message of said) message.dataset.kept = "";
    fresh.prepend(...said);
    if (part === here) fresh.focus();
  }

  // A hundred pages hear the news in the same moment. They shouldn't all ask in the same moment.
  function soon() {
    clearTimeout(timer);
    timer = setTimeout(look, 100 + 400 * Math.random());
  }

  function listen() {
    source?.close();
    source = null;
    if (document.hidden || !dataset.news) return;
    source = new EventSource(dataset.news);
    source.addEventListener("change", soon);
  }

  listen();
  document.addEventListener("visibilitychange", listen);
  document.addEventListener("focusout", () => late && soon());
  setInterval(look, dataset.every * 1000);
}

function typed(part) {
  return [...part.querySelectorAll("textarea, input[type=file]")].some((field) => field.value !== "");
}
```

`EventSource` is built into every browser. It connects, reads the messages, and connects again when the line breaks. The rest is about manners:

- **Nobody loses what they're typing.** If there's text in the reply box, the part stays as it is, and a line says that there may be something new.
- **Not all at once.** When a ticket moves, a hundred boards hear about it in the same millisecond. If all of them fetched the board in that moment, you'd have built an attack on your own site. A random pause of up to 0.4 seconds spreads them out, and nobody notices.
- **A tab in the background hangs up.** When you come back to it, it connects, and looks once.

## Step 5: a server that can do it

`runserver` can't do this. It speaks **WSGI**, the old way of connecting a web server and Python: one request, one answer, done. It would collect our endless answer until it's complete. The newer way is **ASGI**, and Uvicorn is a server for it:

```bash
uv add uvicorn "psycopg[binary,pool]"
```

`runserver` also delivered the static files for you. During development, `config/asgi.py` can do that:

```python
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_asgi_application()

from django.conf import settings  # noqa: E402

if settings.DEBUG:
    from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler

    application = ASGIStaticFilesHandler(application)  # what runserver does for you
```

From now on, this is how you start Emberdesk:

```bash
uv run uvicorn config.asgi:application --reload
```

> [!PITFALL]
> `--reload` waits for open requests before it starts again, and now there are requests that last ten minutes. If it hangs after you've saved a file, close the page, or add `--timeout-graceful-shutdown 1`.

Open the board in two different browsers, or in one normal and one private window. Sign in as Grace in one and as Linus in the other, and take a ticket.

## Step 6: five hundred pages

Two windows prove little. `crowd.py`, next to `manage.py`, opens as many as you like:

```python
"""Open many pages at once, change one ticket, and see how long the news takes. For your own machine only."""

import asyncio
import os
import sys
import time

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.db import connection  # noqa: E402
from django.test import Client  # noqa: E402

from desk.live import tell  # noqa: E402


async def page(host, port, cookie, heard):
    reader, writer = await asyncio.open_connection(host, port)
    writer.write(f"GET /board/news/ HTTP/1.1\r\nHost: {host}\r\nCookie: {cookie}\r\n\r\n".encode())
    async for line in reader:
        if b"change" in line:
            await heard.put(time.perf_counter())


def connections():
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()")
        return cursor.fetchone()[0] - 1  # not this one


async def main(number, port=8000, host="127.0.0.1"):
    agent = await get_user_model().objects.filter(is_agent=True).afirst()
    client = Client()
    await client.aforce_login(agent)
    name = settings.SESSION_COOKIE_NAME
    cookie = f"{name}={client.cookies[name].value}"
    heard = asyncio.Queue()
    pages = [asyncio.create_task(page(host, port, cookie, heard)) for _ in range(number)]
    for _ in pages:
        await heard.get()  # each page hears one "change" when it's connected
    await asyncio.sleep(1)
    while not heard.empty():
        heard.get_nowait()
    print(f"{number} pages open, {await asyncio.to_thread(connections)} connections to the database")
    start = time.perf_counter()
    await asyncio.to_thread(tell, "board")
    saved = time.perf_counter()
    times = sorted([1000 * (await heard.get() - start) for _ in pages])
    print(f"saving took {1000 * (saved - start):.0f} ms")
    print(f"the first knew after {times[0]:.0f} ms, the last after {times[-1]:.0f} ms")
    for task in pages:
        task.cancel()


if __name__ == "__main__":
    asyncio.run(main(*map(int, sys.argv[1:3])))
```

The first try with 100 pages went well. The one with 500 ended with this, on the server:

```text
django.db.utils.OperationalError: connection failed: connection to server at "127.0.0.1", port 5432 failed:
FATAL:  sorry, too many clients already
```

Waiting costs hardly anything, but **arriving** does. Each of the 500 has to be recognised first, and for that it needs the database for a moment. All of them came at the same time, and PostgreSQL allows 100 connections. This isn't only a test: whenever your server starts again, every open page comes back at once.

The answer is a **pool**: a few connections that are lent out and given back. Whoever comes when they're all out waits a few milliseconds. In `settings.py`, right after `DATABASES`:

```python
DATABASES["default"]["OPTIONS"] = {"pool": {"min_size": 1, "max_size": 10, "timeout": 20}}
```

Start the server again, and in a second terminal:

```text
$ uv run python crowd.py 100
100 pages open, 12 connections to the database
saving took 1 ms
the first knew after 2 ms, the last after 5 ms
$ uv run python crowd.py 500
500 pages open, 12 connections to the database
saving took 1 ms
the first knew after 3 ms, the last after 36 ms
```

500 pages, and a dozen connections to the database: ten from the pool, the one that listens, and the one that `crowd.py` uses. This is one process on one machine, and the pages are on the same machine, so on the internet you add the way there and back. But that's the only thing you add.

## Step 7: tests

`desk/tests/test_live.py`:

```python
import asyncio
from unittest import mock

from asgiref.sync import sync_to_async
from django.db import connection, transaction
from django.test import TransactionTestCase
from django.urls import reverse

from desk import live, steps

from .base import People

HANG_UP = """
SELECT pg_terminate_backend(pid) FROM pg_stat_activity
WHERE datname = current_database() AND query LIKE 'LISTEN%'
"""


class LiveTests(People, TransactionTestCase):
    def setUp(self):
        self.make_people()
        self.printer = self.ticket()
        for name, value in (("hub", live.Hub()), ("STILL_HERE", 0.3)):  # each test has its own event loop
            change = mock.patch.object(live, name, value)
            change.start()
            self.addCleanup(change.stop)

    async def open(self, user, name, *args):
        await self.async_client.aforce_login(user)
        return await self.async_client.get(reverse(f"desk:{name}", args=args))

    async def hears(self, lines):
        """Did something change? Reads until the line is quiet."""
        changed = False
        async with asyncio.timeout(10):
            async for line in lines:
                if b"still here" in line:
                    return changed
                changed = changed or b"event: change" in line

    async def test_a_reply_wakes_the_page(self):
        response = await self.open(self.ada, "ticket-news", self.printer.pk)
        self.assertEqual(response["Content-Type"], "text/event-stream")
        lines = aiter(response)
        self.assertTrue(await self.hears(lines))  # at the start: look once
        self.assertFalse(await self.hears(lines))
        await sync_to_async(steps.reply)(self.printer.pk, "Any news?", by=self.grace)
        self.assertTrue(await self.hears(lines))

    async def test_no_news_about_a_change_that_was_taken_back(self):
        def try_and_fail():
            with transaction.atomic():
                steps.move(self.printer.pk, "open", by=self.grace)
                transaction.set_rollback(True)

        lines = aiter(await self.open(self.grace, "board-news"))
        await self.hears(lines)
        await sync_to_async(try_and_fail)()
        self.assertFalse(await self.hears(lines))

    async def test_the_line_to_the_database_breaks(self):
        def hang_up():
            with connection.cursor() as cursor:
                cursor.execute(HANG_UP)

        lines = aiter(await self.open(self.grace, "board-news"))
        await self.hears(lines)
        with self.assertLogs("emberdesk.live"):
            await sync_to_async(hang_up)()
            await asyncio.sleep(2.5)
        self.assertTrue(await self.hears(lines))  # connected again: look once

    async def test_who_may_listen(self):
        self.assertEqual((await self.open(self.eve, "ticket-news", self.printer.pk)).status_code, 404)
        self.assertEqual((await self.open(self.ada, "board-news")).status_code, 403)
        await self.async_client.alogout()
        self.assertEqual((await self.async_client.get(reverse("desk:board-news"))).status_code, 302)

    async def test_nothing_is_left_behind(self):
        lines = live.stream("board")
        await anext(lines)
        self.assertEqual(len(live.hub.pages["board"]), 1)
        await lines.aclose()
        self.assertEqual((dict(live.hub.pages), live.hub.task), ({}, None))
```

A test may be `async` too, and `self.async_client` is the browser for it. `TransactionTestCase` is needed because an ordinary test never saves its transaction, so the loudspeaker would stay silent for ever.

The last but two is the nicest: it cuts the hub's line to PostgreSQL in the middle of the work, as when the database is restarted. The page mustn't notice anything, except that it looks once more.

Every wait has a limit of ten seconds. A test about waiting that waits for ever is worse than one that fails.

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 87 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.......................................................................................
----------------------------------------------------------------------
Ran 87 tests in 12.224s

OK
Destroying test database for alias 'default'...
```

## How it works

Follow one click. Grace presses "Take it". Her request changes the ticket, writes the history and calls `pg_notify`, all in one transaction. PostgreSQL saves it, and then hands the message to every connection that listens: one for each process of your site. In each process, the hub raises the flags of the pages that have the board open. Their `stream` functions wake up, and write `event: change` to the browsers. Each browser waits for a random moment and fetches the board, with its own cookie and its own rights.

No step in this chain has to be perfect. If a message is lost, the page looks again when it connects, and once a minute anyway. That's a good rule for everything live: **the message is only a hint, and the database is the truth**. A system in which a lost message means a wrong screen will show wrong screens.

And the one that's honest about its limits: under ASGI, Django still runs your ordinary views in threads, and each open line keeps a sleeping thread as well. Memory is what you run out of first, at some thousands of pages for each process. Then you start a second process, and thanks to PostgreSQL nothing has to change in the code.

## Practice

**1.** The page `/tickets/`, the list, should be live too, for customers. Which topic would it listen to, and where do you call `tell`?

:::answer
One topic for each person, such as `person-12`, and `tell(f"person-{ticket.requester_id}")` in `send`, `move` and `reply`. Not `board`: then every customer would learn when something happens to anybody, and the site would load a list for each of them each time. In the view, use `request.user`'s own number, and never one from the address.
:::

**2.** Why does `tell` stand in `steps.py`, and not in a signal such as `post_save`?

:::answer
`take_next` and `move` save once, but other code may save a ticket twice, or change many with `update()`, which sends no signal at all. A step is what people care about, so the step tells them. And whoever reads `steps.py` sees everything that happens.
:::

**3.** A colleague wants to put the text of the reply into `pg_notify`, "to save a request". Give two reasons against it.

:::answer
Whoever listens would get it without the check of who may see it, internal notes included. And a message may have at most 8,000 bytes: a longer reply makes `pg_notify` fail, and with it the whole transaction. The reply would be gone.
:::

> [!PROJECT]
> **Who else is here?** Two agents open the same ticket and both write an answer. The customer gets two, and they don't agree. Show it: "Linus T. has this open as well", within a second, and only to agents. It has to work when the two are connected to different processes. It has to go away when Linus closes the page, and also when his laptop runs out of battery.

:::hint
You need a table: ticket, person, and **until when** it counts. The stream already gives a sign of life every 20 seconds, so each line can move the "until" a bit further. If the browser says goodbye, delete the row. If it doesn't, time does it for you. Only call `tell` when somebody comes or goes, not each time the "until" moves. Otherwise the pages wake each other for ever.
:::

:::solution Project solution
At the end of `desk/models.py`, then `makemigrations`:

```python
class Viewer(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="viewers")
    person = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    until = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["ticket", "person"], name="viewer_once")]

    def __str__(self):
        return f"{self.person} has {self.ticket} open"
```

`desk/here.py`:

```python
"""Which agents have a ticket open right now."""

from contextlib import aclosing
from datetime import timedelta

from asgiref.sync import sync_to_async
from django.db import connection
from django.utils import timezone

from .live import STILL_HERE, tell
from .models import Viewer

LONG_ENOUGH = timedelta(seconds=3 * STILL_HERE)


def look(ticket, person):
    now = timezone.now()
    viewer, _ = Viewer.objects.get_or_create(ticket_id=ticket, person=person, defaults={"until": now})
    back = viewer.until <= now
    Viewer.objects.filter(pk=viewer.pk).update(until=now + LONG_ENOUGH)
    if back:
        tell(f"ticket-{ticket}")
    connection.close()


def leave(ticket, person):
    Viewer.objects.filter(ticket_id=ticket, person=person).delete()
    tell(f"ticket-{ticket}")
    connection.close()


def others(ticket, person):
    viewers = Viewer.objects.filter(ticket=ticket, until__gt=timezone.now()).exclude(person=person)
    return [str(viewer.person) for viewer in viewers.select_related("person").order_by("pk")]


async def stream(lines, ticket, person):
    """The same lines, and each of them shows that this person is still here."""
    try:
        async with aclosing(lines):
            async for line in lines:
                await sync_to_async(look)(ticket, person)
                yield line
    finally:
        await sync_to_async(leave)(ticket, person)
```

`stream` wraps the stream from the lesson, and doesn't need to know what's in it. `look` and `leave` close the connection for the same reason as the view.

In the view `news`, with `here` in the import:

```python
lines = live.stream("board" if pk is None else f"ticket-{pk}")
if pk and user.is_agent:
    lines = here.stream(lines, pk, user)
response = StreamingHttpResponse(lines, content_type="text/event-stream")
```

In `TicketDetail.get_context_data`:

```python
others=here.others(ticket, user) if user.is_agent else [],
```

And in `ticket_detail.html`, above the description:

```html
{% if others %}<p class="tag">{{ others|join:", " }} {{ others|pluralize:"has,have" }} this open as well.</p>{% endif %}
```

`desk/tests/test_here.py`:

```python
from contextlib import aclosing
from datetime import timedelta
from unittest import mock

from asgiref.sync import sync_to_async
from django.test import TransactionTestCase
from django.utils import timezone

from desk import here
from desk.models import Viewer

from .base import People


class HereTests(People, TransactionTestCase):
    def setUp(self):
        self.make_people()
        self.printer = self.ticket()

    def test_who_is_here(self):
        here.look(self.printer.pk, self.grace)
        here.look(self.printer.pk, self.linus)
        self.assertEqual(here.others(self.printer, self.grace), [str(self.linus)])
        here.leave(self.printer.pk, self.linus)
        self.assertEqual(here.others(self.printer, self.grace), [])

    def test_a_browser_that_never_said_goodbye(self):
        here.look(self.printer.pk, self.linus)
        with mock.patch.object(timezone, "now", return_value=timezone.now() + timedelta(minutes=5)):
            self.assertEqual(here.others(self.printer, self.grace), [])

    def test_only_a_change_is_news(self):
        with mock.patch.object(here, "tell") as tell:
            for _ in range(3):
                here.look(self.printer.pk, self.linus)
        tell.assert_called_once_with(f"ticket-{self.printer.pk}")

    def test_customers_dont_see_it(self):
        here.look(self.printer.pk, self.grace)
        for user, sees in ((self.linus, True), (self.ada, False)):
            self.client.force_login(user)
            page = self.client.get(self.printer.get_absolute_url())
            self.assertEqual("open as well" in page.text, sees)

    async def test_the_line_ends(self):
        async def lines():
            yield "one"
            yield "two"

        async with aclosing(here.stream(lines(), self.printer.pk, self.linus)) as stream:
            await anext(stream)
            self.assertEqual(await Viewer.objects.acount(), 1)
        self.assertEqual(await sync_to_async(Viewer.objects.count)(), 0)
```

If Linus has two tabs and closes one, he's gone for up to 20 seconds, until the other one gives its next sign of life. You could count the tabs. Ask yourself first whether anybody would notice.
:::

## Quick reference

| Task | How |
|---|---|
| Tell everyone, once it's saved | `SELECT pg_notify('channel', 'text')` in the transaction |
| Listen | `LISTEN channel`, then `async for message in connection.notifies()` |
| An answer in pieces | `StreamingHttpResponse(async_generator(), content_type="text/event-stream")` |
| One message | `"event: change\ndata: 1\n\n"` |
| A sign of life | `": anything\n\n"` |
| How long to wait before connecting again | `"retry: 3000\n\n"` |
| In the browser | `new EventSource(address).addEventListener("change", …)` |
| Ask the database in async code | `aget`, `aexists`, `acount`, `async for` |
| Anything else that's not async | `await sync_to_async(function)(…)` |
| Wait, but not for ever | `asyncio.wait_for(…, seconds)` or `asyncio.timeout(seconds)` |
| Limit the connections | `"OPTIONS": {"pool": {"max_size": 10}}` |

## Self-check

**Q1.** Your colleague makes all views `async` "so that the site is faster". What do you say?

:::answer
It won't be. An ordinary view that asks the database three things takes just as long. Async helps when many requests spend a long time waiting, as here, or when one view asks several other sites at the same time. Everywhere else it's only more difficult.
:::

**Q2.** Why does the page look once when it connects, although nobody has sent a message?

:::answer
Between making the page and listening there's a gap, and after a broken line there's a bigger one. Whatever happened in it was announced to nobody. Looking once closes the gap, however long it was.
:::

**Q3.** The live updates work on your machine, but on the server they arrive in bunches, every few minutes. Where do you look?

:::answer
At the proxy in front of it. Many of them collect an answer before they pass it on. `X-Accel-Buffering: no` turns that off in nginx, and compressing the answer can have the same effect.
:::

> [!CHECK]
> You're done with D16 when a ticket moves on both screens at once, `crowd.py 500` finishes, and all tests pass. Next, you'll change the database under all these open pages, without anybody noticing: [D17, changing a live database](/tracks/django/d17-changing-a-live-database).
