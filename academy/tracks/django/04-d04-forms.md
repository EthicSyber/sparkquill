---
title: "D4: Forms you can trust"
group: "Part 1: A command vault"
summary: "Let people add, change and delete commands on the site: a form that checks its input, protection against forged requests, a page that survives a reload, and a rule that keeps passwords out."
decks: [python, web-dev]
---
## What you'll build

Three pages: add a command, change one, delete one. The form refuses commands with a real password in them, which is something people paste by accident all the time. Nothing on these pages can be set off by a link on another site.

## What you'll learn

- GET for looking, POST for changing, and why it matters
- A form made from a model, and what it checks
- Your own checks, for one field and for several together
- CSRF: the attack, and the token that stops it
- Redirect after POST, so that a reload doesn't save twice
- Two traps: addresses that collide, and help text that isn't escaped

## Step 1: the form

`vault/forms.py`:

```python
import re

from django import forms

from .models import Snippet

SECRET = re.compile(
    r"""(?ix)
    \b(password|passwd|pwd|token|secret|api_?key)\s*[=:]\s*   # password=
        ["']?(?![<$%{*"'])[^\s"']{4,}                          # hunter2, but not <password> or $PASSWORD
    | \bAKIA[0-9A-Z]{16}\b                                    # an AWS access key
    | -----BEGIN\ [A-Z ]*PRIVATE\ KEY-----
    """
)


class SnippetForm(forms.ModelForm):
    class Meta:
        model = Snippet
        fields = ["title", "shell", "command", "notes", "risky"]
        widgets = {
            "command": forms.Textarea(attrs={"rows": 4, "spellcheck": "false"}),
            "notes": forms.Textarea(attrs={"rows": 4}),
        }
        help_texts = {
            "command": "Write &lt;host&gt; or &lt;password&gt; where something has to be filled in.",
        }

    def clean_command(self):
        command = self.cleaned_data["command"]
        if SECRET.search(command):
            raise forms.ValidationError(
                "This looks like it has a real password or key in it. Write <password> instead.",
                code="secret",
            )
        return command

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("risky") and not cleaned.get("notes"):
            self.add_error("notes", "Say what this command changes, for the day you're in a hurry.")
        return cleaned
```

A `ModelForm` makes its fields from the model. You already wrote the lengths and the choices there, and they hold here too. `Meta.fields` lists what a visitor may set.

> [!PITFALL]
> **Name the fields. Never write `fields = "__all__"`.** One day the model gets a new field, such as `owner` or `approved`. With `"__all__"`, that field is in the form the same minute, and anyone can send it. This is called **mass assignment**, and it has let people make themselves administrators on well-known sites.

### Your own checks

When the form checks itself, it runs in this order:

```text
1. each field        is it there? is it the right type? is it short enough?
2. clean_<name>()    your check for one field. Must return the value
3. clean()           your check across fields
4. the model         full_clean(): lengths, choices, unique values
```

`clean_command` looks for a password or key. It lets `password=<password>` and `--password="$PW"` through, because those aren't secrets. `clean` compares two fields: a command that changes things needs a note. `add_error` puts the message next to the field it's about.

> [!NOTE]
> A check like `SECRET` catches accidents, not everything. It won't recognise a password that stands alone. That's still useful: people paste secrets into tools by mistake, and this stops the most common ones.

### Text that isn't escaped

Look at the help text: `&lt;host&gt;`, where you'd expect `<host>`. Django puts `help_text` in the page **as HTML**, without escaping, so that you can use links in it. If you write `<host>`, the browser takes it for an unknown element, and the word is missing from the page. It's safe as long as the help text only comes from your code. Error messages *are* escaped, which is why `<password>` works there.

## Step 2: an address for each command

The visitor doesn't type a slug, so the model has to make one. Add to `vault/models.py`:

```python
from django.utils.text import slugify
```

and to the class:

```python
def save(self, *args, **kwargs):
    if not self.slug:
        self.slug = self.free_slug()
    super().save(*args, **kwargs)

def free_slug(self):
    base = slugify(self.title) or "snippet"
    slug, number = base, 1
    while Snippet.objects.filter(slug=slug).exists():
        number += 1
        slug = f"{base}-{number}"
    return slug
```

(Indent both by four spaces: they're methods of `Snippet`.)

`slugify("Who is listening?")` gives `who-is-listening`. A title with only Chinese characters gives an empty string, which is why there's an `or "snippet"`. If the slug is taken, it gets a number. And because it's only made when there isn't one, a command keeps its address when you change the title. Bookmarks go on working.

> [!NOTE]
> Two people can save the same title in the same instant. Both see that the slug is free. The table's `unique` rule then refuses the second one, and that person gets an error page. Nothing is damaged. D9 shows how to deal with such races properly.

## Step 3: the views

```python
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from .forms import SnippetForm
from .models import Snippet


@require_safe
def snippet_list(request):
    return render(request, "vault/snippet_list.html", {"snippets": Snippet.objects.all()})


@require_safe
def snippet_detail(request, slug):
    snippet = get_object_or_404(Snippet, slug=slug)
    return render(request, "vault/snippet_detail.html", {"snippet": snippet})


@require_http_methods(["GET", "POST"])
def snippet_new(request):
    form = SnippetForm(request.POST or None)
    if form.is_valid():
        snippet = form.save()
        messages.success(request, f"Saved “{snippet.title}”.")
        return redirect(snippet)
    return render(request, "vault/snippet_form.html", {"form": form})


@require_http_methods(["GET", "POST"])
def snippet_edit(request, slug):
    snippet = get_object_or_404(Snippet, slug=slug)
    form = SnippetForm(request.POST or None, instance=snippet)
    if form.is_valid():
        form.save()
        messages.success(request, "Your changes are saved.")
        return redirect(snippet)
    return render(request, "vault/snippet_form.html", {"form": form, "snippet": snippet})


@require_http_methods(["GET", "POST"])
def snippet_delete(request, slug):
    snippet = get_object_or_404(Snippet, slug=slug)
    if request.method == "POST":
        snippet.delete()
        messages.success(request, f"Deleted “{snippet.title}”.")
        return redirect("vault:list")
    return render(request, "vault/snippet_delete.html", {"snippet": snippet})
```

`snippet_new` and `snippet_edit` both do two jobs, and this is the shape of nearly every form view in Django:

```text
GET                      an empty form (or one filled from the object)
POST, with mistakes      the same page again, with the input kept and messages added
POST, all good           save, then send the browser somewhere else
```

`SnippetForm(request.POST or None)` covers the first two. With `None`, the form isn't filled in, and `is_valid()` is `False`. With `instance=snippet`, the form shows that object and saves to it, instead of making a new one.

`require_safe` lets only GET and HEAD through. Other methods get 405.

> [!PITFALL]
> **Never change anything on a GET.** Browsers load links ahead of time, search engines follow every link they find, and chat programs open links to show a preview. A delete that works with a plain link will be set off by a machine sooner or later. Here, GET only shows the question. The POST deletes.

## Step 4: addresses and templates

`vault/urls.py`:

```python
urlpatterns = [
    path("", views.snippet_list, name="list"),
    path("new/", views.snippet_new, name="new"),
    path("snippets/<slug:slug>/", views.snippet_detail, name="detail"),
    path("snippets/<slug:slug>/edit/", views.snippet_edit, name="edit"),
    path("snippets/<slug:slug>/delete/", views.snippet_delete, name="delete"),
]
```

Why `new/` and not `snippets/new/`? Because somebody will save a command called "New". Its slug is `new`, and its page would be `/snippets/new/`: the same address as the form. Whichever stands first wins, and the other can't be reached any more. When an address has a part that people choose, keep your own words out of the same place.

`vault/templates/vault/snippet_form.html` serves both adding and changing:

```html
{% extends "vault/base.html" %}

{% block title %}{% if snippet %}Edit a command{% else %}New command{% endif %} | {{ block.super }}{% endblock %}

{% block content %}
  <h1>{% if snippet %}Edit a command{% else %}New command{% endif %}</h1>
  <form method="post">
    {% csrf_token %}
    {{ form.as_div }}
    <button>Save</button>
    <a href="{% if snippet %}{{ snippet.get_absolute_url }}{% else %}{% url 'vault:list' %}{% endif %}">Cancel</a>
  </form>
{% endblock %}
```

`vault/templates/vault/snippet_delete.html`:

```html
{% extends "vault/base.html" %}

{% block title %}Delete {{ snippet.title }} | {{ block.super }}{% endblock %}

{% block content %}
  <h1>Delete “{{ snippet.title }}”?</h1>
  <p>This can't be undone.</p>
  <form method="post">
    {% csrf_token %}
    <button class="danger">Delete it</button>
    <a href="{{ snippet.get_absolute_url }}">Keep it</a>
  </form>
{% endblock %}
```

`form.as_div` writes the fields with their labels, help and errors. The links between them (`for`, `aria-describedby`) are there too, so screen readers can use the form.

In `base.html`, add a link and a place for messages:

```html
<header>
  <a class="brand" href="{% url 'vault:list' %}">&gt;_ Command vault</a>
  <a href="{% url 'vault:new' %}">New command</a>
</header>
<main>
  {% for message in messages %}
    <p class="message" role="status">{{ message }}</p>
  {% endfor %}
```

And in `snippet_detail.html`, links to the two new pages:

```html
<p>
  <a href="{% url 'vault:edit' snippet.slug %}">Edit</a> ·
  <a href="{% url 'vault:delete' snippet.slug %}">Delete</a> ·
  <a href="{% url 'vault:list' %}">All commands</a>
</p>
```

Add these rules to `site.css`:

```css
header { display: flex; flex-wrap: wrap; gap: 1rem; align-items: baseline; }
.message { border: 1px solid var(--cyan); border-radius: .5rem; padding: .5rem 1rem; }
form > div { margin-bottom: 1rem; }
label { display: block; font-weight: 600; }
input:not([type=checkbox]), select, textarea {
  width: 100%;
  padding: .5rem;
  background: var(--panel);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: .25rem;
  font: inherit;
}
textarea { font-family: ui-monospace, monospace; }
.helptext { font-size: .9rem; opacity: .85; }
.errorlist { color: var(--amber); margin: .25rem 0; padding-left: 1.25rem; }
button { padding: .5rem 1.25rem; background: var(--cyan); color: #04121a; border: 0; border-radius: .25rem; font: inherit; font-weight: 700; }
button.danger { background: var(--amber); }
:focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; }
```

Try it. Add a command, make some mistakes on purpose, and look at what you get.

## Step 5: the forged request

What is `{% csrf_token %}` for? Send the form without it and see:

```text
$ curl -s -o /dev/null -w '%{http_code}\n' -d 'title=Hi&shell=bash&command=ls' http://127.0.0.1:8000/new/
403
```

403, forbidden. Now picture the attack that this stops. You're signed in to your vault. In another tab you open a page that somebody made for you:

```html
<form action="https://vault.example/snippets/listening-ports/delete/" method="post"></form>
<script>document.forms[0].submit()</script>
```

Your browser sends that form **to your vault**, and it could send your sign-in cookie along. To the server it looks as if you pressed the button. That's **cross-site request forgery**, CSRF.

Browsers now hold back some cookies on such requests (`SameSite=Lax`, which Django sets for its sign-in cookie). That helps, but it depends on the browser and has gaps, so it's the second lock and not the first.

The token is a random value that Django puts in a cookie and in the form. The server wants both, and they have to match. The other site can make your browser *send* a request, but it can't *read* your pages, so it can't know the token.

With the cookie and the token, the same request goes through:

```text
$ curl -s -c jar http://127.0.0.1:8000/new/ -o form.html
$ token=$(grep -o 'csrfmiddlewaretoken" value="[^"]*' form.html | cut -d'"' -f3); curl -s -b jar -c jar -o /dev/null -w '%{http_code} %{redirect_url}\n' -d "csrfmiddlewaretoken=$token" -d 'title=Listening ports&shell=bash&command=ss -tuln' http://127.0.0.1:8000/new/
302 http://127.0.0.1:8000/snippets/listening-ports-2/
```

> [!PITFALL]
> When you get "CSRF verification failed" on your own page, the token is missing from the form. Add it. Don't switch the check off with `csrf_exempt`, which many answers on the web suggest.

## How it works: redirect after POST

The answer to a successful POST was `302` with a new address, not a page. The browser then asks for that page with a GET.

Without the redirect, the result page *is* the answer to the POST. Reload it, and the browser sends the form again: two commands, two orders, two payments. With it, a reload only loads the page.

That leaves a question: how does the next page know that something was saved? `messages.success` keeps a text until the next page shows it, once. That's the loop in `base.html`.

## Practice

**1.** Someone sends `updated=2001-01-01` along with the form. What happens? And with `slug=evil`?

:::answer
Nothing at all, both times. The form only reads the fields in `Meta.fields`. That's what naming them is good for.
:::

**2.** Two spaces before a command, and an empty line after it: are they saved?

:::answer
No. Text fields in forms take off the spaces and line breaks at both ends. For a command whose first spaces matter, set `strip=False` on the field.
:::

**3.** Warn, without refusing, when a command starts with `sudo` and "changes things" isn't ticked.

:::hint
The form should be valid. The view can look at `form.cleaned_data` after saving and add a `messages.warning`.
:::

:::solution
In `snippet_new` and `snippet_edit`, after `form.save()`:

```python
def warn_about_sudo(request, snippet):
    if snippet.command.startswith("sudo ") and not snippet.risky:
        messages.warning(request, "This runs as root. Does it change anything? Then tick the box.")
```

`sudo ss` only reads, so refusing it would be wrong. A form error is for input that can't be right. A warning is for input that might not be.
:::

> [!PROJECT]
> **Duplicate a command.** Many commands are small variations of each other. Add a **Duplicate** link on the command's page. It opens the form for a new command, filled in with the values of the old one. Nothing is saved before the visitor presses Save, and the old command never changes.

:::hint
A form takes `initial={…}` for the values it starts with. Unlike `instance`, that doesn't connect it to an object. `model_to_dict` from `django.forms.models` gives you the dictionary.
:::

:::solution Project solution
In `views.py`, with `from django.forms.models import model_to_dict` at the top:

```python
@require_http_methods(["GET", "POST"])
def snippet_duplicate(request, slug):
    old = get_object_or_404(Snippet, slug=slug)
    start = model_to_dict(old, fields=SnippetForm.Meta.fields)
    form = SnippetForm(request.POST or None, initial=start)
    if form.is_valid():
        snippet = form.save()
        messages.success(request, f"Saved “{snippet.title}”.")
        return redirect(snippet)
    return render(request, "vault/snippet_form.html", {"form": form})
```

In `urls.py`:

```python
path("snippets/<slug:slug>/duplicate/", views.snippet_duplicate, name="duplicate"),
```

And a link to it in `snippet_detail.html`. With `instance=snippet`, saving would have changed the old command. With `initial`, the form has no object yet, so `save()` makes a new one, with its own slug.
:::

## Quick reference

| Task | How |
|---|---|
| Form from a model | `class SnippetForm(forms.ModelForm)` with `Meta.model` and `Meta.fields` |
| Form without a model | `class SearchForm(forms.Form)` |
| Check one field | `def clean_command(self): … return value` |
| Check several | `def clean(self): … self.add_error("notes", "…")` |
| Fill from an object | `SnippetForm(instance=snippet)` |
| Fill with values | `SnippetForm(initial={"shell": "git"})` |
| Object, not yet saved | `form.save(commit=False)` |
| Redirect | `redirect(snippet)` or `redirect("vault:list")` |
| One-time message | `messages.success(request, "Saved.")` |
| Only these methods | `@require_http_methods(["GET", "POST"])`, `@require_POST`, `@require_safe` |

## Self-check

**Q1.** The browser already checks `required` and `maxlength`. Why check again on the server?

:::answer
Because nobody has to use a browser. The `curl` command above sent whatever it liked. Checks in the browser are a kindness to the visitor, and checks on the server are the rule.
:::

**Q2.** Why does the delete page have a form, and not just a link that says "Yes, delete it"?

:::answer
A link is a GET. Machines follow links, and another site can put your link in an image. A form sends a POST with a token, which only happens when a person presses the button on your own page.
:::

**Q3.** `clean_title` lowers the case of the title. Now every saved title is `None`. What's wrong?

:::answer
The method doesn't return anything. What `clean_<name>` returns becomes the new value of the field, and a function without `return` gives `None`.
:::

> [!CHECK]
> You're done with D4 when a command with `password=hunter2` in it is refused, a reload after saving doesn't save twice, and the `curl` without a token gets 403. Next: [D5, finding things](/tracks/django/d05-search-and-tags).
