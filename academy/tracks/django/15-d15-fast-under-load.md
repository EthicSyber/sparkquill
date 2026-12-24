---
title: "D15: Fast with a million rows"
group: "Part 2: Emberdesk, built to last"
summary: "Fill the database, find the slow pages by measuring, and fix them one at a time."
decks: [python, sql]
---
## What you'll build

Three years of a busy help desk in two minutes: a million tickets. A small tool that tells you which pages are slow. A search over all of them that takes 20 milliseconds, and a page with numbers that never keeps anyone waiting.

## What you'll learn

- Making a lot of realistic data, quickly
- Measuring before changing anything
- Reading a query plan
- Indexes that fit a question, and small ones for a small part of the table
- Real search, built into PostgreSQL
- Caching, and the harder half: when to throw it away

## Why now?

Every page is fast with twenty tickets. Your own machine never shows you the problem, because you never have enough data. The first one to notice is a customer, on a Monday, two years from now. So get the two years today.

> [!PITFALL]
> Don't make things fast on a feeling. Most feelings about speed are wrong, and the "fix" makes the code harder to read for nothing. Measure, change one thing, measure again.

## Step 1: a million tickets

`desk/management/commands/fill.py`:

```python
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

TICKETS = """
INSERT INTO desk_ticket (title, description, requester_id, status, assignee_id, solved, created, updated)
SELECT
    thing || ' ' || problem,
    'Since ' || day || ' the ' || lower(thing) || ' ' || problem || '. The message says E-' || code
        || '. ' || extra || '.',
    requester, status,
    CASE WHEN status <> 'new' THEN agent END,
    CASE WHEN status IN ('solved', 'closed') THEN least(sent + work, now()) END,
    sent, least(sent + work, now())
FROM (
    SELECT
        n, sent, work, code, requester, agent, thing, problem, day, extra,
        CASE
            WHEN n > %(n)s * 0.999 THEN 'new'
            WHEN n > %(n)s * 0.99 OR luck > 0.999 THEN (ARRAY['open', 'waiting', 'solved'])[1 + n %% 3]
            ELSE 'closed'
        END AS status
    FROM (
        SELECT
            n,
            now() - interval '3 years' * (1 - n::float / %(n)s) AS sent,
            interval '1 hour' * (1 + 200 * random() ^ 4) AS work,
            random() AS luck,
            (1000 + 9000 * random())::int AS code,
            (%(people)s::bigint[])[1 + (%(most)s * random() ^ 3)::int] AS requester,
            (%(agents)s::bigint[])[1 + n %% 20] AS agent,
            (ARRAY['Printer', 'Laptop', 'VPN', 'Projector', 'Door badge', 'Mailbox', 'Wi-Fi', 'Phone',
                   'Calendar', 'Coffee machine'])[1 + (9 * random())::int] AS thing,
            (ARRAY['doesn''t start', 'is very slow', 'shows an error', 'forgets the password',
                   'makes a noise', 'stopped after the update', 'can''t be found', 'is locked']
            )[1 + (7 * random())::int] AS problem,
            (ARRAY['Monday', 'yesterday', 'this morning', 'the move', 'last week']
            )[1 + (4 * random())::int] AS day,
            (ARRAY['Restarting didn''t help', 'My colleague has the same problem', 'It''s urgent',
                   'It worked before', 'Please call me'])[1 + (4 * random())::int] AS extra
        FROM generate_series(1, %(n)s) AS n
    ) AS made_up
) AS tickets
"""
EVENTS = """
INSERT INTO desk_event (ticket_id, who_id, before, after, created)
SELECT id, requester_id, '', 'new', created FROM desk_ticket
UNION ALL
SELECT id, assignee_id, 'open', 'solved', solved FROM desk_ticket WHERE solved IS NOT NULL
"""


class Command(BaseCommand):
    help = "Fill an empty practice database with three years of a busy help desk."

    def add_arguments(self, parser):
        parser.add_argument("number", type=int, nargs="?", default=1_000_000)

    @transaction.atomic
    def handle(self, *args, number, **options):
        users = get_user_model().objects
        if users.exists():
            raise CommandError("There's something in this database already.")
        password = make_password("ember-in-the-dark")
        people = users.bulk_create(
            users.model(email=f"user{n}@example.org", name=f"User {n}", password=password)
            for n in range(5000)
        )
        agents = users.bulk_create(
            users.model(email=f"agent{n}@example.org", name=f"Agent {n}", password=password, is_agent=True)
            for n in range(20)
        )
        with connection.cursor() as cursor:
            cursor.execute("SELECT setseed(0.42)")
            cursor.execute(
                TICKETS,
                {
                    "n": number,
                    "people": [user.pk for user in people],
                    "most": len(people) - 1,
                    "agents": [user.pk for user in agents],
                },
            )
            cursor.execute(EVENTS)
        with connection.cursor() as cursor:
            cursor.execute("ANALYZE")
        self.stdout.write(f"{number:,} tickets")
```

Saving a million objects with `save()` would take hours: a million trips to the database. `bulk_create` sends many rows at once, and is good for the 5,000 people. For the tickets, PostgreSQL makes them up itself. `generate_series` counts to a million, and the rest are ordinary SQL functions. Nothing has to travel at all.

The data has to be **uneven, like real data**. Nearly all tickets are closed. Few people send most of them (`random() ^ 3`). Most problems are solved in an hour, and a few take a week. If everything were spread evenly, you'd measure a help desk that doesn't exist, and pick the wrong index.

`ANALYZE` at the end tells the database to look at its new tables. Its plans depend on it.

Use a new, empty database for this, and keep the other one:

```bash
docker compose exec db createdb -U emberdesk emberdesk_full
# in .env, change the end of DATABASE_URL to /emberdesk_full, then:
uv run manage.py migrate
uv run manage.py fill
```

## Step 2: two wishes

Two things that people have asked for. Build them the simple way first.

**A search.** In `TicketList`, with `Q` in the import:

```python
    def get_queryset(self):
        tickets = super().get_queryset()
        words = self.request.GET.get("q", "").split()
        if not words:
            return tickets.unfinished()
        for word in words[:8]:
            tickets = tickets.filter(Q(title__icontains=word) | Q(description__icontains=word))
        return tickets
```

**A page with numbers**: how many tickets each month, and how long they took. `desk/numbers.py`:

```python
from django.db.models import Aggregate, Count, F, FloatField
from django.db.models.functions import Extract, TruncMonth
from django.utils import timezone

from .models import Ticket


class Median(Aggregate):
    template = "percentile_cont(0.5) WITHIN GROUP (ORDER BY %(expressions)s)"
    output_field = FloatField()


def count_everything():
    hours = Extract(F("solved") - F("created"), "epoch") / 3600
    months = (
        Ticket.objects.order_by()
        .annotate(month=TruncMonth("created"))
        .values("month")
        .annotate(arrived=Count("pk"), hours=Median(hours))
        .order_by("-month")
    )
    return {"made": timezone.now(), "months": list(months)}
```

`Median` shows how to teach the ORM a function that it doesn't know. The median is the value in the middle. For waiting times it says more than an average, which one ticket that was forgotten for a year can ruin.

:::answer The view, the address and the templates
In `desk/views.py`, with `from . import numbers, steps`:

```python
class Numbers(AgentsOnly, TemplateView):
    template_name = "desk/numbers.html"

    def get_context_data(self, **kwargs):
        return super().get_context_data(numbers=numbers.count_everything(), **kwargs)
```

In `desk/urls.py`:

```python
path("numbers/", views.Numbers.as_view(), name="numbers"),
```

`desk/templates/desk/numbers.html`:

```html
{% extends "desk/base.html" %}

{% block title %}Numbers | {{ block.super }}{% endblock %}

{% block content %}
  <h1>Numbers</h1>
  <p class="tag">Counted {{ numbers.made|timesince }} ago</p>
  <table>
    <thead><tr><th scope="col">Month</th><th scope="col">Tickets</th><th scope="col">Solved within (median)</th></tr></thead>
    <tbody>
      {% for row in numbers.months %}
        <tr>
          <th scope="row">{{ row.month|date:"M Y" }}</th>
          <td>{{ row.arrived }}</td>
          <td>{% if row.hours is not None %}{{ row.hours|floatformat:1 }} h{% endif %}</td>
        </tr>
      {% endfor %}
    </tbody>
  </table>
{% endblock %}
```

In `ticket_list.html`, above the list:

```html
<form class="search" role="search">
  <label for="q">Search all tickets</label>
  <input type="search" id="q" name="q" value="{{ request.GET.q }}">
  <button>Search</button>
</form>
```

At the end of `site.css`:

```css
.search { display: grid; grid-template-columns: 1fr auto; gap: .5rem; }
.search label { grid-column: 1 / -1; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: .5rem; border-bottom: 1px solid var(--line); }
```

And in `base.html`, next to the board, a link to `desk:numbers`.
:::

## Step 3: measure

`desk/management/commands/measure.py`:

```python
import time

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import connection
from django.test import Client

PAGES = [
    ("agent0@example.org", "/"),
    ("agent0@example.org", "/?page=90"),
    ("agent0@example.org", "/board/"),
    ("user0@example.org", "/"),
    ("agent0@example.org", "/?q=projector+E-4242"),
    ("agent0@example.org", "/?q=printer"),
    ("agent0@example.org", "/numbers/"),
]


class Command(BaseCommand):
    help = "How long do the pages take, and how much of that is the database?"

    def handle(self, **options):
        self.stdout.write(f"{'page':38} {'ms':>7} {'queries':>8} {'slowest':>8}")
        for email, path in PAGES:
            client = Client(headers={"host": "127.0.0.1"})
            client.force_login(get_user_model().objects.get(email=email))
            best = min(self.once(client, path) for _ in range(3))
            total, number, slowest, status = best
            name = f"{email.partition('@')[0]} {path}"
            note = "" if status == 200 else f"  ({status})"
            self.stdout.write(f"{name:38} {total:7.0f} {number:8} {slowest:8.0f}{note}")

    def once(self, client, path):
        times = []

        def watch(execute, *args):
            start = time.perf_counter()
            try:
                return execute(*args)
            finally:
                times.append(1000 * (time.perf_counter() - start))

        with connection.execute_wrapper(watch):
            start = time.perf_counter()
            status = client.get(path).status_code
            total = 1000 * (time.perf_counter() - start)
        return total, len(times), max(times, default=0), status
```

It opens each page three times and keeps the best one, because your computer does other things as well. `execute_wrapper` lets you stand next to every question to the database, with a watch in your hand.

```text
$ uv run manage.py measure
page                                        ms  queries  slowest
agent0 /                                    72        4       62
agent0 /?page=90                            70        4       55
agent0 /board/                             377        7      228
user0 /                                     80        4       68
agent0 /?q=projector+E-4242               1044        4      525
agent0 /?q=printer                         478        4      455
agent0 /numbers/                          1337        3     1327
```

Now you know what to work on, and you know what **not** to work on. The search takes over a second. So does the page with the numbers. The board takes nearly half a second, and it's open on every agent's screen, loading itself every 15 seconds. The lists are fine for now, but 80 ms for 25 tickets is odd.

Look at the last two columns. If there are 200 queries of 1 ms, you have the N+1 problem from D5. Here there are few, and one of them is slow. That's a job for an index.

## Step 4: ask the database how it does it

PostgreSQL tells you its plan, and what it cost, if you put `EXPLAIN ANALYZE` in front of a question. In Django it's a method:

```text
$ uv run manage.py shell -v0 -c 'from desk.models import Ticket; print(Ticket.objects.filter(title__icontains="projector", description__icontains="E-4242").explain(analyze=True))' | cut -c1-125
Sort  (cost=34589.44..34589.45 rows=1 width=170) (actual time=505.866..510.393 rows=14.00 loops=1)
  Sort Key: created DESC, id DESC
  Sort Method: quicksort  Memory: 27kB
  Buffers: shared hit=15867 read=9395
  ->  Gather  (cost=1000.00..34589.43 rows=1 width=170) (actual time=337.071..510.316 rows=14.00 loops=1)
        Workers Planned: 2
        Workers Launched: 2
        Buffers: shared hit=15861 read=9395
        ->  Parallel Seq Scan on desk_ticket  (cost=0.00..33589.33 rows=1 width=170) (actual time=140.507..501.815 rows=4.67 
              Filter: ((upper(description) ~~ '%E-4242%'::text) AND (upper((title)::text) ~~ '%PROJECTOR%'::text))
              Rows Removed by Filter: 333329
              Buffers: shared hit=15861 read=9395
Planning:
  Buffers: shared hit=125 read=21
Planning Time: 1.427 ms
Execution Time: 510.463 ms
```

Read a plan from the inside out: the line that's furthest to the right happens first. The words that matter:

| In the plan | It means |
|---|---|
| `Seq Scan` | it reads the whole table, row by row |
| `Index Scan` | it goes straight to the rows through an index |
| `Index Only Scan` | the index has all it needs, and the table isn't touched |
| `Rows Removed by Filter` | work that was thrown away |
| `Sort` | it had to put the rows in order itself |
| `rows=` (first and second) | what it expected, and what it got. Far apart? Then run `ANALYZE` |

So the search read all million tickets, in three processes at once, and threw nearly all of them away. `Seq Scan` isn't bad in itself. For a small table, or if you need most of the rows, it's the fastest way. It's bad when nearly everything is thrown away.

And a column of the board:

```text
$ uv run manage.py shell -v0 -c 'from desk.models import Ticket; print(Ticket.objects.filter(status="open").order_by("created", "id")[:20].explain(analyze=True))' | cut -c1-125
Limit  (cost=0.42..621.14 rows=20 width=170) (actual time=0.788..20.867 rows=20.00 loops=1)
  Buffers: shared hit=1002 read=1790
  ->  Index Scan Backward using ticket_newest on desk_ticket  (cost=0.42..103442.62 rows=3333 width=170) (actual time=0.787..
        Filter: ((status)::text = 'open'::text)
        Rows Removed by Filter: 55555
        Index Searches: 1
        Buffers: shared hit=1002 read=1790
Planning:
  Buffers: shared hit=155
Planning Time: 0.846 ms
Execution Time: 20.907 ms
```

It does use an index, the one from D8 for "newest first", backwards. But it walks past tens of thousands of closed tickets to find 20 open ones.

## Step 5: indexes that fit

`desk/models.py`, the new parts of `Ticket`:

```python
search = models.GeneratedField(
    expression=SearchVector("title", "description", config="english"),
    output_field=SearchVectorField(),
    db_persist=True,
)

objects = TicketManager()

class Meta:
    ordering = ["-created", "-id"]
    indexes = [
        models.Index(fields=["-created", "-id"], name="ticket_newest"),
        models.Index(
            fields=["status", "created", "id"],
            condition=~Q(status=Status.CLOSED),
            name="ticket_unfinished",
        ),
        models.Index(fields=["requester", "-created", "-id"], name="ticket_of_person"),
        GinIndex(fields=["search"], name="ticket_search"),
    ]
```

**`ticket_unfinished`** is a **partial index**. It only has the tickets that aren't closed, 11,000 instead of a million. It's tiny, it fits in memory, and a closed ticket falls out of it by itself. Its columns are in the order of the question: first the status, then the order for the list. So the first 20 of a column stand next to each other.

**`ticket_of_person`** is the same idea for "my tickets, newest first".

An index isn't free. Each one is updated with every new ticket, and takes up space. Add one because a plan told you so, not because it might be useful.

## Step 6: real search

`icontains` asks whether a text appears anywhere in another. No normal index helps with that. It's also not what people want: "printers" doesn't find "printer".

PostgreSQL has a full-text search. It breaks a text into words, brings each word to its basic form, and leaves out words like "the". The result is a `tsvector`:

```text
$ docker compose exec -T db psql -U emberdesk -c "SELECT to_tsvector('english', 'The printers are making noises')"
          to_tsvector          
-------------------------------
 'make':4 'nois':5 'printer':2
(1 row)
```

The column `search` in the model holds that for the title and the description. It's a **generated field**: the database fills it in for every change, whoever makes it. You can't forget it. And `GinIndex` is like the index at the back of a book: for each word, a list of the tickets that have it.

The question goes into the queryset, where everybody can use it:

```python
    def containing(self, text):
        return self.filter(search=SearchQuery(text, config="english", search_type="websearch"))


class TicketManager(models.Manager.from_queryset(TicketQuerySet)):
    def get_queryset(self):
        return super().get_queryset().defer("search")  # only the database needs it
```

With `websearch`, people can write what they know from search engines: `"shows an error"`, `printer -slow`, `vpn or wifi`. And it never gives an error, whatever they type.

`TicketManager` leaves the new column out of every normal question. It's for the database, and would only make each ticket heavier on its way to Python.

`django.contrib.postgres` belongs in `INSTALLED_APPS` now. The view gets shorter:

```python
    def get_queryset(self):
        tickets = super().get_queryset()
        text = self.request.GET.get("q", "").replace("\x00", "").strip()[:200]
        return tickets.containing(text) if text else tickets.unfinished()
```

`\x00` is the one character that PostgreSQL can't store. Somebody will send it, usually a program that looks for holes. Without this line, it's an error page.

```bash
uv run manage.py makemigrations desk -n search_and_indexes
uv run manage.py migrate
```

That took a while, didn't it? About half a minute here. During that time, nobody could read or write a ticket. On your laptop that doesn't matter. On a real site it's half a minute of downtime, and D17 is about avoiding it.

## Step 7: don't count to a million

Why did a list with 25 tickets take 80 ms? Because of the line "Page 1 of 437". To write that, Django counts everything, each time. Does anybody need to know? Nobody reads page 300. They use the search.

```python
class FirstPages(Paginator):
    """Counts to 100 pages and no further. Nobody reads page 300, but the database would have to."""

    @cached_property
    def count(self):
        return self.object_list.order_by()[: 100 * self.per_page].count()
```

The database may stop counting when it has 2,500. Set `paginator_class = FirstPages` in `TicketList`. There's a second reason to stop at page 100: `OFFSET 50000` means "find 50,000 rows and throw them away". The further back, the slower. The API has no such limit, because its cursor from D14 starts right at the place.

On the board, the counts now start with `Ticket.objects.unfinished()`. Then the small index can answer them alone.

## Step 8: numbers that may be old

The page with the numbers has to look at everything. No index helps. But does it have to be done **now**? Nobody minds if a statistic is five minutes old. So keep the result, and that's called a **cache**.

In `config/settings.py`:

```python
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}
```

It's a table in the database. There are faster places, such as Redis, but this one is shared by all server processes, needs nothing new, and one small question is quick enough. `manage.py createcachetable` makes the table, once.

The usual recipe is `cache.get_or_set(key, function, 300)`. It has a flaw. Every five minutes the result is gone, and the next visitor waits. If ten come at once, all ten wait, and the database does the same heavy work ten times, exactly when it's busy. That's a **stampede**.

`desk/numbers.py`, complete:

```python
from datetime import timedelta

from django.core.cache import cache
from django.db.models import Aggregate, Count, F, FloatField
from django.db.models.functions import Extract, TruncMonth
from django.tasks import task
from django.utils import timezone

from .models import Ticket

KEY = "numbers:1"  # one higher whenever the content gets a new form
FRESH = timedelta(minutes=5)


class Median(Aggregate):
    template = "percentile_cont(0.5) WITHIN GROUP (ORDER BY %(expressions)s)"
    output_field = FloatField()


def count_everything():
    hours = Extract(F("solved") - F("created"), "epoch") / 3600
    months = (
        Ticket.objects.order_by()
        .annotate(month=TruncMonth("created"))
        .values("month")
        .annotate(arrived=Count("pk"), hours=Median(hours))
        .order_by("-month")
    )
    return {"made": timezone.now(), "months": list(months)}


@task
def refresh():
    cache.set(KEY, count_everything(), timeout=24 * 3600)


def numbers():
    """Always quick: old numbers now, and new ones for the next visitor."""
    kept = cache.get(KEY)
    if kept is None:
        refresh.call()
        return cache.get(KEY)
    if kept["made"] < timezone.now() - FRESH and cache.add(f"{KEY}:busy", True, timeout=60):
        refresh.enqueue()
    return kept
```

Read `numbers` again. The result stays in the cache for a day. After five minutes it counts as old, and what happens then? The visitor gets the old numbers at once, and a job from D12 makes new ones. `cache.add` only works if the key isn't there yet, so of ten visitors, one starts the job. **Nobody ever waits**, except the very first one.

### The harder half

Putting something in a cache is easy. Knowing when it's wrong is hard. Three questions, before you cache anything:

1. **How wrong may it be?** Numbers: five minutes. The status of a ticket: not at all, so it isn't cached.
2. **For whom is it?** This page is the same for all agents. If you cached the ticket list under one key, Eve would get Ada's. That mistake has made the news more than once. If something depends on the person, the person belongs in the key.
3. **What if its form changes?** After an update, the new code finds an old entry with other fields. That's why there's a `1` in the key. Make it `2`, and the old one is never looked at again.

If a page is fast without a cache, don't add one. An index is never out of date.

## Step 9: measure again

```text
$ uv run manage.py measure
page                                        ms  queries  slowest
agent0 /                                    12        4        3
agent0 /?page=90                            30        4       19
agent0 /board/                              39        7        6
user0 /                                     23        4        7
agent0 /?q=projector+E-4242                 18        4        5
agent0 /?q=printer                          29        4       16
agent0 /numbers/                             6        3        1
```

Put the two tables side by side. The search is about fifty times faster, the board ten times, and the numbers more than a hundred times. Python itself now takes longer than the database, and that's where you stop.

How do you keep it that way? `desk/tests/test_speed.py`:

```python
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from desk.models import Ticket
from jobs.models import Job
from jobs.worker import work_off

from .base import People


class SearchTests(People, TestCase):
    def setUp(self):
        self.make_people()
        self.ticket("Projector shows an error", description="The message says E-4242.")
        self.ticket("Printers are slow", description="Both of them.")
        self.ticket("My letter", description="About the printer", requester=self.eve)

    def find(self, user, text):
        self.client.force_login(user)
        response = self.client.get(reverse("desk:list"), {"q": text})
        self.assertEqual(response.status_code, 200, text)
        return sorted(ticket.title for ticket in response.context["tickets"])

    def test_words_and_other_forms_of_them(self):
        self.assertEqual(self.find(self.grace, "printer"), ["My letter", "Printers are slow"])
        self.assertEqual(self.find(self.grace, "error E-4242"), ["Projector shows an error"])
        self.assertEqual(self.find(self.grace, "printer -slow"), ["My letter"])
        self.assertEqual(self.find(self.grace, '"shows an error"'), ["Projector shows an error"])

    def test_nobody_finds_what_isnt_theirs(self):
        self.assertEqual(self.find(self.eve, "printer"), ["My letter"])

    def test_odd_input_is_no_error(self):
        for text in ('"', "& | !", "((", "\x00", "x" * 5000, "' OR 1=1 --"):
            self.find(self.grace, text)

    def test_closed_tickets_are_found_too(self):
        Ticket.objects.filter(title="Printers are slow").update(
            status="closed", assignee=self.grace, solved=timezone.now()
        )
        self.assertIn("Printers are slow", self.find(self.grace, "printers"))


class IndexTests(TestCase):
    """With no other way allowed, does the database find a way through the index?"""

    def test_each_page_has_its_index(self):
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL enable_seqscan = off")
        for tickets, index in (
            (
                Ticket.objects.unfinished().filter(status="open").order_by("created", "id")[:20],
                "ticket_unfinished",
            ),
            (Ticket.objects.filter(requester=1)[:25], "ticket_of_person"),
            (Ticket.objects.containing("printer"), "ticket_search"),
        ):
            with self.subTest(index):
                self.assertIn(index, tickets.explain())

    def test_the_search_column_stays_in_the_database(self):
        self.assertNotIn('"search"', str(Ticket.objects.all().query))


class NumbersTests(People, TestCase):
    def setUp(self):
        cache.clear()
        self.make_people()
        self.ticket()
        self.client.force_login(self.grace)

    def arrived(self):
        page = self.client.get(reverse("desk:numbers"))
        return page.context["numbers"]["months"][0]["arrived"]

    def test_old_numbers_now_and_new_ones_next_time(self):
        self.assertEqual(self.arrived(), 1)
        self.ticket()
        self.assertEqual((self.arrived(), Job.objects.count()), (1, 0))
        later = timezone.now() + timedelta(minutes=6)
        with mock.patch("desk.numbers.timezone.now", return_value=later):
            self.assertEqual([self.arrived() for _ in range(3)], [1, 1, 1])
            self.assertEqual(work_off(), 1)  # three visitors, one job
        self.assertEqual(self.arrived(), 2)

    def test_only_for_agents(self):
        self.client.force_login(self.ada)
        self.assertEqual(self.client.get(reverse("desk:numbers")).status_code, 403)
```

Tests that measure **time** fail whenever the computer is busy, so nobody believes them. These test the reason instead. In a small test table, the database would never use an index, because reading ten rows is quicker. With `enable_seqscan = off`, it takes one if there's a way. If somebody changes the question so that the index doesn't fit any more, the test says so.

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 82 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
..................................................................................
----------------------------------------------------------------------
Ran 82 tests in 9.508s

OK
Destroying test database for alias 'default'...
```

## How it works

A normal index is a sorted list with a tree on top, so any place in it can be found in a few steps. For a million rows it's about three. That explains nearly everything about indexes:

- It helps with `=`, `<`, `>` and with sorting, because the list is sorted.
- An index on `(status, created)` helps with "open, by date" and with "open". It doesn't help with "by date" alone, just as a phone book doesn't help you find everyone called Ada.
- It doesn't help with "contains", because what you're looking for could be in the middle of any entry.
- If a question needs a large part of the table, the database leaves the index aside. Jumping back and forth would be slower than reading straight through.

## Practice

**1.** Use `explain()` on `Ticket.objects.filter(assignee=…)[:25]` for one agent. Which index does it use? Would you add one for "tickets of this agent, newest first"?

:::answer
Django makes an index for each foreign key, so there's one for `assignee_id`. Each agent has 50,000 tickets, and the database either finds them all and sorts them, or walks through `ticket_newest` and takes the first 25 that fit. With 20 agents, every twentieth ticket fits, so the second way is very quick. No new index. Try it with an agent who left two years ago, though: then it has to walk a long way.
:::

**2.** The search only looks at the title and the description. What about the replies?

:::answer
A generated field can only use columns of its own row. Give `Reply` a `search` field of its own, and ask for `Ticket.objects.filter(Q(search=q) | Q(replies__in=Reply.objects.visible_to(user).filter(search=q))).distinct()`. The `visible_to` matters: otherwise a customer could find out what's in an internal note, by searching for words and seeing whether the ticket comes up.
:::

**3.** You cache the numbers for each agent, and each has 200 KB. There are 5,000 agents. What do you think of that?

:::answer
That's a gigabyte of results that hardly anybody looks at a second time. A cache is worth it when the same thing is asked for **often**. Things that are made for one person, and seen once, are cheaper to work out again.
:::

> [!PROJECT]
> **See it before the customers do.** You can't run `measure` on the real site all day. Write a middleware that watches every request. If one takes longer than 500 ms, or asks more than 30 questions, it writes a line to the log: which page, how long, how many questions, and the slowest one. The log mustn't contain anything from the tickets. And for the team, send the header `Server-Timing`. The browser's developer tools show it next to each request.

:::hint
`execute_wrapper` works in a middleware, too. Write down `request.resolver_match.route`, which is `tickets/<int:pk>/`, and not the path. Then all tickets are the same page, and you can count them. In the wrapper, `sql` has `%s` where the values go, so the values stay out of the log.
:::

:::solution Project solution
`desk/watch.py`:

```python
import logging
import time

from django.db import connection

log = logging.getLogger("emberdesk.slow")
MOST_MS, MOST_QUERIES = 500, 30


class WatchMiddleware:
    """Writes down each request that was slow or asked the database too often."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        queries = []

        def watch(execute, sql, params, many, context):
            start = time.perf_counter()
            try:
                return execute(sql, params, many, context)
            finally:
                queries.append((1000 * (time.perf_counter() - start), sql))

        start = time.perf_counter()
        with connection.execute_wrapper(watch):
            response = self.get_response(request)
        total, database = 1000 * (time.perf_counter() - start), sum(ms for ms, _ in queries)
        if total > MOST_MS or len(queries) > MOST_QUERIES:
            place = request.resolver_match.route if request.resolver_match else "(no page)"
            ms, sql = max(queries, default=(0, "-"))
            log.warning(
                "%s /%s: %.0f ms, %s queries with %.0f ms, the slowest %.0f ms: %.300s",
                request.method, place, total, len(queries), database, ms, sql,
            )  # fmt: skip
        if getattr(getattr(request, "user", None), "is_staff", False):
            response["Server-Timing"] = (
                f'db;dur={database:.0f};desc="{len(queries)} queries", all;dur={total:.0f}'
            )
        return response
```

It goes at the very top of `MIDDLEWARE`, so that it sees everything:

```python
MIDDLEWARE = [
    "desk.watch.WatchMiddleware",
```

`desk/tests/test_watch.py`:

```python
from unittest import mock

from django.test import TestCase
from django.urls import reverse

from desk import watch

from .base import People


class WatchTests(People, TestCase):
    def setUp(self):
        self.make_people()
        self.printer = self.ticket("Secret title")

    def test_a_slow_page_is_written_down(self):
        self.client.force_login(self.ada)
        with self.assertNoLogs("emberdesk.slow"):
            self.client.get(self.printer.get_absolute_url())
        with mock.patch.object(watch, "MOST_QUERIES", 2), self.assertLogs("emberdesk.slow") as log:
            self.client.get(self.printer.get_absolute_url())
        self.assertIn("GET /tickets/<int:pk>/", log.output[0])
        self.assertNotIn("Secret title", log.output[0])

    def test_only_the_team_sees_the_times(self):
        for staff in (False, True):
            self.grace.is_staff = staff
            self.grace.save()
            self.client.force_login(self.grace)
            self.assertEqual("Server-Timing" in self.client.get(reverse("desk:board")), staff)
```

Why does only the team see the header? The time a page takes can give something away, as with the forgotten password in D12.
:::

## Quick reference

| Task | How |
|---|---|
| See the plan | `print(queryset.explain(analyze=True))` |
| See the SQL | `print(queryset.query)` |
| Many rows at once | `bulk_create(objects, batch_size=1000)` |
| An index for a question | `models.Index(fields=["status", "created"], name="…")` |
| Only for some rows | `condition=~Q(status="closed")` |
| Search | `SearchVectorField` as a `GeneratedField`, with a `GinIndex` |
| Leave a column at home | `.defer("search")`, or `.only("id", "title")` |
| Many rows, little memory | `for ticket in tickets.iterator(chunk_size=2000):` |
| Keep something | `cache.set(key, value, timeout=300)`, `cache.get(key)` |
| Only the first one | `cache.add(key, value, timeout)` is true once |
| Fresh statistics after loading a lot | `ANALYZE` |

## Self-check

**Q1.** A query takes 3 seconds on the server and 2 ms on your machine. What do you do first?

:::answer
Look at the plan on the server, or on a copy with as much data. Your small table gets a different plan, so whatever you find on your own machine is about another question.
:::

**Q2.** Why not simply add an index for each column?

:::answer
Every new row has to go into every index, so writing gets slower. They take up memory that the useful ones need. And ten indexes on one column each don't help much with "open tickets by date". One index with both does.
:::

**Q3.** What's the difference between "gone after five minutes" and "old after five minutes"?

:::answer
If it's gone, somebody has to wait until it's been made again, and perhaps many do it at once. If it's only old, everyone still gets something at once, and one job makes it new. The price is that somebody sees numbers that are a bit older than five minutes.
:::

> [!CHECK]
> You're done with D15 when `measure` shows no page above 100 ms with a million tickets, and all tests pass. The board still asks every 15 seconds whether there's anything new. Let's turn that around: [D16, live updates](/tracks/django/d16-live-updates).
