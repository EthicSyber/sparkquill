---
title: "F3.1: Ask a judge"
group: "Level 3: Engine (sparktrail)"
summary: Find a break-in in the order of events with scan, then let a slow and simple second implementation find the mistakes in it, in two thousand invented worlds.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

Many failed logins and then a good one: somebody guessed a password. Every collection of KQL queries has a rule for that, and most of them are wrong in some corner. Yours won't be, because you'll have a **judge**. It invents small companies, asks your function and a second one that's slow and simple, and compares:

```text
$ python trail.py judge
BrokenIn: 2000 worlds, 89 with something to find, 1615 disagreements
     1  00:09:59  a  login failed  y
     2  00:09:59  b  login failed  x
     3  00:09:59  a  login  y
    engine: [(3, 2, 599)]
    judge:  []
```

That was the first draft of `BrokenIn`. The judge didn't only say that it's wrong. It also threw away every event that isn't needed to show it, and three are left. At the end of this lesson, it has nothing more to say.

**sparktrail** is the engine that you build in this level. Five functions find single signs of an attack and link them, until 25,000 events have become one story with nine lines. All of it can be used by others without knowing how it works, so it has to be right.

## What you'll learn

- `scan`: walking through rows and remembering something
- What the steps of a `scan` really do, and why one is often better than two
- Writing down what a function means, so simply that you can check it by reading
- Testing with invented worlds, and shrinking a failure

## Step 1: three days in a company

You need Python 3.11 or newer and a place where KQL runs, as in [level 1](/tracks/kql-full-scale/f1-1-six-logs). Use an empty database. If you have the emulator in a container called `kusto`, `docker rm -f kusto` and a fresh `docker run` give you one.

Make a folder `sparktrail`, copy the files from the end of this lesson into it, and then:

```text
$ python make_world.py
25691 events in data/events.jsonl
$ python trail.py deploy
deployed
$ python trail.py load data/events.jsonl
25691 events
```

There are 60 laptops, 12 servers and one table:

```kql
// One thing that happened on one machine. Peer is the other side: where a login came from,
// or where a connection went.
.create-merge table Events (
    Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string, Detail: string)
```

It has the shape that you'd get out of the first two levels: clean, and each event once. `Kind` is one of `login`, `login failed`, `process`, `service` and `connection`. `Peer` is the other side. For a login, that's the machine where it came **from**.

On the second day, somebody got in. Don't look into `make_world.py` if you'd like to find it yourself.

## Step 2: remembering with scan

You know `prev()`: it looks at the row before. "At least five failed ones, however many" needs a memory that grows, and that's what `scan` is for. It goes through ordered rows, one after the other, and keeps a state for each **step**. This is the first draft, and it looks like the examples in the documentation:

```kql
.create-or-alter function with (docstring = "Many failed logins on the same way, then a good one")
BrokenIn(T: (Id: long, At: datetime, Host: string, Kind: string, Peer: string),
         many: long = 5, within: timespan = 10m) {
    T
    | where Kind in ("login failed", "login")
    | order by At asc, Id asc
    | scan declare (Failures: long = 0, First: datetime) with (
        step guess output = none: Kind == "login failed" =>
            Failures = guess.Failures + 1,
            First = iff(guess.Failures == 0, At, guess.First);
        step good: Kind == "login" and guess.Failures >= many =>
            Failures = guess.Failures,
            First = guess.First;
    )
    | project Host, Peer, First, At, Failures, Id
}
```

Read it aloud. Step `guess` takes every failed login, and counts. Step `good` takes a good login, if there were enough bad ones. `output = none` says that the failed ones needn't come out.

```kql
Events
| invoke BrokenIn()
| summarize Found = count(), Servers = count_distinct(Host)
```

```text
Found  Servers
-----  -------
 1847       12
```

One attack was planned. Something is wrong here, and you'd have noticed it. But what about a mistake that finds one too many, or one too few?

## Step 3: say what you mean, slowly

The judge is a second implementation. It has one job: it must be so simple that you can read it and say "yes, that's what I mean". It may be slow. It never sees more than 14 events.

```python
def judge(events: list[dict], many: int = 2, within: int = 600) -> set[tuple]:
    found = set()
    for n, good in enumerate(events):
        if good["Kind"] != "login":
            continue
        failures, later = 0, good
        for e in reversed(events[:n]):  # walk back in time from the good login
            same_way = (e["Host"], e["Peer"]) == (good["Host"], good["Peer"])
            if not same_way or e["Kind"] not in ("login", "login failed"):
                continue
            if e["Kind"] == "login" or later["At"] - e["At"] > within:
                break
            failures, later = failures + 1, e
        if failures >= many:
            found.add((good["Id"], failures, later["At"]))
    return found
```

For each good login, it walks back in time. It stops at a good login from the same machine, and at a pause that's too long. There's no trick in it, and it isn't written like the query. That's important: if you translate your query into Python line by line, you translate the mistakes too.

It also forces you to decide things. What if there are ten minutes between two tries? What if somebody mistypes three times, gets in, and mistypes three times more? Every question that the judge has to answer is one that the first draft had silently answered for you.

## Step 4: small worlds, many collisions

Where do the test cases come from? From dice:

```python
def world(rng) -> list[dict]:
    """A few events, close together, on very few machines. Collisions are the point."""
    at, events = 0, []
    for number in range(1, rng.randint(3, 14)):
        at += rng.choice([0, 1, 30, 200, 599, 600, 601])
        kind = rng.choice(["login failed"] * 5 + ["login"] * 2 + ["service"])
        host, peer = rng.choice("ab"), rng.choice("xy")
        events.append({"Id": number, "At": at, "Host": host, "Kind": kind, "Peer": peer})
    return events
```

Two machines, two sources, up to 13 events. In a world this small, everything that can meet does meet: two events in the same second, pauses of exactly ten minutes and of a second more. A big and realistic world would take a long time to get there.

`judge/compare.py` sends 250 worlds with one query. Each world has its own machine names, `7/a` and `7/b` for world 7, so that they can't touch each other. If they do anyway, the function has mixed up machines, and that's a mistake too.

When the engine and the judge disagree, the world is made smaller:

```python
def shrink(check, events: list[dict]) -> list[dict]:
    """Leave out one event after the other, as long as the two still disagree."""
    n = 0
    while n < len(events):
        smaller = events[:n] + events[n + 1 :]
        if differs(check, smaller):
            events, n = smaller, 0
        else:
            n += 1
    return events
```

Leave out an event. Do they still disagree? Then it wasn't needed. That's all, and it turns 13 confusing events into the three that you saw at the top. Look at them again: one failed login from `y` on `a`, one from `x` on `b`, and then a good one. The function counted two failures, although nobody failed twice. It has one counter for the whole company.

## Break it: one counter for each way

The repair seems clear. `partition` cuts the rows into groups, and every group gets its own `scan`:

```kql
| extend Way = strcat(Peer, " to ", Host)
| partition hint.strategy = native by Way (
    order by At asc, Id asc
    | scan declare (Failures: long = 0, First: datetime) with (
        step guess output = none: Kind == "login failed" =>
            Failures = guess.Failures + 1,
            First = iff(guess.Failures == 0, At, guess.First);
        step good: Kind == "login" and guess.Failures >= many =>
            Failures = guess.Failures,
            First = guess.First;
    ))
```

```text
$ python trail.py try break/2-one-for-each-way.kql
deployed break/2-one-for-each-way.kql
```
```kql
Events
| invoke BrokenIn()
| as Found
| where Peer in ("ws-21", "ws-33")
| project Host, Peer, First, At, Failures, RowsInAll = toscalar(Found | count)
| order by At asc
```

```text
Host    Peer   First                At                   Failures  RowsInAll
------  -----  -------------------  -------------------  --------  ---------
srv-05  ws-33  2026-12-22 08:52:00  2026-12-22 09:01:00         7         76
srv-05  ws-33  2026-12-22 08:52:00  2026-12-22 12:46:19         7         76
srv-06  ws-21  2026-12-21 12:34:44  2026-12-22 15:38:18         6         76
srv-05  ws-33  2026-12-22 08:52:00  2026-12-22 15:57:53         7         76
srv-03  ws-21  2026-12-22 08:16:37  2026-12-22 19:13:30        11         76
srv-01  ws-33  2026-12-21 10:58:56  2026-12-23 08:09:22         5         76
srv-06  ws-21  2026-12-21 12:34:44  2026-12-23 11:11:28         6         76
srv-01  ws-33  2026-12-21 10:58:56  2026-12-23 12:21:40         5         76
srv-05  ws-33  2026-12-22 08:52:00  2026-12-23 13:56:12         7         76
srv-06  ws-21  2026-12-21 12:34:44  2026-12-23 15:23:09         6         76
```

From 1,847 down to 76, and the attack is one of them. But it says eleven failures, and the first one was in the morning. And `ws-33` is there four times, always with the same seven failures. You could stare at this table for a while. Ask the judge:

```text
$ python trail.py judge
BrokenIn: 2000 worlds, 89 with something to find, 383 disagreements
     1  00:00:30  b  login failed  y
     3  00:20:29  b  login failed  y
     4  00:30:29  b  login  y
    engine: [(4, 2, 30)]
    judge:  []
```

Two people who agree with each other can both be wrong, so go and look who's right. There are 20 minutes between the first and the second failed login. The draft has a parameter `within`, and never uses it.

The second mistake is the one with `ws-33`. `scan` moves the state on to `good` when the good login comes, and **the state stays there**. The next good login also fits the step, takes the old number with it and comes out as another break-in. And a good login that comes too early, after two failures, isn't seen by any step. So the count goes on as if nothing had happened.

## Step 5: one step that sees everything

All these mistakes have the same reason. The steps of `scan` describe what fits, and say nothing about rows that don't. For patterns that's useful. For a count that has to begin anew at the right moments, one step that takes **every** row is easier to get right:

```kql
// The first try had two steps and mixed up who was guessing. The judge found it. See F3.1.
.create-or-alter function with (docstring = "Many failed logins on the same way, then a good one")
BrokenIn(T: (Id: long, At: datetime, Host: string, Kind: string, Peer: string),
         many: long = 5, within: timespan = 10m) {
    T
    | where Kind in ("login failed", "login")
    | order by Host asc, Peer asc, At asc, Id asc
    | extend Same = Host == prev(Host) and Peer == prev(Peer) and At - prev(At) <= within
    | scan declare (Failures: long = 0, First: datetime, Before: long = 0, Began: datetime) with (
        step all: true =>
            Before = iff(Same, all.Failures, 0),
            Began = all.First,
            Failures = case(Kind == "login", 0, Same, all.Failures + 1, 1),
            First = iff(Same and all.Failures > 0, all.First, At);
    )
    | where Kind == "login" and Before >= many
    | project Host, Peer, First = Began, At, Failures = Before, Id
}
```

- `Same` says whether this row goes on from the one before: same machines, and no long pause. That's done with `prev()`, before the `scan`.
- `all.Failures` is the value from the row **before**, and `Failures` is the new one.
- `Before` takes the count along into the row of the good login, before the count goes back to zero.

```text
$ python trail.py deploy
deployed
$ python trail.py judge
BrokenIn: 2000 worlds, 89 with something to find, 0 disagreements
$ python trail.py ask ask/broken-in.kql
Host    Peer   First                At                   Failures
------  -----  -------------------  -------------------  --------
srv-05  ws-33  2026-12-22 08:52:00  2026-12-22 09:01:00         7
srv-03  ws-21  2026-12-22 19:04:00  2026-12-22 19:13:30         9
```

Two rows are left. `ws-33` is somebody who came back from holiday and had forgotten the password. `ws-21` is something else. From here, they look the same, and it isn't the job of this function to tell them apart. Keep the time in mind: Tuesday evening, 19:13.

> [!NOTE]
> 2,000 worlds without a difference are no proof. But look at the second number: in 89 of them, there was something to find. If that were zero, the two would have agreed on nothing at all. Always look at how much a random test has really tested.

## Step 6: keep the small ones

Every world that has found a mistake becomes a normal test. It has only a few lines, it has a name, and it never depends on dice again:

```kql
// test: a good login ends the count, and is reported once
datatable(Id: long, At: datetime, Host: string, Kind: string, Peer: string) [
    1, datetime(2026-01-01 00:00), "srv-1", "login failed", "ws-1",
    2, datetime(2026-01-01 00:01), "srv-1", "login failed", "ws-1",
    3, datetime(2026-01-01 00:02), "srv-1", "login",        "ws-1",
    4, datetime(2026-01-01 00:03), "srv-1", "login",        "ws-1"]
| invoke BrokenIn(many = 2)
| summarize Found = make_list(Id)
| where tostring(Found) != "[3]"
```
```text
$ python trail.py test
4 tests, 0 failed
```

## Practice

**1.** Some people do it differently: they count failed and good logins with `summarize countif(...) by bin(At, 10m), Host, Peer`. Find two worlds where that's wrong, before you ask the judge.

:::answer
Failed logins at 9:58 and 9:59, and the good one at 10:01, lie in two bins, so the rule finds nothing. And a good login first, followed by five failed ones in the same bin, looks like a break-in, although nobody got in. A bin knows no order.
:::

**2.** An attacker who knows the ten minutes waits for eleven after each try. What does your function say, and what would it cost to change that?

:::answer
Nothing, because each pause begins a new count. With `within = 1h` you'd catch it, and also everybody who mistypes once in the morning and again before lunch. Try it: `Events | invoke BrokenIn(within = 1h)`. In level 4, a machine will search for such holes by itself.
:::

**3.** Write a function `Spray` for the other direction: one machine fails with many different **accounts**, on any server, within ten minutes. Which question does your judge force you to answer first?

:::answer
What the ten minutes mean. Between the first and the last try, or between each and the next one? Is it a window that slides, or one that begins with the first failure? All of these are good answers, and they give different results. Write the judge with one of them, and only then the query.
:::

## The files

:::solution make_world.py
```python
"""Three days in a company with 60 laptops and 12 servers. Writes data/events.jsonl. The same seed gives the same days.

    python make_world.py
"""

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

START = datetime(2026, 12, 21, tzinfo=timezone.utc)  # a Monday
LAPTOPS = [f"ws-{n:02}" for n in range(1, 61)]
SERVERS = [f"srv-{n:02}" for n in range(1, 13)]
rng = random.Random(2112)
found: list[dict] = []


def between(low: int, high: int) -> int:
    return low + int(rng.random() * (high - low + 1))


def pick(things):
    return things[int(rng.random() * len(things))]


def add(at: datetime, host: str, user: str, kind: str, peer: str = "", detail: str = "") -> None:
    found.append({"At": at, "Host": host, "User": user, "Kind": kind, "Peer": peer, "Detail": detail})


def ordinary() -> None:
    for day in range(3):
        for number, laptop in enumerate(LAPTOPS, 1):
            user, start = f"user{number:02}", START + timedelta(days=day, hours=8, minutes=between(-40, 60))
            for _ in range(between(6, 14)):  # file shares and applications
                at, server = start + timedelta(minutes=between(0, 480), seconds=between(0, 59)), pick(SERVERS[:8])
                for n in range(pick([0, 0, 0, 0, 0, 0, 1, 1, 2])):
                    add(at - timedelta(seconds=between(5, 25) * (n + 1)), server, user, "login failed", laptop)
                add(at, server, user, "login", laptop)
            for _ in range(between(30, 60)):  # the web
                at = start + timedelta(minutes=between(0, 480), seconds=between(0, 59))
                add(at, laptop, user, "connection", f"203.0.113.{between(1, 90)}", f"{between(1, 900)} KB")
            at = start + timedelta(seconds=between(0, 1800))
            while at < start + timedelta(hours=8):  # the program that keeps the laptop up to date asks about twice an hour
                add(at, laptop, user, "connection", "203.0.113.200", "2 KB")
                at += timedelta(seconds=between(1700, 1900))
            for _ in range(between(5, 12)):
                at = start + timedelta(minutes=between(0, 480), seconds=between(0, 59))
                add(at, laptop, user, "process", "", pick(["winword.exe", "excel.exe", "chrome.exe", "teams.exe", "outlook.exe"]))
        for server in SERVERS:  # an administrator goes from server to server, from one machine
            at = START + timedelta(days=day, hours=9, minutes=between(0, 420), seconds=between(0, 59))
            desk = "srv-01" if day < 2 else "srv-02"  # on the third day, from another one
            add(at, server, "admin-kai", "login", desk if server != desk else "ws-07")
            if rng.random() < 0.5:
                add(at + timedelta(minutes=between(1, 6)), server, "admin-kai", "service", "", "patch-agent")
        for minute in range(0, 1440, 5):  # every server says every five minutes that it's alive. To the second
            for server in SERVERS:
                add(START + timedelta(days=day, minutes=minute, seconds=7), server, "system", "connection", "srv-02", "1 KB")
    at = START + timedelta(days=1, hours=8, minutes=52)  # back from holiday, and the password is gone
    for n in range(7):
        add(at + timedelta(seconds=40 * n), "srv-05", "user33", "login failed", "ws-33")
    add(at + timedelta(minutes=9), "srv-05", "user33", "login", "ws-33")
    add(START + timedelta(days=2, hours=10, minutes=3), "ws-44", "user44", "process", "", "wireshark.exe")
    add(START + timedelta(days=1, hours=11, minutes=30), "srv-07", "admin-kai", "service", "", "backup-test")


def attack() -> None:
    """One laptop, three servers, one long evening."""
    at = START + timedelta(days=1, hours=13, minutes=17, seconds=20)
    add(at, "ws-21", "user21", "process", "", "winword.exe")
    add(at + timedelta(seconds=31), "ws-21", "user21", "process", "", "powershell.exe -enc SQBFAFgA")
    beat = at + timedelta(minutes=1)
    while beat < START + timedelta(days=2, hours=6):  # it calls home, never quite on time, and sometimes not at all
        if rng.random() > 0.12:
            add(beat, "ws-21", "user21", "connection", "198.51.100.50", f"{between(1, 3)} KB")
        beat += timedelta(seconds=between(420, 780))
    night = START + timedelta(days=1, hours=19, minutes=4)
    for n in range(9):
        add(night + timedelta(seconds=55 * n), "srv-03", "svc-print", "login failed", "ws-21")
    add(night + timedelta(minutes=9, seconds=30), "srv-03", "svc-print", "login", "ws-21")
    add(night + timedelta(minutes=12), "srv-03", "svc-print", "service", "", "updater64")
    add(night + timedelta(minutes=47), "srv-09", "svc-deploy", "login", "srv-03")
    add(night + timedelta(minutes=49), "srv-09", "svc-deploy", "service", "", "updater64")
    add(night + timedelta(minutes=96), "srv-12", "svc-deploy", "login", "srv-09")
    add(night + timedelta(minutes=101), "srv-12", "svc-deploy", "process", "", "ntdsutil.exe")
    for n in range(4):
        add(night + timedelta(minutes=110 + 7 * n), "srv-12", "svc-deploy", "connection", "198.51.100.60", f"{between(200, 400)} MB")


def main() -> None:
    ordinary()
    attack()
    found.sort(key=lambda e: e["At"])
    Path("data").mkdir(exist_ok=True)
    with open("data/events.jsonl", "w", encoding="utf-8", newline="\n") as out:
        for number, event in enumerate(found, 1):
            out.write(json.dumps({"Id": number, **event, "At": f"{event['At']:%Y-%m-%dT%H:%M:%SZ}"}) + "\n")
    print(f"{len(found)} events in data/events.jsonl")


if __name__ == "__main__":
    main()
```
:::

:::solution trail.py
```python
"""sparktrail: from single events to an attack.

    python trail.py deploy              create or update everything in the cluster
    python trail.py try FILE.kql        deploy one file only, for example a draft. `deploy` brings the good one back
    python trail.py load FILE.jsonl     fill the table Events
    python trail.py ask FILE.kql        run a query and print the answer (- reads it from the keyboard)
    python trail.py cost FILE.kql       how many rows a query reads
    python trail.py test                run every test in tests/
    python trail.py judge [WORLDS [SEED]]
                                        invent small worlds, and compare every function with its judge

It talks to the Kusto emulator on this computer. For a real cluster, set TRAIL_CLUSTER and TRAIL_DATABASE and run `az login`.
"""

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

CLUSTER = os.environ.get("TRAIL_CLUSTER", "http://127.0.0.1:8080").rstrip("/")
DATABASE = os.environ.get("TRAIL_DATABASE", "NetDefaultDB")
HERE = Path(__file__).parent


class TrailError(Exception):
    """Something the person at the keyboard can do something about."""


class NotNow(TrailError):
    """The engine is away or still starting. The same command may work in a moment."""


def token() -> dict:
    """The emulator asks for nothing. A cluster wants a token, and the Azure CLI has one."""
    if CLUSTER.startswith("http://"):
        return {}
    if not hasattr(token, "kept"):
        command = ["az", "account", "get-access-token", "--resource", CLUSTER, "--query", "accessToken", "-o", "tsv"]
        try:
            done = subprocess.run(command, capture_output=True, text=True, check=True)
        except (OSError, subprocess.CalledProcessError) as err:
            raise TrailError("no token for the cluster: install the Azure CLI and run `az login`") from err
        token.kept = {"Authorization": "Bearer " + done.stdout.strip()}
    return token.kept


def kusto(text: str) -> list[dict]:
    """Send a query, or a command (which begins with a dot). Returns the rows."""
    first = post(text)[0]
    kusto.names = [column["ColumnName"] for column in first["Columns"]]
    for row in first["Rows"]:
        if isinstance(row, dict):  # a query that fails half-way says so in place of a row
            raise TrailError(reason(json.dumps(row)))
    return [dict(zip(kusto.names, row)) for row in first["Rows"]]


def post(text: str) -> list[dict]:
    """The whole answer, with everything that the engine says about it."""
    kind = "mgmt" if text.lstrip().startswith(".") else "query"
    body = json.dumps({"db": DATABASE, "csl": text}).encode()
    head = {"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"} | token()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{CLUSTER}/v1/rest/{kind}", body, head), timeout=300) as answer:
            return json.load(answer)["Tables"]
    except urllib.error.HTTPError as err:
        text = err.read().decode()
        raise (NotNow if err.code >= 500 or "temporarily" in text else TrailError)(reason(text)) from None
    except OSError as err:
        raise NotNow(f"no answer from {CLUSTER}: {err}") from None


def reason(text: str) -> str:
    """The useful sentence in a long error."""
    try:
        answer = json.loads(text)
        if "Exceptions" in answer:
            return answer["Exceptions"][0].splitlines()[0]
        error = answer.get("error", {})
        return error.get("@message") or error.get("message") or text[:500]
    except (ValueError, AttributeError, LookupError):
        return text[:500]


def run_file(path: Path) -> None:
    """The commands of one .kql file. There's an empty line between two of them."""
    text = re.sub(r"^//.*\n", "", path.read_text(encoding="utf-8"), flags=re.M)
    for command in re.split(r"\n\n(?=\.)", text.strip()):
        try:
            kusto(command)
        except TrailError as err:
            raise type(err)(f"{path}: {err}") from None


def deploy() -> None:
    """Every .kql file, in the order of the names."""
    for folder in ("tables", "functions"):
        for path in sorted((HERE / folder).glob("*.kql")):
            run_file(path)
    print("deployed")


def load(path: str) -> None:
    rows = Path(path).read_text(encoding="utf-8").splitlines()
    kusto(".clear table Events data")
    for first in range(0, len(rows), 2000):
        answer = kusto(".ingest inline into table Events with (format='json') <|\n" + "\n".join(rows[first : first + 2000]))
        if answer[0]["HasErrors"]:
            raise TrailError("the engine refused the events")
    print(f"{kusto('Events | count')[0]['Count']} events")


def cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    text = str(value)
    if re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:.]+Z", text):  # a time: to the second is enough for people
        return text[:19].replace("T", " ")
    return text


def table(rows: list[dict]) -> str:
    names = kusto.names
    grid = [names, *([cell(row[name]) for name in names] for row in rows)]
    wide = [max(len(line[n]) for line in grid) for n in range(len(names))]
    number = [bool(rows) and all(isinstance(row[name], (int, float)) for row in rows) for name in names]
    text = [
        "  ".join(v.rjust(w) if right else v.ljust(w) for v, w, right in zip(line, wide, number)).rstrip() for line in grid
    ]
    return "\n".join([text[0], "  ".join("-" * w for w in wide), *text[1:]])


def ask(path: str) -> None:
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    print(table(kusto(text)))


def cost(path: str) -> None:
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    told = re.search(r'"input_dataset_statistics":(\{.*?\}),"dataset_statistics"', json.dumps(post(text)).replace("\\", "").replace(" ", ""))
    read = json.loads(told[1])
    print(f"{read['rows']['scanned']} rows read, in {read['extents']['scanned']} of {read['extents']['total']} extents")


def tests() -> list[tuple[str, str]]:
    """Every test: its name, and a query that returns what's wrong. No rows means that it passed."""
    found = []
    for path in sorted((HERE / "tests").glob("*.kql")):
        for part in re.split(r"^// test: ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
            name, query = part.split("\n", 1)
            found.append((f"{path.stem}: {name.strip()}", query.strip()))
    return found


def test() -> None:
    bad = 0
    for name, query in tests():
        try:
            rows = kusto(query)
            trouble = table(rows[:5]) if rows else ""
        except TrailError as err:
            trouble = str(err)
        if trouble:
            bad += 1
            print(f"FAIL {name}\n" + re.sub("^", "     ", trouble, flags=re.M))
    print(f"{len(tests())} tests, {bad} failed")
    if bad:
        raise SystemExit(1)


def main(command: str = "", *rest: str) -> None:
    match command, rest:
        case "deploy", []:
            deploy()
        case "try", [path]:
            run_file(Path(path))
            print(f"deployed {path}")
        case "load", [path]:
            load(path)
        case "ask", [path]:
            ask(path)
        case "cost", [path]:
            cost(path)
        case "test", []:
            test()
        case "judge", [] | [_] | [_, _]:
            from judge.compare import compare  # only here, because it imports this file

            compare(*map(int, rest))
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (TrailError, OSError) as err:
        raise SystemExit(f"trail: {err}") from None
```
:::

:::solution tables/01-events.kql
```kql
// One thing that happened on one machine. Peer is the other side: where a login came from,
// or where a connection went.
.create-merge table Events (
    Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string, Detail: string)
```
:::

:::solution functions/10-broken-in.kql
```kql
// The first try had two steps and mixed up who was guessing. The judge found it. See F3.1.
.create-or-alter function with (docstring = "Many failed logins on the same way, then a good one")
BrokenIn(T: (Id: long, At: datetime, Host: string, Kind: string, Peer: string),
         many: long = 5, within: timespan = 10m) {
    T
    | where Kind in ("login failed", "login")
    | order by Host asc, Peer asc, At asc, Id asc
    | extend Same = Host == prev(Host) and Peer == prev(Peer) and At - prev(At) <= within
    | scan declare (Failures: long = 0, First: datetime, Before: long = 0, Began: datetime) with (
        step all: true =>
            Before = iff(Same, all.Failures, 0),
            Began = all.First,
            Failures = case(Kind == "login", 0, Same, all.Failures + 1, 1),
            First = iff(Same and all.Failures > 0, all.First, At);
    )
    | where Kind == "login" and Before >= many
    | project Host, Peer, First = Began, At, Failures = Before, Id
}
```
:::

:::solution judge/__init__.py
```python
"""One file for each function, with a second and simpler way to work out the answer."""
```
:::

:::solution judge/compare.py
```python
"""Invent small worlds from a seed, ask the engine and the judge, and make the first difference as small as possible.

Every other file in this folder is about one function. It says what a world looks like, how to ask the engine, and what
the right answer is.
"""

import importlib
import json
import random
from pathlib import Path

import trail

AT_ONCE = 250  # worlds in one query


def literal(name: str, value) -> str:
    if name == "At":
        return f"datetime({clock(value)})"
    return f"dynamic({json.dumps(value)})" if isinstance(value, list) else json.dumps(value)


def clock(seconds: int) -> str:
    return f"2026-01-01T{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02}"


def seconds(text: str) -> int:
    """The way back, from the engine's 2026-01-01T00:10:07Z."""
    hours, minutes, rest = text[11:19].split(":")
    return int(hours) * 3600 + int(minutes) * 60 + int(rest)


def ask(check, worlds: list[list[dict]]) -> list[set[tuple]]:
    """All worlds in one query. World 7 has the machines 7/a and 7/b, so the worlds can't touch each other."""
    rows = []
    for number, events in enumerate(worlds):
        for event in events:
            event = {k: check.rename(k, v, f"{number}/") for k, v in event.items()}
            rows.append(", ".join(literal(k, v) for k, v in event.items()))
    table = f"let T = datatable({check.COLUMNS}) [\n" + ",\n".join(rows) + "\n];\n"
    answers: list[set[tuple]] = [set() for _ in worlds]
    for row in trail.kusto(table + check.QUERY):
        world, answer = check.read(row)
        answers[int(world)].add(answer)
    return answers


def differs(check, events: list[dict]) -> bool:
    return bool(events) and ask(check, [events])[0] != check.judge(events)


def shrink(check, events: list[dict]) -> list[dict]:
    """Leave out one event after the other, as long as the two still disagree."""
    n = 0
    while n < len(events):
        smaller = events[:n] + events[n + 1 :]
        if differs(check, smaller):
            events, n = smaller, 0
        else:
            n += 1
    return events


def compare(count: int = 2000, seed: int = 1) -> None:
    bad = False
    for path in sorted(Path(__file__).parent.glob("the_*.py")):
        check = importlib.import_module(f"judge.{path.stem}")
        rng = random.Random(f"{seed} {path.stem}")
        worlds = [check.world(rng) for _ in range(count)]
        answers = [a for first in range(0, count, AT_ONCE) for a in ask(check, worlds[first : first + AT_ONCE])]
        verdicts = [check.judge(events) for events in worlds]
        wrong = [n for n in range(count) if answers[n] != verdicts[n]]
        print(f"{check.NAME}: {count} worlds, {sum(map(bool, verdicts))} with something to find, {len(wrong)} disagreements")
        if wrong:
            bad = True
            by_size = sorted((worlds[n] for n in wrong), key=len)
            alone = next((events for events in by_size[:100] if differs(check, events)), None)
            if alone is None:
                print("    ... but every world alone is right: the function mixes up machines")
                continue
            small = shrink(check, alone)
            for event in small:
                print("   ", *(clock(v)[11:] if k == "At" else v for k, v in event.items() if v != ""), sep="  ")
            print(f"    engine: {sorted(ask(check, [small])[0])}\n    judge:  {sorted(check.judge(small))}")
    if bad:
        raise SystemExit(1)
```
:::

:::solution judge/the_broken_in.py
```python
"""BrokenIn: a good login after at least so many failed ones, from one machine on another. No good login in between, and
no pause longer than ten minutes."""

from .compare import seconds

NAME = "BrokenIn"
COLUMNS = "Id: long, At: datetime, Host: string, Kind: string, Peer: string"
QUERY = "T | invoke BrokenIn(many = 2) | project Host, Id, Failures, First"


def world(rng) -> list[dict]:
    """A few events, close together, on very few machines. Collisions are the point."""
    at, events = 0, []
    for number in range(1, rng.randint(3, 14)):
        at += rng.choice([0, 1, 30, 200, 599, 600, 601])
        kind = rng.choice(["login failed"] * 5 + ["login"] * 2 + ["service"])
        host, peer = rng.choice("ab"), rng.choice("xy")
        events.append({"Id": number, "At": at, "Host": host, "Kind": kind, "Peer": peer})
    return events


def rename(name: str, value, world: str):
    return world + value if name in ("Host", "Peer") else value


def read(row: dict) -> tuple[str, tuple]:
    return row["Host"].split("/")[0], (row["Id"], row["Failures"], seconds(row["First"]))


def judge(events: list[dict], many: int = 2, within: int = 600) -> set[tuple]:
    found = set()
    for n, good in enumerate(events):
        if good["Kind"] != "login":
            continue
        failures, later = 0, good
        for e in reversed(events[:n]):  # walk back in time from the good login
            same_way = (e["Host"], e["Peer"]) == (good["Host"], good["Peer"])
            if not same_way or e["Kind"] not in ("login", "login failed"):
                continue
            if e["Kind"] == "login" or later["At"] - e["At"] > within:
                break
            failures, later = failures + 1, e
        if failures >= many:
            found.add((good["Id"], failures, later["At"]))
    return found
```
:::

:::solution ask/broken-in.kql
```kql
Events
| invoke BrokenIn()
| project Host, Peer, First, At, Failures
| order by At asc
```
:::

:::solution break/1-one-counter.kql
```kql
.create-or-alter function with (docstring = "Many failed logins on the same way, then a good one")
BrokenIn(T: (Id: long, At: datetime, Host: string, Kind: string, Peer: string),
         many: long = 5, within: timespan = 10m) {
    T
    | where Kind in ("login failed", "login")
    | order by At asc, Id asc
    | scan declare (Failures: long = 0, First: datetime) with (
        step guess output = none: Kind == "login failed" =>
            Failures = guess.Failures + 1,
            First = iff(guess.Failures == 0, At, guess.First);
        step good: Kind == "login" and guess.Failures >= many =>
            Failures = guess.Failures,
            First = guess.First;
    )
    | project Host, Peer, First, At, Failures, Id
}
```
:::

:::solution break/2-one-for-each-way.kql
```kql
.create-or-alter function with (docstring = "Many failed logins on the same way, then a good one")
BrokenIn(T: (Id: long, At: datetime, Host: string, Kind: string, Peer: string),
         many: long = 5, within: timespan = 10m) {
    T
    | where Kind in ("login failed", "login")
    | extend Way = strcat(Peer, " to ", Host)
    | partition hint.strategy = native by Way (
        order by At asc, Id asc
        | scan declare (Failures: long = 0, First: datetime) with (
            step guess output = none: Kind == "login failed" =>
                Failures = guess.Failures + 1,
                First = iff(guess.Failures == 0, At, guess.First);
            step good: Kind == "login" and guess.Failures >= many =>
                Failures = guess.Failures,
                First = guess.First;
        ))
    | project Host, Peer, First, At, Failures, Id
}
```
:::

:::solution tests/10-broken-in.kql
```kql
// test: two people who mistype at the same time are two people
datatable(Id: long, At: datetime, Host: string, Kind: string, Peer: string) [
    1, datetime(2026-01-01 00:00), "srv-1", "login failed", "ws-1",
    2, datetime(2026-01-01 00:00), "srv-2", "login failed", "ws-2",
    3, datetime(2026-01-01 00:01), "srv-1", "login",        "ws-1"]
| invoke BrokenIn(many = 2)

// test: a long pause begins a new count
datatable(Id: long, At: datetime, Host: string, Kind: string, Peer: string) [
    1, datetime(2026-01-01 00:00), "srv-1", "login failed", "ws-1",
    2, datetime(2026-01-01 00:20), "srv-1", "login failed", "ws-1",
    3, datetime(2026-01-01 00:21), "srv-1", "login",        "ws-1"]
| invoke BrokenIn(many = 2)

// test: a good login ends the count, and is reported once
datatable(Id: long, At: datetime, Host: string, Kind: string, Peer: string) [
    1, datetime(2026-01-01 00:00), "srv-1", "login failed", "ws-1",
    2, datetime(2026-01-01 00:01), "srv-1", "login failed", "ws-1",
    3, datetime(2026-01-01 00:02), "srv-1", "login",        "ws-1",
    4, datetime(2026-01-01 00:03), "srv-1", "login",        "ws-1"]
| invoke BrokenIn(many = 2)
| summarize Found = make_list(Id)
| where tostring(Found) != "[3]"

// test: the three days have one break-in and one forgotten password
Events
| invoke BrokenIn()
| summarize Found = tostring(make_set(strcat(Peer, " to ", Host)))
| where Found !in ('["ws-33 to srv-05","ws-21 to srv-03"]', '["ws-21 to srv-03","ws-33 to srv-05"]')
```
:::

:::solution .gitignore
```text
data/
__pycache__/
```
:::

## Self-check

> [!CHECK]
> - What does `scan` do with a row that fits no step?
> - Why must the judge not be written like the query?
> - Why are the invented worlds so small?
> - What does "0 disagreements" not tell you?

## Checkpoint

You have one function, and a judge that you trust more than yourself. In F3.2, somebody goes from `srv-03` to another server, and you follow.
