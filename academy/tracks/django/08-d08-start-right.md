---
title: "D8: A project that starts right"
group: "Part 2: Emberdesk, built to last"
summary: "Start a help desk the way a team would: PostgreSQL, settings from outside the code, your own user model, and checks that run on every push."
decks: [python, web-dev]
---
## What you'll build

The first version of **Emberdesk**, a help desk. People sign in with their email address, send a ticket, and see their own tickets. That's not much yet. What counts is what's underneath: a real database server, no secrets in the code, and a robot that checks every push.

Emberdesk grows for eleven lessons, until it's running on a server in D18.

## What you'll learn

- PostgreSQL on your own machine, in one command
- Settings that come from outside the code, and a site that refuses to start when one is wrong
- Your own user model, and why it has to come first
- A linter that knows Django and looks for security mistakes
- Tests on every push, with GitHub Actions

## Why not just carry on with the vault?

The vault was right for one person. A help desk is used by a whole company, and four things are different:

| The vault | Emberdesk | Why |
|---|---|---|
| SQLite, a file | PostgreSQL, a server | Many people write at the same time |
| Settings in the code | Settings from outside | The same code runs on your laptop, in the tests and on the server |
| Django's user | Your own user | People sign in with their email address |
| You remember to run the tests | Every push runs them | You won't remember |

All four are cheap on the first day. The user model is a week of careful work once there's real data.

## Step 1: the skeleton

```bash
uv init --bare emberdesk && cd emberdesk
uv add django "psycopg[binary]"
uv add --dev ruff coverage
uv run django-admin startproject config .
uv run manage.py startapp accounts
uv run manage.py startapp desk
git init
```

`psycopg` is how Python talks to PostgreSQL. `--dev` marks tools that you need and the server doesn't.

`.gitignore`, before the first commit:

```text
.venv/
__pycache__/
.env
.coverage
/static-files/
```

`.env` will hold your secrets. A secret that has been in Git once stays in its history, even after you delete the file.

## Step 2: a real database

You could install PostgreSQL. It's easier to run it in a container: the same version for everyone in the team, and gone without a trace when you don't need it. You need Docker for this, or something that works the same way, such as OrbStack or Podman.

`compose.yaml`:

```yaml
services:
  db:
    image: postgres:18-alpine
    environment:
      POSTGRES_USER: emberdesk
      POSTGRES_PASSWORD: emberdesk
      POSTGRES_DB: emberdesk
    ports:
      - "127.0.0.1:5432:5432"
    volumes:
      - data:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U emberdesk"]
      interval: 2s
      retries: 30

volumes:
  data:
```

- `127.0.0.1:5432:5432` opens the database for your own machine only. Without the address in front, everyone in the same café could try the password.
- `data` is a volume. It keeps the rows when the container is replaced.
- The health check says when the database is ready, which is a few seconds later than "started".

```bash
docker compose up -d --wait
```

`--wait` comes back when the health check is happy. `docker compose down` stops the database and keeps the data. `docker compose down -v` throws the data away as well.

> [!PITFALL]
> Many guides put the volume at `/var/lib/postgresql/data`. Since version 18 this image wants it one folder higher, at `/var/lib/postgresql`, and it refuses to start with the old path.

Prefer no containers? Install PostgreSQL 14 or newer, and make a user and a database that are both called `emberdesk`. The user needs the right to make databases (`ALTER ROLE emberdesk CREATEDB`), because the tests make their own. Everything else stays the same.

## Step 3: settings from outside

The code should be the same everywhere. What changes from place to place comes from **environment variables**: names and values that a program gets when it starts. Your own go into a file called `.env`, and a file called `.env.example` tells the next person what belongs in there.

`.env.example`:

```bash
# Copy this file to .env and fill it in. .env never goes into Git.
SECRET_KEY=
DATABASE_URL=postgresql://emberdesk:emberdesk@127.0.0.1:5432/emberdesk
DEBUG=yes
ALLOWED_HOSTS=127.0.0.1,localhost
# Only needed when DEBUG is off:
# EMAIL_HOST=mail.example.com
```

Copy it, and make a key:

```bash
cp .env.example .env
uv run python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Put the result after `SECRET_KEY=`. Then tell `uv` to read the file, once in each terminal window:

```bash
export UV_ENV_FILE=.env          # PowerShell: $env:UV_ENV_FILE = ".env"
```

### Reading them well

The usual way is `os.environ["SECRET_KEY"]`. It has two problems. When three values are missing, you find out one crash at a time. And `DEBUG=false` gives you the text `"false"`, which Python counts as true: a site with debug pages on, for everyone.

So write a small reader. `config/env.py`:

```python
"""Settings that come from outside the code. Everything that's wrong is reported at once."""

import os
from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured

YES, NO = {"yes", "true", "1", "on"}, {"no", "false", "0", "off", ""}


class Env:
    def __init__(self, values=os.environ):
        self.values = values
        self.problems = []

    def text(self, name, default=None):
        value = self.values.get(name, "").strip()
        if value:
            return value
        if default is None:
            self.problems.append(f"{name} is missing")
        return default or ""

    def switch(self, name):
        """On only when somebody says so."""
        value = self.values.get(name, "").strip().lower()
        if value not in YES | NO:
            self.problems.append(f"{name} should be yes or no, not {value!r}")
        return value in YES

    def words(self, name, default=None):
        return [word.strip() for word in self.text(name, default).split(",") if word.strip()]

    def database(self, name):
        url = urlsplit(self.text(name))
        if not url.scheme:
            return {}
        if url.scheme not in {"postgres", "postgresql"} or not url.hostname or not url.path.strip("/"):
            self.problems.append(f"{name} should look like postgresql://user:password@host:5432/name")
            return {}
        return {
            "ENGINE": "django.db.backends.postgresql",
            "HOST": url.hostname,
            "PORT": url.port or 5432,
            "USER": unquote(url.username or ""),
            "PASSWORD": unquote(url.password or ""),
            "NAME": url.path.strip("/"),
        }

    def check(self):
        if self.problems:
            raise ImproperlyConfigured("; ".join(self.problems) + ". See .env.example.")
```

It doesn't stop at the first problem. It collects all of them, and `check` reports them together. `switch` knows a few words for yes and no, and anything else is a problem and not a guess.

`config/settings.py`, complete:

```python
from pathlib import Path

from .env import Env

BASE_DIR = Path(__file__).resolve().parent.parent

env = Env()
DEBUG = env.switch("DEBUG")
SECRET_KEY = env.text("SECRET_KEY")
ALLOWED_HOSTS = env.words("ALLOWED_HOSTS")
DATABASES = {"default": env.database("DATABASE_URL")}
EMAIL_SERVER = "" if DEBUG else env.text("EMAIL_HOST")
if not DEBUG and len(SECRET_KEY) < 50:
    env.problems.append("SECRET_KEY needs 50 characters or more on a real site")
env.check()

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "desk",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Accounts

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "desk:list"
LOGOUT_REDIRECT_URL = "login"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

# Language, time and files

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "static-files"

# Email: printed in the terminal on your own machine, really sent everywhere else

if DEBUG:
    MAILERS = {"default": {"BACKEND": "django.core.mail.backends.console.EmailBackend"}}
else:
    MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "OPTIONS": {"host": EMAIL_SERVER, "port": 587, "use_tls": True},
        }
    }

# Only over HTTPS, except on your own machine

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600  # one hour, until you're sure
    # These two are for the whole domain, not just this site. Decide that in D13.
    SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]
```

Three ideas in here are worth keeping for every project:

**Safe when you forget.** If nobody says anything about `DEBUG`, it's off. A forgotten setting on the server then gives you a site that refuses to start, and not one that shows its insides to strangers.

**Strict on the real site.** The block at the end turns HTTPS on for everything unless `DEBUG` is on. There's no separate file for the server that somebody has to remember to use.

**Signed in by default.** `LoginRequiredMiddleware` is in from the start, as in D6. Every page is closed unless you open it.

Now try to start it with nonsense. A value in front of the command wins over the file:

```text
$ DEBUG=perhaps DATABASE_URL= uv run manage.py check 2>&1 | tail -1
django.core.exceptions.ImproperlyConfigured: DEBUG should be yes or no, not 'perhaps'; DATABASE_URL is missing; EMAIL_HOST is missing. See .env.example.
```

Three problems, one message. You'd have needed three starts to find them the usual way. (Why `EMAIL_HOST`? `DEBUG` wasn't a clear yes, so the site behaves like a real one, and a real one sends email.)

## Step 4: your own user, before the first migrate

> [!WARNING]
> **Don't run `migrate` yet.** The first `migrate` makes the user table, and other tables point to it. Changing to your own user afterwards means moving all of them by hand.

Django's own user signs in with a username, and has a first and a last name. Emberdesk's users have an email address and one name. Not everybody has a first and a last name, but everybody can tell you what to call them.

`accounts/models.py`:

```python
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, email, password, **fields):
        if not email:
            raise ValueError("a user needs an email address")
        user = self.model(email=email, **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **fields):
        return self._create(email, password, **{"is_staff": False, "is_superuser": False, **fields})

    def create_superuser(self, email, password=None, **fields):
        return self._create(email, password, **{"is_staff": True, "is_superuser": True, **fields})

    def get_by_natural_key(self, email):
        return self.get(email=email.lower())


class User(AbstractUser):
    username = None
    first_name = None
    last_name = None
    email = models.EmailField("email address", unique=True)
    name = models.CharField(max_length=100)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    objects = UserManager()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(email=Lower("email")), name="user_email_lower_case"),
        ]

    def clean(self):
        super().clean()
        self.email = self.email.lower()

    def save(self, *args, **kwargs):
        self.email = self.email.lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name or self.email

    def get_full_name(self):
        return self.name

    def get_short_name(self):
        return self.name.partition(" ")[0]
```

`AbstractUser` brings the password, the rights and the dates. Setting a field to `None` takes it out. `USERNAME_FIELD` says what people sign in with. The manager is needed because Django's own one asks for a username.

### One address, one account

`Ada@Example.org` and `ada@example.org` are the same mailbox. If they can become two accounts, Ada signs up twice by accident and wonders where the tickets are. Or somebody else does it on purpose.

So the address is made lower case when it's saved, and again when somebody signs in. And the database has the last word, with `CheckConstraint`: an address with a capital letter can't get into the table at all, not even with SQL by hand. D9 has much more about rules like this.

The setting `AUTH_USER_MODEL = "accounts.User"` tells Django about it. In your own code, never import `User` directly:

- in a model, write `settings.AUTH_USER_MODEL`
- everywhere else, call `get_user_model()`

The admin needs to know about the new fields, too. `accounts/admin.py`:

```python
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ["email"]
    list_display = ["email", "name", "is_staff", "is_active"]
    search_fields = ["email", "name"]
    fieldsets = [
        (None, {"fields": ["email", "name", "password"]}),
        ("Rights", {"fields": ["is_active", "is_staff", "is_superuser", "groups", "user_permissions"]}),
        ("Dates", {"fields": ["last_login", "date_joined"]}),
    ]
    add_fieldsets = [(None, {"fields": ["email", "name", "usable_password", "password1", "password2"]})]
```

It has to be built on Django's `UserAdmin`. With a plain `ModelAdmin` you'd see a text box with the password hash, and what you type there would be saved as it is.

## Step 5: tickets

`desk/models.py`:

```python
from django.conf import settings
from django.db import models
from django.urls import reverse


class Ticket(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField(max_length=10_000)
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tickets")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created", "-id"]
        indexes = [models.Index(fields=["-created", "-id"], name="ticket_newest")]

    def __str__(self):
        return f"#{self.pk} {self.title}"

    def get_absolute_url(self):
        return reverse("desk:detail", args=[self.pk])
```

`on_delete=models.PROTECT` means that you can't delete a person who has tickets. In a help desk the tickets are the memory of the company. When somebody leaves, take the tick out of **Active** in the admin. They can't sign in any more, and their tickets stay.

`desk/forms.py` and `desk/views.py`:

```python
from django import forms

from .models import Ticket


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["title", "description"]
```

```python
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .forms import TicketForm
from .models import Ticket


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
    tickets = Ticket.objects.filter(requester=request.user)
    return render(request, "desk/ticket_list.html", {"tickets": tickets[:50]})


@require_safe
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk, requester=request.user)
    return render(request, "desk/ticket_detail.html", {"ticket": ticket})


@require_http_methods(["GET", "POST"])
def ticket_new(request):
    form = TicketForm(request.POST or None, instance=Ticket(requester=request.user))
    if form.is_valid():
        ticket = form.save()
        messages.success(request, f"We have your ticket. Its number is {ticket.pk}.")
        return redirect(ticket)
    return render(request, "desk/ticket_form.html", {"form": form})
```

You know most of it from Part 1. The person who asks is set by the view, never by the form. Somebody else's ticket is a 404. The new part is `health`.

### Is it alive?

Something will watch the site: the server that starts it, or a service that sends you a message at night. It needs an address that answers one question: **can this site do its work?** Emberdesk can't without its database, so the page asks the database for the simplest thing there is. 200 means yes, and 503 means "not at the moment".

The page says which part is down, and nothing more. Versions, addresses and error messages are presents for an attacker.

`desk/urls.py` and `config/urls.py`:

```python
from django.urls import path

from . import views

app_name = "desk"

urlpatterns = [
    path("", views.ticket_list, name="list"),
    path("tickets/new/", views.ticket_new, name="new"),
    path("tickets/<int:pk>/", views.ticket_detail, name="detail"),
    path("health/", views.health, name="health"),
]
```

```python
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("desk.urls")),
]
```

The templates are the ones from the vault with fewer parts. Copy `site.css` from the vault to `desk/static/desk/site.css`, and add these two lines at the end:

```css
.signout { margin-left: auto; }
.signout button { background: none; color: var(--cyan); border: 1px solid var(--line); font-weight: 400; }
```

:::answer The five templates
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
</head>
<body>
  <header>
    <a class="brand" href="{% url 'desk:list' %}">&gt;_ Emberdesk</a>
    {% if user.is_authenticated %}
      <a href="{% url 'desk:new' %}">New ticket</a>
      <form class="signout" method="post" action="{% url 'logout' %}">
        {% csrf_token %}
        <button>Sign out {{ user.get_short_name }}</button>
      </form>
    {% endif %}
  </header>
  <main>
    {% for message in messages %}
      <p class="message" role="status">{{ message }}</p>
    {% endfor %}
    {% block content %}{% endblock %}
  </main>
</body>
</html>
```

`desk/templates/desk/ticket_list.html`:

```html
{% extends "desk/base.html" %}

{% block content %}
  <h1>Your tickets</h1>
  <ul class="cards">
    {% for ticket in tickets %}
      <li class="card">
        <h2><a href="{{ ticket.get_absolute_url }}">{{ ticket }}</a></h2>
        <p class="tag">{{ ticket.created|timesince }} ago</p>
      </li>
    {% empty %}
      <li>No tickets. Is everything working?</li>
    {% endfor %}
  </ul>
{% endblock %}
```

`desk/templates/desk/ticket_detail.html`:

```html
{% extends "desk/base.html" %}

{% block title %}{{ ticket }} | {{ block.super }}{% endblock %}

{% block content %}
  <h1>{{ ticket }}</h1>
  <p class="tag">by {{ ticket.requester }}, {{ ticket.created|date:"j M Y, H:i" }}</p>
  {{ ticket.description|linebreaks }}
{% endblock %}
```

`desk/templates/desk/ticket_form.html`:

```html
{% extends "desk/base.html" %}

{% block title %}New ticket | {{ block.super }}{% endblock %}

{% block content %}
  <h1>What's wrong?</h1>
  <form method="post">
    {% csrf_token %}
    {{ form.as_div }}
    <button>Send</button>
  </form>
{% endblock %}
```

`desk/templates/registration/login.html`:

```html
{% extends "desk/base.html" %}

{% block title %}Sign in | {{ block.super }}{% endblock %}

{% block content %}
  <h1>Sign in</h1>
  <form method="post">
    {% csrf_token %}
    {{ form.as_div }}
    <input type="hidden" name="next" value="{{ next }}">
    <button>Sign in</button>
  </form>
{% endblock %}
```
:::

**Now** make the tables:

```bash
uv run manage.py makemigrations accounts desk
uv run manage.py migrate
uv run manage.py createsuperuser
uv run manage.py runserver
```

It asks for an email address and a name, and not for a username. Sign in, send a ticket, and look at it. Then try to make a second Ada in the shell:

```python
>>> from django.contrib.auth import authenticate, get_user_model
>>> User = get_user_model()
>>> ada = User.objects.create_user("Ada@Example.org", "correct-horse-battery", name="Ada Lovelace")
>>> ada.email
'ada@example.org'
>>> authenticate(email="ADA@example.org", password="correct-horse-battery")
<User: Ada Lovelace>
>>> User.objects.create_user("ada@EXAMPLE.org", "something-else", name="Not Ada")
Traceback (most recent call last):
  ...
django.db.utils.IntegrityError: duplicate key value violates unique constraint "accounts_user_email_key"
>>> User.objects.filter(pk=ada.pk).update(email="ADA@example.org")
Traceback (most recent call last):
  ...
django.db.utils.IntegrityError: new row for relation "accounts_user" violates check constraint "user_email_lower_case"
```

`update` goes past `save`, so the lower-casing in Python never ran. The table refused it all the same.

And take the database away while the site is running:

```text
$ curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/health/
{"database": "ok"} 200
$ docker compose stop db 2>/dev/null
$ curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/health/
{"database": "down"} 503
$ docker compose up -d --wait 2>/dev/null
$ curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/health/
{"database": "ok"} 200
```

The site noticed, said so, and was back by itself.

## Step 6: a linter that knows Django

A **linter** reads your code and points at likely mistakes without running it. Add this to `pyproject.toml`:

```toml
[tool.ruff]
line-length = 110

[tool.ruff.lint]
select = ["E", "F", "I", "B", "DJ", "S", "UP", "SIM"]

[tool.ruff.lint.per-file-ignores]
"**/tests/*" = ["S105", "S106"]
"**/migrations/*" = ["E501", "I001"]
```

The letters are groups of rules. `B` finds likely bugs, `DJ` knows Django, `S` looks for security mistakes, and `I` keeps the imports in order. Tests may have passwords in them, and generated migrations may have long lines.

Here's what it says about a view that somebody wrote in a hurry:

```text
$ cat desk/hurry.py
import subprocess

from django import forms
from django.utils.safestring import mark_safe

from .models import Ticket

class HurryForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = "__all__"

def ping(request, host, seen=[]):
    out = subprocess.run(f"ping -c1 {host}", shell=True, capture_output=True)
    return mark_safe(f"<pre>{out.stdout}</pre>")
$ uv run ruff check --output-format concise desk/hurry.py
desk/hurry.py:1:1: I001 [*] Import block is un-sorted or un-formatted
desk/hurry.py:11:9: DJ007 Do not use `__all__` with `ModelForm`, use `fields` instead
desk/hurry.py:13:30: B006 Do not use mutable data structures for parameter defaults
desk/hurry.py:14:11: S602 `subprocess` call with `shell=True` identified, security issue
desk/hurry.py:15:12: S308 Use of `mark_safe` may expose cross-site scripting vulnerabilities
Found 5 errors.
[*] 1 fixable with `--fix` (1 unsafe fix available with `--fix --unsafe-fixes`).
```

Four real holes, found in a few milliseconds: a form that lets visitors set every field, a list that's shared between all visitors, a command that runs whatever a visitor types, and a page that shows it without escaping.

`ruff format` is the other half. It decides where the spaces and line breaks go, so that nobody has to discuss it.

## Step 7: tests

`config/tests.py` checks the reader. A mistake there would hit every setting:

```python
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from .env import Env


class EnvTests(SimpleTestCase):
    def test_everything_that_is_wrong_is_reported_at_once(self):
        env = Env({"DEBUG": "maybe", "DATABASE_URL": "mysql://x"})
        env.text("SECRET_KEY")
        env.switch("DEBUG")
        env.database("DATABASE_URL")
        with self.assertRaises(ImproperlyConfigured) as caught:
            env.check()
        for name in ("SECRET_KEY", "DEBUG", "DATABASE_URL"):
            self.assertIn(name, str(caught.exception))

    def test_debug_is_off_unless_somebody_turns_it_on(self):
        self.assertFalse(Env({}).switch("DEBUG"))
        self.assertTrue(Env({"DEBUG": "Yes"}).switch("DEBUG"))

    def test_special_characters_in_a_password(self):
        database = Env({"URL": "postgresql://ada:p%40ss%2Fword@db:6000/desk"}).database("URL")
        self.assertEqual((database["PASSWORD"], database["PORT"]), ("p@ss/word", 6000))
```

It uses `SimpleTestCase`, which doesn't need a database. Next, `accounts/tests/test_users.py` (delete `accounts/tests.py`, and put an empty `__init__.py` in the folder):

```python
from django.contrib.auth import authenticate, get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

User = get_user_model()


class UserTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ada = User.objects.create_user("Ada@Example.org", "correct-horse-battery", name="Ada Lovelace")

    def test_the_case_of_the_address_doesnt_matter(self):
        self.assertEqual(authenticate(email="ada@example.ORG", password="correct-horse-battery"), self.ada)

    def test_one_account_for_each_address(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user("ADA@example.org", "x", name="Another Ada")
        with self.assertRaisesMessage(ValidationError, "already"):
            User(email="ada@EXAMPLE.org", name="Another Ada", password="x").full_clean()

    def test_a_new_user_has_no_rights(self):
        self.assertFalse(self.ada.is_staff or self.ada.is_superuser)
```

And `desk/tests/test_tickets.py`, in the same way:

```python
from unittest import mock

from django.contrib.auth import get_user_model
from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse

from desk.models import Ticket


class TicketTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.ada = users.create_user("ada@example.org", name="Ada")
        cls.eve = users.create_user("eve@example.org", name="Eve")
        cls.ticket = Ticket.objects.create(title="Printer on fire", description="Really.", requester=cls.ada)

    def test_a_ticket_belongs_to_the_person_who_sent_it(self):
        self.client.force_login(self.eve)
        data = {"title": "No coffee", "description": "Help", "requester": self.ada.pk}
        response = self.client.post(reverse("desk:new"), data)
        ticket = Ticket.objects.get(title="No coffee")
        self.assertRedirects(response, ticket.get_absolute_url())
        self.assertEqual(ticket.requester, self.eve)

    def test_others_dont_see_it(self):
        for user, status in ((self.ada, 200), (self.eve, 404)):
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.ticket.get_absolute_url()).status_code, status)
        self.assertNotContains(self.client.get(reverse("desk:list")), "Printer")

    def test_health(self):
        self.assertEqual(self.client.get(reverse("desk:health")).status_code, 200)
        with mock.patch("desk.views.connection.cursor", side_effect=OperationalError):
            self.assertEqual(self.client.get(reverse("desk:health")).status_code, 503)
```

`mock.patch` puts a fake in place of the real thing during the test. That's how you test the bad day without having one.

`config/test_settings.py` has one line more than in D7:

```python
from .settings import *  # noqa: F403

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
SECURE_SSL_REDIRECT = False  # the test client speaks plain HTTP
```

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 9 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.........
----------------------------------------------------------------------
Ran 9 tests in 0.143s

OK
Destroying test database for alias 'default'...
```

These tests run on PostgreSQL, like the real site. It's tempting to test with SQLite because it's quicker to set up. But the two don't agree on constraints, on locks or on search, and those are what the next lessons are about.

## Step 8: on every push

`.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    services:
      db:
        image: postgres:18-alpine
        env:
          POSTGRES_USER: emberdesk
          POSTGRES_PASSWORD: emberdesk
          POSTGRES_DB: emberdesk
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U emberdesk" --health-interval 2s --health-retries 30
    env:
      SECRET_KEY: only-for-the-test-run-and-not-used-anywhere-else-at-all
      DATABASE_URL: postgresql://emberdesk:emberdesk@127.0.0.1:5432/emberdesk
      ALLOWED_HOSTS: desk.example
      EMAIL_HOST: mail.example
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.4.2
      - run: uv sync --locked
      - run: uv run ruff format --check
      - run: uv run ruff check
      - run: uv run manage.py makemigrations --check --dry-run
      - run: uv run manage.py check --deploy --fail-level WARNING
      - run: uv run manage.py test --settings config.test_settings
```

GitHub starts a fresh machine for each push, with a PostgreSQL next to it, and runs the steps in order. When one fails, the push gets a red cross. Read the steps from top to bottom:

1. `uv sync --locked` installs exactly the versions in `uv.lock`, and fails if that file is out of date. Commit `uv.lock`.
2. The two `ruff` steps.
3. `makemigrations --check` fails when somebody changed a model and forgot the migration. It happens to everyone.
4. `check --deploy` looks at the settings the way they'd be on the server. That works because `DEBUG` isn't set here, so it's off.
5. The tests, last, because they take the longest.

`permissions: contents: read` means that the job can read your code and nothing else. If a package you install turns out to be malicious, it can't change your repository.

> [!TIP]
> Try the steps on your own machine first. It's quicker than waiting for a red cross. This is the one that surprises people:

```text
$ DEBUG= EMAIL_HOST=mail.example uv run manage.py check --deploy --fail-level WARNING
System check identified no issues (2 silenced).
```

"2 silenced" are the two that `settings.py` puts aside, with a reason. A warning that you've decided about should be silenced in writing. Otherwise you get used to seeing warnings, and miss the new one.

Then make the check count. On GitHub, under **Settings → Rules**, say that `main` only accepts changes whose `test` job is green.

## How it works

**What happens to `.env`.** `uv run` reads the file, puts the values into the environment and starts Python. Django never knows that there was a file. On the server there won't be one: the values come from the system that starts the site (D18). The code is the same.

**Why the user model is so special.** The sessions, the admin's log and your tickets all point to the user table with foreign keys. Each migration remembers which table it pointed to. If the user changes from `auth.User` to `accounts.User` later, all these keys point to the wrong table, and Django can't work out the way by itself. Even if you're happy with Django's own user, start with `class User(AbstractUser): pass`. An empty class today is a free choice tomorrow.

## Practice

**1.** What happens with `DEBUG=False`, with a capital F? And with `DEBUG=nope`?

:::answer
`switch` makes the text lower case first, so `False` is "off". `nope` is in neither list, so it's reported as a problem and the site doesn't start. With `bool(os.environ["DEBUG"])`, both would have turned debug mode **on**.
:::

**2.** The health page answers 200 although nobody can sign in, because the table with the sessions is gone. Should `health` have noticed?

:::answer
You could ask for a row from that table as well, and then for the next one, and in the end the check is slower than the site. Keep it at "can I reach what I depend on?". For "does signing in work?", you need something that signs in, like a test, from outside. D21 builds one.
:::

**3.** Take `"django.db.backends.postgresql"` in `env.py` and think about SQLite for the tests. Which test in this lesson would tell you less?

:::answer
`test_one_account_for_each_address` would still pass, because SQLite has unique and check constraints too. But it wouldn't prove anything about PostgreSQL. It gets worse in D9: SQLite has no row locks, so a test for two people at the same moment can't even be written.
:::

> [!PROJECT]
> **Secrets from files.** Many servers hand over a secret as a file and not as a variable, because variables turn up in error reports and in lists of processes. Teach `Env.text` that `SECRET_KEY_FILE=/run/secrets/key` means "the value is in this file". A file that can't be read is a problem with a clear message. An empty file counts as missing. Both at once is a mistake, because nobody can tell which one you meant. Write a test for each. You'll use it in D18.

:::hint
`token_urlsafe` never ends with a line break, but files usually do. Use `strip()`. For the tests, make the file in a `tempfile.TemporaryDirectory`, and let `addCleanup` remove it.
:::

:::solution Project solution
In `config/env.py`, with `from pathlib import Path` at the top:

```python
    def text(self, name, default=None):
        value = self.values.get(name, "").strip()
        file = self.values.get(f"{name}_FILE", "").strip()
        if value and file:
            self.problems.append(f"{name} and {name}_FILE are both set")
        elif file:
            try:
                value = Path(file).read_text(encoding="utf-8").strip()
            except (OSError, UnicodeDecodeError):
                self.problems.append(f"{name}_FILE: can't read {file}")
                return ""
        if value:
            return value
        if default is None:
            self.problems.append(f"{name} is missing")
        return default or ""
```

`config/test_env_files.py`:

```python
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from .env import Env


class SecretFileTests(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name, "secret")
        self.file.write_text("ember\n", encoding="utf-8")

    def test_a_secret_from_a_file(self):
        env = Env({"KEY_FILE": str(self.file)})
        self.assertEqual(env.text("KEY"), "ember")
        self.assertEqual(env.problems, [])

    def test_a_file_that_isnt_there(self):
        env = Env({"KEY_FILE": str(self.file) + "x"})
        env.text("KEY")
        self.assertEqual(len(env.problems), 1)
        self.assertIn("KEY_FILE", env.problems[0])

    def test_an_empty_file_is_a_missing_value(self):
        self.file.write_text("\n", encoding="utf-8")
        env = Env({"KEY_FILE": str(self.file)})
        env.text("KEY")
        self.assertEqual(env.problems, ["KEY is missing"])

    def test_both_at_once_is_a_mistake(self):
        env = Env({"KEY": "spark", "KEY_FILE": str(self.file)})
        env.text("KEY")
        self.assertIn("both", env.problems[0])
```

When the file can't be read, it returns at once. Otherwise you'd get two messages about the same mistake: "can't read" and "is missing".
:::

## Quick reference

| Task | How |
|---|---|
| Start the database | `docker compose up -d --wait` |
| Look inside | `uv run manage.py dbshell` (needs `psql`), or `docker compose exec db psql -U emberdesk` |
| Start again from nothing | `docker compose down -v`, `up`, then `migrate` |
| Read `.env` in this terminal | `export UV_ENV_FILE=.env` |
| Make a key | `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| The user in a model | `settings.AUTH_USER_MODEL` |
| The user anywhere else | `get_user_model()` |
| Lint, and repair what's easy | `uv run ruff check --fix` |
| Format | `uv run ruff format` |
| A forgotten migration? | `manage.py makemigrations --check` |
| Ready for the server? | `manage.py check --deploy` with `DEBUG` off |

## Self-check

**Q1.** Why is it good that a site refuses to start when a setting is missing?

:::answer
You notice at once, while you're looking, and the old version can keep running. A site that starts with a guess fails later, for a visitor, in a place that has nothing to do with the setting.
:::

**Q2.** `save()` already makes the address lower case. What's the constraint for?

:::answer
`save()` only runs when somebody calls it. `update()`, `bulk_create()`, a script with SQL and the next program that uses the same database all go past it. The constraint is in the one place that nobody gets around.
:::

**Q3.** Why must `uv.lock` be in Git?

:::answer
`pyproject.toml` says which versions are allowed, and the lock file says which ones you really have. With it, the checks, your colleague and the server get exactly the versions that you tested.
:::

> [!CHECK]
> You're done with D8 when the site runs on PostgreSQL, `ruff check` is quiet, all tests pass, and a push to GitHub gets its green tick. Next, tickets get a state, and two people try to take the same one: [D9, rules the database keeps](/tracks/django/d09-rules-in-the-database).
