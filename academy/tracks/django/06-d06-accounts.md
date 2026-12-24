---
title: "D6: Accounts and whose data it is"
group: "Part 1: A command vault"
summary: "Sign-up, sign-in and private commands, and the check that stops one user from opening another's page by changing the address."
decks: [python, web-dev]
---
## What you'll build

Everyone gets a vault of their own. A command is private until its owner makes it public. Visitors without an account can read public commands, and only the owner can change one. Then you try to get at somebody else's commands in every way you can think of.

## What you'll learn

- Sign-in, sign-out, sign-up and "I forgot my password"
- How the server knows who you are: sessions
- Closed by default: every page asks for a sign-in unless you say otherwise
- Adding a required column to a table that already has rows
- One place that decides who may see what
- Broken access control, and the ways data leaks out beside the door

## Step 1: who are you?

Django brings pages for signing in and out. In `config/urls.py`:

```python
The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("vault.urls")),
]
```

`django.contrib.auth.urls` has `login`, `logout`, a page to change your password, and four pages for a forgotten one.

At the end of `config/settings.py`:

```python
# Accounts

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "vault:list"
LOGOUT_REDIRECT_URL = "vault:list"
```

And one line in `MIDDLEWARE`, right after `AuthenticationMiddleware`:

```python
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
```

This one is important. From now on **every page** wants a sign-in, unless its view says that it doesn't. Without it, you'd have to remember to lock each new page. With it, the worst that can happen is that you forget to open one, and then somebody tells you.

### Two templates

Django looks for `registration/login.html`. Make `vault/templates/registration/login.html`:

```html
{% extends "vault/base.html" %}

{% block title %}Sign in | {{ block.super }}{% endblock %}

{% block content %}
  <h1>Sign in</h1>
  <form method="post">
    {% csrf_token %}
    {{ form.as_div }}
    <input type="hidden" name="next" value="{{ next }}">
    <button>Sign in</button>
  </form>
  <p>No account yet? <a href="{% url 'vault:signup' %}">Make one</a>.</p>
{% endblock %}
```

`next` is the page that somebody wanted when they were sent to sign in. Django checks it and never sends anyone to another site.

There's no ready-made page for making an account, because every site does it differently. There is a form, though, which checks that the two passwords are the same and that the password isn't too simple. In `vault/views.py`:

```python
from django.contrib.auth import login
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.forms import UserCreationForm


@login_not_required
@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("vault:list")
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        messages.success(request, "Welcome. This vault is yours now.")
        return redirect("vault:list")
    return render(request, "registration/signup.html", {"form": form})
```

`vault/templates/registration/signup.html`:

```html
{% extends "vault/base.html" %}

{% block title %}Make an account | {{ block.super }}{% endblock %}

{% block content %}
  <h1>Make an account</h1>
  <form method="post">
    {% csrf_token %}
    {{ form.as_div }}
    <button>Make it</button>
  </form>
{% endblock %}
```

Add `path("signup/", views.signup, name="signup")` to `vault/urls.py`. In `base.html`, the top of the page now depends on who's there:

```html
<header>
  <a class="brand" href="{% url 'vault:list' %}">&gt;_ Command vault</a>
  {% if user.is_authenticated %}
    <a href="{% url 'vault:new' %}">New command</a>
    <form class="signout" method="post" action="{% url 'logout' %}">
      {% csrf_token %}
      <button>Sign out {{ user.get_username }}</button>
    </form>
  {% else %}
    <a href="{% url 'login' %}">Sign in</a>
    <a href="{% url 'vault:signup' %}">Make an account</a>
  {% endif %}
</header>
```

`user` is there in every template. Signing out is a form with a POST, for the same reason as deleting: a link on another site must not be able to do it.

> [!NOTE]
> **A forgotten password** works already: `/accounts/password_reset/` asks for an email address and sends a link that works once. In a new project, mail is only printed in the terminal, so you'll see the link there. The pages look like the admin until you write your own `registration/password_reset_form.html` and its friends. D12 sends real mail.

## How it works: sessions

HTTP forgets. Each request comes alone, and nothing in it says that you signed in a minute ago. So at sign-in, Django makes a **session**: a row in the database with your user's id. Your browser gets a cookie with the random key of that row. It sends the cookie along with each request, and `AuthenticationMiddleware` turns it into `request.user`.

```text
$ curl -s -c jar -o page.html http://127.0.0.1:8000/accounts/login/
$ token=$(grep -o 'csrfmiddlewaretoken" value="[^"]*' page.html | cut -d'"' -f3); curl -si -b jar -d "csrfmiddlewaretoken=$token&username=ada&password=correct-horse-battery" http://127.0.0.1:8000/accounts/login/ | grep -E '^HTTP|^Location|sessionid' | sed 's/=[a-z0-9]\{28\}/=…/'
HTTP/1.1 302 Found
Location: /
Set-Cookie: sessionid=…86ee; expires=Thu, 07 Jan 2027 09:27:07 GMT; HttpOnly; Max-Age=1209600; Path=/; SameSite=Lax
```

- `HttpOnly` means that JavaScript can't read the cookie, so a script that slips into your page can't steal it.
- `SameSite=Lax` means that other sites' forms don't carry it.
- `Secure`, for "only over HTTPS", is missing. It has to be, on your own machine without HTTPS. D13 turns it on.

Whoever has that key **is** you, until it runs out. That's why a site needs HTTPS on every page, and not only on the one with the password.

## Step 2: an owner for every command

In `vault/models.py`, with `from django.conf import settings` at the top, add to `Snippet`:

```python
owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="snippets")
public = models.BooleanField("everyone may see it", default=False)
```

This is a **foreign key**: each command points to one user. `on_delete=CASCADE` means that when a user is deleted, their commands go too. (`PROTECT` would refuse to delete a user who has any.) `public` starts as `False`. If somebody forgets to think about it, nothing leaks.

Point to `settings.AUTH_USER_MODEL`, and not to `User` directly. In D8 you'll have a user model of your own, and this line won't have to change.

### There are rows already

Run `makemigrations`, and Django has a question. The column must not be empty, and there are commands in the table. Whose are they? You could type in a number, but then the migration would only be right on your machine.

Do it in three steps: add a column that may be empty, fill it, and then forbid empty. Choose `2` to quit the question, and write `vault/migrations/0003_owner.py` by hand:

```python
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def give_to_first_superuser(apps, schema_editor):
    Snippet = apps.get_model("vault", "Snippet")
    if not Snippet.objects.exists():
        return
    User = apps.get_model("auth", "User")
    owner = User.objects.filter(is_superuser=True).order_by("id").first()
    if owner is None:
        raise RuntimeError("The commands need an owner. Run createsuperuser first, then migrate again.")
    Snippet.objects.update(owner=owner)


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("vault", "0002_tags_and_indexes"),
    ]

    operations = [
        migrations.AddField(
            model_name="snippet",
            name="public",
            field=models.BooleanField(default=False, verbose_name="everyone may see it"),
        ),
        migrations.AddField(
            model_name="snippet",
            name="owner",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="snippets",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(give_to_first_superuser, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="snippet",
            name="owner",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="snippets",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
```

- `apps.get_model` gives the model **as it was at this point** in the history. Never import your real model in a migration. It will have changed by the time somebody runs this.
- With commands but no superuser, it stops and says what to do. On an empty database, such as a new colleague's, it does nothing.
- The last argument of `RunPython` is what to do on the way back. `noop` is "nothing", and without it the migration can't be undone.

Then check that what you wrote and what the model says are the same:

```text
$ uv run manage.py makemigrations --check --dry-run
No changes detected
```

## Step 3: one place that decides

Who may see what is a rule of the data. Write it once, in the QuerySet:

```python
class SnippetQuerySet(models.QuerySet):
    def visible_to(self, user):
        if not user.is_authenticated:
            return self.filter(public=True)
        return self.filter(Q(public=True) | Q(owner=user))

    def editable_by(self, user):
        return self.filter(owner=user) if user.is_authenticated else self.none()

    # ... search stays as it was ...
```

Now the views. The pattern is the same each time: don't look among all commands, look among **those this person may have**.

```python
@login_not_required
@require_safe
def snippet_detail(request, slug):
    snippet = get_object_or_404(Snippet.objects.visible_to(request.user), slug=slug)
    return render(request, "vault/snippet_detail.html", {"snippet": snippet})


@require_http_methods(["GET", "POST"])
def snippet_new(request):
    form = SnippetForm(request.POST or None, instance=Snippet(owner=request.user))
    if form.is_valid():
        snippet = form.save()
        messages.success(request, f"Saved “{snippet.title}”.")
        return redirect(snippet)
    return render(request, "vault/snippet_form.html", {"form": form})


@require_http_methods(["GET", "POST"])
def snippet_edit(request, slug):
    snippet = get_object_or_404(Snippet.objects.editable_by(request.user), slug=slug)
    form = SnippetForm(request.POST or None, instance=snippet)
    if form.is_valid():
        form.save()
        messages.success(request, "Your changes are saved.")
        return redirect(snippet)
    return render(request, "vault/snippet_form.html", {"form": form, "snippet": snippet})
```

`snippet_delete` gets `editable_by(request.user)` too. In the list, `visible_to` comes first and the search second:

```python
@login_not_required
@require_safe
def snippet_list(request):
    snippets = Snippet.objects.visible_to(request.user)
    form = SearchForm(request.GET, snippets=snippets)
    if form.is_valid():
        wanted = form.cleaned_data
        snippets = snippets.search(wanted["q"])
        if wanted["shell"]:
            snippets = snippets.filter(shell=wanted["shell"])
        if wanted["tag"]:
            snippets = snippets.filter(tags=wanted["tag"])
    else:
        snippets = snippets.none()
    snippets = snippets.select_related("owner").prefetch_related("tags")
    page = Paginator(snippets, PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "vault/snippet_list.html", {"form": form, "page": page})
```

- `@login_not_required` opens the list, the detail page and the sign-up. All others stay closed.
- A new command gets its owner from the server, with `instance=Snippet(owner=request.user)`. The form has no field for it, so nobody can plant a command in another person's vault.
- Add `"public"` to `Meta.fields` of the form.

In the detail template, the links only show for the owner:

```html
{% if snippet.owner == user %}
  <a href="{% url 'vault:edit' snippet.slug %}">Edit</a> ·
  <a href="{% url 'vault:delete' snippet.slug %}">Delete</a> ·
{% endif %}
```

That's friendly, and it protects nothing. The `editable_by` in the view does.

Two commands need an owner now as well: `load_starters` and `make_fakes`. They're in the box after the project.

## Step 4: break in

You're Eve. You have an account, and you know that Ada has a command at `/snippets/restart-the-shop/`, because she mentioned it.

```python
>>> from django.contrib.auth.models import User
>>> from django.test import Client
>>> settings.ALLOWED_HOSTS = ["testserver"]
>>> eve = Client()
>>> eve.login(username="eve", password="nothing-to-see-here")
True
>>> eve.get("/snippets/restart-the-shop/").status_code
404
>>> eve.get("/snippets/listening-sockets/").status_code
200
>>> eve.get("/snippets/listening-sockets/edit/").status_code
404
>>> eve.post("/snippets/listening-sockets/delete/").status_code
404
```

The private command isn't found. The public one can be read, but not changed or deleted.

Without `editable_by`, the last two would work. The page would show Eve no Delete button, and she'd need none. Changing a number or a name in an address to get at somebody else's data is called **IDOR**, for "insecure direct object reference". It belongs to **broken access control**, the first entry in the [OWASP Top 10](https://top10.owasp.org/2025/).

### 404 or 403?

403 says "you may not". That's also an answer: it tells Eve that the command exists. For private things, 404 is better. It says the same as for an address that never existed.

### The leaks beside the door

A page can be locked and still talk. Go through everything that's *made from* the private data:

- **The menu of tags.** With `Tag.objects.all()`, Eve reads `shop-secrets` in the search form. That's why `SearchForm` now takes the commands this visitor may see:

```python
class SearchForm(forms.Form):
    q = forms.CharField(label="Search", max_length=100, required=False)
    shell = forms.ChoiceField(choices=[("", "Any shell"), *Snippet.Shell.choices], required=False)
    tag = forms.ModelChoiceField(Tag.objects.none(), to_field_name="name", required=False, empty_label="Any tag")

    def __init__(self, *args, snippets, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tag"].queryset = Tag.objects.filter(snippets__in=snippets).distinct()
```

- **The numbers.** "4 commands" must count only what she may see. It does here, because the paginator counts the same question.
- **The search.** It must look through visible commands only. If not, she can try words and see whether something is found.
- **The slug.** Let Eve save a command called "Restart the shop". Hers becomes `restart-the-shop-2`, and now she knows that somebody has the first. Practice 2 closes that.

## Step 5: the N+1 is back

The list shows each command's owner. An owner is one object, so `select_related("owner")` gets it in the same question. Forget it, and here's what happens:

```python
>>> from django.db import connection
>>> from django.test.utils import CaptureQueriesContext
>>> def show(snippets):
...     with CaptureQueriesContext(connection) as asked:
...         names = [snippet.owner.username for snippet in snippets[:24]]
...     return len(asked)
...
>>> show(Snippet.objects.all())
25
>>> show(Snippet.objects.select_related("owner"))
1
>>> show(Snippet.objects.fetch_mode(models.FETCH_PEERS))
2
```

The last line is new in Django 6.1. With the **fetch mode** `FETCH_PEERS`, the first command that needs its owner gets the owners for all its neighbours too. So there are two questions, and nobody had to foresee what the template would use. `select_related` is still the best when you know. `FETCH_RAISE` is the strict one: it stops with an error, which is useful in a test.

Fetch modes work for links to one object. For many-to-many, such as tags, you still need `prefetch_related`.

## Practice

**1.** A user asks you to close their account. What happens to their public commands when you delete the user? Name two other ways to do it.

:::answer
With `CASCADE` they're deleted as well, also the ones that others use. You could set `is_active = False`: the person can't sign in any more, and everything stays. Or make `owner` allow empty values and use `on_delete=models.SET_NULL`, so that public commands live on without a name. Which one is right is a question for people and sometimes for the law, not for the code.
:::

**2.** Close the slug leak: two people can both have `restart-the-shop`, without noticing each other.

:::hint
There are two ways. Put the owner's name in the address, and make owner and slug unique together. Or add a few random characters to the slug.
:::

:::solution
The second is the smaller change:

```python
from django.utils.crypto import get_random_string

    def free_slug(self):
        base = slugify(self.title) or "snippet"
        return f"{base}-{get_random_string(6, 'abcdefghjkmnpqrstuvwxyz23456789')}"
```

No question to the database is needed. A clash is very unlikely, and `unique=True` would still catch it. The random part gives nothing away, and with letters like `l` and `1` left out it's easy to read aloud. Existing commands keep their address.
:::

**3.** After ten wrong passwords, nothing stops Eve from trying an eleventh. What does Django do about that?

:::answer
Nothing. Hashing makes each try slow, and that's all. You have to add a limit yourself, and D13 does. Until then, the rules for passwords in `AUTH_PASSWORD_VALIDATORS` are your protection. Raise `MinimumLengthValidator` to 12 with `"OPTIONS": {"min_length": 12}`.
:::

> [!PROJECT]
> **A link to share.** The owner can make a secret link for a private command. Whoever has the link can read it, without an account. The owner can take it back at any time, and then the old link gives 404. The link must be impossible to guess, and the page must not show edit buttons.

:::hint
A new field for a random token, empty when there's no link. `secrets.token_urlsafe(32)` makes a good one. Look the command up **by the token**, and make sure that an empty token never matches.
:::

:::solution Project solution
In the model:

```python
    share_token = models.CharField(max_length=64, null=True, blank=True, unique=True, editable=False)
```

`null=True` lets many commands have no token, because `unique` ignores empty (null) values. An empty *text* would clash. Make the migration as usual.

In `views.py`, with `import secrets` and `from django.views.decorators.http import require_POST`:

```python
@require_POST
def snippet_share(request, slug):
    snippet = get_object_or_404(Snippet.objects.editable_by(request.user), slug=slug)
    snippet.share_token = None if "stop" in request.POST else secrets.token_urlsafe(32)
    snippet.save(update_fields=["share_token"])
    messages.success(request, "The link is ready." if snippet.share_token else "The old link doesn't work any more.")
    return redirect(snippet)


@login_not_required
@require_safe
def snippet_shared(request, token):
    snippet = get_object_or_404(Snippet, share_token=token)
    response = render(request, "vault/snippet_shared.html", {"snippet": snippet})
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex"
    return response
```

In `urls.py`:

```python
    path("snippets/<slug:slug>/share/", views.snippet_share, name="share"),
    path("shared/<str:token>/", views.snippet_shared, name="shared"),
```

In the owner's part of `snippet_detail.html`:

```html
<form method="post" action="{% url 'vault:share' snippet.slug %}">
  {% csrf_token %}
  {% if snippet.share_token %}
    <p>Anyone with this link can read it: {{ request.scheme }}://{{ request.get_host }}{% url 'vault:shared' snippet.share_token %}</p>
    <button name="stop" value="1">Take the link back</button>
  {% endif %}
  <button>Make a new link</button>
</form>
```

`snippet_shared.html` shows the title, the command and the notes, and no links to edit. The token is a password in an address, so treat it like one: `no-referrer` keeps the browser from telling other sites the address when somebody clicks a link on the page, and `noindex` keeps it out of search engines. 32 random bytes can't be guessed.
:::

:::details The two commands with an owner
`vault/management/commands/load_starters.py`:

```python
import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from vault.models import Snippet

STARTERS = Path(__file__).resolve().parents[2] / "starters.json"


class Command(BaseCommand):
    help = "Fill the vault from a JSON file. Safe to run twice."

    def add_arguments(self, parser):
        parser.add_argument("--owner", required=True, help="the user name these commands will belong to")
        parser.add_argument("file", nargs="?", type=Path, default=STARTERS)

    def handle(self, *args, **options):
        try:
            rows = json.loads(options["file"].read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise CommandError(f"can't read {options['file']}: {error}") from error

        try:
            owner = get_user_model().objects.get(username=options["owner"])
        except get_user_model().DoesNotExist as error:
            raise CommandError(f"there's no user called {options['owner']!r}") from error

        added = 0
        with transaction.atomic():
            for row in rows:
                slug = row.pop("slug")
                try:
                    _, created = Snippet.objects.update_or_create(
                        slug=slug, owner=owner, defaults={"public": True, **row}
                    )
                except IntegrityError as error:
                    raise CommandError(f"{slug} already belongs to somebody else; nothing was loaded") from error
                added += created
        self.stdout.write(self.style.SUCCESS(f"{added} added, {len(rows) - added} updated"))
```

If you wrote `export_snippets` in D2, add `"public"` to its list of fields. Without it, a private command that you export and load again would come back **public**. That's the kind of leak nobody sees, because each of the two commands is right on its own.

In `make_fakes.py`, add `from django.contrib.auth import get_user_model`, make some users before the commands, and give each command an owner:

```python
users = get_user_model().objects
owners = [users.get_or_create(username=f"fake{number}")[0] for number in range(20)]
```

```python
                Snippet(
                    owner=pick.choice(owners),
                    public=pick.random() < 0.5,
                    # ... the rest as before
```

In the admin, add `"owner", "public"` to the first group of `fieldsets` and to `list_display`, and set `autocomplete_fields = ["owner"]`. The menu then searches for users, instead of loading them all.
:::

## Quick reference

| Task | How |
|---|---|
| Everything needs a sign-in | `LoginRequiredMiddleware`, and `@login_not_required` to open a view |
| Who is it? | `request.user`, `user.is_authenticated` |
| Sign in from code | `login(request, user)` |
| Only my rows | `get_object_or_404(Snippet.objects.editable_by(request.user), slug=slug)` |
| Set the owner | `SnippetForm(request.POST or None, instance=Snippet(owner=request.user))` |
| Required column, existing rows | add as `null=True`, fill with `RunPython`, then `AlterField` |
| Did I forget a migration? | `makemigrations --check` |
| Sign everybody out | delete the rows in `Session`, or change `SECRET_KEY` |

## Self-check

**Q1.** The edit page is protected by `LoginRequiredMiddleware`. Why isn't that enough?

:::answer
It only checks that somebody is signed in. Eve is. Whether *this* command is *hers* is another question, and only `editable_by` asks it. The two have names: **authentication** is who you are, and **authorisation** is what you may do.
:::

**Q2.** Why does the server set the owner, when a hidden field in the form would be easier?

:::answer
A hidden field is only hidden from people who don't look. Anyone can change its value before sending. Take from the visitor only what the visitor may decide.
:::

**Q3.** A page answers 404 for private commands, but the search box says "1 command found" for a word in one. What has Eve learned?

:::answer
That a private command with this word exists. By trying words, or beginnings of words, she can find out what's in it. Every number, list and menu has to start from the rows that she may see.
:::

> [!CHECK]
> You're done with D6 when Eve gets 404 for Ada's private command and for the edit page of her public one, and Ada's tags aren't in Eve's menu. Next: [D7, tests](/tracks/django/d07-tests), so that it stays that way.
