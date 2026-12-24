---
title: "D22: An app for other people's projects"
group: "Part 3: Full-scale projects"
summary: "Take the job queue out of Emberdesk, make it work in projects that you'll never see, and publish it without breaking anybody's site."
decks: [python, sql]
---
## What you'll build

Emberdesk has a good job queue, the app `jobs` from D12. Next month you'll want it in another project. You could copy the folder. Then you'd have two copies, and after a year two different ones.

Instead, you'll make a package from it, `django-emberjobs`. Everyone can install it with one line, and you can improve it for all of them at once. That's harder than it sounds. From now on, your code runs in projects that you **don't know and can't see**, with other databases, other settings and other versions. And if you make a mistake, other people's sites break.

## What you'll learn

- What a Python package needs, and what has to be in it
- Code that doesn't assume anything about the project around it
- Settings that complain when they're wrong
- Tests with twelve combinations of versions, in a few seconds
- Migrations for databases that you'll never see
- Publishing without a password, and version numbers as a promise

## Step 1: should you?

Before you publish something, ask three questions:

1. **Does it exist already?** Look on [PyPI](https://pypi.org) and [Django Packages](https://djangopackages.org). There are good job queues for Django. This one is for learning, and it's small enough to understand completely.
2. **Is it one thing?** "The useful parts of Emberdesk" isn't a package. "Django's Tasks in a table" is.
3. **Will you look after it?** A package is a pet, not a toy. You don't have to answer every wish. But write into the README what people can expect.

> [!NOTE]
> The names on PyPI are given once. If you publish your own copy, choose a name of your own, such as `django-emberjobs-ada`. For the first try there's [TestPyPI](https://test.pypi.org), a playground where nothing matters.

## Step 2: the shape

```text
django-emberjobs/
├── pyproject.toml          what it is, and what it needs
├── README.md               the first thing that people see
├── CHANGELOG.md            what has changed, for people
├── LICENSE                 without one, nobody may use it
├── src/emberjobs/          the app, and only this gets installed
│   ├── apps.py  models.py  backend.py  worker.py  admin.py
│   ├── migrations/
│   └── management/commands/emberjobs.py
├── tests/                  with a tiny project of their own
└── matrix.py
```

Why `src/`? Without it, Python finds the folder `emberjobs` in your working directory, whether it's installed or not. Your tests would pass, even if half the files are missing in the package. With `src/`, the tests can only see what's really installed.

`pyproject.toml`:

```toml
[build-system]
requires = ["uv_build>=0.11,<0.12"]
build-backend = "uv_build"

[project]
name = "django-emberjobs"
version = "1.0.0"
description = "Django's Tasks in a table of your own database. No extra server."
readme = "README.md"
license = "MIT"
license-files = ["LICENSE"]
requires-python = ">=3.12"
dependencies = ["django>=6.0"]
classifiers = [
    "Development Status :: 5 - Production/Stable",
    "Environment :: Web Environment",
    "Framework :: Django",
    "Framework :: Django :: 6.0",
    "Framework :: Django :: 6.1",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Programming Language :: Python :: 3.14",
]

[project.urls]
Source = "https://github.com/YOU/django-emberjobs"
Changelog = "https://github.com/YOU/django-emberjobs/blob/main/CHANGELOG.md"

[dependency-groups]
dev = ["psycopg[binary]>=3.3", "ruff>=0.17"]

[tool.uv.build-backend]
module-name = "emberjobs"

[tool.ruff]
line-length = 110

[tool.ruff.lint]
select = ["E", "F", "I", "B", "DJ", "S", "UP", "SIM"]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["S105", "S106"]
"**/migrations/*" = ["E501", "I001"]
```

Two lines deserve a thought:

- **`django>=6.0`**, without an upper limit. In a project you pin versions exactly, because you want the same thing everywhere. In a package you say as little as possible. If you wrote `<6.2`, nobody could try your package with 6.2, even if it works.
- **Psycopg isn't there.** Your package works with it, but it doesn't need it. Somebody with SQLite shouldn't have to install it.

## Step 3: nothing is certain any more

In Emberdesk, a lot was simply true: the database is PostgreSQL, it's called `default`, and a job never takes longer than five minutes. Look at each of these sentences, and ask what happens if it's wrong.

### The names

`src/emberjobs/apps.py`:

```python
from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class EmberjobsConfig(AppConfig):
    name = "emberjobs"
    label = "emberjobs"  # in every table and every migration, so it never changes again
    verbose_name = _("Background jobs")
    default_auto_field = "django.db.models.BigAutoField"  # ours, whatever the project uses
```

The app was called `jobs`. In a stranger's project there may be a `jobs` already, for the open positions. The `label` becomes part of every table name. Once somebody has installed it, you can never change it again. So take the name of the package. The same goes for the command: it's `manage.py emberjobs` now, and not `manage.py worker`.

`default_auto_field` belongs in here as well. Without it, the type of your ids would depend on the settings of the project. Then `makemigrations` finds a "change" in **your** app, and writes a migration into a folder that's overwritten with the next update.

### The database

`src/emberjobs/models.py`:

```python
from uuid import uuid4

from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class JobQuerySet(models.QuerySet):
    def to_do(self):
        return self.filter(finished=None, failed=False)


class Job(models.Model):
    """One call of a task. It's ready when `run_after` is over and it's neither finished nor failed."""

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    task = models.CharField(_("task"), max_length=500)
    queue = models.CharField(_("queue"), max_length=100)
    args = models.JSONField(_("arguments"), default=list)
    kwargs = models.JSONField(_("named arguments"), default=dict)
    run_after = models.DateTimeField(_("run after"), default=timezone.now)
    attempts = models.PositiveSmallIntegerField(_("attempts"), default=0)
    created = models.DateTimeField(_("created"), auto_now_add=True)
    finished = models.DateTimeField(_("finished"), null=True, blank=True)
    failed = models.BooleanField(_("failed"), default=False)
    error = models.TextField(_("error"), blank=True)

    objects = JobQuerySet.as_manager()

    class Meta:
        verbose_name = _("job")
        verbose_name_plural = _("jobs")
        ordering = ["run_after"]
        indexes = [
            models.Index(
                fields=["queue", "run_after"],
                condition=Q(finished=None, failed=False),
                name="emberjobs_to_do",
            )
        ]

    def __str__(self):
        return f"{self.task.rpartition('.')[2]} {self.pk}"
```

`gettext_lazy` marks the words that people see. Others can translate them, without you having to know their language.

And the worker, `src/emberjobs/worker.py`:

```python
import logging
import random
from contextlib import nullcontext
from datetime import timedelta
from traceback import format_exception

from django.db import connections, router, transaction
from django.utils import timezone
from django.utils.module_loading import import_string

from .models import Job

log = logging.getLogger("emberjobs")


class Worker:
    def __init__(self, backend, queues=None):
        self.backend = backend
        self.queues = queues or sorted(backend.queues)
        self.database = router.db_for_write(Job)  # not every project keeps everything in "default"

    def claim(self):
        """Take the next job, or None. If this worker dies, the job is ready again when the lease is over."""
        while True:
            job, ours = self._try_to_claim()
            if job is None or ours:
                return job

    def _try_to_claim(self):
        can_skip = connections[self.database].features.has_select_for_update_skip_locked
        with transaction.atomic(using=self.database) if can_skip else nullcontext():
            now = timezone.now()
            jobs = Job.objects.using(self.database).to_do()
            if self.queues:  # QUEUES = [] in the settings means: any name is fine
                jobs = jobs.filter(queue__in=self.queues)
            if can_skip:
                jobs = jobs.select_for_update(skip_locked=True)
            job = jobs.filter(run_after__lte=now).order_by("run_after").first()
            if job is None:
                return None, False
            before = {"attempts": job.attempts, "run_after": job.run_after}
            job.attempts += 1
            job.run_after = now + self.backend.lease
            if job.attempts > self.backend.option("ATTEMPTS"):
                job.failed, job.error = True, job.error or "The worker died each time it tried this."
            # SQLite can't lock a row. There, whoever is first to change it has it
            ours = (
                Job.objects.using(self.database)
                .filter(pk=job.pk, **before)
                .update(attempts=job.attempts, run_after=job.run_after, failed=job.failed, error=job.error)
            )
            return job, bool(ours)

    def run(self, job):
        try:
            import_string(job.task).call(*job.args, **job.kwargs)
        except Exception as error:
            log.warning("%s failed, attempt %s: %r", job, job.attempts, error)
            wait = self.backend.option("WAIT") * 2 ** (job.attempts - 1) * random.uniform(0.8, 1.2)  # noqa: S311
            change = {
                "error": "".join(format_exception(error))[-5000:],
                "failed": job.attempts >= self.backend.option("ATTEMPTS"),
                "run_after": timezone.now() + timedelta(seconds=wait),
            }
        else:
            change = {"finished": timezone.now(), "error": ""}
        # Only if it's still ours: when the lease is over, somebody else may have started it again
        Job.objects.using(self.database).filter(pk=job.pk, attempts=job.attempts).update(**change)

    def work_off(self, stopped=lambda: False):
        """Do everything that's ready, or as much as there's time for, and say how many jobs that was."""
        done = 0
        while not stopped() and (job := self.claim()):
            if not job.failed:
                self.run(job)
            done += 1
        return done
```

Compare it with the one from D12:

- `router.db_for_write(Job)` asks which database the jobs are in. Big projects have several.
- `SKIP LOCKED` exists in PostgreSQL, but not in SQLite. Don't ask **which** database it is. Ask **what it can do**: `features.has_select_for_update_skip_locked`. Then it also works with databases that you've never heard of.
- Without a lock, two workers may see the same job. So the `update` asks again whether the job is still as it was. Only one of them gets a 1. You know this trick from the mugs in D20.

### The settings

`src/emberjobs/backend.py`:

```python
from datetime import timedelta

from django.apps import apps
from django.core import checks
from django.tasks.backends.base import BaseTaskBackend
from django.tasks.base import TaskResult, TaskResultStatus
from django.tasks.exceptions import InvalidTask
from django.tasks.signals import task_enqueued
from django.utils import timezone

DEFAULTS = {"LEASE": 300, "ATTEMPTS": 8, "WAIT": 15}


class TableBackend(BaseTaskBackend):
    supports_defer = True
    supports_async_task = True

    @property
    def lease(self):
        """A job may take this long. Then its worker counts as dead, and somebody else starts again."""
        return timedelta(seconds=self.option("LEASE"))

    def option(self, name):
        return self.options.get(name, DEFAULTS[name])

    def validate_task(self, task):
        super().validate_task(task)
        if task.takes_context:
            raise InvalidTask("emberjobs doesn't support takes_context.")

    def enqueue(self, task, args, kwargs):
        from .models import Job  # not at the top, or check() can't say what's wrong without the app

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
            queue=task.queue_name,
            args=result.args,
            kwargs=result.kwargs,
            run_after=task.run_after or result.enqueued_at,
        )
        object.__setattr__(result, "id", str(job.pk))
        task_enqueued.send(type(self), task_result=result)
        return result

    def check(self, **kwargs):
        """Runs with `manage.py check`, and each time somebody starts runserver or the tests."""
        yield from super().check(**kwargs)
        if not apps.is_installed("emberjobs"):
            yield checks.Error(
                "The backend needs its table.", hint='Add "emberjobs" to INSTALLED_APPS.', id="emberjobs.E001"
            )
        for name, value in self.options.items():
            if name not in DEFAULTS:
                yield checks.Error(
                    f"TASKS[{self.alias!r}] has an unknown option {name!r}.",
                    hint=f"The options are {', '.join(DEFAULTS)}.",
                    id="emberjobs.E002",
                )
            elif not isinstance(value, int) or value < 1:
                yield checks.Error(
                    f"{name} in TASKS[{self.alias!r}] has to be a whole number above 0, not {value!r}.",
                    id="emberjobs.E003",
                )
```

Everything can be set, and nothing has to be. Good defaults are the best documentation.

`check` is a small courtesy with a big effect. Somebody writes `LEESE` instead of `LEASE`. Without the check, nothing happens: no error, and the setting doesn't work. They'd search for an hour. With it:

```text
$ uv run manage.py check
SystemCheckError: System check identified some issues:

ERRORS:
?: (emberjobs.E002) TASKS['default'] has an unknown option 'LEESE'.
	HINT: The options are LEASE, ATTEMPTS, WAIT.
```

And be honest about what you can't do. `validate_task` refuses `takes_context`, and the base class refuses priorities as long as we don't support them. Refusing is much better than ignoring it in silence.

:::solution The command and the admin
`src/emberjobs/management/commands/emberjobs.py`:

```python
import logging
import signal
import threading

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, close_old_connections
from django.tasks import DEFAULT_TASK_BACKEND_ALIAS, task_backends
from django.tasks.exceptions import InvalidTaskBackend

from emberjobs.backend import TableBackend
from emberjobs.worker import Worker

log = logging.getLogger("emberjobs")


class Command(BaseCommand):
    help = "Do the jobs in the table, until somebody presses Ctrl+C."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Do what's ready, then stop.")
        parser.add_argument("--backend", default=DEFAULT_TASK_BACKEND_ALIAS, help="Its name in TASKS.")
        parser.add_argument("--queue", action="append", help="Only this one. Can be given several times.")

    def handle(self, *args, once, backend, queue, **options):
        try:
            chosen = task_backends[backend]
        except InvalidTaskBackend as error:
            raise CommandError(str(error)) from None
        if not isinstance(chosen, TableBackend):
            raise CommandError(f"TASKS[{backend!r}] isn't an emberjobs backend.")
        if unknown := set(queue or ()) - (chosen.queues or set(queue or ())):
            raise CommandError(f"There's no queue {', '.join(sorted(unknown))} in the settings.")
        worker = Worker(chosen, queue)
        if once:
            self.stdout.write(f"{worker.work_off()} jobs")
            return
        stop = threading.Event()
        for number in (signal.SIGINT, signal.SIGTERM):
            signal.signal(number, lambda *_: stop.set())
        self.stdout.write("Waiting for jobs")
        while not stop.is_set():
            close_old_connections()
            try:
                worker.work_off(stop.is_set)
            except DatabaseError:
                log.exception("the database doesn't answer, trying again")
                stop.wait(5)
            stop.wait(1)
        self.stdout.write("Stopped")
```

`src/emberjobs/admin.py`:

```python
from django.contrib import admin
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ["__str__", "queue", "attempts", "run_after", "finished", "failed"]
    list_filter = ["failed", ("finished", admin.EmptyFieldListFilter), "queue"]
    readonly_fields = [field.name for field in Job._meta.fields]
    search_fields = ["task"]
    actions = ["try_again"]

    def has_add_permission(self, request):
        return False

    @admin.action(description=_("Try again"), permissions=["change"])
    def try_again(self, request, jobs):
        number = jobs.filter(finished=None).update(failed=False, attempts=0, run_after=timezone.now())
        text = ngettext("%d job will be tried again.", "%d jobs will be tried again.", number)
        self.message_user(request, text % number)
```

`src/emberjobs/__init__.py`:

```python
"""Django's Tasks in a table of your own database."""

from importlib.metadata import version

__version__ = version("django-emberjobs")
```

Nothing else belongs in `__init__.py`. If it imported the models, Django would complain at the start, because the apps aren't loaded yet at that moment.
:::

## Step 4: a tiny project for the tests

An app can't run alone. So the tests bring a project with them, the smallest that works. `tests/settings.py`:

```python
"""The smallest project that the app can live in."""

import os
import tempfile
from pathlib import Path

SECRET_KEY = "only for the tests"
USE_TZ = True
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "emberjobs",
]
MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]
ROOT_URLCONF = "tests.urls"
TASKS = {"default": {"BACKEND": "emberjobs.backend.TableBackend", "QUEUES": ["default", "email"]}}

if os.environ.get("TEST_DATABASE") == "postgresql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "HOST": os.environ.get("PGHOST", "127.0.0.1"),
            "USER": os.environ.get("PGUSER", "emberdesk"),
            "PASSWORD": os.environ.get("PGPASSWORD", "emberdesk"),
            "NAME": os.environ.get("PGDATABASE", "postgres"),
            "TEST": {"NAME": f"test_emberjobs_{os.getpid()}"},  # so that several can run at once
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": "unused",
            "TEST": {"NAME": Path(tempfile.gettempdir()) / f"test_emberjobs_{os.getpid()}.sqlite3"},
            "OPTIONS": {"transaction_mode": "IMMEDIATE"},
        }
    }
```

:::solution The tests
`tests/urls.py`:

```python
from django.contrib import admin
from django.urls import path

urlpatterns = [path("admin/", admin.site.urls)]
```

`tests/tasks.py`:

```python
from django.tasks import task

done = []


@task
def note(text, *, loud=False):
    done.append(text.upper() if loud else text)


@task
def broken():
    raise ValueError("no coal")


@task(queue_name="email")
def write(to):
    done.append(f"to {to}")


@task
async def later(text):
    done.append(text)
```

`tests/test_jobs.py`:

```python
import threading
from datetime import timedelta
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.db import connection, transaction
from django.tasks import task_backends
from django.tasks.exceptions import InvalidTask
from django.tasks.signals import task_enqueued
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from emberjobs.models import Job
from emberjobs.worker import Worker

from . import tasks


def options(**values):
    return override_settings(
        TASKS={"default": {"BACKEND": "emberjobs.backend.TableBackend", "OPTIONS": values}}
    )


class JobTests(TestCase):
    def setUp(self):
        tasks.done.clear()

    def worker(self, *queues):
        return Worker(task_backends["default"], queues)

    def due(self):
        """As if the time to wait were over."""
        Job.objects.update(run_after=timezone.now())

    def test_from_the_call_to_the_work(self):
        heard = []
        task_enqueued.connect(receiver := lambda task_result, **_: heard.append(task_result.id))
        self.addCleanup(task_enqueued.disconnect, receiver)
        result = tasks.note.enqueue("hello", loud=True)
        tasks.later.enqueue("async, too")
        self.assertEqual(heard[0], result.id)
        self.assertEqual(self.worker().work_off(), 2)
        self.assertEqual(tasks.done, ["HELLO", "async, too"])
        self.assertIsNotNone(Job.objects.get(pk=result.id).finished)

    def test_no_job_without_its_transaction(self):
        with self.assertRaises(OSError), transaction.atomic():
            tasks.note.enqueue("never")
            raise OSError
        self.assertEqual(self.worker().work_off(), 0)

    def test_queues(self):
        tasks.write.enqueue("ada")
        tasks.note.enqueue("hello")
        self.assertEqual(self.worker("email").work_off(), 1)
        self.assertEqual(tasks.done, ["to ada"])
        with self.assertRaises(InvalidTask):
            tasks.note.using(queue_name="nobody")

    def test_not_before_its_time(self):
        tasks.note.using(run_after=timezone.now() + timedelta(hours=1)).enqueue("later")
        self.assertEqual(self.worker().work_off(), 0)

    @options(ATTEMPTS=2)
    def test_failing_until_it_is_enough(self):
        tasks.broken.enqueue()
        with self.assertLogs("emberjobs", "WARNING"):
            self.worker().work_off()
            self.assertFalse(Job.objects.get().failed)
            self.due()
            self.worker().work_off()
        job = Job.objects.get()
        self.assertTrue(job.failed)
        self.assertIn("ValueError: no coal", job.error)

    @options(ATTEMPTS=2)
    def test_workers_that_die(self):
        tasks.note.enqueue("heavy")
        for _ in range(2):
            self.assertFalse(self.worker().claim().failed)  # and then nothing more is heard of this worker
            self.assertIsNone(self.worker().claim())  # it's still in its hands
            self.due()
        self.assertTrue(self.worker().claim().failed)

    def test_too_slow(self):
        tasks.broken.enqueue()
        slow = self.worker().claim()
        self.due()
        self.worker().claim()
        with self.assertLogs("emberjobs", "WARNING"):
            self.worker().run(slow)
        self.assertEqual(Job.objects.get().error, "")  # the second worker decides, not the first


class RaceTests(TransactionTestCase):
    def test_each_job_once(self):
        """Twenty jobs, four workers."""
        tasks.done.clear()
        for i in range(20):
            tasks.note.enqueue(str(i))

        def work():
            Worker(task_backends["default"]).work_off()
            connection.close()

        threads = [threading.Thread(target=work) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(tasks.done, key=int), [str(i) for i in range(20)])


class ProjectTests(TestCase):
    """What the people see who install this."""

    def problems(self):
        return [problem.id for problem in task_backends["default"].check()]

    def test_mistakes_in_the_settings(self):
        self.assertEqual(self.problems(), [])
        with options(LEESE=5):
            self.assertEqual(self.problems(), ["emberjobs.E002"])
        with options(LEASE="5 minutes"):
            self.assertEqual(self.problems(), ["emberjobs.E003"])
        with self.modify_settings(INSTALLED_APPS={"remove": "emberjobs"}):
            self.assertEqual(self.problems(), ["emberjobs.E001"])

    def test_the_command(self):
        tasks.write.enqueue("ada")
        call_command("emberjobs", "--once", "--queue", "default", stdout=(out := StringIO()))
        call_command("emberjobs", "--once", stdout=out)
        self.assertEqual(out.getvalue(), "0 jobs\n1 jobs\n")
        for wrong in (["--queue", "mail"], ["--backend", "other"]):
            with self.assertRaises(CommandError):
                call_command("emberjobs", "--once", *wrong)

    def test_no_migration_is_missing(self):
        call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())

    def test_the_admin(self):
        self.client.force_login(User.objects.create_superuser("boss"))
        tasks.note.enqueue("hello")
        job = Job.objects.get()
        Job.objects.update(failed=True, attempts=8)
        data = {"action": "try_again", "_selected_action": [job.pk]}
        page = self.client.post("/admin/emberjobs/job/", data, follow=True)
        self.assertContains(page, "1 job will be tried again.")
        self.assertEqual(self.client.get(f"/admin/emberjobs/job/{job.pk}/change/").status_code, 200)
```
:::

There's no `manage.py`. `python -m django` does the same, if you tell it where the settings are. In the folder with `pyproject.toml`, write the migration and try it:

```bash
export DJANGO_SETTINGS_MODULE=tests.settings PYTHONPATH=.
uv run python -m django makemigrations emberjobs
uv run python -m django test
```

Look at `test_no_migration_is_missing`. If you change the model and forget the migration, then `makemigrations` in the projects of **all your users** would write one. This test costs three lines, and every reusable app should have it.

## Step 5: all the versions

The README says: Python 3.12 to 3.14, Django 6.0 and 6.1, PostgreSQL and SQLite. That's 3 × 2 × 2 = 12 combinations. Whatever you haven't tried, you can't promise. `matrix.py`:

```python
"""Run the tests with every version that we promise: uv run matrix.py"""

import itertools
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

PYTHONS = ["3.12", "3.13", "3.14"]
DJANGOS = ["6.0", "6.1"]
DATABASES = ["sqlite", "postgresql"]


def run(versions):
    python, django, database = versions
    command = ["uv", "run", "--isolated", "--python", python, "--with", f"django~={django}.0"]
    command += ["python", "-W", "error::DeprecationWarning", "-m", "django", "test"]
    env = {**os.environ, "TEST_DATABASE": database, "PYTHONPATH": ".", "DJANGO_SETTINGS_MODULE": "tests.settings"}
    return subprocess.run(command, env=env, capture_output=True, text=True)  # noqa: S603


if __name__ == "__main__":
    everything = list(itertools.product(PYTHONS, DJANGOS, DATABASES))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, everything))
    for (python, django, database), result in zip(everything, results, strict=True):
        print(f"Python {python}, Django {django}, {database:11} {'failed' if result.returncode else 'ok'}")
    broken = [result for result in results if result.returncode]
    if broken:
        sys.exit(broken[0].stderr[-3000:])
```

`uv run --isolated` makes a new environment for each combination and throws it away afterwards. uv also fetches a missing Python by itself. `-W error::DeprecationWarning` turns each warning about old features into an error. That way you learn today what the next Django will take away.

```text
$ uv run matrix.py
Python 3.12, Django 6.0, sqlite      ok
Python 3.12, Django 6.0, postgresql  ok
Python 3.12, Django 6.1, sqlite      ok
Python 3.12, Django 6.1, postgresql  ok
Python 3.13, Django 6.0, sqlite      ok
Python 3.13, Django 6.0, postgresql  ok
Python 3.13, Django 6.1, sqlite      ok
Python 3.13, Django 6.1, postgresql  ok
Python 3.14, Django 6.0, sqlite      ok
Python 3.14, Django 6.0, postgresql  ok
Python 3.14, Django 6.1, sqlite      ok
Python 3.14, Django 6.1, postgresql  ok
```

(The PostgreSQL is the one from Emberdesk's `compose.yaml`.)

On GitHub, the same command runs with each push. And every Monday, even if you haven't changed anything, because Django changes without you. `.github/workflows/test.yml`:

```yaml
name: Tests
on:
  push:
    branches: [main]
  pull_request:
  schedule:
    - cron: "0 5 * * 1" # every Monday: has a new Django broken something?
  workflow_call:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      db:
        image: postgres:18-alpine
        env:
          POSTGRES_USER: emberdesk
          POSTGRES_PASSWORD: emberdesk
        ports: ["5432:5432"]
        options: --health-cmd "pg_isready -U emberdesk" --health-interval 2s --health-retries 30
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.4.2
      - run: uv run ruff check
      - run: uv run matrix.py
```

## Step 6: what's in the box?

```text
$ uv build
Building source distribution (uv build backend)...
Building wheel from source distribution (uv build backend)...
Successfully built dist/django_emberjobs-1.0.0.tar.gz
Successfully built dist/django_emberjobs-1.0.0-py3-none-any.whl
$ python3 -m zipfile -l dist/django_emberjobs-1.0.0-py3-none-any.whl
File Name                                             Modified             Size
emberjobs/                                     1980-01-01 00:00:00            0
emberjobs/__init__.py                          1980-01-01 00:00:00          137
emberjobs/admin.py                             1980-01-01 00:00:00          963
emberjobs/apps.py                              1980-01-01 00:00:00          369
emberjobs/backend.py                           1980-01-01 00:00:00         2844
emberjobs/management/                          1980-01-01 00:00:00            0
emberjobs/management/__init__.py               1980-01-01 00:00:00            0
emberjobs/management/commands/                 1980-01-01 00:00:00            0
emberjobs/management/commands/__init__.py      1980-01-01 00:00:00            0
emberjobs/management/commands/emberjobs.py     1980-01-01 00:00:00         2036
emberjobs/migrations/                          1980-01-01 00:00:00            0
emberjobs/migrations/0001_initial.py           1980-01-01 00:00:00         2299
emberjobs/migrations/__init__.py               1980-01-01 00:00:00            0
emberjobs/models.py                            1980-01-01 00:00:00         1596
emberjobs/py.typed                             1980-01-01 00:00:00            0
emberjobs/worker.py                            1980-01-01 00:00:00         3384
django_emberjobs-1.0.0.dist-info/licenses/     1980-01-01 00:00:00            0
django_emberjobs-1.0.0.dist-info/licenses/LICENSE 1980-01-01 00:00:00         1060
django_emberjobs-1.0.0.dist-info/              1980-01-01 00:00:00            0
django_emberjobs-1.0.0.dist-info/WHEEL         1980-01-01 00:00:00           81
django_emberjobs-1.0.0.dist-info/METADATA      1980-01-01 00:00:00         2322
django_emberjobs-1.0.0.dist-info/RECORD        1980-01-01 00:00:00         1323
```

A **wheel** is a ZIP file, and `pip` only unpacks it. Always look inside, once. The classic mistakes are missing templates, missing migrations, or your `.env` in the middle of it. The migrations are here, and the tests aren't.

Now be your own first user. In a new folder, far away from the source:

```bash
mkdir ../tryout && cd ../tryout
uv init --bare
uv add "django~=6.1.4" ../django-emberjobs/dist/django_emberjobs-1.0.0-py3-none-any.whl
uv run django-admin startproject config .
```

Then do exactly what the README says, and nothing else. At the end of `config/settings.py`:

```python
INSTALLED_APPS += ["emberjobs"]
TASKS = {"default": {"BACKEND": "emberjobs.backend.TableBackend"}}
```

With a task `hello` in `config/tasks.py`:

```text
$ uv run manage.py migrate
$ uv run manage.py shell -c "from config.tasks import hello; hello.enqueue('Ada')"
$ uv run manage.py emberjobs --once
Hello Ada, from a package!
1 jobs
```

If you had to do anything that isn't in the README, it's the README that has a bug.

:::solution README.md and CHANGELOG.md
```markdown
# django-emberjobs

Django's own Tasks, kept in a table of your own database. No Redis, no extra server.

- A job is saved in the same transaction as your data: both, or neither.
- Failed jobs are tried again, with longer and longer pauses.
- If a worker dies, another one takes over its job.

## Install

```bash
pip install django-emberjobs
```

```python
INSTALLED_APPS = [..., "emberjobs"]
TASKS = {"default": {"BACKEND": "emberjobs.backend.TableBackend"}}
```

```bash
python manage.py migrate
python manage.py emberjobs     # the worker. Start as many as you like
```

## Use

```python
from django.tasks import task


@task
def send_welcome(user_id): ...


send_welcome.enqueue(user.pk)
```

A job can run twice, for example if a worker dies right after the work. Write your tasks so that this does no harm.

## Options

`TASKS["default"]["OPTIONS"]`:

| Option | Default | Meaning |
|---|---|---|
| `LEASE` | 300 | Seconds that a job may take. After that, another worker starts it again |
| `ATTEMPTS` | 8 | After so many attempts, the job has failed |
| `WAIT` | 15 | Seconds before the second attempt. It doubles each time |

## What it doesn't do

No `takes_context`, no priorities, and no `get_result()`. For thousands of jobs a second, use a real queue.

## Versions

Python 3.12 to 3.14, Django 6.0 and 6.1, PostgreSQL, SQLite, and what else Django supports.
Version numbers follow [SemVer](https://semver.org). What's in this file is a promise, and everything else may change.
```

```markdown
# Changelog

## 1.0.0

- The first version.
```
:::

## Step 7: publish it

The old way was a secret token on GitHub that's allowed to upload to PyPI. Whoever steals it can put bad code into your package, and into the sites of all your users. The new way needs no secret. It's called **trusted publishing**. You tell PyPI once: "releases come from this repository, from the workflow `release.yml`". GitHub then signs a short-lived proof for each run.

On [pypi.org](https://pypi.org/manage/account/publishing/), under *Publishing*, add a "pending publisher" with your GitHub name, the repository, `release.yml` and the environment `pypi`. Then `.github/workflows/release.yml`:

```yaml
name: Release
on:
  push:
    tags: ["v*"]

permissions:
  contents: read

jobs:
  test:
    uses: ./.github/workflows/test.yml
  publish:
    needs: test
    runs-on: ubuntu-latest
    environment: pypi
    permissions:
      contents: read
      id-token: write # this proves to PyPI who we are, so there's no password anywhere
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.4.2
      - name: The tag and the version have to match
        run: test "v$(uv version --short)" = "$GITHUB_REF_NAME"
      - run: uv build
      - run: uv publish
```

A release is then nothing but a tag:

```bash
git tag v1.0.0
git push origin v1.0.0
```

First all twelve combinations are tested, then it's published. For the first try, do it with TestPyPI: register there in the same way, and write `uv publish --publish-url https://test.pypi.org/legacy/`.

> [!WARNING]
> You can't take a version back. A version number that has been used once can never be used again, not even if you delete the files. If 1.0.0 is broken, publish 1.0.1. On PyPI you can "yank" the broken one. Then nobody gets it by accident any more, but whoever has pinned it can still install it.

I've built and tested everything on this page, but I haven't published it on PyPI. The names in `pyproject.toml` are yours to fill in.

## Step 8: a promise with three numbers

With version 1.0.0, you make a promise. The numbers say how it goes on:

| Next version | What it means | Example |
|---|---|---|
| 1.0.**1** | A mistake is repaired. Update without thinking | The worker didn't stop with Ctrl+C |
| 1.**1**.0 | Something new, and all the old things still work | Priorities |
| **2**.0.0 | Something old doesn't work any more. Read first | The option `WAIT` is gone |

But what's "the old things"? Everything that somebody might use: the names of the settings and the command, the model `Job` with its fields, the ids of the checks. The README says what counts. What isn't in there, you may change.

When something has to go, do it in two steps. In 1.2.0, the old name still works, but it warns:

```python
if "WAIT" in self.options:
    warnings.warn("WAIT is called FIRST_WAIT now, and goes away in 2.0.", DeprecationWarning, stacklevel=2)
```

In 2.0.0 it's gone. In between, people have time. Django does it exactly like that, over two versions.

### Migrations for strangers

For your own site, you know when the migration runs. In other people's projects you know nothing. Four rules:

1. **Never change a migration that has been published.** It has run already, on databases that you can't see. Make a new one.
2. **A new column needs a `db_default`.** During an update, old and new code run side by side (D17). That's true for your users as well, and most of them don't know it.
3. **Don't assume that the table is small.** Somebody has 50 million jobs in it.
4. **Don't import your models into migrations.** Use `apps.get_model`, as always. In three years, your models will look different, and the old migration still has to run.

## Step 9: back to Emberdesk

Now use the package in Emberdesk. Three things change: `"emberjobs"` instead of `"jobs"` in `INSTALLED_APPS`, the `BACKEND` in `TASKS`, and the command of the worker in `deploy/compose.yaml`. In the tests, `work_off()` becomes a small function of your own, `Worker(task_backends["default"]).work_off()`, and the log is called `emberjobs`. After that, all of Emberdesk's tests pass. The tasks themselves stay as they are, because they only know Django's own `@task`. That's the reward for having used the standard in D12.

What about the jobs that are still in the old table? The gentle way: start the new version, and let one old worker run until its table is empty. Then take away the old app, with a last migration that drops its table.

## How it works

An app in your project can ask you anything. A package can't ask anybody. So every place where your code **knows** something about its surroundings has to become one of these:

| Instead of knowing | do this | Example here |
|---|---|---|
| Ask Django | It knows the project | `router.db_for_write`, `connection.features` |
| Let them set it | With a good default | `OPTIONS` |
| Check it, and say it clearly | As early as possible | `check()`, `CommandError` |
| Don't support it, and say so | In the README and in an error | `takes_context` |

Whatever is left in none of these rows is an assumption. And assumptions are what the first bug report will be about.

## Practice

**1.** A user writes: "I've changed your migration 0001 because we need longer names. Now each update breaks." What do you answer, and what could you have done?

:::answer
Changes in an installed package are overwritten with each update. They could have written to you, and `max_length=500` would have been quick to do in a new version. The better question is why they needed it. If many want the same thing, it's missing. You could let projects bring their own model, as Django does with `AUTH_USER_MODEL`. But that makes everything more complicated for everybody, so only do it when there's really no other way.
:::

**2.** Django 6.2 comes out. What do you have to do, and when?

:::answer
Best before it comes out. There's a beta some months earlier, and you can add it to `DJANGOS` in `matrix.py`. If the tests pass, add the classifier for 6.2 and publish a small version. Since there's no upper limit in `dependencies`, people can use it from the first day. And when Django 6.0 gets no more security updates, you may drop it. Say so in the changelog.
:::

**3.** Why does `test_too_slow` exist? What would go wrong without the last line in `Worker.run`?

:::answer
A worker needs longer than the lease, so another one starts the same job. When the first one finally fails, it would write its own result over that of the second: "failed, try again later", while the second one is still working or has finished. The filter with `attempts=job.attempts` only matches as long as nobody else has taken the job.
:::

> [!PROJECT]
> **Version 1.1.0: priorities.** Django's tasks have a priority from −100 to 100, and `emberjobs` refuses them so far. Teach it to do the important jobs first. The hard part isn't the code but the update. Somebody has jobs waiting from 1.0.0. While they update, an old web server still adds jobs to the new table. Not one of them may get lost. Write a program that proves it: it installs the old version, makes jobs, updates, and does them all with the new one.

:::hint
`supports_priority = True` in the backend, a column with `db_default=0`, and a new index. For the proof, `uv run --isolated --no-project --with PACKAGE` runs a command with any version that you like, all of them on the same SQLite file.
:::

:::solution Project solution
```diff
--- a/src/emberjobs/models.py
+++ b/src/emberjobs/models.py
@@ -19,2 +19,4 @@
     queue = models.CharField(_("queue"), max_length=100)
+    # db_default, because workers and web servers of 1.0.0 may still be adding jobs
+    priority = models.SmallIntegerField(_("priority"), default=0, db_default=0)
     args = models.JSONField(_("arguments"), default=list)
@@ -33,8 +35,8 @@
         verbose_name_plural = _("jobs")
-        ordering = ["run_after"]
+        ordering = ["-priority", "run_after"]
         indexes = [
             models.Index(
-                fields=["queue", "run_after"],
+                fields=["queue", "-priority", "run_after"],
                 condition=Q(finished=None, failed=False),
-                name="emberjobs_to_do",
+                name="emberjobs_next",
             )
--- a/src/emberjobs/backend.py
+++ b/src/emberjobs/backend.py
@@ -16,2 +16,3 @@
     supports_async_task = True
+    supports_priority = True
 
@@ -51,2 +52,3 @@
             queue=task.queue_name,
+            priority=task.priority,
             args=result.args,
--- a/src/emberjobs/worker.py
+++ b/src/emberjobs/worker.py
@@ -37,3 +37,3 @@
                 jobs = jobs.select_for_update(skip_locked=True)
-            job = jobs.filter(run_after__lte=now).order_by("run_after").first()
+            job = jobs.filter(run_after__lte=now).order_by("-priority", "run_after").first()
             if job is None:
--- a/src/emberjobs/admin.py
+++ b/src/emberjobs/admin.py
@@ -10,3 +10,3 @@
 class JobAdmin(admin.ModelAdmin):
-    list_display = ["__str__", "queue", "attempts", "run_after", "finished", "failed"]
+    list_display = ["__str__", "queue", "priority", "attempts", "run_after", "finished", "failed"]
     list_filter = ["failed", ("finished", admin.EmptyFieldListFilter), "queue"]
--- a/tests/test_jobs.py
+++ b/tests/test_jobs.py
@@ -61,2 +61,8 @@
 
+    def test_the_important_ones_first(self):
+        for text, priority in (("normal", 0), ("urgent", 50), ("sometime", -50), ("also urgent", 50)):
+            tasks.note.using(priority=priority).enqueue(text)
+        self.worker().work_off()
+        self.assertEqual(tasks.done, ["urgent", "also urgent", "normal", "sometime"])
+
     def test_not_before_its_time(self):
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -6,3 +6,3 @@
 name = "django-emberjobs"
-version = "1.0.0"
+version = "1.1.0"
 description = "Django's Tasks in a table of your own database. No extra server."
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -2,2 +2,7 @@
 
+## 1.1.0
+
+- New: priorities. `task.using(priority=10).enqueue()` goes before the others.
+- Run `migrate`. Workers of 1.0.0 may go on running meanwhile, but they don't look at the priority.
+
 ## 1.0.0
```

`makemigrations` writes `0002_priority.py` by itself. Look at `db_default=0` in there: PostgreSQL and SQLite fill it in when an old `INSERT` doesn't mention the column.

`upgrade.py`:

```python
"""Does an update work for somebody who has jobs waiting? uv run upgrade.py django-emberjobs==1.0.0"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
SETTINGS = """
SECRET_KEY = "x"
USE_TZ = True
INSTALLED_APPS = ["emberjobs"]
TASKS = {"default": {"BACKEND": "emberjobs.backend.TableBackend"}}
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": "db.sqlite3"}}
"""
TASKS = """
from django.tasks import task
@task
def say(text):
    print("done:", text, flush=True)
"""


def main(old):
    with tempfile.TemporaryDirectory() as project:
        Path(project, "settings.py").write_text(SETTINGS)
        Path(project, "work.py").write_text(TASKS)

        def django(package, *command):
            uv = ["uv", "run", "--isolated", "--no-project", "--with", package, "python", "-m", "django"]
            env = {**os.environ, "DJANGO_SETTINGS_MODULE": "settings", "PYTHONPATH": project}
            done = subprocess.run([*uv, *command], cwd=project, env=env, capture_output=True, text=True)  # noqa: S603
            if done.returncode:
                sys.exit(done.stderr[-3000:])
            return done.stdout

        def enqueue(package, text):
            django(package, "shell", "-v0", "-c", f"from work import say; say.enqueue({text!r})")

        new = str(HERE)
        django(old, "migrate")
        enqueue(old, "from before the update")
        django(new, "migrate")
        enqueue(old, "from an old web server that's still running")
        enqueue(new, "from the new version")
        print(django(new, "emberjobs", "--once"), end="")


if __name__ == "__main__":
    old = sys.argv[1]
    main(str(Path(old).resolve()) if Path(old).exists() else old)
```

```text
$ uv run upgrade.py dist/django_emberjobs-1.0.0-py3-none-any.whl
done: from before the update
done: from an old web server that's still running
done: from the new version
3 jobs
```

As soon as 1.0.0 is on PyPI, it's `uv run upgrade.py django-emberjobs==1.0.0`, and you can add that line to `test.yml`. The index needs a moment when there are millions of jobs. Say so in the changelog. It only covers the jobs that are still to do, so it stays small.
:::

## Quick reference

| Task | How |
|---|---|
| Build | `uv build` |
| Look inside | `python3 -m zipfile -l dist/*.whl` |
| Another Python, another Django | `uv run --isolated --python 3.12 --with "django~=6.0.0" …` |
| Django without `manage.py` | `DJANGO_SETTINGS_MODULE=… python -m django …` |
| What can this database do? | `connection.features.…` |
| Which database is it in? | `router.db_for_write(Model)` |
| A check of your own | Return `checks.Error(message, hint=…, id="app.E001")` |
| Warn before you remove something | `warnings.warn(…, DeprecationWarning, stacklevel=2)` |
| Publish without a password | Trusted publishing, `id-token: write`, `uv publish` |

## Self-check

**Q1.** Your tests pass, and people write that the templates are missing. How can that be, and how do you prevent it?

:::answer
The tests used the files in your folder, and not the package. With the `src/` layout, they use what's installed. And look into the wheel before you publish.
:::

**Q2.** You add a column with `default=0`, but without `db_default`. For whom does it break?

:::answer
For everybody whose old code is still running after the migration. It doesn't know the new column, so it doesn't mention it, and the database has no value for it. The row is refused.
:::

**Q3.** 1.4.0 has a bug that deletes data. What do you do, in which order?

:::answer
Yank 1.4.0 on PyPI, so that nobody new gets it. Repair it, with a test that fails without the repair, and publish 1.4.1. Write into the changelog, clearly and on top, what happened, who is affected, and what they should do. Never replace 1.4.0 in silence. It wouldn't be possible anyway.
:::

> [!CHECK]
> You're done with D22 when all twelve combinations pass, and a project that has never seen your source runs a job from the package.
>
> And you're done with the track. You began with one page that told the time. Since then you've built a command vault, a help desk that lives on a server of its own and changes its database while people work with it, a service for many organisations, a shop whose books always add up, a monitor that survives its own workers, and a package for everyone else. The next project won't have a lesson. You won't need one.
