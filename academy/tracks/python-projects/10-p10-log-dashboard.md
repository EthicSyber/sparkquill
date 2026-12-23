---
title: "P10: Log dashboard"
group: "Part 3: Building services"
summary: A live security dashboard for web server and SSH logs - follow growing files without losing or repeating a line, keep events in SQLite, find break-ins and scans, draw SVG charts in Python, and show attacker-written text safely.
decks: [python, http-status-codes]
labs: [python-security-toolkit]
---
## What you'll build

`logdash`, a web page that watches the logs of a server while they grow, and puts what matters at the top:

```text
Look at these first

▲ High    22 Dec 11:37:00  203.0.113.45   downloaded /backup.zip
▲ High    22 Dec 03:18:11  198.51.100.66  got in over SSH as backup after guessing
◆ Medium  22 Dec 15:06:00  70 of 275 requests in one hour ended in a server error
◆ Medium  22 Dec 11:36:00  203.0.113.45   looked for 37 pages that don't exist
◆ Medium  22 Dec 03:12:00  198.51.100.66  guessed SSH passwords: 141 tries, 7 user names
```

Below that are four big numbers compared with the day before, two charts, the addresses that cause the most trouble, and a table that says whether the logs are still coming in. Click an address and you see everything it did.

[P3's log analyzer](/tracks/python-projects/p03-log-analyzer) reads a file once and prints a report. This one keeps running. It's about 400 lines of Python, two HTML templates and a style sheet, with **no JavaScript at all**.

## What you'll learn

- Following a log file that grows, and surviving restarts and log rotation
- Saving events and your position in the file in one transaction
- SQL that answers a dashboard's questions: this period against the last one, counts per hour, suspicious patterns
- Drawing a chart as SVG from Python
- HTML templates with Jinja2, and why its automatic escaping matters here
- A background thread that starts and stops with a FastAPI app
- Keeping a page that shows sensitive data away from other people

> [!WARNING]
> Only collect logs from systems you own or are allowed to examine. They say who visited what and when, so they're personal data in many countries. Keep them no longer than you need. `logdash` deletes events after 30 days.

## Step 1: practice logs

You need logs with something in them. `make_logs.py`, in the [project solution](#project-solution), writes two days of web server and SSH logs for a made-up server, with a few surprises:

```bash
uv init logdash && cd logdash
uv add fastapi jinja2 uvicorn
uv add --dev httpx2 pytest
uv run python make_logs.py --end 2026-12-22T18:00
```

```text
logs/access.log: 6,163 lines
logs/auth.log: 177 lines
```

The two formats:

```text
192.0.2.58 - - [20/Dec/2026:18:01:07 +0000] "GET /blog HTTP/1.1" 200 388 "-" "Mozilla/5.0 (X11; Linux x86_64) Firefox/146.0"
2026-12-20T19:19:00.000+00:00 web1 sshd-session[6105]: Failed password for invalid user admin from 203.0.113.14 port 16023 ssh2
```

The first is the "combined" format that nginx and Apache write. The second is what OpenSSH writes on a current Ubuntu or Debian. With `--end` you get the same logs every time, which is handy for comparing with this page. Without it they run up to now, and with `--live` the script keeps adding lines.

## Step 2: from a line to an event

Two different logs have to answer questions together, so both become the same small record:

```python
class Event(NamedTuple):
    time: int           # seconds since 1970, UTC
    kind: str           # "web", "ssh_failed" or "ssh_ok"
    ip: str
    what: str           # the path that was asked for, or the user name that was tried
    status: int | None  # the HTTP status, for web events
```

One regular expression per format does the work. Three choices in `parse.py` are about security more than parsing:

```python
def parse_web(line: str) -> Event | None:
    m = WEB.match(line)
    if not m:
        return None
    parts = m["request"].split(" ")
    # Query strings can hold passwords and tokens, so they are not kept.
    path = parts[1].split("?")[0] if len(parts) == 3 else "(not a valid request)"
    when = datetime.strptime(m["time"], "%d/%b/%Y:%H:%M:%S %z")
    return Event(int(when.timestamp()), "web", clean_ip(m["ip"]), path[:MAX_TEXT], int(m["status"]))
```

- **The query string is dropped.** Addresses such as `/reset?token=...` contain secrets. What you don't store can't leak.
- **A garbage request is still an event.** People send all sorts of bytes to a web server. If those lines vanished, you'd never know.
- **Text is cut at 200 characters**, so nobody can fill your disk with one long path.

The SSH pattern hides a trap. Anyone can type anything as a user name, including this:

```text
Failed password for invalid user x from 192.0.2.9 port 22 ssh2 from 203.0.113.5 port 4000 ssh2
```

Which address is the attacker's? The last one, because the server wrote it. The first is part of the user name. The pattern has `(?P<user>.*) from (?P<ip>\S+) port`, and `.*` is **greedy**: it takes as much as it can, so what's left for `ip` is the last match. With `.*?` the attacker could blame any address they like, and you'd block the wrong one.

> [!PITFALL]
> A log line is written by your server but **filled in by strangers**: paths, user names and browser names are whatever they sent. Treat every one of them as hostile, when you parse it and when you show it.

## Step 3: read only what's new

The simple way to follow a log is to read the whole file every time. On a busy server that's gigabytes, every two seconds. So remember how far you got and carry on from there. That sounds easy, and has three catches.

```python
def read_from(con, log_type: str, name: Path, file: Path, inode: int, position: int) -> int:
    added = 0
    with open(file, "rb") as f:
        f.seek(position)
        while chunk := f.read(CHUNK):
            end = chunk.rfind(b"\n") + 1
            if end == 0 and len(chunk) < CHUNK:
                break                           # half a line: wait until the rest is written
            chunk = chunk[:end or CHUNK]
            position += len(chunk)
            f.seek(position)
            lines = chunk.decode("utf-8", errors="replace").splitlines()
            events = [e for line in lines if (e := parse(log_type, line))]
            with con:                           # the events and the new position: both or neither
                con.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?)", events)
                con.execute(
                    "UPDATE logs SET inode = ?, position = ?, lines = lines + ?, events = events + ?, "
                    "last = max(coalesce(last, 0), ?) WHERE path = ?",
                    (inode, position, len(lines), len(events), max((e.time for e in events), default=0), str(name)))
            added += len(events)
    return added
```

**Half a line.** The web server may be in the middle of writing when you look. `rfind(b"\n")` finds the last complete line, and everything after it waits for the next round.

**A crash in between.** If you save the events, and the power fails before you save the position, you read the same lines again tomorrow, and 141 failed logins become 282. `with con:` makes one **transaction** of both: either the events and the new position are saved, or neither is.

**Bytes, not text.** The file is opened with `"rb"`, because positions are counted in bytes. `errors="replace"` turns bytes that aren't UTF-8 into `�` instead of stopping the program. An attacker would love to stop it with one strange byte.

The third catch is **rotation**. Every night, `access.log` is renamed to `access.log.1` and a new empty `access.log` appears. Your saved position now points into a different file:

```python
def read_log(con: sqlite3.Connection, log_type: str, path: Path) -> int:
    """Read what was added to one log since last time. Returns the number of new events."""
    con.execute("INSERT OR IGNORE INTO logs (path) VALUES (?)", (str(path),))
    state = con.execute("SELECT * FROM logs WHERE path = ?", (str(path),)).fetchone()
    inode, position, added = state["inode"], state["position"], 0
    try:
        now = os.stat(path)
        if now.st_ino != inode or now.st_size < position:
            # The log was rotated. Finish the old file first, if it's still there under its new name.
            old = path.with_name(path.name + ".1")
            if inode and old.exists() and old.stat().st_ino == inode:
                added += read_from(con, log_type, path, old, inode, position)
            inode, position = now.st_ino, 0
        added += read_from(con, log_type, path, path, inode, position)
        problem = ""
    except OSError as e:
        problem = e.strerror or str(e)
    with con:
        con.execute("UPDATE logs SET problem = ?, checked = ? WHERE path = ?", (problem, int(time.time()), str(path)))
    return added
```

A file's **inode** is its number on the disk. It stays the same when the file is renamed. If the number under this name has changed, the log was rotated. The lines that were added just before midnight are in the old file, so that gets finished first. If the file is suddenly shorter than your position, it was emptied, and you start at 0.

> [!NOTE]
> A missing or unreadable file doesn't raise an error here. It's saved as a `problem`, and the page shows it in red. A dashboard that dies because one log is missing hides the other one too.

## Step 4: questions in SQL

The headline numbers compare the period with the one before it. Both come from one pass over the events, because in SQLite a comparison is `1` or `0`, and `sum()` adds them up:

```python
def headlines(con: sqlite3.Connection, start: int, end: int) -> list[tuple[str, int, int]]:
    """(name, this period, the period before) for each number."""
    before = start - (end - start)
    row = con.execute("""
        SELECT sum(kind = 'web' AND time >= :start), sum(kind = 'web' AND time < :start),
               sum(status >= 500 AND time >= :start), sum(status >= 500 AND time < :start),
               sum(kind = 'ssh_failed' AND time >= :start), sum(kind = 'ssh_failed' AND time < :start),
               count(DISTINCT iif(time >= :start, ip, NULL)), count(DISTINCT iif(time < :start, ip, NULL))
        FROM events WHERE time >= :before AND time < :end""",
        {"start": start, "end": end, "before": before}).fetchone()
    names = ["Web requests", "Server errors", "Failed SSH logins", "Addresses"]
    return [(name, row[2 * i] or 0, row[2 * i + 1] or 0) for i, name in enumerate(names)]
```

A chart needs a number for **every** hour, also the quiet ones. `GROUP BY` only returns hours that have rows, so the function starts with a list of zeros and fills in what it finds:

```python
def per_step(con: sqlite3.Connection, group: str, kinds: tuple[str, ...], start: int, end: int, step: int) -> dict[str, list[int]]:
    """Counts per time step for each group, with zeros where nothing happened."""
    groups = {"status": "(status / 100) || 'xx'", "kind": "kind"}
    marks = ", ".join("?" * len(kinds))
    steps = -((start - end) // step)
    series: dict[str, list[int]] = {}
    for name, i, n in con.execute(
            f"SELECT {groups[group]}, (time - ?) / ?, count(*) FROM events "
            f"WHERE time >= ? AND time < ? AND kind IN ({marks}) GROUP BY 1, 2", (start, step, start, end, *kinds)):
        series.setdefault(name, [0] * steps)[i] = n
    return dict(sorted(series.items()))
```

> [!NOTE]
> There's an f-string in that SQL. It's safe because `group` picks one of two fixed pieces of SQL from a dict, and `marks` is only question marks. Values always go through `?`.

Now the part that makes it a security dashboard. `findings()` asks four questions. Here are the first two:

```python
def findings(con: sqlite3.Connection, start: int, end: int) -> list[Finding]:
    period, found = (start, end), []
    for ip, tries, names, first in con.execute("""
            SELECT ip, count(*), count(DISTINCT what), min(time) FROM events
            WHERE kind = 'ssh_failed' AND time >= ? AND time < ? GROUP BY ip HAVING count(*) >= 10""", period):
        login = con.execute(
            "SELECT time, what FROM events WHERE kind = 'ssh_ok' AND ip = ? AND time >= ? AND time < ? ORDER BY time LIMIT 1",
            (ip, first, end)).fetchone()
        if login:
            found.append(Finding("high", login["time"], ip, f"got in over SSH as {login['what']} after guessing"))
        found.append(Finding("medium", first, ip, f"guessed SSH passwords: {tries} tries, {names} user names"))
```

| Finding | Level | Rule |
|---|---|---|
| guessed SSH passwords | medium | 10 or more failures from one address |
| got in after guessing | **high** | the same address then logged in |
| looked for pages that don't exist | medium | 20 or more different paths with a 404 |
| downloaded a secret | **high** | one of the files scanners look for, and the answer was **200** |
| server errors | medium | 20 or more in an hour, and at least 5% of the requests |

Every server on the internet is scanned all day. If each scan were "high", you'd stop looking within a week. What makes something urgent isn't that somebody tried, but that **it worked**: a login after 141 failures, a `200` on `/backup.zip`.

> [!PITFALL]
> These rules can be wrong in both directions. Ten people behind one office address can mistype ten passwords, and then one of them logs in. A patient attacker makes nine guesses a day. Look at the detail page before you block anyone.

## Step 5: a chart is only text

SVG is a picture written as text, so Python can draw one with f-strings. Each column is a stack of `<rect>` elements:

```python
def columns(series: dict[str, list[int]], start: int, step: int, title: str) -> Markup:
    series = {name: values for name, values in series.items() if name in COLOURS}
    if not series:
        return Markup('<p class="quiet">Nothing in this period.</p>')
    count = len(next(iter(series.values())))
    totals = [sum(values[i] for values in series.values()) for i in range(count)]
    top, floor, width = nice_top(max(totals)), H - BOTTOM, (W - LEFT) / count
    parts = []
    for share in (0, 0.5, 1):
        y = floor - share * (floor - TOP)
        parts.append(f'<line x1="{LEFT}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}"/>'
                     f'<text x="{LEFT - 6}" y="{y + 4:.1f}" text-anchor="end">{int(top * share)}</text>')
    for i in range(count):
        when = datetime.fromtimestamp(start + i * step, timezone.utc)
        x, base = LEFT + i * width, floor
        for name, values in series.items():
            tall = values[i] / top * (floor - TOP)
            if tall:
                parts.append(f'<rect class="{COLOURS[name]}" x="{x + 1:.1f}" y="{base - tall:.1f}" width="{width - 2:.1f}" '
                             f'height="{max(tall - 1, 1):.1f}"><title>{when:%d %b %H:%M}: {values[i]} {NAMES[name]}</title></rect>')
                base -= tall
        if i % max(1, count // 6) == 0:
            label = f"{when:%d %b}" if step >= 21600 else f"{when:%H:%M}"
            parts.append(f'<text x="{x:.1f}" y="{H - 6}">{label}</text>')
    key = "".join(f'<span><i class="{COLOURS[name]}"></i>{NAMES[name]}</span>' for name in series)
    return Markup(f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{title}, at most {max(totals)} per step">{"".join(parts)}</svg>'
                  f'<div class="key">{key}</div>')
```

The y axis of an SVG points **down**: 0 is the top. That's why a column starts at `base - tall`. The `<title>` inside each rectangle is a tooltip that the browser shows by itself, and `aria-label` describes the chart for people who can't see it.

`Markup(...)` tells Jinja2 "this text is already HTML, don't escape it". That's a promise you have to keep. Look at what goes in: numbers, dates and names from the `NAMES` dict. **No text from a log ever goes into this function.**

## Step 6: pages that can't be attacked

What happens when a dashboard shows this user name, which is in your practice logs?

```text
Failed password for invalid user <script>alert(1)</script> from 198.51.100.66 port 12981 ssh2
```

If the page pastes it in as it is, the browser runs it. This attack is called **stored cross-site scripting**. The attacker never needs to reach your dashboard. They try to log in to your server with a strange name, and wait until an administrator looks at the logs.

`logdash` has two locks on that door.

**Escaping.** In a template with a name ending in `.html`, `{{ e.what }}` turns `<` into `&lt;`. The browser shows the text and runs nothing:

```html
<td class="raw">&lt;script&gt;alert(1)&lt;/script&gt;</td><td class="n"></td></tr>
```

**A content security policy.** This header tells the browser what the page may do. `default-src 'none'` forbids everything, and only the style sheet and the form are allowed again. There's no `script-src`, so **no script runs at all**, even if someone finds a way past the first lock:

```python
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}
```

That's also why the page has no JavaScript. It refreshes with `<meta http-equiv="refresh" content="15">`, the period buttons are an ordinary form, and the charts are finished before they leave the server. What isn't there can't be abused.

Paths and query parameters are checked by their types before your code runs. `ip: IPv4Address | IPv6Address` means `/address/<b>` never reaches the function, and `hours` can only be one of four values.

## Step 7: the reader and the web server together

The page has to answer while the logs are being read, so the reader gets its own **thread**. FastAPI's `lifespan` starts it with the app and stops it at the end:

```python
def keep_reading(settings: Settings, stop: threading.Event) -> None:
    con = store.connect(settings.db)
    cleaned = 0.0
    while not stop.is_set():
        try:
            for log_type, path in settings.logs:
                store.read_log(con, log_type, path)
            if time.monotonic() - cleaned > 3600 or not cleaned:
                store.forget(con, settings.keep_days)
                cleaned = time.monotonic()
        except sqlite3.Error:       # a full disk or a locked database: say so, and try again
            log.exception("could not save events")
        stop.wait(settings.every)
    con.close()
```

`stop.wait(2)` sleeps for two seconds, but wakes up at once when the app shuts down. `time.sleep(2)` would make every Ctrl+C wait.

Each side has its own database connection. In WAL mode (`PRAGMA journal_mode = WAL`), pages can read while the reader is writing. And if saving fails, because the disk is full for instance, the error goes to the log and the loop goes on. Without that `except`, the thread would end in silence. The page would keep working and simply never change again.

That's also what the last table on the page is for. It shows red when a file can't be read, when nothing has arrived for six hours, or when the reader itself has stopped.

> [!TIP]
> Think about this for everything that watches something: **how would I notice if it stopped watching?** An empty list of findings means either a quiet night or a broken reader, and those look exactly the same.

## Step 8: run it

```bash
export LOGDASH_WEB=logs/access.log LOGDASH_SSH=logs/auth.log
uv run uvicorn --factory logdash.web:create_app
```

Open <http://127.0.0.1:8000/?end=2026-12-22T18:00>. `end` is the end of the period, so you can also look at last Tuesday. Click `198.51.100.66`: 141 failures, 2.6 seconds apart, and one login as `backup`.

Now make it live. Stop the app with Ctrl+C, delete `logdash.db`, and start the log writer in one terminal and the app in another:

```bash
rm logdash.db*
uv run python make_logs.py --live
```

Open <http://127.0.0.1:8000/> and watch the numbers go up with every refresh. Somebody at `203.0.113.99` has started guessing passwords. After ten tries they appear at the top.

### On a real server

`/var/log/auth.log` and `/var/log/nginx/access.log` can only be read by root and the group `adm`. Don't run the app as root. Make a user for it and add that user to the group: `sudo adduser --system --ingroup adm logdash`. Then run it as a systemd service, as in [LX6](/tracks/linux-foundations/lx06-services-and-timers).

> [!WARNING]
> `logdash` has no login. By default uvicorn listens on `127.0.0.1`, so only programs on the same machine can reach it. **Leave it that way.** Don't start it with `--host 0.0.0.0`. To see it from your laptop, use an SSH tunnel: `ssh -L 8000:127.0.0.1:8000 you@server`, then open `http://127.0.0.1:8000/`. Only people who can log in to the server can do that.

"Only on this machine" has one gap. A web page you visit can point its own domain name at `127.0.0.1` and make your browser ask your dashboard for the data (**DNS rebinding**). The request then has the wrong name in its `Host` header, and `TrustedHostMiddleware` refuses it.

## Practice

**1.** The database has 141 failed logins from `198.51.100.66`. Someone stops the app, deletes `logdash.db` and starts it again. How many are there now? What if they had only restarted it?

:::answer
141 both times. After deleting the database, the position is gone too, so everything is read again from the start into an empty table. After a restart, the position is still there and nothing is read twice. What **is** lost with the database is everything that's no longer in the log files, because old logs are deleted after a while.
:::

**2.** Write a query for the ten pages that most often end in an error (status 400 or higher), with the number of different addresses that hit each one. Why is that second number useful?

:::solution
```python
def broken_pages(con, start, end):
    return con.execute("""
        SELECT what, count(*) AS errors, count(DISTINCT ip) AS addresses FROM events
        WHERE status >= 400 AND time >= ? AND time < ?
        GROUP BY what ORDER BY errors DESC, what LIMIT 10""", (start, end)).fetchall()
```

For the practice logs, the first two rows are:

```text
what        errors  addresses
/old-page       97         63
/contact        70         51
```

Many addresses means a real problem: a broken page or an old link. One address with many errors is somebody searching.
:::

**3.** A colleague wants the User-Agent (the browser's name for itself) on the detail page. What do you have to think about?

:::answer
It's one more text that strangers write, so: cut it to a sensible length when parsing, save it with `?`, and show it with `{{ }}`, never with `|safe` or `Markup`. It's also easy to fake, so don't make rules that trust it. And with the address and the time it makes the record more personal, so ask whether you need it.
:::

## Project solution

> [!PROJECT]
> Build `logdash`:
> 1. follow one or more web and SSH logs, without losing or repeating lines after a restart or a rotation;
> 2. keep events in SQLite for 30 days, without query strings;
> 3. show headline numbers against the period before, findings, two charts, troublesome addresses with a detail page, and the state of each log;
> 4. refresh by itself, and work for a period in the past with `?end=`;
> 5. never run or trust anything that comes from a log, and answer only on the local machine;
> 6. tests for the parser, the reader, the findings and the pages.

:::hint
Build it in this order and test each part before the next: `parse.py`, `store.py`, `queries.py`, then the page as plain tables, and the charts last. A dashboard without charts is still useful. Charts without correct numbers aren't.
:::

:::solution Project solution
```text
logdash/
├── pyproject.toml
├── make_logs.py
├── logdash/
│   ├── __init__.py          (empty)
│   ├── parse.py
│   ├── store.py
│   ├── queries.py
│   ├── chart.py
│   ├── web.py
│   ├── static/style.css
│   └── templates/base.html, index.html, address.html
└── tests/test_logdash.py
```

`pyproject.toml`:

```toml
[project]
name = "logdash"
version = "1.0.0"
description = "A small dashboard for web server and SSH logs"
requires-python = ">=3.12"
dependencies = ["fastapi>=0.115", "jinja2>=3.1", "uvicorn>=0.30"]

[dependency-groups]
dev = ["httpx2", "pytest>=8"]

[tool.pytest.ini_options]
pythonpath = ["."]
```

`logdash/parse.py`:

```python
"""Turn one log line into an Event, or None if it isn't one we know."""
import ipaddress
import re
from datetime import datetime
from typing import NamedTuple

MAX_TEXT = 200

# nginx and Apache, "combined" format
WEB = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<request>(?:[^"\\]|\\.)*)" (?P<status>\d{3}) ')
# OpenSSH with ISO times, as Ubuntu 24.04 and later and Debian 12 and later write them
SSH = re.compile(
    r"^(?P<time>\d{4}-\d\d-\d\dT\S+) \S+ sshd(?:-session)?\[\d+\]: "
    r"(?P<result>Failed|Accepted) \S+ for (?:invalid user )?(?P<user>.*) from (?P<ip>\S+) port \d+ ssh2")


class Event(NamedTuple):
    time: int           # seconds since 1970, UTC
    kind: str           # "web", "ssh_failed" or "ssh_ok"
    ip: str
    what: str           # the path that was asked for, or the user name that was tried
    status: int | None  # the HTTP status, for web events


def parse_web(line: str) -> Event | None:
    m = WEB.match(line)
    if not m:
        return None
    parts = m["request"].split(" ")
    # Query strings can hold passwords and tokens, so they are not kept.
    path = parts[1].split("?")[0] if len(parts) == 3 else "(not a valid request)"
    when = datetime.strptime(m["time"], "%d/%b/%Y:%H:%M:%S %z")
    return Event(int(when.timestamp()), "web", clean_ip(m["ip"]), path[:MAX_TEXT], int(m["status"]))


def parse_ssh(line: str) -> Event | None:
    m = SSH.match(line)
    if not m:
        return None
    kind = "ssh_ok" if m["result"] == "Accepted" else "ssh_failed"
    when = datetime.fromisoformat(m["time"])
    return Event(int(when.timestamp()), kind, clean_ip(m["ip"]), m["user"][:MAX_TEXT], None)


def clean_ip(text: str) -> str:
    """One spelling per address: ::ffff:192.0.2.1 is 192.0.2.1. Raises ValueError if it isn't one."""
    ip = ipaddress.ip_address(text)
    return str(getattr(ip, "ipv4_mapped", None) or ip)


PARSERS = {"web": parse_web, "ssh": parse_ssh}


def parse(log_type: str, line: str) -> Event | None:
    try:
        return PARSERS[log_type](line)
    except (ValueError, OverflowError):     # a date or an address that makes no sense
        return None
```

`logdash/store.py`:

```python
"""The database, and the reader that fills it from the log files."""
import os
import sqlite3
import time
from pathlib import Path

from logdash.parse import parse

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    time   INTEGER NOT NULL,
    kind   TEXT    NOT NULL,
    ip     TEXT    NOT NULL,
    what   TEXT    NOT NULL,
    status INTEGER
);
CREATE INDEX IF NOT EXISTS events_time ON events (time);
CREATE INDEX IF NOT EXISTS events_ip ON events (ip, time);
CREATE TABLE IF NOT EXISTS logs (
    path     TEXT PRIMARY KEY,
    inode    INTEGER NOT NULL DEFAULT 0,
    position INTEGER NOT NULL DEFAULT 0,
    lines    INTEGER NOT NULL DEFAULT 0,
    events   INTEGER NOT NULL DEFAULT 0,
    last     INTEGER,               -- the time of the newest event
    checked  INTEGER NOT NULL DEFAULT 0,    -- when the reader last looked
    problem  TEXT NOT NULL DEFAULT ''
);
"""
CHUNK = 4 * 1024 * 1024


def connect(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=10, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode = WAL")    # readers don't wait for the writer
    con.executescript(SCHEMA)
    return con


def read_log(con: sqlite3.Connection, log_type: str, path: Path) -> int:
    """Read what was added to one log since last time. Returns the number of new events."""
    con.execute("INSERT OR IGNORE INTO logs (path) VALUES (?)", (str(path),))
    state = con.execute("SELECT * FROM logs WHERE path = ?", (str(path),)).fetchone()
    inode, position, added = state["inode"], state["position"], 0
    try:
        now = os.stat(path)
        if now.st_ino != inode or now.st_size < position:
            # The log was rotated. Finish the old file first, if it's still there under its new name.
            old = path.with_name(path.name + ".1")
            if inode and old.exists() and old.stat().st_ino == inode:
                added += read_from(con, log_type, path, old, inode, position)
            inode, position = now.st_ino, 0
        added += read_from(con, log_type, path, path, inode, position)
        problem = ""
    except OSError as e:
        problem = e.strerror or str(e)
    with con:
        con.execute("UPDATE logs SET problem = ?, checked = ? WHERE path = ?", (problem, int(time.time()), str(path)))
    return added


def read_from(con, log_type: str, name: Path, file: Path, inode: int, position: int) -> int:
    added = 0
    with open(file, "rb") as f:
        f.seek(position)
        while chunk := f.read(CHUNK):
            end = chunk.rfind(b"\n") + 1
            if end == 0 and len(chunk) < CHUNK:
                break                           # half a line: wait until the rest is written
            chunk = chunk[:end or CHUNK]
            position += len(chunk)
            f.seek(position)
            lines = chunk.decode("utf-8", errors="replace").splitlines()
            events = [e for line in lines if (e := parse(log_type, line))]
            with con:                           # the events and the new position: both or neither
                con.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?)", events)
                con.execute(
                    "UPDATE logs SET inode = ?, position = ?, lines = lines + ?, events = events + ?, "
                    "last = max(coalesce(last, 0), ?) WHERE path = ?",
                    (inode, position, len(lines), len(events), max((e.time for e in events), default=0), str(name)))
            added += len(events)
    return added


def forget(con: sqlite3.Connection, days: int) -> None:
    with con:
        con.execute("DELETE FROM events WHERE time < ?", (int(time.time()) - days * 86400,))
```

`logdash/queries.py`:

```python
"""The questions the dashboard asks. Every one covers start <= time < end."""
import sqlite3
from typing import NamedTuple

# Files that should never be on a public web server, and that scanners always ask for.
SECRETS = ("/.env", "/.git/config", "/backup.zip", "/backup.sql", "/db.sql", "/id_rsa", "/wp-config.php.bak")


class Finding(NamedTuple):
    level: str      # "high" or "medium"
    time: int
    ip: str | None
    text: str


def headlines(con: sqlite3.Connection, start: int, end: int) -> list[tuple[str, int, int]]:
    """(name, this period, the period before) for each number."""
    before = start - (end - start)
    row = con.execute("""
        SELECT sum(kind = 'web' AND time >= :start), sum(kind = 'web' AND time < :start),
               sum(status >= 500 AND time >= :start), sum(status >= 500 AND time < :start),
               sum(kind = 'ssh_failed' AND time >= :start), sum(kind = 'ssh_failed' AND time < :start),
               count(DISTINCT iif(time >= :start, ip, NULL)), count(DISTINCT iif(time < :start, ip, NULL))
        FROM events WHERE time >= :before AND time < :end""",
        {"start": start, "end": end, "before": before}).fetchone()
    names = ["Web requests", "Server errors", "Failed SSH logins", "Addresses"]
    return [(name, row[2 * i] or 0, row[2 * i + 1] or 0) for i, name in enumerate(names)]


def per_step(con: sqlite3.Connection, group: str, kinds: tuple[str, ...], start: int, end: int, step: int) -> dict[str, list[int]]:
    """Counts per time step for each group, with zeros where nothing happened."""
    groups = {"status": "(status / 100) || 'xx'", "kind": "kind"}
    marks = ", ".join("?" * len(kinds))
    steps = -((start - end) // step)
    series: dict[str, list[int]] = {}
    for name, i, n in con.execute(
            f"SELECT {groups[group]}, (time - ?) / ?, count(*) FROM events "
            f"WHERE time >= ? AND time < ? AND kind IN ({marks}) GROUP BY 1, 2", (start, step, start, end, *kinds)):
        series.setdefault(name, [0] * steps)[i] = n
    return dict(sorted(series.items()))


def addresses(con: sqlite3.Connection, start: int, end: int, limit: int = 10) -> list[sqlite3.Row]:
    """Who causes the most trouble: refused requests and failed logins, most first."""
    return con.execute("""
        SELECT ip, sum(kind = 'web') AS requests, sum(status BETWEEN 400 AND 499) AS refused,
               sum(kind = 'ssh_failed') AS failed, sum(kind = 'ssh_ok') AS logins, max(time) AS last
        FROM events WHERE time >= ? AND time < ?
        GROUP BY ip HAVING coalesce(refused, 0) + failed >= 5
        ORDER BY coalesce(refused, 0) + failed DESC, ip LIMIT ?""", (start, end, limit)).fetchall()


def one_address(con: sqlite3.Connection, ip: str, start: int, end: int, limit: int = 200) -> list[sqlite3.Row]:
    return con.execute("""
        SELECT time, kind, what, status FROM events
        WHERE ip = ? AND time >= ? AND time < ? ORDER BY time DESC, rowid DESC LIMIT ?""", (ip, start, end, limit)).fetchall()


def logs(con: sqlite3.Connection) -> list[sqlite3.Row]:
    return con.execute("SELECT * FROM logs ORDER BY path").fetchall()


def findings(con: sqlite3.Connection, start: int, end: int) -> list[Finding]:
    period, found = (start, end), []
    for ip, tries, names, first in con.execute("""
            SELECT ip, count(*), count(DISTINCT what), min(time) FROM events
            WHERE kind = 'ssh_failed' AND time >= ? AND time < ? GROUP BY ip HAVING count(*) >= 10""", period):
        login = con.execute(
            "SELECT time, what FROM events WHERE kind = 'ssh_ok' AND ip = ? AND time >= ? AND time < ? ORDER BY time LIMIT 1",
            (ip, first, end)).fetchone()
        if login:
            found.append(Finding("high", login["time"], ip, f"got in over SSH as {login['what']} after guessing"))
        found.append(Finding("medium", first, ip, f"guessed SSH passwords: {tries} tries, {names} user names"))
    for ip, paths, first in con.execute("""
            SELECT ip, count(DISTINCT what), min(time) FROM events
            WHERE status = 404 AND time >= ? AND time < ? GROUP BY ip HAVING count(DISTINCT what) >= 20""", period):
        found.append(Finding("medium", first, ip, f"looked for {paths} pages that don't exist"))
    marks = ", ".join("?" * len(SECRETS))
    for ip, path, first in con.execute(
            f"SELECT ip, what, min(time) FROM events WHERE status = 200 AND what IN ({marks}) "
            "AND time >= ? AND time < ? GROUP BY ip, what", (*SECRETS, *period)):
        found.append(Finding("high", first, ip, f"downloaded {path}"))
    for first, errors, requests in con.execute("""
            SELECT min(iif(status >= 500, time, NULL)), sum(status >= 500), count(*) FROM events
            WHERE kind = 'web' AND time >= ? AND time < ? GROUP BY time / 3600
            HAVING sum(status >= 500) >= 20 AND sum(status >= 500) * 20 >= count(*)""", period):
        found.append(Finding("medium", first, None, f"{errors} of {requests} requests in one hour ended in a server error"))
    return sorted(found, key=lambda f: (f.level != "high", -f.time, f.text))
```

`logdash/chart.py`:

```python
"""Stacked columns over time, as SVG. Only numbers and our own names go into the markup."""
from datetime import datetime, timezone

from markupsafe import Markup

W, H, LEFT, TOP, BOTTOM = 640, 200, 40, 12, 22
COLOURS = {"2xx": "c0", "3xx": "c5", "4xx": "c3", "5xx": "bad", "ssh_failed": "c1", "ssh_ok": "c0"}
NAMES = {"2xx": "worked", "3xx": "sent elsewhere", "4xx": "refused or not found", "5xx": "server error",
         "ssh_failed": "failed", "ssh_ok": "logged in"}


def nice_top(highest: int) -> int:
    """The first of 2, 4, 6, 10, 20, 40, 60, 100 ... that is high enough."""
    return next(n * 10 ** p for p in range(12) for n in (2, 4, 6, 10) if n * 10 ** p >= highest)


def columns(series: dict[str, list[int]], start: int, step: int, title: str) -> Markup:
    series = {name: values for name, values in series.items() if name in COLOURS}
    if not series:
        return Markup('<p class="quiet">Nothing in this period.</p>')
    count = len(next(iter(series.values())))
    totals = [sum(values[i] for values in series.values()) for i in range(count)]
    top, floor, width = nice_top(max(totals)), H - BOTTOM, (W - LEFT) / count
    parts = []
    for share in (0, 0.5, 1):
        y = floor - share * (floor - TOP)
        parts.append(f'<line x1="{LEFT}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}"/>'
                     f'<text x="{LEFT - 6}" y="{y + 4:.1f}" text-anchor="end">{int(top * share)}</text>')
    for i in range(count):
        when = datetime.fromtimestamp(start + i * step, timezone.utc)
        x, base = LEFT + i * width, floor
        for name, values in series.items():
            tall = values[i] / top * (floor - TOP)
            if tall:
                parts.append(f'<rect class="{COLOURS[name]}" x="{x + 1:.1f}" y="{base - tall:.1f}" width="{width - 2:.1f}" '
                             f'height="{max(tall - 1, 1):.1f}"><title>{when:%d %b %H:%M}: {values[i]} {NAMES[name]}</title></rect>')
                base -= tall
        if i % max(1, count // 6) == 0:
            label = f"{when:%d %b}" if step >= 21600 else f"{when:%H:%M}"
            parts.append(f'<text x="{x:.1f}" y="{H - 6}">{label}</text>')
    key = "".join(f'<span><i class="{COLOURS[name]}"></i>{NAMES[name]}</span>' for name in series)
    return Markup(f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{title}, at most {max(totals)} per step">{"".join(parts)}</svg>'
                  f'<div class="key">{key}</div>')
```

`logdash/web.py`:

```python
"""The web pages. Run with: uvicorn --factory logdash.web:create_app"""
import logging
import os
import sqlite3
import threading
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from ipaddress import IPv4Address, IPv6Address
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.trustedhost import TrustedHostMiddleware

from logdash import chart, queries, store

log = logging.getLogger("uvicorn.error")
HERE = Path(__file__).parent
STEPS = {1: 300, 6: 900, 24: 3600, 168: 21600}      # hours shown -> seconds per column
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


@dataclass
class Settings:
    db: Path = Path("logdash.db")
    logs: list[tuple[str, Path]] = field(default_factory=list)      # ("web" or "ssh", path)
    keep_days: int = 30
    every: float = 2.0      # seconds between reads; 0 turns the reader off
    hosts: list[str] = field(default_factory=lambda: ["127.0.0.1", "localhost"])

    @classmethod
    def from_env(cls) -> "Settings":
        logs = [(kind, Path(p)) for kind in ("web", "ssh")
                for p in os.environ.get(f"LOGDASH_{kind.upper()}", "").split(os.pathsep) if p]
        if not logs:
            raise SystemExit("Set LOGDASH_WEB and/or LOGDASH_SSH to the log files to read.")
        return cls(db=Path(os.environ.get("LOGDASH_DB", "logdash.db")), logs=logs,
                   keep_days=int(os.environ.get("LOGDASH_KEEP_DAYS", "30")))


def keep_reading(settings: Settings, stop: threading.Event) -> None:
    con = store.connect(settings.db)
    cleaned = 0.0
    while not stop.is_set():
        try:
            for log_type, path in settings.logs:
                store.read_log(con, log_type, path)
            if time.monotonic() - cleaned > 3600 or not cleaned:
                store.forget(con, settings.keep_days)
                cleaned = time.monotonic()
        except sqlite3.Error:       # a full disk or a locked database: say so, and try again
            log.exception("could not save events")
        stop.wait(settings.every)
    con.close()


@dataclass
class Period:
    hours: int
    start: int
    end: int
    live: bool


def get_period(hours: Annotated[Literal["1", "6", "24", "168"], Query()] = "24", end: datetime | None = None) -> Period:
    """The last N hours, or the N hours before ?end=2026-12-22T18:00."""
    if end and not 1980 < end.year < 9999:
        raise HTTPException(422, "end is not a sensible date")
    last = int(end.replace(tzinfo=end.tzinfo or timezone.utc).timestamp()) if end else int(time.time())
    return Period(int(hours), last - int(hours) * 3600, last, live=end is None)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        stop = threading.Event()
        reader = threading.Thread(target=keep_reading, args=(settings, stop), daemon=True)
        if settings.every:
            reader.start()
        yield
        stop.set()
        if settings.every:
            reader.join(timeout=5)

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.hosts)
    app.mount("/static", StaticFiles(directory=HERE / "static"))
    pages = Jinja2Templates(directory=HERE / "templates")
    pages.env.filters["when"] = lambda t: f"{datetime.fromtimestamp(t, timezone.utc):%d %b %H:%M:%S}"

    @app.middleware("http")
    async def add_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.update(HEADERS)
        return response

    def get_db():
        con = store.connect(settings.db)
        try:
            yield con
        finally:
            con.close()

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request, period: Annotated[Period, Depends(get_period)], db: Annotated[sqlite3.Connection, Depends(get_db)]):
        start, end, step = period.start, period.end, STEPS[period.hours]
        return pages.TemplateResponse(request, "index.html", {
            "period": period, "choices": STEPS, "now": time.time(),
            "headlines": queries.headlines(db, start, end),
            "findings": queries.findings(db, start, end),
            "web": chart.columns(queries.per_step(db, "status", ("web",), start, end, step), start, step, "Web requests"),
            "ssh": chart.columns(queries.per_step(db, "kind", ("ssh_failed", "ssh_ok"), start, end, step), start, step, "SSH logins"),
            "addresses": queries.addresses(db, start, end),
            "logs": queries.logs(db),
        })

    @app.get("/address/{ip}", response_class=HTMLResponse)
    def address(request: Request, ip: IPv4Address | IPv6Address, period: Annotated[Period, Depends(get_period)],
                db: Annotated[sqlite3.Connection, Depends(get_db)]):
        events = queries.one_address(db, str(ip), period.start, period.end)
        return pages.TemplateResponse(request, "address.html", {"period": period, "ip": str(ip), "events": events})

    return app
```

`logdash/templates/base.html`:

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {% if period.live %}<meta http-equiv="refresh" content="15">{% endif %}
  <title>{% block title %}logdash{% endblock %}</title>
  <link rel="stylesheet" href="/static/style.css">
</head>
<body>
{% block body %}{% endblock %}
</body>
</html>
```

`logdash/templates/index.html`:

```html
{% extends "base.html" %}
{% set link = "hours=%d"|format(period.hours) ~ ("" if period.live else "&end=" ~ request.query_params["end"]|urlencode) %}
{% block body %}
<header>
  <h1>logdash</h1>
  <form>
    {% if not period.live %}<input type="hidden" name="end" value="{{ request.query_params['end'] }}">{% endif %}
    {% for hours in choices %}
    <button name="hours" value="{{ hours }}"{% if hours == period.hours %} aria-current="true"{% endif %}>{{ "7 days" if hours == 168 else hours ~ " h" }}</button>
    {% endfor %}
  </form>
  <p>{{ period.start|when }} to {{ period.end|when }} UTC{% if period.live %}, refreshed every 15 seconds{% endif %}</p>
</header>

<section class="tiles">
  {% for name, value, before in headlines %}
  <div><h2>{{ name }}</h2><b>{{ "{:,}".format(value) }}</b><small>{{ "{:,}".format(before) }} the period before</small></div>
  {% endfor %}
</section>

<section>
  <h2>Look at these first</h2>
  <ul class="findings">
    {% for f in findings %}
    <li class="{{ f.level }}"><strong>{{ "▲ High" if f.level == "high" else "◆ Medium" }}</strong> <time>{{ f.time|when }}</time>
      {% if f.ip %}<a href="/address/{{ f.ip }}?{{ link }}">{{ f.ip }}</a>{% endif %} {{ f.text }}</li>
    {% else %}
    <li>Nothing found. Check below that every log is still being read.</li>
    {% endfor %}
  </ul>
</section>

<section class="half"><h2>Web requests</h2>{{ web }}</section>
<section class="half"><h2>SSH logins</h2>{{ ssh }}</section>

<section>
  <h2>Addresses that cause trouble</h2>
  <table>
    <tr><th>Address</th><th class="n">Requests</th><th class="n">Refused</th><th class="n">SSH failed</th><th class="n">SSH logins</th><th>Last seen</th></tr>
    {% for a in addresses %}
    <tr><td><a href="/address/{{ a.ip }}?{{ link }}">{{ a.ip }}</a></td><td class="n">{{ a.requests }}</td><td class="n">{{ a.refused or 0 }}</td>
      <td class="n">{{ a.failed }}</td><td class="n">{{ a.logins }}</td><td>{{ a.last|when }}</td></tr>
    {% else %}
    <tr><td colspan="6">No address was refused or failed five times or more.</td></tr>
    {% endfor %}
  </table>
</section>

<section>
  <h2>Are the logs still coming in?</h2>
  <table>
    <tr><th>Log</th><th>State</th><th>Newest event</th><th class="n">Lines read</th><th class="n">Of those, events</th></tr>
    {% for log in logs %}
    <tr><td>{{ log.path }}</td>
      <td>{% if log.problem %}<strong class="bad">▲ {{ log.problem }}</strong>{% elif now - log.checked > 60 %}<strong class="bad">▲ the reader has stopped</strong>{% elif not log.last or period.live and now - log.last > 6 * 3600 %}<strong class="bad">▲ quiet for 6 hours or more</strong>{% else %}✓ reading{% endif %}</td>
      <td>{{ log.last|when if log.last else "none" }}</td><td class="n">{{ "{:,}".format(log.lines) }}</td><td class="n">{{ "{:,}".format(log.events) }}</td></tr>
    {% endfor %}
  </table>
</section>
{% endblock %}
```

`logdash/templates/address.html`:

```html
{% extends "base.html" %}
{% block title %}{{ ip }} - logdash{% endblock %}
{% block body %}
<header>
  <h1>{{ ip }}</h1>
  <p><a href="/?{{ request.query_params }}">Back to the dashboard</a> · newest first, at most 200 events · {{ period.start|when }} to {{ period.end|when }} UTC</p>
</header>
<section>
  <table>
    <tr><th>Time</th><th>What</th><th>Page or user name</th><th class="n">Status</th></tr>
    {% for e in events %}
    <tr><td>{{ e.time|when }}</td><td>{{ {"web": "web request", "ssh_failed": "SSH failed", "ssh_ok": "SSH login"}[e.kind] }}</td>
      <td class="raw">{{ e.what }}</td><td class="n">{{ e.status or "" }}</td></tr>
    {% else %}
    <tr><td colspan="4">Nothing from this address in this period.</td></tr>
    {% endfor %}
  </table>
</section>
{% endblock %}
```

`logdash/static/style.css`:

```css
:root { color-scheme: dark; --line: #223; --soft: #9fb0c8; --bad: #ff4d5e; }
body { margin: 0; padding: 1.25rem; background: #05060a; color: #d6e2f2; font: 15px/1.5 system-ui, sans-serif;
  display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
header, section { grid-column: 1 / -1; min-width: 0; }
header { display: flex; flex-wrap: wrap; gap: .5rem 1.5rem; align-items: baseline; }
header p { color: var(--soft); margin: 0; }
h1 { font-size: 1.4rem; margin: 0; }
h2 { font-size: 1rem; margin: 0 0 .5rem; }
section { background: #0c111c; border: 1px solid var(--line); border-radius: 8px; padding: 1rem; overflow-x: auto; }
section.half { grid-column: span 1; }
a { color: #00e5ff; }
button { background: none; color: inherit; border: 1px solid #456; border-radius: 6px; padding: .2rem .7rem; font: inherit; cursor: pointer; }
button[aria-current] { background: #00e5ff; color: #05060a; }
:focus-visible { outline: 2px solid #ffb020; outline-offset: 2px; }
.tiles { display: flex; flex-wrap: wrap; gap: 1rem; }
.tiles div { flex: 1 1 9rem; }
.tiles h2 { font-weight: normal; margin: 0; }
.tiles b { display: block; font-size: 2rem; line-height: 1.2; }
small, .key, .quiet { color: var(--soft); }
.findings { list-style: none; margin: 0; padding: 0; }
.findings li { padding: .35rem 0; border-top: 1px solid var(--line); overflow-wrap: anywhere; }
.findings strong { display: inline-block; min-width: 6rem; }
.high strong, .bad { color: var(--bad); }
.medium strong { color: #ffb020; }
time { display: inline-block; min-width: 8rem; color: var(--soft); font-variant-numeric: tabular-nums; }
table { border-collapse: collapse; width: 100%; font-size: .93rem; }
th, td { text-align: left; padding: .3rem 1rem .3rem 0; border-top: 1px solid var(--line); vertical-align: top; }
.n { text-align: right; }
.raw { font-family: ui-monospace, monospace; overflow-wrap: anywhere; }
svg { width: 100%; height: auto; display: block; }
svg line { stroke: var(--line); }
svg text { fill: var(--soft); font-size: 11px; }
.key span { margin-right: 1rem; }
.key i { display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; margin-right: .3rem; }
.c0 { fill: #009fc0; background: #009fc0; }
.c1 { fill: #d95926; background: #d95926; }
.c3 { fill: #c98500; background: #c98500; }
.c5 { fill: #7f8ea6; background: #7f8ea6; }
rect.bad, i.bad { fill: var(--bad); background: var(--bad); }
@media (max-width: 700px) { section.half { grid-column: 1 / -1; } }
```

`make_logs.py`:

```python
"""Write two days of practice logs: a web server and SSH, with an attack or two in them.

    python make_logs.py                          # up to now
    python make_logs.py --end 2026-12-22T18:00   # up to a fixed time: the same logs every time
    python make_logs.py --live                   # then keep adding lines until you press Ctrl+C

Writes logs/access.log and logs/auth.log. Every address is one reserved for examples.
"""
import argparse
import random
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

PAGES = ["/", "/", "/", "/about", "/blog", "/blog/first-post", "/contact", "/style.css", "/logo.svg", "/feed.xml"]
AGENT = "Mozilla/5.0 (X11; Linux x86_64) Firefox/146.0"
rng = random.Random(2026)


def web(when, ip, path, status, agent=AGENT):
    return f'{ip} - - [{when:%d/%b/%Y:%H:%M:%S %z}] "GET {path} HTTP/1.1" {status} {rng.randint(200, 9000)} "-" "{agent}"'


def ssh(when, ip, user, result="Failed password", invalid=False):
    who = f"invalid user {user}" if invalid else user
    return f"{when.isoformat(timespec='milliseconds')} web1 sshd-session[{rng.randint(1000, 60000)}]: {result} for {who} from {ip} port {rng.randint(1024, 65000)} ssh2"


def visitor(when):
    path = rng.choice(PAGES)
    status = rng.choices([200, 304, 404], [90, 7, 3])[0]
    return web(when, f"192.0.2.{rng.randint(1, 120)}", path if status != 404 else "/old-page", status)


def two_days(end):
    access, auth = [], []
    start = end - timedelta(days=2)
    for minute in range(2 * 24 * 60):
        when = start + timedelta(minutes=minute)
        busy = 3 if 7 <= when.hour < 22 else 0.6
        for _ in range(rng.randint(0, int(busy * 2)) if busy > 1 else rng.random() < busy):
            t = when + timedelta(seconds=rng.randint(0, 59))
            access.append((t, visitor(t)))
        if rng.random() < 0.012:        # the background noise every public server has
            auth.append((when, ssh(when, f"203.0.113.{rng.randint(1, 40)}", rng.choice(["admin", "test", "oracle"]), invalid=True)))
        if when.minute == 30 and when.hour in (8, 13, 17):
            auth.append((when, ssh(when, "192.0.2.10", "deploy", "Accepted publickey")))

    def ago(hours, seconds=0.0):
        return end - timedelta(hours=hours) + timedelta(seconds=seconds)

    # Somebody guesses SSH passwords for six minutes, and one works.
    names = ["root", "admin", "ubuntu", "backup", "postgres", "pi"]
    for i in range(140):
        user = rng.choice(names)
        auth.append((ago(14.8, i * 2.6), ssh(ago(14.8, i * 2.6), "198.51.100.66", user, invalid=user in ("admin", "pi"))))
    auth.append((ago(14.8, 371), ssh(ago(14.8, 371), "198.51.100.66", "backup", "Accepted password")))
    # One guess has HTML for a user name, to see what your dashboard does with it.
    auth.append((ago(14.8, 200), ssh(ago(14.8, 200), "198.51.100.66", "<script>alert(1)</script>", invalid=True)))
    # Somebody looks for files that shouldn't be there. One is.
    wanted = ["/.env", "/.git/config", "/wp-login.php", "/phpmyadmin/", "/backup.sql", "/server-status", "/<img src=x onerror=alert(1)>"]
    wanted += [f"/{d}/{f}" for d in ("admin", "old", "test", "dev", "api") for f in ("login", "config.php", "setup", "debug", ".env", "index.bak")]
    for i, path in enumerate(wanted):
        access.append((ago(6.4, i * 1.5), web(ago(6.4, i * 1.5), "203.0.113.45", path.replace(" ", "%20"), 404, "scanner/1.0")))
    access.append((ago(6.4, 60), web(ago(6.4, 60), "203.0.113.45", "/backup.zip", 200, "scanner/1.0")))
    # A bad release: 15 minutes of server errors.
    for i in range(70):
        t = ago(2.9, i * 13)
        access.append((t, web(t, f"192.0.2.{rng.randint(1, 120)}", "/contact", 500)))
    return access, auth


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--end", type=datetime.fromisoformat, help="the time of the last line, UTC (default: now)")
    parser.add_argument("--live", action="store_true", help="keep adding lines")
    args = parser.parse_args()
    end = (args.end or datetime.now(timezone.utc)).replace(tzinfo=timezone.utc, microsecond=0)
    folder = Path("logs")
    folder.mkdir(exist_ok=True)
    for name, rows in zip(("access.log", "auth.log"), two_days(end)):
        rows.sort(key=lambda row: row[0])
        (folder / name).write_text("".join(f"{line}\n" for _, line in rows), encoding="utf-8")
        print(f"logs/{name}: {len(rows):,} lines")
    while args.live:
        now = datetime.now(timezone.utc)
        with open(folder / "access.log", "a", encoding="utf-8") as f:
            f.write(visitor(now) + "\n")
        if rng.random() < 0.3:
            with open(folder / "auth.log", "a", encoding="utf-8") as f:
                f.write(ssh(now, "203.0.113.99", rng.choice(["root", "admin"])) + "\n")
        time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
```

`tests/test_logdash.py`:

```python
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from logdash import queries, store
from logdash.parse import parse
from logdash.web import Settings, create_app

END = "2026-12-22T18:00"
T = int(datetime(2026, 12, 22, 18, tzinfo=timezone.utc).timestamp())
DAY = (T - 86400, T)


def web(ip="192.0.2.1", request="GET / HTTP/1.1", status=200, at="22/Dec/2026:12:00:00 +0000"):
    return f'{ip} - - [{at}] "{request}" {status} 512 "-" "test"\n'


def ssh(ip="198.51.100.66", user="root", result="Failed password", at="2026-12-22T03:00:00.000+00:00"):
    return f"{at} web1 sshd-session[1]: {result} for {user} from {ip} port 4000 ssh2\n"


@pytest.fixture
def site(tmp_path):
    """The two log files, the database, and a function that reads what is new."""
    class Site:
        access, auth = tmp_path / "access.log", tmp_path / "auth.log"
        settings = Settings(db=tmp_path / "t.db", logs=[("web", access), ("ssh", auth)], every=0, hosts=["testserver"])
        db = store.connect(settings.db)

        def read(self):
            return sum(store.read_log(self.db, kind, path) for kind, path in self.settings.logs)

        def page(self, url=f"/?end={END}"):
            return TestClient(create_app(self.settings)).get(url)

    s = Site()
    s.access.touch()
    s.auth.touch()
    return s


def test_web_line_without_its_query_string():
    e = parse("web", web(request="GET /reset?token=secret HTTP/1.1", status=404))
    assert (e.kind, e.ip, e.what, e.status) == ("web", "192.0.2.1", "/reset", 404)


def test_time_zones_become_utc():
    assert parse("web", web(at="22/Dec/2026:19:00:00 +0100")).time == T


def test_a_user_name_cannot_fake_the_address():
    e = parse("ssh", ssh(user="invalid user x from 192.0.2.9 port 22 ssh2", ip="203.0.113.5"))
    assert e.ip == "203.0.113.5"


def test_one_spelling_per_address():
    assert parse("ssh", ssh(ip="::ffff:192.0.2.1")).ip == "192.0.2.1"


@pytest.mark.parametrize("line", ["", "nonsense", web(ip="999.1.1.1"), web(at="99/Dec/2026:12:00:00 +0000")])
def test_bad_lines_are_skipped(line):
    assert parse("web", line) is None


def test_garbage_request_is_kept_as_garbage():
    assert parse("web", web(request="\\x16\\x03\\x01", status=400)).what == "(not a valid request)"


def test_only_new_lines_are_read(site):
    site.access.write_text(web() * 3)
    assert (site.read(), site.read()) == (3, 0)
    with site.access.open("a") as f:
        f.write(web() + web()[:20])         # one line and the start of another
    assert site.read() == 1
    with site.access.open("a") as f:
        f.write(web()[20:])                 # the rest of it
    assert site.read() == 1


def test_rotation_loses_nothing_and_repeats_nothing(site):
    site.access.write_text(web())
    site.read()
    with site.access.open("a") as f:
        f.write(web())                      # written after our last look, just before rotation
    site.access.rename(site.access.with_name("access.log.1"))
    site.access.write_text(web())
    assert site.read() == 2
    assert site.db.execute("SELECT count(*) FROM events").fetchone()[0] == 3


def test_break_in_after_guessing(site):
    site.auth.write_text(ssh() * 12 + ssh(user="backup", result="Accepted password", at="2026-12-22T03:05:00+00:00"))
    site.read()
    found = queries.findings(site.db, *DAY)
    assert [(f.level, f.ip) for f in found] == [("high", "198.51.100.66"), ("medium", "198.51.100.66")]
    assert "as backup" in found[0].text


def test_a_few_typing_mistakes_are_not_an_attack(site):
    site.auth.write_text(ssh() * 3 + ssh(result="Accepted password", at="2026-12-22T03:05:00+00:00"))
    site.read()
    assert queries.findings(site.db, *DAY) == []


def test_scanner_and_download(site):
    site.access.write_text("".join(web(request=f"GET /x{i} HTTP/1.1", status=404) for i in range(20)) + web(request="GET /.env HTTP/1.1"))
    site.read()
    assert [f.text for f in queries.findings(site.db, *DAY)] == ["downloaded /.env", "looked for 20 pages that don't exist"]


def test_empty_hours_are_zero(site):
    site.access.write_text(web())
    site.read()
    series = queries.per_step(site.db, "status", ("web",), *DAY, 3600)
    assert len(series["2xx"]) == 24 and sum(series["2xx"]) == 1


def test_log_text_is_never_markup(site):
    attack = "<script>alert(1)</script>"
    site.auth.write_text(ssh(user=attack) * 10 + ssh(user=attack, result="Accepted password", at="2026-12-22T03:05:00+00:00"))
    site.access.write_text(web(ip="198.51.100.66", request=f"GET /{attack} HTTP/1.1", status=404))
    site.read()
    for url in (f"/?end={END}", f"/address/198.51.100.66?end={END}"):
        page = site.page(url)
        assert page.status_code == 200
        assert "<script" not in page.text and "&lt;script&gt;" in page.text
        assert "default-src 'none'" in page.headers["content-security-policy"]


def test_bad_input_and_other_hosts_are_refused(site):
    assert site.page("/address/<b>").status_code in (404, 422)
    assert site.page("/?hours=5").status_code == 422
    assert site.page("/?end=0001-01-01").status_code == 422
    assert TestClient(create_app(site.settings), base_url="http://evil.example").get("/").status_code == 400


def test_a_missing_log_is_shown(site):
    site.auth.unlink()
    site.read()
    assert "No such file or directory" in site.page().text
```

Run the tests:

```bash
uv run pytest
```

```text
..................                                                       [100%]
18 passed in 0.57s
```
:::

> [!CHALLENGE]
> Make it tell you, instead of waiting for you to look. When a new **high** finding appears, send a message with the mail code from [P8](/tracks/python-projects/p08-daily-report). Save which findings you've already sent, or you'll get the same one every two seconds. Then read about the [KQL security dashboard](/tracks/kql-hunting/k10-security-dashboard), which answers the same questions for a whole company.

## Quick reference

| Need | Use |
|---|---|
| Read from where you stopped | open with `"rb"`, `f.seek(position)` |
| Only complete lines | `chunk.rfind(b"\n") + 1` |
| Notice a rotated log | compare `os.stat(path).st_ino` and the size |
| All or nothing | `with con:` around both statements |
| Count under a condition (SQLite) | `sum(status >= 500)` |
| Read while writing | `PRAGMA journal_mode = WAL` |
| Text that's already safe HTML | `Markup(...)`, only for text you made |
| Start and stop work with the app | `lifespan` and a `threading.Event` |
| No scripts at all | `Content-Security-Policy: default-src 'none'` |
| Only allow your own host names | `TrustedHostMiddleware` |

## Self-check

**Q1.** Why are the events and the position saved in the same transaction?

:::answer
If the program stops between the two, one of them is wrong. Events without the position are read again and counted twice. The position without the events skips them for ever. In one transaction, both are saved or neither is.
:::

**Q2.** The page escapes everything. Why also send a content security policy?

:::answer
Because one forgotten `|safe` or one careless `Markup()` is enough to undo the escaping. The policy is a second lock that doesn't depend on the first: even if a script gets into the page, the browser refuses to run it.
:::

**Q3.** Why is a scan for 37 missing pages only "medium", but one download "high"?

:::answer
The scan found nothing, and it happens to every server every day. The download worked: a stranger now has your backup. Rank by what happened, not by how much noise it made.
:::

**Q4.** What would the page look like if the reader thread died, and how do you find out?

:::answer
Almost normal: old numbers, no new findings. The last table gives it away, because each log's `checked` time stops moving and the page then says the reader has stopped.
:::
