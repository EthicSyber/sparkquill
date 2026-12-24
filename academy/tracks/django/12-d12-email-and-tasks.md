---
title: "D12: Email and work in the background"
group: "Part 2: Emberdesk, built to last"
summary: "Send email without making anyone wait, retry when it fails, and never send it for a change that was taken back."
decks: [python, sql]
---
## What you'll build

Emberdesk writes to people. When Grace replies, Ada gets an email, and the other way round. In the morning, each agent gets a list of open tickets. A program of its own does the sending, with a job queue that you build yourself in about a hundred lines. Pull the plug in the middle, and nothing gets lost.

## What you'll learn

- Why a view must not send email itself
- Django's Tasks framework, and what it leaves to you
- The bug where a job starts before the change is saved
- A queue in a table: claiming, retrying, giving up
- Why "exactly once" doesn't exist, and what to do instead
- A daily job that may run twice without harm

## Why not just call send_mail?

One line in the view would do. Then think about a Monday:

- The mail server takes eight seconds to answer. Grace looks at a page that doesn't load, for each reply.
- The mail server is down. Her reply gives a 500 page. Was it saved? She writes it again.
- The reply is saved, the email is sent, and then the transaction fails. Ada has an email about a reply that doesn't exist.

The answer is to write down **what has to be done**, answer Grace at once, and let somebody else do it.

## Step 1: what Django gives you

Since version 6.0, Django has a **Tasks** framework. You mark a function with `@task`, and `enqueue` puts it in a queue:

```python
from django.tasks import task


@task
def tell_about_reply(pk): ...


tell_about_reply.enqueue(17)
```

That's half of it. Django defines how tasks are written and queued. It has no worker, the program that does them. The backend that comes with it runs each task right away, in the view, which is good for trying things out and changes nothing about Monday.

There are packages for the other half, such as `django-tasks-db`. You'll write your own, because it's short, you know all the parts from D9, and a queue is something you should understand before you trust one. In a real project you can swap it later: one setting, and no task changes.

## Step 2: too early

First the mistake that nearly everyone makes with a queue. A job is started inside a transaction:

```python
>>> from concurrent.futures import ThreadPoolExecutor
>>> from django.contrib.auth import get_user_model
>>> from django.db import transaction
>>> from desk.models import Ticket
>>> ada = get_user_model().objects.get(name="Ada")
>>> def somebody_else(question):
...     return ThreadPoolExecutor().submit(question).result()
...
>>> with transaction.atomic():
...     ticket = Ticket.objects.create(title="No coffee", description="Help", requester=ada)
...     somebody_else(Ticket.objects.filter(pk=ticket.pk).exists)
...
False
>>> somebody_else(Ticket.objects.filter(pk=ticket.pk).exists)
True
```

Inside the transaction, nobody else can see the ticket yet. A quick worker that starts now looks for it and gets `DoesNotExist`. On your laptop the worker is usually too slow for that, so you never see it. On the server it happens a few times a day.

And if the transaction is taken back, the ticket never exists, but the job is already on its way.

With a queue that lives somewhere else, such as Redis, you need this:

```python
transaction.on_commit(lambda: tell_about_reply.enqueue(answer.pk))
```

"Do it when the change is really saved." It has a gap of its own: if the server dies right after saving and before the lambda, there's a reply and no job.

**A queue in the same database has neither problem.** The job is a row, and it's saved in the same transaction as the reply. Either both are there, or neither is. This idea is called an **outbox**, and big systems use it for the same reason.

## Step 3: a table of jobs

```bash
uv run manage.py startapp jobs
```

Put `"jobs"` in `INSTALLED_APPS`. `jobs/models.py`:

```python
from uuid import uuid4

from django.db import models
from django.db.models import Q
from django.utils import timezone


class JobQuerySet(models.QuerySet):
    def to_do(self):
        return self.filter(finished=None, failed=False)


class Job(models.Model):
    """One call of a task. It's ready when `run_after` is over and it's neither finished nor failed."""

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    task = models.CharField(max_length=200)
    args = models.JSONField(default=list)
    kwargs = models.JSONField(default=dict)
    run_after = models.DateTimeField(default=timezone.now)
    attempts = models.PositiveSmallIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)
    finished = models.DateTimeField(null=True, blank=True)
    failed = models.BooleanField(default=False)
    error = models.TextField(blank=True)

    objects = JobQuerySet.as_manager()

    class Meta:
        ordering = ["run_after"]
        indexes = [
            models.Index(fields=["run_after"], condition=Q(finished=None, failed=False), name="job_to_do")
        ]

    def __str__(self):
        return f"{self.task.rpartition('.')[2]}({', '.join(map(str, self.args))})"
```

The index only covers jobs that still have to be done. After a year there are a million finished ones, and finding the next one is as quick as on the first day.

The backend connects this table to Django. `jobs/backend.py`:

```python
"""Django's Tasks, kept in a table of our own database."""

from django.tasks.backends.base import BaseTaskBackend
from django.tasks.base import TaskResult, TaskResultStatus
from django.tasks.exceptions import InvalidTask
from django.utils import timezone

from .models import Job


class TableBackend(BaseTaskBackend):
    supports_defer = True

    def validate_task(self, task):
        super().validate_task(task)
        if task.takes_context:
            raise InvalidTask("TableBackend doesn't support takes_context.")

    def enqueue(self, task, args, kwargs):
        self.validate_task(task)
        result = TaskResult(
            task=task,
            id="",
            status=TaskResultStatus.READY,
            enqueued_at=timezone.now(),
            started_at=None,
            finished_at=None,
            last_attempted_at=None,
            args=args,
            kwargs=kwargs,
            backend=self.alias,
            errors=[],
            worker_ids=[],
        )
        job = Job.objects.create(
            task=task.module_path,
            args=result.args,
            kwargs=result.kwargs,
            run_after=task.run_after or result.enqueued_at,
        )
        object.__setattr__(result, "id", str(job.pk))
        return result
```

`enqueue` saves the **name** of the function and its arguments. The arguments are stored as JSON, so they can only be simple things: numbers, texts, lists. Give a task `reply.pk` and not `reply`. By the time it runs, the row may have changed, and the task should read the newest version anyway.

In `config/settings.py`:

```python
TASKS = {"default": {"BACKEND": "jobs.backend.TableBackend"}}
```

## Step 4: the worker

`jobs/worker.py`:

```python
import logging
import random
from datetime import timedelta
from traceback import format_exception

from django.db import transaction
from django.utils import timezone
from django.utils.module_loading import import_string

from .models import Job

log = logging.getLogger(__name__)
LEASE = timedelta(minutes=5)  # longer than the longest job
MOST_ATTEMPTS = 8


@transaction.atomic
def claim():
    """Take the next job. If this worker dies, the job is ready again when the lease is over."""
    now = timezone.now()
    job = Job.objects.select_for_update(skip_locked=True).to_do().filter(run_after__lte=now).first()
    if job is None:
        return None
    job.attempts += 1
    job.run_after = now + LEASE
    if job.attempts > MOST_ATTEMPTS:
        job.failed, job.error = True, job.error or "The worker died each time it tried this."
    job.save()
    return job


def run(job):
    try:
        import_string(job.task).call(*job.args, **job.kwargs)
    except Exception as error:
        log.warning("%s failed, attempt %s: %r", job, job.attempts, error)
        wait = timedelta(seconds=15 * 2**job.attempts * random.uniform(0.8, 1.2))  # noqa: S311
        change = {
            "error": "".join(format_exception(error))[-5000:],
            "failed": job.attempts >= MOST_ATTEMPTS,
            "run_after": timezone.now() + wait,
        }
    else:
        change = {"finished": timezone.now(), "error": ""}
    # Only if it's still ours: when the lease is over, somebody else may have started it again
    Job.objects.filter(pk=job.pk, attempts=job.attempts).update(**change)


def work_off():
    """Do everything that's ready, and say how many jobs that was."""
    done = 0
    while job := claim():
        if not job.failed:
            run(job)
        done += 1
    return done
```

`claim` is `take_next` from D9: the oldest one that nobody has their hand on. What's new is what happens when things go wrong.

**The worker dies.** Somebody pulls the plug while a job is running. The job must not be lost, but nobody can tell the table "I'm dead". So a worker doesn't take a job, it **borrows** it: `run_after` moves five minutes ahead. If the job isn't finished by then, it's simply ready again, and another worker gets it. That's a **lease**.

**The job fails.** The mail server is down, so the job is tried again: after 30 seconds, then a minute, then two, and so on. The waits get longer, because hammering on a server that's struggling doesn't help it. The bit of chance (`random.uniform`) spreads the jobs out. Without it, five hundred failed jobs would all come back in the same second.

**The job can't work.** After eight attempts, a bit more than an hour, the job is marked as failed and stays in the table with its error. It isn't deleted, because somebody has to look at it.

**The job kills the worker.** Say it uses up all the memory. There's no exception to catch, because the program is gone. But `attempts` was counted in `claim`, **before** the start. So this job is given up after eight workers, too, and doesn't block the queue forever.

The program around it is `jobs/management/commands/worker.py`:

```python
import logging
import signal
import threading

from django.core.management.base import BaseCommand
from django.db import DatabaseError, connection

from jobs.worker import work_off

log = logging.getLogger("jobs.worker")


class Command(BaseCommand):
    help = "Do the jobs in the table, until somebody presses Ctrl+C."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Do what's ready, then stop.")

    def handle(self, *args, once, **options):
        if once:
            self.stdout.write(f"{work_off()} jobs")
            return
        stop = threading.Event()
        for number in (signal.SIGINT, signal.SIGTERM):
            signal.signal(number, lambda *_: stop.set())
        self.stdout.write("Waiting for jobs")
        while not stop.is_set():
            try:
                work_off()
            except DatabaseError:
                log.exception("No database. Trying again")
                connection.close()
                stop.wait(5)
            stop.wait(1)
        self.stdout.write("Stopped")
```

Ctrl+C and the server's "please stop" set a flag, and the worker finishes the job it's on. If the database is away, it waits and tries again. A program that runs for months has to expect that.

And `jobs/admin.py`, for the one who has to look:

```python
from django.contrib import admin
from django.utils import timezone

from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ["__str__", "attempts", "run_after", "finished", "failed"]
    list_filter = ["failed", ("finished", admin.EmptyFieldListFilter), "task"]
    readonly_fields = [field.name for field in Job._meta.fields]
    actions = ["try_again"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Try again", permissions=["change"])
    def try_again(self, request, jobs):
        number = jobs.filter(finished=None).update(failed=False, attempts=0, run_after=timezone.now())
        self.message_user(request, f"{number} jobs will be tried again.")
```

## Step 5: the emails

Three new settings. In `config/settings.py`, below `EMAIL_SERVER`:

```python
DEFAULT_FROM_EMAIL = env.text("EMAIL_FROM", default="Emberdesk <desk@localhost>" if DEBUG else None)
SITE_URL = env.text("SITE_URL", default="http://127.0.0.1:8000" if DEBUG else None).rstrip("/")
```

Also add `"timeout": 15` to the options of the SMTP mailer. Without it, a mail server that doesn't answer holds up the worker for minutes. Put `EMAIL_FROM` and `SITE_URL` into `.env.example`, and into `ci.yml`, or the check for the real site fails.

> [!WARNING]
> Never build a link in an email from `request.get_host()`. That name comes from the request, and an attacker can send any request they like. With a wrong setting on the server, your site then sends Ada a real email with a link to **their** site. `SITE_URL` comes from you.

`Reply` gets a column that says when the email went out, and there's a new table for the morning email. In `desk/models.py`:

```python
told = models.DateTimeField(null=True, blank=True, editable=False)
```

```python
class Summary(models.Model):
    """The morning email. One for each agent and day."""

    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    day = models.DateField()
    sent = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["agent", "day"], name="summary_once_a_day")]

    def __str__(self):
        return f"{self.agent}, {self.day}"
```

`desk/tasks.py`:

```python
"""Work that nobody should have to wait for. Each task may run twice, and must not mind."""

from django.conf import settings
from django.core.mail import EmailMessage
from django.tasks import task
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Reply, Status, Summary, Ticket


def send(name, person, subject, template, **context):
    """`name` is the same each time for the same email, so that mail programs can spot a second copy."""
    context |= {"person": person, "site": settings.SITE_URL}
    host = settings.SITE_URL.partition("://")[2].partition(":")[0]
    EmailMessage(
        subject=" ".join(subject.split()),
        body=render_to_string(template, context),
        to=[person.email],
        headers={"Message-ID": f"<{name}@{host}>", "Auto-Submitted": "auto-generated"},
    ).send()


@task
def tell_about_reply(pk):
    reply = Reply.objects.select_related("author", "ticket__requester", "ticket__assignee").get(pk=pk)
    ticket = reply.ticket
    person = ticket.assignee if reply.author == ticket.requester else ticket.requester
    if reply.told or reply.internal or person is None or not person.is_active:
        return
    send(f"reply-{pk}", person, f"Re: {ticket}", "desk/mail/reply.txt", reply=reply, ticket=ticket)
    Reply.objects.filter(pk=pk).update(told=timezone.now())


@task
def send_summary(pk):
    summary = Summary.objects.select_related("agent").get(pk=pk)
    if summary.sent:
        return
    context = {
        "new": Ticket.objects.filter(status=Status.NEW).count(),
        "mine": list(Ticket.objects.filter(status=Status.OPEN, assignee=summary.agent).order_by("created")),
    }
    if context["new"] or context["mine"]:
        subject = f"Your tickets, {summary.day:%d %B}"
        send(f"summary-{pk}", summary.agent, subject, "desk/mail/summary.txt", **context)
    Summary.objects.filter(pk=pk).update(sent=timezone.now())
```

`send` has three details that aren't obvious:

- **The subject is one line.** Headers of an email are lines, so a line break in a title could start a new header, for example `Bcc:`. Django refuses to send such an email, which is safe, but then the job fails eight times. `" ".join(subject.split())` makes one line out of anything.
- **`Message-ID` is the same each time** for the same reply. If an email does go out twice, many mail programs show it once.
- **`Auto-Submitted`** tells other programs that no person wrote this. Without it, Ada's out-of-office answer and your help desk can write to each other all night.

`desk/templates/desk/mail/reply.txt`:

```text
{% autoescape off %}Hello {{ person.get_short_name }},

{{ reply.author }} replied to "{{ ticket.title }}":

{{ reply.text|truncatewords:200|wordwrap:72 }}

Read it and answer here:
{{ site }}{{ ticket.get_absolute_url }}
{% endautoescape %}
```

`autoescape off` is right here, and only here: this is plain text and not HTML. With escaping, "It's" would arrive as `It&#x27;s`.

:::answer The text of the morning email
`desk/templates/desk/mail/summary.txt`:

```text
{% autoescape off %}Good morning {{ person.get_short_name }},

{{ new }} new ticket{{ new|pluralize }} nobody has taken yet.
{% if mine %}
You're working on:
{% for ticket in mine %}
- {{ ticket }}, since {{ ticket.created|timesince }}
  {{ site }}{{ ticket.get_absolute_url }}{% endfor %}
{% endif %}
{{ site }}{% url "desk:board" %}
{% endautoescape %}
```
:::

And in `desk/steps.py`, with `from . import tasks`, at the end of `reply`:

```python
if not internal:
    tasks.tell_about_reply.enqueue(answer.pk)
```

The view hasn't changed at all. Everybody who calls `steps.reply` gets the email for free, including the API in D14.

```bash
uv run manage.py makemigrations jobs
uv run manage.py makemigrations desk -n mail
uv run manage.py migrate
```

Try it. Grace replies, and the worker does what's ready:

```text
$ uv run manage.py worker --once
Content-Type: text/plain; charset="utf-8"
Content-Transfer-Encoding: 7bit
MIME-Version: 1.0
Subject: Re: #2 Printer on fire
From: Emberdesk <desk@localhost>
To: ada@example.org
Date: Thu, 24 Dec 2026 10:11:38 +0000
Message-ID: <reply-1@127.0.0.1>
Auto-Submitted: auto-generated

Hello Ada,

Grace replied to "Printer on fire":

Is it still burning? Please don't use water.

Read it and answer here:
http://127.0.0.1:8000/tickets/2/


-------------------------------------------------------------------------------
1 jobs
```

For normal work, open a second terminal and leave `uv run manage.py worker` running next to `runserver`. You can start three of them. They share the work without knowing about each other.

## Step 6: once a day

`desk/management/commands/send_summaries.py`:

```python
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from desk.models import Summary
from desk.tasks import send_summary


class Command(BaseCommand):
    help = "Send each agent the summary of the day. Running it twice sends nothing twice."

    def handle(self, **options):
        number = 0
        for agent in get_user_model().objects.filter(is_agent=True, is_active=True):
            with transaction.atomic():
                summary, new = Summary.objects.get_or_create(agent=agent, day=timezone.localdate())
                if new:
                    send_summary.enqueue(summary.pk)
                    number += 1
        self.stdout.write(f"{number} summaries")
```

Something has to start it each morning. On Linux and macOS that's `cron` (D18 has a timer for the server):

```text
0 7 * * 1-5  cd /srv/emberdesk && uv run manage.py send_summaries
```

What if it runs twice, because somebody starts it by hand to see whether it works? The rule in the table allows one summary for each agent and day. `get_or_create` finds the first one, `new` is false, and nothing happens. **If a job may run twice, make the second time harmless.** That's easier than making sure that it never happens.

## Step 7: tests

A small file with two tasks to play with, `jobs/tests/tasks.py`:

```python
from django.tasks import task

calls = []


@task
def note(word):
    calls.append(word)


@task
def fail():
    raise ConnectionError("the mail server is asleep")
```

`jobs/tests/test_jobs.py`:

```python
import threading
from datetime import timedelta

from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from jobs import worker
from jobs.models import Job

from .tasks import calls, fail, note


def time_passes(**much):
    Job.objects.to_do().update(run_after=timezone.now() - timedelta(**much))


class JobTests(TestCase):
    def setUp(self):
        calls.clear()

    def test_a_job_runs_once(self):
        note.enqueue("spark")
        self.assertEqual(calls, [])
        self.assertEqual((worker.work_off(), worker.work_off()), (1, 0))
        self.assertEqual(calls, ["spark"])

    def test_no_job_without_the_change_it_belongs_to(self):
        try:
            with transaction.atomic():
                note.enqueue("ghost")
                raise ZeroDivisionError
        except ZeroDivisionError:
            pass
        self.assertEqual(worker.work_off(), 0)

    def test_later_means_later(self):
        note.using(run_after=timezone.now() + timedelta(hours=1)).enqueue("later")
        self.assertEqual(worker.work_off(), 0)
        time_passes(seconds=1)
        self.assertEqual(worker.work_off(), 1)

    def test_a_failure_is_tried_again_with_longer_and_longer_waits(self):
        fail.enqueue()
        waits = []
        with self.assertLogs("jobs.worker", "WARNING"):
            while Job.objects.to_do().exists():
                worker.work_off()
                waits.append(Job.objects.get().run_after - timezone.now())
                time_passes(seconds=1)
        self.assertEqual(len(waits), worker.MOST_ATTEMPTS)
        self.assertGreater(waits[-1], 20 * waits[0])
        job = Job.objects.get()
        self.assertTrue(job.failed)
        self.assertIn("the mail server is asleep", job.error)

    def test_a_worker_dies(self):
        note.enqueue("spark")
        worker.claim()  # and then the power goes out
        self.assertEqual(worker.work_off(), 0)
        time_passes(seconds=1)
        self.assertEqual(worker.work_off(), 1)
        self.assertEqual(calls, ["spark"])

    def test_a_job_that_kills_every_worker_is_given_up(self):
        note.enqueue("poison")
        for _ in range(worker.MOST_ATTEMPTS):
            worker.claim()
            time_passes(seconds=1)
        worker.work_off()
        self.assertEqual(calls, [])
        self.assertTrue(Job.objects.get().failed)

    def test_a_worker_that_was_too_slow_changes_nothing(self):
        note.enqueue("slow")
        slow = worker.claim()
        time_passes(seconds=1)
        worker.claim()  # somebody else has it now
        worker.run(slow)
        self.assertIsNone(Job.objects.get().finished)


class ManyWorkersTests(TransactionTestCase):
    def test_no_job_is_done_twice(self):
        calls.clear()
        for number in range(40):
            note.enqueue(number)

        def work():
            try:
                worker.work_off()
            finally:
                connection.close()

        threads = [threading.Thread(target=work) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        self.assertEqual(sorted(calls), list(range(40)))
```

`time_passes` moves the jobs into the past, so no test has to wait. `claim()` without `run()` is a worker that died: that's all it takes to pull the plug in a test.

`desk/tests/test_mail.py`:

```python
from io import StringIO
from unittest import mock

from django.core import mail
from django.core.management import call_command
from django.test import TestCase

from desk import steps, tasks
from desk.models import Status, Summary
from jobs.models import Job
from jobs.worker import work_off

from .base import People


class MailTests(People, TestCase):
    def setUp(self):
        self.make_people()
        self.printer = self.ticket()
        steps.move(self.printer.pk, Status.OPEN, by=self.grace)

    def reply(self, by, text="Is it still burning?", **options):
        answer = steps.reply(self.printer.pk, text, by=by, **options)
        work_off()
        return answer

    def test_the_other_side_gets_an_email(self):
        self.reply(self.grace)
        self.reply(self.ada)
        self.reply(self.linus)
        self.assertEqual(
            [m.to for m in mail.outbox], [[self.ada.email], [self.grace.email], [self.ada.email]]
        )
        self.assertIn(f"http://127.0.0.1:8000/tickets/{self.printer.pk}/", mail.outbox[0].body)

    def test_nobody_hears_about_internal_notes(self):
        self.reply(self.grace, internal=True)
        self.assertEqual((mail.outbox, Job.objects.count()), ([], 0))

    def test_running_twice_sends_once(self):
        answer = self.reply(self.grace)
        tasks.tell_about_reply.call(answer.pk)
        self.assertEqual(len(mail.outbox), 1)

    def test_the_reply_is_saved_even_if_the_mail_server_is_down(self):
        down = mock.patch("django.core.mail.EmailMessage.send", side_effect=ConnectionRefusedError)
        with down, self.assertLogs("jobs.worker", "WARNING"):
            answer = self.reply(self.grace)
        self.assertIsNone(self.printer.replies.get().told)
        Job.objects.update(run_after=answer.created)
        work_off()
        self.assertEqual(len(mail.outbox), 1)

    def test_a_line_break_in_the_title_cant_add_a_header(self):
        self.printer.title = "Fire\r\nBcc: everyone@example.org"
        self.printer.save()
        self.reply(self.grace, "It's <hot>")
        message = mail.outbox[0]
        self.assertEqual(message.subject, f"Re: #{self.printer.pk} Fire Bcc: everyone@example.org")
        self.assertEqual(message.recipients(), [self.ada.email])
        self.assertIn("It's <hot>", message.body)

    def test_one_summary_a_day(self):
        self.ticket("No coffee")
        for _ in range(2):
            call_command("send_summaries", stdout=StringIO())
            work_off()
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), [self.grace.email, self.linus.email])
        body = next(m.body for m in mail.outbox if m.to == [self.grace.email])
        self.assertIn("1 new ticket ", body)
        self.assertIn("Printer on fire", body)
        self.assertEqual(Summary.objects.exclude(sent=None).count(), 2)
```

In tests, Django never really sends anything. All emails land in `mail.outbox`.

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 56 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
........................................................
----------------------------------------------------------------------
Ran 56 tests in 2.764s

OK
Destroying test database for alias 'default'...
```

## How it works

**Why can't you have "exactly once"?** The worker sends the email, and then writes down that it did. Between the two, the power goes out. The next worker sees "not sent" and sends it again. Write it down first, and with the same bad luck the email is never sent. There's no third order. You can choose between **at least once** and **at most once**, and that's all, in every system in the world.

For an email about a reply, twice is better than never. So this queue does "at least once", and each task makes a second run harmless as far as it can: it looks at `told` first, and sends the same `Message-ID`.

For moving money, neither is good enough, and there's a different trick: the other side has to help, by remembering a number for each payment. You did that from the other side in D9, with `form_key`, and you'll do it for real in D20.

**Isn't a real queue faster?** Redis can do many thousands of jobs a second, and this table maybe a few hundred. How many replies does your help desk get in a second? The table comes with your backups, needs no second server, and you can ask it questions with SQL.

## Practice

**1.** The email about a reply has to go out within a minute. All workers are busy with a job that takes an hour. What can you do?

:::answer
Use two queues. `@task(queue_name="slow")` puts the long ones in their own, the table gets a column for it, and `worker --queue slow` only takes those. One worker always stays free for the quick ones. And look at `LEASE`: with an hour-long job and five minutes, a second worker starts the same job while the first is still on it.
:::

**2.** The table `jobs_job` grows forever. Write the line that cleans it up. What must it never delete?

:::answer
`Job.objects.filter(finished__lt=timezone.now() - timedelta(days=30)).delete()`, in a command that runs each night. It must never touch failed jobs, or those that still have to run. This filter can't, because both have an empty `finished`, and a comparison with an empty value is never true.
:::

**3.** You rename `tell_about_reply` to `notify` and put the new version on the server. What happens to the jobs that are waiting?

:::answer
They have the old name, so `import_string` fails and they're tried again for an hour. Then they're marked as failed. Keep the old name for one release: `tell_about_reply = notify`. The same goes for the arguments: a new one needs a default value. A job is a message to a future version of your code.
:::

> [!PROJECT]
> **Forgot your password?** Django has a page for this, at `/accounts/password_reset/`. It sends the email inside the view. That's slow, and it also gives something away: for an address with an account the page takes longer than for one without. With a stopwatch, somebody can find out who uses your help desk. Send this email through the queue, so that the page does exactly the same work for every address. Test that, and that the link works once.

:::hint
Replace `save` in a class based on `PasswordResetForm`, and give it to `PasswordResetView.as_view(form_class=…)`, above the `include`. Let the **task** find out whether there's an account, and let it make the link, too. If the link were in the job's arguments, everybody who can read the table could change passwords.
:::

:::solution Project solution
`accounts/tasks.py`:

```python
from django.conf import settings
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.tokens import default_token_generator
from django.tasks import task
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from desk.tasks import send


@task
def send_password_link(email):
    for user in PasswordResetForm().get_users(email):
        token = default_token_generator.make_token(user)
        args = [urlsafe_base64_encode(force_bytes(user.pk)), token]
        link = settings.SITE_URL + reverse("password_reset_confirm", args=args)
        subject = "Choose a new password for Emberdesk"
        send(f"password-{token}", user, subject, "accounts/mail/password.txt", link=link)
```

`accounts/forms.py`:

```python
from django.contrib.auth.forms import PasswordResetForm

from .tasks import send_password_link


class QuietPasswordResetForm(PasswordResetForm):
    """The same work for every address, so nobody can find out who has an account."""

    def save(self, **kwargs):
        send_password_link.enqueue(self.cleaned_data["email"])
```

`accounts/templates/accounts/mail/password.txt`:

```text
{% autoescape off %}Hello {{ person.get_short_name }},

somebody asked for a new password for your account. If it was you:
{{ link }}

If it wasn't you, do nothing. Your password stays as it is.
{% endautoescape %}
```

`config/urls.py`:

```python
from django.contrib import admin
from django.contrib.auth.views import PasswordResetView
from django.urls import include, path

from accounts.forms import QuietPasswordResetForm

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "accounts/password_reset/",
        PasswordResetView.as_view(form_class=QuietPasswordResetForm),
        name="password_reset",
    ),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("desk.urls")),
]
```

`accounts/tests/test_password.py`:

```python
import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from jobs.models import Job
from jobs.worker import work_off


class PasswordTests(TestCase):
    def setUp(self):
        self.ada = get_user_model().objects.create_user("ada@example.org", "old-old-old-old", name="Ada")

    def ask(self, email):
        with self.assertNumQueries(1):  # one job, whoever it is
            return self.client.post(reverse("password_reset"), {"email": email})

    def test_the_answer_says_nothing_about_who_has_an_account(self):
        known, unknown = self.ask("ada@example.org"), self.ask("nobody@example.org")
        self.assertEqual((known.status_code, known.url), (unknown.status_code, unknown.url))
        self.assertEqual(Job.objects.count(), 2)
        work_off()
        self.assertEqual([message.to for message in mail.outbox], [["ada@example.org"]])

    def test_the_link_works_once(self):
        self.ask("ADA@example.org")
        work_off()
        link = re.search(r"http://127.0.0.1:8000(\S+)", mail.outbox[0].body)[1]
        page = self.client.get(link, follow=True)
        new = {"new_password1": "ember-in-the-dark", "new_password2": "ember-in-the-dark"}
        self.client.post(page.redirect_chain[-1][0], new)
        self.ada.refresh_from_db()
        self.assertTrue(self.ada.check_password("ember-in-the-dark"))
        self.assertFalse(self.client.get(link, follow=True).context["validlink"])
```

`assertNumQueries(1)` is the proof: one row is written, whoever asks. The link stops working after the first use, because the password is part of what Django signs.
:::

## Quick reference

| Task | How |
|---|---|
| Define a task | `@task` on a function in a module |
| Queue it | `my_task.enqueue(1, name="x")` |
| Queue it for later | `my_task.using(run_after=when).enqueue(…)` |
| Run it now, in a test | `my_task.call(…)` |
| With a queue outside the database | `transaction.on_commit(lambda: my_task.enqueue(…))` |
| Run a worker | `manage.py worker`, or `worker --once` |
| Write an email | `EmailMessage(subject=…, body=…, to=[…], headers={…}).send()` |
| Text for an email | `render_to_string("….txt", {…})`, with `autoescape off` |
| Emails in tests | `mail.outbox` |

## Self-check

**Q1.** Why does the task get the reply's number and not its text?

:::answer
The number leads to the newest version. If the reply has been changed or withdrawn in the meantime, the task sees that. Also, everything you pass on is stored in the table a second time, and gets into the logs.
:::

**Q2.** Why does `run` check `attempts` when it writes down the result?

:::answer
A worker can be very slow, longer than its lease. Then another worker has started the same job. If the slow one now writes "finished" or "failed", it overwrites what the other is doing. The number of attempts says whose turn it is.
:::

**Q3.** What's wrong with retrying at once, eight times in a row?

:::answer
If the mail server is restarting, all eight attempts are over in a second, and the job has failed for good. Longer and longer waits give the other side time to recover, and they put less load on it.
:::

> [!CHECK]
> You're done with D12 when a reply leads to an email in the worker's terminal, a worker that you kill in the middle loses nothing, and all tests pass. Now there's a lot to protect: [D13, attack your own site](/tracks/django/d13-attack-your-own-site).
