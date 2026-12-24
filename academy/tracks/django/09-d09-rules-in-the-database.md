---
title: "D9: Rules the database keeps"
group: "Part 2: Emberdesk, built to last"
summary: "Tickets that can't be in an impossible state: constraints, a table of allowed steps, and two people who press the same button at the same moment."
decks: [python, sql]
---
## What you'll build

Tickets that move: new, being worked on, waiting, solved, closed. Agents take them, one agent for each ticket, even when two press the button in the same millisecond. Every step goes into a history that nobody can rewrite, not even you.

## What you'll learn

- Constraints: rules inside the table
- A state machine, written as a small table that you can read
- Transactions: all of it, or nothing
- A race between two people: seeing it happen, then ending it with a row lock
- A queue where everybody gets a different ticket
- An audit trail that the database protects

## Why in the database?

A rule in a view holds for that view. Then there's the admin, a script, the API from D14, and a colleague with an SQL prompt at eleven at night. Sooner or later one of them saves a ticket that's "solved" and has nobody who solved it. Nothing crashes. Months later a report is wrong, and nobody knows why.

A rule in the table holds for everyone. The bad row never gets in, and whoever tried gets an error at the moment it happens.

## Step 1: who's an agent?

In `accounts/models.py`, below `name`:

```python
is_agent = models.BooleanField("agent", default=False, help_text="Works on other people's tickets.")
```

Add `"is_agent"` to the admin in two places: the "Rights" fieldset and `list_display`.

Why not use `is_staff`? Because that opens the admin. Someone who answers tickets doesn't need it, and rights that people don't need are rights that somebody can steal.

## Step 2: a ticket with rules

`desk/models.py`:

```python
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse


class Status(models.TextChoices):
    NEW = "new", "New"
    OPEN = "open", "Being worked on"
    WAITING = "waiting", "Waiting for an answer"
    SOLVED = "solved", "Solved"
    CLOSED = "closed", "Closed"


FINISHED = [Status.SOLVED, Status.CLOSED]


class TicketQuerySet(models.QuerySet):
    def visible_to(self, user):
        return self if user.is_agent else self.filter(requester=user)

    def unfinished(self):
        return self.exclude(status=Status.CLOSED)


class Ticket(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField(max_length=10_000)
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tickets")
    status = models.CharField(max_length=10, choices=Status, default=Status.NEW, editable=False)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned",
        null=True,
        blank=True,
        editable=False,
    )
    solved = models.DateTimeField(null=True, blank=True, editable=False)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    objects = TicketQuerySet.as_manager()

    class Meta:
        ordering = ["-created", "-id"]
        indexes = [models.Index(fields=["-created", "-id"], name="ticket_newest")]
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=Status.values),
                name="ticket_status_is_known",
            ),
            models.CheckConstraint(
                condition=Q(status=Status.NEW, assignee=None) | (~Q(status=Status.NEW) & ~Q(assignee=None)),
                name="ticket_new_means_nobody_has_it",
            ),
            models.CheckConstraint(
                condition=(Q(status__in=FINISHED) & ~Q(solved=None))
                | (~Q(status__in=FINISHED) & Q(solved=None)),
                name="ticket_solved_has_a_date",
            ),
        ]

    def __str__(self):
        return f"#{self.pk} {self.title}"

    def get_absolute_url(self):
        return reverse("desk:detail", args=[self.pk])


class Event(models.Model):
    """One step in the life of a ticket. Rows are added and never changed: the database sees to it."""

    ticket = models.ForeignKey(Ticket, on_delete=models.PROTECT, related_name="events")
    who = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    before = models.CharField(max_length=10, choices=Status, blank=True)
    after = models.CharField(max_length=10, choices=Status)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.before or 'nothing'} → {self.after}"
```

Read the three constraints as sentences:

1. The status is one of the five. `choices` alone doesn't do that. You saw in D2 that `save()` doesn't check them.
2. A new ticket has nobody, and every other ticket has somebody.
3. A finished ticket has a date when it was solved, and an unfinished one doesn't.

`|` is "or", `&` is "and", `~` is "not". When you write one, say what must be **true** for a good row.

`editable=False` keeps the three fields out of every form, also out of ones that somebody writes later.

`visible_to` is the idea from D6: one place that knows who may see what.

```bash
uv run manage.py makemigrations accounts -n agents
uv run manage.py makemigrations desk -n status_and_history
uv run manage.py migrate
```

Always give a migration a name. `0002_status_and_history` tells you something a year from now, and `0002_ticket_assignee_ticket_solved_and_more` doesn't.

> [!PITFALL]
> On a table with rows, adding a constraint checks all of them. If one breaks the rule, the migration fails, and that's good news: you've just found a wrong row. Clean up first, then add the rule. (On a very large table the check also blocks other people. D17 shows the way around that.)

## Step 3: steps, not changes

You could let agents pick any status from a list. Then a closed ticket goes back to "new", and "waiting" jumps to "closed". A real process has steps, and only some follow from others:

```text
          take it            solved            close it
   new ───────────▶ open ───────────▶ solved ───────────▶ closed
    ▲                │ ▲ ▲               │
    └── give back ───┘ │ └── not solved ─┘
                       ▼
                    waiting ── solved ──▶ (solved)
```

That's called a **state machine**, and in code it's just a dictionary. `desk/steps.py`:

```python
"""The only place that changes the status of a ticket."""

from django.db import transaction
from django.utils import timezone

from .models import Event, Status, Ticket

MOVES = {
    Status.NEW: [Status.OPEN],
    Status.OPEN: [Status.WAITING, Status.SOLVED, Status.NEW],
    Status.WAITING: [Status.OPEN, Status.SOLVED],
    Status.SOLVED: [Status.CLOSED, Status.OPEN],
    Status.CLOSED: [],
}
LABELS = {
    (Status.NEW, Status.OPEN): "Take it",
    (Status.OPEN, Status.WAITING): "Wait for an answer",
    (Status.OPEN, Status.SOLVED): "Solved",
    (Status.OPEN, Status.NEW): "Give it back",
    (Status.WAITING, Status.OPEN): "Carry on",
    (Status.WAITING, Status.SOLVED): "Solved",
    (Status.SOLVED, Status.CLOSED): "Close it",
    (Status.SOLVED, Status.OPEN): "It isn't solved",
}


class StepRefused(Exception):
    """The message is for the person who pressed the button."""


def steps_for(user, ticket):
    """The steps this person can take now: [(status, label), ...]."""
    own = ticket.requester_id == user.pk and ticket.status == Status.SOLVED
    if not (user.is_agent or own):
        return []
    return [(to, LABELS[ticket.status, to]) for to in MOVES[ticket.status]]


@transaction.atomic
def send(ticket):
    """Save a new ticket, with the first line of its history."""
    ticket.save()
    Event.objects.create(ticket=ticket, who=ticket.requester, after=Status.NEW)
    return ticket


@transaction.atomic
def move(pk, to, *, by, seen=None):
    """Take one step. `seen` is the status that was on the page when the button was pressed."""
    ticket = Ticket.objects.select_for_update().get(pk=pk)
    if seen and ticket.status != seen:
        raise StepRefused(f"Somebody was quicker: this ticket is {ticket.get_status_display().lower()} now.")
    if to not in dict(steps_for(by, ticket)):
        raise StepRefused("That step isn't possible from here.")
    return _step(ticket, to, by)


@transaction.atomic
def take_next(by):
    """The oldest ticket that nobody has. Tickets that somebody is taking right now are skipped."""
    waiting = Ticket.objects.select_for_update(skip_locked=True).filter(status=Status.NEW)
    ticket = waiting.order_by("created", "id").first()
    return ticket and _step(ticket, Status.OPEN, by)


def _step(ticket, to, by):
    """Only call this while the row is locked."""
    before, ticket.status = ticket.status, to
    if to == Status.NEW:
        ticket.assignee = None
    elif before == Status.NEW:
        ticket.assignee = by
    if to == Status.SOLVED:
        ticket.solved = timezone.now()
    elif to != Status.CLOSED:
        ticket.solved = None
    ticket.save(update_fields=["status", "assignee", "solved", "updated"])
    Event.objects.create(ticket=ticket, who=by, before=before, after=to)
    return ticket
```

`MOVES` is the picture above. If somebody asks "can a closed ticket be opened again?", you look at one line. Everything that changes a status goes through this file, so there's one place to get it right.

Three things in `move` need an explanation: `atomic`, `select_for_update` and `seen`.

### All or nothing

`_step` writes to two tables: the ticket and its history. What if the second one fails, because the power goes out just then? `@transaction.atomic` makes both into one step. Either both are saved, or neither is. There's no ticket whose history is missing a line.

### Two people, one button

Here's how most people write "take the ticket" the first time:

```python
def look_then_save(pk, by):
    ticket = Ticket.objects.get(pk=pk)
    if ticket.status != Status.NEW:
        raise steps.StepRefused
    ticket.status, ticket.assignee = Status.OPEN, by
    ticket.save()
```

Look, then change. It's right, it passes its test, and it's wrong. Between the look and the change there's a gap, and somebody else can be in it:

| | Grace | Linus |
|---|---|---|
| 1 | reads: status is `new` | |
| 2 | | reads: status is `new` |
| 3 | saves: taken by Grace | |
| 4 | | saves: taken by Linus |

Both see "it's yours". Both call the customer. Grace's name is gone, and there's no error anywhere.

It sounds rare. Measure it. `race.py`, next to `manage.py`, starts two threads that press at the same moment, fifty times:

```python
"""Two agents press "Take it" at the same moment, fifty times. Run it against your own database."""

import os
import sys
import threading
from collections import Counter

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.db import connection  # noqa: E402

from desk import steps  # noqa: E402
from desk.models import Status, Ticket  # noqa: E402

ROUNDS = 50


def look_then_save(pk, by):
    ticket = Ticket.objects.get(pk=pk)
    if ticket.status != Status.NEW:
        raise steps.StepRefused
    ticket.status, ticket.assignee = Status.OPEN, by
    ticket.save()


def with_a_lock(pk, by):
    steps.move(pk, Status.OPEN, by=by, seen=Status.NEW)


def play(take, agents):
    result = Counter()
    for number in range(ROUNDS):
        pk = steps.send(Ticket(title=f"Race {number}", description="-", requester=agents[0])).pk
        start, happy = threading.Barrier(len(agents)), []

        def press(agent, pk=pk, start=start, happy=happy):
            try:
                start.wait()
                take(pk, agent)
                happy.append(agent)
            except steps.StepRefused:
                pass
            finally:
                connection.close()

        threads = [threading.Thread(target=press, args=[agent]) for agent in agents]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        result[len(happy)] += 1
    return result


if __name__ == "__main__":
    users = get_user_model().objects
    agents = [
        users.get_or_create(email=f"{name.lower()}@race.example", defaults={"name": name, "is_agent": True})[
            0
        ]
        for name in ("Grace", "Linus")
    ]
    for take in (look_then_save, with_a_lock):
        result = play(take, agents)
        print(f"{take.__name__:15} one winner: {result[1]:2}   both think they have it: {result[2]:2}")
    sys.exit(0 if result[2] == 0 else 1)
```

```text
$ uv run python race.py
look_then_save  one winner: 10   both think they have it: 40
with_a_lock     one winner: 50   both think they have it:  0
```

Not rare at all, when two people press together. With real people it happens now and then, on a busy Monday, and never when you're looking.

**`select_for_update()`** ends it. It reads the row and locks it until the transaction is over. The second one who asks for the same row waits, for a few milliseconds. When it's their turn, they read the row **as it is now**, taken by Grace, and get a clear "no".

> [!NOTE]
> The lock only stops others who also ask for it, or who want to change the row. Someone who just reads the page isn't held up. That's what you want.

### Was that the page you were looking at?

One gap is left, and it's much longer: the time between loading a page and pressing the button. Linus opens a new ticket and goes to get coffee. Grace takes it, asks the customer something, and it's now "waiting". Linus presses "Take it" on his old page. From "waiting" to "open" is an allowed step, so it would go through, and he'd carry on with Grace's ticket without knowing.

So the page sends along the status that it showed, as `seen`. If the ticket is somewhere else by now, the step is refused. This is called **optimistic locking**: nobody is held up, but nobody changes something they haven't seen.

### The next one, please

`take_next` gives an agent the oldest ticket that nobody has. With a plain lock, ten agents would all wait for the same oldest row. `skip_locked=True` says: if somebody has their hand on it, go on to the next one. Ten agents get ten tickets, and nobody waits. That one word turns a table into a work queue, and D12 uses the same trick for background jobs.

## Step 4: a history nobody can rewrite

`Event` has a line for each step. A history is only worth something if you can trust it. Python can promise not to change it, but Python isn't the only way in. So let PostgreSQL refuse:

```bash
uv run manage.py makemigrations desk --empty -n history_is_final
```

```python
from django.db import migrations

FINAL = """
CREATE FUNCTION desk_event_is_final() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'the history of a ticket cannot be changed'
        USING ERRCODE = 'integrity_constraint_violation';
END
$$;
CREATE TRIGGER desk_event_is_final BEFORE UPDATE OR DELETE ON desk_event
    FOR EACH ROW EXECUTE FUNCTION desk_event_is_final();
"""
NOT_FINAL = """
DROP TRIGGER desk_event_is_final ON desk_event;
DROP FUNCTION desk_event_is_final();
"""


class Migration(migrations.Migration):
    dependencies = [("desk", "0002_status_and_history")]
    operations = [migrations.RunSQL(FINAL, NOT_FINAL)]
```

A **trigger** is code that the database runs by itself when something happens to a table. This one runs before a change or a delete, and says no. `RunSQL` gets two texts: how to do it, and how to take it back.

```python
>>> from django.contrib.auth import get_user_model
>>> from desk import steps
>>> from desk.models import Event, Status, Ticket
>>> make = get_user_model().objects.create_user
>>> ada = make("ada@example.org", name="Ada")
>>> grace = make("grace@example.org", name="Grace", is_agent=True)
>>> ticket = steps.send(Ticket(title="Printer on fire", description="Really.", requester=ada))
>>> steps.move(ticket.pk, "open", by=grace)
<Ticket: #101 Printer on fire>
>>> steps.move(ticket.pk, "closed", by=grace)
Traceback (most recent call last):
  ...
desk.steps.StepRefused: That step isn't possible from here.
>>> [str(event) for event in ticket.events.all()]
['nothing → new', 'new → open']
>>> ticket.events.all().delete()
Traceback (most recent call last):
  ...
django.db.utils.IntegrityError: the history of a ticket cannot be changed
>>> Ticket.objects.filter(pk=ticket.pk).update(status="solved")
Traceback (most recent call last):
  ...
django.db.utils.IntegrityError: new row for relation "desk_ticket" violates check constraint "ticket_solved_has_a_date"
```

The last two went around `steps.py`, and the table stopped both.

> [!WARNING]
> Know where this ends. The trigger stops mistakes and most attackers. It doesn't stop someone with full rights on the database, because they can remove it first. If you have to prove a history to a court, send a copy somewhere that the same person can't reach.

## Step 5: pages

In `desk/forms.py`, add `Status` to the import, and:

```python
class StepForm(forms.Form):
    """Which step, and which status the page showed when the button was pressed."""

    to = forms.ChoiceField(choices=Status.choices)
    seen = forms.ChoiceField(choices=Status.choices)
```

`desk/views.py` is now:

```python
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from . import steps
from .forms import StepForm, TicketForm
from .models import Ticket


def agents_only(view):
    @wraps(view)
    def check(request, *args, **kwargs):
        if not request.user.is_agent:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return check


@login_not_required
@never_cache
@require_safe
def health(request):
    """For the machine that watches the site: 200 when it can work, 503 when it can't."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"database": "down"}, status=503)
    return JsonResponse({"database": "ok"})


@require_safe
def ticket_list(request):
    tickets = Ticket.objects.visible_to(request.user).unfinished().select_related("requester", "assignee")
    return render(request, "desk/ticket_list.html", {"tickets": tickets[:50]})


@require_safe
def ticket_detail(request, pk):
    tickets = Ticket.objects.visible_to(request.user).select_related("requester", "assignee")
    ticket = get_object_or_404(tickets, pk=pk)
    context = {
        "ticket": ticket,
        "steps": steps.steps_for(request.user, ticket),
        "events": ticket.events.select_related("who"),
    }
    return render(request, "desk/ticket_detail.html", context)


@require_POST
def ticket_step(request, pk):
    ticket = get_object_or_404(Ticket.objects.visible_to(request.user), pk=pk)
    form = StepForm(request.POST)
    if not form.is_valid():
        messages.error(request, "That isn't a step.")
        return redirect(ticket)
    try:
        ticket = steps.move(pk, form.cleaned_data["to"], by=request.user, seen=form.cleaned_data["seen"])
    except steps.StepRefused as reason:
        messages.error(request, str(reason))
    else:
        messages.success(request, f"{ticket} is now {ticket.get_status_display().lower()}.")
    return redirect(ticket)


@require_POST
@agents_only
def ticket_next(request):
    ticket = steps.take_next(request.user)
    if ticket is None:
        messages.info(request, "Nothing is waiting. Well done.")
        return redirect("desk:list")
    return redirect(ticket)


@require_http_methods(["GET", "POST"])
def ticket_new(request):
    form = TicketForm(request.POST or None, instance=Ticket(requester=request.user))
    if form.is_valid():
        ticket = steps.send(form.instance)
        messages.success(request, f"We have your ticket. Its number is {ticket.pk}.")
        return redirect(ticket)
    return render(request, "desk/ticket_form.html", {"form": form})
```

`agents_only` is your own decorator. `@wraps` keeps the name of the view, so that error messages still make sense. In `ticket_new`, `steps.send(form.instance)` takes the place of `form.save()`.

Two new lines in `desk/urls.py`:

```python
path("tickets/<int:pk>/step/", views.ticket_step, name="step"),
path("tickets/next/", views.ticket_next, name="next"),
```

Both only accept POST. A link that takes a ticket would be followed by anything that loads pages ahead of time.

`desk/templates/desk/ticket_detail.html`:

```html
{% extends "desk/base.html" %}

{% block title %}{{ ticket }} | {{ block.super }}{% endblock %}

{% block content %}
  <h1>{{ ticket }}</h1>
  <p class="tag">
    <span class="status">{{ ticket.get_status_display }}</span>
    from {{ ticket.requester }}{% if ticket.assignee %}, with {{ ticket.assignee }}{% endif %}
  </p>
  {{ ticket.description|linebreaks }}

  {% if steps %}
    <form class="steps" method="post" action="{% url 'desk:step' ticket.pk %}">
      {% csrf_token %}
      <input type="hidden" name="seen" value="{{ ticket.status }}">
      {% for to, label in steps %}<button name="to" value="{{ to }}">{{ label }}</button>{% endfor %}
    </form>
  {% endif %}

  <h2>History</h2>
  <ol class="history">
    {% for event in events %}
      <li>
        <time datetime="{{ event.created|date:'c' }}">{{ event.created|date:"j M, H:i" }}</time>
        {{ event.who }}: {{ event.get_after_display }}
      </li>
    {% endfor %}
  </ol>
{% endblock %}
```

Each allowed step is a button with the name `to`. The one you press decides which value is sent. The page can only show steps that `steps_for` allows, and the server checks again, because a form can be changed by hand.

:::answer The list, the styles and the admin
`desk/templates/desk/ticket_list.html`:

```html
{% extends "desk/base.html" %}

{% block content %}
  <h1>{% if user.is_agent %}Tickets{% else %}Your tickets{% endif %}</h1>
  {% if user.is_agent %}
    <form method="post" action="{% url 'desk:next' %}">
      {% csrf_token %}
      <button>Give me the next one</button>
    </form>
  {% endif %}
  <ul class="cards">
    {% for ticket in tickets %}
      <li class="card">
        <h2><a href="{{ ticket.get_absolute_url }}">{{ ticket }}</a></h2>
        <p class="tag">
          <span class="status">{{ ticket.get_status_display }}</span>
          {{ ticket.created|timesince }} ago{% if ticket.assignee %}, with {{ ticket.assignee }}{% endif %}
        </p>
      </li>
    {% empty %}
      <li>No tickets. Is everything working?</li>
    {% endfor %}
  </ul>
{% endblock %}
```

At the end of `site.css`:

```css
.status { border: 1px solid var(--cyan); border-radius: 1rem; padding: 0 .6rem; }
.steps { display: flex; flex-wrap: wrap; gap: .5rem; }
.history { padding-left: 1.25rem; }
```

`desk/admin.py`. It can look at everything and change nothing, because a change here would go around the steps:

```python
from django.contrib import admin

from .models import Event, Ticket


class ReadOnly:
    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class EventInline(ReadOnly, admin.TabularInline):
    model = Event
    fields = ["created", "who", "before", "after"]


@admin.register(Ticket)
class TicketAdmin(ReadOnly, admin.ModelAdmin):
    """For looking things up. Changes go through desk/steps.py, so that they get into the history."""

    list_display = ["__str__", "status", "requester", "assignee", "created"]
    list_filter = ["status"]
    list_select_related = ["requester", "assignee"]
    search_fields = ["title", "requester__email"]
    fields = ["title", "description", "requester", "status", "assignee", "created", "solved"]
    inlines = [EventInline]
```
:::

Make yourself an agent in the admin, send a ticket, and press "Give me the next one".

## Step 6: tests, with two real connections

Four people are enough for every test. `desk/tests/base.py`:

```python
from django.contrib.auth import get_user_model

from desk import steps
from desk.models import Ticket


class People:
    """Ada has a problem, Eve is another customer, Grace and Linus are agents."""

    def make_people(self):
        make = get_user_model().objects.create_user
        self.ada = make("ada@example.org", name="Ada")
        self.eve = make("eve@example.org", name="Eve")
        self.grace = make("grace@example.org", name="Grace", is_agent=True)
        self.linus = make("linus@example.org", name="Linus", is_agent=True)

    def ticket(self, title="Printer on fire", **fields):
        return steps.send(
            Ticket(**{"title": title, "description": "Really.", "requester": self.ada, **fields})
        )
```

`desk/tests/test_steps.py`:

```python
import threading
from unittest import mock

from django.db import DatabaseError, IntegrityError, connection, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from desk import steps
from desk.models import Event, Status

from .base import People


class RuleTests(People, TestCase):
    """What the table refuses, whoever asks."""

    def setUp(self):
        self.make_people()

    def test_impossible_tickets(self):
        now = timezone.now()
        for wrong in (
            {"status": "sleeping", "assignee": self.grace},
            {"status": Status.NEW, "assignee": self.grace},
            {"status": Status.OPEN},
            {"status": Status.SOLVED, "assignee": self.grace},
            {"status": Status.OPEN, "assignee": self.grace, "solved": now},
        ):
            with self.subTest(wrong), self.assertRaises(IntegrityError), transaction.atomic():
                self.ticket(**wrong)

    def test_the_history_cant_be_changed(self):
        events = self.ticket().events
        for change in (lambda: events.update(who=self.eve), lambda: events.all().delete()):
            with self.assertRaisesMessage(IntegrityError, "cannot be changed"), transaction.atomic():
                change()


class StepTests(People, TestCase):
    def setUp(self):
        self.make_people()

    def ticket_in(self, status):
        fields = {} if status == Status.NEW else {"assignee": self.grace}
        if status in (Status.SOLVED, Status.CLOSED):
            fields["solved"] = timezone.now()
        return self.ticket(status=status, **fields)

    def test_every_step_from_every_status(self):
        for before in Status:
            for after in Status:
                ticket = self.ticket_in(before)
                with self.subTest(before=before, after=after):
                    if after in steps.MOVES[before]:
                        self.assertEqual(steps.move(ticket.pk, after, by=self.grace).status, after)
                    else:
                        with self.assertRaises(steps.StepRefused):
                            steps.move(ticket.pk, after, by=self.grace)

    def test_every_step_has_a_label(self):
        self.assertEqual(set(steps.LABELS), {(a, b) for a, targets in steps.MOVES.items() for b in targets})

    def test_the_person_who_asked_can_only_judge_the_solution(self):
        for status in Status:
            expected = len(steps.MOVES[status]) if status == Status.SOLVED else 0
            with self.subTest(status):
                self.assertEqual(len(steps.steps_for(self.ada, self.ticket_in(status))), expected)

    def test_the_history_tells_the_whole_story(self):
        ticket = self.ticket()
        for to in (Status.OPEN, Status.SOLVED, Status.CLOSED):
            steps.move(ticket.pk, to, by=self.grace)
        story = [(event.who, event.after) for event in ticket.events.all()]
        self.assertEqual(
            story, [(self.ada, "new"), (self.grace, "open"), (self.grace, "solved"), (self.grace, "closed")]
        )

    def test_no_change_without_history(self):
        ticket = self.ticket()
        with (
            mock.patch.object(Event.objects, "create", side_effect=DatabaseError),
            self.assertRaises(DatabaseError),
        ):
            steps.move(ticket.pk, Status.OPEN, by=self.grace)
        ticket.refresh_from_db()
        self.assertEqual((ticket.status, ticket.assignee), (Status.NEW, None))

    def test_an_old_page_is_refused(self):
        ticket = self.ticket()
        steps.move(ticket.pk, Status.OPEN, by=self.grace)
        steps.move(ticket.pk, Status.WAITING, by=self.grace)
        with self.assertRaisesMessage(steps.StepRefused, "quicker"):
            steps.move(ticket.pk, Status.OPEN, by=self.linus, seen=Status.NEW)


class RaceTests(People, TransactionTestCase):
    """Two real connections. TestCase can't do this: it runs everything in one transaction."""

    def setUp(self):
        self.make_people()

    def together(self, *jobs):
        start, results = threading.Barrier(len(jobs), timeout=10), [None] * len(jobs)

        def run(number, job):
            try:
                start.wait()
                results[number] = job()
            except steps.StepRefused as reason:
                results[number] = reason
            finally:
                connection.close()

        threads = [threading.Thread(target=run, args=pair) for pair in enumerate(jobs)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        return results

    def test_one_ticket_two_agents(self):
        for _ in range(10):
            pk = self.ticket().pk
            results = self.together(
                lambda pk=pk: steps.move(pk, Status.OPEN, by=self.grace, seen=Status.NEW),
                lambda pk=pk: steps.move(pk, Status.OPEN, by=self.linus, seen=Status.NEW),
            )
            self.assertEqual(sorted(type(result).__name__ for result in results), ["StepRefused", "Ticket"])
            self.assertEqual(Event.objects.filter(ticket=pk, after=Status.OPEN).count(), 1)

    def test_the_next_ticket_goes_to_one_person(self):
        first, second = self.ticket(), self.ticket()
        results = self.together(lambda: steps.take_next(self.grace), lambda: steps.take_next(self.linus))
        self.assertEqual({ticket.pk for ticket in results}, {first.pk, second.pk})
        self.assertIsNone(steps.take_next(self.grace))
```

**`test_every_step_from_every_status`** tries all 25 pairs, not three that came to mind. When you add a sixth status, it tries 36 by itself.

**`RaceTests`** is a `TransactionTestCase`. The normal `TestCase` wraps every test in one transaction, and a second connection can't see what's in there. This class really saves, and empties the tables afterwards. It's slower, so use it only where you need it.

**`test_no_change_without_history`** makes the second write fail on purpose. Take `@transaction.atomic` off `move`, and this test shows a ticket that was taken without a trace.

:::answer The tests for the pages
`desk/tests/test_tickets.py`:

```python
from unittest import mock

from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse

from desk.models import Status, Ticket

from .base import People


class TicketTests(People, TestCase):
    def setUp(self):
        self.make_people()
        self.printer = self.ticket()

    def test_a_ticket_belongs_to_the_person_who_sent_it(self):
        self.client.force_login(self.eve)
        data = {"title": "No coffee", "description": "Help", "requester": self.ada.pk, "status": "closed"}
        response = self.client.post(reverse("desk:new"), data)
        ticket = Ticket.objects.get(title="No coffee")
        self.assertRedirects(response, ticket.get_absolute_url())
        self.assertEqual((ticket.requester, ticket.status), (self.eve, Status.NEW))

    def test_who_sees_it(self):
        for user, status in ((self.ada, 200), (self.eve, 404), (self.grace, 200)):
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.printer.get_absolute_url()).status_code, status)
            page = self.client.get(reverse("desk:list"))
            (self.assertContains if status == 200 else self.assertNotContains)(page, "Printer")

    def test_a_long_list_asks_no_more_than_a_short_one(self):
        self.client.force_login(self.grace)
        for number in range(20):
            self.ticket(f"Ticket {number}")
        with self.assertNumQueries(3):  # session, user, tickets
            self.client.get(reverse("desk:list"))

    def step(self, user, to, seen=Status.NEW):
        self.client.force_login(user)
        address = reverse("desk:step", args=[self.printer.pk])
        response = self.client.post(address, {"to": to, "seen": seen}, follow=True)
        self.printer.refresh_from_db()
        return response

    def test_an_agent_takes_it(self):
        self.step(self.grace, Status.OPEN)
        self.assertEqual(self.printer.assignee, self.grace)
        self.assertContains(self.step(self.linus, Status.OPEN), "Somebody was quicker")
        self.assertEqual(self.printer.assignee, self.grace)

    def test_others_cant(self):
        self.assertEqual(self.step(self.eve, Status.OPEN).status_code, 404)
        self.assertContains(self.step(self.ada, Status.OPEN), "possible")
        self.assertContains(self.step(self.grace, "nonsense"), "a step")
        self.assertEqual(self.client.get(reverse("desk:step", args=[self.printer.pk])).status_code, 405)
        self.assertEqual(self.printer.status, Status.NEW)

    def test_next(self):
        address = reverse("desk:next")
        self.client.force_login(self.ada)
        self.assertEqual(self.client.post(address).status_code, 403)
        self.client.force_login(self.grace)
        self.assertRedirects(self.client.post(address), self.printer.get_absolute_url())
        self.assertContains(self.client.post(address, follow=True), "Nothing is waiting")

    def test_health(self):
        self.assertEqual(self.client.get(reverse("desk:health")).status_code, 200)
        with mock.patch("desk.views.connection.cursor", side_effect=OperationalError):
            self.assertEqual(self.client.get(reverse("desk:health")).status_code, 503)
```
:::

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 23 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.......................
----------------------------------------------------------------------
Ran 23 tests in 0.930s

OK
Destroying test database for alias 'default'...
```

## How it works

PostgreSQL keeps old versions of a row for a short time. A normal read gets the last version that was saved, and never waits. That's why readers and writers don't disturb each other. `SELECT … FOR UPDATE` asks for more: the newest version, and nobody may change it until I'm done.

A lock lasts until the end of the transaction. So keep transactions short, and never call another service inside one. If the email server takes thirty seconds to answer, the row is locked for thirty seconds, and everyone who wants it waits too.

There's a second way to end the race, without a lock you can see:

```python
changed = Ticket.objects.filter(pk=pk, status=Status.NEW).update(status=Status.OPEN, assignee=by)
```

The database looks and changes in one go, and `changed` is 1 for the winner and 0 for everyone else. It's short and fast, and right for simple cases. With a history to write and several rules to check, the lock is easier to read.

## Practice

**1.** Take `select_for_update()` out of `move` and run the tests. Which one fails? Would a normal test have noticed?

:::answer
`test_one_ticket_two_agents`, usually in the first few rounds. All the others pass, because they only do one thing at a time. That's why races get into real sites: nothing complains.
:::

**2.** Grace merges two tickets: she locks ticket 5, then ticket 8. At the same moment Linus locks 8, then 5. What happens, and how do you prevent it?

:::answer
Each holds what the other one needs. That's a **deadlock**. PostgreSQL notices after a second, stops one of them with an error, and lets the other go on. Prevent it with a fixed order: `Ticket.objects.select_for_update().filter(pk__in=[5, 8]).order_by("pk")`. If everyone starts with the smallest number, nobody can block in a circle.
:::

**3.** Why does `move` lock the ticket without `select_related("assignee")`?

:::answer
`select_for_update` locks every table in the question, so it would lock the people as well. And `assignee` can be empty, which PostgreSQL refuses to lock: "FOR UPDATE cannot be applied to the nullable side of an outer join". If you need both, write `select_for_update(of=("self",))`.
:::

> [!PROJECT]
> **One click, one ticket.** Ada's connection is slow. She presses "Send" three times and gets three tickets. The redirect from D4 doesn't help, because the answer hasn't arrived yet. Give each new form its own number (`uuid4`, in a hidden field), and let the database accept each number once for each person. The second click must lead to the ticket from the first one, without an error message. Make sure that Eve can't find Ada's ticket by sending Ada's number.

:::hint
Adding a unique field to a table with rows: with `default=uuid4`, the migration calls it once and gives **all** the old rows the same number. Let the field be empty for old tickets instead. In `send`, catch the `IntegrityError` **outside** the `atomic` block. Inside it, the transaction is already broken and every further question fails.
:::

:::solution Project solution
On `Ticket`, a field and one more constraint, then a migration:

```python
    form_key = models.UUIDField(null=True, blank=True, editable=False)
```

```python
            models.UniqueConstraint(fields=["requester", "form_key"], name="ticket_one_per_form"),
```

The person is part of the rule. So Eve can use the same number and gets her own ticket.

`desk/forms.py`, with `from uuid import uuid4`:

```python
class TicketForm(forms.ModelForm):
    form_key = forms.UUIDField(initial=uuid4, widget=forms.HiddenInput)

    class Meta:
        model = Ticket
        fields = ["title", "description"]
```

`initial=uuid4` has no brackets. Django calls it for each new form. With brackets there'd be one number for as long as the server runs.

In `ticket_new`, before `steps.send`:

```python
        form.instance.form_key = form.cleaned_data["form_key"]
```

In `desk/steps.py`, with `IntegrityError` in the import:

```python
def send(ticket):
    """Save a new ticket, with the first line of its history. The same form twice gives the same ticket."""
    try:
        with transaction.atomic():
            ticket.save()
            Event.objects.create(ticket=ticket, who=ticket.requester, after=Status.NEW)
    except IntegrityError:
        if ticket.form_key is None:
            raise
        earlier = Ticket.objects.filter(requester=ticket.requester, form_key=ticket.form_key).first()
        if earlier is None:
            raise
        return earlier
    return ticket
```

`desk/tests/test_double_click.py`:

```python
from uuid import uuid4

from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from desk.models import Ticket

from .base import People


class DoubleClickTests(People, TestCase):
    def setUp(self):
        self.make_people()

    def send(self, user, key):
        self.client.force_login(user)
        data = {"title": "No coffee", "description": "Help", "form_key": key}
        return self.client.post(reverse("desk:new"), data)

    def test_the_same_form_twice_is_one_ticket(self):
        key = uuid4()
        first, second = self.send(self.ada, key), self.send(self.ada, key)
        self.assertEqual(first.url, second.url)
        self.assertEqual(Ticket.objects.get().events.count(), 1)

    def test_two_forms_are_two_tickets(self):
        self.send(self.ada, uuid4())
        self.send(self.ada, uuid4())
        self.assertEqual(Ticket.objects.count(), 2)

    def test_somebody_elses_key_leads_nowhere(self):
        key = uuid4()
        self.assertNotEqual(self.send(self.ada, key).url, self.send(self.eve, key).url)

    def test_every_new_form_has_its_own_key(self):
        self.client.force_login(self.ada)
        keys = {self.client.get(reverse("desk:new")).context["form"]["form_key"].value() for _ in range(2)}
        self.assertEqual(len(keys), 2)

    def test_other_mistakes_are_still_mistakes(self):
        with self.assertRaises(IntegrityError):
            self.ticket(status="sleeping", form_key=uuid4())
```

The earlier test that sends a form needs a `form_key` now, too. Programs that take payments work the same way, and call the number an **idempotency key**. You'll meet it again in D14 and D20.
:::

## Quick reference

| Task | How |
|---|---|
| A rule for each row | `models.CheckConstraint(condition=Q(...), name="...")` |
| Unique, but only for some rows | `models.UniqueConstraint(fields=[...], condition=Q(...), name="...")` |
| All or nothing | `with transaction.atomic():` or `@transaction.atomic` |
| Lock a row | `Model.objects.select_for_update().get(pk=pk)`, inside `atomic` |
| Skip rows that are locked | `select_for_update(skip_locked=True)` |
| Give up at once if it's locked | `select_for_update(nowait=True)` |
| Lock only one of the tables | `select_for_update(of=("self",))` |
| Look and change in one go | `filter(pk=pk, status="new").update(...)` gives the number of rows |
| Your own SQL in a migration | `migrations.RunSQL(sql, reverse_sql)` |
| Test with several connections | `TransactionTestCase` and `connection.close()` in each thread |

## Self-check

**Q1.** Your site checks "is there still a seat?" and then sells it. Everything runs in `atomic`. Can a seat be sold twice?

:::answer
Yes. `atomic` means "all or nothing". It doesn't mean "alone". Two transactions can both read "one seat left" and both sell it. You need a row lock, a constraint, or a change that checks in the same go.
:::

**Q2.** Why is the allowed list of steps in Python and not in the database?

:::answer
A check constraint only sees the row as it will be, not how it was before. So it can say "solved needs a date", but not "solved only follows open or waiting". A trigger could, and some teams do that. Here the steps are in one Python file with a test for all pairs, and the table makes sure that no single row is nonsense.
:::

**Q3.** An agent says: "I pressed Take it, and it says somebody was quicker, but the ticket is still new." How can that be?

:::answer
Somebody took it and gave it back in the meantime, or the page is from an earlier time when the status was something else. The history shows which one it was, with times and names. That's what it's for.
:::

> [!CHECK]
> You're done with D9 when `race.py` shows fifty rounds with one winner, and the tests pass. Next, the agents get a board that changes without reloading: [D10, class-based views and pages that update in place](/tracks/django/d10-class-based-views).
