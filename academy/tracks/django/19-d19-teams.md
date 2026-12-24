---
title: "D19: Many teams, one site"
group: "Part 3: Full-scale projects"
summary: "Turn Emberdesk into a service for many organisations, where no team can ever see another's data, and prove it for every address."
decks: [python, sql]
---
## What you'll build

Until now, Emberdesk works for one organisation. After this lesson it works for as many as you like. Each has its own addresses, its own people and its own tickets. One person can be an administrator here and an ordinary customer there.

The promise that you make to all of them: **nobody ever sees the data of another organisation**. You'll keep that promise with two locks, and with a test that knocks on every door.

## What you'll learn

- Three ways to keep customers apart, and what each of them costs
- Organisations, members and roles
- Invitations by email that work once
- Row security: PostgreSQL itself hides the rows that aren't yours
- A test that walks through every address of the site as the wrong person

## How Part 3 works

In Part 2 I gave you every line, in the order in which you needed it. In Part 3 you get a goal, the decisions behind the design, and the parts that are hard. The complete code is here too, but the routine parts are folded up. Try those yourself first. Then open them and compare.

Work in this order: read a step, build it, run the tests, go on.

## The plan

What can you do when a hundred organisations share a site?

| Way | Good | Bad |
|---|---|---|
| A database for each | Nothing can mix. Easy to delete, easy to restore | A hundred migrations for each release, a hundred backups |
| A PostgreSQL schema for each | One database | Still a hundred migrations. Slow with thousands |
| One set of tables, with a column `organisation` | One migration, one backup, simple | One forgotten `filter()`, and somebody reads the tickets of others |

Most services take the third way, and so do we. You prepared it in D17: every ticket has an organisation already. Its weak point is the forgotten filter. Dozens of places in Emberdesk ask for tickets, and next month a colleague writes one more. "We'll be careful" isn't a plan. So:

1. **The first lock** is in Python. `visible_to(user)`, which you've had since D10, also looks at the organisation.
2. **The second lock** is in PostgreSQL. It doesn't know Django, and it doesn't trust it.
3. **A test** tries every address. An address that's added next month is tried, too, without anybody having to remember.

## Step 1: who belongs where?

In D10, `is_agent` was a column of the user. That can't stay, because Grace may be an agent at one organisation and a customer at another. The role belongs neither to the person nor to the organisation. It belongs to **the two together**, so it gets a table of its own. `teams/models.py`:

```python
import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone


class Organisation(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name

    @property
    def prefix(self):
        """What all its addresses start with."""
        return f"/o/{self.slug}/"


def home():
    """The first organisation. Everything that existed before belongs to it."""
    return Organisation.objects.get_or_create(slug="home", defaults={"name": "Our own desk"})[0]


class Role(models.TextChoices):
    CUSTOMER = "customer", "Customer"
    AGENT = "agent", "Agent"
    ADMIN = "admin", "Administrator"


class Membership(models.Model):
    """What somebody is in one organisation. In the next one, they can be something else."""

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=10, choices=Role, default=Role.CUSTOMER)

    class Meta:
        ordering = ["user__name", "id"]
        constraints = [
            models.UniqueConstraint(fields=["organisation", "user"], name="member_once"),
            models.CheckConstraint(condition=Q(role__in=Role.values), name="role_is_known"),
        ]

    def __str__(self):
        return f"{self.user}, {self.get_role_display().lower()} of {self.organisation}"

    @property
    def is_agent(self):
        return self.role in {Role.AGENT, Role.ADMIN}

    @property
    def is_admin(self):
        return self.role == Role.ADMIN


class InvitationQuerySet(models.QuerySet):
    def open(self):
        return self.filter(accepted=None, expires__gt=timezone.now())

    def find(self, text):
        return self.open().filter(hash=hashlib.sha256(text.encode()).hexdigest())


def next_week():
    return timezone.now() + timedelta(days=7)


class Invitation(models.Model):
    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="invitations")
    email = models.EmailField()
    role = models.CharField(max_length=10, choices=Role, default=Role.CUSTOMER)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    hash = models.CharField(max_length=64, unique=True, null=True, editable=False)  # noqa: DJ001
    expires = models.DateTimeField(default=next_week)
    accepted = models.DateTimeField(null=True, editable=False)

    objects = InvitationQuerySet.as_manager()

    class Meta:
        ordering = ["email"]
        constraints = [
            models.UniqueConstraint(
                fields=["organisation", "email"], condition=Q(accepted=None), name="one_open_invitation"
            ),
            models.CheckConstraint(condition=Q(email=Lower("email")), name="invitation_email_lower_case"),
        ]

    def __str__(self):
        return f"{self.email} to {self.organisation}"

    def new_text(self):
        """The secret part of the link. Only its hash is kept, and an older link stops working."""
        text = secrets.token_urlsafe(32)
        self.hash = hashlib.sha256(text.encode()).hexdigest()
        self.save(update_fields=["hash"])
        return text
```

The role of the invitation goes into the membership later. Of the invitation's secret, only the hash is kept, as with the tokens in D14.

A lot of code asks `user.is_agent`. It would be a pity to change all of it. So `is_agent` stays, and gets its answer from somewhere else. In `accounts/models.py`:

```diff
--- a/accounts/models.py
+++ b/accounts/models.py
@@ -33,3 +33,2 @@
     name = models.CharField(max_length=100)
-    is_agent = models.BooleanField("agent", default=False, help_text="Works on other people's tickets.")
 
@@ -40,2 +39,8 @@
 
+    membership = None  # in the organisation of this request or job. Without one, nobody may do anything
+
+    @property
+    def is_agent(self):
+        return self.membership is not None and self.membership.is_agent
+
     class Meta:
```

`user.membership` is filled in for each request, in Step 2. The default is the important part. If somebody forgets to fill it in, the user is nobody, and may do nothing. When something goes wrong in code about rights, it should go wrong **towards less**.

Then the migrations: make the tables, turn the old agents into members, and take `is_agent` away from the user. You know from D17 that the old code still wants to read that column for a while, so it's only taken out of Django's state.

:::solution The three migrations
`uv run manage.py makemigrations teams -n members` writes the tables. By hand, `teams/migrations/0003_agents_to_members.py`:

```python
from django.db import migrations


def join(apps, schema_editor):
    """Everybody becomes what they were, in the first organisation."""
    User = apps.get_model("accounts", "User")
    Membership = apps.get_model("teams", "Membership")
    Organisation = apps.get_model("teams", "Organisation")
    if not User.objects.exists():
        return
    home, _ = Organisation.objects.get_or_create(slug="home", defaults={"name": "Our own desk"})

    def role(user):
        return "admin" if user.is_superuser else "agent" if user.is_agent else "customer"

    members = (Membership(organisation=home, user=user, role=role(user)) for user in User.objects.iterator())
    Membership.objects.bulk_create(members, batch_size=1000, ignore_conflicts=True)


class Migration(migrations.Migration):
    dependencies = [("teams", "0002_members"), ("accounts", "0003_attempts")]

    operations = [migrations.RunPython(join, migrations.RunPython.noop)]
```

`accounts/migrations/0004_no_more_is_agent.py`:

```python
from django.db import migrations, models


class Migration(migrations.Migration):
    """The old code still reads the column, and the new code doesn't fill it in. The next version drops it."""

    dependencies = [("accounts", "0003_attempts"), ("teams", "0003_agents_to_members")]

    operations = [
        migrations.AlterField("user", "is_agent", models.BooleanField(default=False, db_default=False)),
        migrations.SeparateDatabaseAndState(state_operations=[migrations.RemoveField("user", "is_agent")]),
    ]
```

Take `is_agent` out of `accounts/admin.py`, too. For the operator of the whole service, `teams/admin.py`:

```python
from django.contrib import admin

from .models import Membership, Organisation


class MembershipInline(admin.TabularInline):
    model = Membership
    autocomplete_fields = ["user"]
    extra = 0


@admin.register(Organisation)
class OrganisationAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    search_fields = ["name", "slug"]
    inlines = [MembershipInline]
```
:::

## Step 2: the organisation is in the address

How does the site know which organisation you mean right now? You could put it into the session. But then two tabs with two organisations get mixed up, and a link in an email leads to the wrong place. So it goes into the address: `/o/acme/tickets/5/`.

That would mean `/o/<slug>/` in front of every pattern, and a `slug` in every view and in every `{% url %}`. A middleware can do it for all of them. It takes `/o/acme` off the front before Django looks for the view. And it tells Django to put it back in front of every address that it writes. `teams/middleware.py`:

```python
import re

from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import get_script_prefix, set_script_prefix

from . import current
from .models import Membership

START = re.compile(r"(/o/([a-z0-9-]+))(/.*)")
OUTSIDE = ("admin/", "accounts/", "api/", "health/", "invitation/")


class OrganisationMiddleware:
    """Takes /o/acme off the front of the address, and makes sure that the visitor belongs there."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.organisation, prefix = None, get_script_prefix()
        try:
            if start := START.fullmatch(request.path_info):
                front, slug, request.path_info = start.groups()
                set_script_prefix(front + "/")
                if request.user.is_authenticated:
                    self.step_inside(request, slug)
            return self.get_response(request)
        finally:
            set_script_prefix(prefix)
            current.leave()

    def step_inside(self, request, slug):
        mine = request.user.memberships.select_related("organisation")
        membership = mine.filter(organisation__slug=slug).first()
        if membership is None:
            raise Http404("the same answer whether it exists or not")
        request.user.membership = membership
        request.organisation = membership.organisation
        current.enter(membership.organisation_id)

    def process_view(self, request, view, args, kwargs):
        """Somebody is signed in, but the address doesn't say for which organisation."""
        outside = request.resolver_match.route.startswith(OUTSIDE)
        if outside or request.organisation or not request.user.is_authenticated:
            return None
        if request.method != "GET":
            raise Http404
        mine = Membership.objects.filter(user=request.user).select_related("organisation")
        if len(mine) == 1:
            return redirect(mine[0].organisation.prefix + request.get_full_path()[1:])
        return render(
            request, "teams/choose.html", {"memberships": mine, "rest": request.get_full_path()[1:]}
        )
```

The trick is `set_script_prefix`. Django has it for sites that don't live at the root of their domain, such as `example.org/desk/`. Every `reverse()`, `{% url %}` and `redirect()` starts with it. So all the links on Acme's pages lead to Acme, and you haven't touched a single template.

Four decisions are worth a second look:

- **404, not 403.** "You may not enter Acme" would tell a stranger that Acme is a customer of yours.
- **The membership is read again for each request.** Whoever is removed is out with the next click, and not when the session ends.
- **Old addresses go on working.** Links in old emails say `/tickets/5/`. If you belong to one organisation, you're sent there. If you belong to several, you choose.
- **`finally`.** Threads and connections are used again for the next request. Whatever you set, you have to take back, even after an error.

Put it into `MIDDLEWARE`, right behind `AuthenticationMiddleware`, because it needs to know who's there. And one more line in the settings. A `STATIC_URL` without a slash in front gets the prefix, too, and then every organisation would have its own copy of the CSS in the browser's memory:

```python
STATIC_URL = "/static/"  # the same for all organisations
```

## Step 3: the first lock

```diff
--- a/desk/models.py
+++ b/desk/models.py
@@ -24,3 +24,6 @@
     def visible_to(self, user):
-        return self if user.is_agent else self.filter(requester=user)
+        if user.membership is None:
+            return self.none()
+        tickets = self.filter(organisation=user.membership.organisation_id)
+        return tickets if user.is_agent else tickets.filter(requester=user)
 
@@ -136,5 +139,4 @@
     def visible_to(self, user):
-        if user.is_agent:
-            return self
-        return self.filter(ticket__requester=user).exclude(reply__internal=True)
+        files = self.filter(ticket__in=Ticket.objects.visible_to(user))
+        return files if user.is_agent else files.exclude(reply__internal=True)
 
@@ -180,4 +182,5 @@
 class Summary(models.Model):
-    """The morning email. One for each agent and day."""
+    """The morning email. One for each agent, organisation and day."""
 
+    organisation = models.ForeignKey("teams.Organisation", on_delete=models.CASCADE, related_name="+")
     agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
@@ -187,3 +190,5 @@
     class Meta:
-        constraints = [models.UniqueConstraint(fields=["agent", "day"], name="summary_once_a_day")]
+        constraints = [
+            models.UniqueConstraint(fields=["organisation", "agent", "day"], name="summary_once_a_day")
+        ]
```

`AttachmentQuerySet` now asks `Ticket.objects.visible_to(user)` instead of having its own rule. One rule in one place can only be forgotten once.

Look at `desk/steps.py`, too. `move` and `reply` did `Ticket.objects.get(pk=pk)`. That was fine, because the views had checked before. Now they check for themselves:

```diff
--- a/desk/steps.py
+++ b/desk/steps.py
@@ -5,4 +5,2 @@
 
-from teams.models import home
-
 from . import tasks
@@ -45,4 +43,3 @@
     """Save a new ticket, with its files and the first line of its history."""
-    if ticket.organisation_id is None:
-        ticket.organisation = home()
+    ticket.organisation_id = ticket.requester.membership.organisation_id
     ticket.save()
@@ -50,3 +47,3 @@
     Event.objects.create(ticket=ticket, who=ticket.requester, after=Status.NEW)
-    tell("board")
+    tell(f"board-{ticket.organisation_id}")
     return ticket
@@ -57,3 +54,3 @@
     """Take one step. `seen` is the status that was on the page when the button was pressed."""
-    ticket = Ticket.objects.select_for_update().get(pk=pk)
+    ticket = _locked(pk, by)
     if seen and ticket.status != seen:
@@ -68,3 +65,3 @@
     """The oldest ticket that nobody has. Tickets that somebody is taking right now are skipped."""
-    waiting = Ticket.objects.select_for_update(skip_locked=True).filter(status=Status.NEW)
+    waiting = Ticket.objects.visible_to(by).select_for_update(skip_locked=True).filter(status=Status.NEW)
     ticket = waiting.order_by("created", "id").first()
@@ -76,3 +73,3 @@
     """Add a reply. When the person who asked writes again, the ticket is on the agents' side again."""
-    ticket = Ticket.objects.select_for_update().get(pk=pk)
+    ticket = _locked(pk, by)
     if ticket.status == Status.CLOSED:
@@ -84,3 +81,3 @@
     if not internal:
-        tasks.tell_about_reply.enqueue(answer.pk)
+        tasks.tell_about_reply.enqueue(answer.pk, ticket.organisation_id)
     tell(f"ticket-{pk}")
@@ -89,2 +86,6 @@
 
+def _locked(pk, by):
+    return Ticket.objects.visible_to(by).select_for_update().get(pk=pk)
+
+
 def _attach(files, ticket, reply=None):
@@ -109,3 +110,3 @@
     Event.objects.create(ticket=ticket, who=by, before=before, after=to)
-    tell("board", f"ticket-{ticket.pk}")
+    tell(f"board-{ticket.organisation_id}", f"ticket-{ticket.pk}")
     return ticket
```

And here's a leak that's easy to miss. `tell("board")` from D16 told every open board that something has changed. No data in there. But Acme's board would blink whenever another customer has a busy day. So each organisation gets its own topic. The same with the numbers from D15: one copy in the cache **for each organisation**. A cache with a key that's too short is a classic. The first visitor's data is shown to everybody else.

:::solution The rest of the first lock
`desk/numbers.py`:

```diff
--- a/desk/numbers.py
+++ b/desk/numbers.py
@@ -8,5 +8,8 @@
 
+from teams.current import inside
+from teams.models import Organisation
+
 from .models import Ticket
 
-KEY = "numbers:1"  # one higher whenever the content gets a new form
+KEY = "numbers:2"  # one higher whenever the content gets a new form
 FRESH = timedelta(minutes=5)
@@ -19,6 +22,7 @@
 
-def count_everything():
+def count_everything(organisation):
     hours = Extract(F("solved_at") - F("created"), "epoch") / 3600
     months = (
-        Ticket.objects.order_by()
+        Ticket.objects.filter(organisation=organisation)
+        .order_by()
         .annotate(month=TruncMonth("created"))
@@ -32,14 +36,16 @@
 @task
-def refresh():
-    cache.set(KEY, count_everything(), timeout=24 * 3600)
+def refresh(pk):
+    with inside(Organisation.objects.get(pk=pk)):
+        cache.set(f"{KEY}:{pk}", count_everything(pk), timeout=24 * 3600)
 
 
-def numbers():
+def numbers(organisation):
     """Always quick: old numbers now, and new ones for the next visitor."""
-    kept = cache.get(KEY)
+    key = f"{KEY}:{organisation.pk}"
+    kept = cache.get(key)
     if kept is None:
-        refresh.call()
-        return cache.get(KEY)
-    if kept["made"] < timezone.now() - FRESH and cache.add(f"{KEY}:busy", True, timeout=60):
-        refresh.enqueue()
+        refresh.call(organisation.pk)
+        return cache.get(key)
+    if kept["made"] < timezone.now() - FRESH and cache.add(f"{key}:busy", True, timeout=60):
+        refresh.enqueue(organisation.pk)
     return kept
```

`desk/views.py`:

```diff
--- a/desk/views.py
+++ b/desk/views.py
@@ -19,2 +19,4 @@
 
+from teams.current import leave
+
 from . import live, numbers, steps
@@ -144,2 +146,7 @@
 
+def hang_up():
+    leave()
+    connection.close()
+
+
 @never_cache
@@ -148,3 +155,3 @@
     """Says when the board, or one ticket, has changed. Not what: the page asks for that itself."""
-    user = await request.auser()
+    user = request.user
     if pk is None:
@@ -154,5 +161,6 @@
         raise Http404
-    await sync_to_async(lambda: connection.close())()  # this request can last ten minutes
+    await sync_to_async(hang_up)()  # this request can last ten minutes
     response = StreamingHttpResponse(
-        live.stream("board" if pk is None else f"ticket-{pk}"), content_type="text/event-stream"
+        live.stream(f"board-{request.organisation.pk}" if pk is None else f"ticket-{pk}"),
+        content_type="text/event-stream",
     )
@@ -166,3 +174,3 @@
     def get_context_data(self, **kwargs):
-        return super().get_context_data(numbers=numbers.numbers(), **kwargs)
+        return super().get_context_data(numbers=numbers.numbers(self.request.organisation), **kwargs)
 
@@ -177,3 +185,3 @@
         tickets = self.get_queryset().order_by("created", "id")
-        counts = dict(Ticket.objects.unfinished().order_by().values_list("status").annotate(Count("pk")))
+        counts = dict(self.get_queryset().unfinished().order_by().values_list("status").annotate(Count("pk")))
         columns = []
```

`desk/tasks.py` and the morning emails, one for each organisation:

```diff
--- a/desk/tasks.py
+++ b/desk/tasks.py
@@ -8,2 +8,5 @@
 
+from teams.current import inside
+from teams.models import Organisation, home
+
 from .models import Reply, Status, Summary, Ticket
@@ -24,3 +27,9 @@
 @task
-def tell_about_reply(pk):
+def tell_about_reply(pk, organisation=None):
+    """Jobs from before there were organisations have no second value."""
+    with inside(Organisation.objects.get(pk=organisation) if organisation else home()):
+        _tell_about_reply(pk)
+
+
+def _tell_about_reply(pk):
     reply = Reply.objects.select_related("author", "ticket__requester", "ticket__assignee").get(pk=pk)
@@ -36,8 +45,13 @@
 def send_summary(pk):
-    summary = Summary.objects.select_related("agent").get(pk=pk)
-    if summary.sent:
-        return
+    summary = Summary.objects.select_related("agent", "organisation").get(pk=pk)
+    if not summary.sent:
+        with inside(summary.organisation):
+            _send_summary(summary)
+
+
+def _send_summary(summary):
+    tickets = Ticket.objects.filter(organisation=summary.organisation)
     context = {
-        "new": Ticket.objects.filter(status=Status.NEW).count(),
-        "mine": list(Ticket.objects.filter(status=Status.OPEN, assignee=summary.agent).order_by("created")),
+        "new": tickets.filter(status=Status.NEW).count(),
+        "mine": list(tickets.filter(status=Status.OPEN, assignee=summary.agent).order_by("created")),
     }
@@ -45,3 +59,3 @@
         subject = f"Your tickets, {summary.day:%d %B}"
-        send(f"summary-{pk}", summary.agent, subject, "desk/mail/summary.txt", **context)
-    Summary.objects.filter(pk=pk).update(sent=timezone.now())
+        send(f"summary-{summary.pk}", summary.agent, subject, "desk/mail/summary.txt", **context)
+    Summary.objects.filter(pk=summary.pk).update(sent=timezone.now())
--- a/desk/management/commands/send_summaries.py
+++ b/desk/management/commands/send_summaries.py
@@ -1,2 +1 @@
-from django.contrib.auth import get_user_model
 from django.core.management.base import BaseCommand
@@ -7,2 +6,3 @@
 from desk.tasks import send_summary
+from teams.models import Membership, Role
 
@@ -14,5 +14,8 @@
         number = 0
-        for agent in get_user_model().objects.filter(is_agent=True, is_active=True):
+        agents = Membership.objects.filter(role__in=[Role.AGENT, Role.ADMIN], user__is_active=True)
+        for member in agents:
             with transaction.atomic():
-                summary, new = Summary.objects.get_or_create(agent=agent, day=timezone.localdate())
+                summary, new = Summary.objects.get_or_create(
+                    organisation_id=member.organisation_id, agent_id=member.user_id, day=timezone.localdate()
+                )
                 if new:
```

`desk/migrations/0014_summary_organisation.py`:

```python
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def belongs_to_the_first(apps, schema_editor):
    first = apps.get_model("teams", "Organisation").objects.filter(slug="home").first()
    apps.get_model("desk", "Summary").objects.update(organisation=first)


def field(**options):
    return models.ForeignKey(
        on_delete=django.db.models.deletion.CASCADE, related_name="+", to="teams.organisation", **options
    )


class Migration(migrations.Migration):
    """The usual way, all at once: this table has a few rows for each day."""

    dependencies = [
        ("desk", "0013_solved_at"),
        ("teams", "0002_members"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField("summary", "organisation", field(null=True)),
        migrations.RunPython(belongs_to_the_first, migrations.RunPython.noop),
        migrations.AlterField("summary", "organisation", field()),
        migrations.RemoveConstraint("summary", "summary_once_a_day"),
        migrations.AddConstraint(
            "summary",
            models.UniqueConstraint(fields=["organisation", "agent", "day"], name="summary_once_a_day"),
        ),
    ]
```

The API. A token belongs to one organisation, so the addresses of the API stay as they are, and nobody has to change their scripts:

```diff
--- a/api/models.py
+++ b/api/models.py
@@ -22,2 +22,3 @@
             owner=owner,
+            organisation_id=owner.membership.organisation_id,
             name=name,
@@ -37,2 +38,5 @@
 class Token(models.Model):
+    organisation = models.ForeignKey(
+        "teams.Organisation", on_delete=models.CASCADE, related_name="+", null=True, editable=False
+    )
     owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tokens")
--- a/api/authentication.py
+++ b/api/authentication.py
@@ -10,2 +10,3 @@
 from accounts.limits import allowed
+from teams.current import enter
 
@@ -24,2 +25,7 @@
             raise AuthenticationFailed("This token is unknown, expired or withdrawn.")
+        membership = token.owner.memberships.filter(organisation=token.organisation_id).first()
+        if membership is None:
+            raise AuthenticationFailed("The owner of this token doesn't belong to its organisation any more.")
+        token.owner.membership = membership
+        enter(membership.organisation_id)
         now = timezone.now()
--- a/api/pages.py
+++ b/api/pages.py
@@ -25,3 +25,5 @@
         form = TokenForm()
-    mine = request.user.tokens.filter(withdrawn=None, expires__gt=timezone.now())
+    mine = request.user.tokens.filter(
+        organisation=request.organisation, withdrawn=None, expires__gt=timezone.now()
+    )
     return render(request, "api/tokens.html", {"form": form, "text": text, "tokens": mine})
@@ -31,3 +33,3 @@
 def withdraw(request, pk):
-    token = get_object_or_404(request.user.tokens, pk=pk)
+    token = get_object_or_404(request.user.tokens.filter(organisation=request.organisation), pk=pk)
     token.withdrawn = token.withdrawn or timezone.now()
```

`api/migrations/0002_token_organisation.py`:

```python
# Generated by Django 6.1.4 on 2026-12-24 11:31

import django.db.models.deletion
from django.db import migrations, models


def belongs_to_the_first(apps, schema_editor):
    first = apps.get_model("teams", "Organisation").objects.filter(slug="home").first()
    apps.get_model("api", "Token").objects.update(organisation=first)


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0001_initial"),
        ("teams", "0003_agents_to_members"),
    ]

    operations = [
        migrations.AddField(
            model_name="token",
            name="organisation",
            field=models.ForeignKey(
                editable=False,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="+",
                to="teams.organisation",
            ),
        ),
        migrations.RunPython(belongs_to_the_first, migrations.RunPython.noop),
    ]
```

The menu, and the addresses of the next step:

```diff
--- a/desk/templates/desk/base.html
+++ b/desk/templates/desk/base.html
@@ -14,6 +14,8 @@
     {% if user.is_authenticated %}
-      <a href="{% url 'desk:new' %}">New ticket</a>
+      {% if user.membership %}<a href="{% url 'desk:new' %}">New ticket</a>{% endif %}
       {% if user.is_agent %}<a href="{% url 'desk:board' %}">Board</a>
       <a href="{% url 'desk:numbers' %}">Numbers</a>{% endif %}
-      <a href="{% url 'tokens' %}">Tokens</a>
+      {% if user.membership.is_admin %}<a href="{% url 'teams:people' %}">People</a>{% endif %}
+      {% if user.membership %}<a href="{% url 'tokens' %}">Tokens</a>
+      <a href="/">{{ user.membership.organisation }}</a>{% endif %}
       <form class="signout" method="post" action="{% url 'logout' %}">
--- a/config/urls.py
+++ b/config/urls.py
@@ -11,2 +11,3 @@
     path("tokens/<int:pk>/withdraw/", pages.withdraw, name="withdraw-token"),
+    path("", include("teams.urls")),
     path("", include("desk.urls")),
```
:::

A job runs without a request, so there's no address to say which organisation it's for. That's why each job gets the organisation as a value. `inside()` comes in Step 5.

## Step 4: invitations

Nobody should be able to walk in by themselves. An administrator invites people by email. What has to be true about an invitation?

- It works **once**, and for a week at most.
- Only the person with that **mailbox** can use it. The link proves that.
- The secret isn't in the database, not in the job queue, and not in the log.
- If you send a second one, the first stops working.
- Somebody who has an account already must sign in. An invitation must never set a new password.

`teams/steps.py` does everything that changes who belongs where:

```python
"""The only place that changes who belongs to an organisation."""

from django.db import transaction
from django.utils import timezone

from .models import Invitation, Membership, Organisation, Role
from .tasks import send_invitation


class Refused(Exception):
    """The message is for the person who pressed the button."""


@transaction.atomic
def invite(organisation, email, role, by=None):
    """A second invitation to the same address takes the place of the first."""
    invitation, _ = Invitation.objects.update_or_create(
        organisation=organisation,
        email=email.lower(),
        accepted=None,
        defaults={
            "role": role,
            "invited_by": by,
            "hash": None,
            "expires": Invitation._meta.get_field("expires").get_default(),
        },
    )
    send_invitation.enqueue(invitation.pk)
    return invitation


@transaction.atomic
def change(organisation, pk, role):
    """Give a member another role, or remove them with an empty one. One administrator always stays."""
    Organisation.objects.select_for_update().get(pk=organisation.pk)  # one change at a time
    member = organisation.memberships.select_related("user").get(pk=pk)
    others = organisation.memberships.filter(role=Role.ADMIN).exclude(pk=pk)
    if member.is_admin and role != Role.ADMIN and not others.exists():
        raise Refused("Somebody has to be the administrator. Choose another one first.")
    if role:
        member.role = role
        member.save(update_fields=["role"])
    else:
        member.delete()
    return member


@transaction.atomic
def accept(text, user):
    """Works once. `user` is a function, because a new account is only made when the invitation is good."""
    invitation = Invitation.objects.select_for_update(of=["self"]).find(text).first()
    if invitation is None:
        raise Refused("This invitation has been used, or it's too old.")
    user = user()
    if user.email != invitation.email:
        raise Refused(f"This invitation is for {invitation.email}.")
    Membership.objects.get_or_create(
        organisation=invitation.organisation, user=user, defaults={"role": invitation.role}
    )
    invitation.accepted = timezone.now()
    invitation.save(update_fields=["accepted"])
    return invitation.organisation, user
```

Two of these need the lock from D9. Suppose there are two administrators, and each removes the other at the same moment. Without a lock, both checks say "there's another one", and then there's none. And if somebody presses Join twice, the second one waits for the first, and then finds that the invitation has been used.

`user` is a function, and that looks strange. The new account must not exist if the invitation turns out to be used up. So `accept` makes the account itself, inside its transaction, and only after the check.

The email is sent by a job, `teams/tasks.py`:

```python
from django.conf import settings
from django.core.mail import EmailMessage
from django.tasks import task
from django.template.loader import render_to_string

from .models import Invitation


@task
def send_invitation(pk):
    """The secret is made here, so that it never stands in the table with the jobs."""
    invitation = Invitation.objects.open().select_related("organisation", "invited_by").filter(pk=pk).first()
    if invitation is None:
        return
    link = f"{settings.SITE_URL}/invitation/{invitation.new_text()}/"
    EmailMessage(
        subject=f"Your invitation to {invitation.organisation}",
        body=render_to_string("teams/mail/invitation.txt", {"invitation": invitation, "link": link}),
        to=[invitation.email],
        headers={"Auto-Submitted": "auto-generated"},
    ).send()
```

If the view made the secret and gave it to the job, it would stand in the job table, for every backup to keep. So the job makes it, at the last moment. If the job has to run twice, there's a new secret, and the older email doesn't work. That's fine, because the newest is on top in the mailbox.

:::solution The forms, the pages and the first administrator
`teams/forms.py`:

```python
from django import forms
from django.contrib.auth.forms import SetPasswordMixin
from django.core.exceptions import ValidationError

from accounts.models import User

from .models import Invitation, Role


class InvitationForm(forms.ModelForm):
    class Meta:
        model = Invitation
        fields = ["email", "role"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if self.instance.organisation.memberships.filter(user__email=email).exists():
            raise ValidationError("This person is here already.")
        return email


class RoleForm(forms.Form):
    role = forms.ChoiceField(choices=[*Role.choices, ("", "Remove")], required=False)


class SignUpForm(SetPasswordMixin, forms.ModelForm):
    """The address isn't a field: it's the one that the invitation was sent to."""

    password1, password2 = SetPasswordMixin.create_password_fields()

    class Meta:
        model = User
        fields = ["name"]

    def clean(self):
        self.validate_passwords()
        return super().clean()

    def _post_clean(self):
        super()._post_clean()
        self.validate_password_for_user(self.instance)
```

`teams/views.py`:

```python
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.mixins import UserPassesTestMixin
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.generic import FormView, View

from accounts.models import User

from . import steps
from .forms import InvitationForm, RoleForm, SignUpForm
from .models import Invitation, Membership


class AdminsOnly(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.membership.is_admin


class People(AdminsOnly, FormView):
    template_name = "teams/people.html"
    form_class = InvitationForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        return {**kwargs, "instance": Invitation(organisation=self.request.organisation)}

    def get_context_data(self, **kwargs):
        organisation = self.request.organisation
        members = organisation.memberships.select_related("user")
        rows = [(member, RoleForm(initial={"role": member.role}, auto_id=False)) for member in members]
        return super().get_context_data(rows=rows, invitations=organisation.invitations.open(), **kwargs)

    def form_valid(self, form):
        steps.invite(self.request.organisation, **form.cleaned_data, by=self.request.user)
        messages.success(self.request, f"An invitation is on its way to {form.cleaned_data['email']}.")
        return redirect("teams:people")


class ChangeRole(AdminsOnly, View):
    def post(self, request, pk):
        form = RoleForm(request.POST)
        if not form.is_valid():
            raise Http404
        try:
            member = steps.change(request.organisation, pk, form.cleaned_data["role"])
        except Membership.DoesNotExist:
            raise Http404 from None
        except steps.Refused as reason:
            messages.error(request, str(reason))
        else:
            what = member.get_role_display().lower() if member.pk else "no longer here"
            messages.success(request, f"{member.user} is {what} now.")
        return redirect("desk:list" if member_is(request.user, pk) else "teams:people")


def member_is(user, pk):
    """Whoever changes their own role may not see the page with the people any more."""
    return user.membership.pk == pk


@login_not_required
@never_cache
def accept(request, text):
    invitation = Invitation.objects.find(text).select_related("organisation").first()
    if invitation is None:
        return render(request, "teams/gone.html", status=404)
    known = User.objects.filter(email=invitation.email).exists()
    form = None if known or request.user.is_authenticated else SignUpForm(request.POST or None)
    if form:
        form.instance.email = invitation.email
    if request.method == "POST" and (request.user.is_authenticated or (form and form.is_valid())):
        try:
            organisation, user = steps.accept(text, sign_up(form) if form else lambda: request.user)
        except steps.Refused as reason:
            messages.error(request, str(reason))
            return redirect(request.path)
        if form:
            login(request, user, "accounts.backend.LimitedBackend")
        return redirect(organisation.prefix)
    return render(request, "teams/accept.html", {"invitation": invitation, "form": form, "known": known})


def sign_up(form):
    def make():
        form.set_password_and_save(form.instance)
        return form.instance

    return make
```

`teams/urls.py`:

```python
from django.urls import path

from . import views

app_name = "teams"

urlpatterns = [
    path("people/", views.People.as_view(), name="people"),
    path("people/<int:pk>/", views.ChangeRole.as_view(), name="role"),
    path("invitation/<str:text>/", views.accept, name="accept"),
]
```

`teams/templates/teams/people.html`:

```html
{% extends "desk/base.html" %}

{% block title %}People | {{ block.super }}{% endblock %}

{% block content %}
  <h1>People at {{ request.organisation }}</h1>
  <ul>
    {% for member, form in rows %}
      <li class="card">
        {{ member.user }} ({{ member.user.email }})
        <form method="post" action="{% url 'teams:role' member.pk %}">
          {% csrf_token %}
          <label>Role {{ form.role }}</label>
          <button>Change</button>
        </form>
      </li>
    {% endfor %}
  </ul>
  {% if invitations %}
    <h2>Invited</h2>
    <ul>
      {% for invitation in invitations %}<li>{{ invitation.email }}, {{ invitation.get_role_display|lower }}, until {{ invitation.expires|date:"j M" }}</li>{% endfor %}
    </ul>
  {% endif %}
  <h2>Invite somebody</h2>
  <form method="post">
    {% csrf_token %}
    {{ form.as_div }}
    <button>Invite</button>
  </form>
{% endblock %}
```

`teams/templates/teams/accept.html`:

```html
{% extends "desk/base.html" %}

{% block content %}
  <h1>Welcome to {{ invitation.organisation }}</h1>
  {% if user.is_authenticated and user.email != invitation.email %}
    <p>This invitation is for {{ invitation.email }}, and you're signed in as {{ user.email }}. Sign out first.</p>
  {% elif user.is_authenticated or form %}
    <form method="post">
      {% csrf_token %}
      {% if form %}<p>Your account will be {{ invitation.email }}.</p>{{ form.as_div }}{% endif %}
      <button>Join</button>
    </form>
  {% else %}
    <p>You have an account already: <a href="{% url 'login' %}?next={{ request.path|urlencode }}">sign in</a> to join.</p>
  {% endif %}
{% endblock %}
```

`teams/templates/teams/gone.html`:

```html
{% extends "desk/base.html" %}

{% block content %}
  <h1>This link doesn't work any more</h1>
  <p>It has been used, it's older than a week, or there's a newer one in your mailbox.</p>
{% endblock %}
```

`teams/templates/teams/choose.html`:

```html
{% extends "desk/base.html" %}

{% block content %}
  <h1>Where to?</h1>
  <ul>
    {% for membership in memberships %}
      <li><a href="{{ membership.organisation.prefix }}{{ rest }}">{{ membership.organisation }}</a>, {{ membership.get_role_display|lower }}</li>
    {% empty %}
      <li>You don't belong to any organisation. Ask for an invitation.</li>
    {% endfor %}
  </ul>
{% endblock %}
```

`teams/templates/teams/mail/invitation.txt`:

```text
{% autoescape off %}Hello,

{% if invitation.invited_by %}{{ invitation.invited_by }} invites you{% else %}you're invited{% endif %} to the help desk of {{ invitation.organisation }}.

Join here, within a week:
{{ link }}

If you don't know what this is about, do nothing.
{% endautoescape %}
```

Who invites the first administrator? You do, with `teams/management/commands/new_organisation.py`:

```python
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email, validate_slug
from django.db import IntegrityError, transaction

from teams import steps
from teams.models import Organisation, Role


class Command(BaseCommand):
    help = "Make an organisation, and invite its first administrator."

    def add_arguments(self, parser):
        parser.add_argument("name")
        parser.add_argument("slug", type=str.lower)
        parser.add_argument("email", type=str.lower)

    def handle(self, *args, name, slug, email, **options):
        validate_slug(slug)
        validate_email(email)
        try:
            with transaction.atomic():
                organisation = Organisation.objects.create(name=name, slug=slug)
                steps.invite(organisation, email, Role.ADMIN)
        except IntegrityError:
            raise CommandError(f"There's a {slug} already.") from None
        self.stdout.write(f"{organisation.prefix} is ready, and {email} is invited.")
```
:::

## Step 5: the second lock

Now the part that catches the forgotten filter. PostgreSQL can check a rule for **every row that's read or written**. It's called row level security. You write the rule once, and it counts for every query, also for one that somebody types by hand.

The rule needs to know which organisation it is. For this, a connection can carry settings of its own, with any name that has a dot in it. `teams/current.py`:

```python
"""Which organisation are we working for right now? PostgreSQL has to know, or it shows no rows at all."""

from contextlib import contextmanager

from django.db import connection
from django.urls import get_script_prefix, set_script_prefix


def enter(organisation_id):
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('desk.organisation', %s, false)", [str(organisation_id)])
    connection.organisation = organisation_id  # remembered here, to know whether there's anything to leave


def leave():
    if getattr(connection, "organisation", "") and connection.connection is not None:
        enter("")


def forget(raw_connection):
    """The pool calls this before it lends a connection to somebody else."""
    raw_connection.execute("RESET desk.organisation")
    raw_connection.commit()


@contextmanager
def inside(organisation):
    """For jobs and commands: work for one organisation, with addresses that lead there."""
    before, prefix = getattr(connection, "organisation", ""), get_script_prefix()
    enter(organisation.pk)
    set_script_prefix(organisation.prefix)
    try:
        yield
    finally:
        set_script_prefix(prefix)
        if not connection.needs_rollback:  # after an error, PostgreSQL takes it back by itself
            enter(before)
```

`forget` is for the pool from D16. Connections are lent to one request after another, and a setting stays on the connection. If a request crashes in a way that nobody thought of, the next one must not start as Acme. So the pool wipes the setting before it lends the connection to anyone else.

Now the rules, `desk/migrations/0015_fence.py`:

```python
from django.db import migrations

ROLE = """
DO $$ BEGIN
    CREATE ROLE desk_app NOLOGIN;
EXCEPTION WHEN duplicate_object THEN NULL;  -- another database on this server has it already
END $$;
GRANT USAGE ON SCHEMA public TO desk_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO desk_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO desk_app;
"""
NO_ROLE = """
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM desk_app;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM desk_app;
REVOKE USAGE ON SCHEMA public FROM desk_app;
"""
RULES = {
    "desk_ticket": "organisation_id = nullif(current_setting('desk.organisation', true), '')::bigint",
    # The tickets in this question are behind the fence, too
    "desk_reply": "EXISTS (SELECT FROM desk_ticket WHERE desk_ticket.id = ticket_id)",
    "desk_attachment": "EXISTS (SELECT FROM desk_ticket WHERE desk_ticket.id = ticket_id)",
    "desk_event": "EXISTS (SELECT FROM desk_ticket WHERE desk_ticket.id = ticket_id)",
}


def fence(table, rule):
    return migrations.RunSQL(
        f"CREATE POLICY own_organisation ON {table} USING ({rule});"
        f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;",
        f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY; DROP POLICY own_organisation ON {table};",
    )


class Migration(migrations.Migration):
    dependencies = [("desk", "0014_summary_organisation"), ("accounts", "0004_no_more_is_agent")]

    operations = [
        migrations.RunSQL(ROLE, NO_ROLE),
        *[fence(table, rule) for table, rule in RULES.items()],
    ]
```

Read the first rule as "show this row if its organisation is the one in the setting". If nobody has set anything, `current_setting` gives nothing. A comparison with nothing is never true, so there are **no rows at all**. That's "towards less" again.

But there's a catch, and many who use row security fall for it: **the owner of a table doesn't have to obey its rules**. Neither does a superuser. And until now, Emberdesk does everything as the owner. So the migration makes a second role, `desk_app`. It can read and write rows, but it owns nothing. The site gives up its power when it connects, in `config/settings.py`:

```diff
--- a/config/settings.py
+++ b/config/settings.py
@@ -1 +1,2 @@
+import sys
 from pathlib import Path
@@ -4,2 +5,4 @@
 
+from teams.current import forget
+
 from .env import Env
@@ -13,3 +16,10 @@
 DATABASES = {"default": env.database("DATABASE_URL")}
-DATABASES["default"]["OPTIONS"] = {"pool": {"min_size": 1, "max_size": 10, "timeout": 20}}
+DATABASES["default"]["OPTIONS"] = {"pool": {"min_size": 1, "max_size": 10, "timeout": 20, "reset": forget}}
+# These change tables, or need the rows of all organisations. Everything else runs behind the fence
+AS_OWNER = {
+    *("migrate", "makemigrations", "sqlmigrate", "createcachetable", "check", "test"),
+    *("clean_files", "fill"),
+}
+if not AS_OWNER.intersection(sys.argv[1:2]):
+    DATABASES["default"]["OPTIONS"]["options"] = "-c role=desk_app"
 FILES_ROOT = env.text("FILES_ROOT", default=str(BASE_DIR / "private-files"))
@@ -47,2 +57,3 @@
     "django.contrib.auth.middleware.AuthenticationMiddleware",
+    "teams.middleware.OrganisationMiddleware",
     "django.contrib.auth.middleware.LoginRequiredMiddleware",
@@ -88,3 +99,3 @@
 USE_TZ = True
-STATIC_URL = "static/"
+STATIC_URL = "/static/"  # the same for all organisations
 STATIC_ROOT = BASE_DIR / "static-files"
```

`role=desk_app` makes PostgreSQL change the role as soon as the connection is open. Django has its own option for this, `assume_role`. With Django 6.1.4 and a pool it didn't work when I tried it: every request waited for a connection until the time was up. The option above works with and without a pool.

> [!WARNING]
> Look at `clean_files` in that list. It deletes the files that no row points to (D11). Behind the fence, without an organisation, it sees **no rows**. So it would take every file of every customer for lost, and delete them all. When you hide rows from a program, always ask what it concludes from **not** finding something.

The fence protects you from a forgotten filter. It doesn't protect you from somebody who can run their own SQL, since they could change the setting. Against that you have the parameters from D9 and D13.

Try it. With `practice_people` and one more organisation in the database:

```python
>>> from desk.models import Ticket
>>> from teams.current import enter
>>> from teams.models import Organisation
>>> Ticket.objects.count()
0
>>> enter(Organisation.objects.get(slug="home").pk)
>>> Ticket.objects.count()
2
>>> enter(Organisation.objects.get(slug="acme").pk)
>>> Ticket.objects.all()
<TicketQuerySet []>
>>> Ticket.objects.filter(title="Salary letter").delete()
(0, {})
```

`Ticket.objects.all()`, without any filter, and nothing of the others comes out.

The admin from D8 has no organisation either, so its page with the tickets is empty now. I'd leave it like that. You run the service, but the tickets are your customers' business. For the rare case, there's the owner's way in: `psql`.

### What does it cost?

Measure it, with the million tickets from D15. The first try was a bad surprise:

```text
page                                        ms  queries  slowest
agent0 /                                    19        7        4
agent0 /?page=90                            50        7       28
agent0 /board/                              51       10       11
user0 /                                     34        7       11
agent0 /?q=projector+E-4242                563        7      396
agent0 /?q=printer                          27        7       13
agent0 /numbers/                             9        6        1
```

Everything is as quick as before, except for one search: 563 ms instead of 33. The index from D15 isn't used any more. Why?

PostgreSQL wants to be sure that nothing gets through the fence. Imagine a function that fails with the message "can't handle the word 'fired'". If it ran on **all** rows first, the error message would tell you something about a row that you may not see. So behind a fence, PostgreSQL checks the rule first, and only then calls functions that it doesn't know to be harmless. An index on such a function is no use then. `=` and `<` on numbers are marked as harmless, or **leakproof**. The search operator `@@` isn't.

Is it harmless? It says yes or no, and it doesn't put any content into an error message. I think so, and then you can say so. `desk/migrations/0016_quick_search_behind_the_fence.py`:

```python
from django.db import migrations


class Migration(migrations.Migration):
    """Behind a fence, PostgreSQL uses an index only for functions that can't give a row away by an error
    message. `@@` only ever says yes or no, but nobody has written that down. Needs a superuser."""

    dependencies = [("desk", "0015_fence")]

    operations = [
        migrations.RunSQL(
            "ALTER FUNCTION ts_match_vq(tsvector, tsquery) LEAKPROOF",
            "ALTER FUNCTION ts_match_vq(tsvector, tsquery) NOT LEAKPROOF",
        )
    ]
```

```text
agent0 /?q=projector+E-4242                 36        7       11
```

It counts for the whole database, and only a superuser may do it. In your Docker setup you're one. With a rented database you often aren't. Then leave this migration out, and live with half a second for such a search. Never mark a function as leakproof only because it's faster. Somebody has to have thought about it.

## Step 6: knock on every door

Tests for each view are good. But the view that somebody forgets to test is the one with the hole. So this test asks Django for **all** the addresses that exist, and tries each one. `teams/tests/test_walk.py`:

```python
import re

from django.test import TestCase
from django.urls import get_resolver

from api.models import Token
from desk.models import Attachment, Reply, Ticket
from teams.models import Invitation, Membership

from .base import TwoTeams

OUTSIDE = ("admin/", "accounts/", "health/", "invitation/", "api/v1/schema", "api/v1/docs")


def all_routes(patterns, before=""):
    for pattern in patterns:
        route = before + str(pattern.pattern)
        if hasattr(pattern, "url_patterns"):
            yield from all_routes(pattern.url_patterns, route)
        elif not route.startswith(OUTSIDE):
            yield route


class WalkTests(TwoTeams, TestCase):
    """Mallory runs Acme's desk. She tries every address of this site with the numbers of Home's things."""

    def setUp(self):
        self.make_teams()
        note = self.printer.replies.get()
        file = Attachment.objects.create(
            ticket=self.printer, reply=note, file="x", name="plan.pdf", kind="application/pdf", size=1
        )
        token, _ = Token.objects.issue(self.boss, "Secret plan")
        self.numbers = {
            "tickets/": self.printer.pk,
            "files/": file.pk,
            "tokens/": token.pk,
            "people/": self.ada.membership.pk,
        }
        self.before = self.state()

    def state(self):
        models = (Ticket, Reply, Attachment, Membership, Invitation, Token)
        return [list(model.objects.order_by("pk").values()) for model in models]

    def addresses(self):
        for route in all_routes(get_resolver().url_patterns):
            route = route.replace("^", "").replace("$", "").replace("\\Z", "").replace("\\.", ".")
            start = next((number for start, number in self.numbers.items() if start in route), None)
            address = re.sub(r"<int:pk>|\(\?P<pk>[^)]*\)", str(start), route)
            if "format" in address:  # the same page again, with an ending such as .json
                continue
            self.assertNotRegex(address, r"[<(]|None", f"Tell this test what to put into {route}")
            yield route, address

    def visit(self, address, **headers):
        for method in ("get", "post", "put", "patch", "delete"):
            data = {"to": "open", "seen": "new", "text": "x", "role": "admin"}
            kind = {} if method in ("get", "post") and not headers else {"content_type": "application/json"}
            yield method, getattr(self.client, method)(address, data, headers=headers, **kind)

    def test_through_the_front_door_of_the_other_organisation(self):
        self.client.force_login(self.mallory)
        for route, address in self.addresses():
            if not route.startswith("api/"):
                for method, answer in self.visit(f"/o/home/{address}"):
                    with self.subTest(route, method=method):
                        self.assertEqual(answer.status_code, 404)
        self.assertEqual(self.state(), self.before)

    def test_with_the_right_door_and_the_wrong_numbers(self):
        self.client.force_login(self.mallory)
        walked = 0
        for route, address in self.addresses():
            if "pk" in route and not route.startswith("api/"):
                for method, answer in self.visit(f"/o/acme/{address}"):
                    with self.subTest(route, method=method):
                        self.assertIn(answer.status_code, {404, 405})
                        walked += answer.status_code == 404
        self.assertGreaterEqual(walked, 6)
        self.assertEqual(self.state(), self.before)

    def test_no_page_shows_anything_of_the_others(self):
        self.client.force_login(self.mallory)
        for route, address in self.addresses():
            if "pk" not in route and not route.startswith("api/") and "news" not in route:
                with self.subTest(route):
                    answer = self.client.get(f"/o/acme/{address}")
                    self.assertIn(answer.status_code, {200, 405})
                    for secret in (self.printer.title, "Secret plan", "ada@example.org", "plan.pdf"):
                        self.assertNotIn(secret, answer.text)

    def test_with_a_token(self):
        _, text = Token.objects.issue(self.mallory, "acme", can_write=True)
        for route, address in self.addresses():
            if route.startswith("api/") and "pk" in route:
                for method, answer in self.visit(f"/{address}", Authorization=f"Bearer {text}"):
                    with self.subTest(route, method=method):
                        self.assertIn(answer.status_code, {404, 405})
        found = self.client.get("/api/v1/tickets/", headers={"Authorization": f"Bearer {text}"})
        self.assertEqual(found.json()["results"], [])
```

Mallory is the administrator of Acme, so she may do everything there. She tries each address in two ways: as `/o/home/…`, where she doesn't belong, and as `/o/acme/…` with the numbers of things from home. The answer has to be 404 each time. And afterwards, **nothing may have changed** in the tables.

When somebody adds an address with a new kind of number, the test fails with "Tell this test what to put into …". So nobody can forget it. The list `OUTSIDE` is short, and you can read it in a review.

These tests run through both locks. If one fails, the other hides it. So the fence gets its own tests, which go past the first lock on purpose. `teams/tests/test_fence.py`, with `teams/tests/base.py`:

```python
from contextlib import contextmanager

from django.db import connection, transaction

from desk import steps
from desk.tests.base import People
from teams.models import Organisation, Role


class TwoTeams(People):
    """Home as before, and next to it Acme, with Mallory as its administrator and Carl as a customer."""

    def make_teams(self):
        self.make_people()
        self.acme = Organisation.objects.create(name="Acme", slug="acme")
        self.mallory = self.person("mallory", Role.ADMIN, self.acme)
        self.carl = self.person("carl", Role.CUSTOMER, self.acme)
        self.boss = self.person("boss", Role.ADMIN)
        self.printer = self.ticket()
        steps.reply(self.printer.pk, "Secret plan", by=self.ada)


@contextmanager
def fenced():
    """The tests own the tables, and owners can look over any fence. In here, they're the site."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL ROLE desk_app")
        yield
        cursor.execute("RESET ROLE")
```

```python
from django.db import ProgrammingError, connection
from django.test import TestCase

from desk.models import Event, Reply, Ticket
from teams.current import enter, inside, leave

from .base import TwoTeams, fenced


class FenceTests(TwoTeams, TestCase):
    """What the database does when the code forgets to ask for the right organisation."""

    def setUp(self):
        self.make_teams()
        self.addCleanup(leave)

    def everything(self):
        return [model.objects.count() for model in (Ticket, Reply, Event)]

    def test_only_the_rows_of_this_organisation(self):
        with fenced():
            with inside(self.home):
                self.assertEqual(self.everything(), [1, 1, 1])
            with inside(self.acme):
                self.assertEqual(self.everything(), [0, 0, 0])

    def test_nobody_said_which_organisation(self):
        with fenced():
            self.assertEqual(self.everything(), [0, 0, 0])

    def test_nothing_can_be_changed_through_the_fence(self):
        with fenced(), inside(self.acme):
            self.assertEqual(Ticket.objects.filter(pk=self.printer.pk).update(title="Mine"), 0)
            self.assertEqual(Reply.objects.all().delete()[0], 0)

    def test_nothing_can_be_put_behind_the_fence(self):
        with self.assertRaisesMessage(ProgrammingError, "row-level security"):  # noqa: SIM117
            with fenced(), inside(self.acme):
                Ticket.objects.create(
                    organisation=self.home, requester=self.carl, title="Hello", description="From outside"
                )

    def test_every_table_with_an_organisation_or_a_ticket_is_fenced(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT c.relname FROM pg_class c JOIN pg_attribute a ON a.attrelid = c.oid"
                " WHERE c.relkind = 'r' AND NOT c.relrowsecurity"
                " AND a.attname IN ('organisation_id', 'ticket_id')"
            )
            open_tables = {name for (name,) in cursor.fetchall()}
        # These say who belongs where. They're asked before we know the organisation
        self.assertEqual(open_tables, {"teams_membership", "teams_invitation", "api_token", "desk_summary"})

    def test_inside_goes_back_to_where_it_was(self):
        enter(self.acme.pk)
        with inside(self.home):
            pass
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_setting('desk.organisation')")
            self.assertEqual(cursor.fetchone()[0], str(self.acme.pk))
```

`test_every_table_with_an_organisation_or_a_ticket_is_fenced` asks PostgreSQL itself. Next year's new table is in there as well.

:::solution The tests for people and invitations
`teams/tests/test_people.py`:

```python
import re
from datetime import timedelta
from io import StringIO

from django.core import mail
from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from api.models import Token
from jobs.models import Job
from jobs.worker import work_off
from teams import steps
from teams.models import Invitation, Role

from .base import TwoTeams


class InvitationTests(TwoTeams, TestCase):
    def setUp(self):
        self.make_teams()

    def invite(self, email="new@example.org", role=Role.AGENT):
        self.client.force_login(self.boss)
        self.client.post("/o/home/people/", {"email": email, "role": role})
        self.client.logout()
        return self.link()

    def link(self):
        work_off()
        return re.search(r"http://127.0.0.1:8000(/invitation/\S+)", mail.outbox[-1].body)[1]

    def sign_up(self, link, password="ember-in-the-dark"):  # noqa: S107
        data = {"name": "Newton", "password1": password, "password2": password}
        return self.client.post(link, data)

    def test_from_the_invitation_to_the_first_page(self):
        link = self.invite("New@Example.org")
        self.assertRedirects(self.sign_up(link), "/o/home/")
        user = User.objects.get(email="new@example.org")
        self.assertEqual([(m.organisation, m.role) for m in user.memberships.all()], [(self.home, "agent")])

    def test_it_works_once(self):
        link = self.invite()
        self.sign_up(link)
        self.client.logout()
        self.assertEqual(self.sign_up(link).status_code, 404)

    def test_it_ends_after_a_week(self):
        link = self.invite()
        Invitation.objects.update(expires=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.client.get(link).status_code, 404)

    def test_a_second_one_replaces_the_first(self):
        old, new = self.invite(), self.invite(role=Role.CUSTOMER)
        self.assertEqual((self.client.get(old).status_code, self.client.get(new).status_code), (404, 200))
        self.assertEqual(Invitation.objects.get().role, "customer")

    def test_somebody_who_has_an_account(self):
        link = self.invite("carl@example.org")
        self.assertContains(self.client.get(link), "You have an account already")
        self.assertEqual(self.sign_up(link).status_code, 200)  # no second account, and no new password
        self.client.force_login(self.carl)
        self.assertRedirects(self.client.post(link), "/o/home/")
        self.assertEqual({m.role for m in self.carl.memberships.all()}, {"customer", "agent"})
        self.assertContains(self.client.get("/"), "Where to?")

    def test_a_link_that_was_passed_on(self):
        link = self.invite()
        self.client.force_login(self.mallory)
        self.assertContains(self.client.post(link, follow=True), "This invitation is for new@example.org")
        self.assertEqual(self.mallory.memberships.count(), 1)

    def test_a_weak_password_uses_nothing_up(self):
        link = self.invite()
        self.assertEqual(self.sign_up(link, "12345678").status_code, 200)
        self.assertRedirects(self.sign_up(link), "/o/home/")

    def test_the_secret_is_only_in_the_email(self):
        text = self.invite().split("/")[2]
        self.assertFalse(Invitation.objects.filter(hash=text).exists())
        self.assertNotIn(text, str(list(Job.objects.values())))

    def test_a_new_organisation(self):
        call_command("new_organisation", "Cinder & Co", "cinder", "boss@cinder.example", stdout=StringIO())
        self.assertRedirects(self.sign_up(self.link()), "/o/cinder/")
        self.assertEqual(self.client.get("/o/cinder/people/").status_code, 200)
        with self.assertRaises(CommandError):
            call_command("new_organisation", "Again", "cinder", "x@cinder.example")


class RoleTests(TwoTeams, TestCase):
    def setUp(self):
        self.make_teams()

    def test_the_last_administrator_stays(self):
        for role in ("agent", ""):
            with self.assertRaises(steps.Refused):
                steps.change(self.home, self.boss.membership.pk, role)
        steps.change(self.home, self.grace.membership.pk, "admin")
        steps.change(self.home, self.boss.membership.pk, "")
        self.assertFalse(self.boss.memberships.exists())

    def test_only_administrators_see_the_people(self):
        for user, status in ((self.ada, 403), (self.grace, 403), (self.boss, 200)):
            self.client.force_login(user)
            self.assertEqual(self.client.get("/o/home/people/").status_code, status)

    def test_whoever_is_removed_is_out_at_once(self):
        _, text = Token.objects.issue(self.grace, "script")
        self.client.force_login(self.grace)
        bearer = {"Authorization": f"Bearer {text}"}
        self.assertEqual(self.client.get("/o/home/board/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/tickets/", headers=bearer).status_code, 200)
        steps.change(self.home, self.grace.membership.pk, "")
        self.assertEqual(self.client.get("/o/home/board/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/tickets/", headers=bearer).status_code, 401)

    def test_agent_here_and_customer_there(self):
        self.grace.memberships.create(organisation=self.acme, role=Role.CUSTOMER)
        self.client.force_login(self.grace)
        self.assertEqual(self.client.get("/o/home/board/").status_code, 200)
        self.assertEqual(self.client.get("/o/acme/board/").status_code, 403)


class AddressTests(TwoTeams, TestCase):
    def setUp(self):
        self.make_teams()

    def test_old_addresses_still_work(self):
        self.client.force_login(self.ada)
        old = f"/tickets/{self.printer.pk}/"
        self.assertRedirects(self.client.get(old), f"/o/home{old}")

    def test_an_unknown_organisation_looks_like_a_foreign_one(self):
        self.client.force_login(self.ada)
        for slug in ("acme", "nobody"):
            self.assertEqual(self.client.get(f"/o/{slug}/").status_code, 404)
        self.client.logout()
        for slug in ("acme", "nobody"):
            answer = self.client.get(f"/o/{slug}/")
            self.assertRedirects(answer, f"/o/{slug}/accounts/login/?next=/o/{slug}/")
```

The older tests need a person with a membership instead of `is_agent=True`, and addresses that start with `/o/home`. `desk/tests/base.py`:

```diff
--- a/desk/tests/base.py
+++ b/desk/tests/base.py
@@ -1,2 +1,3 @@
 from django.contrib.auth import get_user_model
+from django.urls import get_script_prefix, set_script_prefix
 
@@ -4,2 +5,3 @@
 from desk.models import Ticket
+from teams.models import Role, home
 
@@ -10,7 +12,14 @@
     def make_people(self):
-        make = get_user_model().objects.create_user
-        self.ada = make("ada@example.org", name="Ada")
-        self.eve = make("eve@example.org", name="Eve")
-        self.grace = make("grace@example.org", name="Grace", is_agent=True)
-        self.linus = make("linus@example.org", name="Linus", is_agent=True)
+        self.home = home()
+        self.ada = self.person("ada", Role.CUSTOMER)
+        self.eve = self.person("eve", Role.CUSTOMER)
+        self.grace = self.person("grace", Role.AGENT)
+        self.linus = self.person("linus", Role.AGENT)
+        self.addCleanup(set_script_prefix, get_script_prefix())
+        set_script_prefix(self.home.prefix)  # reverse() gives addresses inside this organisation
+
+    def person(self, name, role, organisation=None):
+        user = get_user_model().objects.create_user(f"{name}@example.org", name=name.title())
+        user.membership = user.memberships.create(organisation=organisation or self.home, role=role)
+        return user
```

```diff
--- a/desk/tests/test_mail.py
+++ b/desk/tests/test_mail.py
@@ -33,3 +33,3 @@
         )
-        self.assertIn(f"http://127.0.0.1:8000/tickets/{self.printer.pk}/", mail.outbox[0].body)
+        self.assertIn(f"http://127.0.0.1:8000/o/home/tickets/{self.printer.pk}/", mail.outbox[0].body)
--- a/desk/tests/test_pages.py
+++ b/desk/tests/test_pages.py
@@ -89,3 +89,3 @@
             self.ticket(f"Ticket {number}")
-        with self.assertNumQueries(7):  # session, user, counts, four columns
+        with self.assertNumQueries(10):  # session, user, member, enter, counts, four columns, leave
             response = self.client.get(reverse("desk:board"))
--- a/desk/tests/test_tickets.py
+++ b/desk/tests/test_tickets.py
@@ -35,3 +35,3 @@
             self.ticket(f"Ticket {number}")
-        with self.assertNumQueries(4):  # session, user, how many, tickets
+        with self.assertNumQueries(7):  # session, user, member, enter, how many, tickets, leave
             self.client.get(reverse("desk:list"))
```

And the tools from the earlier lessons:

```diff
--- a/attack.py
+++ b/attack.py
@@ -15,2 +15,3 @@
 
+DESK = "/o/home"  # Eve's organisation
 EVE = ("eve@example.org", "ember-in-the-dark")
@@ -49,2 +50,4 @@
         """GET, or POST when there's data. Gives (status, headers, text)."""
+        if not path.startswith(DESK):
+            path = DESK + path
         if data is not None:
@@ -116,3 +119,3 @@
     text = eve.open(eve.new_ticket(files=page))[2]
-    file = re.search(r'href="(/files/\d+/)"', text)
+    file = re.search(r'href="([\w/]*/files/\d+/)"', text)
     if file:
--- a/busy.py
+++ b/busy.py
@@ -25,3 +25,7 @@
 
+from teams.current import enter  # noqa: E402
+from teams.models import home  # noqa: E402
+
 SITE = os.environ.get("SITE", "http://127.0.0.1:8000")
+DESK = "/o/home"
 TOKEN = "t" * 32
@@ -39,3 +43,3 @@
     headers = {"Cookie": cookie, "X-CSRFToken": TOKEN, "Origin": SITE}
-    request = urllib.request.Request(SITE + address, data, headers)
+    request = urllib.request.Request(SITE + DESK + address, data, headers)
     try:
@@ -71,6 +75,7 @@
     people = get_user_model().objects
-    customer = people.filter(is_agent=False).first()
+    enter(home().pk)
+    customer = people.filter(memberships__role="customer").first()
     tickets = list(customer.tickets.exclude(status="closed").values_list("pk", flat=True)[:50])
     stop, seen = threading.Event(), []
-    job = (cookies(people.filter(is_agent=True).first()), cookies(customer), tickets, stop, seen)
+    job = (cookies(people.filter(memberships__role="agent").first()), cookies(customer), tickets, stop, seen)
     connection.close()
--- a/crowd.py
+++ b/crowd.py
@@ -18,2 +18,3 @@
 from desk.live import tell  # noqa: E402
+from teams.models import home  # noqa: E402
 
@@ -22,3 +23,3 @@
     reader, writer = await asyncio.open_connection(host, port)
-    writer.write(f"GET /board/news/ HTTP/1.1\r\nHost: {host}\r\nCookie: {cookie}\r\n\r\n".encode())
+    writer.write(f"GET /o/home/board/news/ HTTP/1.1\r\nHost: {host}\r\nCookie: {cookie}\r\n\r\n".encode())
     async for line in reader:
@@ -35,3 +36,4 @@
 async def main(number, port=8000, host="127.0.0.1"):
-    agent = await get_user_model().objects.filter(is_agent=True).afirst()
+    desk = await asyncio.to_thread(home)
+    agent = await get_user_model().objects.filter(memberships__role="agent").afirst()
     client = Client()
@@ -49,3 +51,3 @@
     start = time.perf_counter()
-    await asyncio.to_thread(tell, "board")
+    await asyncio.to_thread(tell, f"board-{desk.pk}")
     saved = time.perf_counter()
--- a/desk/management/commands/practice_people.py
+++ b/desk/management/commands/practice_people.py
@@ -6,2 +6,4 @@
 from desk.models import Ticket
+from teams.current import inside
+from teams.models import Role, home
 
@@ -13,9 +15,15 @@
     """Eve, whose account the attacker has, and Ada and Grace, who are attacked."""
-    make = get_user_model().objects.create_user
+
+    def make(email, password, name, role=Role.CUSTOMER):
+        user = get_user_model().objects.create_user(email, password, name=name)
+        user.membership = user.memberships.create(organisation=home(), role=role)
+        return user
+
     ada = make("ada@example.org", ADAS_PASSWORD, name="Ada")
-    grace = make("grace@example.org", PASSWORD, name="Grace", is_agent=True)
+    grace = make("grace@example.org", PASSWORD, name="Grace", role=Role.AGENT)
     eve = make("eve@example.org", PASSWORD, name="Eve")
-    steps.send(Ticket(title="Salary letter", description="I got somebody else's letter.", requester=ada))
-    ticket = steps.send(Ticket(title="My badge", description="It doesn't open the door.", requester=eve))
-    steps.reply(ticket.pk, "Please ask security about her first.", by=grace, internal=True)
+    with inside(home()):
+        steps.send(Ticket(title="Salary letter", description="I got somebody else's letter.", requester=ada))
+        ticket = steps.send(Ticket(title="My badge", description="It doesn't open the door.", requester=eve))
+        steps.reply(ticket.pk, "Please ask security about her first.", by=grace, internal=True)
--- a/desk/management/commands/measure.py
+++ b/desk/management/commands/measure.py
@@ -7,2 +7,3 @@
 
+DESK = "/o/home"
 PAGES = [
@@ -26,3 +27,3 @@
             client.force_login(get_user_model().objects.get(email=email))
-            best = min(self.once(client, path) for _ in range(3))
+            best = min(self.once(client, DESK + path) for _ in range(3))
             total, number, slowest, status = best
--- a/desk/management/commands/fill.py
+++ b/desk/management/commands/fill.py
@@ -5,3 +5,3 @@
 
-from teams.models import home
+from teams.models import Membership, Role, home
 
@@ -74,5 +74,8 @@
         agents = users.bulk_create(
-            users.model(email=f"agent{n}@example.org", name=f"Agent {n}", password=password, is_agent=True)
+            users.model(email=f"agent{n}@example.org", name=f"Agent {n}", password=password)
             for n in range(20)
         )
+        members = [Membership(organisation=home(), user=user) for user in people]
+        members += [Membership(organisation=home(), user=user, role=Role.AGENT) for user in agents]
+        Membership.objects.bulk_create(members)
         with connection.cursor() as cursor:
```
:::

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 124 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
............................................................................................................................
----------------------------------------------------------------------
Ran 124 tests in 15.917s

OK
Destroying test database for alias 'default'...
```

And the attacks from D13, against the running site:

```text
$ uv run python attack.py http://127.0.0.1:8000
held read others tickets
held ask the database
held read internal notes
held take a ticket
held plant a script
held upload a page
held forge a form
held borrow the address
held frame the site
held guess a password

0 of 10 attacks worked
```

## Step 7: bring it to the server

Go through the questions from D17. Does the old code live with the new database?

- It connects as the owner, so the fence doesn't exist for it. Good.
- It still reads `is_agent`, and the column is still there. Good. A role that somebody changes in the new version doesn't reach the old one.
- Its jobs have no organisation. `tell_about_reply(pk)` without a second value means the first organisation. That was the only one then, so it's right.

`ENABLE ROW LEVEL SECURITY` needs the table for itself, but only for a moment. On the database with the million tickets, all the migrations of this lesson together took less than 3 seconds. So `deploy.sh` from D18 can do it as always.

Drop the column `is_agent` with a small migration in the **next** version, when no old code is left.

## How it works

Follow one request, `GET /o/acme/tickets/5/`:

1. The session says who you are.
2. The middleware takes off `/o/acme`, and looks for your membership. None? 404.
3. It writes the number of the organisation onto the connection to PostgreSQL.
4. Django finds the view for `/tickets/5/`. The view asks for `visible_to(user)`: the first lock.
5. PostgreSQL adds its own rule to that query: the second lock.
6. The page is written, and all of its links start with `/o/acme/`.
7. The middleware wipes the connection.

For a stranger to see a ticket, two independent things have to go wrong at once. That's called **defence in depth**. It only counts if the locks really are independent. If the rule in PostgreSQL trusted a value that comes from the same broken view, you'd have one lock with two names.

## Practice

**1.** Two of Acme's agents say that the site is slow, and it's fine for everyone else. How could one organisation make trouble for the others, and what could you do?

:::answer
They share the processes, the connections, the job queue and the disk. Somebody who sends 100,000 emails keeps the worker busy, and the emails of all the others wait. That's called a **noisy neighbour**. Give each organisation limits: requests per minute as in D13, tickets per day, megabytes of files. And let the worker take turns between organisations, instead of simply taking the oldest job.
:::

**2.** Why does `test_nothing_can_be_put_behind_the_fence` exist? Isn't it enough that nobody can read across the fence?

:::answer
Somebody could write a ticket with a dangerous link into another organisation's board, and it would look as if it came from one of their own people. In PostgreSQL, a policy with only `USING` counts for new rows, too. If you write separate rules for reading and writing, `WITH CHECK` is the one for writing, and then it's easy to forget.
:::

**3.** An agent of Acme leaves in anger. The administrator removes them. List everything that must stop working, and check it.

:::answer
The pages: the membership is read again for each request, so with the next click. The tokens of the API: the membership of the owner is checked each time, too. The morning emails go by membership. Open pages with live updates stay connected for ten minutes at most (D16), and all they learn is "something has changed". Invitations that this person has sent still work, and that's probably right, but look at the list. `test_whoever_is_removed_is_out_at_once` checks the first two.
:::

> [!PROJECT]
> **Take your data with you.** Acme wants a copy of everything that belongs to them. In many countries the law gives them the right to it. Write `manage.py export_organisation acme acme.zip`. The ZIP file has one file for each table, in a format that other programs can read, and all the attachments. No secrets: no hashes of passwords or tokens. The names of the attachments came from strangers, so be careful with them. It has to be one consistent picture, even if people are working meanwhile. And a test has to fail when somebody adds a table and forgets the export.

:::hint
JSON Lines has one JSON object per line, so you never need the whole table in memory. `model._meta.concrete_fields` tells you the columns, and `apps.get_models()` the tables. For one consistent picture, use a transaction with `REPEATABLE READ`. Let the export run `inside()` the organisation, and the fence checks your work.
:::

:::solution Project solution
`teams/export.py`:

```python
"""Everything that belongs to one organisation, in a ZIP file that other programs can read."""

import json
import shutil
import zipfile

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q

# How each table leads to its organisation
TABLES = {
    "teams.Membership": "organisation",
    "teams.Invitation": "organisation",
    "api.Token": "organisation",
    "desk.Ticket": "organisation",
    "desk.Reply": "ticket__organisation",
    "desk.Attachment": "ticket__organisation",
    "desk.Event": "ticket__organisation",
    "desk.Summary": "organisation",
}
SECRET = {"hash"}


def columns(model):
    return [
        field.attname
        for field in model._meta.concrete_fields
        if not field.generated and field.name not in SECRET
    ]


def export(organisation, target):
    """Work inside() the organisation when you call this, so that the fence checks every table again."""
    people = set()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for label, path in TABLES.items():
            model = apps.get_model(label)
            links = [f.attname for f in model._meta.concrete_fields if f.related_model is get_user_model()]
            rows = model.objects.filter(Q((path, organisation))).order_by("pk").values(*columns(model))
            with archive.open(f"{label.lower()}.jsonl", "w", force_zip64=True) as file:
                for row in rows.iterator():
                    people.update(row[name] for name in links)
                    file.write(line(row))
        # Only the names of the others. Their passwords and their other organisations are none of our business
        with archive.open("people.jsonl", "w") as file:
            for row in get_user_model().objects.filter(pk__in=people - {None}).values("id", "email", "name"):
                file.write(line(row))
        attachments = apps.get_model("desk.Attachment").objects.filter(ticket__organisation=organisation)
        for attachment in attachments.iterator():
            # Its number, not its name: somebody else chose the name, and it could be "../../.bashrc"
            with (
                archive.open(f"files/{attachment.pk}", "w", force_zip64=True) as copy,
                attachment.file.open() as file,
            ):
                shutil.copyfileobj(file, copy)


def line(row):
    return json.dumps(row, cls=DjangoJSONEncoder, ensure_ascii=False).encode() + b"\n"
```

`teams/management/commands/export_organisation.py`:

```python
import os
from contextlib import contextmanager
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from teams.current import inside
from teams.export import export
from teams.models import Organisation


@contextmanager
def one_moment():
    """All tables as they are right now, even if somebody writes a reply meanwhile."""
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        yield


class Command(BaseCommand):
    help = "Write everything that belongs to one organisation into a ZIP file."

    def add_arguments(self, parser):
        parser.add_argument("slug")
        parser.add_argument("file", type=Path)

    def handle(self, *args, slug, file, **options):
        organisation = Organisation.objects.filter(slug=slug).first()
        if organisation is None:
            raise CommandError(f"There's no {slug}.")
        part = file.with_name(file.name + ".part")
        try:
            owner_only = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with open(owner_only, "wb") as target, one_moment(), inside(organisation):
                export(organisation, target)
            part.rename(file)
        except FileExistsError:
            raise CommandError(f"{part} exists. Is another export running?") from None
        except BaseException:
            part.unlink(missing_ok=True)
            raise
        self.stdout.write(f"{file}: {file.stat().st_size:,} bytes")
```

`teams/tests/test_export.py`:

```python
import io
import json
import zipfile

from django.apps import apps
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from api.models import Token
from desk import steps
from desk.models import Ticket
from teams.current import inside
from teams.export import TABLES, export
from teams.models import Organisation

from .base import TwoTeams, fenced


class ExportTests(TwoTeams, TestCase):
    def setUp(self):
        self.make_teams()
        self.ours = steps.send(
            Ticket(title="Acme's ticket", description="Ours", requester=self.carl),
            files=[SimpleUploadedFile("../../notes.txt", b"take me with you", "text/plain")],
        )

    def open(self, organisation):
        target = io.BytesIO()
        with fenced(), inside(organisation):
            export(organisation, target)
        return zipfile.ZipFile(target)

    def rows(self, archive, name):
        return [json.loads(line) for line in archive.read(f"{name}.jsonl").splitlines()]

    def test_only_our_things(self):
        archive = self.open(self.acme)
        self.assertEqual([row["title"] for row in self.rows(archive, "desk.ticket")], ["Acme's ticket"])
        self.assertEqual({row["name"] for row in self.rows(archive, "people")}, {"Mallory", "Carl"})
        for name in archive.namelist():
            self.assertNotIn(b"Secret plan", archive.read(name))

    def test_files_come_along_without_their_dangerous_names(self):
        archive = self.open(self.acme)
        (number,) = [row["id"] for row in self.rows(archive, "desk.attachment")]
        self.assertEqual(archive.read(f"files/{number}"), b"take me with you")
        self.assertFalse([name for name in archive.namelist() if ".." in name])

    def test_no_secrets(self):
        token, _ = Token.objects.issue(self.mallory, "script")
        archive = self.open(self.acme)
        self.assertEqual(self.rows(archive, "api.token")[0]["name"], "script")
        everything = b"".join(archive.read(name) for name in archive.namelist())
        self.assertNotIn(token.hash.encode(), everything)
        self.assertNotIn(self.carl.password.encode(), everything)

    def test_no_table_is_forgotten(self):
        belongs = {
            model._meta.label
            for model in apps.get_models()
            for field in model._meta.concrete_fields
            if field.related_model in (Organisation, Ticket)
        }
        self.assertEqual(belongs, set(TABLES))
```

The files in the archive have numbers instead of names. A name such as `../../.bashrc` could write outside the folder when somebody unpacks the archive with a careless program. The real names are in `desk.attachment.jsonl`.

The command first writes `acme.zip.part`, which only you can read, and renames it at the end. So a half-finished file never looks like a finished one.
:::

## Quick reference

| Task | How |
|---|---|
| All links start with a prefix | `set_script_prefix("/o/acme/")` |
| Change the address before Django looks for the view | `request.path_info` in a middleware |
| A value on the connection | `SELECT set_config('desk.organisation', '5', false)` |
| Read it, or get nothing | `current_setting('desk.organisation', true)` |
| Turn on row security | `ALTER TABLE … ENABLE ROW LEVEL SECURITY` |
| A rule | `CREATE POLICY name ON table USING (…)` |
| Connect as a role with fewer rights | `OPTIONS["options"] = "-c role=desk_app"` |
| Clean a connection before it's lent again | `"pool": {"reset": function}` |
| All addresses of the site | `get_resolver().url_patterns` |
| All tables | `apps.get_models()` |

## Self-check

**Q1.** You've turned on row security and written the policy, and still everybody sees everything. What's the most likely reason?

:::answer
You're connected as the owner of the table, or as a superuser. They don't have to obey the rules. Use a role that owns nothing.
:::

**Q2.** Why does the wrong organisation get a 404, and not "you may not enter"?

:::answer
"You may not" says that it exists. By trying names, a stranger could find out who your customers are.
:::

**Q3.** `Ticket.objects.count()` gives 0 in a new command, though there are thousands. What's missing?

:::answer
`with inside(organisation):`. Without it, the connection has no organisation, and the fence shows no rows. If the command really has to see all of them, it belongs in `AS_OWNER`, and you should think about that twice.
:::

> [!CHECK]
> You're done with D19 when the walk through all addresses passes, you've seen the fence hide rows from a query without a filter, and an invitation has brought you from your mailbox into a second organisation. Next, something where mistakes cost money: [D20, the shop](/tracks/django/d20-shop).
