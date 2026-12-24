---
title: "D1: Pages from templates"
group: "Part 1: A command vault"
summary: "Turn a list of commands into real pages: templates that share one layout, links that can't go stale, a stylesheet, a proper 404, and text that can't break out into HTML."
decks: [python, web-dev]
---
## What you'll build

The first real pages of the command vault: a list of commands as cards, and a page for each command with its notes. The data is still a Python list. That's on purpose, so that you only learn one new thing at a time. D2 moves it into a database, and the pages will hardly notice.

## What you'll learn

- Templates: variables, filters, tags
- One layout for every page, with `extends` and `block`
- Naming addresses, so that links follow when an address changes
- Style sheets and other static files
- What automatic escaping protects, and the three places where it doesn't

## Step 1: something to show

Make `vault/samples.py`:

```python
"""The first commands in the vault. The next lesson moves them into a database."""

SNIPPETS = [
    {
        "slug": "largest-folders",
        "title": "Find the largest folders",
        "shell": "Bash",
        "command": "du -h --max-depth=1 /var 2>/dev/null | sort -hr | head",
        "notes": "Start at /var and work down. The 2>/dev/null part hides folders you may not read.",
        "risky": False,
    },
    {
        "slug": "listening-ports",
        "title": "Who is listening on which port",
        "shell": "Bash",
        "command": "sudo ss -tulpn",
        "notes": "t = TCP, u = UDP, l = listening, p = the program, n = numbers instead of names.",
        "risky": False,
    },
    {
        "slug": "undo-last-commit",
        "title": "Undo the last commit, keep the changes",
        "shell": "Git",
        "command": "git reset --soft HEAD~1",
        "notes": "Only for a commit you haven't pushed yet.",
        "risky": True,
    },
    {
        "slug": "failed-logons",
        "title": "The latest failed logons",
        "shell": "PowerShell",
        "command": "Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4625} -MaxEvents 20",
        "notes": "Needs a window opened as administrator.",
        "risky": False,
    },
]
```

## Step 2: two views

`render` takes the request, the name of a template, and a dictionary called the **context**. The names in the context are the only names the template can see.

```python
from django.http import Http404
from django.shortcuts import render

from .samples import SNIPPETS


def snippet_list(request):
    return render(request, "vault/snippet_list.html", {"snippets": SNIPPETS})


def snippet_detail(request, slug):
    for snippet in SNIPPETS:
        if snippet["slug"] == slug:
            return render(request, "vault/snippet_detail.html", {"snippet": snippet})
    raise Http404(f"no snippet called {slug!r}")
```

`Http404` isn't returned, it's **raised**. Django catches it and answers with status 404.

The addresses, in `vault/urls.py`:

```python
from django.urls import path

from . import views

app_name = "vault"

urlpatterns = [
    path("", views.snippet_list, name="list"),
    path("snippets/<slug:slug>/", views.snippet_detail, name="detail"),
]
```

Each path now has a **name**, and `app_name` puts the app's name in front of it: `vault:list`, `vault:detail`. From here on you never write an address in a page by hand. You write the name, and Django works out the address.

## Step 3: the layout

Templates go in a folder called `templates` inside the app, and there in one more folder with the app's name: `vault/templates/vault/`. That looks like one `vault` too many. It's there because Django puts the templates of all apps in one big pile. If two apps both have a `base.html`, you'd get whichever comes first. With `vault/base.html` there's no doubt.

`vault/templates/vault/base.html`:

```html
{% load static %}
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Command vault{% endblock %}</title>
  <link rel="stylesheet" href="{% static 'vault/site.css' %}">
</head>
<body>
  <header>
    <a class="brand" href="{% url 'vault:list' %}">&gt;_ Command vault</a>
  </header>
  <main>
    {% block content %}{% endblock %}
  </main>
</body>
</html>
```

Three kinds of marks:

| Mark | Does | Example |
|---|---|---|
| `{{ … }}` | puts a value in the page | `{{ snippet.title }}` |
| `{% … %}` | does something: a loop, a link, a block | `{% url 'vault:list' %}` |
| `{# … #}` | a comment that never reaches the visitor | `{# TODO #}` |

`{% block content %}` is an empty place that other templates fill in.

## Step 4: the pages

`vault/templates/vault/snippet_list.html`:

```html
{% extends "vault/base.html" %}

{% block content %}
  <h1>{{ snippets|length }} command{{ snippets|length|pluralize }}</h1>
  <ul class="cards">
    {% for snippet in snippets %}
      <li class="card">
        <h2><a href="{% url 'vault:detail' snippet.slug %}">{{ snippet.title }}</a></h2>
        <p class="tag">{{ snippet.shell }}{% if snippet.risky %} · <strong class="risky">changes things</strong>{% endif %}</p>
        <pre><code>{{ snippet.command }}</code></pre>
      </li>
    {% empty %}
      <li>The vault is empty.</li>
    {% endfor %}
  </ul>
{% endblock %}
```

`vault/templates/vault/snippet_detail.html`:

```html
{% extends "vault/base.html" %}

{% block title %}{{ snippet.title }} | {{ block.super }}{% endblock %}

{% block content %}
  <h1>{{ snippet.title }}</h1>
  <p class="tag">{{ snippet.shell }}</p>
  {% if snippet.risky %}
    <p class="risky">This command changes things. Read the notes before you run it.</p>
  {% endif %}
  <pre><code>{{ snippet.command }}</code></pre>
  <p>{{ snippet.notes|default:"No notes yet." }}</p>
  <p><a href="{% url 'vault:list' %}">All commands</a></p>
{% endblock %}
```

What to notice:

- `extends` must be the **first** tag in the file. It says "take that layout, and I'll fill in its blocks". Anything outside a block is thrown away, without a word.
- `snippet.title` looks up the dictionary key `"title"`. The dot also works for an attribute, a method without arguments, and a position in a list (`snippets.0`).
- `|` sends a value through a **filter**. `snippets|length|pluralize` counts them, and then gives an "s" unless there's exactly one.
- `{% empty %}` is what the loop shows when there's nothing to loop over. Write it every time. An empty page looks broken.
- `{{ block.super }}` is what the layout had in that block.

> [!PITFALL]
> A name that doesn't exist isn't an error in a template. `{{ snippet.titel }}` shows nothing at all. When a value is missing from a page, look for a spelling mistake there first.

## Step 5: a style sheet

Files that are sent as they are, such as CSS, images and JavaScript, are **static files**. They follow the same rule: `vault/static/vault/site.css`.

```css
:root {
  color-scheme: dark;
  --bg: #0a0f1a;
  --panel: #111a2b;
  --line: #26405f;
  --text: #dbe7f5;
  --cyan: #38e1ff;
  --amber: #ffc857;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font: 1rem/1.6 system-ui, sans-serif;
}
header { border-bottom: 1px solid var(--line); padding: 1rem; }
main { max-width: 60rem; margin: 0 auto; padding: 1rem; }
a { color: var(--cyan); }
.brand { font: 700 1.1rem ui-monospace, monospace; text-decoration: none; }
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(18rem, 100%), 1fr));
  gap: 1rem;
  padding: 0;
  list-style: none;
}
.card { background: var(--panel); border: 1px solid var(--line); border-radius: .5rem; padding: 1rem; }
.card h2 { margin: 0; font-size: 1.1rem; }
.tag { margin: .25rem 0; font-size: .9rem; opacity: .85; }
.risky { color: var(--amber); }
pre { background: #060a12; border-left: 3px solid var(--cyan); padding: .75rem; overflow-x: auto; }
```

`{% static 'vault/site.css' %}` in the layout gives the file's address. Today that's `/static/vault/site.css`. On a live site it will be something like `site.4f1c2ab9.css`, so that browsers can keep a file for ever and still get the new one after a change. Because you used the tag, no page has to change.

> [!NOTE]
> A new `static` or `templates` folder is only noticed when the server starts. If the page has no style, stop `runserver` with Ctrl+C and start it again.

To design pages that look better than this one, learn HTML and CSS in [their own track](/tracks/html-css), then build whole designs in [Beautiful pages: templates you can reuse](/tracks/web-templates). What you make there goes into these two folders.

## Step 6: look at what comes out

```text
$ curl -s http://127.0.0.1:8000/snippets/undo-last-commit/

<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Undo the last commit, keep the changes | Command vault</title>
  <link rel="stylesheet" href="/static/vault/site.css">
</head>
<body>
  <header>
    <a class="brand" href="/">&gt;_ Command vault</a>
  </header>
  <main>
    
  <h1>Undo the last commit, keep the changes</h1>
  <p class="tag">Git</p>
  
    <p class="risky">This command changes things. Read the notes before you run it.</p>
  
  <pre><code>git reset --soft HEAD~1</code></pre>
  <p>Only for a commit you haven&#x27;t pushed yet.</p>
  <p><a href="/">All commands</a></p>

  </main>
</body>
</html>
```

Your tags are gone and only HTML is left. The visitor can't see that Django made it. (Template tags leave empty lines behind. They do no harm.)

And look at the apostrophe in `haven&#x27;t`. You didn't write that.

## How it works: automatic escaping

Every `{{ … }}` is **escaped**: the characters `<`, `>`, `&`, `'` and `"` turn into codes that the browser shows as characters and never reads as HTML. In D0 you had to remember to do that. Here you'd have to go out of your way not to.

```python
>>> from django.template import Context, Template
>>> evil = "<script>alert(1)</script>"
>>> Template("<p>{{ text }}</p>").render(Context({"text": evil}))
'<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>'
>>> Template("<p>{{ text|safe }}</p>").render(Context({"text": evil}))
'<p><script>alert(1)</script></p>'
>>> Template("<a href={{ text }}>x</a>").render(Context({"text": "x onclick=alert(1)"}))
'<a href=x onclick=alert(1)>x</a>'
>>> Template('<a href="{{ text }}">x</a>').render(Context({"text": "javascript:alert(1)"}))
'<a href="javascript:alert(1)">x</a>'
```

The first one is what you want. The other three are the places where escaping can't save you:

1. **`|safe` turns it off.** The name sounds good, and it means "I promise that this is safe". Only use it on HTML that your own code made. Never on anything a person typed.
2. **An attribute without quotes.** A space is enough to start a new attribute. Always write `href="{{ … }}"`, with the quotes.
3. **An address from a visitor.** `javascript:` has no special characters, so nothing is escaped. Check that such a link starts with `https://` before you save it. Django's `URLField` does that for you.

There's a fourth: inside a `<script>` element, HTML escaping is the wrong kind. Use `{{ data|json_script:"my-data" }}` there, which writes the data as JSON in an element that isn't run.

## Practice

**1.** The addresses should be `/commands/…` instead of `/snippets/…`. How many files do you have to change?

:::answer
One line in one file: the `path` in `vault/urls.py`. Every link is made with `{% url %}`, so they all follow. Try it, click through the site, and put it back.
:::

**2.** Show the number of risky commands on the list page: "4 commands, 1 changes things". Should the counting happen in the template or in the view?

:::solution
In the view. Templates can loop and compare, but they're a poor place for calculations: they're hard to test there, and hard to read.

```python
def snippet_list(request):
    risky = sum(snippet["risky"] for snippet in SNIPPETS)
    return render(request, "vault/snippet_list.html", {"snippets": SNIPPETS, "risky": risky})
```

```html
<h1>{{ snippets|length }} command{{ snippets|length|pluralize }}{% if risky %}, {{ risky }} change{{ risky|pluralize:"s," }} things{% endif %}</h1>
```

`pluralize:"s,"` gives "s" for one and nothing for more, because the verb goes the other way round.
:::

**3.** Ask for `/snippets/nope/`. You get Django's debug page. Make your own page for "not found", and find out how to see it.

:::hint
Django looks for a template called `404.html`, outside the app's own folder: `vault/templates/404.html`. It's only used when `DEBUG` is `False`. Then you also need `ALLOWED_HOSTS = ["127.0.0.1"]`.
:::

:::solution
`vault/templates/404.html`:

```html
{% extends "vault/base.html" %}

{% block title %}Not found | {{ block.super }}{% endblock %}

{% block content %}
  <h1>There's nothing here</h1>
  <p>The command may have been deleted. <a href="{% url 'vault:list' %}">See all commands</a>.</p>
{% endblock %}
```

Set `DEBUG = False` and `ALLOWED_HOSTS = ["127.0.0.1"]` in `settings.py`, look at the page, and set them back. The style is gone while `DEBUG` is off, because `runserver` stops sending static files. That's right: a real site sends them in another way (D18). To see it with its style, start the server with `runserver --insecure`.
:::

> [!PROJECT]
> **A Copy button.** Add a button to the detail page that copies the command. Put the JavaScript in a static file, not in the page. Someone without JavaScript must not see a button that does nothing.

:::solution Project solution
`vault/static/vault/copy.js`:

```js
for (const block of document.querySelectorAll("pre[data-copy]")) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "Copy";
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(block.innerText);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Couldn't copy";
    }
    setTimeout(() => (button.textContent = "Copy"), 1500);
  });
  block.after(button);
}
```

In `base.html`, inside `<head>`:

```html
<script src="{% static 'vault/copy.js' %}" defer></script>
```

In `snippet_detail.html`, mark the block:

```html
<pre data-copy><code>{{ snippet.command }}</code></pre>
```

The script makes the button, so without JavaScript there isn't one. `defer` waits until the page has been read. And because no script is written inside the page itself, you can forbid such scripts completely in D13. That closes the door on most XSS.

`navigator.clipboard` only works on `https://` pages and on your own machine.
:::

## Quick reference

| Task | How |
|---|---|
| Page from a template | `render(request, "vault/page.html", {"key": value})` |
| Use a layout | `{% extends "vault/base.html" %}` as the first tag |
| Loop, with a text for "none" | `{% for x in xs %} … {% empty %} … {% endfor %}` |
| Link | `{% url 'vault:detail' snippet.slug %}` |
| Static file | `{% load static %}`, then `{% static 'vault/site.css' %}` |
| Text for an empty value | `{{ notes\|default:"No notes yet." }}` |
| Line breaks in typed text | `{{ notes\|linebreaks }}` |
| A date | `{{ created\|date:"j M Y" }}` |
| Data for JavaScript | `{{ data\|json_script:"my-data" }}` |

## Self-check

**Q1.** Your page shows the layout, but not the text you wrote in the child template. What's the most likely mistake?

:::answer
The text is outside a `{% block %}`, or in a block whose name isn't in the layout. In both cases Django leaves it out without an error.
:::

**Q2.** Why does the template folder have the app's name in it twice?

:::answer
Django searches the `templates` folders of all apps as if they were one. The second `vault` makes the name `vault/base.html`, which can't be mixed up with another app's `base.html`.
:::

**Q3.** A colleague fixes a page where `<b>` shows as text by adding `|safe`. The text comes from a form. What's wrong?

:::answer
Now anyone who fills in that form can put a script in the page. If people need bold text, turn a small, safe language such as Markdown into HTML with a library that removes everything else, and mark only that result as safe.
:::

> [!CHECK]
> You're done with D1 when the list links to every command, a wrong address gives 404, and `<script>` in a title shows up as text. Next: [D2, the database](/tracks/django/d02-the-database).
