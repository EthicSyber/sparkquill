---
title: "D17: Changing a database while people use it"
group: "Part 2: Emberdesk, built to last"
summary: "Give a million tickets a new column, a rule, an index and a better name while a test keeps the site busy, with no failed requests."
decks: [python, sql]
---
## What you'll build

Every ticket gets an organisation, because soon Emberdesk will serve more than one. There are a million tickets, and people are at work. The usual way stops the site for a minute. Yours won't lose a single request, and you'll have the numbers to prove it.

## What you'll learn

- Why a small migration can stop a whole site
- The big idea: the old code and the new code must both work, at every moment
- Filling in a million rows in small batches
- Adding a rule and an index without keeping anyone out
- Renaming a column without renaming it
- Up to which point you can go back

## Why now?

In D15 you added a column and its indexes to a table with a million rows. That took about 25 seconds, and nobody could use the site meanwhile. You didn't notice, because you were alone with it.

There's a second problem, and it's harder to see. New code never starts at the same moment as the migration ends. For some seconds, or some minutes, **the old code runs on the new database**. If you rename a column, every request of the old code fails until it's gone.

## Step 1: a busy site

You can't see trouble with visitors if you have no visitors. `busy.py` plays eight people who read and write all the time, runs a command meanwhile, and then says what they noticed:

```python
"""Keep the site busy while a command runs, and say what the visitors noticed. For practice databases only.

uv run python busy.py uv run manage.py migrate
"""

import os
import random
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.db import connection  # noqa: E402
from django.test import Client  # noqa: E402

SITE = os.environ.get("SITE", "http://127.0.0.1:8000")
TOKEN = "t" * 32


def cookies(user):
    client = Client()
    client.force_login(user)
    name = settings.SESSION_COOKIE_NAME
    return f"{name}={client.cookies[name].value}; {settings.CSRF_COOKIE_NAME}={TOKEN}"


def visit(cookie, address, **form):
    data = urllib.parse.urlencode(form).encode() if form else None
    headers = {"Cookie": cookie, "X-CSRFToken": TOKEN, "Origin": SITE}
    request = urllib.request.Request(SITE + address, data, headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as page:
            page.read()
            return page.status
    except urllib.error.HTTPError as error:
        return error.code
    except urllib.error.URLError as error:
        return type(error.reason).__name__
    except OSError as error:
        return type(error).__name__


def visitor(agent, customer, tickets, stop, seen):
    while not stop.is_set():
        ticket = f"/tickets/{random.choice(tickets)}/"
        what, *request = random.choice(
            [
                ("read", agent, "/board/", {}),
                ("read", agent, ticket, {}),
                ("write", agent, ticket, {"text": "I'm on it."}),
                ("write", customer, "/tickets/new/", {"title": "Busy", "description": "Very."}),
            ]
        )
        start = time.perf_counter()
        answer = visit(*request[:2], **request[2])
        seen.append((what, time.perf_counter() - start, answer))
        time.sleep(0.05)


def main(command):
    people = get_user_model().objects
    customer = people.filter(is_agent=False).first()
    tickets = list(customer.tickets.exclude(status="closed").values_list("pk", flat=True)[:50])
    stop, seen = threading.Event(), []
    job = (cookies(people.filter(is_agent=True).first()), cookies(customer), tickets, stop, seen)
    connection.close()
    visitors = [threading.Thread(target=visitor, args=job, daemon=True) for _ in range(8)]
    for thread in visitors:
        thread.start()
    time.sleep(2)
    start = time.perf_counter()
    code = subprocess.run(command).returncode
    took = time.perf_counter() - start
    time.sleep(2)
    stop.set()
    for thread in visitors:
        thread.join()
    print(f"\nThe command took {took:.1f} s. Meanwhile:")
    for kind in ("read", "write"):
        visits = [(seconds, answer) for what, seconds, answer in seen if what == kind]
        bad = [str(answer) for _, answer in visits if answer != 200]
        result = f"{len(bad)} failed ({', '.join(sorted(set(bad)))})" if bad else "none failed"
        print(f"{len(visits):6} {kind}s, {result}, the slowest took {max(visits)[0]:.2f} s")
    sys.exit(code)


if __name__ == "__main__":
    main(sys.argv[1:])
```

Use the database with a million tickets from D15. Start the server **without** `--reload`:

```bash
uv run uvicorn config.asgi:application
```

It keeps the code that it had at the start in memory, whatever you do to the files. That's your "old code", for as long as you don't start it again.

## Step 2: the usual way

A new app for the organisations, because more than tickets will belong to them. Run `uv run manage.py startapp teams`, and put `"teams"` into `INSTALLED_APPS`. `teams/models.py`:

```python
from django.db import models


class Organisation(models.Model):
    """Whose help desk is it? For now there's one, and more are to come."""

    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name


def home():
    """The first organisation. Everything that existed before belongs to it."""
    return Organisation.objects.get_or_create(slug="home", defaults={"name": "Our own desk"})[0]
```

Then you'd add a foreign key to `Ticket`, and everything that exists already has to get a value. So one writes a migration like this one. **Don't add it to your project.** Only read it:

```python
def everything_is_ours(apps, schema_editor):
    first = apps.get_model("teams", "Organisation").objects.create(name="Our own desk", slug="home")
    apps.get_model("desk", "Ticket").objects.update(organisation=first)


class Migration(migrations.Migration):
    operations = [
        migrations.AddField("ticket", "organisation", models.ForeignKey(…, null=True)),
        migrations.RunPython(everything_is_ours),
        migrations.AlterField("ticket", "organisation", models.ForeignKey(…)),
    ]
```

It's correct, it's tidy, and with twenty tickets it takes no time. With a million, and people at work:

```text
$ uv run python busy.py uv run manage.py migrate
Operations to perform:
  Apply all migrations: accounts, admin, api, auth, contenttypes, desk, jobs, sessions, teams
Running migrations:
  Applying teams.0001_organisation... OK
  Applying desk.0008_organisation... OK

The command took 56.8 s. Meanwhile:
    70 reads, none failed, the slowest took 56.27 s
    69 writes, 18 failed (500), the slowest took 56.39 s
```

What happened? `AddField` needs the table for itself, for a millisecond. In PostgreSQL that's called an **ACCESS EXCLUSIVE lock**. But locks are kept until the end of the **transaction**, and a migration is one transaction. So the whole table is locked while a million rows are written. Nobody can even read: the board took 56 seconds. And once it's over, the old code creates tickets without an organisation, and each of them is refused.

Every fix in this lesson comes from two sentences:

1. **Hold a strong lock only for a moment.** So never do anything slow in the same transaction.
2. **Take steps so small that the code before it and the code after it both work.**

## Step 3: a column that nobody has to know

The first step only makes room. In `Ticket`, for now:

```python
organisation = models.ForeignKey(
    "teams.Organisation",
    on_delete=models.PROTECT,
    related_name="tickets",
    null=True,
    editable=False,
    db_index=False,
)
```

`null=True`, because the old code doesn't fill it in. `db_index=False`, because Django would make an index at once, and nobody can write to the table during that.

```bash
uv run manage.py makemigrations teams desk -n organisation
```

Always look at what a migration will really do, before it does it:

```text
$ uv run manage.py sqlmigrate desk 0008
BEGIN;
--
-- Add field organisation to ticket
--
ALTER TABLE "desk_ticket" ADD COLUMN "organisation_id" bigint NULL CONSTRAINT "desk_ticket_organisation_id_8137a636_fk_teams_organisation_id" REFERENCES "teams_organisation"("id") DEFERRABLE INITIALLY DEFERRED; SET CONSTRAINTS "desk_ticket_organisation_id_8137a636_fk_teams_organisation_id" IMMEDIATE;
COMMIT;
```

One column, empty everywhere. PostgreSQL only writes down that it exists, and doesn't touch a single row. With the old code still running:

```text
$ uv run python busy.py uv run manage.py migrate -v0

The command took 0.8 s. Meanwhile:
    71 reads, none failed, the slowest took 0.48 s
    65 writes, none failed, the slowest took 0.50 s
```

### The queue behind the lock

Even this one can stop your site. Suppose somebody is running a long report at the moment. It only reads the table, and that disturbs no one. Then your migration comes and wants the table for itself. It has to wait for the report, and **everybody who comes after it has to wait behind it**, even those who only want to read. Here's what happens with a query that takes 15 seconds:

```text
The command took 11.8 s. Meanwhile:
    76 reads, none failed, the slowest took 11.31 s
    63 writes, none failed, the slowest took 11.44 s
```

A migration that needs a millisecond, and the site stands still for 11 seconds. So a migration should give up quickly, and try again later:

```bash
export PGOPTIONS="-c lock_timeout=1s"
until uv run manage.py migrate; do sleep 10; done
```

`PGOPTIONS` is read by every program that talks to PostgreSQL, so Django doesn't have to know. After one second without the lock you get `canceling statement due to lock timeout`, nothing has changed, and the queue moves on. If it fails for another reason, stop the loop with Ctrl+C and read the message.

## Step 4: new tickets know where they belong

Now the code. In `desk/steps.py`, with `from teams.models import home`:

```python
@transaction.atomic
def send(ticket, files=()):
    """Save a new ticket, with its files and the first line of its history."""
    if ticket.organisation_id is None:
        ticket.organisation = home()
    ticket.save()
    _attach(files, ticket)
    Event.objects.create(ticket=ticket, who=ticket.requester, after=Status.NEW)
    tell("board")
    return ticket
```

Start the server again. From now on, every new ticket has an organisation. The old ones don't. Between the migration and this moment, the old code has made a few more without one, and that's fine: they're simply old ones, too.

> [!TIP]
> The order matters. First the new code writes, and only then do you fill in the rest. The other way round, new gaps would appear behind your back while you're filling.

## Step 5: a million rows, in small bites

`desk/management/commands/fill_organisation.py`:

```python
import time

from django.core.management.base import BaseCommand
from django.db.models import Max, Min

from desk.models import Ticket
from teams.models import home


class Command(BaseCommand):
    help = "Give every ticket an organisation, a few at a time. Can be stopped and started again."

    def add_arguments(self, parser):
        parser.add_argument("--size", type=int, default=5000)

    def handle(self, *args, size, **options):
        first, tickets = home(), Ticket.objects.order_by()
        without = tickets.filter(organisation=None)
        ends = without.aggregate(low=Min("pk"), high=Max("pk"))
        if ends["low"] is None:
            self.stdout.write("Every ticket has an organisation.")
            return
        done = 0
        for low in range(ends["low"], ends["high"] + 1, size):
            start = time.perf_counter()
            done += without.filter(pk__gte=low, pk__lt=low + size).update(organisation=first)
            time.sleep((time.perf_counter() - start) / 2)  # let the others have a turn
        self.stdout.write(f"{done:,} tickets filled in, {without.count():,} left")
```

Each `update` is a transaction of its own, and locks 5,000 rows for a fraction of a second. After each one it rests for half as long as it has worked, so that the visitors get their turn. If it's stopped in the middle, start it again: `organisation=None` finds what's left.

It isn't a migration, on purpose. A migration that takes minutes holds up the whole release. And you can't pause it, or go slower when the site is busy.

```text
$ uv run python busy.py uv run manage.py fill_organisation
1,000,039 tickets filled in, 0 left

The command took 91.2 s. Meanwhile:
  1322 reads, none failed, the slowest took 0.34 s
  1362 writes, none failed, the slowest took 0.48 s
```

It takes longer than the usual way did. But who cares? Nobody noticed.

## Step 6: from now on, always

All rows have a value, but nothing makes sure that it stays like that. `NOT NULL` would have to look at every row first, with the table locked. PostgreSQL can split this in two. First a rule that counts for new rows only, which takes a moment. `desk/migrations/0009_organisation_rule.py`:

```python
from django.contrib.postgres.operations import AddConstraintNotValid
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("desk", "0008_organisation")]

    operations = [
        AddConstraintNotValid(
            model_name="ticket",
            constraint=models.CheckConstraint(
                condition=models.Q(organisation__isnull=False), name="ticket_has_organisation"
            ),
        ),
    ]
```

Then, in a transaction of its own, it checks the old rows. Everybody can read and write meanwhile. `0010_organisation_check.py`:

```python
from django.contrib.postgres.operations import ValidateConstraint
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("desk", "0009_organisation_rule")]

    operations = [ValidateConstraint(model_name="ticket", name="ticket_has_organisation")]
```

If a row without an organisation is left, this one fails, and nothing is broken. Fill in the rest, and run it again.

Now take `null=True` out of the model. PostgreSQL knows from the rule that there are no gaps, so `NOT NULL` costs nothing any more. `makemigrations` writes an `AlterField` for it. Look at it with `sqlmigrate`, on a database that has the column already:

```text
ALTER TABLE "desk_ticket" ALTER COLUMN "organisation_id" SET NOT NULL;
ALTER TABLE "desk_ticket" ADD CONSTRAINT "desk_ticket_organisation_id_8137a636_fk_teams_organisation_id"
    FOREIGN KEY ("organisation_id") REFERENCES "teams_organisation" ("id") DEFERRABLE INITIALLY DEFERRED;
```

There's more than you asked for. Django takes the foreign key away and adds it again, and that checks a million rows with the table locked. So say it yourself. `0011_organisation_needed.py`:

```python
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    safe = "0010 has looked at every row, and the code fills it in"
    dependencies = [("desk", "0010_organisation_check"), ("teams", "0001_organisation")]

    operations = [
        # AlterField alone would also take the foreign key away and check all rows again
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    "ALTER TABLE desk_ticket ALTER COLUMN organisation_id SET NOT NULL",
                    "ALTER TABLE desk_ticket ALTER COLUMN organisation_id DROP NOT NULL",
                )
            ],
            state_operations=[
                migrations.AlterField(
                    model_name="ticket",
                    name="organisation",
                    field=models.ForeignKey(
                        db_index=False,
                        editable=False,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="tickets",
                        to="teams.organisation",
                    ),
                )
            ],
        ),
        migrations.RemoveConstraint(model_name="ticket", name="ticket_has_organisation"),
    ]
```

Django keeps two books. One is the **database** itself, and the other is the **state**: its own idea of what the tables look like, put together from all the migrations. `SeparateDatabaseAndState` lets you write in each of them separately. Here, the state gets the `AlterField`, and the database gets one line of SQL. (`safe` is only a note. It gets a meaning in the project.)

And the index, for "the newest tickets of this organisation". In `Meta.indexes`:

```python
models.Index(fields=["organisation", "-created", "-id"], name="ticket_of_organisation"),
```

`0012_organisation_index.py`:

```python
from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("desk", "0011_organisation_needed")]

    operations = [
        AddIndexConcurrently(
            model_name="ticket",
            index=models.Index(fields=["organisation", "-created", "-id"], name="ticket_of_organisation"),
        ),
    ]
```

`CONCURRENTLY` reads the table twice and waits for others instead of locking them out. It's not possible inside a transaction, hence `atomic = False`. If it fails in the middle, a broken index stays behind. Drop it with `DROP INDEX CONCURRENTLY`, and run the migration again.

```text
$ uv run python busy.py uv run manage.py migrate -v0 desk 0012

The command took 1.6 s. Meanwhile:
    91 reads, none failed, the slowest took 0.27 s
    88 writes, none failed, the slowest took 0.35 s
```

The other three looked just the same: nothing failed, and nobody waited for more than half a second.

## Step 7: a better name

`ticket.solved` sounds like yes or no, and it's a time. It should be called `solved_at`. If you rename the column, the old code breaks at once, and the new code doesn't work before. The careful way would be a second column, writing to both, filling in, reading from the new one, and dropping the old one: five steps.

Or you ask **who** has a problem with the name. It's the people who read the Python code. The database doesn't mind:

```python
solved_at = models.DateTimeField(null=True, blank=True, editable=False, db_column="solved")
```

Rename it in `steps.py`, `numbers.py`, `admin.py`, in the constraint and in the tests. `makemigrations` asks "Was ticket.solved renamed to ticket.solved_at?", and you say yes. Then look at the SQL:

```text
-- Remove constraint ticket_solved_has_a_date from model ticket
ALTER TABLE "desk_ticket" DROP CONSTRAINT "ticket_solved_has_a_date";
-- Alter field solved on ticket
-- (no-op)
-- Rename field solved on ticket to solved_at
-- (no-op)
-- Create constraint ticket_solved_has_a_date on model ticket
ALTER TABLE "desk_ticket" ADD CONSTRAINT "ticket_solved_has_a_date" CHECK (…);
```

The name costs nothing ("no-op"). But the rule from D9 mentions the field, so Django drops it and adds the very same one again, which checks all rows. Put the operations into the state only. `0013_solved_at.py`:

```python
from django.db import migrations, models

FINISHED = ["solved", "closed"]


class Migration(migrations.Migration):
    dependencies = [("desk", "0012_organisation_index")]

    # Only Django's idea of the table changes. In the database, the column and the rule stay as they are.
    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.RemoveConstraint(model_name="ticket", name="ticket_solved_has_a_date"),
                migrations.AlterField(
                    model_name="ticket",
                    name="solved",
                    field=models.DateTimeField(blank=True, db_column="solved", editable=False, null=True),
                ),
                migrations.RenameField(model_name="ticket", old_name="solved", new_name="solved_at"),
                migrations.AddConstraint(
                    model_name="ticket",
                    constraint=models.CheckConstraint(
                        condition=(models.Q(status__in=FINISHED) & ~models.Q(solved_at=None))
                        | (~models.Q(status__in=FINISHED) & models.Q(solved_at=None)),
                        name="ticket_solved_has_a_date",
                    ),
                ),
            ]
        )
    ]
```

```text
$ uv run manage.py sqlmigrate desk 0013
BEGIN;
--
-- Custom state/database change combination
--
-- (no-op)
COMMIT;
$ uv run manage.py makemigrations --check
No changes detected
```

No SQL at all, and Django agrees that the models and the migrations match.

## Step 8: can you go back?

Something is wrong with the new version, and you want the old one back, now. Is that possible? Ask it for every step **before** you take it:

| After | Does the code before it still work? |
|---|---|
| 0008, the empty column | yes, it doesn't know about it |
| the new code | yes, and it leaves a few gaps that you fill in again |
| the filling | yes |
| 0009, the rule for new rows | **no**: the old code can't create tickets any more |
| 0010 to 0012 | the same as after 0009 |
| 0013, the new name | yes, nothing has changed in the database |

So 0009 is where the way back ends. Wait before you go there: a day, or a week, until you're sure that you'll keep the new code. If you do have to go back afterwards, `migrate desk 0008` takes the rule away again.

Going back means **the old code on the new database**. It hardly ever means undoing the migrations. Undoing 0008 would drop the column, with everything that has been written in it since.

## Step 9: tests

The tests create an empty database, and all thirteen migrations run on it each time. That proves that they work one after the other. It doesn't prove that they're gentle: for that you have `busy.py`, and the project.

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 87 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.......................................................................................
----------------------------------------------------------------------
Ran 87 tests in 12.299s

OK
Destroying test database for alias 'default'...
```

In `fill.py`, add `organisation_id` to the `INSERT`, with `home().pk`. Otherwise it can't fill a new database any more.

## How it works

PostgreSQL has several strengths of locks. You don't have to know all eight. Three questions are enough: can the others read, can they write, and for how long?

| What you do | Others can read | Others can write | How long |
|---|---|---|---|
| Add a column that may be empty | no | no | a moment |
| Add a column with a fixed `db_default` | no | no | a moment |
| Add a column that's worked out (D15) | no | no | writes the whole table |
| Change the type of a column | no | no | mostly writes the whole table |
| `CREATE INDEX` | yes | no | reads the whole table |
| `CREATE INDEX CONCURRENTLY` | yes | yes | reads it twice |
| `ADD CONSTRAINT … CHECK` | no | no | reads the whole table |
| the same with `NOT VALID` | no | no | a moment |
| `VALIDATE CONSTRAINT` | yes | yes | reads the whole table |
| `UPDATE` on many rows | yes | not those rows | writes them all |

"No, no, a moment" is fine, if you have a `lock_timeout`. "No, no, whole table" is what you never want on a big one.

All changes to a live database follow one pattern: **make room, fill, switch, clean up**. Make room for the new without disturbing the old. Let the code write both. Fill in what's old. Switch to reading the new. Much later, clean up. Each step is boring, and that's the aim.

And sometimes you don't need any of this. For a table with a thousand rows, everything takes a moment. If your site may be closed on Sunday morning, close it on Sunday morning. An hour of maintenance that you've announced is more honest than a trick that you haven't practised.

## Practice

**1.** You want to remove the field `Ticket.updated`. In which order?

:::answer
The other way round: first the code, then the database. The old code asks for `updated` in every `SELECT`, whether it uses it or not, because Django lists all the fields. So first take the field out of the model, with a migration that removes it from the state only. The new code must be able to create rows without it, so the same migration has to give the column a default in the database, or allow `NULL`. When no old code runs any more, a second migration drops the column.
:::

**2.** Why does `fill_organisation` go through the numbers in steps of 5,000, and not `filter(organisation=None)[:5000]` until nothing is left?

:::answer
To find the first 5,000 empty ones, the database starts reading at the front each time, past all the rows that are already filled. Every round is slower than the one before. With ranges of the primary key, each round goes straight to its place.
:::

**3.** What about the generated column `search` from D15? How would you add that to a live table?

:::answer
Not as a generated column, since that writes the whole table with a lock. Add an ordinary, empty `SearchVectorField`. Let a trigger fill it for every row that's written from now on. Fill in the old rows in batches, build the index concurrently, and then let the search use it. A bit less pretty than a generated column, and nobody notices.
:::

> [!PROJECT]
> **A guard for migrations.** You know the traps now. In half a year you'll have forgotten them, and your colleague has never read this. Write a test that looks at the SQL of every new migration, and fails when there's something in it that could hurt: an index without `CONCURRENTLY`, a rule without `NOT VALID`, a dropped or renamed column, and so on. It has to say why, and what to do instead. New tables are empty, so they're fine. And if somebody has a good reason, there must be a way to write it down, in the migration itself.

:::hint
`MigrationLoader(connection)` from `django.db.migrations.loader` knows all migrations as `disk_migrations`. Its `collect_sql([(migration, False)])` gives you the SQL as a list of lines. A dictionary with a pattern and a reason for each trap is all you need. The way out is an attribute: `safe = "…"`.
:::

:::solution Project solution
`desk/tests/test_migrations.py`:

```python
import re

from django.db import connection
from django.db.migrations.loader import MigrationLoader
from django.test import SimpleTestCase, TransactionTestCase

# The last migration of each app from before the site had visitors. Newer ones have to be careful.
OLD = {"accounts": "0003", "api": "0001", "desk": "0007", "jobs": "0001", "teams": "0000"}

RISKS = {
    r"CREATE (UNIQUE )?INDEX (?!CONCURRENTLY)": "nobody can write meanwhile: AddIndexConcurrently",
    r"ADD CONSTRAINT .* (CHECK|FOREIGN KEY) (?!.*NOT VALID)": "checks every row first: AddConstraintNotValid",
    r"ADD CONSTRAINT .* UNIQUE": "builds an index while nobody can write: a unique index, concurrently",
    r"SET NOT NULL": "looks at every row, and the old code may leave it empty",
    r"ADD COLUMN .* NOT NULL": "the old code doesn't fill it in: allow null, or use db_default",
    r"DROP COLUMN|RENAME COLUMN|RENAME TO|DROP TABLE": "the old code still asks for it",
    r"ALTER COLUMN .* TYPE": "often writes the whole table again: a new column instead",
}


def risks(statements):
    """What could hurt a site that's running. New tables are empty, so they're fine."""
    new = {name for line in statements for name in re.findall(r'CREATE TABLE "(\w+)"', line)}
    found = []
    for line in statements:
        table = re.search(r'(?:ALTER TABLE|\bON|DROP TABLE) "(\w+)"', line)
        if table and table[1] not in new:
            found += [f"{why}\n    {line}" for risk, why in RISKS.items() if re.search(risk, line)]
    return found


class RiskTests(SimpleTestCase):
    def test_finds_them(self):
        for line, number in [
            ('CREATE INDEX "i" ON "t" ("a");', 1),
            ('CREATE INDEX CONCURRENTLY "i" ON "t" ("a");', 0),
            ('ALTER TABLE "t" ADD CONSTRAINT "c" CHECK ("a" > 0);', 1),
            ('ALTER TABLE "t" ADD CONSTRAINT "c" CHECK ("a" > 0) NOT VALID;', 0),
            ('ALTER TABLE "t" ADD COLUMN "b" integer NULL;', 0),
            ('ALTER TABLE "t" ADD COLUMN "b" integer DEFAULT 1 NOT NULL;', 1),
            ('ALTER TABLE "t" RENAME COLUMN "a" TO "b";', 1),
        ]:
            with self.subTest(line):
                self.assertEqual(len(risks([line])), number)
                self.assertEqual(risks(['CREATE TABLE "t" ("a" integer);', line]), [])


class MigrationTests(TransactionTestCase):
    def test_new_migrations_are_careful(self):
        loader = MigrationLoader(connection)
        for (app, name), migration in loader.disk_migrations.items():
            if app in OLD and name[:4] > OLD[app] and not getattr(migration, "safe", ""):
                with self.subTest(f"{app} {name}"):
                    found = risks(loader.collect_sql([(migration, False)]))
                    self.assertFalse(found, "\n".join(["", *found, 'If it is fine, say why: safe = "…"']))
```

The guard also found the foreign key that Django wanted to add again in 0011. If you run `sqlmigrate` on a database that doesn't have the column yet, that line is missing. In the test, all migrations have run, so it shows. That's how this lesson got its Step 6.
:::

## Quick reference

| Task | How |
|---|---|
| See the SQL | `manage.py sqlmigrate desk 0008` |
| Give up quickly | `PGOPTIONS="-c lock_timeout=1s"` |
| Index, while others write | `AddIndexConcurrently`, with `atomic = False` |
| Rule for new rows | `AddConstraintNotValid` |
| Check the old rows | `ValidateConstraint`, in a migration of its own |
| Tell Django, but not the database | `SeparateDatabaseAndState(state_operations=[…])` |
| Own SQL, with a way back | `migrations.RunSQL(forwards, backwards)` |
| New name only in Python | `db_column="old_name"` |
| Default in the database | `db_default=…` |
| Who is waiting for whom? | `SELECT pid, pg_blocking_pids(pid), query FROM pg_stat_activity` |

## Self-check

**Q1.** A migration takes 5 milliseconds on your machine, and 5 on the server. Still the site stood still for a minute. How?

:::answer
It had to wait for its lock, behind somebody's long query, and everyone else waited behind it. A `lock_timeout` makes it give up.
:::

**Q2.** Why isn't it enough to run the migration and restart the server in the same second?

:::answer
There's always a moment when they don't match, and requests that are on their way see it. With several servers, some of them run the old code for minutes. And if you have to go back to the old version, it has to live with the new database for a long time.
:::

**Q3.** Your colleague adds a field with `default="normal"`. The migration is quick. What fails?

:::answer
The old code. Django's `default` lives in Python, so the column is `NOT NULL` and the database has no value for it. When the old code creates a row, it doesn't mention the new column, and the row is refused. `db_default="normal"` puts the value into the database, and then the old code works, too.
:::

> [!CHECK]
> You're done with D17 when every ticket has an organisation, `busy.py` has reported "none failed" for each step, and all tests pass. Emberdesk is ready for people who aren't you. Time to give it a home: [D18, ship it](/tracks/django/d18-ship-it).
