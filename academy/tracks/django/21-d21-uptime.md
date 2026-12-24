---
title: "D21: An uptime monitor with a status page"
group: "Part 3: Full-scale projects"
summary: "Build a monitor that knocks on hundreds of sites every minute, raises alarms that people can trust, and keeps months of history in a small space."
decks: [python, sql]
---
## What you'll build

Cinderwatch knocks on your sites, every minute, day and night. When one doesn't answer, it sends you an email. For everyone else there's a public status page with the last 90 days.

The idea is simple. What's hard is everything around it. It has to work **exactly when nothing else does**. If it cries wolf twice, nobody reads its third email. And it goes to any address that somebody types into a form, which is one of the most dangerous things that a server can do.

## What you'll learn

- Fetching addresses from strangers, without being led into your own network (**SSRF**)
- Workers that share the job, and what happens when one of them dies
- When is something really down? Alarms that people believe
- Millions of measurements, and how to keep them small
- Charts without JavaScript, and a page that stands a crowd
- Who watches the watcher?

## Before you start

A new project again, with the same first steps as Kilnshop in D20, only that the app is called `watch` and the database `cinderwatch`.

:::solution Settings and addresses
`.env.example`:

```ini
# Copy this file to .env and fill it in. .env never goes into Git.
SECRET_KEY=
DATABASE_URL=postgresql://emberdesk:emberdesk@127.0.0.1:5432/cinderwatch
DEBUG=yes
ALLOWED_HOSTS=127.0.0.1,localhost
# Who gets the alarms, and from whom:
ALARM_TO=ada@example.org
EMAIL_FROM=Cinderwatch <watch@localhost>
# Only for practice: networks that may be watched although they aren't public
ALSO_ALLOWED=127.0.0.1/32
# When nothing works, one of these tells us whether it's our own line:
LANDMARKS=https://www.wikipedia.org/,https://www.python.org/
# Only needed when DEBUG is off:
# EMAIL_HOST=mail.example.com
```

`config/settings.py`:

```python
from pathlib import Path

from django.utils.csp import CSP

from .env import Env

BASE_DIR = Path(__file__).resolve().parent.parent

env = Env()
DEBUG = env.switch("DEBUG")
SECRET_KEY = env.text("SECRET_KEY")
ALLOWED_HOSTS = env.words("ALLOWED_HOSTS")
DATABASES = {"default": env.database("DATABASE_URL")}
DATABASES["default"]["OPTIONS"] = {"pool": {"min_size": 1, "max_size": 10, "timeout": 20}}
EMAIL_SERVER = "" if DEBUG else env.text("EMAIL_HOST")
DEFAULT_FROM_EMAIL = env.text("EMAIL_FROM")
ALARM_TO = env.words("ALARM_TO")
ALSO_ALLOWED = env.words("ALSO_ALLOWED", default="")
LANDMARKS = env.words("LANDMARKS")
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
    "watch",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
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

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "static-files"

if DEBUG:
    MAILERS = {"default": {"BACKEND": "django.core.mail.backends.console.EmailBackend"}}
else:
    MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "OPTIONS": {"host": EMAIL_SERVER, "port": 587, "use_tls": True, "timeout": 15},
        }
    }

SECURE_CSP = {
    "default-src": [CSP.NONE],
    "script-src": [CSP.SELF],
    "style-src": [CSP.SELF],
    "img-src": [CSP.SELF],
    "form-action": [CSP.SELF],
    "base-uri": [CSP.NONE],
    "frame-ancestors": [CSP.NONE],
}

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600
    SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"line": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {"line": {"class": "logging.StreamHandler", "formatter": "line"}},
    "loggers": {"cinderwatch": {"handlers": ["line"], "level": "INFO", "propagate": False}},
}
```

`config/urls.py`:

```python
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("watch.urls")),
]
```
:::

You also need something to watch. `moody.py` is a website with moods. Let it run in a terminal of its own, on port 8080:

:::solution moody.py
```python
"""A website with moods, to practise on: python moody.py, and then http://127.0.0.1:8080/good"""

import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

mood = {"shop": "up"}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        name = self.path.strip("/")
        if name in {"up", "down"}:  # /down and /up change the mood of /shop
            mood["shop"] = name
        if name == "shop" and mood["shop"] == "down":
            return self.answer(503, "Out of coal")
        if name == "slow":
            time.sleep(30)
        if name == "drip":
            return self.drip()
        if name in {"inside", "loop"}:
            target = "http://169.254.169.254/secrets" if name == "inside" else "/loop"
            return self.answer(302, "", Location=target)
        if name == "big":
            return self.answer(200, "x" * 50_000_000)
        self.answer(500 if name == "broken" else 200, f"This is {name}. The kiln is warm.")

    def answer(self, status, text, **headers):
        body = text.encode()
        self.send_response(status)
        for key, value in {"Content-Length": str(len(body)), "Connection": "close", **headers}.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def drip(self):
        """One byte every second, so that a simple timeout never notices."""
        self.send_response(200)
        self.send_header("Content-Length", "1000")
        self.end_headers()
        for _ in range(1000):
            self.wfile.write(b".")
            time.sleep(1)

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 200

    def handle_error(self, request, address):
        """Somebody has hung up. That's what we wanted to see."""


if __name__ == "__main__":
    print("Try /good, /broken, /slow, /drip, /big, /inside, /loop and /shop. /down and /up change /shop.")
    Server(("127.0.0.1", 8080), Handler).serve_forever()
```
:::

## Step 1: go there, but carefully

It could be so short: `urlopen(site.url)`. Now think like an attacker. You may type any address, and somebody else's server goes there **from the inside**, behind the firewall:

- `http://localhost:5432/` or `http://10.0.0.7/admin`: things that aren't open to the outside.
- `http://169.254.169.254/`: at many cloud companies, each server can ask there for its own passwords.
- `file:///etc/passwd`: `urlopen` can read files, too.

This is called **SSRF**, server-side request forgery. The server is tricked into sending requests in the attacker's name. A list of forbidden words doesn't help. `127.0.0.1` can also be written as `2130706433` or `0x7f000001`, and anybody can own a name that leads to `10.0.0.7`.

So don't look at the text. Look at **where it leads**, with `watch/fetch.py`:

```python
"""Knock on one address. Whoever types the address isn't trusted, and neither is whoever answers."""

import contextlib
import http.client
import ipaddress
import socket
import ssl
import threading
import time
from typing import NamedTuple
from urllib.parse import urljoin, urlsplit

from django.conf import settings

SECONDS = 10  # for everything together
MOST = 200_000  # bytes that we read
REDIRECTS = 3
PORTS = {80, 443, 8080, 8443}


class Answer(NamedTuple):
    ms: int
    problem: str  # empty if everything is fine


class Refused(Exception):
    """We could go there, but we won't."""


def knock(url, text=""):
    start = time.monotonic()
    try:
        status, body = follow(url, start + SECONDS)
        problem = judge(status, body, text)
    except Refused as error:
        problem = str(error)
    except TimeoutError:
        problem = f"No answer within {SECONDS} seconds"
    except ssl.SSLCertVerificationError as error:
        problem = f"Certificate: {error.verify_message}"
    except socket.gaierror:
        problem = "The name isn't known"
    except (OSError, http.client.HTTPException, ValueError) as error:
        problem = f"{type(error).__name__}: {error}"
    return Answer(round(1000 * (time.monotonic() - start)), problem[:200])


def judge(status, body, text):
    if status != 200:
        return f"Status {status}"
    if text and text.encode() not in body:
        return f"“{text}” isn't on the page"
    return ""


def follow(url, deadline):
    for _ in range(REDIRECTS + 1):
        status, body, onwards = once(url, deadline)
        if status not in {301, 302, 303, 307, 308} or not onwards:
            return status, body
        url = urljoin(url, onwards)  # and all the checks again, for the new address
    raise Refused("Too many redirects")


def once(url, deadline):
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise Refused("Redirected to something that isn't a web address")
    standard = 443 if parts.scheme == "https" else 80
    if (parts.port or standard) not in PORTS:
        raise Refused("Redirected to a port that has nothing to do with the web")
    connection = http.client.HTTPConnection(parts.hostname, parts.port or standard)
    connection.default_port = standard
    connection.sock = sock = connect(parts.hostname, connection.port, parts.scheme == "https", deadline)
    # A server may send one byte every nine seconds, forever. So somebody hangs up from outside
    alarm = threading.Timer(max(0, deadline - time.monotonic()), hang_up, [sock])
    alarm.start()
    try:
        if parts.scheme == "https":
            sock.do_handshake()
        path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        connection.request("GET", path, headers={"User-Agent": "Cinderwatch/1.0", "Accept": "*/*"})
        answer = connection.getresponse()
        return answer.status, answer.read(MOST), answer.headers.get("Location")
    finally:
        alarm.cancel()
        connection.close()
        if time.monotonic() >= deadline:  # whatever it looks like: that was us, hanging up
            raise TimeoutError


def connect(host, port, secure, deadline):
    """Look the name up once, check the number, and call exactly this number."""
    number = public_address(host, port)
    sock = socket.create_connection((number, port), timeout=max(0.1, deadline - time.monotonic()))
    if not secure:
        return sock
    context = ssl.create_default_context()
    return context.wrap_socket(sock, server_hostname=host, do_handshake_on_connect=False)


def public_address(host, port):
    found = [entry[4][0] for entry in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]
    for number in found:
        if not is_public(ipaddress.ip_address(number)):
            raise Refused("This name leads into a private network")
    return found[0]


def is_public(address):
    if any(address in ipaddress.ip_network(network) for network in settings.ALSO_ALLOWED):
        return True
    return address.is_global and not address.is_multicast and not address.is_reserved


def hang_up(sock):
    with contextlib.suppress(OSError):  # it's closed already
        socket.socket.shutdown(sock, socket.SHUT_RDWR)
```

Go through it with the attacker's tricks in mind:

| Trick | What stops it |
|---|---|
| Another way to write the same number | The system turns the name into a number first, and only the number is checked |
| A name with two numbers, one good and one bad | One bad one is enough to refuse |
| The name leads to a good number when it's checked, and to a bad one a moment later (**DNS rebinding**) | It's looked up only once. `connect` calls the number that was checked, and doesn't ask for the name again |
| A good site that redirects to a bad one | `follow` goes through all the checks for each redirect |
| An answer of 50 GB | `read(MOST)` stops |
| One byte every nine seconds, forever | A timeout only counts the time **between** two bytes. So there's an alarm clock that hangs up |

Even though we call a number, the certificate is checked for the name (`server_hostname`). So HTTPS is as safe as ever.

`is_global` comes from Python's `ipaddress`, and it knows the private ranges. It's better to ask "is it public?" than "is it one of the bad ones?", because you'd forget one of the bad ones. On your own machine you need an exception, or you couldn't watch `moody.py`. That's `ALSO_ALLOWED`. On a real server it stays empty.

With `moody.py` running:

```python
>>> from watch.fetch import knock
>>> knock("http://127.0.0.1:8080/good", "kiln")
Answer(ms=3, problem='')
>>> knock("http://127.0.0.1:8080/broken")
Answer(ms=1, problem='Status 500')
>>> knock("http://127.0.0.1:8080/drip")
Answer(ms=10001, problem='No answer within 10 seconds')
>>> knock("http://127.0.0.1:8080/inside")
Answer(ms=2, problem='This name leads into a private network')
>>> knock("http://10.0.0.7/admin")
Answer(ms=0, problem='This name leads into a private network')
```

> [!TIP]
> On a real server, put a second lock behind it, as in D19. Let the workers run on a machine, or in a network, that can't reach your database's neighbours at all. Then a mistake in `fetch.py` is only half as bad.

## Step 2: the tables

:::solution watch/models.py, all of it
```python
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Now

from .fetch import PORTS


def check_url(url):
    """Only what the address itself tells. Where its name leads to is checked by fetch.py, each time."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise ValidationError("This isn't an address.") from None
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValidationError("It has to start with http:// or https://")
    if parts.username is not None or parts.password is not None:
        raise ValidationError("No names or passwords in the address, please. They'd be in every log.")
    if port not in {None, *PORTS}:
        raise ValidationError("Only the ports 80, 443, 8080 and 8443 can be watched.")


class State(models.TextChoices):
    NEW = "new", "Not checked yet"
    UP = "up", "Up"
    DOWN = "down", "Down"


class Site(models.Model):
    name = models.CharField(max_length=60, unique=True)
    url = models.CharField(max_length=500, validators=[check_url])
    text = models.CharField(
        max_length=100, blank=True, help_text="Has to be on the page. Empty: anything goes"
    )
    every = models.PositiveIntegerField(default=60, help_text="Seconds between two checks")
    patience = models.PositiveSmallIntegerField(
        default=3, help_text="So many failed checks in a row are an outage"
    )
    is_on = models.BooleanField("watch it", default=True)
    is_public = models.BooleanField("on the status page", default=True)

    state = models.CharField(max_length=4, choices=State, default=State.NEW, editable=False)
    in_a_row = models.PositiveIntegerField(default=0, editable=False, help_text="Checks that contradict this")
    next_check = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(condition=Q(every__range=(10, 86400)), name="site_every_makes_sense"),
            models.CheckConstraint(condition=Q(patience__gte=1), name="site_patience_makes_sense"),
        ]
        indexes = [models.Index(fields=["next_check"], condition=Q(is_on=True), name="site_next")]

    def __str__(self):
        return self.name


class Check(models.Model):
    """One knock on the door. There are very many of these, so they're kept for three days only."""

    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="checks", db_index=False)
    at = models.DateTimeField()
    ms = models.PositiveIntegerField()
    problem = models.CharField(max_length=200, blank=True)

    class Meta:
        indexes = [models.Index(fields=["site", "at"], name="check_of_site")]

    def __str__(self):
        return f"{self.site_id} at {self.at:%H:%M:%S}: {self.problem or 'fine'}"


class Hour(models.Model):
    """What's left of 60 checks after three days: one row."""

    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="hours", db_index=False)
    start = models.DateTimeField()
    checks = models.PositiveIntegerField()
    failed = models.PositiveIntegerField()
    middle_ms = models.PositiveIntegerField(null=True, help_text="Half were quicker. Empty if all failed")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["site", "start"], name="hour_once")]

    def __str__(self):
        return f"{self.site_id} at {self.start:%d %b %H}h"


class Outage(models.Model):
    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="outages")
    started = models.DateTimeField(help_text="The first failed check, not the alarm")
    ended = models.DateTimeField(null=True, blank=True)
    problem = models.CharField(max_length=200)

    class Meta:
        ordering = ["-started"]
        constraints = [
            models.UniqueConstraint(fields=["site"], condition=Q(ended=None), name="one_open_outage"),
            models.CheckConstraint(
                condition=Q(ended=None) | Q(ended__gte=F("started")), name="outage_ends_after_its_start"
            ),
        ]

    def __str__(self):
        return f"{self.site}, {self.started:%d %b %H:%M}"


class Alarm(models.Model):
    """An email that has to go out. Saved together with the outage, so neither exists without the other."""

    outage = models.ForeignKey(Outage, on_delete=models.CASCADE, related_name="alarms")
    is_over = models.BooleanField()
    created = models.DateTimeField(auto_now_add=True)
    sent = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["outage", "is_over"], name="alarm_once")]
        indexes = [models.Index(fields=["id"], condition=Q(sent=None), name="alarm_waiting")]

    def __str__(self):
        return f"{self.outage}: {'over' if self.is_over else 'down'}"
```
:::

`Site` has two kinds of fields: what you want (`url`, `every`, `patience`) and what the program has found out (`state`, `in_a_row`, `next_check`). `Check` is a single knock, `Hour` is what's left of it later, and `Outage` is what people talk about.

The database takes care that a site can't have two open outages, and that no alarm exists twice.

## Step 3: whose turn is it?

Many programs like this one have a loop: check all sites, sleep for a minute, and so on. With 500 sites, and ten of them slow, a round takes longer than a minute. If the program dies, nothing is watched any more.

Here each site has its own `next_check`. A worker asks for those whose turn it is:

```python
@transaction.atomic
def claim(most):
    """Sites whose turn it is, and nobody else gets them. Their next turn is fixed before we even go there."""
    now = timezone.now()
    due = Site.objects.filter(is_on=True, next_check__lte=now).order_by("next_check")
    sites = list(due.select_for_update(skip_locked=True)[:most])
    for site in sites:
        every = timedelta(seconds=site.every)
        # From the planned time and not from now, or each check would be a bit later than the last.
        # But if we've been asleep for an hour, we don't make up for sixty checks
        site.next_check = max(site.next_check + every, now + every / 2)
    Site.objects.bulk_update(sites, ["next_check"])
    return sites
```

You know `skip_locked` from D9. Any number of workers can ask at the same time, and each gets different sites.

The new thing is **when** the next turn is fixed: at once, before anybody has gone there. Suppose the worker dies in the middle of a check. Then nobody has to notice, and nobody has to clean up. In a minute it's that site's turn again, and another worker takes it. One check is lost, and that's all.

Compare that with D20. A payment must never get lost, so there you needed keys and messages that are sent again. For a check that comes again every minute anyway, that would be too much. Always ask **what it costs to lose one**, and then build as much as you need.

The two lines about `next_check` are worth a thought, too. "From now plus a minute" would add the delay of each check to all the later ones. "From the plan plus a minute" doesn't drift. But after an hour of sleep, that would mean sixty checks at once, and `max` prevents it.

`watch/worker.py`:

```python
"""Takes sites, knocks on their doors, and writes down what it has seen. Start as many as you like."""

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from django.conf import settings
from django.db import connection
from django.utils import timezone

from . import steps
from .fetch import knock

log = logging.getLogger("cinderwatch")
HANDS = 50


class Line:
    """Is it them, or is it us? Only asked when something fails, and at most every ten seconds."""

    def __init__(self):
        self.lock = threading.Lock()
        self.asked, self.works = 0, True

    def is_working(self):
        with self.lock:
            if time.monotonic() - self.asked > 10 or not self.asked:
                self.works = any(not knock(landmark).problem for landmark in settings.LANDMARKS)
                self.asked = time.monotonic()
                if not self.works:
                    log.error("our own line is down, so nothing that fails counts")
            return self.works


class Worker:
    def __init__(self):
        self.stop = threading.Event()
        self.free = threading.Semaphore(HANDS)
        self.line = Line()

    def run(self):
        postman = threading.Thread(target=self.send_alarms)
        postman.start()
        with ThreadPoolExecutor(HANDS) as hands:
            while not self.stop.is_set():
                try:
                    self.round(hands)
                except Exception:  # the database is away, or something that nobody has thought of
                    log.exception("this round failed")
                    connection.close()
                    self.stop.wait(5)

    def send_alarms(self):
        """In a thread of its own. If the mail server is slow, the watching goes on."""
        while not self.stop.is_set():
            wait = 1
            try:
                while steps.send_one_alarm():
                    pass
            except Exception:
                log.exception("an alarm didn't go out, trying again")
                wait = 30
            connection.close()
            self.stop.wait(wait)

    def round(self, hands):
        self.free.acquire()  # wait until at least one hand is free
        number = 1  # and take all the others that are free
        while number < HANDS and self.free.acquire(blocking=False):
            number += 1
        sites = []
        try:
            sites = steps.claim(number)
        finally:
            for _ in range(number - len(sites)):
                self.free.release()
        for site in sites:
            hands.submit(self.check, site)
        if len(sites) < number:  # nobody else is waiting
            self.stop.wait(1)

    def check(self, site):
        try:
            at = timezone.now()
            answer = knock(site.url, site.text)
            if not answer.problem or self.line.is_working():
                steps.record(site.pk, at, answer)
        except Exception:
            log.exception("could not write down what %s said", site)
        finally:
            connection.close()  # back into the pool: this hand doesn't need it while it waits
            self.free.release()
```

Most of the time a check waits for somebody's answer. So each worker has fifty hands, and those are threads. A hand gives its database connection back while it waits, so ten connections are enough for all of them.

`watch/management/commands/work.py`:

```python
import signal

from django.core.management.base import BaseCommand

from watch.worker import Worker


class Command(BaseCommand):
    help = "Check the sites. Stop it with Ctrl+C: it finishes what it has begun."

    def handle(self, **options):
        worker = Worker()
        for name in (signal.SIGINT, signal.SIGTERM):
            signal.signal(name, lambda *args: worker.stop.set())
        self.stdout.write("Watching")
        worker.run()
```

### Kill one

Does it really work? `add_sites` makes 200 sites that are checked every ten seconds, and `gaps` finds the longest pause between two checks of the same site:

:::solution The two commands
`watch/management/commands/add_sites.py`:

```python
from django.core.management.base import BaseCommand

from watch.models import Site


class Command(BaseCommand):
    help = "Many sites to practise on. moody.py plays all of them."

    def add_arguments(self, parser):
        parser.add_argument("number", type=int)

    def handle(self, *args, number, **options):
        sites = [
            Site(name=f"Practice {i}", url=f"http://127.0.0.1:8080/practice-{i}", every=10, is_public=i < 3)
            for i in range(number)
        ]
        Site.objects.bulk_create(sites, ignore_conflicts=True)
```

`watch/management/commands/gaps.py`:

```python
from django.core.management.base import BaseCommand
from django.db import connection

SQL = """
SELECT count(*), max(gap), count(*) FILTER (WHERE gap < %s * interval '1 second')
FROM (
    SELECT at - lag(at) OVER (PARTITION BY site_id ORDER BY at) AS gap
    FROM watch_check WHERE at > now() - %s * interval '1 second'
) AS checks WHERE gap IS NOT NULL
"""


class Command(BaseCommand):
    help = "Was a site ever left alone for too long, or checked twice?"

    def add_arguments(self, parser):
        parser.add_argument("--every", type=int, default=10)
        parser.add_argument("--seconds", type=int, default=60, help="How far to look back")

    def handle(self, *args, every, seconds, **options):
        with connection.cursor() as cursor:
            cursor.execute(SQL, [every / 4, seconds])
            number, longest, twice = cursor.fetchone()
        self.stdout.write(
            f"{number} checks, the longest pause was {longest.total_seconds():.1f} s, {twice} double"
        )
```
:::

Start three workers, and after a while kill one of them the hard way, so that it can't finish anything:

```bash
uv run manage.py add_sites 200
uv run manage.py work &
uv run manage.py work &
uv run manage.py work & VICTIM=$!
sleep 25; kill -9 $VICTIM; sleep 25
```

```text
$ uv run manage.py gaps --seconds 45
600 checks, the longest pause was 10.5 s, 0 double
```

Nobody was forgotten, and nobody was checked twice. If you're unlucky, the victim had a few sites in its hands. Then the longest pause is 20 seconds instead of 10.

## Step 4: is it really down?

A single failed check means nothing. A cable hiccups, a server restarts. If you send an email each time, people turn them off after a week. And then the real one comes.

```python
@transaction.atomic
def record(site_pk, at, answer):
    """Write down what we've seen, and draw the conclusions."""
    site = Site.objects.select_for_update().filter(pk=site_pk).first()
    if site is None:  # deleted meanwhile
        return
    Check.objects.create(site=site, at=at, ms=answer.ms, problem=answer.problem)
    seen = State.DOWN if answer.problem else State.UP
    if seen == site.state:
        if site.in_a_row:
            Site.objects.filter(pk=site.pk).update(in_a_row=0)
        return
    site.in_a_row += 1
    if site.in_a_row >= enough(site, seen):
        first = list(site.checks.order_by("-at")[: site.in_a_row])[-1]
        turn(site, seen, first)
    else:  # don't wait a whole minute to be sure
        site.next_check = min(site.next_check, timezone.now() + SOON)
    site.save(update_fields=["state", "in_a_row", "next_check"])


def enough(site, seen):
    """How many checks in a row does it take before we believe it?"""
    if seen == State.DOWN:
        return site.patience
    return 1 if site.state == State.NEW else GOOD_IN_A_ROW


def turn(site, state, first):
    was, site.state, site.in_a_row = site.state, state, 0
    if state == State.DOWN:
        outage = Outage.objects.create(site=site, started=first.at, problem=first.problem)
    elif was == State.DOWN:
        outage = site.outages.get(ended=None)
        outage.ended = first.at
        outage.save(update_fields=["ended"])
    else:
        return
    Alarm.objects.create(outage=outage, is_over=state == State.UP)
    log.warning("%s is %s: %s", site, state, first.problem or "answers again")


@transaction.atomic
def send_one_alarm():
    waiting = Alarm.objects.filter(sent=None).order_by("pk").select_for_update(skip_locked=True, of=["self"])
    alarm = waiting.select_related("outage__site").first()
    if alarm is None:
        return False
    outage = alarm.outage
    if alarm.is_over:
        minutes = (outage.ended - outage.started) / timedelta(minutes=1)
        subject, text = f"{outage.site} is back", f"It was down for {minutes:.0f} minutes."
    else:
        subject, text = f"{outage.site} is DOWN", f"{outage.problem}\nSince {outage.started:%H:%M:%S} UTC."
    EmailMessage(
        subject=subject,
        body=f"{text}\n{outage.site.url}\n",
        to=settings.ALARM_TO,
        headers={"Message-ID": f"<alarm-{alarm.pk}@cinderwatch>", "Auto-Submitted": "auto-generated"},
    ).send()
    alarm.sent = timezone.now()
    alarm.save(update_fields=["sent"])
    return True
```

Three rules keep it honest:

1. **Three in a row.** `patience` says how many failures it takes. While in doubt, it doesn't wait for a minute but looks again after ten seconds. So you know it after half a minute, and without false alarms.
2. **Two good ones** to be up again. Otherwise a site that wavers would send you an email each minute.
3. **It began with the first failure**, not with the alarm. People will ask "since when?", and that's the honest answer.

And a fourth one is in the worker. If your **own** line is down, then every site seems to be down. That would be 500 alarms at once, and none of them is true. So when something fails, `Line` first knocks on two places that hardly ever fail, the `LANDMARKS`. If those don't answer either, it's us, and nothing counts.

The alarm is saved in the same transaction as the outage. A thread of its own sends it. That's the outbox from D20. If the mail server is slow, the watching goes on, and if it's away, the alarm waits.

> [!NOTE]
> `send_one_alarm` sends an email while it holds a lock. In D20 I said never to do that. The difference is who's waiting: nobody else needs this row, and other workers skip it. If the worker dies right after sending, the email goes out twice. For an alarm that's better than not at all.

Try it. In the admin, or with one line in the shell, make a site `http://127.0.0.1:8080/shop`. Start a worker, and open <http://127.0.0.1:8080/down>. After half a minute, this is in the worker's terminal:

```text
WARNING cinderwatch: Shop is down: Status 503
Subject: Shop is DOWN
From: Cinderwatch <watch@localhost>
To: ada@example.org

Status 503
Since 12:01:02 UTC.
http://127.0.0.1:8080/shop
```

Then open `/up`, and wait for the second email.

## Step 5: four million rows

100 sites, one check a minute, and after 30 days you have more than four million rows. Who needs to know that the blog took 84 ms on the 3rd of March at 14:07? Nobody. But the last hours are interesting in detail, and for March, one number for each hour is enough. `watch/history.py`:

```python
"""Three days in detail, and 90 days by the hour."""

from datetime import timedelta

from django.db import transaction
from django.db.models import Count, FloatField, Q, Sum
from django.db.models.aggregates import Aggregate
from django.db.models.functions import TruncDay, TruncHour
from django.utils import timezone

from .models import Check, Hour

DETAILS = timedelta(days=3)
HISTORY = timedelta(days=90)


class Median(Aggregate):
    function = "percentile_cont"
    template = "%(function)s(0.5) WITHIN GROUP (ORDER BY %(expressions)s) %(filter)s"
    output_field = FloatField()


@transaction.atomic
def pack():
    """Sum up all the hours that are over. Doing it twice does no harm."""
    now = timezone.now()
    this_hour = now.replace(minute=0, second=0, microsecond=0)
    last = Hour.objects.order_by("-start").values_list("start", flat=True).first()
    checks = Check.objects.filter(at__lt=this_hour)
    if last:
        checks = checks.filter(at__gte=last)  # that one again: a slow check may have come in afterwards
    hours = (
        checks.annotate(start=TruncHour("at"))
        .values("site_id", "start")
        .annotate(
            checks=Count("pk"),
            failed=Count("pk", filter=~Q(problem="")),
            middle_ms=Median("ms", filter=Q(problem="")),
        )
        .order_by()
    )
    rows = [Hour(**{**hour, "middle_ms": hour["middle_ms"] and round(hour["middle_ms"])}) for hour in hours]
    Hour.objects.bulk_create(
        rows,
        batch_size=2000,
        update_conflicts=True,
        unique_fields=["site", "start"],
        update_fields=["checks", "failed", "middle_ms"],
    )
    Hour.objects.filter(start__lt=now - HISTORY).delete()
    return len(rows)


def forget_details(most=20_000):
    """In small bites, as in D17. Only what has been summed up."""
    last = Hour.objects.order_by("-start").values_list("start", flat=True).first()
    if last is None:
        return 0
    old = Check.objects.filter(at__lt=min(last, timezone.now() - DETAILS))
    number = 0
    while part := Check.objects.filter(pk__in=old.order_by("pk").values("pk")[:most]).delete()[0]:
        number += part
    return number


def days(sites, number=90):
    """{number of the site: [good checks per thousand, for each day, or None]}, the oldest day first."""
    today = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    first = today - timedelta(days=number - 1)
    found = (
        Hour.objects.filter(site__in=sites, start__gte=first)
        .values("site_id", day=TruncDay("start"))
        .annotate(all=Sum("checks"), bad=Sum("failed"))
        .order_by()
    )
    result = {site.pk: [None] * number for site in sites}
    for row in found:
        result[row["site_id"]][(row["day"] - first).days] = 1000 * (row["all"] - row["bad"]) // row["all"]
    return result
```

`pack` is written so that doing it twice does no harm. It works out the hours again and overwrites them (`update_conflicts`). So it doesn't matter if it's interrupted, or if a slow check comes in late. And `forget_details` only touches what `pack` has already summed up. If `pack` hasn't run for a week, nothing is lost.

Why the median and not the average? One answer that took 10 seconds pulls the average of an hour up by 160 ms. The median says what an ordinary visitor got.

`watch/management/commands/tidy.py`, once an hour:

```python
from django.core.management.base import BaseCommand

from watch import history


class Command(BaseCommand):
    help = "Every hour: sum up the hours that are over, and forget the old details."

    def handle(self, **options):
        self.stdout.write(f"{history.pack()} hours written, {history.forget_details()} checks forgotten")
```

:::solution Invent a past, to have something to look at
`watch/management/commands/fill_history.py`:

```python
from django.core.management.base import BaseCommand
from django.db import connection

SQL = """
INSERT INTO watch_check (site_id, at, ms, problem)
SELECT id, at, 80 + 40 * sin(extract(hour FROM at) / 4) + 60 * random() * random(),
    CASE WHEN (id * 7919 + extract(epoch FROM at)::bigint / 7200) %% 197 = 0 THEN 'Status 503' ELSE '' END
FROM watch_site, generate_series(now() - %s * interval '1 day', now(), interval '1 minute') AS at
"""


class Command(BaseCommand):
    help = "Invent the past of all sites, one check a minute. Only for practice."

    def add_arguments(self, parser):
        parser.add_argument("days", type=int)

    def handle(self, *args, days, **options):
        with connection.cursor() as cursor:
            cursor.execute(SQL, [days])
            self.stdout.write(f"{cursor.rowcount:,} checks")
```
:::

I filled 30 days for 100 sites, and looked at the tables:

| | Rows | Size |
|---|---|---|
| Every check, 30 days | 4,320,100 | 472 MB |
| Every check, 3 days | 431,900 | 47 MB |
| The hours, 30 days | 72,000 | 8.6 MB |

So a whole year of hours takes about 100 MB. If you kept each check, it would be nearly 6 GB. (After a big `DELETE`, PostgreSQL keeps the free space for new rows. The file only gets smaller with `VACUUM FULL`, and that locks the table. Normally you don't need it.)

## Step 6: the status page

When the shop is down, everybody opens the status page, all in the same minute. So it has to be the most robust page that you've ever made:

- **It's made once in 20 seconds**, however many people come. `cache_page` does that.
- **No JavaScript.** The charts are SVG, drawn on the server.
- **It says little.** "Status 500 from db-3.internal" is for the admin. The public learns that it's down, and since when.

`watch/views.py`:

```python
from datetime import timedelta

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import cache_page, never_cache
from django.views.decorators.http import require_safe

from . import charts, history
from .models import Outage, Site, State


@require_safe
@cache_page(20)
def status(request):
    """When a site is down, everybody comes here at once. So this page is made once in 20 seconds."""
    sites = list(Site.objects.filter(is_on=True, is_public=True))
    days = history.days(sites)
    rows = [(site, list(charts.bars(days[site.pk])), percent(days[site.pk])) for site in sites]
    down = [site for site in sites if site.state == State.DOWN]
    outages = Outage.objects.filter(site__in=sites).select_related("site")[:10]
    return render(request, "watch/status.html", {"rows": rows, "down": down, "outages": outages})


def percent(days):
    known = [day for day in days if day is not None]
    return f"{sum(known) / len(known) / 10:.2f} %" if known else "no history yet"


@require_safe
@cache_page(20)
def site(request, pk):
    site = get_object_or_404(Site, pk=pk, is_on=True, is_public=True)
    this_hour = timezone.now().replace(minute=0, second=0, microsecond=0)
    hours = {
        hour.start: hour.middle_ms for hour in site.hours.filter(start__gte=this_hour - timedelta(days=2))
    }
    stretches, top = charts.line([hours.get(this_hour - timedelta(hours=i)) for i in range(48, 0, -1)])
    context = {"site": site, "stretches": stretches, "top": top, "outages": site.outages.all()[:20]}
    return render(request, "watch/site.html", context)


@never_cache
@require_safe
def health(request):
    """Who watches the watcher? Let somebody else look at this page."""
    limit = timezone.now() - timedelta(minutes=2)
    late = Site.objects.filter(is_on=True, next_check__lt=limit).count()
    if late:
        return HttpResponse(
            f"{late} sites haven't been checked in time", status=503, content_type="text/plain"
        )
    return HttpResponse("ok", content_type="text/plain")
```

`watch/charts.py`:

```python
"""Charts are plain SVG, drawn on the server. No JavaScript, and they work in every browser."""

DAY, HEIGHT = 6, 28


def bars(days):
    """One bar for each day. Returns what the template needs: x, class and words."""
    for i, good in enumerate(days):
        if good is None:
            kind, words = "none", "not watched"
        else:
            kind = "good" if good >= 999 else "fair" if good >= 950 else "bad"
            words = f"{good / 10:.1f} % good"
        ago = len(days) - 1 - i
        yield {"x": i * DAY, "kind": kind, "words": f"{ago} days ago: {words}" if ago else f"Today: {words}"}


def line(values, width=540, height=80):
    """The points of a polyline for each stretch without gaps, and the highest value."""
    top = max((value for value in values if value is not None), default=0) or 1
    step = width / max(1, len(values) - 1)
    stretches, now = [], []
    for i, value in enumerate([*values, None]):
        if value is not None:
            now.append(f"{i * step:.1f},{height - height * value / top:.1f}")
        elif now:
            stretches.append(" ".join(now if len(now) > 1 else now * 2))
            now = []
    return stretches, top
```

An SVG is only text, like HTML. A bar is a `<rect>`, and a line is a `<polyline>` with a list of points. In SVG, y grows downwards, hence `height - …`. Colors come from the CSS, and since a color alone doesn't help everybody, each bar has its words in a `<title>`.

:::solution The addresses, the templates, the CSS and the admin
`watch/urls.py`:

```python
from django.urls import path

from . import views

app_name = "watch"

urlpatterns = [
    path("", views.status, name="status"),
    path("sites/<int:pk>/", views.site, name="site"),
    path("health/", views.health, name="health"),
]
```

`watch/templates/watch/base.html`:

```html
{% load static %}<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="60">
  <title>{% block title %}Status{% endblock %} | Cinderwatch</title>
  <link rel="stylesheet" href="{% static 'watch/watch.css' %}">
</head>
<body>
  <header><a class="brand" href="{% url 'watch:status' %}">Cinderwatch</a></header>
  <main>{% block content %}{% endblock %}</main>
  <footer>Made at {% now "H:i:s" %} UTC</footer>
</body>
</html>
```

`watch/templates/watch/status.html`:

```html
{% extends "watch/base.html" %}

{% block title %}{% if down %}Trouble{% else %}All is well{% endif %}{% endblock %}

{% block content %}
  <h1 class="{% if down %}bad{% else %}good{% endif %}">
    {% if down %}Not answering: {{ down|join:", " }}{% else %}Everything is up{% endif %}
  </h1>
  <ul class="sites">
    {% for site, bars, percent in rows %}
      <li>
        <div class="line">
          <h2><a href="{% url 'watch:site' site.pk %}">{{ site }}</a></h2>
          <span>{{ percent }}</span>
          <strong class="{{ site.state }}">{{ site.get_state_display }}</strong>
        </div>
        <svg viewBox="0 0 540 28" role="img" aria-label="The last 90 days: {{ percent }}">
          {% for bar in bars %}<rect class="{{ bar.kind }}" x="{{ bar.x }}" width="5" height="28" rx="1"><title>{{ bar.words }}</title></rect>{% endfor %}
        </svg>
      </li>
    {% empty %}
      <li>Nothing is being watched yet.</li>
    {% endfor %}
  </ul>
  <h2>Outages</h2>
  {% include "watch/outages.html" %}
{% endblock %}
```

`watch/templates/watch/site.html`:

```html
{% extends "watch/base.html" %}

{% block title %}{{ site }}{% endblock %}

{% block content %}
  <h1>{{ site }}: <span class="{{ site.state }}">{{ site.get_state_display }}</span></h1>
  <h2>How long it takes, over two days</h2>
  {% if stretches %}
    <svg class="chart" viewBox="0 0 540 80" role="img" aria-label="Time to answer in the last two days, at most {{ top }} milliseconds">
      {% for points in stretches %}<polyline points="{{ points }}"/>{% endfor %}
    </svg>
    <p>The top is {{ top }} ms. A gap means that nothing answered in that hour.</p>
  {% else %}
    <p>There's nothing to show before the first hour is over.</p>
  {% endif %}
  <h2>Outages</h2>
  {% include "watch/outages.html" %}
{% endblock %}
```

`watch/templates/watch/outages.html`:

```html
<ul>
  {% for outage in outages %}
    <li>{{ outage.site }}, {{ outage.started|date:"j M, H:i" }} UTC:
      {% if outage.ended %}{{ outage.started|timesince:outage.ended }}{% else %}<strong class="down">still down</strong>{% endif %}</li>
  {% empty %}
    <li>None.</li>
  {% endfor %}
</ul>
```

`watch/static/watch/watch.css`:

```css
:root { color-scheme: dark; --bg: #0b0d12; --panel: #141821; --line: #2b3342; --text: #e4e9f2; --good: #4fd18b; --fair: #ffc857; --bad: #ff7a6b; }
* { box-sizing: border-box; }
body { margin: 0 auto; max-width: 48rem; padding: 1rem; background: var(--bg); color: var(--text); font: 1rem/1.6 system-ui, sans-serif; }
a { color: inherit; }
.brand { font-weight: 700; text-decoration: none; }
h1 { padding: 1rem; background: var(--panel); border-left: 4px solid var(--line); font-size: 1.4rem; }
h1.good { border-color: var(--good); }
h1.bad { border-color: var(--bad); }
.sites { padding: 0; list-style: none; }
.sites li { padding: 1rem 0; border-bottom: 1px solid var(--line); }
.line { display: flex; flex-wrap: wrap; gap: .25rem 1rem; align-items: baseline; }
.line h2 { flex: 1; margin: 0; font-size: 1.1rem; }
.up { color: var(--good); }
.down { color: var(--bad); }
svg { display: block; width: 100%; height: auto; }
rect.good { fill: var(--good); }
rect.fair { fill: var(--fair); }
rect.bad { fill: var(--bad); }
rect.none { fill: var(--line); }
.chart { overflow: visible; border-bottom: 1px solid var(--line); }
polyline { fill: none; stroke: var(--good); stroke-width: 2; stroke-linejoin: round; }
footer { margin-top: 2rem; font-size: .9rem; opacity: .8; }
:focus-visible { outline: 2px solid var(--good); outline-offset: 2px; }
```

`watch/admin.py`:

```python
from django.contrib import admin

from .models import Outage, Site


@admin.register(Site)
class SiteAdmin(admin.ModelAdmin):
    list_display = ["name", "state", "url", "every", "is_on", "is_public"]
    list_filter = ["state", "is_on"]
    search_fields = ["name", "url"]
    readonly_fields = ["state", "last_checks"]

    @admin.display(description="the last checks")
    def last_checks(self, site):
        return "\n".join(
            f"{check.at:%d %b %H:%M:%S}  {check.ms} ms  {check.problem or 'fine'}"
            for check in site.checks.order_by("-at")[:20]
        )


@admin.register(Outage)
class OutageAdmin(admin.ModelAdmin):
    list_display = ["site", "started", "ended", "problem"]
    list_filter = ["site"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
```
:::

With 100 public sites, making the page took 170 ms on my machine. That's once in 20 seconds, and all the others get the finished one.

> [!WARNING]
> Don't put the status page on the same server as the things that it watches. When that server is down, the page is down as well, exactly when it's needed.

## Step 7: who watches the watcher?

If Cinderwatch dies, no email comes. No email also comes when all is well. **Silence looks like good news.** That's the worst kind of failure.

That's why there's `/health/`. It doesn't say "I'm running". It says "every site was checked in time", because that's the job. If all the workers hang, it says 503 after two minutes. Now somebody else has to look at that page: a second Cinderwatch on another server, a friend's, or a service that you rent. Two monitors can watch each other.

## Step 8: tests

A monitor mostly has to be right on bad days, so the tests are full of bad days. `watch/tests/base.py`:

```python
from datetime import timedelta

from django.utils import timezone

from watch import steps
from watch.fetch import Answer
from watch.models import Site

FINE, BROKEN = Answer(120, ""), Answer(80, "Status 500")


class Watch:
    def site(self, name="Shop", **values):
        return Site.objects.create(**{"name": name, "url": "https://shop.example/", **values})

    def see(self, site, *answers):
        """What the checks have seen, one a minute, and the last one just now."""
        now = timezone.now()
        for i, answer in enumerate(answers):
            steps.record(site.pk, now - timedelta(minutes=len(answers) - 1 - i), answer)
        site.refresh_from_db()
        return site.state
```

`watch/tests/test_steps.py`:

```python
from datetime import timedelta
from unittest import mock

from django.core import mail
from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from watch import steps, worker
from watch.models import Alarm, Check, Outage, Site

from .base import BROKEN, FINE, Watch


class StateTests(Watch, TestCase):
    def test_one_hiccup_is_no_outage(self):
        site = self.site()
        self.assertEqual(self.see(site, FINE, BROKEN, BROKEN, FINE, BROKEN, BROKEN, FINE), "up")
        self.assertFalse(Outage.objects.exists())

    def test_down_and_back(self):
        site = self.site()
        self.assertEqual(self.see(site, FINE, BROKEN, BROKEN, BROKEN, BROKEN), "down")
        self.assertEqual(self.see(site, FINE), "down")  # once can be luck
        self.assertEqual(self.see(site, BROKEN, FINE, FINE), "up")
        outage = Outage.objects.get()
        self.assertEqual(outage.problem, "Status 500")
        self.assertEqual([alarm.is_over for alarm in outage.alarms.order_by("pk")], [False, True])

    def test_it_started_with_the_first_failure(self):
        site = self.site()
        self.see(site, FINE, BROKEN, BROKEN, BROKEN)
        self.assertAlmostEqual(
            timezone.now() - Outage.objects.get().started, timedelta(minutes=2), delta=timedelta(seconds=5)
        )

    def test_when_in_doubt_look_again_soon(self):
        site = self.site()
        steps.claim(1)
        self.see(site, FINE)
        self.assertGreater(site.next_check, timezone.now() + timedelta(seconds=30))
        self.see(site, BROKEN)
        self.assertLess(site.next_check, timezone.now() + timedelta(seconds=11))

    def test_a_new_site_that_never_worked(self):
        self.assertEqual(self.see(self.site(), BROKEN, BROKEN), "new")
        self.assertEqual(self.see(self.site("Other"), BROKEN, BROKEN, BROKEN), "down")

    def test_deleted_meanwhile(self):
        site = self.site()
        Site.objects.all().delete()
        steps.record(site.pk, timezone.now(), FINE)
        self.assertFalse(Check.objects.exists())


class ClaimTests(Watch, TestCase):
    def test_each_site_once(self):
        for i in range(5):
            self.site(f"Site {i}")
        self.site("Off", is_on=False)
        self.assertEqual([len(steps.claim(3)) for _ in range(3)], [3, 2, 0])

    def test_no_drift_and_no_rush(self):
        now = timezone.now()
        site, sleepy = self.site(), self.site("Sleepy")
        Site.objects.filter(pk=site.pk).update(next_check=now - timedelta(seconds=5))
        Site.objects.filter(pk=sleepy.pk).update(next_check=now - timedelta(hours=1))
        steps.claim(2)
        site.refresh_from_db()
        sleepy.refresh_from_db()
        self.assertEqual(site.next_check, now + timedelta(seconds=55))
        self.assertGreater(sleepy.next_check, now + timedelta(seconds=29))


class AlarmTests(Watch, TestCase):
    def test_what_it_says(self):
        site = self.site()
        self.see(site, FINE, BROKEN, BROKEN, BROKEN, FINE, FINE)
        while steps.send_one_alarm():
            pass
        self.assertEqual([m.subject for m in mail.outbox], ["Shop is DOWN", "Shop is back"])
        self.assertIn("It was down for 3 minutes.", mail.outbox[1].body)
        self.assertFalse(Alarm.objects.filter(sent=None).exists())

    def test_the_mail_server_is_away(self):
        self.see(self.site(), BROKEN, BROKEN, BROKEN)
        with mock.patch("watch.steps.EmailMessage.send", side_effect=OSError), self.assertRaises(OSError):
            steps.send_one_alarm()
        self.assertTrue(steps.send_one_alarm())


class WorkerTests(Watch, TransactionTestCase):
    def work(self, *answers):
        """A worker that only sees what we tell it, until there's nothing left."""
        crew, left = worker.Worker(), list(answers)

        def knock(url, text=""):
            if url == "https://landmark.example/":
                return self.landmark
            answer = left.pop(0)
            if left:
                Site.objects.update(next_check=timezone.now())
            else:
                crew.stop.set()
            return answer

        with mock.patch.object(worker, "knock", knock):
            crew.run()

    def test_from_the_knock_to_the_outage(self):
        self.site()
        with self.settings(LANDMARKS=["https://landmark.example/"]):
            self.landmark = FINE
            self.work(BROKEN, BROKEN, BROKEN)
        self.assertEqual((Check.objects.count(), Outage.objects.count()), (3, 1))

    def test_it_was_our_own_line(self):
        self.site()
        with self.settings(LANDMARKS=["https://landmark.example/"]), self.assertLogs("cinderwatch", "ERROR"):
            self.landmark = BROKEN
            self.work(BROKEN, BROKEN, BROKEN, BROKEN)
        self.assertEqual((Check.objects.count(), Outage.objects.count()), (0, 0))

    def tearDown(self):
        connection.close()
```

`watch/tests/test_fetch.py`:

```python
import ipaddress
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings

from watch import fetch
from watch.models import check_url

PRIVATE = [
    "127.0.0.1",
    "10.1.2.3",
    "172.16.0.1",
    "192.168.1.1",
    "169.254.169.254",
    "100.64.0.1",
    "0.0.0.0",
    "224.0.0.1",
    "255.255.255.255",
    "::1",
    "::ffff:127.0.0.1",
    "64:ff9b::7f00:1",
    "2002:7f00:1::",
    "fe80::1",
    "fd00:ec2::254",
    "ff0e::1",
]


class AddressTests(SimpleTestCase):
    def test_private_networks(self):
        with override_settings(ALSO_ALLOWED=[]):
            for number in PRIVATE:
                with self.subTest(number):
                    self.assertFalse(fetch.is_public(ipaddress.ip_address(number)))
            for number in ("8.8.8.8", "2606:4700::1"):
                self.assertTrue(fetch.is_public(ipaddress.ip_address(number)))

    def test_one_bad_number_is_enough(self):
        found = [(2, 1, 6, "", ("8.8.8.8", 80)), (2, 1, 6, "", ("10.0.0.1", 80))]
        with mock.patch.object(socket, "getaddrinfo", return_value=found), self.assertRaises(fetch.Refused):
            fetch.public_address("tricky.example", 80)

    def test_what_may_be_typed(self):
        check_url("https://shop.example/a?b=c")
        for url in (
            "ftp://shop.example/",
            "file:///etc/passwd",
            "https://",
            "https://ada:secret@shop.example/",
            "http://shop.example:22/",
            "http://shop.example:99999/",
            "javascript:alert(1)",
        ):
            with self.subTest(url), self.assertRaises(ValidationError):
                check_url(url)


class Moody(BaseHTTPRequestHandler):
    def do_GET(self):
        redirects = {
            "/inside": "http://169.254.169.254/secrets",
            "/loop": "/loop",
            "/twice": "/good",
            "/ssh": "http://127.0.0.1:22/",
            "/file": "file:///etc/passwd",
        }
        if self.path in redirects:
            self.send_response(302)
            self.send_header("Location", redirects[self.path])
            return self.end_headers()
        self.send_response(500 if self.path == "/broken" else 200)
        self.end_headers()
        self.wfile.write(b"The kiln is warm")
        while self.path == "/drip":
            self.wfile.write(b".")
            time.sleep(0.05)

    def log_message(self, *args):
        pass


@override_settings(ALSO_ALLOWED=["127.0.0.1/32"])
class KnockTests(SimpleTestCase):
    """With a real server, on a port that the system chooses."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Moody)
        cls.server.handle_error = lambda *args: None  # somebody hangs up in the middle, on purpose
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    def knock(self, path, text=""):
        port = self.server.server_port
        with mock.patch.object(fetch, "PORTS", {80, port}):
            return fetch.knock(f"http://127.0.0.1:{port}{path}", text)

    def test_answers(self):
        for path, text, problem in (
            ("/good", "", ""),
            ("/good", "kiln", ""),
            ("/good", "oven", "“oven” isn't on the page"),
            ("/twice", "kiln", ""),
            ("/broken", "", "Status 500"),
            ("/inside", "", "This name leads into a private network"),
            ("/ssh", "", "Redirected to a port that has nothing to do with the web"),
            ("/file", "", "Redirected to something that isn't a web address"),
            ("/loop", "", "Too many redirects"),
        ):
            with self.subTest(path):
                self.assertEqual(self.knock(path, text).problem, problem)

    def test_an_answer_that_never_ends(self):
        with mock.patch.object(fetch, "SECONDS", 0.5):
            answer = self.knock("/drip")
        self.assertIn("No answer within", answer.problem)
        self.assertLess(answer.ms, 1500)

    def test_nobody_there(self):
        with socket.create_server(("127.0.0.1", 0)) as closed:
            port = closed.getsockname()[1]
        with mock.patch.object(fetch, "PORTS", {port}):
            self.assertIn("refused", fetch.knock(f"http://127.0.0.1:{port}/").problem)
```

For `KnockTests` there's a real little server, because the interesting mistakes are in the network. Port 0 means "any port that's free", so the tests don't get in the way of anything.

:::solution The tests for the pages and the history
`watch/tests/test_pages.py`:

```python
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from watch import charts, history
from watch.fetch import Answer
from watch.models import Check, Hour, Site

from .base import BROKEN, FINE, Watch


class HistoryTests(Watch, TestCase):
    def setUp(self):
        self.shop = self.site()
        self.start = timezone.now().replace(minute=0, second=0, microsecond=0) - timedelta(days=4)

    def check(self, minutes, ms=100, problem=""):
        at = self.start + timedelta(minutes=minutes)
        return Check.objects.create(site=self.shop, at=at, ms=ms, problem=problem)

    def test_an_hour_becomes_one_row(self):
        for minute, ms in ((0, 100), (20, 300), (59, 900)):
            self.check(minute, ms)
        self.check(30, 10_000, "Status 500")
        self.check(60, 7)
        self.assertEqual(history.pack(), 2)
        first, second = Hour.objects.order_by("start").values_list("checks", "failed", "middle_ms")
        self.assertEqual((first, second), ((4, 1, 300), (1, 0, 7)))

    def test_twice_and_a_late_one(self):
        self.check(0)
        history.pack()
        self.check(1, problem="Status 500")
        history.pack()
        history.pack()
        self.assertEqual(Hour.objects.values_list("checks", "failed").get(), (2, 1))

    def test_details_go_only_after_they_were_summed_up(self):
        for minute in range(0, 300, 20):
            self.check(minute)
        self.assertEqual(history.forget_details(), 0)
        history.pack()
        new = Check.objects.create(site=self.shop, at=timezone.now(), ms=1)
        self.assertEqual(history.forget_details(most=4), 12)  # the last hour stays, to be sure
        history.pack()
        self.assertEqual(sum(Hour.objects.values_list("checks", flat=True)), 15)
        self.assertTrue(Check.objects.filter(pk=new.pk).exists())

    def test_days(self):
        Hour.objects.create(site=self.shop, start=self.start, checks=60, failed=3)
        days = history.days([self.shop])[self.shop.pk]
        self.assertEqual((len(days), days[-5], days[-1]), (90, 950, None))


class ChartTests(SimpleTestCase):
    def test_a_line_with_a_gap(self):
        self.assertEqual(
            charts.line([5, 10, None, 10], 30, 10), (["0.0,5.0 10.0,0.0", "30.0,0.0 30.0,0.0"], 10)
        )
        self.assertEqual(charts.line([None, None]), ([], 1))

    def test_bars(self):
        words = [(bar["kind"], bar["words"]) for bar in charts.bars([None, 950, 1000])]
        self.assertEqual(words[0], ("none", "2 days ago: not watched"))
        self.assertEqual(words[2], ("good", "Today: 100.0 % good"))


class PageTests(Watch, TestCase):
    def setUp(self):
        cache.clear()

    def test_all_is_well(self):
        self.see(self.site(), FINE)
        self.site("Secret", is_public=False)
        page = self.client.get("/")
        self.assertContains(page, "Everything is up")
        self.assertNotContains(page, "Secret")
        self.assertIn("max-age=20", page["Cache-Control"])

    def test_trouble(self):
        site = self.site()
        self.see(site, *[Answer(5, "Status 500 from db-3.internal")] * 3)
        for address in ("/", f"/sites/{site.pk}/"):
            page = self.client.get(address)
            self.assertContains(page, "still down")
            self.assertNotContains(page, "db-3")  # the public doesn't need to know our machines

    def test_a_crowd_makes_no_queries(self):
        self.see(self.site(), FINE)
        self.client.get("/")
        with self.assertNumQueries(0):
            self.client.get("/")

    def test_a_private_site_has_no_page(self):
        site = self.site(is_public=False)
        self.assertEqual(self.client.get(f"/sites/{site.pk}/").status_code, 404)

    def test_who_watches_the_watcher(self):
        self.site()
        self.assertEqual(self.client.get("/health/").status_code, 200)
        Site.objects.update(next_check=timezone.now() - timedelta(minutes=3))
        self.assertContains(self.client.get("/health/"), "1 sites", status_code=503)

    def test_admin(self):
        self.client.force_login(User.objects.create_superuser("boss"))
        data = {"name": "Shop", "url": "http://shop.example:22/", "every": 60, "patience": 3, "is_on": "on"}
        self.assertContains(self.client.post("/admin/watch/site/add/", data), "Only the ports")
        self.client.post("/admin/watch/site/add/", {**data, "url": "http://shop.example/"})
        self.see(Site.objects.get(), BROKEN)
        page = self.client.get(f"/admin/watch/site/{Site.objects.get().pk}/change/")
        self.assertContains(page, "80 ms  Status 500")
        self.assertEqual(self.client.get("/admin/watch/outage/").status_code, 200)
```
:::

```text
$ uv run manage.py test --noinput 2>&1 | grep -v WARNING
Found 30 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
..
----------------------------------------------------------------------
Ran 30 tests in 6.773s

OK
Destroying test database for alias 'default'...
```

## How it works

```text
            claim                     knock                 record
 Site ───────────────▶ worker ─────────────────▶ the site ──────────▶ Check ──▶ Hour
 next_check            50 hands     only public numbers               3 days     90 days
    ▲                                                        │
    └── the next turn is fixed at once                       └──▶ Outage ──▶ Alarm ──▶ email
```

Everything between two arrows can die, and the rest goes on:

- A worker dies: the others take over its sites when their next turn comes.
- The database is away for a minute: the workers wait five seconds and try again.
- The mail server is away: alarms wait in the table.
- Our own line is down: nothing is counted.
- All workers are dead: `/health/` says so, to somebody outside.

It isn't that nothing breaks. For each part you've asked "what if this one dies?", and there's an answer.

## Practice

**1.** After a restart, 500 sites all have their turn in the same second, and then again exactly a minute later. What's the problem, and what would you change?

:::answer
Your machine and your line have a peak once a minute, and do nothing in between. The times you measure are then too high, because the checks get in each other's way. Give each site a random start within its first interval: `next_check = now + random * every`. The rule "from the plan plus a minute" then keeps them apart.
:::

**2.** Why not send an email to 50 people at once when a site goes down, to be on the safe side?

:::answer
If everybody is called, everybody thinks that somebody else will take care of it. One person should get it. If they don't confirm within ten minutes, the next one is called. That's **escalation**. For that, `Alarm` needs a button "I'm on it", and the time when somebody pressed it.
:::

**3.** Deleting 20,000 rows at a time is fine for 100 sites. What about 10,000 sites?

:::answer
That's 14 million rows a day to write, and the same number to delete. Then it's worth dividing the table into **partitions**, one for each day. PostgreSQL can throw away a whole partition in a moment, however many rows are in it. In Django, you'd make them with `RunSQL` and a small command that creates the partition for tomorrow.
:::

> [!PROJECT]
> **Planned work.** On Sunday from two to three you're putting in a new disk. Nobody should get an alarm, and it shouldn't count as an outage. The status page says it a week before, for one site or for all of them. Afterwards the watching goes on by itself. And `/health/` must not think that the workers have died, not even in the first minute after the work.

:::hint
A pause has a start and an end. Then nobody has to remember to turn the watching on again. The best place is in `claim`: whoever isn't asked can't fail. `~Exists(…)` keeps out the sites with a pause.
:::

:::solution Project solution
```diff
--- a/watch/models.py
+++ b/watch/models.py
@@ -4,3 +4,3 @@
 from django.db import models
-from django.db.models import F, Q
+from django.db.models import Exists, F, OuterRef, Q
 from django.db.models.functions import Now
@@ -31,2 +31,9 @@
 
+class SiteQuerySet(models.QuerySet):
+    def watched(self, now):
+        """Switched on, and nobody is working on them on purpose."""
+        pauses = Pause.objects.filter(Q(site=None) | Q(site=OuterRef("pk")), starts__lte=now, ends__gt=now)
+        return self.filter(~Exists(pauses), is_on=True)
+
+
 class Site(models.Model):
@@ -48,2 +55,4 @@
 
+    objects = SiteQuerySet.as_manager()
+
     class Meta:
@@ -109,2 +118,20 @@
 
+
+class Pause(models.Model):
+    """Planned work. Nobody knocks, so there's no failure, no outage and no alarm."""
+
+    site = models.ForeignKey(
+        Site, on_delete=models.CASCADE, null=True, blank=True, related_name="pauses", help_text="Empty: all"
+    )
+    starts = models.DateTimeField()
+    ends = models.DateTimeField()
+    reason = models.CharField(max_length=200, help_text="Everybody can read this on the status page")
+
+    class Meta:
+        ordering = ["starts"]
+        constraints = [models.CheckConstraint(condition=Q(ends__gt=F("starts")), name="pause_has_a_length")]
+
+    def __str__(self):
+        return f"{self.site or 'Everything'}: {self.reason}"
+
--- a/watch/steps.py
+++ b/watch/steps.py
@@ -21,4 +21,4 @@
     now = timezone.now()
-    due = Site.objects.filter(is_on=True, next_check__lte=now).order_by("next_check")
-    sites = list(due.select_for_update(skip_locked=True)[:most])
+    due = Site.objects.watched(now).filter(next_check__lte=now).order_by("next_check")
+    sites = list(due.select_for_update(skip_locked=True, of=["self"])[:most])
     for site in sites:
--- a/watch/views.py
+++ b/watch/views.py
@@ -2,2 +2,3 @@
 
+from django.db.models import Q
 from django.http import HttpResponse
@@ -9,3 +10,3 @@
 from . import charts, history
-from .models import Outage, Site, State
+from .models import Outage, Pause, Site, State
 
@@ -21,3 +22,7 @@
     outages = Outage.objects.filter(site__in=sites).select_related("site")[:10]
-    return render(request, "watch/status.html", {"rows": rows, "down": down, "outages": outages})
+    now = timezone.now()
+    soon = Pause.objects.filter(ends__gt=now, starts__lt=now + timedelta(days=7))
+    pauses = soon.filter(Q(site=None) | Q(site__in=sites)).select_related("site")
+    context = {"rows": rows, "down": down, "outages": outages, "pauses": pauses}
+    return render(request, "watch/status.html", context)
 
@@ -46,4 +51,6 @@
     """Who watches the watcher? Let somebody else look at this page."""
-    limit = timezone.now() - timedelta(minutes=2)
-    late = Site.objects.filter(is_on=True, next_check__lt=limit).count()
+    now = timezone.now()
+    limit = now - timedelta(minutes=2)
+    just_over = Pause.objects.filter(ends__range=(limit, now)).exists()  # give them two minutes to catch up
+    late = 0 if just_over else Site.objects.watched(now).filter(next_check__lt=limit).count()
     if late:
--- a/watch/admin.py
+++ b/watch/admin.py
@@ -2,3 +2,3 @@
 
-from .models import Outage, Site
+from .models import Outage, Pause, Site
 
@@ -30 +30,6 @@
         return False
+
+
+@admin.register(Pause)
+class PauseAdmin(admin.ModelAdmin):
+    list_display = ["site", "starts", "ends", "reason"]
--- a/watch/templates/watch/status.html
+++ b/watch/templates/watch/status.html
@@ -8,2 +8,5 @@
   </h1>
+  {% for pause in pauses %}
+    <p class="pause">Planned work, {{ pause.starts|date:"j M, H:i" }} to {{ pause.ends|date:"j M, H:i" }} UTC. {{ pause }}</p>
+  {% endfor %}
   <ul class="sites">
```

`makemigrations` writes the table, and the CSS gets one more line for `.pause`. `watch/tests/test_pauses.py`:

```python
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from watch import steps
from watch.models import Pause, Site

from .base import Watch


class PauseTests(Watch, TestCase):
    def setUp(self):
        cache.clear()
        self.shop, self.blog = self.site(), self.site("Blog")

    def pause(self, starts, ends, site=None):
        now, minute = timezone.now(), timedelta(minutes=1)
        return Pause.objects.create(
            site=site, starts=now + starts * minute, ends=now + ends * minute, reason="New kiln"
        )

    def claimed(self):
        Site.objects.update(next_check=timezone.now() - timedelta(hours=1))
        return {site.name for site in steps.claim(10)}

    def test_only_now_and_only_this_site(self):
        self.pause(-60, -5)
        self.pause(5, 60)
        self.assertEqual(self.claimed(), {"Shop", "Blog"})
        self.pause(-5, 5, self.shop)
        self.assertEqual(self.claimed(), {"Blog"})
        self.pause(-5, 5)
        self.assertEqual(self.claimed(), set())

    def test_health_knows_about_it(self):
        Site.objects.update(next_check=timezone.now() - timedelta(hours=1))
        self.assertEqual(self.client.get("/health/").status_code, 503)
        pause = self.pause(-60, 5)
        self.assertEqual(self.client.get("/health/").status_code, 200)
        Pause.objects.update(ends=timezone.now() - timedelta(minutes=1))  # it's just over
        self.assertEqual(self.client.get("/health/").status_code, 200)
        Pause.objects.filter(pk=pause.pk).update(ends=timezone.now() - timedelta(minutes=3))
        self.assertEqual(self.client.get("/health/").status_code, 503)

    def test_the_status_page_says_it_before(self):
        self.pause(600, 660)
        secret = self.site("Secret", is_public=False)
        self.pause(600, 660, secret)
        page = self.client.get("/")
        self.assertContains(page, "Everything: New kiln")
        self.assertNotContains(page, "Secret")
```

A switch "paused: yes or no" would be simpler, and it's a trap. One day somebody forgets to switch it back, and you find out when the site has been down for a week.
:::

## Quick reference

| Task | How |
|---|---|
| Is this address public? | `ip.is_global and not ip.is_multicast and not ip.is_reserved` |
| Call the checked number, check the certificate for the name | `create_connection((number, port))`, `wrap_socket(…, server_hostname=name)` |
| End a connection from outside | `threading.Timer` and `sock.shutdown(SHUT_RDWR)` |
| Share the work | `select_for_update(skip_locked=True)`, and fix the next turn at once |
| Sum up by the hour | `annotate(start=TruncHour("at")).values(…).annotate(Count(…))` |
| Insert or overwrite | `bulk_create(…, update_conflicts=True, unique_fields=…, update_fields=…)` |
| Make a page once for all | `@cache_page(20)` |
| A line chart | `<polyline points="0,10 5,3 …"/>` |

## Self-check

**Q1.** The form refuses addresses with `127.0.0.1`, `localhost` and `10.`. Why isn't that enough?

:::answer
There are many ways to write the same number, anybody can own a name that leads there, and a good site can redirect to a bad one. Only the number that's really called counts, and it has to be checked right before each call.
:::

**Q2.** `socket.create_connection(…, timeout=10)` is set, and still a check takes an hour. How?

:::answer
The timeout counts from one byte to the next. A server that sends a byte every nine seconds never reaches it. You need a limit for everything together.
:::

**Q3.** Why does `/health/` look at the sites instead of simply answering "ok"?

:::answer
"ok" only proves that the web server works. The workers could have been dead for hours. A health check should ask whether the job gets done.
:::

> [!CHECK]
> You're done with D21 when you've killed a worker and `gaps` shows no hole, `/inside` is refused, and one outage has sent you exactly two emails. One more is left. This time you're not building a site, but something for other people's sites: [D22, the package](/tracks/django/d22-package-an-app).
