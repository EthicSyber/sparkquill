---
title: "D3: The admin, an editor for free"
group: "Part 1: A command vault"
summary: "Switch on Django's built-in admin site, shape it into a good editing tool with search, filters and bulk actions, and give a colleague only the rights they need."
decks: [python, web-dev]
---
## What you'll build

An editor for the vault, with search, filters, a history of changes and a button that marks many commands at once. It takes about thirty lines. At the end, a colleague gets an account that can read and add commands but can't delete any.

## What you'll learn

- Making an admin account and registering a model
- Columns, filters, search and field groups
- Your own columns and your own bulk actions
- Users, groups and permissions
- What the admin is good for, and where it stops

## Step 1: an account

The admin is already in your project: `django.contrib.admin` is in `INSTALLED_APPS`, and `config/urls.py` has a line for `/admin/`. It only needs somebody who may come in:

```bash
uv run manage.py createsuperuser
```

It asks for a name, an email address (you may leave it empty) and a password. The password doesn't show while you type. If Django thinks it's too easy to guess, it says why.

Go to `http://127.0.0.1:8000/admin/` and sign in. You see **Users** and **Groups**, but not your commands.

> [!NOTE]
> Django never stores the password. It stores a **hash**, which can be checked and can't be turned back. Have a look:

```python
>>> from django.contrib.auth.models import User
>>> User.objects.get(username="ada").password[:44] + "..."
'pbkdf2_sha256$1500000$7gEHKw28kbAhSCJg7ucJvh...'
```

The name of the method, then the number of rounds (1,500,000), then a random salt, then the hash. All those rounds make each guess slow, for someone who has stolen your database and tries passwords.

## Step 2: register the model

The shortest version, in `vault/admin.py`, is this:

```python
from django.contrib import admin

from .models import Snippet

admin.site.register(Snippet)
```

Save and reload. There's now a list of commands, a form to add one, a form to change one, and a delete button that asks first. Django made all that by reading your model: a checkbox for the `BooleanField`, a menu for the choices, a large box for the `TextField`.

Click **History** on a command after you've changed it. The admin writes down who changed what, and when.

## Step 3: make it pleasant

The list only shows titles. Replace the whole file:

```python
from django.contrib import admin, messages

from .models import Snippet


@admin.register(Snippet)
class SnippetAdmin(admin.ModelAdmin):
    list_display = ["title", "shell", "risky", "command_start", "updated"]
    list_filter = ["shell", "risky"]
    search_fields = ["title", "command", "notes"]
    prepopulated_fields = {"slug": ["title"]}
    readonly_fields = ["created", "updated"]
    list_per_page = 50
    actions = ["mark_risky"]
    fieldsets = [
        (None, {"fields": ["title", "slug", "shell", "command", "risky"]}),
        ("More", {"fields": ["notes", "created", "updated"]}),
    ]

    @admin.display(description="command")
    def command_start(self, snippet):
        first = snippet.command.partition("\n")[0]
        return first if len(first) <= 50 else first[:49] + "…"

    @admin.action(description="Mark as changing things", permissions=["change"])
    def mark_risky(self, request, queryset):
        changed = queryset.update(risky=True)
        self.message_user(request, f"{changed} marked as changing things.", messages.SUCCESS)
```

What each part does:

| Setting | Effect |
|---|---|
| `list_display` | the columns: fields, or methods of this class |
| `list_filter` | the filters beside the list |
| `search_fields` | which fields the search box looks in |
| `prepopulated_fields` | fills in the slug while you type the title |
| `readonly_fields` | shown, but not editable. The two dates must be here, or `fieldsets` can't show them |
| `list_per_page` | how many rows on one page |
| `fieldsets` | groups of fields in the form |
| `actions` | things to do with all ticked rows |

### A column of your own

`command_start` is an ordinary method. The admin calls it for each row, and `@admin.display` gives the column its heading. It returns text, and the admin escapes it, just as templates do.

### An action of your own

Tick some rows, choose **Mark as changing things** and press **Run**. The method gets a QuerySet with the ticked rows, and `update` changes them all with one question to the database.

> [!PITFALL]
> `queryset.update()` goes round `save()`, so it doesn't write anything in **History**, and `updated` keeps its old time. That's fine for a switch like this one. When you need the record, loop over the rows, call `save()`, and use `self.log_change(request, snippet, "marked as risky")`.

`permissions=["change"]` matters. Without it, the action is offered to people who may only *look* at commands. That's a real hole that is often found in admin sites.

## Step 4: a colleague

Your account is a **superuser**: every question "may this person …?" is answered with yes. Nobody else should have that. Give people what they need:

1. In the admin, go to **Groups** and add one called `Editors`. Give it these permissions: *Can view snippet*, *Can add snippet* and *Can change snippet*. Leave out *Can delete snippet*.
2. Go to **Users**, add `grace`, and save. On the next page, tick **Staff status** and put her in the group `Editors`.

Without **staff status** nobody gets into the admin, whatever their other rights are. Staff status alone opens an empty admin.

The same in the shell, which also shows how your code can ask:

```python
>>> from django.contrib.auth.models import Group, Permission
>>> editors = Group.objects.create(name="Editors")
>>> editors.permissions.set(Permission.objects.filter(codename__in=["view_snippet", "add_snippet", "change_snippet"]))
>>> grace = User.objects.create_user("grace", password="paper-lantern-42", is_staff=True)
>>> grace.groups.add(editors)
>>> grace.has_perm("vault.change_snippet"), grace.has_perm("vault.delete_snippet")
(True, False)
>>> User.objects.get(username="ada").has_perm("vault.delete_snippet")
True
```

Django makes four permissions for every model: view, add, change and delete. Sign in as Grace in a private window. The delete button is gone. So is the delete action.

A missing button proves nothing, though. What if she types the address?

```python
>>> from django.test import Client
>>> settings.ALLOWED_HOSTS = ["testserver"]
>>> window = Client()
>>> window.login(username="grace", password="paper-lantern-42")
True
>>> window.get("/admin/vault/snippet/").status_code
200
>>> window.get("/admin/vault/snippet/1/delete/").status_code
403
>>> window.post("/admin/vault/snippet/1/delete/", {"post": "yes"}).status_code
403
```

`Client` is a browser without a window, made for tests. You'll use it a lot in D7. Grace may see the list (200). Asking for the delete page, or sending its form, gives 403: forbidden. **Always check the request, not the button.**

> [!PITFALL]
> People who may change a *user* can also make themselves a superuser, by ticking the box. Don't hand out *Can change user* as if it were a small thing.

## How it works: what the admin is for

The admin is a tool for people **you trust**, who know what the tables mean: you, your colleagues, an editor. It's excellent for that, and it saves weeks of work.

It isn't the site your users see. It shows the data the way it's stored, and it has no idea of "my own commands". When you find yourself bending it into a customer page, write a normal page. That's D4.

A few things to do before a site goes on the internet, all of them small:

- Everyone who gets in has their own account. Nobody shares one.
- The superuser is for repairs. For daily work, use an account in a group.
- Keep the admin where only your team can reach it, such as behind a VPN, or require a second step at sign-in. D13 adds a limit on password guesses.

## Practice

**1.** Search the admin for `sudo ss`. It finds "Who is listening on which port". Then search for `ss sudo`. Is it still found? And `"ss sudo"`, with the quotes?

:::answer
Yes, and then no. The admin splits the text into words, and every word must be somewhere in the search fields. Quotes keep the words together, in that order.
:::

**2.** Let editors change the shell and the "changes things" switch right in the list, without opening each command.

:::solution
```python
list_editable = ["shell", "risky"]
```

There's a Save button under the list now. The first column can't be in `list_editable`, because it's the link to the form.
:::

**3.** Add a link on the command's admin page that opens the command on the site.

:::answer
It's there already: **View on site**, at the top right. The admin shows it for every model that has `get_absolute_url`.
:::

> [!PROJECT]
> **An action that exports.** Add an action that downloads the ticked commands as a JSON file in the format that `load_starters` reads. Someone who may only view commands should be able to use it.

:::hint
An action may return a response, and then the browser gets that in place of the list. `JsonResponse(rows, safe=False)` allows a list. The header `Content-Disposition: attachment; filename="…"` makes it a download.
:::

:::solution Project solution
```python
from django.http import JsonResponse

    actions = ["mark_risky", "export"]

    @admin.action(description="Export as JSON", permissions=["view"])
    def export(self, request, queryset):
        fields = ["slug", "title", "shell", "command", "notes", "risky"]
        rows = list(queryset.order_by("slug").values(*fields))
        return JsonResponse(
            rows,
            safe=False,
            json_dumps_params={"indent": 2, "ensure_ascii": False},
            headers={"Content-Disposition": 'attachment; filename="snippets.json"'},
        )
```

Tick two commands, export them, and load the file with `uv run manage.py load_starters ~/Downloads/snippets.json`. It should say "0 added, 2 updated".
:::

## Quick reference

| Task | How |
|---|---|
| First account | `manage.py createsuperuser` |
| Forgotten password | `manage.py changepassword ada` |
| Register a model | `@admin.register(Snippet)` on a `ModelAdmin` class |
| Heading of a column | `@admin.display(description="…", ordering="field")` |
| Action with a rights check | `@admin.action(description="…", permissions=["change"])` |
| May this user …? | `user.has_perm("vault.change_snippet")` |
| Hide "add" for everyone | `def has_add_permission(self, request): return False` |
| Title of the admin site | `admin.site.site_header = "Command vault"` |

## Self-check

**Q1.** Grace has the permission to change commands, but the admin won't let her sign in. What's missing?

:::answer
Staff status. It decides who may enter the admin at all. Permissions decide what they can do once they're in.
:::

**Q2.** Why does the action need `permissions=["change"]`, when Grace's buttons already follow her rights?

:::answer
The admin checks its own pages, but it can't know what your method does. Without the setting, the action is offered to everyone who can see the list, including people who may only read.
:::

**Q3.** A customer wants to edit their own profile. Is the admin a quick way to do that?

:::answer
No. The admin's rights are for a whole kind of object: whoever may change one profile there may change them all. Build a page that only ever loads the profile of the person who's signed in.
:::

> [!CHECK]
> You're done with D3 when Grace can add a command, can't delete one, and gets 403 when she tries the address by hand. Next: [D4, forms](/tracks/django/d04-forms).
