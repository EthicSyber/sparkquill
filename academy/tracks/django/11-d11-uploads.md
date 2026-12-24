---
title: "D11: Files from strangers"
group: "Part 2: Emberdesk, built to last"
summary: "Attachments that can't hurt you: limits, checks on what a file really is, names you choose yourself, and downloads that only the right people get."
decks: [python, web-dev, security-plus]
---
## What you'll build

Attachments on tickets and replies: screenshots, PDFs and log files. Each one is checked, gets a new name, lies in a folder that no address leads to, and is handed out only to the people who may see the ticket.

## What you'll learn

- How a file gets from the browser to your disk, and where someone can fill it up
- Finding out what a file is by looking inside, not at its name
- Why a file that a stranger sent must never run as a page of your site
- Downloads with a check, for private files
- Cleaning up files that nobody points to

## Why is this dangerous?

A form field gives you text. A file gives you anything at all. These are the usual attacks, and each one has worked on big, well-known sites:

| The visitor sends | What they hope for |
|---|---|
| `photo.html`, a page with a script | Your site shows it. The script runs as **your** page and acts for whoever opens it |
| `cat.png`, which is really a program | Somebody downloads it from a site they trust, and opens it |
| A file called `../../config/settings.py` | You save it under that name |
| A thousand files with 1 GB each | The disk is full, and the site stops |
| Nothing. They try `/files/17`, `/files/18`, … | The files of others |

Five attacks, five defences. None of them is hard. You just can't leave one out.

## Step 1: a place outside

In `config/settings.py`, before `EMAIL_SERVER`:

```python
FILES_ROOT = env.text("FILES_ROOT", default=str(BASE_DIR / "private-files"))
```

And below `STATIC_ROOT`:

```python
# Files from users: outside the code, without an address, readable for this program only

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
        "OPTIONS": {"location": FILES_ROOT, "base_url": None},
    },
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
FILE_UPLOAD_PERMISSIONS = 0o600
FILE_UPLOAD_HANDLERS = [
    "desk.files.StopTooMuch",
    "django.core.files.uploadhandler.MemoryFileUploadHandler",
    "django.core.files.uploadhandler.TemporaryFileUploadHandler",
]
```

Many guides tell you to set `MEDIA_ROOT` and `MEDIA_URL` and to let the web server hand out the folder. That's fine for pictures that everyone may see. For a help desk it's a hole: whoever knows or guesses the address gets the file, signed in or not. So `base_url` is `None`. There's no address. The only way to a file is through a view, and the view asks who you are.

Add `/private-files/` to `.gitignore`. And in `config/test_settings.py`, keep the files of the tests in memory:

```python
STORAGES["default"] = {"BACKEND": "django.core.files.storage.InMemoryStorage"}  # noqa: F405
```

## Step 2: what is it really?

`desk/files.py`:

```python
"""Files from strangers: how much, which kinds, and what they're called."""

import unicodedata
from pathlib import PurePath

from django import forms
from django.core.exceptions import RequestDataTooBig, SuspiciousFileOperation, ValidationError
from django.core.files.uploadhandler import FileUploadHandler
from django.utils.text import get_valid_filename

MB = 1024 * 1024
MOST_FILES, MOST_EACH, MOST_TOGETHER = 5, 5 * MB, 20 * MB

STARTS = {
    b"\x89PNG\r\n\x1a\n": ("image/png", ".png"),
    b"\xff\xd8\xff": ("image/jpeg", ".jpg"),
    b"%PDF-": ("application/pdf", ".pdf"),
}
TEXT = ("text/plain; charset=utf-8", ".txt")
IMAGES = {"image/png", "image/jpeg"}


def what_is_it(content):
    """(content type, ending), judged by what's in the file. None if it isn't on the list."""
    for start, kind in STARTS.items():
        if content.startswith(start):
            return kind
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return None if "\x00" in text else TEXT


def clean_name(name, ending):
    """A name that's safe to show and to download, with the ending that fits the content."""
    name = "".join(c for c in name if unicodedata.category(c)[0] != "C")
    stem = PurePath(name.replace("\\", "/")).stem
    try:
        stem = get_valid_filename(stem)
    except SuspiciousFileOperation:  # nothing useful is left
        stem = "file"
    return stem[:80] + ending


class ManyFiles(forms.ClearableFileInput):
    allow_multiple_selected = True


class SafeFilesField(forms.FileField):
    """Up to five files, each one checked and with a harmless name."""

    def __init__(self, **kwargs):
        help_text = "PNG, JPEG, PDF or text. Up to 5 files with 5 MB each."
        attrs = {"accept": ".png,.jpg,.jpeg,.pdf,.txt,.log"}
        super().__init__(**{"help_text": help_text, "widget": ManyFiles(attrs=attrs), **kwargs})

    def clean(self, data, initial=None):
        files = [super(SafeFilesField, self).clean(file, initial) for file in data or [None]]
        files = [file for file in files if file]
        if len(files) > MOST_FILES:
            raise ValidationError(f"Send up to {MOST_FILES} files at a time.")
        return [self.check(file) for file in files]

    def check(self, file):
        shown = clean_name(file.name, "")
        if file.size > MOST_EACH:
            raise ValidationError(f"{shown} is larger than {MOST_EACH // MB} MB.")
        kind = what_is_it(file.read())
        file.seek(0)
        if kind is None:
            raise ValidationError(f"{shown} isn't a PNG, a JPEG, a PDF or a text file.")
        file.content_type = kind[0]
        file.name = clean_name(file.name, kind[1])
        return file


class StopTooMuch(FileUploadHandler):
    """Django has no limit of its own for files. This one stops while they're still arriving."""

    def new_file(self, *args, **kwargs):
        super().new_file(*args, **kwargs)
        self.files = getattr(self, "files", 0) + 1
        if self.files > MOST_FILES * 2:
            raise RequestDataTooBig("too many files")

    def receive_data_chunk(self, raw_data, start):
        self.total = getattr(self, "total", 0) + len(raw_data)
        if self.total > MOST_TOGETHER * 2:
            raise RequestDataTooBig("too much data")
        return raw_data

    def file_complete(self, file_size):
        return None
```

There's a lot in here, so one at a time.

### Look inside

A name is whatever the sender typed. The content type that the browser sends along is a guess from the name. Neither tells you anything. But most kinds of files start with the same few bytes, and `what_is_it` looks at those.

```python
>>> from desk.files import clean_name, what_is_it
>>> what_is_it(b"\x89PNG\r\n\x1a\n...")
('image/png', '.png')
>>> what_is_it(b"MZ\x90\x00\x03")
>>> what_is_it(b"<html><script>steal()</script>")
('text/plain; charset=utf-8', '.txt')
>>> clean_name("../../config/settings.py", ".txt")
'settings.txt'
>>> clean_name("invoice\u202egnp.exe", ".png")
'invoicegnp.png'
```

The second one is a Windows program, whatever its name is. It isn't on the list, so it's refused. That's the important word: a **list of what's allowed**. A list of what's forbidden always has a gap.

The third one is interesting. A web page is text, so it's accepted, **as text**. That's not a mistake. Customers send log files and pieces of HTML all the time. It only gets dangerous if a browser treats it as a page, and step 4 takes care of that.

And the last one? `\u202e` is an invisible sign that turns the direction of writing around. In a list of files, `invoice\u202egnp.exe` looks like `invoiceexe.png`. `clean_name` drops all invisible signs, and the ending is always the one that fits the content.

> [!NOTE]
> The first bytes prove less than you may think. A file can start like a PNG and have something else behind it. Together with the next steps it's enough. For more, see the project.

### How much?

There are two checks, and you need both.

`SafeFilesField` runs in the form and gives a friendly message: "big.txt is larger than 5 MB". But by then, the whole file has arrived. Django keeps up to 2.5 MB in memory and writes larger files to a temporary folder, and it has **no limit of its own** for files. The setting `DATA_UPLOAD_MAX_MEMORY_SIZE` sounds like one, but it only counts the other fields.

`StopTooMuch` sits earlier. It sees each piece while it's arriving, and stops the request when it's too much. That's not a friendly message, but nobody sends 40 MB by accident past a page that says 5. On a real server, the proxy in front stops it even earlier (D18).

## Step 3: a name of your own

In `desk/models.py`, above `Event`, with `uuid4` and `timezone` in the imports:

```python
def new_file_name(attachment, name):
    """Nothing of the visitor's file name gets onto the disk."""
    return f"{timezone.now():%Y/%m}/{uuid4().hex}"


class AttachmentQuerySet(models.QuerySet):
    def visible_to(self, user):
        if user.is_agent:
            return self
        return self.filter(ticket__requester=user).exclude(reply__internal=True)


class Attachment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.PROTECT, related_name="attachments")
    reply = models.ForeignKey(
        Reply, on_delete=models.PROTECT, related_name="attachments", null=True, blank=True
    )
    file = models.FileField(upload_to=new_file_name)
    name = models.CharField(max_length=100)
    kind = models.CharField(max_length=30)
    size = models.PositiveIntegerField()

    objects = AttachmentQuerySet.as_manager()

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("desk:file", args=[self.pk])
```

The name on the disk is random, and has nothing from the visitor in it. So it can't leave the folder, can't replace another file, and can't be guessed. The name that people see is only a text in the database.

`visible_to` follows the rules of the ticket and of the reply. A file on an internal note is internal, too. It's easy to forget that: the note is hidden, and the screenshot in it isn't.

In `desk/steps.py`, `send` and `reply` get one more argument, `files=()`, and call this:

```python
def _attach(files, ticket, reply=None):
    for file in files:
        Attachment.objects.create(
            ticket=ticket, reply=reply, file=file, name=file.name, kind=file.content_type, size=file.size
        )
```

:::answer send and reply, complete
```python
@transaction.atomic
def send(ticket, files=()):
    """Save a new ticket, with its files and the first line of its history."""
    ticket.save()
    _attach(files, ticket)
    Event.objects.create(ticket=ticket, who=ticket.requester, after=Status.NEW)
    return ticket
```

```python
@transaction.atomic
def reply(pk, text, *, by, internal=False, files=()):
    """Add a reply. When the person who asked writes again, the ticket is on the agents' side again."""
    ticket = Ticket.objects.select_for_update().get(pk=pk)
    if ticket.status == Status.CLOSED:
        raise StepRefused("This ticket is closed. Please open a new one.")
    answer = Reply.objects.create(ticket=ticket, author=by, text=text, internal=internal)
    _attach(files, ticket, answer)
    if by.pk == ticket.requester_id and ticket.status in (Status.WAITING, Status.SOLVED):
        _step(ticket, Status.OPEN, by)
    return answer
```
:::

Both forms get the field, with `from .files import SafeFilesField`:

```python
    files = SafeFilesField(required=False)
```

It has to stand above `class Meta`, and it isn't in `fields`, because it isn't a column of the ticket.

```bash
uv run manage.py makemigrations desk -n attachments
uv run manage.py migrate
```

## Step 4: giving it back

In `desk/views.py`:

```python
@never_cache
@require_safe
def attachment(request, pk):
    found = get_object_or_404(Attachment.objects.visible_to(request.user), pk=pk)
    try:
        content = found.file.open("rb")
    except FileNotFoundError:
        raise Http404 from None
    response = FileResponse(
        content, as_attachment=found.kind not in IMAGES, filename=found.name, content_type=found.kind
    )
    response["Content-Security-Policy"] = "sandbox; default-src 'none'"
    return response
```

Now the page with the script. Four things stop it, and each one would do alone on a good day:

1. **The content type comes from your list**, never from the sender. `report.html` is `text/plain`.
2. **`X-Content-Type-Options: nosniff`** tells the browser to believe that, and not to guess "this looks like HTML to me". Django's `SecurityMiddleware` sends it with every answer.
3. **`as_attachment`** means "save it, don't show it". Only pictures are shown.
4. **`Content-Security-Policy: sandbox`** is for the day when one of the others fails. If the browser does show it, scripts are off, and it doesn't count as part of your site.

> [!WARNING]
> **SVG isn't a harmless picture.** It's a text format that can have scripts in it. If you add `image/svg+xml` to your list and show it, you've just opened the first hole from the table again. The list here leaves it out.

The rest is small. In `desk/urls.py`:

```python
path("files/<int:pk>/", views.attachment, name="file"),
```

In `TicketCreate`, `files=form.cleaned_data["files"]` goes to `steps.send`. In `TicketDetail`, `**form.cleaned_data` takes it along by itself. The context gets the files that belong to the ticket and not to a reply, and the replies get theirs in one question:

```python
def get_context_data(self, **kwargs):
    user, ticket = self.request.user, self.object
    return super().get_context_data(
        steps=steps.steps_for(user, ticket),
        replies=ticket.replies.visible_to(user).select_related("author").prefetch_related("attachments"),
        files=ticket.attachments.filter(reply=None),
        events=ticket.events.select_related("who"),
        **kwargs,
    )
```

`desk/templates/desk/files.html`:

```html
{% if files %}
  <ul class="files">
    {% for file in files %}
      <li><a href="{{ file.get_absolute_url }}">{{ file.name }}</a> ({{ file.size|filesizeformat }})</li>
    {% endfor %}
  </ul>
{% endif %}
```

Use it twice in `ticket_detail.html`, below the description and in each reply:

```html
      {% include "desk/files.html" with files=files %}
```

```html
          {% include "desk/files.html" with files=reply.attachments.all %}
```

And both forms need this, or the browser sends only the names of the files:

```html
<form method="post" enctype="multipart/form-data">
```

`parts.js` needs no change. `FormData` takes files along.

## Step 5: cleaning up

The database and the disk don't know about each other. `atomic` takes back rows, but not files. If saving the reply fails after the file has been written, the file stays, and nobody points to it.

Deleting it right away in an `except` sounds good, but it fails exactly when you need it, for example when the server is switched off in the middle. It's more reliable to clean up later. `desk/management/commands/clean_files.py` (with an empty `__init__.py` in `management` and in `commands`):

```python
from datetime import timedelta

from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.utils import timezone

from desk.models import Attachment


def walk(folder=""):
    folders, files = default_storage.listdir(folder)
    prefix = f"{folder}/" if folder else ""
    for name in files:
        yield prefix + name
    for name in folders:
        yield from walk(prefix + name)


class Command(BaseCommand):
    help = "Delete files that no ticket points to. Files from the last day are left alone."

    def add_arguments(self, parser):
        parser.add_argument("--delete", action="store_true", help="Without this, it only shows them.")

    def handle(self, *args, delete, **options):
        old = timezone.now() - timedelta(days=1)
        known = set(Attachment.objects.values_list("file", flat=True))
        lost = [
            name for name in walk() if name not in known and default_storage.get_modified_time(name) < old
        ]
        for name in lost:
            self.stdout.write(name)
            if delete:
                default_storage.delete(name)
        self.stdout.write(f"{len(lost)} files {'deleted' if delete else 'to delete'}")
```

It leaves files from the last day alone, because one of them may belong to a reply that's being saved right now. And it only shows what it would do, until you say `--delete`. A program that deletes things should always start like that.

```text
$ find private-files -type f
private-files/2026/12/113917fc21b148ab9c57e5f0ef97ef22
private-files/2026/01/5d0c2f9e8b7a4c1d9e3f6a7b8c9d0e1f
$ uv run manage.py clean_files
2026/01/5d0c2f9e8b7a4c1d9e3f6a7b8c9d0e1f
1 files to delete
```

One file belongs to a ticket and has a random name. The other one is lost.

## Step 6: tests

`ticket()` in `desk/tests/base.py` can now take files:

```python
    def ticket(self, title="Printer on fire", files=(), **fields):
        return steps.send(
            Ticket(**{"title": title, "description": "Really.", "requester": self.ada, **fields}), files
        )
```

`desk/tests/test_files.py`:

```python
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.core.files.base import ContentFile
from django.core.files.storage import InMemoryStorage, default_storage, storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from desk import files
from desk.models import Attachment, Event

from .base import People

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
EVIL = b"<html><script>alert(document.domain)</script>"


class KindTests(SimpleTestCase):
    def test_the_content_decides(self):
        for content, kind in (
            (PNG, "image/png"),
            (b"%PDF-1.7 ...", "application/pdf"),
            ("Fehler: Gerät".encode(), "text/plain; charset=utf-8"),
            (EVIL, "text/plain; charset=utf-8"),
            (b"MZ\x90\x00\x03", None),
            (b"PK\x03\x04\x14\x00", None),
            (b"\xff\xfe\x00", None),
        ):
            with self.subTest(content):
                found = files.what_is_it(content)
                self.assertEqual(found and found[0], kind)

    def test_names(self):
        for name, clean in (
            ("../../etc/passwd", "passwd.png"),
            ("C:\\Users\\ada\\me.png", "me.png"),
            ("invoice\u202egnp.exe", "invoicegnp.png"),
            ("evil.html", "evil.png"),
            ('a"\r\nSet-Cookie: x=1.png', "aSet-Cookie_x1.png"),
            ("..", "file.png"),
            ("x" * 300, "x" * 80 + ".png"),
        ):
            with self.subTest(name):
                self.assertEqual(files.clean_name(name, ".png"), clean)


class UploadTests(People, TestCase):
    def setUp(self):
        self.make_people()
        self.printer = self.ticket()

    def upload(self, user, *uploads, **data):
        self.client.force_login(user)
        uploads = [SimpleUploadedFile(name, content) for name, content in uploads]
        data = {"text": "See the file", "files": uploads, **data}
        return self.client.post(self.printer.get_absolute_url(), data, follow=True)

    def test_a_picture_comes_back_as_it_was(self):
        self.assertContains(self.upload(self.ada, ("fire.png", PNG)), "fire.png")
        response = self.client.get(Attachment.objects.get().get_absolute_url())
        self.assertEqual(b"".join(response.streaming_content), PNG)
        self.assertEqual(response["Content-Type"], "image/png")

    def test_a_page_with_a_script_never_runs(self):
        self.upload(self.ada, ("report.html", EVIL))
        response = self.client.get(Attachment.objects.get().get_absolute_url())
        self.assertEqual(response["Content-Disposition"], 'attachment; filename="report.txt"')
        self.assertTrue(response["Content-Type"].startswith("text/plain"))
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertIn("sandbox", response["Content-Security-Policy"])

    def test_refused(self):
        for uploads, reason in (
            ([("virus.png", b"MZ\x90\x00")], "a PNG, a JPEG"),
            ([("empty.txt", b"")], "empty"),
            ([("big.txt", b"x" * (files.MOST_EACH + 1))], "larger than 5 MB"),
            ([(f"{number}.png", PNG) for number in range(6)], "up to 5 files"),
        ):
            with self.subTest(reason):
                self.assertContains(self.upload(self.ada, *uploads), reason)
        self.assertEqual((Attachment.objects.count(), self.printer.replies.count()), (0, 0))

    def test_far_too_much_is_stopped_on_the_way(self):
        with mock.patch.object(files, "MOST_TOGETHER", 1000):
            self.assertEqual(self.upload(self.ada, ("big.txt", b"x" * 3000)).status_code, 400)
        self.assertEqual(self.upload(self.ada, *[("a.png", PNG)] * 11).status_code, 400)

    def test_only_the_right_people_get_it(self):
        self.upload(self.ada, ("mine.png", PNG))
        self.upload(self.grace, ("secret.png", PNG), internal="on")
        mine, secret = Attachment.objects.all()
        for user, statuses in ((self.ada, (200, 404)), (self.eve, (404, 404)), (self.linus, (200, 200))):
            self.client.force_login(user)
            found = [self.client.get(file.get_absolute_url()).status_code for file in (mine, secret)]
            self.assertEqual(tuple(found), statuses, user)
        self.client.logout()
        self.assertRedirects(
            self.client.get(mine.get_absolute_url()),
            f"{reverse('login')}?next={mine.get_absolute_url()}",
        )

    def test_a_new_ticket_with_a_file(self):
        self.client.force_login(self.ada)
        data = {"title": "Look", "description": "!", "files": [SimpleUploadedFile("a.png", PNG)]}
        self.assertContains(self.client.post(reverse("desk:new"), data, follow=True), "a.png")


class CleanTests(People, TestCase):
    def test_only_old_files_that_nobody_points_to(self):
        # Without --settings config.test_settings, this test would clean up your real files
        self.assertIsInstance(storages["default"], InMemoryStorage)
        self.make_people()
        upload = SimpleUploadedFile("a.png", PNG, content_type="image/png")
        self.ticket(files=[upload])
        kept = Attachment.objects.get().file.name
        with mock.patch.object(Event.objects, "create", side_effect=OSError), self.assertRaises(OSError):
            self.ticket(files=[upload])
        lost = default_storage.save("2020/01/lost", ContentFile(b"x"))
        call_command("clean_files", "--delete", stdout=StringIO())
        self.assertTrue(default_storage.exists(lost))  # it's from today

        later = timezone.now() + timedelta(days=2)
        with mock.patch("desk.management.commands.clean_files.timezone.now", return_value=later):
            call_command("clean_files", stdout=StringIO())
            self.assertTrue(default_storage.exists(lost))
            call_command("clean_files", "--delete", stdout=StringIO())
        self.assertFalse(default_storage.exists(lost))
        self.assertTrue(default_storage.exists(kept))
```

Read `test_only_the_right_people_get_it` as a table: two files, three people, six answers. When you write tests for rights, write down the whole table. The mistakes are in the boxes that nobody thought about.

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 42 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
..........................................
----------------------------------------------------------------------
Ran 42 tests in 2.070s

OK
Destroying test database for alias 'default'...
```

## How it works

A form with files is sent as `multipart/form-data`. That's one long stream with a separator between the parts:

```text
--X7f3a
Content-Disposition: form-data; name="text"

See the picture
--X7f3a
Content-Disposition: form-data; name="files"; filename="fire.png"
Content-Type: image/png

(the bytes)
--X7f3a--
```

`filename` and `Content-Type` are just lines of text that the sender wrote. With `curl` you can put anything there. Django reads the stream piece by piece and gives each piece to the upload handlers in turn. That's why `StopTooMuch` is first in the list: it can say stop before the others have kept anything.

For very large files, or many servers, the files don't belong on the server's own disk. Then you use a storage service, and the `storages` package plugs into the same `STORAGES` setting. The rules stay the same: random names, no public address, and a check before each download.

## Practice

**1.** A colleague wants to allow Word files. They start with `PK\x03\x04`. What's the problem?

:::answer
That's the start of every ZIP file. A Word file is a ZIP with certain files in it, so you'd be allowing all ZIP files. You'd have to open it and look, and then you have the next problem: a ZIP of 40 KB can unpack to many gigabytes. If people really need it, accept ZIP files as what they are, never unpack them on the server, and always hand them out as a download.
:::

**2.** Someone uploads 5 files of 5 MB each minute, all day long. All of them are allowed. How much is that, and what do you do?

:::answer
25 MB a minute is 36 GB a day. You need a limit for each person, for example 200 MB in 24 hours: `Attachment.objects.filter(ticket__requester=user, ticket__created__gte=…).aggregate(Sum("size"))`. That's what the `size` column is for. D13 adds limits for requests in general.
:::

**3.** Why is the answer 404 when the row is there, but the file is missing on the disk?

:::answer
For the visitor, there's no file, and that's what 404 says. A 500 would be right in one way: something is wrong on your side, and you'd want to know. In a real project, log it as an error as well, because it means that files got lost.
:::

> [!PROJECT]
> **Photos without a place.** A photo from a phone says where it was taken, to within a few metres, and when, and with which phone. Ada sends a photo of her broken laptop, and now every agent knows where she lives. Use Pillow (`uv add pillow`) to paint each picture again, so that only the pixels are left. Watch out for three things: phones save a photo sideways and add a note saying "turn it", a damaged picture must be refused with a message, and a small file can say it's 100,000 × 100,000 pixels large.

:::hint
`ImageOps.exif_transpose` turns the picture the right way up before the note is gone. `Image.open` reads only the start of the file, so you can check `width * height` before you load the pixels. Say which formats you expect: `formats=["PNG"]`. Pillow knows dozens, and you don't want to open them all.
:::

:::solution Project solution
In `desk/files.py`:

```python
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image, ImageOps

MOST_PIXELS = 40_000_000
```

```python
def redraw(file, content_type):
    """The same picture, painted again: without the place, the time, the camera and anything else inside."""
    kind = {"image/png": "PNG", "image/jpeg": "JPEG"}[content_type]
    try:
        with Image.open(file, formats=[kind]) as picture:
            if picture.width * picture.height > MOST_PIXELS:
                raise ValidationError("This picture has too many pixels.")
            picture = ImageOps.exif_transpose(picture)
            if picture.mode not in ("RGB", "RGBA", "L"):
                picture = picture.convert("RGBA" if kind == "PNG" else "RGB")
            clean = Image.new(picture.mode, picture.size)
            clean.paste(picture)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise ValidationError("This picture is damaged.") from None
    out = BytesIO()
    clean.save(out, kind, **({"quality": 90} if kind == "JPEG" else {}))
    return SimpleUploadedFile(file.name, out.getvalue(), content_type=content_type)
```

And at the end of `SafeFilesField.check`:

```python
        return redraw(file, file.content_type) if file.content_type in IMAGES else file
```

`desk/tests/test_redraw.py`:

```python
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image

from desk import files

GPS, ORIENTATION = 0x8825, 0x0112


def photo(size=(40, 20), kind="JPEG", **options):
    out = BytesIO()
    Image.new("RGB", size, "orange").save(out, kind, **options)
    return out.getvalue()


class RedrawTests(SimpleTestCase):
    def send(self, content, name="me.jpg"):
        return files.SafeFilesField().clean([SimpleUploadedFile(name, content)])[0]

    def test_the_place_is_gone_and_the_picture_is_the_right_way_up(self):
        exif = Image.Exif()
        exif[ORIENTATION] = 6  # the camera was held upright
        exif.get_ifd(GPS).update({1: "N", 2: (51.0, 30.0, 26.0), 3: "W", 4: (0.0, 7.0, 39.0)})
        before = photo(exif=exif)
        self.assertTrue(Image.open(BytesIO(before)).getexif().get_ifd(GPS))
        after = Image.open(self.send(before))
        self.assertEqual(dict(after.getexif()), {})
        self.assertEqual(after.size, (20, 40))

    def test_something_behind_the_picture_is_gone(self):
        sent = self.send(photo(kind="PNG") + b"<script>alert(1)</script>", "a.png")
        self.assertNotIn(b"script", sent.read())

    def test_damaged_and_huge_pictures_are_refused(self):
        for content in (photo()[:300], b"\x89PNG\r\n\x1a\n" + b"\x00" * 50, photo((9000, 9000), "PNG")):
            with self.subTest(len(content)), self.assertRaises(ValidationError):
                self.send(content)
```

In `test_files.py`, `PNG` now has to be a real picture, because a made-up one is refused as damaged. Make it with `Image.new("RGB", (4, 4)).save(...)`, as in `photo`.

This also closes the gap from step 2. Whatever was hidden behind the picture isn't in the new one. The price is a little time for each picture, and a JPEG loses a tiny bit of quality.
:::

## Quick reference

| Task | How |
|---|---|
| A file column | `models.FileField(upload_to=function)` |
| Several files in one field | a `ClearableFileInput` with `allow_multiple_selected = True` |
| The form | `enctype="multipart/form-data"`, and `form = F(request.POST, request.FILES)` |
| Where files go | `STORAGES["default"]`, `OPTIONS: {"location": …}` |
| Hand one out | `FileResponse(file, as_attachment=True, filename=…, content_type=…)` |
| Stop too much | an upload handler, and the proxy's limit |
| Files in tests | `SimpleUploadedFile("a.png", content)` |
| Keep test files off the disk | `InMemoryStorage` |

## Self-check

**Q1.** You check that the name ends in `.png`, and that the content type is `image/png`. What have you checked?

:::answer
Nothing. Both come from the sender, and both can be made up with one line of `curl`. Only the content is real.
:::

**Q2.** The names on the disk are random. Can you skip the check in the view then?

:::answer
No. An address gets around: in a browser's history, in a log, in an email that was forwarded. A random name makes guessing pointless. It doesn't say who may see the file. And here, the address has the row's number in it anyway.
:::

**Q3.** Why does the site send `sandbox`, when files are already sent as text?

:::answer
In case one of the other defences breaks: somebody adds a kind to the list, or a proxy drops a header. With several layers, one mistake isn't a break-in yet. This is called **defence in depth**.
:::

> [!CHECK]
> You're done with D11 when you've sent a picture and got it back, a renamed program is refused, a second account gets 404 for the file, and all tests pass. Next, Emberdesk writes to people, without making anyone wait: [D12, email and work in the background](/tracks/django/d12-email-and-tasks).
