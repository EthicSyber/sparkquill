---
title: "D18: Ship it"
group: "Part 2: Emberdesk, built to last"
summary: "Put Emberdesk on a server: containers, HTTPS, health checks, backups you have restored, and updates nobody notices."
decks: [python]
---
## What you'll build

One command, `./deploy.sh 1.4.0`, that brings a new version online while people are working, and returns to the old one by itself if the new one doesn't start. Around it: HTTPS, logs that answer questions, and a backup that proves every night that it can be restored.

## What you'll learn

- A small container that doesn't run as root and can't change itself
- A proxy that does HTTPS, delivers static files and shares out the work
- Health checks, and leaving without slamming the door
- Logs for three in the morning
- A backup, and the restore that proves it

## Before you start

You need a computer with Docker. For the real thing, rent a small Linux server (2 GB of memory is enough) and point a name at it, such as `desk.example.com`. **But do everything on your own computer first**, with `https://localhost`. It works exactly the same, and mistakes cost nothing there. That's how the outputs on this page were made.

```text
                 port 443                        ┌─ app-a ─┐
the internet ──────────────▶  proxy (Caddy)  ────┤         ├──▶  db (PostgreSQL)
                              HTTPS, static files └─ app-b ─┘        ▲
                                                    worker ──────────┘
```

Only the proxy can be reached from outside. The database can't be reached from the internet, and not even from the proxy.

## Step 1: a package for the whole program

"It works on my machine" is a joke because your machine has things that the server doesn't have. A **container image** is your program together with everything it needs: Python, the packages, the code. What you've tested is what runs. `Dockerfile`:

```dockerfile
FROM python:3.14-slim AS build
RUN pip install --no-cache-dir uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

FROM python:3.14-slim
RUN useradd --uid 10001 --no-create-home app && install -d -o app -g app /files /static
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY . .
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
# Collects the static files. It needs settings, but none of these values are used later
RUN SECRET_KEY=$(printf 'x%.0s' $(seq 50)) DATABASE_URL=postgresql://a:b@c/d ALLOWED_HOSTS=a \
    EMAIL_HOST=a EMAIL_FROM=a@b SITE_URL=https://a python manage.py collectstatic --noinput
USER app
CMD ["uvicorn", "config.asgi:application", "--host", "0.0.0.0", "--workers", "2", "--log-level", "warning", \
     "--forwarded-allow-ips", "*", "--no-access-log", "--timeout-graceful-shutdown", "5"]
```

Lock the packages first with `uv lock`, if you don't have a `uv.lock` yet. A few lines deserve a look:

- There are **two stages**. `uv` and its downloads stay in the first one. Only the finished packages move to the second.
- The packages come before the code. Docker keeps each step, so a change in your code doesn't install everything again. The second build takes seconds.
- `USER app`: if somebody breaks into your program, they aren't root in there.
- The build needs settings to collect the static files, so it gets some that are made up. **Never put a real secret into an image.** Everybody who gets the image can read it, even if a later line deletes it.

`.dockerignore` says what may go in. A list of what's allowed is safer than a list of what isn't: nobody forgets to add `.env` to it.

```text
*
!pyproject.toml
!uv.lock
!manage.py
!accounts
!api
!config
!desk
!jobs
!teams
**/__pycache__
**/tests
```

### Static files that can be kept for ever

In `settings.py`, the names of static files get a fingerprint on a real site:

```python
"staticfiles": {
    "BACKEND": "django.contrib.staticfiles.storage."
    + ("StaticFilesStorage" if DEBUG else "ManifestStaticFilesStorage"),
    "OPTIONS": {"file_permissions_mode": 0o644},  # these are for everybody
},
```

`site.css` becomes `site.654f4d659c28.css`. If the file changes, its name does, too. So browsers may keep it for a year, and never have an old one. `{% static %}` writes the right name into the page.

> [!PITFALL]
> `FILE_UPLOAD_PERMISSIONS = 0o600` from D11 also counts for the static files. Then the program that collected them is the only one that can read them, and your site has no style. Hence the `0o644`.

In `config/test_settings.py`, turn the fingerprints off again, because the tests don't collect anything:

```python
STORAGES["staticfiles"]["BACKEND"] = "django.contrib.staticfiles.storage.StaticFilesStorage"  # noqa: F405
```

## Step 2: secrets

Until now `.env` held the secrets. On a server, give them to the program as files: variables turn up in error reports and in the output of `docker inspect`. If you did the project in D8, `Env.text` can already do that with names such as `SECRET_KEY_FILE`. If not, take it from the solution there.

`deploy/setup.sh` makes them up. You run it once, and nobody ever has to see or type them:

```bash
#!/bin/bash
# Once for each server: make the secrets. It never overwrites any.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -m 700 secrets
password=$(openssl rand -hex 24)
openssl rand -hex 40 > secrets/secret_key
echo "$password" > secrets/database_password
echo "postgresql://emberdesk:$password@db:5432/emberdesk" > secrets/database_url
chmod 644 secrets/*  # nobody gets past the folder, but the app in its container isn't root
echo "Done. Now copy site.env.example to site.env and fill it in."
```

What isn't secret goes into `deploy/site.env`:

```text
# Copy to site.env. The secrets aren't here: setup.sh puts them into files.
SITE_URL=https://desk.example.com
ALLOWED_HOSTS=desk.example.com
EMAIL_HOST=mail.example.com
EMAIL_FROM=Emberdesk <desk@example.com>
```

Add `/deploy/secrets/`, `/deploy/site.env`, `/deploy/backups/`, `/deploy/version` and `/deploy/.lock` to `.gitignore`.

## Step 3: five programs that belong together

`deploy/compose.yaml`:

```yaml
name: emberdesk-live

x-app: &app
  image: emberdesk:${VERSION:?which version?}
  env_file: site.env
  environment:
    SECRET_KEY_FILE: /run/secrets/secret_key
    DATABASE_URL_FILE: /run/secrets/database_url
    FILES_ROOT: /files
  secrets: [secret_key, database_url]
  volumes:
    - files:/files
  tmpfs: /tmp
  read_only: true
  cap_drop: [ALL]
  security_opt: ["no-new-privileges:true"]
  mem_limit: 1g
  stop_grace_period: 20s
  restart: unless-stopped
  logging: &logging
    options: {max-size: 20m, max-file: "5"}
  networks: [front, back]

x-web: &web
  <<: *app
  healthcheck:
    test: ["CMD", "python", "config/alive.py"]
    interval: 10s
    start_period: 60s
    start_interval: 1s

services:
  app-a: *web
  app-b: *web

  worker:
    <<: *app
    command: python manage.py worker
    stop_grace_period: 60s

  tools:  # for deploy.sh: does one thing, then it's gone
    <<: *app
    profiles: [tools]
    restart: "no"
    volumes:
      - files:/files
      - static:/static

  proxy:
    image: caddy:2
    env_file: site.env
    ports: ["80:80", "443:443", "443:443/udp"]
    volumes:
      - ./proxy:/etc/caddy:ro
      - static:/static:ro
      - certificates:/data
    restart: unless-stopped
    logging: *logging
    networks: [front]

  db:
    image: postgres:18-alpine
    environment:
      POSTGRES_USER: emberdesk
      POSTGRES_PASSWORD_FILE: /run/secrets/database_password
    secrets: [database_password]
    volumes:
      - data:/var/lib/postgresql
    shm_size: 256m
    stop_grace_period: 60s
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U emberdesk"]
      interval: 5s
      start_period: 60s
      start_interval: 1s
    restart: unless-stopped
    logging: *logging
    networks: [back]

secrets:
  secret_key: {file: secrets/secret_key}
  database_url: {file: secrets/database_url}
  database_password: {file: secrets/database_password}

volumes:
  data:
  files:
  static:
  certificates:

networks:
  front:
  back:
```

That's long, but most of it is there once and used four times: `&app` gives a block a name, and `<<: *app` puts it in.

| Line | Why |
|---|---|
| `read_only`, `cap_drop`, `no-new-privileges` | somebody who gets in can't change the program or become more than they are |
| `mem_limit` | a mistake in the code may stop one container, but not the whole server |
| `restart: unless-stopped` | it comes back after a crash, and after the server has been restarted |
| `max-size` | logs don't fill the disk. Without it, they do, on some Sunday |
| `networks` | the proxy doesn't reach the database |
| `stop_grace_period` | how long a program may take to finish what it's doing |

There are four server processes with up to 10 connections each. PostgreSQL allows 100, so there's room for a second set during an update.

## Step 4: the front door

`deploy/proxy/Caddyfile`:

```text
{$SITE_URL} {
	encode
	request_body {
		max_size 25MB
	}

	handle_path /static/* {
		root /static
		header Cache-Control "public, max-age=31536000, immutable"
		file_server
	}

	handle {
		reverse_proxy app-a:8000 app-b:8000 {
			lb_policy least_conn
			lb_try_duration 10s
			fail_duration 5s
			header_up X-Request-ID {http.request.uuid}
			health_uri /health/
			health_interval 2s
			health_headers {
				Host {$ALLOWED_HOSTS}
				X-Forwarded-Proto https
			}
		}
	}
}
```

Caddy gets a certificate from Let's Encrypt for your name, and renews it. You don't have to do anything, except to make sure that ports 80 and 443 are open. For `localhost` it makes its own. Your browser doesn't know that one, so it warns you.

The proxy keeps some promises from earlier lessons:

- **D11:** more than 25 MB is refused at the door, before Python hears of it.
- **D13:** who's the visitor? `REMOTE_ADDR` is now always the proxy. Caddy writes the real address into `X-Forwarded-For`, and **throws away what the visitor wrote there**. Uvicorn takes it from there. `--forwarded-allow-ips "*"` believes everybody, and that's only right because nobody but the proxy can reach the port. Never use it on a server that's open to the internet.
- **D16:** Caddy passes live updates on at once.

## Step 5: leaving politely

The proxy asks both apps every two seconds: are you well? D8 gave you `/health/` for this. An update stops one app, starts the new one, and then does the same with the other. In between, the other one does all the work.

It sounds complete, and it nearly is. With `busy.py` from D17 running, one request in 1,642 failed. The proxy had sent it in the very moment in which the app closed. So an app needs a way to say **"I'm about to leave, send me nothing new"**, while it still finishes what it has. In `desk/views.py`, with `from pathlib import Path` and `from tempfile import gettempdir`:

```python
LEAVING = Path(gettempdir(), "leaving")  # deploy.sh makes this file before it stops the server
```

```python
@login_not_required
@never_cache
@require_safe
def health(request):
    """For the proxy and the machine that watches the site: 200 when it can work, 503 when it can't."""
    if LEAVING.exists():
        return JsonResponse({"leaving": True}, status=503)
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"database": "down"}, status=503)
    return JsonResponse({"database": "ok"})
```

If the file is there, the health check says no, and everything else goes on as before. The container itself asks as well, with `config/alive.py`:

```python
"""Asks the server in this container whether it's well. For the health check of the container."""

import http.client
import os

headers = {"Host": os.environ["ALLOWED_HOSTS"].split(",")[0], "X-Forwarded-Proto": "https"}
server = http.client.HTTPConnection("127.0.0.1", 8000, timeout=4)
server.request("GET", "/health/", headers=headers)
answer = server.getresponse()
if answer.status != 200:
    raise SystemExit(f"{answer.status}: {answer.read(500)}")
```

The worker has to leave politely, too. It stopped between two jobs only if there was nothing left to do. In `jobs/worker.py`, `work_off` looks each time:

```python
def work_off(stopped=lambda: False):
    """Do everything that's ready, or as much as there's time for, and say how many jobs that was."""
    done = 0
    while not stopped() and (job := claim()):
        if not job.failed:
            run(job)
        done += 1
    return done
```

And in the command `worker`, the call becomes `work_off(stop.is_set)`.

## Step 6: one command

`deploy/deploy.sh`:

```bash
#!/bin/bash
# deploy.sh VERSION: bring this version online, without a gap. The same command goes back to an older one.
set -euo pipefail
cd "$(dirname "$0")"
exec 9> .lock
flock -n 9 || { echo "Somebody else is deploying right now."; exit 1; }
export VERSION=${1:?which version?}
before=$(cat version 2>/dev/null || echo none)
export COMPOSE_PROGRESS=quiet
tools() { docker compose run --rm -T --no-deps -e PGOPTIONS="-c lock_timeout=2s" tools "$@"; }

docker image inspect "emberdesk:$VERSION" > /dev/null || docker build -t "emberdesk:$VERSION" ..
docker compose up -d --wait db
tools python manage.py check --deploy --fail-level WARNING
tools cp -r static-files/. /static/
tools python manage.py migrate
tools python manage.py createcachetable

mark() { docker compose exec -T "$1" $2 /tmp/leaving 2> /dev/null || true; }
mark app-a "rm -f"  # left over, if the last deploy was interrupted
mark app-b "rm -f"
sleep 3

for app in app-a app-b; do  # one after the other: there's always one that answers
    mark "$app" touch
    sleep 5  # the proxy sends it nothing new, and it finishes what it has
    if ! docker compose up -d --wait --no-deps --force-recreate "$app"; then
        docker compose logs --tail 20 "$app"
        echo "$VERSION doesn't start. Going back to $before."
        [ "$before" = none ] || VERSION=$before docker compose up -d --wait --no-deps app-a app-b
        exit 1
    fi
    sleep 3  # until the proxy has found it again
done
docker compose up -d --no-deps worker proxy
docker compose exec -T proxy caddy reload --config /etc/caddy/Caddyfile 2> /dev/null
echo "$VERSION" > version
echo "$VERSION is online. Before: $before"
```

Read it as a list of things that have gone wrong for somebody:

1. Two people deploy at the same time, and each takes out the app that the other relies on. `flock` lets only one in.
2. The settings are wrong. `check --deploy` says so before anything has changed.
3. A page from the old version asks for its old style sheet. The static files of all versions stay, and thanks to their fingerprints they don't get in each other's way.
4. The migration stops the site. `lock_timeout`, and everything from D17. The old version still runs while it happens, and that's why D17 comes before this lesson.
5. The new version doesn't start. Then one app has tried it, and the other never stopped working.

The first time:

```bash
cd deploy
./setup.sh
cp site.env.example site.env   # and fill it in. At home: https://localhost, and localhost
./deploy.sh 1.0.0
./manage.sh createsuperuser
```

`manage.sh` is a small helper for commands on the real site:

```bash
#!/bin/bash
# manage.sh COMMAND: like manage.py, but on the real site
set -euo pipefail
cd "$(dirname "$0")"
export VERSION=$(cat version)
[ -t 0 ] && terminal=() || terminal=(-T)
docker compose exec "${terminal[@]}" worker python manage.py "$@"
```

Now change something, and bring it online while eight people are clicking. The messages in between are left out:

```text
$ uv run python busy.py deploy/deploy.sh 1.1.0
1.1.0 is online. Before: 1.0.0

The command took 34.3 s. Meanwhile:
  1190 reads, none failed, the slowest took 0.48 s
  1170 writes, none failed, the slowest took 0.31 s
```

And a version that doesn't start:

```text
$ uv run python busy.py deploy/deploy.sh 1.2.0
container emberdesk-live-app-a-1 is unhealthy
1.2.0 doesn't start. Going back to 1.1.0.

The command took 21.0 s. Meanwhile:
   789 reads, none failed, the slowest took 0.42 s
   757 writes, none failed, the slowest took 0.27 s
```

**Going back** is the same command with an older number. It works as long as the old code can live with the new database, and D17 told you how to know that.

> [!TIP]
> To try this at home with `busy.py`, it needs a way to the database. `docker inspect` tells you the address of the `db` container, and on Linux you can connect to it. Give `busy.py` the same settings as the site, and `SITE=https://localhost`.

## Step 7: logs for three in the morning

Something is wrong, and you're half asleep. You want to know: since when? Which page? Everyone, or one person? The logs have to be easy to **search**, so each line becomes a small piece of JSON. `config/logs.py`:

```python
"""One line of JSON for each thing that happens, and a number that ties the lines of one request together."""

import json
import logging
import re
import time
from contextvars import ContextVar
from uuid import uuid4

from asgiref.sync import iscoroutinefunction
from django.utils.decorators import sync_and_async_middleware

log = logging.getLogger("emberdesk.request")
number = ContextVar("number", default=None)


class JsonLine(logging.Formatter):
    def format(self, record):
        line = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "request": number.get(),
            "message": record.getMessage(),
            **getattr(record, "more", {}),
        }
        if record.exc_info:
            line["error"] = self.formatException(record.exc_info)
        return json.dumps(line, ensure_ascii=False, default=str)


@sync_and_async_middleware
def request_log(get_response):
    def begin(request):
        given = request.headers.get("X-Request-ID", "")
        number.set(given if re.fullmatch(r"[\w-]{8,64}", given) else uuid4().hex)
        return time.perf_counter()

    def end(request, response, start):
        response["X-Request-ID"] = number.get()
        match = request.resolver_match
        if match is None or match.route != "health/":
            more = {
                "method": request.method,
                "page": match.route if match else None,
                "status": response.status_code,
                "ms": round(1000 * (time.perf_counter() - start)),
                "address": request.META.get("REMOTE_ADDR"),
            }
            log.info("%(method)s %(page)s: %(status)s in %(ms)s ms", more, extra={"more": more})
        return response

    if iscoroutinefunction(get_response):

        async def middleware(request):
            start = begin(request)
            return end(request, await get_response(request), start)
    else:

        def middleware(request):
            start = begin(request)
            return end(request, get_response(request), start)

    return middleware
```

Each request gets a number from the proxy. It's in every line that belongs to this request, and in the answer to the browser. If a customer sends you the number, you find the whole story with one search.

What isn't in there matters as much: no names, no text from tickets, no addresses with search words. `page` is the pattern, `tickets/<int:pk>/`, as in D15. The visitor's IP address is there because D13 needs it when somebody guesses passwords. It's personal data in many countries, and one more reason why the logs don't live for ever.

`"config.logs.request_log"` goes at the very top of `MIDDLEWARE`. And the end of `settings.py`:

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "line": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"},
        "json": {"()": "config.logs.JsonLine"},
    },
    "handlers": {"line": {"class": "logging.StreamHandler", "formatter": "line" if DEBUG else "json"}},
    "loggers": {
        name: {"handlers": ["line"], "level": "INFO", "propagate": False} for name in ("emberdesk", "jobs")
    },
}
if not DEBUG:
    LOGGING["root"] = {"handlers": ["line"], "level": "WARNING"}
```

Then ask your questions, with `jq` for example:

```bash
export VERSION=$(cat version)
docker compose logs --no-log-prefix app-a app-b | jq -c 'select(.status >= 500)'
docker compose logs --no-log-prefix app-a app-b | jq -c 'select(.ms > 1000) | {time, page, ms}'
```

```json
{"time": "2026-12-24T11:21:23+0000", "level": "INFO", "logger": "emberdesk.request", "request": "b475815b-1184-431c-9724-3c7ebdfc3dd7", "message": "GET board/: 200 in 54 ms", "method": "GET", "page": "board/", "status": 200, "ms": 54, "address": "203.0.113.7"}
```

## Step 8: a backup that has been restored

A backup that nobody has ever restored is only a hope. The file may be empty, or half there, or it needs something that you no longer have. So `deploy/backup.sh` restores each one, every night, into a second database, and compares:

```bash
#!/bin/bash
# Save the database and the files, and prove that the copy can be used.
set -euo pipefail
cd "$(dirname "$0")"
export VERSION=$(cat version)
umask 077
mkdir -p backups
to=backups/$(date -u +%Y-%m-%d-%H%M)
trap 'rm -f "$to".*.part' EXIT
db() { docker compose exec -T db "$@"; }
count() { db psql -U emberdesk -d "$1" -Atc "SELECT count(*), max(id) FROM desk_event WHERE id <= $2"; }

last=$(db psql -U emberdesk -Atc "SELECT coalesce(max(id), 0) FROM desk_event")
db pg_dump -U emberdesk --format=custom emberdesk > "$to.dump.part"
docker compose exec -T worker tar -C /files -c . > "$to.files.tar.part"

db dropdb -U emberdesk --if-exists proof
db createdb -U emberdesk proof
db pg_restore -U emberdesk -d proof --exit-on-error < "$to.dump.part"
real=$(count emberdesk "$last") copy=$(count proof "$last")
db dropdb -U emberdesk proof
[ "$real" = "$copy" ] || { echo "The copy isn't complete: $real, but $copy" >&2; exit 1; }
tar -tf "$to.files.tar.part" > /dev/null

mv "$to.dump.part" "$to.dump"
mv "$to.files.tar.part" "$to.files.tar"
find backups -type f -mtime +30 -delete
echo "$to is good: $(du -ch "$to".* | tail -1 | cut -f1)"
```

It writes to a name with `.part` first, and gives the file its real name only when everything has been checked. So whatever is called `.dump` is good. The database comes before the files: a file without a line in the database does no harm, but a line without its file is a loss.

```text
$ ./backup.sh
backups/2026-12-24-1117 is good: 1.2M
```

And the other direction, `deploy/restore.sh`:

```bash
#!/bin/bash
# restore.sh backups/2027-01-31-0300: go back to that moment. Everything after it is lost.
set -euo pipefail
cd "$(dirname "$0")"
export VERSION=$(cat version)
from=${1:?which backup?}
db() { docker compose exec -T db "$@"; }

old=before_$(date -u +%Y%m%d_%H%M%S)
docker compose stop app-a app-b worker
db psql -qU emberdesk -d postgres -c "ALTER DATABASE emberdesk RENAME TO $old"
db createdb -U emberdesk emberdesk
db pg_restore -U emberdesk -d emberdesk --exit-on-error < "$from.dump"
docker compose run --rm -T --no-deps tools tar -C /files -x < "$from.files.tar"
docker compose up -d --wait app-a app-b worker
echo "Back at $from. The old data is still there as $old. Drop it when you're sure."
```

It doesn't delete anything. The database that you're replacing gets another name. In a panic, people restore the wrong day.

**Now do it.** Not later. Delete all tickets on your practice site, and bring them back:

```text
$ docker compose exec db psql -U emberdesk -Atc "truncate desk_ticket cascade"
$ docker compose exec db psql -U emberdesk -Atc "select count(*) from desk_ticket"
0
$ ./restore.sh backups/2026-12-24-1117
$ docker compose exec db psql -U emberdesk -Atc "select count(*) from desk_ticket"
11582
```

Write down how long it took. That's the answer to "when will it work again?", and you want to know it before anybody asks.

## Step 9: things that happen by themselves

`crontab -e` on the server:

```text
0 3 * * *    /srv/emberdesk/deploy/backup.sh
30 3 * * *   /srv/emberdesk/deploy/manage.sh clean_files
0 7 * * 1-5  /srv/emberdesk/deploy/manage.sh send_summaries
```

The times are those of the server, and most servers are set to UTC.

## Step 10: the server itself

This part happens on a rented server, and it's the only one that you can't practise with `localhost`:

1. **Sign in with a key, not with a password.** `ssh-copy-id` brings your key there. Then set `PasswordAuthentication no` in the settings of `sshd`. Keep a second window open while you try it, so that you can't lock yourself out.
2. **Let it update itself.** On Debian and Ubuntu, that's the package `unattended-upgrades`.
3. **Install Docker** in the way that [its own site](https://docs.docker.com/engine/install/) describes for your system.
4. **Close what you don't need.** Only 22, 80 and 443 have to be open. Ports that Docker opens **go past `ufw`**. Our database opens none, so there's nothing to go past. If your provider has a firewall of its own, use that one as well.
5. **Bring the code there** with `git clone` to `/srv/emberdesk`, and follow Step 6.
6. **When everything has worked for a few days**, raise `SECURE_HSTS_SECONDS` to a year. Browsers will then refuse to open the site without HTTPS, for a whole year, whatever you do.

## Step 11: tests

`desk/tests/test_health.py`:

```python
import tempfile
from pathlib import Path
from unittest import mock

from django.db import OperationalError
from django.test import TestCase

from desk import views


class HealthTests(TestCase):
    def test_well(self):
        self.assertEqual(self.client.get("/health/").status_code, 200)

    def test_no_database(self):
        with mock.patch.object(views.connection, "cursor", side_effect=OperationalError):
            self.assertEqual(self.client.get("/health/").status_code, 503)

    def test_about_to_leave(self):
        with tempfile.TemporaryDirectory() as folder:
            leaving = Path(folder, "leaving")
            with mock.patch.object(views, "LEAVING", leaving):
                self.assertEqual(self.client.get("/health/").status_code, 200)
                leaving.touch()
                self.assertEqual(self.client.get("/health/").status_code, 503)
```

`config/test_logs.py`:

```python
import json
import logging

from django.test import SimpleTestCase, TestCase

from .logs import JsonLine, number


class RequestLogTests(TestCase):
    def test_one_line_for_each_request(self):
        with self.assertLogs("emberdesk.request") as seen:
            answer = self.client.get("/tickets/7/", headers={"X-Request-ID": "0123456789abcdef"})
        self.assertEqual(answer["X-Request-ID"], "0123456789abcdef")
        more = seen.records[0].more
        self.assertEqual((more["page"], more["status"]), ("tickets/<int:pk>/", 302))

    def test_a_strange_number_is_replaced(self):
        answer = self.client.get("/", headers={"X-Request-ID": 'x"} {"level": "fine'})
        self.assertRegex(answer["X-Request-ID"], r"^[0-9a-f]{32}$")

    def test_the_health_check_is_quiet(self):
        with self.assertNoLogs("emberdesk.request"):
            self.client.get("/health/")


class JsonLineTests(SimpleTestCase):
    def test_a_line_stays_one_line(self):
        number.set("abc")
        record = logging.LogRecord("x", logging.ERROR, "", 0, "two\nlines %s", ("ü",), None)
        text = JsonLine().format(record)
        self.assertNotIn("\n", text)
        line = json.loads(text)
        self.assertEqual((line["message"], line["request"]), ("two\nlines ü", "abc"))
```

And one more in `jobs/tests/test_jobs.py`:

```python
def test_a_worker_that_should_stop_leaves_the_rest(self):
    for word in ("one", "two", "three"):
        note.enqueue(word)
    self.assertEqual(worker.work_off(stopped=lambda: len(calls) == 2), 2)
    self.assertEqual(worker.work_off(), 1)
```

```text
$ uv run manage.py test --noinput --settings config.test_settings
Found 99 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
...................................................................................................
----------------------------------------------------------------------
Ran 99 tests in 12.805s

OK
Destroying test database for alias 'default'...
```

## How it works

What happens to one request, from the outside in?

1. The browser connects to port 443. Caddy decrypts, and gives the request a number.
2. Is it for `/static/`? Then Caddy answers itself, and Python hears nothing of it.
3. If not, it goes to the app with fewer open requests, out of those that said "I'm well" two seconds ago.
4. In that container, one of two Uvicorn processes takes it. It learns the visitor's address and that it was HTTPS, and hands it to Django.
5. Django lends a connection from the pool, asks PostgreSQL, and answers. The request leaves one line in the log.

There are two of everything that you replace often, and one of what you don't: the database and the server itself. If the server dies, your site is gone until you've restored the backup on a new one. For a help desk of a small company, half an hour of that every few years is a good deal. Two servers and a database that follows another one cost more than twice as much, and they bring new kinds of mistakes. Know what you've chosen, and write it down.

## Practice

**1.** Why does the deploy change `app-a` first and wait, and not both at once? They'd be ready in half the time.

:::answer
Then there'd be a gap with nobody there. And if the new version doesn't start, both are gone. With one at a time, there's always one that has been working for days.
:::

**2.** `docker compose logs` is empty after an update. Where have the lines gone, and what would you do about it?

:::answer
The logs belong to the container, and a new version is a new container. If you need them for longer, set the `driver` under `logging` to `journald`, so that the system keeps them, or send them to a service that collects logs. Decide how long you'll keep them, too.
:::

**3.** Your server has burnt down. You have the image, the code and last night's backup, on another machine. What's missing?

:::answer
The secrets, and `site.env`. A new password for the database is no problem, and `setup.sh` makes one. A new `SECRET_KEY` signs everybody out and breaks the links for new passwords that are under way. That's bearable, too. Still, keep a copy in your password manager. And you need the backup's own key, if you did the project.
:::

> [!PROJECT]
> **A backup that isn't in the same house.** The backups lie on the server that they should protect you from losing. Send them to another machine each night. That machine mustn't be able to read them, so lock them first, and in such a way that **the server can't open them either**. Somebody who breaks into the server gets today's data, but not that of the last thirty days. And who notices when no backup arrives any more? Not the server, because perhaps it's the server that's broken. Write a small program for the other machine that complains when the newest backup is too old, or much smaller than the one before.

:::hint
With a pair of keys, everybody can lock with the public one, and only the private one opens. `openssl cms -encrypt` can do that, with a certificate that you've made yourself. The private key never goes to the server. The other program should say nothing when all is well, and fail when it isn't: then `cron` sends an email only when there's something to read.
:::

:::solution Project solution
Make the pair on your **own** computer, once. Copy only `backup-cert.pem` to the server, into `deploy/`. Put the key into your password manager:

```bash
openssl req -x509 -newkey rsa:4096 -nodes -keyout backup-key.pem -out backup-cert.pem \
    -subj /CN=backup -days 36500
```

`deploy/night.sh`, which takes the place of `backup.sh` in the crontab:

```bash
#!/bin/bash
# Each night: make a backup, lock it, and send it to another machine.
# night.sh backup@other.example.com:emberdesk/
set -euo pipefail
cd "$(dirname "$0")"
to=${1:?where to?}
./backup.sh
newest=$(ls backups/*.dump | tail -1)
umask 077
for file in "$newest" "${newest%.dump}.files.tar"; do
    openssl cms -encrypt -binary -stream -aes-256-cbc -outform DER -in "$file" -out "$file.locked" backup-cert.pem
done
rsync -a --remove-source-files backups/*.locked "$to"
```

`look_after.py`, for the other machine:

```python
"""For the OTHER machine: is there a new backup, and does it look right?

python look_after.py FOLDER    prints nothing when all is well, and fails with a reason when it isn't
"""

import sys
import time
from pathlib import Path

HOURS, SHRUNK = 26, 0.7


def problem(folder, now):
    for kind in ("dump", "files.tar"):
        files = sorted(folder.glob(f"*.{kind}.locked"))
        if not files:
            return f"There's no {kind} at all"
        newest = files[-1].stat()
        hours = (now - newest.st_mtime) / 3600
        if hours > HOURS:
            return f"The newest {kind} is {hours:.0f} hours old"
        if len(files) > 1 and newest.st_size < SHRUNK * files[-2].stat().st_size:
            return f"The newest {kind} is much smaller than the one before"
    return None


if __name__ == "__main__":
    sys.exit(problem(Path(sys.argv[1]), time.time()))
```

And when you need one of them:

```bash
openssl cms -decrypt -inform DER -binary -inkey backup-key.pem \
    -in 2026-12-24-1119.dump.locked -out 2026-12-24-1119.dump
```

Try that once with the real key. A locked backup without its key is only noise. And the server should be allowed to add files over there, but not to delete any. Otherwise whoever breaks into it deletes your backups first.
:::

## Quick reference

| Task | How |
|---|---|
| Bring a version online, or go back | `./deploy.sh 1.4.0` |
| What's running? | `docker compose ps` |
| Follow the logs | `docker compose logs -f --tail 50 app-a app-b` |
| A command on the real site | `./manage.sh …` |
| SQL on the real site | `docker compose exec db psql -U emberdesk` |
| How much memory? | `docker stats --no-stream` |
| Check the proxy's file | `docker compose exec proxy caddy validate --config /etc/caddy/Caddyfile` |
| Save, and prove it | `./backup.sh` |
| Go back to a night | `./restore.sh backups/2027-01-31-0300` |
| Old images | `docker image prune -a --filter until=720h` |

All `docker compose` commands need to know the version: `export VERSION=$(cat version)`.

## Self-check

**Q1.** What's the difference between "the container is running" and "the container is healthy"?

:::answer
Running means that the process exists. It may hang, or have no database. Healthy means that it has just answered a question. Only the second one says whether it should get visitors.
:::

**Q2.** Why does the migration run before the new code starts, and not after it?

:::answer
The new code needs the new column. The old code doesn't mind it, if the migration was made as in D17. When something is **removed**, it's the other way round: first the code that no longer uses it, and the migration with the next version.
:::

**Q3.** Your colleague stores the backups on the same disk, "because it's a RAID, with two copies of everything". What do you say?

:::answer
A RAID copies mistakes, too, within a millisecond. A deleted table is deleted on both disks. It protects from a broken disk, not from people, bugs or fire.
:::

> [!CHECK]
> You're done with D18 when `busy.py` has said "none failed" during an update, a broken version has gone back by itself, and you've restored a backup with your own hands. That's the end of Part 2: a help desk that's built to last. In Part 3 you'll build four systems with less help. First, Emberdesk becomes a service for many organisations: [D19, teams](/tracks/django/d19-teams).
