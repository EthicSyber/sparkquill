---
title: "D10: Class-based views and pages that update in place"
group: "Part 2: Emberdesk, built to last"
summary: "Less repetition with class-based views, and parts of a page that change without a reload, with template partials and a few lines of JavaScript."
decks: [python, web-dev]
---
## What you'll build

A board for the agents: four columns, and a button on each card. Press "Take it", and the card moves to the next column without the page loading again. The ticket page gets replies and notes that only agents see. And when the JavaScript doesn't arrive, everything still works.

## What you'll learn

- Class-based views: what they do for you, and when a function is the better choice
- Mixins, for rules that many views share
- Template partials: one template for the whole page and for a part of it
- `fetch`, and the four things that go wrong with it
- A page that tells a screen reader what has changed

## Why classes?

Look at three views from D9. All of them ask for "the tickets this person may see". Two of them fetch one ticket or answer 404. If you forget it in the seventh view, there's a hole.

Django has classes for the usual kinds of pages: a list, one thing, a form. They come with the ordinary parts, and you replace the ones that are different for you. The price is that you have to know what happens where, because you can't read it from top to bottom any more.

## Step 1: replies

First the data. In `desk/models.py`, above `Event`:

```python
class ReplyQuerySet(models.QuerySet):
    def visible_to(self, user):
        return self if user.is_agent else self.filter(internal=False)


class Reply(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.PROTECT, related_name="replies")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    text = models.TextField(max_length=10_000)
    internal = models.BooleanField("only for agents", default=False)
    created = models.DateTimeField(auto_now_add=True)

    objects = ReplyQuerySet.as_manager()

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "replies"

    def __str__(self):
        return f"{self.author} on {self.ticket}"
```

In `desk/steps.py`, with `Reply` in the import:

```python
@transaction.atomic
def reply(pk, text, *, by, internal=False):
    """Add a reply. When the person who asked writes again, the ticket is on the agents' side again."""
    ticket = Ticket.objects.select_for_update().get(pk=pk)
    if ticket.status == Status.CLOSED:
        raise StepRefused("This ticket is closed. Please open a new one.")
    answer = Reply.objects.create(ticket=ticket, author=by, text=text, internal=internal)
    if by.pk == ticket.requester_id and ticket.status in (Status.WAITING, Status.SOLVED):
        _step(ticket, Status.OPEN, by)
    return answer
```

When Ada writes back, her ticket goes from "waiting" to "being worked on" by itself. It goes to the same agent as before, and it shows up in the history.

`desk/forms.py`, also with `Reply` in the import:

```python
class ReplyForm(forms.ModelForm):
    class Meta:
        model = Reply
        fields = ["text", "internal"]
        labels = {"text": "Your reply"}
        widgets = {"text": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        if not user.is_agent:
            del self.fields["internal"]
```

For customers, the field `internal` isn't hidden. It's **gone**. If somebody adds it to the form by hand, Django ignores it, because this form doesn't know a field with that name.

```bash
uv run manage.py makemigrations desk -n replies
uv run manage.py migrate
```

## Step 2: the rules, once

A **mixin** is a small class that adds one ability to others. `desk/mixins.py`:

```python
from django.contrib.auth.mixins import UserPassesTestMixin
from django.utils.cache import patch_vary_headers

from .models import Ticket


class AgentsOnly(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_agent


class VisibleTickets:
    """The tickets that this person may see. Everything else is a 404."""

    def get_queryset(self):
        return Ticket.objects.visible_to(self.request.user).select_related("requester", "assignee")


class PartMixin:
    """Answer with one part of the page when parts.js asks for it, and with the whole page otherwise."""

    parts = ()

    @property
    def part(self):
        wanted = self.request.headers.get("X-Part")
        return wanted if wanted in self.parts else None

    def get_template_names(self):
        names = super().get_template_names()
        return [f"{name}#{self.part}" for name in names] if self.part else names

    def render_to_response(self, context, **kwargs):
        response = super().render_to_response(context, **kwargs)
        patch_vary_headers(response, ["X-Part"])
        if self.part:
            response["X-Part"] = self.part
        return response
```

`VisibleTickets` is the most important class in this project. A view that has it can only ever find tickets that the person may see. `PartMixin` gets its turn in step 4.

## Step 3: the views

`desk/views.py`, complete:

```python
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, connection
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe
from django.views.generic import CreateView, DetailView, ListView, TemplateView, View
from django.views.generic.detail import SingleObjectMixin
from django.views.generic.edit import FormMixin

from . import steps
from .forms import ReplyForm, StepForm, TicketForm
from .mixins import AgentsOnly, PartMixin, VisibleTickets
from .models import Status, Ticket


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


class TicketList(VisibleTickets, ListView):
    paginate_by = 25
    context_object_name = "tickets"

    def get_queryset(self):
        return super().get_queryset().unfinished()


class TicketCreate(CreateView):
    model = Ticket
    form_class = TicketForm

    def form_valid(self, form):
        form.instance.requester = self.request.user
        ticket = steps.send(form.instance)
        messages.success(self.request, f"We have your ticket. Its number is {ticket.pk}.")
        return redirect(ticket)


class TicketDetail(PartMixin, VisibleTickets, FormMixin, DetailView):
    form_class = ReplyForm
    parts = ["ticket"]

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "user": self.request.user}

    def get_context_data(self, **kwargs):
        user, ticket = self.request.user, self.object
        return super().get_context_data(
            steps=steps.steps_for(user, ticket),
            replies=ticket.replies.visible_to(user).select_related("author"),
            events=ticket.events.select_related("who"),
            **kwargs,
        )

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.get_form()
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(form=form))
        try:
            steps.reply(self.object.pk, by=request.user, **form.cleaned_data)
        except steps.StepRefused as reason:
            messages.error(request, str(reason))
        return redirect(self.object)


class TicketStep(VisibleTickets, SingleObjectMixin, View):
    def post(self, request, *args, **kwargs):
        ticket, form = self.get_object(), StepForm(request.POST)
        if form.is_valid():
            step = form.cleaned_data
            try:
                ticket = steps.move(ticket.pk, step["to"], by=request.user, seen=step["seen"])
            except steps.StepRefused as reason:
                messages.error(request, str(reason))
            else:
                messages.success(request, f"{ticket}: {ticket.get_status_display().lower()}.")
        else:
            messages.error(request, "That isn't a step.")
        return redirect("desk:board" if "board" in request.POST and request.user.is_agent else ticket)


@require_POST
def ticket_next(request):
    if not request.user.is_agent:
        raise PermissionDenied
    ticket = steps.take_next(request.user)
    if ticket is None:
        messages.info(request, "Nothing is waiting. Well done.")
        return redirect("desk:board")
    return redirect(ticket)


class Board(PartMixin, AgentsOnly, VisibleTickets, TemplateView):
    template_name = "desk/board.html"
    parts = ["columns"]
    columns = [Status.NEW, Status.OPEN, Status.WAITING, Status.SOLVED]
    most = 20

    def get_context_data(self, **kwargs):
        tickets = self.get_queryset().order_by("created", "id")
        counts = dict(Ticket.objects.order_by().values_list("status").annotate(Count("pk")))
        columns = []
        for status in self.columns:
            shown = list(tickets.filter(status=status)[: self.most])
            for ticket in shown:
                ticket.steps = steps.steps_for(self.request.user, ticket)
            columns.append({"status": status, "tickets": shown, "count": counts.get(status, 0)})
        return super().get_context_data(columns=columns, **kwargs)
```

### What runs when?

Here's the path of a request through `TicketDetail`. Each line is a method that you can replace:

```text
as_view()            makes a new object for this request
 └ dispatch()        GET or POST?
    └ get()
       ├ get_object()         finds the ticket ...
       │  └ get_queryset()    ... among these: from VisibleTickets
       ├ get_context_data()   what the template gets
       └ render_to_response() makes the page: from PartMixin
```

Two rules help you to find your way:

- **From left to right.** In `class TicketDetail(PartMixin, VisibleTickets, FormMixin, DetailView)`, Python looks for a method in `PartMixin` first and in `DetailView` last. So mixins go before the view. `super()` means "the next one in this row".
- **Say who you are at the start.** `AgentsOnly` has to come before the class that does the work. Otherwise the work is done before anyone asks.

> [!PITFALL]
> `class Board(TemplateView, AgentsOnly)` looks harmless, and the board is open to everybody. `TemplateView` answers first, and nobody ever calls `AgentsOnly`. There's no warning. The test `test_the_board_is_for_agents` is there for this mistake.

### Class or function?

`health` and `ticket_next` are still functions. They do one thing, they have nothing in common with others, and you can read them from top to bottom. A good rule: if the class would replace more than half of what it inherits, write a function.

| Good for a class | Better as a function |
|---|---|
| A list with pages, one thing, a form that saves | One button that does one thing |
| Several views with the same rules | A page that fits no pattern |

`TicketList` got something for free, by the way: `paginate_by = 25` is all you need for pages. In D5 you wrote that yourself, so you know what it does.

`desk/urls.py` now has classes, with `.as_view()`:

```python
from django.urls import path

from . import views

app_name = "desk"

urlpatterns = [
    path("", views.TicketList.as_view(), name="list"),
    path("board/", views.Board.as_view(), name="board"),
    path("tickets/new/", views.TicketCreate.as_view(), name="new"),
    path("tickets/next/", views.ticket_next, name="next"),
    path("tickets/<int:pk>/", views.TicketDetail.as_view(), name="detail"),
    path("tickets/<int:pk>/step/", views.TicketStep.as_view(), name="step"),
    path("health/", views.health, name="health"),
]
```

## Step 4: one template, two answers

When a card moves, only the board has to change. The menu and the rest can stay. So the server needs to send "just the board". You could make a second template for that, and from then on you'd have two to keep the same.

Since version 6.0, Django has **template partials**: you give a part of a template a name, and then you can ask for it alone. `desk/templates/desk/board.html`:

```html
{% extends "desk/base.html" %}

{% block title %}Board | {{ block.super }}{% endblock %}

{% partialdef card %}
  <li class="card{% if ticket.assignee == user %} mine{% endif %}">
    <h3><a href="{{ ticket.get_absolute_url }}">{{ ticket }}</a></h3>
    <p class="tag">{{ ticket.created|timesince }} ago{% if ticket.assignee %}, with {{ ticket.assignee }}{% endif %}</p>
    <form class="steps" method="post" action="{% url 'desk:step' ticket.pk %}">
      {% csrf_token %}
      <input type="hidden" name="board">
      <input type="hidden" name="seen" value="{{ ticket.status }}">
      {% for to, label in ticket.steps %}
        <button name="to" value="{{ to }}" aria-label="{{ label }}: {{ ticket }}">{{ label }}</button>
      {% endfor %}
    </form>
  </li>
{% endpartialdef %}

{% block content %}
  <h1>Board</h1>
  <form method="post" action="{% url 'desk:next' %}">
    {% csrf_token %}
    <button>Give me the next one</button>
  </form>
  {% partialdef columns inline %}
    <div data-part="columns" data-from="{% url 'desk:board' %}" data-every="15" tabindex="-1">
      {% include "desk/messages.html" %}
      <div class="board">
        {% for column in columns %}
          <section>
            <h2>{{ column.status.label }} <span class="status">{{ column.count }}</span></h2>
            <ul class="cards">
              {% for ticket in column.tickets %}{% partial card %}{% empty %}<li>Nothing here.</li>{% endfor %}
            </ul>
          </section>
        {% endfor %}
      </div>
    </div>
  {% endpartialdef %}
{% endblock %}
```

- `{% partialdef card %}` describes a card and shows nothing. `{% partial card %}` shows it.
- `{% partialdef columns inline %}` describes the part **and** shows it right there.
- From Python, `"desk/board.html#columns"` is a template of its own that has only this part.

Now look at `PartMixin` again. If the browser sends the header `X-Part: columns`, it adds `#columns` to the template's name. That's all. The same view, the same checks, the same data, and a smaller answer.

Two details in there matter:

**A list of allowed names.** The header comes from outside, so it could be anything. Only names in `parts` count, and for everything else you get the normal page.

**`Vary: X-Part`.** One address now has two answers. Without this header, the browser's memory could show you a bare piece of HTML when you press "Back".

The ticket page works the same way. `desk/templates/desk/ticket_detail.html`:

```html
{% extends "desk/base.html" %}

{% block title %}{{ ticket }} | {{ block.super }}{% endblock %}

{% block content %}
  <h1>{{ ticket }}</h1>
  {% partialdef ticket inline %}
    <div data-part="ticket" data-from="{{ ticket.get_absolute_url }}" tabindex="-1">
      {% include "desk/messages.html" %}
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

      <h2>Replies</h2>
      {% for reply in replies %}
        <article class="card reply{% if reply.internal %} internal{% endif %}">
          <p class="tag">
            {{ reply.author }}, {{ reply.created|date:"j M, H:i" }}
            {% if reply.internal %}<strong>(only for agents)</strong>{% endif %}
          </p>
          {{ reply.text|linebreaks }}
        </article>
      {% empty %}
        <p>No replies yet.</p>
      {% endfor %}
      {% if ticket.status != "closed" %}
        <form method="post" action="{{ ticket.get_absolute_url }}">
          {% csrf_token %}
          {{ form.as_div }}
          <button>Reply</button>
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
    </div>
  {% endpartialdef %}
{% endblock %}
```

:::answer The other templates and the styles
`desk/templates/desk/messages.html` is new:

```html
{% for message in messages %}<p class="message">{{ message }}</p>{% endfor %}
```

`desk/templates/desk/base.html`:

```html
{% load static %}
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Emberdesk{% endblock %}</title>
  <link rel="stylesheet" href="{% static 'desk/site.css' %}">
  <script src="{% static 'desk/parts.js' %}" defer></script>
</head>
<body>
  <header>
    <a class="brand" href="{% url 'desk:list' %}">&gt;_ Emberdesk</a>
    {% if user.is_authenticated %}
      <a href="{% url 'desk:new' %}">New ticket</a>
      {% if user.is_agent %}<a href="{% url 'desk:board' %}">Board</a>{% endif %}
      <form class="signout" method="post" action="{% url 'logout' %}">
        {% csrf_token %}
        <button>Sign out {{ user.get_short_name }}</button>
      </form>
    {% endif %}
  </header>
  <main>
    {% include "desk/messages.html" %}
    {% block content %}{% endblock %}
  </main>
  <p id="said" class="unseen" role="status"></p>
</body>
</html>
```

`desk/templates/desk/ticket_list.html`:

```html
{% extends "desk/base.html" %}

{% block content %}
  <h1>{% if user.is_agent %}Tickets{% else %}Your tickets{% endif %}</h1>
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
  {% if page_obj.has_other_pages %}
    <nav class="pages" aria-label="Pages">
      {% if page_obj.has_previous %}<a href="{% querystring page=page_obj.previous_page_number %}">Newer</a>{% endif %}
      Page {{ page_obj.number }} of {{ paginator.num_pages }}
      {% if page_obj.has_next %}<a href="{% querystring page=page_obj.next_page_number %}">Older</a>{% endif %}
    </nav>
  {% endif %}
{% endblock %}
```

At the end of `site.css`:

```css
.board { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(14rem, 100%), 1fr)); gap: 1rem; }
.board .cards { grid-template-columns: 1fr; }
.board h2 { font-size: 1.1rem; }
.card h3 { margin: 0; font-size: 1rem; overflow-wrap: anywhere; }
.mine { border-color: var(--cyan); }
.reply { margin-bottom: 1rem; }
.internal { border-style: dashed; border-color: var(--amber); }
[data-part]:focus { outline: none; }
[aria-busy=true] { opacity: .6; }
.unseen { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
main:has(.board) { max-width: 90rem; }
```
:::

## Step 5: it works. Now make it nice

Stop here and try it. The board works: a button sends a form, the server moves the ticket, and a redirect shows the board again. Everything that comes now is an improvement, and nothing depends on it. If the script doesn't load, because of a bad connection or a strict company network, the agents can still work.

`desk/static/desk/parts.js`:

```javascript
// A form inside [data-part] updates that part of the page. Without this file, the same forms still work.

async function load(part, address, options = {}) {
  const name = part.dataset.part;
  const response = await fetch(address, { ...options, headers: { "X-Part": name } });
  if (response.headers.get("X-Part") !== name) {
    // Signed out, or an error page: show it as a normal page
    location.assign(response.redirected ? response.url : part.dataset.from);
    return null;
  }
  const box = document.createElement("template");
  box.innerHTML = await response.text();
  const fresh = box.content.querySelector("[data-part]");
  part.replaceWith(fresh);
  return fresh;
}

document.addEventListener("submit", async (event) => {
  const form = event.target;
  const part = form.closest("[data-part]");
  if (!part || form.method !== "post") return;
  event.preventDefault();
  if (part.ariaBusy === "true") return; // the second click of a double click
  part.ariaBusy = "true";
  try {
    const fresh = await load(part, form.action, {
      method: "POST",
      body: new FormData(form, event.submitter),
    });
    if (!fresh) return;
    fresh.focus();
    const messages = [...fresh.querySelectorAll(".message, .errorlist")];
    document.querySelector("#said").textContent = messages.map((m) => m.textContent).join(" ");
  } catch {
    part.ariaBusy = "false";
    document.querySelector("#said").textContent = "";
    alertInside(part, "That didn't get through. Check your connection and try again.");
  }
});

function alertInside(part, text) {
  const line = document.createElement("p");
  line.className = "message";
  line.role = "alert";
  line.textContent = text;
  part.querySelectorAll('[role="alert"]').forEach((old) => old.remove());
  part.prepend(line);
}

// A part with data-every asks for news by itself, unless you're in the middle of using it
for (const { dataset } of document.querySelectorAll("[data-part][data-every]")) {
  setInterval(() => {
    const part = document.querySelector(`[data-part="${dataset.part}"]`);
    const here = document.activeElement;
    if (document.hidden || part.ariaBusy === "true" || (part !== here && part.contains(here))) return;
    load(part, dataset.from).then((fresh) => part === here && fresh?.focus(), () => {});
  }, dataset.every * 1000);
}
```

It listens for forms that are sent from inside a `data-part`. It sends the same form to the same address, only with the extra header. The server answers with a redirect as always, `fetch` follows it and takes the header along, and what comes back is the new part. **There's no special address for JavaScript**, and no second version of the rules.

`new FormData(form, event.submitter)` takes the button along that was pressed. Without the second value, `to` is missing, and you'd search for a while.

### What goes wrong with fetch

**The connection is gone.** `fetch` throws an error. The part stays as it was, and a message says what to do. Never leave somebody with a button that did nothing.

**You've been signed out.** The server redirects to the sign-in page, and `fetch` follows. A simple script would now put a sign-in form in the middle of the board. So the server writes on its answer which part it is, and if that doesn't fit, the script shows the page as a normal page.

**Two clicks.** While the first is under way, the second is ignored. (And if it gets through all the same, D9 catches it.)

**Nobody hears it.** After a reload, a screen reader starts reading the new page. After a `fetch`, it says nothing. So the messages are put in `#said`, too, which is invisible but has `role="status"`: whatever changes in there is read out. And because the button that was pressed is gone, the focus moves to the new part. Otherwise somebody who works with the keyboard is back at the top of the page.

### Fresh by itself

A part with `data-every="15"` loads itself again every 15 seconds. It waits while the window isn't visible, and while you're on one of its buttons. A board that jumps just before you press is worse than an old one.

Twenty agents asking every 15 seconds is about one request a second, which is nothing. For two thousand you'd want something better, and D16 builds it.

## Step 6: tests

`desk/tests/test_pages.py`:

```python
from django.test import TestCase
from django.urls import reverse

from desk import steps
from desk.models import Status

from .base import People


class ReplyTests(People, TestCase):
    def setUp(self):
        self.make_people()
        self.printer = self.ticket()
        steps.move(self.printer.pk, Status.OPEN, by=self.grace)

    def reply(self, user, text="Did you try water?", **data):
        self.client.force_login(user)
        response = self.client.post(self.printer.get_absolute_url(), {"text": text, **data}, follow=True)
        self.printer.refresh_from_db()
        return response

    def test_internal_notes_stay_internal(self):
        self.assertContains(self.reply(self.grace, "Same person as last week", internal="on"), "last week")
        self.client.force_login(self.ada)
        self.assertNotContains(self.client.get(self.printer.get_absolute_url()), "last week")

    def test_a_customer_cant_write_internal_notes(self):
        self.reply(self.ada, internal="on")
        self.assertFalse(self.printer.replies.get().internal)

    def test_an_answer_brings_the_ticket_back(self):
        for status in (Status.WAITING, Status.SOLVED):
            steps.move(self.printer.pk, status, by=self.grace)
            self.reply(self.grace, "Any news?")
            self.assertEqual(self.printer.status, status)
            self.reply(self.ada, "Still burning")
            self.assertEqual((self.printer.status, self.printer.assignee), (Status.OPEN, self.grace))

    def test_a_closed_ticket_takes_no_replies(self):
        for status in (Status.SOLVED, Status.CLOSED):
            steps.move(self.printer.pk, status, by=self.grace)
        self.assertContains(self.reply(self.ada), "Please open a new one")
        self.assertEqual(self.printer.replies.count(), 0)

    def test_strangers_and_empty_replies(self):
        self.assertEqual(self.reply(self.eve).status_code, 404)
        self.assertContains(self.reply(self.ada, " "), "required")
        self.assertEqual(self.printer.replies.count(), 0)


class PartTests(People, TestCase):
    def setUp(self):
        self.make_people()
        self.printer = self.ticket()
        self.client.force_login(self.grace)

    def test_the_whole_page_or_only_a_part(self):
        for address, part in (
            (reverse("desk:board"), "columns"),
            (self.printer.get_absolute_url(), "ticket"),
        ):
            with self.subTest(part):
                whole, piece = self.client.get(address), self.client.get(address, headers={"X-Part": part})
                self.assertContains(whole, "<!doctype html>")
                self.assertNotContains(piece, "<!doctype html>")
                self.assertContains(piece, "Printer on fire" if part == "columns" else "Really.")
                self.assertEqual(piece["X-Part"], part)
                self.assertIn("X-Part", whole["Vary"])

    def test_only_parts_on_the_list(self):
        for name in ("card", "../../secret", "columns#card"):
            response = self.client.get(reverse("desk:board"), headers={"X-Part": name})
            self.assertContains(response, "<!doctype html>")

    def test_a_step_on_the_board_leads_back_to_the_board(self):
        data = {"to": "open", "seen": "new", "board": ""}
        address = reverse("desk:step", args=[self.printer.pk])
        response = self.client.post(address, data, follow=True, headers={"X-Part": "columns"})
        self.assertEqual(response["X-Part"], "columns")
        self.assertContains(response, "being worked on")

    def test_the_board_is_for_agents(self):
        self.client.force_login(self.ada)
        for headers in ({}, {"X-Part": "columns"}):
            self.assertEqual(self.client.get(reverse("desk:board"), headers=headers).status_code, 403)

    def test_a_full_board_asks_no_more_than_an_empty_one(self):
        for number in range(30):
            self.ticket(f"Ticket {number}")
        with self.assertNumQueries(7):  # session, user, counts, four columns
            response = self.client.get(reverse("desk:board"))
        self.assertContains(response, "<h3>", count=20)
```

The list now asks four questions instead of three, because it needs to know how many tickets there are for the page numbers. Change that number in `test_tickets.py`.

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 33 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.................................
----------------------------------------------------------------------
Ran 33 tests in 1.575s

OK
Destroying test database for alias 'default'...
```

These tests check the server. They don't run any JavaScript. Try these by hand: take a ticket on the board; turn off the network in the browser's developer tools and press a button; delete the cookies and press a button; turn JavaScript off and do it all again. (If you'd like that done by a robot: that's what [Playwright](https://playwright.dev/python/) is for.)

## How it works

**Why send HTML and not JSON?** Then the browser would have to build the cards, so you'd write the card twice: once as a template and once in JavaScript. You'd also have the rules twice, for example which buttons to show. For a board like this, HTML from the server is less code and less to get wrong. JSON is right when a **program** asks, and D14 is about that.

**Is `innerHTML` safe here?** The HTML comes from your own templates, which escape everything that people typed. So it's as safe as the page itself. It would be dangerous with text that comes from somewhere else.

**There's a library for this.** It's called htmx, and it's good. It does what `parts.js` does, and much more. Now that you've written it yourself, you know what it does and what it doesn't do for you: the focus, the lost connection and the sign-in page are your job there as well.

## Practice

**1.** Swap the classes in `Board`, so that `TemplateView` comes first. Which tests fail, and in which way?

:::answer
All the parts stop working, because `TemplateView` answers before `PartMixin` can choose the smaller template. And `test_the_board_is_for_agents` gets 200 for Ada. Now she sees nobody else's tickets, thanks to `VisibleTickets`. But that's luck: with a view that shows numbers for the whole company, she'd have read them.
:::

**2.** An agent writes an internal note, and the box "only for agents" is **not** ticked by accident. How could the page make that harder?

:::answer
Make two buttons instead of a box: "Reply to Ada" and "Note for agents". Then the choice is part of the action and has a name in it. A box that you have to remember is a trap. It's a small change: `name="internal" value="on"` on the second button, because the pressed button is sent along.
:::

**3.** Why does `reply` lock the ticket, although a reply is a new row?

:::answer
It looks at the status first: is the ticket closed? Is it waiting? Without the lock, Grace could close the ticket between the look and the save, and Ada's reply would be on a closed ticket, where nobody ever reads it.
:::

> [!PROJECT]
> **Only mine.** On a busy board Grace wants to see her own tickets and the new ones. Add a switch: `/board/?mine=1`. The numbers above the columns must fit. The filter has to survive a press on a button, with and without JavaScript, and also the refresh every 15 seconds. And don't build an open redirect: a form that says "send me back to this address" can be used to send people to someone else's site.

:::hint
The part knows where it came from: `data-from`. The forms on the cards have a hidden field, `board`. Give it one of two values that you choose, and never an address. `reverse` takes a `query` since Django 5.2.
:::

:::solution Project solution
In the `Board` class, with `Q` in the import:

```python
    def get_queryset(self):
        tickets = super().get_queryset()
        if "mine" in self.request.GET:
            tickets = tickets.filter(Q(assignee=self.request.user) | Q(status=Status.NEW))
        return tickets
```

The counts now start from the same question: `self.get_queryset().order_by().values_list("status")…`

At the end of `TicketStep.post`, with `from django.urls import reverse`:

```python
        if "board" in request.POST and request.user.is_agent:
            mine = request.POST["board"] == "mine"
            return redirect(reverse("desk:board", query={"mine": 1} if mine else None))
        return redirect(ticket)
```

In `board.html`, three changes. The part remembers its own address:

```html
    <div data-part="columns" data-from="{{ request.get_full_path }}" data-every="15" tabindex="-1">
```

The hidden field says which board it was:

```html
      <input type="hidden" name="board" value="{% if request.GET.mine %}mine{% endif %}">
```

And the switch, above the columns:

```html
      <p>
        {% if request.GET.mine %}
          <a href="{% url 'desk:board' %}">Show everything</a>
        {% else %}
          <a href="{% querystring mine=1 %}">Only mine and new ones</a>
        {% endif %}
      </p>
```

`desk/tests/test_mine.py`:

```python
from django.test import TestCase
from django.urls import reverse

from desk import steps

from .base import People


class MineTests(People, TestCase):
    def setUp(self):
        self.make_people()
        for agent in (self.grace, self.linus):
            steps.move(self.ticket(f"With {agent}").pk, "open", by=agent)
        self.new = self.ticket("Nobody has it")
        self.client.force_login(self.grace)

    def test_only_mine_and_new_ones(self):
        page = self.client.get(reverse("desk:board", query={"mine": 1}))
        self.assertContains(page, "With Grace")
        self.assertContains(page, "Nobody has it")
        self.assertNotContains(page, "With Linus")
        self.assertEqual([column["count"] for column in page.context["columns"]], [1, 1, 0, 0])

    def test_a_step_keeps_the_filter(self):
        address = reverse("desk:step", args=[self.new.pk])
        for value, query in (("mine", {"mine": 1}), ("", None), ("https://evil.example", None)):
            response = self.client.post(address, {"to": "open", "seen": "new", "board": value})
            self.assertRedirects(response, reverse("desk:board", query=query))
```
:::

## Quick reference

| Task | How |
|---|---|
| A list with pages | `ListView`, `paginate_by`, `context_object_name` |
| One thing, or 404 | `DetailView` |
| A form that saves | `CreateView`, `UpdateView`, and your own `form_valid` |
| Only some rows | replace `get_queryset` |
| More for the template | replace `get_context_data`, and call `super()` |
| Only some people | `UserPassesTestMixin` with `test_func`, as the first class |
| Values from the address | `self.kwargs["pk"]`, `self.request.GET` |
| Describe a part | `{% partialdef name %}…{% endpartialdef %}`, with `inline` to show it too |
| Show it | `{% partial name %}` |
| Only the part, from Python | `"desk/board.html#columns"` |
| Look up any class-based view | [ccbv.co.uk](https://ccbv.co.uk), every method on one page |

## Self-check

**Q1.** What does `super().get_queryset()` in `TicketList` call?

:::answer
The one from `VisibleTickets`, because it's next in the row from left to right. So the list starts with what the person may see and then takes the closed ones out. If you wrote `Ticket.objects.unfinished()` there, the check would be gone.
:::

**Q2.** A view keeps something in `self.count`. Can another visitor's request see it?

:::answer
No. `as_view()` makes a new object for each request. But something on the **class**, such as `columns = [...]`, is shared by all of them. Reading is fine. Never change it while answering a request.
:::

**Q3.** The page works without JavaScript. Why does that matter if everybody has it?

:::answer
Everybody has it **most of the time**. The file can fail to load, a mistake in one line stops the whole script, and a browser extension can block it. It also makes testing easier, because Django's test client checks every action without a browser.
:::

> [!CHECK]
> You're done with D10 when a card moves without a reload, still moves with JavaScript turned off, and all tests pass. Next, people send you files, and you can't trust any of them: [D11, files from strangers](/tracks/django/d11-uploads).
