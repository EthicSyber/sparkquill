---
title: "D2: The database, in Python"
group: "Part 1: A command vault"
summary: "Describe your data as a class, let Django build the table, ask it questions from Python, and fill it with a command you can run twice."
decks: [python, sql]
---
## What you'll build

The vault moves into a real database. You describe a command once, as a Python class, and Django makes the table, checks the values and turns rows into objects. You also write your own `manage.py` command that fills the vault from a file.

## What you'll learn

- Models: a class for a table, an attribute for a column
- Migrations: the history of your tables, kept in Git
- Asking the database questions with `filter`, `exclude`, `order_by` and friends
- Seeing the SQL that Django writes for you
- Which rules the database keeps, and which ones only your forms keep
- Writing a command that's safe to run twice

You don't need to know SQL. If you do, or if you want to, [SQL from the ground up](/tracks/sql-foundations) shows the other side of this lesson.

## Step 1: a model

`vault/models.py`:

```python
from django.db import models
from django.urls import reverse


class Snippet(models.Model):
    class Shell(models.TextChoices):
        BASH = "bash", "Bash"
        POWERSHELL = "powershell", "PowerShell"
        CMD = "cmd", "Windows CMD"
        GIT = "git", "Git"
        SQL = "sql", "SQL"

    title = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True)
    shell = models.CharField(max_length=20, choices=Shell, default=Shell.BASH)
    command = models.TextField(max_length=2000)
    notes = models.TextField(max_length=5000, blank=True)
    risky = models.BooleanField("changes things", default=False)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title", "id"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("vault:detail", args=[self.slug])
```

Each attribute is a column:

| Field | Holds | Note |
|---|---|---|
| `CharField` | one line of text | `max_length` is the size of the column |
| `SlugField` | letters, digits, `-` and `_` | for addresses; `unique=True` allows each value once |
| `TextField` | any amount of text | here with a limit for forms |
| `BooleanField` | yes or no | the first argument is the name people see |
| `DateTimeField` | a moment in time | `auto_now_add` sets it once, `auto_now` at every save |

There are more, for numbers, dates, files, JSON and links to other tables. You also get a column called `id` that numbers the rows.

`TextChoices` is a list of allowed values. Each has a name for your code (`Shell.GIT`), a value for the database (`"git"`) and a label for people (`"Git"`).

`blank=True` means "may be left empty in a form". Without it, the field is required.

`__str__` is how an object introduces itself, in the admin and in the shell. `get_absolute_url` says where its page is. Django uses it in several places, and so will you.

## Step 2: migrations

The model is only Python so far. There's no table. Making one takes two commands:

```text
$ uv run manage.py makemigrations vault
Migrations for 'vault':
  vault/migrations/0001_initial.py
    + Create model Snippet
```

This compared your models with the last known state and wrote down the difference, in `vault/migrations/0001_initial.py`. Open it and read it. It's a list of steps in plain Python. To see the SQL it stands for:

```text
$ uv run manage.py sqlmigrate vault 0001
BEGIN;
--
-- Create model Snippet
--
CREATE TABLE "vault_snippet" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "title" varchar(100) NOT NULL, "slug" varchar(120) NOT NULL UNIQUE, "shell" varchar(20) NOT NULL, "command" text NOT NULL, "notes" text NOT NULL, "risky" bool NOT NULL, "created" datetime NOT NULL, "updated" datetime NOT NULL);
COMMIT;
```

Nothing has happened to the database yet. This does it:

```text
$ uv run manage.py migrate
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, sessions, vault
Running migrations:
  Applying contenttypes.0001_initial... OK
  Applying auth.0001_initial... OK
  Applying admin.0001_initial... OK
  Applying admin.0002_logentry_remove_auto_add... OK
  Applying admin.0003_logentry_add_action_flag_choices... OK
  Applying contenttypes.0002_remove_content_type_name... OK
  Applying auth.0002_alter_permission_name_max_length... OK
  Applying auth.0003_alter_user_email_max_length... OK
  Applying auth.0004_alter_user_username_opts... OK
  Applying auth.0005_alter_user_last_login_null... OK
  Applying auth.0006_require_contenttypes_0002... OK
  Applying auth.0007_alter_validators_add_error_messages... OK
  Applying auth.0008_alter_user_username_max_length... OK
  Applying auth.0009_alter_user_last_name_max_length... OK
  Applying auth.0010_alter_group_name_max_length... OK
  Applying auth.0011_update_proxy_permissions... OK
  Applying auth.0012_alter_user_first_name_max_length... OK
  Applying sessions.0001_initial... OK
  Applying vault.0001_initial... OK
```

The other apps in `INSTALLED_APPS` have tables too: users, sessions and the admin's log. That's what the message about 18 unapplied migrations was about.

```text
models.py ──makemigrations──▶ 0001_initial.py ──migrate──▶ tables in db.sqlite3
 what you want                 the steps, in Git            what's really there
```

> [!PITFALL]
> **Migrations belong in Git, and the database doesn't.** Your colleague, your test run and your server all build the same tables from the same steps. And never edit or delete a migration that has already run somewhere else: change the model and make a new one.

## Step 3: talk to it

`manage.py shell` is a Python prompt with your project loaded. Your models are already imported.

```python
>>> Snippet.objects.create(title="Who is listening", slug="listening", command="sudo ss -tulpn")
<Snippet: Who is listening>
>>> s = Snippet(title="Undo the last commit", slug="undo", shell="git", command="git reset --soft HEAD~1", risky=True)
>>> s.id is None
True
>>> s.save()
>>> s.id, s.get_shell_display(), s.get_absolute_url()
(2, 'Git', '/snippets/undo/')
>>> Snippet.objects.create(title="Largest folders", slug="largest", command="du -h | sort -hr | head")
<Snippet: Largest folders>
```

`Snippet(...)` makes an object in memory. `save()` writes it, and then it has an `id`. `create` does both. For a field with choices you get `get_shell_display()` for free, which gives the label.

`Snippet.objects` is where all questions start:

```python
>>> Snippet.objects.all()
<QuerySet [<Snippet: Largest folders>, <Snippet: Undo the last commit>, <Snippet: Who is listening>]>
>>> Snippet.objects.filter(shell="bash")
<QuerySet [<Snippet: Largest folders>, <Snippet: Who is listening>]>
>>> Snippet.objects.filter(title__icontains="LAST")
<QuerySet [<Snippet: Undo the last commit>]>
>>> Snippet.objects.exclude(risky=True).order_by("-title")
<QuerySet [<Snippet: Who is listening>, <Snippet: Largest folders>]>
>>> Snippet.objects.filter(command__contains="sort").count()
1
>>> Snippet.objects.get(slug="undo").command
'git reset --soft HEAD~1'
```

`title__icontains` is a field, two underscores and a **lookup**. This one means "contains, whatever the case". Others are `startswith`, `gt` and `lt` (greater, less), `in`, `isnull` and `year`.

`get` must find exactly one. Otherwise it raises an error:

```python
>>> Snippet.objects.get(slug="nope")
Traceback (most recent call last):
  ...
vault.models.Snippet.DoesNotExist: Snippet matching query does not exist.
>>> Snippet.objects.get(shell="bash")
Traceback (most recent call last):
  ...
vault.models.Snippet.MultipleObjectsReturned: get() returned more than one Snippet -- it returned 2!
```

### Each value once

`values_list` gives only the columns you ask for, and `distinct` leaves out repeats. Except that it seems not to work:

```python
>>> Snippet.objects.values_list("shell", flat=True).distinct()
<QuerySet ['bash', 'git', 'bash']>
>>> Snippet.objects.order_by("shell").values_list("shell", flat=True).distinct()
<QuerySet ['bash', 'git']>
```

"bash" is there twice in the first answer. `Meta.ordering` sorts by title, so Django has to ask for the title too, and two rows with different titles aren't the same. Say which order you want whenever you use `distinct`.

### Nothing happens until you look

A **QuerySet** is a question, not an answer. You can build it up step by step, and the database isn't asked before you use the result:

```python
>>> question = Snippet.objects.filter(shell="bash")
>>> question = question.exclude(risky=True)
>>> print(question.query)
SELECT "vault_snippet"."id", "vault_snippet"."title", "vault_snippet"."slug", "vault_snippet"."shell", "vault_snippet"."command", "vault_snippet"."notes", "vault_snippet"."risky", "vault_snippet"."created", "vault_snippet"."updated" FROM "vault_snippet" WHERE ("vault_snippet"."shell" = bash AND NOT ("vault_snippet"."risky" = True)) ORDER BY "vault_snippet"."title" ASC, "vault_snippet"."id" ASC
```

Two lines of Python, one question in SQL. `.query` is how you find out what Django really asks. (This text leaves out the quotes round `bash`. The real query sends the values apart from the SQL, which is why **SQL injection** isn't possible here.)

### Changing and deleting

```python
>>> Snippet.objects.filter(shell="bash").update(risky=False)
2
>>> Snippet.objects.filter(slug="largest").delete()
(1, {'vault.Snippet': 1})
```

Both work on everything the question matches, in one go. `update` doesn't call your `save` method, and it doesn't touch the `updated` time.

> [!PITFALL]
> `Snippet.objects.all().delete()` empties the table and asks nothing. Before a `delete` or an `update`, run the same `filter` with `.count()`.

## Step 4: who keeps the rules?

`max_length=2000`, the choices, `blank`: do they hold?

```python
>>> bad = Snippet(title="", slug="bad", shell="klingon", command="x" * 5000)
>>> bad.save()
>>> bad.id
4
```

It's saved. An empty title, a shell that doesn't exist and a command that's far too long. `save()` doesn't check. The checks are in `full_clean`:

```python
>>> bad.full_clean()
Traceback (most recent call last):
  ...
django.core.exceptions.ValidationError: {'title': ['This field cannot be blank.'], 'shell': ["Value 'klingon' is not a valid choice."]}
```

The 5,000 characters aren't in the list. On a `TextField`, `max_length` only counts in forms. On a `CharField`, `full_clean` checks it too.

Forms call `full_clean` for you, and so does the admin. Your own scripts don't. What the **database** itself keeps is another list:

```python
>>> Snippet.objects.create(title="Twice", slug="undo", command="x")
Traceback (most recent call last):
  ...
django.db.utils.IntegrityError: UNIQUE constraint failed: vault_snippet.slug
>>> bad.delete()
(1, {'vault.Snippet': 1})
```

`unique=True` is a rule in the table, so nothing gets past it, not even another program. On PostgreSQL the length of a `CharField` is one too. SQLite takes any length.

> [!NOTE]
> So there are two lines of defence. Forms give people friendly messages. The database is the last line, and the only one that every program has to pass. D9 moves the rules that really matter into the database, with constraints.

## Step 5: the views

Only the source of the data changes. Delete `samples.py`, and make `vault/views.py`:

```python
from django.shortcuts import get_object_or_404, render

from .models import Snippet


def snippet_list(request):
    return render(request, "vault/snippet_list.html", {"snippets": Snippet.objects.all()})


def snippet_detail(request, slug):
    snippet = get_object_or_404(Snippet, slug=slug)
    return render(request, "vault/snippet_detail.html", {"snippet": snippet})
```

`get_object_or_404` is `get`, with a 404 page in place of the error.

The templates change in two places. In both, `{{ snippet.shell }}` becomes `{{ snippet.get_shell_display }}`, because the value is now `bash` and the label is "Bash". A template calls a method without brackets. And in the list, the link becomes shorter:

```html
<a href="{{ snippet.get_absolute_url }}">{{ snippet.title }}</a>
```

## Step 6: a command that fills it

An empty vault isn't much to look at. Put the four commands from D1 in `vault/starters.json`:

```json
[
  {
    "slug": "largest-folders",
    "title": "Find the largest folders",
    "shell": "bash",
    "command": "du -h --max-depth=1 /var 2>/dev/null | sort -hr | head",
    "notes": "Start at /var and work down. The 2>/dev/null part hides folders you may not read.",
    "risky": false
  },
  {
    "slug": "listening-ports",
    "title": "Who is listening on which port",
    "shell": "bash",
    "command": "sudo ss -tulpn",
    "notes": "t = TCP, u = UDP, l = listening, p = the program, n = numbers instead of names.",
    "risky": false
  },
  {
    "slug": "undo-last-commit",
    "title": "Undo the last commit, keep the changes",
    "shell": "git",
    "command": "git reset --soft HEAD~1",
    "notes": "Only for a commit you haven't pushed yet.",
    "risky": true
  },
  {
    "slug": "failed-logons",
    "title": "The latest failed logons",
    "shell": "powershell",
    "command": "Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4625} -MaxEvents 20",
    "notes": "Needs a window opened as administrator.",
    "risky": false
  }
]
```

Your own `manage.py` commands go in `vault/management/commands/`. Make both folders, and put an empty `__init__.py` in each. The file name is the name of the command: `load_starters.py`.

```python
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from vault.models import Snippet

STARTERS = Path(__file__).resolve().parents[2] / "starters.json"


class Command(BaseCommand):
    help = "Fill the vault from a JSON file. Safe to run twice."

    def add_arguments(self, parser):
        parser.add_argument("file", nargs="?", type=Path, default=STARTERS)

    def handle(self, *args, **options):
        try:
            rows = json.loads(options["file"].read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise CommandError(f"can't read {options['file']}: {error}") from error

        added = 0
        with transaction.atomic():
            for row in rows:
                slug = row.pop("slug")
                _, created = Snippet.objects.update_or_create(slug=slug, defaults=row)
                added += created
        self.stdout.write(self.style.SUCCESS(f"{added} added, {len(rows) - added} updated"))
```

```text
$ uv run manage.py load_starters
4 added, 0 updated
$ uv run manage.py load_starters
0 added, 4 updated
$ uv run manage.py load_starters missing.json
CommandError: can't read missing.json: [Errno 2] No such file or directory: 'missing.json'
```

Three habits that make a script safe to run:

- **Twice does no harm.** `update_or_create` looks for the slug first. It changes the row if it's there and makes one if it isn't. (It also means that your own edits to these four are overwritten. Use `get_or_create` if you'd rather keep them.)
- **All or nothing.** Inside `transaction.atomic()`, either every row is saved or none is. If row 3 has a mistake, rows 1 and 2 are taken back.
- **A clear message** in place of a page of error text. `CommandError` prints one line and ends with a failure code, so other scripts can tell that it went wrong.

Start the server and look: the site is the same as before, and now it's real.

## Practice

**1.** Write the questions: (a) all commands that aren't for Bash, newest first; (b) commands whose notes are empty; (c) the five changed most recently.

:::solution
```python
Snippet.objects.exclude(shell="bash").order_by("-created")
Snippet.objects.filter(notes="")
Snippet.objects.order_by("-updated")[:5]
```

The slice in (c) becomes `LIMIT 5` in the SQL, so only five rows leave the database.
:::

**2.** Find commands that have `sudo` in them **or** change things.

:::hint
Two conditions in one `filter` mean "and". For "or" there is `Q`: `from django.db.models import Q`.
:::

:::solution
```python
Snippet.objects.filter(Q(command__contains="sudo") | Q(risky=True))
```
:::

**3.** Add Cisco IOS to the list of shells. Run `makemigrations` and look at the SQL of the new migration. What does it do to the table?

:::answer
Add `IOS = "ios", "Cisco IOS"`. The migration has an `AlterField`, and `sqlmigrate vault 0002` prints only `(no-op)`: nothing changes in the table, because the choices are Python's business. Django still wants the migration, so that its picture of the model is complete.
:::

**4.** Give `load_starters` a file in which one command has `"shell": "klingon"`. It's loaded without a word. Make the command check every row, name the slug of a bad one, and load nothing if there is one.

:::hint
You need the object before it's saved, so `update_or_create` has to go. Look the slug up with `.filter(slug=slug).first()`, and make a new `Snippet` if that's `None`.
:::

:::solution
```python
from django.core.exceptions import ValidationError

        with transaction.atomic():
            for number, row in enumerate(rows, start=1):
                slug = row.get("slug", "")
                snippet = Snippet.objects.filter(slug=slug).first() or Snippet()
                for name, value in row.items():
                    setattr(snippet, name, value)
                try:
                    snippet.full_clean()
                except ValidationError as error:
                    raise CommandError(f"row {number} ({slug}): {error.message_dict}") from error
                added += snippet.pk is None
                snippet.save()
```

```text
$ uv run manage.py load_starters bad.json
CommandError: row 4 (failed-logons): {'shell': ["Value 'klingon' is not a valid choice."]}
$ uv run manage.py shell -v0 -c "print(Snippet.objects.filter(slug='brand-new').exists())"
False
```

The error leaves the `atomic` block, so the rows before it are taken back as well.
:::

> [!PROJECT]
> **An export.** Write `uv run manage.py export_snippets backup.json`, which writes the whole vault in the same format, so that `load_starters backup.json` reads it back. Never leave half a file behind when something goes wrong, and refuse to overwrite a file unless `--force` is given. Prove that it works: export, empty the table, load, and compare.

:::hint
Write to a temporary file in the same folder, then use `Path.replace`, which swaps it in one step. `values()` gives dictionaries.
:::

:::solution Project solution
`vault/management/commands/export_snippets.py`:

```python
import json
import tempfile
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from vault.models import Snippet

FIELDS = ["slug", "title", "shell", "command", "notes", "risky"]


class Command(BaseCommand):
    help = "Write the whole vault to a JSON file that load_starters can read."

    def add_arguments(self, parser):
        parser.add_argument("file", type=Path)
        parser.add_argument("--force", action="store_true", help="overwrite the file if it exists")

    def handle(self, *args, **options):
        target = options["file"]
        if target.exists() and not options["force"]:
            raise CommandError(f"{target} is already there. Use --force to overwrite it.")

        rows = list(Snippet.objects.order_by("slug").values(*FIELDS))
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=target.parent, suffix=".tmp", delete=False
            ) as file:
                temporary = Path(file.name)
                json.dump(rows, file, indent=2, ensure_ascii=False)
                file.write("\n")
            temporary.replace(target)
        except OSError as error:
            if temporary:
                temporary.unlink(missing_ok=True)
            raise CommandError(f"can't write {target}: {error}") from error
        self.stdout.write(self.style.SUCCESS(f"{len(rows)} written to {target}"))
```

```text
$ uv run manage.py export_snippets backup.json
4 written to backup.json
$ uv run manage.py export_snippets backup.json
CommandError: backup.json is already there. Use --force to overwrite it.
$ uv run manage.py shell -v0 -c "Snippet.objects.all().delete()"
$ uv run manage.py load_starters backup.json
4 added, 0 updated
$ uv run manage.py export_snippets second.json && cmp backup.json second.json && echo same
4 written to second.json
same
```

The rows are sorted by slug, so two exports of the same data are the same file. That makes them easy to compare, and pleasant to keep in Git.
:::

## Quick reference

| Task | Code |
|---|---|
| Write the change down | `manage.py makemigrations` |
| Carry it out | `manage.py migrate` |
| What's been run? | `manage.py showmigrations` |
| All, some, not | `.all()`, `.filter(a=1, b=2)`, `.exclude(a=1)` |
| Exactly one | `.get(slug="x")` |
| One, or `None` | `.filter(…).first()` |
| Is there any? | `.exists()` |
| How many? | `.count()` |
| Or, not | `Q(a=1) \| Q(b=2)`, `~Q(a=1)` |
| See the SQL | `print(queryset.query)` |
| Check an object | `obj.full_clean()` |
| All or nothing | `with transaction.atomic():` |

## Self-check

**Q1.** What's the difference between `makemigrations` and `migrate`?

:::answer
`makemigrations` compares your models with the earlier migrations and writes the difference in a new file. `migrate` runs the files that this database hasn't had yet. The first changes your code, the second changes the database.
:::

**Q2.** How many times is the database asked here? `q = Snippet.objects.filter(risky=True); q = q.order_by("title"); print(len(q)); print(len(q))`

:::answer
Once. The first two lines only build the question. The first `len` asks it and keeps the rows in `q`, and the second `len` uses those.
:::

**Q3.** A script saves an object with a wrong value in a field with choices, and no error comes. Why?

:::answer
`save()` doesn't check choices, and the database doesn't know about them. Call `full_clean()` before `save()` in scripts, or add a constraint to the table.
:::

> [!CHECK]
> You're done with D2 when the site shows commands from the database and `load_starters` says "0 added, 4 updated" the second time. Next: [D3, the admin](/tracks/django/d03-the-admin).
