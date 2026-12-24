---
title: "D0: A Django site on your own machine"
group: "Part 1: A command vault"
summary: "Install Django, start a project, find out what every file is for, and answer your first request, from the address bar to your Python function and back."
decks: [python, web-dev]
---
## What you'll build

A running Django project with one page of your own, saved in Git. It says what time the server thinks it is, which is enough to prove that the page was made by Python and isn't a file.

Over Part 1 of this track it grows into a **command vault**: a private site for the commands you keep looking up, with search, tags, accounts and tests.

## What you'll learn

- What a web framework does for you, and what's left for you to write
- Installing Django in its own environment with uv
- What each file in a new project is for
- The path of a request: address, URL pattern, view, response
- Reading Django's error page
- Why text from a visitor must never go into a page as it is

## Before you start

You need to be comfortable with Python functions, dictionaries, imports and classes. If one of those feels shaky, do [Python projects P0 to P3](/tracks/python-projects) first, and keep [the page on classes](/python-reference/classes-and-dataclasses) open for D2. A little HTML helps too: [the HTML cheat sheet](/web-reference/html-cheat-sheet) is enough.

## What a framework does

When you open a web page, your browser sends a short piece of text called a **request** to a server. The server sends a **response** back: a status code, some headers and, usually, HTML.

```text
GET /snippets/listening-ports/ HTTP/1.1        the request: method and path
Host: 127.0.0.1:8000                           headers

HTTP/1.1 200 OK                                the response: status
Content-Type: text/html; charset=utf-8         headers

<!doctype html> ...                            body
```

You could write a program that reads that text and answers it. Then you'd need sign-in, forms, a database, protection against attacks and an admin screen, and you'd write all of those again for your next site.

**Django** has done those parts already. You write three things: which address leads to which function, what the function does, and what the page looks like. People describe it as "batteries included".

## Step 1: a project

This track uses **uv**, which installs Python versions and packages. If `uv --version` doesn't answer, install it with [P0's instructions](/tracks/python-projects/p00-setup).

```bash
cd ~/Developer                       # or wherever you keep your projects
uv init --bare cmdvault              # an empty Python project
cd cmdvault
uv add django
uv run django-admin startproject config .
```

Mind the dot at the end of the last line. It means "put the project here". Without it you get a folder inside a folder.

> [!NOTE]
> These lessons were written and run with **Django 6.1**, which needs Python 3.12 or newer. `uv add django` installs the current version. To get exactly the one used here, write `uv add 'django~=6.1.4'`.

Start it:

```bash
uv run manage.py runserver
```

```text
Watching for file changes with StatReloader
Performing system checks...

System check identified no issues (0 silenced).

You have 18 unapplied migration(s). Your project may not work properly until you apply the migrations for app(s): admin, auth, contenttypes, sessions.
Run 'python manage.py migrate' to apply them.
December 24, 2026 - 08:50:07
Django version 6.1.4, using settings 'config.settings'
Starting WSGI development server at http://127.0.0.1:8000/
Quit the server with CONTROL-C.
```

Open `http://127.0.0.1:8000/`. A rocket means that it works. The line about migrations is about the database, which starts in D2, so leave it for now.

Keep this terminal open. The server restarts by itself when you save a Python file. Open a second terminal in the same folder for everything else.

> [!PITFALL]
> `runserver` is for your own machine only. It hasn't been checked for security or built for many visitors at once. D18 puts a real server in front of your site.

## Step 2: what's in the folder

```text
cmdvault/
├── config/            the project: settings that hold for the whole site
│   ├── settings.py    database, installed apps, time zone, security switches
│   ├── urls.py        the site's table of addresses
│   ├── wsgi.py        the door a real web server comes in through
│   └── asgi.py        the same door, for async servers
├── manage.py          runs Django commands for this project
├── pyproject.toml     what the project needs
└── uv.lock            the exact versions you got
```

A Django **project** is made of **apps**. An app is a folder of code about one subject, such as the vault. Make one:

```bash
uv run manage.py startapp vault
```

```text
vault/
├── admin.py           how the app shows up on the admin site (D3)
├── apps.py            the app's name and start-up code
├── migrations/        the history of your database tables (D2)
├── models.py          your data, as Python classes (D2)
├── tests.py           tests (D7)
└── views.py           functions that answer requests (now)
```

Django doesn't look inside an app until you list it. In `config/settings.py`:

```python
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "vault",
]
```

> [!PITFALL]
> Forgetting this line gives puzzling results later: templates that "don't exist" and models without tables. When Django can't see something that is clearly there, check `INSTALLED_APPS` first.

## Step 3: answer a request

A **view** is a function that takes a request and returns a response. Replace what's in `vault/views.py`:

```python
from django.http import HttpResponse
from django.utils import timezone


def home(request):
    now = timezone.localtime()
    return HttpResponse(f"<h1>Command vault</h1><p>The server's clock says {now:%H:%M}.</p>")
```

Give it an address. Make a new file, `vault/urls.py`:

```python
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home),
]
```

Then connect the app's addresses to the site's. In `config/urls.py`:

```python
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("vault.urls")),
]
```

Reload the page in your browser. `curl` in the second terminal shows the same thing, with the headers that a browser hides:

```text
$ curl -si http://127.0.0.1:8000/ | grep -v '^Date\|^Server'
HTTP/1.1 200 OK
Content-Type: text/html; charset=utf-8
X-Frame-Options: DENY
Content-Length: 59
X-Content-Type-Options: nosniff
Referrer-Policy: same-origin
Cross-Origin-Opener-Policy: same-origin

<h1>Command vault</h1><p>The server's clock says 08:54.</p>
```

Django added those headers. `X-Frame-Options: DENY` stops other sites from showing yours inside a frame, and `nosniff` stops the browser from guessing file types. You get them because of the **middleware** in `settings.py`, a list of small functions that every request and response passes through.

## How it works: the path of a request

```text
browser: GET /
   │
   ▼
middleware            security, sessions, CSRF, sign-in ... in order
   │
   ▼
config/urls.py        "admin/"? no.  ""? yes, so look in vault.urls
   │
   ▼
vault/urls.py         ""? yes, so call views.home
   │
   ▼
views.home(request)   your code: returns an HttpResponse
   │
   ▼
middleware            the same list, from the bottom up
   │
   ▼
browser: 200 OK
```

Django reads the patterns **from top to bottom** and takes the first that fits. `include` cuts off the part that matched and hands the rest to the next file. An empty string `""` matches when there's nothing left.

Ask for an address that isn't in the table, such as `http://127.0.0.1:8000/nothing`, and Django shows a page with every pattern it tried. That page is there because of `DEBUG = True` in the settings.

> [!PITFALL]
> `DEBUG = True` also shows your source code and settings to anyone who causes an error. On a site that others can reach it must be `False`, always. D8 makes the setting come from outside the code so that you can't forget it.

## Step 4: a page with a hole in it

Addresses can carry values. Add this view to try it out:

```python
def hello(request, name):
    return HttpResponse(f"<h1>Hello {name}</h1>")
```

and this line to `vault/urls.py`:

```python
path("hello/<str:name>/", views.hello),
```

`<str:name>` takes one piece of the address and passes it to the view as `name`. There are others: `<int:year>` only matches whole numbers and gives you an `int`, and `<slug:slug>` matches letters, digits, `-` and `_`.

```text
$ curl -s http://127.0.0.1:8000/hello/Ada/; echo
<h1>Hello Ada</h1>
$ curl -s 'http://127.0.0.1:8000/hello/%3Cimg%20src=x%20onerror=alert(1)%3E/'; echo
<h1>Hello <img src=x onerror=alert(1)></h1>
```

Look at the second answer. The visitor wrote HTML in the address, and your page repeated it as HTML. Open that address in a browser and the script in it runs, **on your site**. An attacker only has to get a signed-in user to click such a link, and the script can do whatever that user can. This is **cross-site scripting**, XSS for short, and it's one of the most common holes on the web.

The cure is to turn the special characters into harmless ones on the way out:

```python
from django.utils.html import format_html

def hello(request, name):
    return HttpResponse(format_html("<h1>Hello {}</h1>", name))
```

```text
$ curl -s 'http://127.0.0.1:8000/hello/%3Cimg%20src=x%20onerror=alert(1)%3E/'; echo
<h1>Hello &lt;img src=x onerror=alert(1)&gt;</h1>
```

Now the browser shows the text `<img src=x …>` and runs nothing. You'd have to remember this in every place, for every value, for ever. Nobody can. That's the best reason for the **templates** in the next lesson: they do it by themselves.

Take the `hello` view and its line out again before you go on.

## Step 5: save it in Git

Some files must never go into Git: the environment (anyone can rebuild it), the database (it's your data) and secrets. Make `.gitignore`:

```text
.venv/
__pycache__/
db.sqlite3
.env
```

```bash
git init
git add .
git status                  # read the list: is there anything private in it?
git commit -m "D0: an empty vault"
```

> [!NOTE]
> `settings.py` has a `SECRET_KEY`, which Django uses to sign things such as sessions and password reset links. The one you have is marked `django-insecure-` because it's in your code. That's fine on your own machine. D8 moves it out, before the site goes anywhere else.

## Practice

**1.** Add a page at `/shift/<int:hours>/` that says what time it will be that many hours from now. What happens at `/shift/ten/`, and what happens at `/shift/99999999999/`?

:::hint
`timezone.localtime() + timedelta(hours=hours)`. Import `timedelta` from `datetime`.
:::

:::solution
```python
from datetime import timedelta

from django.http import Http404, HttpResponse
from django.utils import timezone


def shift(request, hours):
    try:
        then = timezone.localtime() + timedelta(hours=hours)
    except OverflowError:
        raise Http404("that's too far away")
    return HttpResponse(f"<p>In {hours} hours it will be {then:%A %H:%M}.</p>")
```

```python
path("shift/<int:hours>/", views.shift),
```

`/shift/ten/` gives 404 before your view runs, because `ten` doesn't fit `<int:hours>`. The huge number does fit, and without the `try` it's an `OverflowError` and a 500: the server broke. A value that has the right type can still be a bad value. An f-string is safe here only because `hours` is an `int`.
:::

**2.** The clock on your page is probably wrong by some hours. Find the setting and fix it.

:::answer
`TIME_ZONE = "UTC"` in `config/settings.py`. Use a name from the time zone database, such as `"America/Los_Angeles"` or `"Europe/Oslo"`. Django keeps times in UTC inside, and `localtime()` turns them into this zone for showing. Leave `USE_TZ = True` alone.
:::

> [!CHALLENGE]
> Write a page at `/headers/` that lists every header your browser sent (`request.headers` works like a dictionary). Use `format_html_join` from `django.utils.html`. Then send a header with HTML in it, with `curl -H 'X-Test: <b>hi</b>'`, and check that your page shows it as text.

:::solution Solution
```python
from django.utils.html import format_html, format_html_join


def headers(request):
    rows = format_html_join("", "<tr><td>{}</td><td>{}</td></tr>", request.headers.items())
    return HttpResponse(format_html("<table>{}</table>", rows))
```

`format_html_join` escapes each value and joins the pieces. Its result is marked as safe HTML, so the outer `format_html` puts it in unchanged. Remove the page afterwards: it's handy for you, and for anyone else who's curious about your set-up.
:::

## Quick reference

| Task | How |
|---|---|
| New project here | `uv run django-admin startproject config .` |
| New app | `uv run manage.py startapp name`, then add it to `INSTALLED_APPS` |
| Start the server | `uv run manage.py runserver` (another port: `runserver 8001`) |
| Look for mistakes | `uv run manage.py check` |
| An address | `path("snippets/<slug:slug>/", views.detail)` |
| Another file of addresses | `path("", include("vault.urls"))` |
| Not found | `raise Http404("why")` |
| Safe HTML from Python | `format_html("<b>{}</b>", value)` |

## Self-check

**Q1.** What's the difference between a project and an app?

:::answer
The project is the whole site: its settings and its main table of addresses. An app is a folder of code about one subject inside it. A project has many apps, and an app can be used in more than one project.
:::

**Q2.** A visitor asks for `/snippets/42/`. Two patterns fit. Which one is used?

:::answer
The first one in the list. Django goes from top to bottom and stops at the first match, so put the more exact pattern above the more general one.
:::

**Q3.** Why is putting a visitor's text into HTML with an f-string dangerous, when the visitor only sees their own text?

:::answer
Because someone else can choose the text. An attacker makes a link with a script in it and sends it to a person who's signed in to your site. The script then runs as part of your site, with that person's session.
:::

> [!CHECK]
> You're done with D0 when your own page answers at `http://127.0.0.1:8000/`, and you can say which files the request passed on the way. Next: [D1, real pages from templates](/tracks/django/d01-pages-and-templates).
