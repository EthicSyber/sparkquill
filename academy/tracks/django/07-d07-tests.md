---
title: "D7: Tests that find real mistakes"
group: "Part 1: A command vault"
summary: "A test run that covers the pages, the rules and the attacks from D0 to D6, and proves its worth by failing when you break something."
decks: [python, web-dev]
---
## What you'll build

22 tests that check the vault in half a second: the search, the forms, and every attack from the earlier lessons. Then a small program that breaks your code in ten places, one at a time, and checks that the tests notice.

## What you'll learn

- What's worth testing in a web application
- Django's test client, and a clean database for every test
- Test data that stays readable
- Tests for the things that must **not** work
- A limit on the number of database questions
- Coverage, and why it isn't the same as good tests

## Why now?

In D6 you tried to break in by hand. It took ten minutes. You'd have to do it again after each change, and you won't. Nobody does. Six months from now somebody adds a filter to the list and forgets `visible_to`, and all the private commands are in public. A test does the ten minutes in milliseconds, each time.

## Step 1: a first test

Delete `vault/tests.py` and make a folder `vault/tests/` with an empty `__init__.py`. Django finds every file in there whose name starts with `test`.

Every test needs people and commands. Put them in one place, `vault/tests/base.py`:

```python
from django.contrib.auth import get_user_model
from django.test import TestCase

from vault.models import Snippet, Tag


class VaultTestCase(TestCase):
    """Ada has a public and a private command. Eve is signed in and up to no good."""

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.ada = users.create_user("ada", password="correct-horse-battery")
        cls.eve = users.create_user("eve", password="nothing-to-see-here")
        cls.public = cls.make(title="Listening sockets", command="sudo ss -tulpn", public=True, tags=["network"])
        cls.private = cls.make(title="Restart the shop", command="systemctl restart shop", tags=["shop-secrets"])

    @classmethod
    def make(cls, *, tags=(), **fields):
        snippet = Snippet.objects.create(**{"owner": cls.ada, "title": "A command", "command": "ls", **fields})
        snippet.tags.set([Tag.objects.get_or_create(name=name)[0] for name in tags])
        return snippet

    def form(self, **changes):
        return {"title": "New one", "shell": "bash", "command": "uptime", "notes": "", "tag_words": "", **changes}
```

- `setUpTestData` runs once for each class. Each test runs in a transaction that's taken back afterwards. So a test can delete everything, and the next one won't notice.
- `make` has sensible values for everything. A test then only says what it cares about: `self.make(title="Net tools", public=True)`.
- `form` does the same for form input.

The tests never touch your own database. Django makes a new one, runs the migrations and throws it away. That means your migrations are tested, too.

Signing in is slow on purpose (D3), and in a test you don't want to wait. `config/test_settings.py`:

```python
from .settings import *  # noqa: F403

# Sign-in is slow on purpose. In tests, that only costs time.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
DEBUG = False
```

> [!PITFALL]
> `from .settings import *` keeps this file short, and that's how it should stay. Each difference between the tests and the real site is a place where the tests can be right and the site wrong.

## Step 2: does it do what it should?

`vault/tests/test_pages.py`:

```python
from django.urls import reverse

from vault.models import Snippet

from .base import VaultTestCase


class ListTests(VaultTestCase):
    def titles(self, **query):
        return [snippet.title for snippet in self.client.get(reverse("vault:list"), query).context["page"]]

    def test_search_wants_every_word_and_looks_in_tags(self):
        self.assertEqual(self.titles(q="SOCKETS"), ["Listening sockets"])
        self.assertEqual(self.titles(q="sockets network"), ["Listening sockets"])
        self.assertEqual(self.titles(q="sockets disk"), [])

    def test_two_matching_tags_dont_show_a_command_twice(self):
        self.make(title="Net tools", public=True, tags=["net-in", "net-out"])
        self.assertEqual(self.titles(q="net-"), ["Net tools"])

    def test_filters_work_together(self):
        self.make(title="Ports again", shell="cmd", public=True, tags=["network"])
        self.assertEqual(self.titles(tag="network"), ["Listening sockets", "Ports again"])
        self.assertEqual(self.titles(tag="network", shell="cmd"), ["Ports again"])

    def test_the_next_page_keeps_the_search(self):
        for number in range(30):
            self.make(title=f"Backup {number:02}", public=True)
        response = self.client.get(reverse("vault:list"), {"q": "backup"})
        self.assertContains(response, 'href="?q=backup&amp;page=2"')
        self.assertEqual(len(self.titles(q="backup", page=2)), 6)

    def test_more_commands_dont_mean_more_queries(self):
        for number in range(20):
            self.make(title=f"Command {number}", public=True, tags=["one", "two"])
        with self.assertNumQueries(4):  # the menu of tags, the count, the commands, their tags
            self.client.get(reverse("vault:list"))


class EditTests(VaultTestCase):
    def setUp(self):
        self.client.force_login(self.ada)

    def test_a_new_command_belongs_to_the_person_who_wrote_it(self):
        response = self.client.post(reverse("vault:new"), self.form(tag_words="Uptime, linux"), follow=True)
        self.assertRedirects(response, "/snippets/new-one/")
        self.assertContains(response, "Saved “New one”.")
        snippet = Snippet.objects.get(slug="new-one")
        self.assertEqual(snippet.owner, self.ada)
        self.assertFalse(snippet.public)
        self.assertEqual([tag.name for tag in snippet.tags.all()], ["linux", "uptime"])

    def test_a_mistake_keeps_the_input_and_saves_nothing(self):
        before = Snippet.objects.count()
        response = self.client.post(reverse("vault:new"), self.form(title="", command="df -h"))
        self.assertFormError(response.context["form"], "title", "This field is required.")
        self.assertContains(response, "df -h")
        self.assertEqual(Snippet.objects.count(), before)

    def test_the_address_stays_when_the_title_changes(self):
        self.client.post(reverse("vault:edit", args=[self.public.slug]), self.form(title="Open ports"))
        self.public.refresh_from_db()
        self.assertEqual((self.public.title, self.public.slug), ("Open ports", "listening-sockets"))

    def test_the_same_title_twice(self):
        self.assertEqual(self.make(title="Listening sockets").slug, "listening-sockets-2")
        self.assertEqual(self.make(title="监听端口").slug, "snippet")

    def test_deleting_takes_a_post(self):
        address = reverse("vault:delete", args=[self.public.slug])
        self.client.get(address)
        self.assertTrue(Snippet.objects.filter(pk=self.public.pk).exists())
        self.assertRedirects(self.client.post(address), reverse("vault:list"))
        self.assertFalse(Snippet.objects.filter(pk=self.public.pk).exists())
```

`self.client` is a browser without a window. `force_login` signs somebody in without the password. The response has more than a browser shows: `response.context` holds what the view gave to the template. So you can check the *data* and don't have to search in HTML.

Look at what the tests are about. They don't check that Django can save a row, because Django has its own tests for that. They check **your** decisions: every word must match, the address stays when the title changes, a new command is private.

The names say what's right, in words. When `test_the_address_stays_when_the_title_changes` fails, you know what's broken before you've read a line of code.

`assertNumQueries(4)` is the guard against the N+1 problem. If somebody shows one more thing in the list and causes a question for each row, the test says so, and prints the questions.

## Step 3: does it refuse what it should?

This is the half that's missing in most projects. `vault/tests/test_attacks.py`:

```python
from django.test import Client
from django.urls import get_resolver, reverse

from vault.models import Snippet

from .base import VaultTestCase

OPEN_TO_ALL = {"list", "detail", "signup"}


class WrongPersonTests(VaultTestCase):
    def test_a_private_command_doesnt_exist_for_others(self):
        address = self.private.get_absolute_url()
        self.assertEqual(self.client.get(address).status_code, 404)
        self.client.force_login(self.eve)
        self.assertEqual(self.client.get(address).status_code, 404)
        self.client.force_login(self.ada)
        self.assertEqual(self.client.get(address).status_code, 200)

    def test_the_list_and_the_search_dont_give_it_away(self):
        self.client.force_login(self.eve)
        for query in ({}, {"q": "restart"}, {"tag": "shop-secrets"}):
            response = self.client.get(reverse("vault:list"), query)
            self.assertNotContains(response, "Restart the shop")
            self.assertNotContains(response, "#shop-secrets")
            self.assertNotContains(response, '"shop-secrets"')

    def test_a_public_command_can_be_read_but_not_touched(self):
        self.client.force_login(self.eve)
        self.assertNotContains(self.client.get(self.public.get_absolute_url()), "Delete")
        for name in ("edit", "delete"):
            address = reverse(f"vault:{name}", args=[self.public.slug])
            self.assertEqual(self.client.get(address).status_code, 404)
            self.assertEqual(self.client.post(address, self.form(title="Pwned")).status_code, 404)
        self.public.refresh_from_db()
        self.assertEqual(self.public.title, "Listening sockets")

    def test_every_other_page_wants_a_sign_in(self):
        """Walks the real list of addresses, so a new page can't be forgotten."""
        patterns = get_resolver("vault.urls").url_patterns
        closed = [pattern for pattern in patterns if pattern.name not in OPEN_TO_ALL]
        self.assertGreaterEqual(len(closed), 3)
        for pattern in closed:
            slugs = [self.public.slug] * len(pattern.pattern.converters)
            address = reverse(f"vault:{pattern.name}", args=slugs)
            with self.subTest(address=address):
                self.assertRedirects(self.client.get(address), f"{reverse('login')}?next={address}")

    def test_nobody_can_choose_the_owner(self):
        self.client.force_login(self.eve)
        self.client.post(reverse("vault:new"), self.form(title="Planted", owner=self.ada.pk, slug="mine"))
        snippet = Snippet.objects.get(title="Planted")
        self.assertEqual((snippet.owner, snippet.slug), (self.eve, "planted"))


class InputTests(VaultTestCase):
    def test_html_in_a_command_is_shown_as_text(self):
        evil = "<script>alert(1)</script>"
        snippet = self.make(title=evil, command=evil, notes=evil, public=True)
        for address in (reverse("vault:list"), snippet.get_absolute_url()):
            response = self.client.get(address)
            self.assertNotContains(response, evil)
            self.assertContains(response, "&lt;script&gt;")

    def test_a_form_without_a_token_is_refused(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.ada)
        response = strict.post(reverse("vault:delete", args=[self.public.slug]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Snippet.objects.filter(pk=self.public.pk).exists())

    def test_secrets_are_kept_out(self):
        self.client.force_login(self.ada)
        cases = {
            "mysqldump --password=hunter2 shop": False,
            'curl -H "token: 9f8e7d6c5b"': False,
            "aws configure set key AKIAABCDEFGHIJKLMNOP": False,
            "mysqldump --password=<password> shop": True,
            'mysqldump --password="$DB_PASSWORD" shop': True,
            "Get-ADUser -Filter {PasswordExpired -eq $true}": True,
        }
        for command, allowed in cases.items():
            with self.subTest(command=command):
                response = self.client.post(reverse("vault:new"), self.form(command=command))
                self.assertEqual(response.status_code, 302 if allowed else 200)

    def test_signing_in_never_leads_to_another_site(self):
        login = {"username": "ada", "password": "correct-horse-battery", "next": "https://evil.example/"}
        self.assertRedirects(self.client.post(reverse("login"), login), reverse("vault:list"))
```

Three of these deserve a closer look.

**`test_every_other_page_wants_a_sign_in`** doesn't have a list of pages to protect. It has a list of pages that are **open**, and walks through all the others that really exist. Add a page next year and forget to think about access, and this test asks you.

**`test_a_private_command_doesnt_exist_for_others`** ends by checking that Ada *can* see it. Without that line, the test would also pass if the page were broken for everybody. When you test that something is refused, show in the same test that it's allowed for the right person.

**`test_a_form_without_a_token_is_refused`** uses `Client(enforce_csrf_checks=True)`. The normal test client skips the CSRF check, so that you don't need a token in every test. It means that the normal tests would never notice if the protection were gone.

## Step 4: the commands

`vault/tests/test_commands.py`:

```python
import json
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import CommandError, call_command

from vault.models import Snippet

from .base import VaultTestCase


class LoadStartersTests(VaultTestCase):
    def load(self, *args, owner="ada"):
        out = StringIO()
        call_command("load_starters", *args, owner=owner, stdout=out)
        return out.getvalue().strip()

    def test_twice_does_no_harm(self):
        before = Snippet.objects.count()
        self.assertEqual(self.load(), "4 added, 0 updated")
        self.assertEqual(self.load(), "0 added, 4 updated")
        self.assertEqual(Snippet.objects.count(), before + 4)

    def test_all_or_nothing(self):
        rows = [{"slug": "fine", "title": "Fine", "command": "ls"}, {"slug": self.public.slug, "title": "Taken"}]
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, "rows.json")
            file.write_text(json.dumps(rows), encoding="utf-8")
            with self.assertRaisesMessage(CommandError, "nothing was loaded"):
                self.load(file, owner="eve")
        self.assertFalse(Snippet.objects.filter(slug="fine").exists())

    def test_clear_messages(self):
        with self.assertRaisesMessage(CommandError, "no user called 'nobody'"):
            self.load(owner="nobody")
        with self.assertRaisesMessage(CommandError, "can't read"):
            self.load(Path("missing.json"))
```

Now run them all:

```text
$ uv run manage.py test --settings config.test_settings
Found 22 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
......................
----------------------------------------------------------------------
Ran 22 tests in 0.431s

OK
Destroying test database for alias 'default'...
```

One dot for each test that passes. Handy when you're working on something: `manage.py test vault.tests.test_attacks` runs one file, `-k csrf` runs those with "csrf" in the name, and `--failfast` stops at the first mistake.

## Step 5: who tests the tests?

All green can mean two things: the code is right, or the tests don't look. There's a simple way to find out. **Break something, and see whether a test complains.** `break_it.py`, next to `manage.py`:

```python
"""Break the code in one place at a time. A test run that doesn't notice has a gap."""

import subprocess
import sys
from pathlib import Path

BREAKS = [
    ("vault/models.py", "Q(public=True) | Q(owner=user)", "Q()", "everyone sees everything"),
    ("vault/models.py", "self.filter(owner=user) if", "self.all() if", "everyone may edit"),
    ("vault/forms.py", 'filter(snippets__in=snippets)', "all()", "private tags show up in the menu"),
    ("vault/forms.py", "if SECRET.search(command):", "if False:", "passwords are let in"),
    ("vault/views.py", '.prefetch_related("tags")', "", "one query for each row"),
    ("vault/views.py", 'if request.method == "POST":', "if True:", "a link can delete"),
    ("vault/templates/vault/snippet_detail.html", "{{ snippet.command }}", "{{ snippet.command|safe }}", "XSS"),
    ("config/settings.py", '    "django.middleware.csrf.CsrfViewMiddleware",\n', "", "no CSRF check"),
    ("config/settings.py", '    "django.contrib.auth.middleware.LoginRequiredMiddleware",\n', "", "open doors"),
    ("vault/management/commands/load_starters.py", "with transaction.atomic():", "if True:", "half a file loaded"),
]
TESTS = [sys.executable, "manage.py", "test", "--settings", "config.test_settings", "--failfast"]


def tests_pass():
    return subprocess.run(TESTS, capture_output=True).returncode == 0


if not tests_pass():
    sys.exit("The tests fail before anything is broken. Fix that first.")
missed = 0
for name, good, bad, meaning in BREAKS:
    file = Path(name)
    original = file.read_bytes()
    text = original.decode()
    if text.count(good) != 1:
        sys.exit(f"{name} should have {good!r} exactly once")
    try:
        file.write_text(text.replace(good, bad), encoding="utf-8")
        noticed = not tests_pass()
    finally:
        file.write_bytes(original)
    missed += not noticed
    print("noticed" if noticed else "MISSED ", meaning, sep="  ")
sys.exit(1 if missed else 0)
```

It changes one line, runs the tests, and puts the line back, even if you press Ctrl+C. Save your work in Git before you run it all the same.

```text
$ uv run python break_it.py
noticed  everyone sees everything
noticed  everyone may edit
noticed  private tags show up in the menu
noticed  passwords are let in
noticed  one query for each row
noticed  a link can delete
noticed  XSS
noticed  no CSRF check
noticed  open doors
noticed  half a file loaded
```

This is called **mutation testing**. There are tools that make up the changes by themselves. Ten that you chose, for the mistakes you're afraid of, are worth more than a thousand random ones.

When it says `MISSED`, don't change the list. Write the test.

### And coverage?

Coverage tells you which lines ran during the tests:

```bash
uv add --dev coverage
```

```text
$ uv run python -m coverage run --branch --source vault manage.py test --settings config.test_settings 2>/dev/null
Found 22 test(s).
System check identified no issues (0 silenced).
$ uv run python -m coverage report --skip-covered --omit '*/migrations/*,*/tests/*'
Name                                           Stmts   Miss Branch BrPart  Cover
--------------------------------------------------------------------------------
vault/admin.py                                    25      4      0      0    84%
vault/forms.py                                    48      3     12      3    90%
vault/management/commands/export_snippets.py      28     28      4      0     0%
vault/management/commands/make_fakes.py           26     26      2      0     0%
vault/models.py                                   61      1      8      0    99%
vault/views.py                                    67      9     16      1    83%
--------------------------------------------------------------------------------
TOTAL                                            293     71     44      4    75%

6 files skipped due to complete coverage.
```

Read it for what's **missing**. The two commands with 0% aren't tested at all, and neither is a part of `views.py`. (That's the sign-up page. It's your turn below.)

Don't read it as a mark. A line that ran isn't a line that was checked: a test that opens every page and looks at nothing gets a high number and finds little.

## Practice

**1.** Take the line `self.client.force_login(self.ada)` and its check out of `test_a_private_command_doesnt_exist_for_others`. Then write `raise Http404` as the first line of `snippet_detail`. Does this test notice?

:::answer
No. For Eve and for strangers, 404 is the right answer, so it's happy with a page that's broken for everyone. Others notice here, because the public command can't be read either. Alone, the shortened test would tell you that a site that's down is perfectly safe.
:::

**2.** Write the test that was missing when `distinct` surprised you in D2: the search shows no command twice, for a command with two tags that match.

:::answer
It's there: `test_two_matching_tags_dont_show_a_command_twice`. To see why it's worth having, put the short version from D5 back into `search`, `Q(tags__name__icontains=word)`, and run it.
:::

**3.** Why does `test_secrets_are_kept_out` also have three commands that are allowed?

:::answer
A check that refuses everything would pass the first three. The allowed ones hold it to its real job: keep passwords out, and don't stand in the way. When somebody reports a command that's refused by mistake, add it here first, and then fix the pattern.
:::

> [!PROJECT]
> **Test the sign-up, and the export.** For the sign-up: a new person is signed in afterwards; a password like `12345678` is refused, and no account is made; a name that's taken is refused; somebody who's signed in already is sent to the list. For `export_snippets`: what it writes can be read again by `load_starters`, it doesn't overwrite a file by itself, and it leaves no temporary files behind. Then add one break for each to `break_it.py`.

:::hint
For "signed in afterwards", look at `response.wsgi_request.user`, or follow the redirect and check `response.context["user"]`. For the files, use `tempfile.TemporaryDirectory` and list what's in it at the end.
:::

:::solution Project solution
`vault/tests/test_signup.py`:

```python
from django.contrib.auth import get_user_model
from django.urls import reverse

from .base import VaultTestCase


class SignupTests(VaultTestCase):
    def sign_up(self, username="grace", password="paper-lantern-42", again=None):
        data = {"username": username, "password1": password, "password2": again or password}
        return self.client.post(reverse("vault:signup"), data, follow=True)

    def test_a_new_person_is_signed_in(self):
        response = self.sign_up()
        self.assertRedirects(response, reverse("vault:list"))
        self.assertEqual(response.context["user"].get_username(), "grace")

    def test_bad_input_makes_no_account(self):
        users = get_user_model().objects
        before = users.count()
        for case in (
            {"password": "12345678"},
            {"username": "ada"},
            {"username": "ADA"},
            {"again": "something-else-entirely"},
        ):
            with self.subTest(**case):
                response = self.sign_up(**case)
                self.assertTrue(response.context["form"].errors)
                self.assertFalse(response.context["user"].is_authenticated)
        self.assertEqual(users.count(), before)

    def test_somebody_who_is_signed_in_goes_to_the_list(self):
        self.client.force_login(self.ada)
        self.assertRedirects(self.client.get(reverse("vault:signup")), reverse("vault:list"))
```

`vault/tests/test_export.py`:

```python
import json
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import CommandError, call_command

from vault.models import Snippet

from .base import VaultTestCase


class ExportTests(VaultTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name, "vault.json")

    def export(self, **options):
        call_command("export_snippets", self.file, stdout=StringIO(), **options)

    def test_there_and_back(self):
        self.export()
        before = json.loads(self.file.read_text(encoding="utf-8"))
        Snippet.objects.all().delete()
        call_command("load_starters", self.file, owner="ada", stdout=StringIO())
        self.export(force=True)
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8")), before)
        self.assertEqual(len(before), 2)

    def test_it_never_overwrites_by_itself_and_leaves_nothing_behind(self):
        self.file.write_text("precious", encoding="utf-8")
        with self.assertRaisesMessage(CommandError, "already there"):
            self.export()
        self.assertEqual(self.file.read_text(encoding="utf-8"), "precious")
        self.assertEqual([file.name for file in self.file.parent.iterdir()], ["vault.json"])
```

And in `break_it.py`:

```python
    ("vault/views.py", "if request.user.is_authenticated:", "if False:", "sign-up while signed in"),
    ("vault/views.py", "login(request, form.save())", "form.save()", "not signed in after sign-up"),
    (
        "vault/management/commands/export_snippets.py",
        'if target.exists() and not options["force"]:',
        "if False:",
        "export overwrites files",
    ),
```
:::

## Quick reference

| Task | How |
|---|---|
| Run the tests | `manage.py test`, one file: `manage.py test vault.tests.test_pages` |
| Faster, on several cores | `manage.py test --parallel` |
| Data for a whole class | `setUpTestData` |
| Sign in | `self.client.force_login(user)` |
| Look at the page | `assertContains`, `assertNotContains`, `response.context` |
| Look at the form | `assertFormError(form, "title", "…")` |
| Where was I sent? | `assertRedirects(response, "/")` |
| Count questions | `with self.assertNumQueries(4):` |
| Read the row again | `obj.refresh_from_db()` |
| Run a command | `call_command("load_starters", owner="ada", stdout=out)` |
| Another setting in one test | `@override_settings(DEBUG=True)` |

## Self-check

**Q1.** Two tests both delete the same command. Why does the second one still find it?

:::answer
Each test runs in a transaction that Django takes back at the end. The data from `setUpTestData` is there again for the next one. So the order of the tests doesn't matter.
:::

**Q2.** You remove the CSRF middleware by accident. All tests that use the normal client pass. Why?

:::answer
The test client doesn't check tokens, to make tests easier to write. You need at least one test with `Client(enforce_csrf_checks=True)`.
:::

**Q3.** Coverage says 100%. What can still be wrong?

:::answer
Nearly everything. The number says that each line ran, not that anybody looked at the result. It also can't see code that's missing, such as a check for the owner that nobody wrote.
:::

> [!CHECK]
> You're done with D7 when `break_it.py` prints only `noticed`. That's the end of Part 1: you've built a site with search, accounts and proof that it's safe. Part 2 starts over with everything you know, and builds something that a team depends on: [D8, a project that starts right](/tracks/django/d08-start-right).
