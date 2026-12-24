---
title: "D5: Search, tags and a fast list"
group: "Part 1: A command vault"
summary: "Tags that belong to many commands, a search box with filters, pages of results, and finding out why a page asks the database a hundred times."
decks: [python, sql]
---
## What you'll build

The list page grows up. You can search for words, choose a shell and a tag, and leaf through pages of results. Then you fill the vault with 20,000 invented commands, find out where the page would get slow, and fix it by measuring.

## What you'll learn

- Many-to-many: a command has many tags, and a tag has many commands
- A search form that uses GET, and why that's right here
- Building one question out of several optional parts
- Pages of results that remember the search
- The N+1 problem: how to see it, and two ways to end it
- What an index does, and when it can't help

## Step 1: tags

Add to `vault/models.py`:

```python
class Tag(models.Model):
    name = models.SlugField(max_length=30, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
```

and to `Snippet`:

```python
    tags = models.ManyToManyField(Tag, blank=True, related_name="snippets")
```

One command has many tags, and one tag is on many commands. That's called **many-to-many**. A column can't hold that, so Django makes a third table. Each of its rows says "this command has this tag".

`related_name` is the way back: `tag.snippets.all()` gives the tag's commands.

Two indexes go into the `Meta` class of `Snippet`. Step 6 explains them:

```python
indexes = [
    models.Index(fields=["title", "id"], name="snippet_title"),
    models.Index(fields=["shell", "title", "id"], name="snippet_shell_title"),
]
```

Then, as always:

```text
$ uv run manage.py makemigrations vault -n tags_and_indexes
Migrations for 'vault':
  vault/migrations/0002_tags_and_indexes.py
    + Create model Tag
    + Add field tags to snippet
    + Create index snippet_title on field(s) title, id of model snippet
    + Create index snippet_shell_title on field(s) shell, title, id of model snippet
```

```bash
uv run manage.py migrate
```

`-n` gives the file a name you'll still understand next year.

In `vault/admin.py`, import `Tag`, and let editors choose tags with a good widget for long lists:

```python
@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ["name"]
```

In `SnippetAdmin`, add `filter_horizontal = ["tags"]`, and `"tags"` to the first group in `fieldsets`.

## Step 2: typing tags

A list of tick boxes gets long soon. It's nicer to type `network ports` in one line. The form gets a field of its own that isn't in the model. In `vault/forms.py`, add the imports and constants at the top:

```python
from django.db import transaction

from .models import Snippet, Tag

MAX_TAGS = 8
TAG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
```

and this to `SnippetForm`:

```python
    tag_words = forms.CharField(
        label="Tags", max_length=300, required=False, help_text="Words with spaces between them: network ports"
    )

    # ... Meta stays as it was ...

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["tag_words"] = " ".join(tag.name for tag in self.instance.tags.all())

    def clean_tag_words(self):
        words = sorted(set(self.cleaned_data["tag_words"].lower().replace(",", " ").split()))
        for word in words:
            if len(word) > 30 or not TAG.fullmatch(word):
                raise forms.ValidationError(
                    "“%(word)s” can't be a tag. Use letters, digits and hyphens, 30 at most.", params={"word": word}
                )
        if len(words) > MAX_TAGS:
            raise forms.ValidationError(f"{MAX_TAGS} tags at most.")
        return words

    @transaction.atomic
    def save(self):
        snippet = super().save()
        snippet.tags.set([Tag.objects.get_or_create(name=word)[0] for word in self.cleaned_data["tag_words"]])
        return snippet
```

- `clean_tag_words` gets one text and returns a list of words, sorted and without repeats. From then on, `cleaned_data["tag_words"]` is that list.
- `get_or_create` finds the tag or makes it. `tags.set` adds what's new and removes what's gone.
- A tag can only be linked to a command that has an `id`, so the command is saved first. `transaction.atomic` around both means that you never get the command without its tags.

> [!NOTE]
> `ModelForm.save` normally takes `commit=False`, to give you the object without saving it. This form can't do that, because of the tags, so it doesn't offer it. Better an error than a silent loss.

## Step 3: a search that wants every word

The question belongs with the data, not in the view. A **QuerySet** class of your own gives your model new questions. In `vault/models.py`, with `from django.db.models import Q` at the top:

```python
class SnippetQuerySet(models.QuerySet):
    def search(self, text):
        """Every word must be somewhere: in the title, the command, the notes or a tag."""
        found = self
        for word in text.split():
            tagged = Tag.objects.filter(name__icontains=word)
            found = found.filter(
                Q(title__icontains=word)
                | Q(command__icontains=word)
                | Q(notes__icontains=word)
                | Q(pk__in=Snippet.tags.through.objects.filter(tag__in=tagged).values("snippet"))
            )
        return found
```

and in `Snippet`:

```python
    objects = SnippetQuerySet.as_manager()
```

Now `Snippet.objects.search("disk logs")` works, and you can go on with `.filter(…)` after it.

`Q` puts conditions together, and `|` means "or". Each word adds one more `filter`, and filters after each other mean "and". So every word has to be somewhere.

Why the long line about tags, when `Q(tags__name__icontains=word)` is shorter? Try the short one:

```python
>>> from vault.models import Tag
>>> s = Snippet.objects.get(slug="listening-ports")
>>> s.tags.set([Tag.objects.create(name="net-in"), Tag.objects.create(name="net-out")])
>>> Snippet.objects.filter(tags__name__startswith="net-")
<SnippetQuerySet [<Snippet: Who is listening on which port>, <Snippet: Who is listening on which port>]>
```

The same command, twice. The database puts the command next to each of its tags and then keeps the rows that match, and two of them do. You can add `.distinct()`, but then it has to compare whole rows, and counting gets slow. "Is it in the list of commands with such a tag?" can only be true once.

## Step 4: the search form

Add to `vault/forms.py`:

```python
class SearchForm(forms.Form):
    q = forms.CharField(label="Search", max_length=100, required=False)
    shell = forms.ChoiceField(choices=[("", "Any shell"), *Snippet.Shell.choices], required=False)
    tag = forms.ModelChoiceField(Tag.objects.all(), to_field_name="name", required=False, empty_label="Any tag")
```

And the view:

```python
from django.core.paginator import Paginator

from .forms import SearchForm, SnippetForm

PAGE_SIZE = 24


@require_safe
def snippet_list(request):
    snippets = Snippet.objects.prefetch_related("tags")
    form = SearchForm(request.GET)
    if form.is_valid():
        wanted = form.cleaned_data
        snippets = snippets.search(wanted["q"])
        if wanted["shell"]:
            snippets = snippets.filter(shell=wanted["shell"])
        if wanted["tag"]:
            snippets = snippets.filter(tags=wanted["tag"])
    else:
        snippets = snippets.none()
    page = Paginator(snippets, PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "vault/snippet_list.html", {"form": form, "page": page})
```

This form uses **GET**. A search changes nothing, and with GET the question stands in the address: `/?q=disk&shell=git`. So people can bookmark it, send it to someone and use the Back button. It needs no CSRF token either.

A form for searching checks its input like any other. Somebody will send `?shell=klingon`, or a text of a million letters. Then the form isn't valid, and the page shows the message and no results.

> [!PITFALL]
> Never hand the address straight to `filter`, as in `Snippet.objects.filter(**request.GET.dict())`. A visitor could then ask questions about any field, and about the fields of related tables. With accounts in the next lesson, `?owner__password__startswith=pbk` would let them find out a password hash, letter by letter.

## Step 5: pages

`Paginator` cuts the question into pages. `get_page` is patient: "abc" gives the first page, and 99999 gives the last.

It asks the database for the number of rows, and then for one page of them, never for all 20,000.

The whole of `snippet_list.html` is now:

```html
{% extends "vault/base.html" %}

{% block content %}
  <h1>{{ page.paginator.count }} command{{ page.paginator.count|pluralize }}</h1>

  <form class="search" role="search">
    {{ form.as_div }}
    <button>Search</button>
    {% if request.GET %}<a href="{% url 'vault:list' %}">Show all</a>{% endif %}
  </form>

  <ul class="cards">
    {% for snippet in page %}
      <li class="card">
        <h2><a href="{{ snippet.get_absolute_url }}">{{ snippet.title }}</a></h2>
        <p class="tag">{{ snippet.get_shell_display }}{% if snippet.risky %} · <strong class="risky">changes things</strong>{% endif %}</p>
        <pre><code>{{ snippet.command }}</code></pre>
        <p class="tags">
          {% for tag in snippet.tags.all %}<a href="{% querystring tag=tag.name page=None %}">#{{ tag }}</a> {% endfor %}
        </p>
      </li>
    {% empty %}
      <li>Nothing found.</li>
    {% endfor %}
  </ul>

  {% if page.has_other_pages %}
    <nav aria-label="Pages">
      {% if page.has_previous %}<a href="{% querystring page=page.previous_page_number %}" rel="prev">Previous</a>{% endif %}
      Page {{ page.number }} of {{ page.paginator.num_pages }}
      {% if page.has_next %}<a href="{% querystring page=page.next_page_number %}" rel="next">Next</a>{% endif %}
    </nav>
  {% endif %}
{% endblock %}
```

`{% querystring page=2 %}` takes the present address, changes one part and keeps the rest. So "Next" keeps your search. With `page=None` it leaves that part out, because a new tag should start on page one.

In `snippet_detail.html`, show the tags under the notes:

```html
<p class="tags">
  {% for tag in snippet.tags.all %}<a href="{% url 'vault:list' %}?tag={{ tag.name|urlencode }}">#{{ tag }}</a> {% endfor %}
</p>
```

And in `site.css`:

```css
.search { display: grid; grid-template-columns: 2fr 1fr 1fr auto auto; gap: 1rem; align-items: end; margin-bottom: 1.5rem; }
.search > div { margin: 0; }
.tags { margin: 0; font-size: .9rem; }
@media (max-width: 40rem) { .search { grid-template-columns: 1fr; } }
```

## Step 6: twenty thousand commands

With four commands, everything is fast. This command invents as many as you like, in `vault/management/commands/make_fakes.py`:

```python
import random

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from vault.models import Snippet, Tag

VERBS = ["List", "Count", "Find", "Restart", "Copy", "Compress", "Watch", "Compare", "Delete", "Show"]
THINGS = ["old logs", "open files", "large tables", "failed jobs", "users", "branches", "certificates", "containers"]
TAGS = ["network", "disk", "logs", "users", "backup", "git", "windows", "linux", "database", "cleanup"]


class Command(BaseCommand):
    help = "Add invented commands, to see how the site behaves with many. Only for development."

    def add_arguments(self, parser):
        parser.add_argument("count", type=int)

    @transaction.atomic
    def handle(self, *args, count, **options):
        if not settings.DEBUG:
            raise CommandError("this only runs with DEBUG = True, so that it never fills a real site")
        pick = random.Random(count)  # the same number gives the same data
        first = Snippet.objects.count() + 1
        snippets = Snippet.objects.bulk_create(
            [
                Snippet(
                    title=f"{pick.choice(VERBS)} {pick.choice(THINGS)} {number}",
                    slug=f"fake-{number}",
                    shell=pick.choice(Snippet.Shell.values),
                    command=f"tool --job {number} --level {pick.randint(1, 9)}",
                )
                for number in range(first, first + count)
            ],
            batch_size=1000,
        )
        tags = [Tag.objects.get_or_create(name=name)[0] for name in TAGS]
        links = Snippet.tags.through
        links.objects.bulk_create(
            [links(snippet=snippet, tag=tag) for snippet in snippets for tag in pick.sample(tags, 3)],
            batch_size=1000,
        )
        self.stdout.write(self.style.SUCCESS(f"{count} added"))
```

`bulk_create` sends a thousand rows at a time. It doesn't call `save()`, so it has to be given the slugs. Run `uv run manage.py make_fakes 20000`. It takes a few seconds.

### Count the questions

The view says `prefetch_related("tags")`. This is what it's for. Django can write down every question it asks:

```python
>>> from django.db import connection
>>> from django.test.utils import CaptureQueriesContext
>>> def show(snippets):
...     with CaptureQueriesContext(connection) as asked:
...         for snippet in snippets[:24]:
...             [tag.name for tag in snippet.tags.all()]
...     return len(asked)
...
>>> show(Snippet.objects.all())
25
>>> show(Snippet.objects.prefetch_related("tags"))
2
```

25 questions: one for the commands, and then one more for **each command**, to get its tags. That's the **N+1 problem**. Nothing in the code looks wrong, and with four rows nobody notices. With a database on another computer, each question also costs the way there and back.

`prefetch_related` asks two questions: the 24 commands, and then all the tags of those 24 at once.

> [!PITFALL]
> It only helps for `.all()`. Write `snippet.tags.filter(…)` or `snippet.tags.order_by(…)` in the loop, and Django has to ask again for each row.

For a link to **one** object, such as a command's owner, there's `select_related`, which gets both in the same question. You'll use it in D6, together with something new in Django 6.1.

### Find the row without reading them all

An **index** is a sorted list beside the table, like the index of a book. Ask the database how it plans to answer:

```python
>>> print(Snippet.objects.filter(shell="git")[:24].explain())
5 0 62 SEARCH vault_snippet USING INDEX snippet_shell_title (shell=?)
>>> print(Snippet.objects.filter(shell="git").order_by("command")[:24].explain())
5 0 62 SEARCH vault_snippet USING INDEX snippet_shell_title (shell=?)
29 0 0 USE TEMP B-TREE FOR ORDER BY
```

The first uses the index `snippet_shell_title`, on shell, title and id. It jumps to "git", and there the rows already stand in the right order. It reads 24 and stops. The second finds "git" with the index too, but then it needs a **temporary B-tree**: it has to read all git commands and sort them before it knows the first 24.

```python
>>> from timeit import timeit
>>> fast = Snippet.objects.filter(shell="git")
>>> slow = fast.order_by("command")
>>> f"{timeit(lambda: list(fast.all()[:24]), number=100) * 10:.2f} ms"
'0.78 ms'
>>> f"{timeit(lambda: list(slow.all()[:24]), number=100) * 10:.2f} ms"
'4.05 ms'
```

An index helps with "equal to" and with sorting, when its columns come in the order your question needs them. It has a price: each index is updated at every save. So make one for a question you really ask, and not one for each column.

And the search? "Contains this word anywhere" can't use a sorted list, because it doesn't know the first letter. The database reads every row:

```python
>>> search = Snippet.objects.search("containers 77")
>>> search.count(), f"{timeit(lambda: search.all().count(), number=20) * 50:.0f} ms"
(65, '5 ms')
```

That's fine for 20,000 rows. For a million you need a real text search, and that's in D15.

## Practice

**1.** What does `/?tag=nope` show, and why isn't it an error page?

:::answer
"Select a valid choice", and no commands. `ModelChoiceField` looks the tag up by name, and the form isn't valid when there's no such tag. The view then shows an empty list.
:::

**2.** Tags that no command uses any more stay in the menu. Write a question that finds them.

:::solution
```python
Tag.objects.filter(snippets=None)
```

Add `.delete()` to clean them up. A `manage.py` command that does this once a night is a good home for it.
:::

**3.** Show how many commands each tag has: "disk (12)".

:::hint
`annotate` adds a calculated value to every row, and `Count` from `django.db.models` counts.
:::

:::solution
```python
tags = Tag.objects.annotate(used=Count("snippets")).order_by("-used", "name")
```

Each tag now has `tag.used`. It's one question for all of them. A loop with `tag.snippets.count()` would be the N+1 problem again.
:::

> [!PROJECT]
> **A page about the vault.** Make `/stats/`: how many commands there are for each shell, how many of them change things, the ten most used tags, and the five commands changed last. The page may ask at most three questions, whatever the number of commands.

:::hint
`Snippet.objects.values("shell").annotate(…)` gives one row for each shell. It has to be ordered by the shell, because `Meta.ordering` would split the groups, as you saw with `distinct` in D2. `Count("pk", filter=Q(risky=True))` counts only some of the rows.
:::

:::solution Project solution
```python
from django.db.models import Count, Q


@require_safe
def stats(request):
    shells = (
        Snippet.objects.values("shell")
        .order_by("shell")
        .annotate(total=Count("pk"), risky=Count("pk", filter=Q(risky=True)))
    )
    labels = dict(Snippet.Shell.choices)
    context = {
        "shells": [{**row, "label": labels.get(row["shell"], row["shell"])} for row in shells],
        "tags": Tag.objects.annotate(used=Count("snippets")).filter(used__gt=0).order_by("-used", "name")[:10],
        "latest": Snippet.objects.order_by("-updated", "-id")[:5],
    }
    return render(request, "vault/stats.html", context)
```

`vault/templates/vault/stats.html`:

```html
{% extends "vault/base.html" %}

{% block title %}Numbers | {{ block.super }}{% endblock %}

{% block content %}
  <h1>The vault in numbers</h1>
  <table>
    <tr><th scope="col">Shell</th><th scope="col">Commands</th><th scope="col">Change things</th></tr>
    {% for row in shells %}
      <tr><th scope="row">{{ row.label }}</th><td>{{ row.total }}</td><td>{{ row.risky }}</td></tr>
    {% endfor %}
  </table>
  <h2>Most used tags</h2>
  <ol>{% for tag in tags %}<li>{{ tag }} ({{ tag.used }})</li>{% endfor %}</ol>
  <h2>Changed last</h2>
  <ul>{% for snippet in latest %}<li><a href="{{ snippet.get_absolute_url }}">{{ snippet }}</a></li>{% endfor %}</ul>
{% endblock %}
```

Add `path("stats/", views.stats, name="stats")`, and `Tag` to the import. The database does the counting, so only a few rows travel.
:::

## Quick reference

| Task | Code |
|---|---|
| Many-to-many | `tags = ManyToManyField(Tag, related_name="snippets")` |
| Set, add, remove | `s.tags.set([…])`, `s.tags.add(t)`, `s.tags.remove(t)` |
| By a field of the tag | `.filter(tags__name="disk")` |
| Your own questions | a `QuerySet` class, then `objects = MyQuerySet.as_manager()` |
| Get many related rows at once | `.prefetch_related("tags")` |
| Get one related row with it | `.select_related("owner")` |
| Count per group | `.values("shell").order_by("shell").annotate(n=Count("pk"))` |
| Pages | `Paginator(rows, 24).get_page(request.GET.get("page"))` |
| Change one part of the address | `{% querystring page=2 %}` |
| How will it be answered? | `print(rows.explain())` |

## Self-check

**Q1.** Why does the search form use GET, and the form for a new command POST?

:::answer
A search changes nothing, so the question can stand in the address, where it can be bookmarked and repeated. A new command changes the database, so it must not happen by loading an address.
:::

**Q2.** A page lists 50 orders with the name of each customer, and it asks 51 questions. What's the smallest fix?

:::answer
`select_related("customer")` on the question for the orders. Each order has one customer, so the database can put both in the same row. For many related rows, you'd use `prefetch_related`.
:::

**Q3.** There's an index on `(shell, title)`. Does it help to find a command by its title alone?

:::answer
Hardly. The list is sorted by shell first, so one title may stand in many places. It helps for a shell, or for a shell and a title. That's why there's a second index that starts with the title.
:::

> [!CHECK]
> You're done with D5 when "Next" keeps your search, and the list of 24 commands asks 4 questions with 20,000 commands in the vault. Next: [D6, accounts](/tracks/django/d06-accounts).
