---
title: "P3: Security log analyzer"
group: "Part 1: Everyday tools"
summary: Parse SSH authentication logs with regular expressions, count failures per IP, detect brute-force bursts and suspicious successes, and report as text or JSON.
decks: [python]
labs: [python-security-toolkit, python-data-drills]
---
## What you'll build

`authscan`, a tool that reads an SSH authentication log (like `/var/log/auth.log` on Linux) and tells you who is attacking you:

```text
$ authscan auth.log
Read 1,204 lines: 342 failed logins, 9 successful, 18 source IPs.

Top attackers
  203.0.113.50       211 failures  users: root, admin, oracle, test
  198.51.100.7        96 failures  users: ubuntu, pi
  192.0.2.44          21 failures  users: ada

Brute-force bursts
  203.0.113.50       Dec 21 03:12:04 – 03:13:01   58 failures

⚠ Successful login after failures
  192.0.2.44 logged in as ada at Dec 21 09:15:22 after 21 failures
```

The same idea powers real tools such as fail2ban and a SIEM's detection rules. This one does the core of the job in about 150 lines of Python.

## What you'll learn

- Reading big files line by line with a [generator](/python-reference/comprehensions-and-generators)
- [Regular expressions](/python-reference/regex) with named groups
- Parsing timestamps with [`datetime`](/python-reference/datetime)
- `Counter`, `defaultdict` and `deque` from [collections](/python-reference/collections-and-itertools)
- A sliding-window algorithm for burst detection
- Producing both human and machine (JSON) output

## The log format

Classic syslog lines look like this:

```text
Dec 21 03:12:04 web1 sshd[4121]: Failed password for invalid user admin from 203.0.113.50 port 52314 ssh2
Dec 21 03:12:06 web1 sshd[4121]: Failed password for root from 203.0.113.50 port 52316 ssh2
Dec 21 09:15:22 web1 sshd[5120]: Accepted password for ada from 192.0.2.44 port 61001 ssh2
```

Newer systems write ISO timestamps instead: `2026-12-21T03:12:04.120391+00:00 web1 sshd[4121]: ...`. We'll handle both.

> [!NOTE]
> On macOS, SSH events live in the unified log, not a text file: `log show --predicate 'process == "sshd"' --last 1d`. On Linux with systemd: `journalctl -u ssh --since today`. Save either to a file to analyze it.

## Step 1: a regex for the interesting lines

```python
import re

EVENT = re.compile(
    r"^(?P<stamp>\w{3} [ \d]\d \d\d:\d\d:\d\d|\d{4}-\d\d-\d\dT[\d:.]+(?:[+-]\d\d:\d\d|Z)?)"
    r" \S+ sshd\[\d+\]: "
    r"(?P<result>Failed|Accepted) \w+ for (?:invalid user )?(?P<user>\S+)"
    r" from (?P<ip>[\d.]+|[0-9a-fA-F:]+) port \d+"
)
```

Read it piece by piece:

| Part | Matches |
|---|---|
| `\w{3} [ \d]\d \d\d:\d\d:\d\d` | `Dec 21 03:12:04` (days below 10 are padded with a space: `Dec  1`) |
| `\d{4}-\d\d-\d\dT[\d:.]+(...)?` | the ISO form, with an optional time-zone offset |
| `\S+ sshd\[\d+\]: ` | host name and process id |
| `(?P<result>Failed\|Accepted) \w+` | the result and the method (`password`, `publickey`) |
| `(?:invalid user )?` | optional text we don't capture |
| `(?P<ip>[\d.]+\|[0-9a-fA-F:]+)` | IPv4 or IPv6 |

> [!TIP]
> Build regexes in the REPL against real lines, one piece at a time. `EVENT.match(line).groupdict()` shows exactly what each group caught.

## Step 2: turn lines into events

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class Event:
    when: datetime
    ok: bool
    user: str
    ip: str

def parse_time(stamp: str, year: int) -> datetime:
    if stamp[0].isdigit():
        return datetime.fromisoformat(stamp).replace(tzinfo=None)
    return datetime.strptime(f"{year} {stamp}", "%Y %b %d %H:%M:%S")

def read_events(lines, year: int):
    for line in lines:
        m = EVENT.match(line)
        if m:
            yield Event(parse_time(m["stamp"], year), m["result"] == "Accepted", m["user"], m["ip"])
```

`read_events` is a generator: it reads one line, yields one event, and never holds the whole file in memory, so a 2 GB log works as well as a 2 KB one.

> [!PITFALL]
> Syslog timestamps have **no year**. Parsing `"Dec 21 03:12:04"` alone gives the year 1900 (and Python 3.13+ warns about it, because 29 February can't be parsed without a year). Always add the year yourself, as above.

## Step 3: count

```python
from collections import Counter, defaultdict

failures = Counter()
users_tried = defaultdict(set)
for e in events:
    if not e.ok:
        failures[e.ip] += 1
        users_tried[e.ip].add(e.user)

failures.most_common(5)        # [('203.0.113.50', 211), ...]
```

## Step 4: detect bursts with a sliding window

A burst is **5 or more failures from one IP within 60 seconds**. Keep, per IP, a `deque` of recent failure times; drop times older than the window; if what's left reaches the threshold, it's a burst.

```python
from collections import deque
from datetime import timedelta

WINDOW = timedelta(seconds=60)
recent: dict[str, deque[datetime]] = defaultdict(deque)

def is_burst(e: Event, threshold: int = 5) -> bool:
    q = recent[e.ip]
    q.append(e.when)
    while q and e.when - q[0] > WINDOW:
        q.popleft()
    return len(q) >= threshold
```

Each time is added once and removed once, so this is fast even for millions of lines.

## Step 5: the dangerous case

Failures are noise; a **success after many failures** may mean a password was guessed. Track the failure count per IP, and when an `Accepted` arrives from an IP with failures, report it.

## Practice

**1.** Which of these lines does `EVENT` match, and what's the user?

```text
Dec  1 08:00:00 h sshd[1]: Failed password for invalid user oracle from 10.0.0.9 port 1 ssh2
Dec 21 08:00:00 h sshd[1]: Connection closed by 10.0.0.9 port 1 [preauth]
2026-12-21T08:00:00+00:00 h sshd[1]: Accepted publickey for ada from 2001:db8::5 port 22 ssh2
```

:::answer
The first (user `oracle`, the padded day `Dec  1` is fine) and the third (user `ada`, IPv6 address). The second isn't a login result, so it doesn't match, which is what we want.
:::

**2.** Write `top_users(events, n=3)` that returns the user names attackers tried most often.

:::solution
```python
from collections import Counter

def top_users(events, n=3):
    return Counter(e.user for e in events if not e.ok).most_common(n)
```
:::

## Project solution

> [!PROJECT]
> Build `authscan.py`:
> 1. read one or more log files (or stdin), plus `--year` (default: this year);
> 2. print totals, the top attacking IPs with the users they tried (`--top`, default 10);
> 3. report each IP's first brute-force burst (`--threshold`, default 5, within 60 seconds) with its time range and total failures;
> 4. flag successful logins from IPs that had failures;
> 5. `--json` prints the same findings as JSON for other tools.

:::hint
Collect everything in one pass over the events, keeping per-IP state in dicts. Only format the output at the end; then `--json` and text are two small functions over the same results.
:::

:::solution Project solution
```python
"""authscan: find brute-force attacks in SSH authentication logs."""
import argparse
import fileinput
import json
import re
import sys
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta

EVENT = re.compile(
    r"^(?P<stamp>\w{3} [ \d]\d \d\d:\d\d:\d\d|\d{4}-\d\d-\d\dT[\d:.]+(?:[+-]\d\d:\d\d|Z)?)"
    r" \S+ sshd\[\d+\]: "
    r"(?P<result>Failed|Accepted) \w+ for (?:invalid user )?(?P<user>\S+)"
    r" from (?P<ip>[\d.]+|[0-9a-fA-F:]+) port \d+"
)
WINDOW = timedelta(seconds=60)


@dataclass(frozen=True)
class Event:
    when: datetime
    ok: bool
    user: str
    ip: str


@dataclass
class Report:
    lines: int = 0
    failed: int = 0
    accepted: int = 0
    failures: Counter = field(default_factory=Counter)
    users_tried: dict = field(default_factory=lambda: defaultdict(set))
    bursts: dict = field(default_factory=dict)          # ip -> [start, end]
    suspicious: list = field(default_factory=list)      # (ip, user, when, failures before)


def parse_time(stamp: str, year: int) -> datetime:
    if stamp[0].isdigit():
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).replace(tzinfo=None)
    return datetime.strptime(f"{year} {stamp}", "%Y %b %d %H:%M:%S")


def read_events(lines, year: int, report: Report):
    for line in lines:
        report.lines += 1
        m = EVENT.match(line)
        if m:
            yield Event(parse_time(m["stamp"], year), m["result"] == "Accepted", m["user"], m["ip"])


def analyze(lines, year: int, threshold: int = 5) -> Report:
    report = Report()
    recent: dict[str, deque] = defaultdict(deque)
    for e in read_events(lines, year, report):
        if e.ok:
            report.accepted += 1
            if report.failures[e.ip]:
                report.suspicious.append((e.ip, e.user, e.when, report.failures[e.ip]))
            continue
        report.failed += 1
        report.failures[e.ip] += 1
        report.users_tried[e.ip].add(e.user)
        q = recent[e.ip]
        q.append(e.when)
        while q and e.when - q[0] > WINDOW:
            q.popleft()
        if e.ip in report.bursts:
            report.bursts[e.ip][1] = e.when                   # extend the burst
        elif len(q) >= threshold:
            report.bursts[e.ip] = [q[0], e.when]
    return report


def as_dict(r: Report, top: int) -> dict:
    return {
        "lines": r.lines, "failed": r.failed, "accepted": r.accepted,
        "source_ips": len(r.failures),
        "top_attackers": [
            {"ip": ip, "failures": n, "users": sorted(r.users_tried[ip])}
            for ip, n in r.failures.most_common(top)
        ],
        "bursts": [
            {"ip": ip, "start": s.isoformat(), "end": e.isoformat(), "failures": r.failures[ip]}
            for ip, (s, e) in r.bursts.items()
        ],
        "suspicious_logins": [
            {"ip": ip, "user": user, "when": when.isoformat(), "failures_before": n}
            for ip, user, when, n in r.suspicious
        ],
    }


def print_text(r: Report, top: int) -> None:
    print(f"Read {r.lines:,} lines: {r.failed:,} failed logins, {r.accepted:,} successful, "
          f"{len(r.failures):,} source IPs.")
    if r.failures:
        print("\nTop attackers")
        for ip, n in r.failures.most_common(top):
            print(f"  {ip:<18}{n:>4} failures  users: {', '.join(sorted(r.users_tried[ip]))}")
    if r.bursts:
        print("\nBrute-force bursts")
        for ip, (start, end) in r.bursts.items():
            print(f"  {ip:<18}{start:%b %d %H:%M:%S} – {end:%H:%M:%S}  {r.failures[ip]:>4} failures")
    if r.suspicious:
        print("\n⚠ Successful login after failures")
        for ip, user, when, n in r.suspicious:
            print(f"  {ip} logged in as {user} at {when:%b %d %H:%M:%S} after {n} failures")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="authscan", description="Find brute-force attacks in SSH logs.")
    parser.add_argument("files", nargs="*", help="log files (default: stdin)")
    parser.add_argument("--year", type=int, default=datetime.now().year, help="year for syslog dates")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--threshold", type=int, default=5, help="failures within 60s that count as a burst")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    try:
        with fileinput.input(args.files or ["-"], encoding="utf-8", errors="replace") as lines:
            report = analyze(lines, args.year, args.threshold)
    except OSError as e:
        print(f"authscan: {e}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(as_dict(report, args.top), indent=2))
    else:
        print_text(report, args.top)
    return 2 if report.suspicious else 0


if __name__ == "__main__":
    raise SystemExit(main())
```

The exit code is `2` when a suspicious login is found, so a scheduled job or a CI step can raise an alarm without reading the text.

`test_authscan.py`:

```python
from datetime import datetime

from authscan import analyze, as_dict

LOG = [
    *(f"Dec 21 03:12:{s:02d} web1 sshd[1]: Failed password for invalid user admin "
      f"from 203.0.113.50 port 5{s} ssh2\n" for s in range(0, 30, 5)),
    "Dec 21 03:30:00 web1 sshd[2]: Failed password for ada from 192.0.2.44 port 1 ssh2\n",
    "Dec 21 03:31:00 web1 sshd[2]: Accepted password for ada from 192.0.2.44 port 2 ssh2\n",
    "Dec 21 03:32:00 web1 sshd[3]: Connection closed by 10.0.0.1 port 3 [preauth]\n",
    "2026-12-21T04:00:00+00:00 web1 sshd[4]: Accepted publickey for bob from 2001:db8::5 port 4 ssh2\n",
]


def test_counts():
    r = analyze(LOG, 2026)
    assert (r.lines, r.failed, r.accepted) == (10, 7, 2)
    assert r.failures.most_common(1) == [("203.0.113.50", 6)]


def test_burst_found():
    r = analyze(LOG, 2026)
    assert r.bursts["203.0.113.50"] == [datetime(2026, 12, 21, 3, 12, 0), datetime(2026, 12, 21, 3, 12, 25)]
    assert "192.0.2.44" not in r.bursts


def test_suspicious_login():
    r = analyze(LOG, 2026)
    assert [(ip, user, n) for ip, user, _, n in r.suspicious] == [("192.0.2.44", "ada", 1)]


def test_json_shape():
    d = as_dict(analyze(LOG, 2026), top=1)
    assert d["top_attackers"] == [{"ip": "203.0.113.50", "failures": 6, "users": ["admin"]}]
```
:::

> [!CHALLENGE]
> Add `--since 2h` to only consider recent events, and a `--block` option that prints (never runs) the firewall commands to block each burst IP: `sudo ufw deny from IP` on Linux, or a `pf` table entry on macOS. Then compare with the [Linux incident triage lab](/labs/linux-incident-triage).

> [!WARNING]
> Only analyze logs from systems you own or are authorized to examine. The IP addresses in this lesson come from the ranges reserved for documentation (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24), so they never belong to anyone real.

> [!TIP]
> [P10](/tracks/python-projects/p10-log-dashboard) grows this idea into a live dashboard that keeps watching your logs.

## Quick reference

| Need | Use |
|---|---|
| Read files or stdin, line by line | `fileinput.input(files or ["-"], encoding="utf-8")` |
| Named regex groups | `(?P<name>...)`, then `m["name"]` |
| Parse a syslog date | `datetime.strptime(f"{year} {stamp}", "%Y %b %d %H:%M:%S")` |
| Parse an ISO date | `datetime.fromisoformat(text)` |
| Count things | `Counter()`, `.most_common(n)` |
| Sliding window | `deque`: `append` new, `popleft` old |
| Machine-readable output | `json.dumps(data, indent=2)` |

## Self-check

**Q1.** Why is `read_events` a generator rather than a function returning a list?

:::answer
It yields one event at a time, so memory use stays tiny no matter how large the log is, and analysis starts immediately instead of after the whole file is read.
:::

**Q2.** In the sliding window, why compare against `q[0]`?

:::answer
`q[0]` is the oldest failure still in the window. While it's more than 60 seconds older than the newest event, it can't be part of a burst ending now, so it's removed. What's left are exactly the failures within the last 60 seconds.
:::

**Q3.** Why add the year before calling `strptime` on a syslog date?

:::answer
Syslog dates omit the year, so `strptime` would assume 1900 (making comparisons and 29 February wrong), and Python 3.13+ warns about parsing a day without a year.
:::
