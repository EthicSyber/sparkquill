---
title: "F1.1: Six logs, and no line lost"
group: "Level 1: Solid (blazelens)"
summary: Load six kinds of log as plain text, take each one apart with the operator that fits it, and list every line that couldn't be read, so that nothing disappears without a word.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, blue-team, sentinel]
---
## What you'll build

This is the start of **blazelens**, a project that grows for five lessons. A small company sends you six logs: a firewall, a Linux server, a Windows file server, a cloud service, a VPN and the office's DHCP server. Each one writes in its own way. By the end of the level, one question gives you the whole day of one person, from all six.

First, every line has to be read, or listed as unread:

```text
$ python lens.py ask ask/feeds.kql
Feed      Lines  Unread
--------  -----  ------
firewall   1679       1
cloud       417       2
windows     309       1
sshd        264       0
dhcp         72       0
vpn          39       1
```

## What you'll learn

- Why the raw line is kept, and never changed
- Functions that take a table, so that a parser can be tested without one
- `parse`, `parse-kv`, `parse_csv` and `parse_json`, and which log each one is for
- Three clocks: UTC, hours behind UTC, and a server that shows local time
- How an attacker writes a false address into your log, and how your parser falls for it

## Before you start

You need Python 3.11 or newer, and nothing else to install for it. And you need a place where KQL runs:

- **Linux, Windows or an Intel Mac**: the Kusto emulator, Microsoft's own engine in a container.

  ```bash
  docker run -d --name kusto -e ACCEPT_EULA=Y -m 4G -p 127.0.0.1:8080:8080 \
    mcr.microsoft.com/azuredataexplorer/kustainer-linux:latest
  ```

- **A Mac with an M chip**: the emulator doesn't run there. Use the [free cluster](/kql-reference/where-kql-runs), and make a database for this project only. Then tell the project where it is, and sign in with the Azure CLI:

  ```bash
  export LENS_CLUSTER=https://YOURCLUSTER.REGION.kusto.windows.net LENS_DATABASE=blazelens
  az login --allow-no-subscriptions
  ```

> [!NOTE]
> All output in this level comes from the emulator. The free cluster runs the same engine, but these lessons weren't run on it.

Make a folder `blazelens`, and copy the files at the end of this lesson into it. Then:

```text
$ python make_logs.py
2780 lines in data/logs.jsonl
$ python lens.py deploy
ok  tables/01-raw.kql
ok  functions/10-parse-firewall.kql
ok  functions/11-parse-sshd.kql
ok  functions/12-parse-windows.kql
ok  functions/13-parse-cloud.kql
ok  functions/14-parse-vpn.kql
ok  functions/15-parse-dhcp.kql
ok  functions/20-unread.kql
$ python lens.py load data/logs.jsonl
2780 lines in Raw
```

`make_logs.py` invents a week in December 2026, from a Monday to a Sunday. It always invents the same one, so your output is the same as here. Something happens in that week. Don't read the program too closely if you want to find it yourself.

`lens.py` is the only other program in this level. It sends queries and commands to the engine over HTTP, and prints tables. The work is done in KQL.

## Step 1: keep the line

```kql
// Every line of every log, exactly as it came. Nothing is changed here, ever.
.create-merge table Raw (No: long, Feed: string, Line: string) with (
    docstring = "Every log line as it came"
)
```

That's the only table. A line goes in exactly as it came, with a number and the name of its log. Why not take it apart on the way in, and store clean columns?

Because your parser will be wrong. Not today, but on the day the firewall gets an update. If you kept the lines, you correct a function and the past is right again. If you kept only the columns, whatever you misread is gone. And when somebody asks "how do you know?", the number leads to the line itself.

There's a price: every question reads the text again. For a week of a small company that's nothing. In level 2 you'll keep both.

## Step 2: a parser is a function that takes a table

```kql
.create-or-alter function with (docstring = "Windows logons as columns: 4624 worked, 4625 failed")
ParseWindows(T: (No: long, Feed: string, Line: string)) {
    T
    | where Feed == "windows"
    | extend Part = parse_csv(Line)
    | where array_length(Part) == 6
    | project No, At = todatetime(Part[1]), EventId = toint(Part[0]), Computer = tostring(Part[2]),
              User = tostring(Part[3]), LogonType = toint(Part[4]), Source = tostring(Part[5])
}
```

The parameter `T` is a table, and its columns and their types are written down. You call it with `invoke`, which hands over what's left of the pipe:

```kql
Raw
| invoke ParseWindows()
| project At, EventId, User, LogonType, Source
| order by At asc
| take 3
```

```text
At                   EventId  User       LogonType  Source
-------------------  -------  ---------  ---------  ---------
2026-12-07 07:31:01     4624  CORP\sofi          3  10.0.1.20
2026-12-07 07:41:34     4624  CORP\lena          3  10.0.1.22
2026-12-07 07:44:49     4624  CORP\lena          3  10.0.1.22
```

It would be shorter to begin the function with `Raw`. But then you could only ever test it with what happens to be in `Raw`. This one accepts any table with those three columns, also one that you type into a test.

## Step 3: the right tool for each log

| Log | A line looks like | Tool |
|---|---|---|
| windows | `4624,2026-12-07T07:31:01Z,SRV-...` | `parse_csv` |
| dhcp | `10,12/07/26,08:00:12,Assign,...` | `parse_csv` |
| cloud | `{"eventTime":"...","identity":{...}}` | `parse_json` |
| vpn | `time="2026-12-10 ..." user="Mira Chen"` | `parse-kv` with quotes |
| firewall | `CEF:0\|Cinder\|Gate\|...\|rt=... src=...` | `parse`, then `parse-kv` |
| sshd | `Dec 10 15:06:41 web-01 sshd[7]: Failed...` | `parse`, then a pattern |

**CEF** is a format that many security products can write. Seven fields with `|` between them, and then pairs. The values have no quotes, even if there are spaces in them. A `=` inside of a value is written `\=`. For that, `parse-kv` has a special mode:

```kql
| parse Line with "CEF:" * "|" * "|" * "|" * "|" * "|" * "|" * "|" Pairs
| parse-kv Pairs as (
    rt: long, src: string, dst: string, dpt: int, act: string, ["in"]: long, out: long, request: string
) with (pair_delimiter = " ", kv_delimiter = "=", greedy = true)
```

With `greedy = true`, a value goes on until the next thing that looks like ` name=`. Without it, a value ends at the first space.

`parse-kv` gives you only the names that you ask for, in the type that you ask for. When a pair is missing, you get an empty value and not an error. That's kind, and it's also why step 5 exists.

## Step 4: three clocks

Every parser has to return `At` in UTC. The logs make that harder than it sounds:

- The **VPN** writes `10:50:00 -0500`. `todatetime` understands that, and turns it into 15:50.
- **DHCP** writes `12/07/26`. That's the 7th of December, not the 12th of July, because the month comes first. `todatetime` reads it that way too.
- **sshd** on `web-01` writes `Dec 10 15:06:41`: no year, no zone. The server stands in Berlin, and its clock says so.

For the last one you have to add what the line doesn't say:

```kql
| project No, At = datetime_local_to_utc(Local, "Europe/Berlin"), Host, Result = tostring(Login[0]),
```

`datetime_local_to_utc` knows when summer time begins and ends in Berlin. Subtracting an hour would be right in this week and wrong in July. The year is a parameter with a default. That's a decision, and the practice below shows where it ends.

> [!PITFALL]
> A time that's wrong by an hour gives no error. The line is there, the count is right, and in the timeline of an attack the effect comes before its cause. So the clocks have their own tests.

## Step 5: nothing disappears without a word

```kql
.create-or-alter function with (docstring = "Lines that no parser could give a time to. Somebody should read them")
Unread() {
    let read = union
        (Raw | invoke ParseFirewall()), (Raw | invoke ParseSshd()), (Raw | invoke ParseWindows()),
        (Raw | invoke ParseCloud()), (Raw | invoke ParseVpn()), (Raw | invoke ParseDhcp())
        | where isnotnull(At)
        | project No;
    Raw
    | join kind=leftanti read on No
    | project No, Feed, Line
}
```

A line counts as read when a parser found a time in it. `Unread()` is everything else:

```text
$ python lens.py ask ask/unread.kql
 No  Feed      Line
---  --------  ---------------------------------------------------------------
650  cloud     {"eventTime":"2026-12-08T10:15:00Z","identity":{"user":"Paul...
651  cloud
744  firewall  CEF:0|Cinder|Gate|4.2|100|Connection allowed|3|rt= src=10.0....
802  windows   4624,2026-12-08T13:11:00.0000000Z,SRV-FILE01.corp.example.or...
917  vpn       vpnd restarted, reason: configuration changed
```

Five lines out of 2,780. Look at each one. A cloud event was cut off in the middle, and an empty line came after it. A firewall line has no time. A Windows line ends too early. And the VPN service restarted, which is a normal thing to say, but nobody had told us about that kind of line.

None of them is important today. The point is that you **know** that. A parser that quietly drops what it doesn't understand looks exactly like a quiet network.

`Raw | join kind=leftanti` compares line numbers and not text, so it's still correct when two lines are the same.

## Break it: an address that somebody made up

Here's the usual way to get the address out of a line from sshd. You find it in many hunting queries:

```kql
Raw
| where Feed == "sshd" and Line has "Failed password"
| extend Source = extract(@" from (\S+) port ", 1, Line)
| where ipv4_is_private(Source)
| project No, Source
```

```text
 No  Source
---  ---------
504  10.0.1.21
505  10.0.1.21
506  10.0.1.21
```

Somebody **inside** is guessing passwords on the web server, from 10.0.1.21! That would be one of the laptops. Before you walk over there, look at the lines:

```kql
Raw
| where Line has "10.0.1.21 port 22"
| order by No asc
| project Text = extract(@"sshd\[\d+\]: (.*)", 1, Line)
```

```text
Text
-------------------------------------------------------------------------------------------------
Failed password for invalid user x from 10.0.1.21 port 22 ssh2 from 203.0.113.141 port 41000 ssh2
Failed password for invalid user x from 10.0.1.21 port 22 ssh2 from 203.0.113.141 port 41001 ssh2
Failed password for invalid user x from 10.0.1.21 port 22 ssh2 from 203.0.113.142 port 41002 ssh2
```

The name of the user is `x from 10.0.1.21 port 22 ssh2`. Whoever tries to log in chooses the name, so an attacker chooses a part of your log. The real address is the **last** one in the line, because sshd writes that part itself. `extract` takes the first match.

Our parser is tied to both ends of the text:

```kql
| extend Login = extract_all(
```

`(.*)` takes as much as it can, and ` from (\S+) port \d+ ssh2$` has to stand at the very end. So the false address stays where it belongs, in the name:

```kql
Raw
| invoke ParseSshd()
| where User has "port"
| project No, User, Source
| order by No asc
```

```text
 No  User                           Source
---  -----------------------------  -------------
504  x from 10.0.1.21 port 22 ssh2  203.0.113.141
505  x from 10.0.1.21 port 22 ssh2  203.0.113.141
506  x from 10.0.1.21 port 22 ssh2  203.0.113.142
```

The firewall's log has the same trap. Somebody asked for the web address `/find?q=a src=10.0.1.22`. The firewall escapes the `=` as `\=`, and `parse-kv` in greedy mode takes the first real pair.

> [!PITFALL]
> For each field, ask: who decides what's in here? User names, web addresses, file names and browser names come from outside. A parser that looks for a word somewhere in the line lets strangers fill in your columns.

## Step 6: tests that are queries

```kql
// test: a user name that looks like the rest of the line
datatable(No: long, Feed: string, Line: string) [
    1, "sshd", "Dec 10 15:06:41 web-01 sshd[7]: Failed password for invalid user x from 10.0.0.1 port 22 ssh2 from 203.0.113.5 port 99 ssh2"]
| invoke ParseSshd()
| where Source != "203.0.113.5" or User != "x from 10.0.0.1 port 22 ssh2"
```

A test is a query that returns **what's wrong**. No rows means that it passed. `datatable` types a small table into the query, and since a parser accepts any table, it doesn't matter that these lines never were in `Raw`. When a test fails, you see the row that's wrong, and not only a red cross.

```text
$ python lens.py test
7 tests, 0 failed
```

The last test uses the real data: lines that were read, plus lines that weren't, must be all lines. It will still be there when the next kind of log arrives.

## Practice

**1.** On the 2nd of January 2027, somebody loads the sshd log of the 31st of December. What does `ParseSshd` say about it, and how would you repair that?

:::answer
With the default year, the lines from December are right, and the ones from January are placed in January 2026, a year too early. Give the function the day on which the file arrived, in place of the year. Then compute the time with that year, and when the result lies more than a day **after** the arrival, take the year before. A line can't be written after it arrived.
:::

**2.** The VPN service now also writes lines such as `vpnd restarted, reason: ...`. They aren't mistakes, but they will fill up `Unread()`. What do you do?

:::solution
Don't filter them out in `Unread()`, because then the reason is hidden there. Read them, as what they are:

```kql
| extend Event = iff(isempty(event) and Line startswith "vpnd ", "service", event)
```

But this line has no time in it, so it still can't be placed. Then the honest answer is a list of lines that you know and accept: a function `Known()` with patterns and a reason for each, and `Unread()` shows what's not on it. With a time in `Raw` that says when the line **arrived**, you could place it roughly. That column comes in level 2.
:::

**3.** Why does the test for half a line ask only whether `At` is empty? The user name in that line was readable.

:::answer
`parse_json` can't read half of a JSON text. It gives back the text itself, and every field of it is empty. You could dig out the name with a pattern, but then you'd have an event whose other half is missing, and nobody would see that. Listed as unread, the line is complete, and a person can read it.
:::

## The files

:::solution make_logs.py
```python
"""Write a week of logs from a small company, as messy as real ones. The same seed always gives the same week.

    python make_logs.py          # writes data/logs.jsonl
"""

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

PEOPLE = [  # account, full name, laptop, home address, hours behind UTC at home
    ("mira", "Mira Chen", "WS-01", "203.0.113.80", 0),
    ("omar", "Omar Haddad", "WS-02", "203.0.113.81", 0),
    ("lena", "Lena Vogel", "WS-03", "203.0.113.82", 1),
    ("theo", "Theo Brandt", "WS-04", "203.0.113.83", 0),
    ("ines", "Ines Duarte", "WS-05", "203.0.113.84", 0),
    ("noor", "Noor Aziz", "WS-06", "203.0.113.85", -5),
    ("paul", "Paul Okafor", "WS-07", "203.0.113.86", 0),
    ("sofi", "Sofi Lindqvist", "WS-08", "203.0.113.87", 1),
]
OFFICE, THIEF, DROP = "192.0.2.10", "198.51.100.77", "198.51.100.200"
START = datetime(2026, 12, 7, tzinfo=timezone.utc)  # a Monday
BERLIN = ZoneInfo("Europe/Berlin")
rng = random.Random(1207)
lines: list[tuple[datetime, str, str]] = []


def pick(things):
    return things[int(rng.random() * len(things))]


def between(low: int, high: int) -> int:
    return low + int(rng.random() * (high - low + 1))


def add(at: datetime, feed: str, line: str) -> None:
    lines.append((at, feed, line))


def firewall(at, src, dst, port, act="allow", sent=None, more=""):
    name, number = ("Connection allowed", 100) if act == "allow" else ("Connection denied", 200)
    sent = between(400, 90_000) if sent is None else sent
    size = f" in={between(300, 400_000)} out={sent}" if act == "allow" else ""
    add(at, "firewall", f"CEF:0|Cinder|Gate|4.2|{number}|{name}|3|rt={int(at.timestamp() * 1000)} src={src} "
        f"spt={between(20_000, 60_000)} dst={dst} dpt={port} act={act}{more}{size}")


def sshd(at, text):
    here = at.astimezone(BERLIN)
    add(at, "sshd", f"{here:%b} {here.day:>2} {here:%H:%M:%S} web-01 sshd[{between(900, 32_000)}]: {text}")


def windows(at, event, account, src, kind=3):
    stamp = at.strftime("%Y-%m-%dT%H:%M:%S.") + f"{between(0, 9_999_999):07}Z"
    add(at, "windows", f"{event},{stamp},SRV-FILE01.corp.example.org,CORP\\{account},{kind},{src}")


def cloud(at, account, src, operation, ok=True, thing=None):
    event = {"eventTime": at.strftime("%Y-%m-%dT%H:%M:%SZ"), "identity": {"user": f"{account.capitalize()}@corp.example.org"},
             "sourceIp": src, "operation": operation, "outcome": {"result": "SUCCESS" if ok else "DENIED"}}
    if thing:
        event["resources"] = [{"type": "object", "name": thing}]
    add(at, "cloud", json.dumps(event, separators=(",", ":")))


def vpn(at, name, event, client, assigned, zone=0):
    here = at + timedelta(hours=zone)
    add(at, "vpn", f'time="{here:%Y-%m-%d %H:%M:%S} {zone:+03}00" user="{name}" event={event} client={client} assigned={assigned}')


def dhcp(at, event, address, laptop):
    number, word = {"new": (10, "Assign"), "renew": (11, "Renew"), "release": (12, "Release")}[event]
    add(at, "dhcp", f"{number},{at:%m/%d/%y},{at:%H:%M:%S},{word},{address},{laptop}.corp.example.org")


def work(person, start, end, address, outside):
    """What a person does between two times, from one address."""
    account = person[0]
    minutes = int((end - start).total_seconds() // 60)

    def some_time():
        return start + timedelta(minutes=between(2, minutes - 3), seconds=between(0, 59))

    for _ in range(between(25, 45)):
        firewall(some_time(), address, f"203.0.113.{between(1, 60)}", pick([443, 443, 443, 80]))
    for _ in range(between(3, 9)):
        windows(some_time(), 4624, account, address)
    if rng.random() < 0.3:
        windows(some_time(), 4625, account, address)
    for _ in range(between(5, 14)):
        cloud(some_time(), account, outside, pick(["GetObject", "GetObject", "PutObject", "ListObjects"]),
              rng.random() > 0.03, f"reports/{between(1, 40):02}.pdf")
    if account in ("omar", "theo"):
        for _ in range(between(1, 4)):
            sshd(some_time(), f"Accepted publickey for {pick([account, 'deploy'])} from {address} port {between(20_000, 60_000)} ssh2")


def free(taken: dict, net: str, first: int, at: datetime) -> tuple[int, str]:
    """The lowest address that nobody holds at that time."""
    n = first
    while taken.get(n, START) > at:
        n += 1
    return n, f"{net}.{n}"


def week():
    leases, tunnels = {}, {}
    plan = []
    for day in range(7):
        for person in PEOPLE:
            if day >= 5 and person[0] != "omar":
                continue
            start = START + timedelta(days=day, hours=8, minutes=between(-55, 70), seconds=between(0, 59))
            if person[0] == "noor":
                start += timedelta(hours=5)
            home = person[0] == "noor" or day >= 5 or rng.random() < 0.35
            if day == 3:  # the day it happens
                home = person[0] in ("omar", "lena", "noor")
            plan.append((start, start + timedelta(hours=8, minutes=between(-40, 50)), home, person))
    plan = [p for p in plan if not (p[0].day == 10 and p[3][0] in ("omar", "lena", "noor", "mira"))]
    at = START + timedelta(days=3)
    plan += [
        (at + timedelta(hours=7, minutes=58), at + timedelta(hours=13, minutes=10), True, PEOPLE[1]),
        (at + timedelta(hours=8, minutes=5), at + timedelta(hours=16, minutes=40), False, PEOPLE[0]),
        (at + timedelta(hours=13, minutes=55), at + timedelta(hours=15, minutes=20), True, None),
        (at + timedelta(hours=15, minutes=34), at + timedelta(hours=19, minutes=2), True, PEOPLE[2]),
        (at + timedelta(hours=15, minutes=50), at + timedelta(hours=23, minutes=11), True, PEOPLE[5]),
    ]
    for start, end, home, person in sorted(plan, key=lambda p: p[0]):
        taken, net, first = (tunnels, "10.8.0", 10) if home else (leases, "10.0.1", 20)
        number, address = free(taken, net, first, start)
        taken[number] = end
        if person is None:
            theft(start, end, address)
        elif home:
            vpn(start, person[1], "connected", person[3], address, person[4])
            work(person, start, end, address, person[3])
            vpn(end, person[1], "disconnected", person[3], address, person[4])
        else:
            dhcp(start, "new", address, person[2])
            dhcp(start + timedelta(hours=4), "renew", address, person[2])
            work(person, start, end, address, OFFICE)
            dhcp(end, "release", address, person[2])


def theft(start, end, address):
    """Somebody has Mira's password. Mira is in the office."""
    vpn(start, "Mira Chen", "connected", THIEF, address)
    at = start + timedelta(minutes=6)
    for _ in range(14):
        windows(at, 4625, pick(["administrator", "svc-backup", "svc-backup"]), address)
        at += timedelta(seconds=between(4, 40))
    windows(at, 4624, "svc-backup", address, 10)
    at += timedelta(minutes=5)
    sshd(at, f"Accepted password for deploy from {address} port 51877 ssh2")
    cloud(start + timedelta(minutes=9), "mira", THIEF, "ListBuckets")
    for n in range(40):
        cloud(start + timedelta(minutes=20, seconds=22 * n), "mira", THIEF, "GetObject", True, f"reports/{n + 1:02}.pdf")
    cloud(start + timedelta(minutes=37), "mira", THIEF, "CreateAccessKey")
    for n in range(5):
        firewall(start + timedelta(minutes=48 + 6 * n), address, DROP, 443, sent=between(340_000_000, 420_000_000))
    vpn(end, "Mira Chen", "disconnected", THIEF, address)


def outside_noise():
    """The internet knocks on every door, all the time."""
    for _ in range(420):
        at = START + timedelta(seconds=between(0, 7 * 86_400 - 1))
        src = f"203.0.113.{between(100, 250)}"
        if rng.random() < 0.5:
            sshd(at, f"Failed password for invalid user {pick(['admin', 'test', 'oracle', 'ubuntu', 'pi'])} from {src} port {between(20_000, 60_000)} ssh2")
        else:
            firewall(at, src, "192.0.2.10", pick([22, 23, 445, 3389]), "deny")


def trouble():
    """What goes wrong between a program and its log, and what an attacker writes into it on purpose."""
    at = START + timedelta(days=1, hours=2, minutes=11)
    for n, src in enumerate(["203.0.113.141", "203.0.113.141", "203.0.113.142"]):  # a user name that isn't one
        sshd(at + timedelta(seconds=9 * n), f"Failed password for invalid user x from 10.0.1.21 port 22 ssh2 from {src} port {41_000 + n} ssh2")
    firewall(at + timedelta(hours=9), "203.0.113.143", "192.0.2.10", 443, more=r" request=/find?q\=a src\=10.0.1.22 dst\=10.0.1.1")
    whole = '{"eventTime":"2026-12-08T10:15:00Z","identity":{"user":"Paul@corp.example.org"},"sourceIp":"192.0.2.10","operation":"PutObj'
    add(at + timedelta(hours=8), "cloud", whole)  # cut off
    add(at + timedelta(hours=8, seconds=1), "cloud", "")
    add(at + timedelta(hours=10), "firewall", "CEF:0|Cinder|Gate|4.2|100|Connection allowed|3|rt= src=10.0.1.20 spt=40112 dst=203.0.113.9 dpt=443 act=allow in=512 out=911")
    add(at + timedelta(hours=11), "windows", "4624,2026-12-08T13:11:00.0000000Z,SRV-FILE01.corp.example.org")
    sshd(at + timedelta(hours=12), "Server listening on 0.0.0.0 port 22.")
    add(at + timedelta(hours=13), "vpn", "vpnd restarted, reason: configuration changed")


week()
outside_noise()
trouble()
lines.sort(key=lambda line: line[0])
Path("data").mkdir(exist_ok=True)
with open("data/logs.jsonl", "w", encoding="utf-8", newline="\n") as out:
    for number, (_, feed, line) in enumerate(lines, 1):
        out.write(json.dumps({"No": number, "Feed": feed, "Line": line}) + "\n")
print(f"{len(lines)} lines in data/logs.jsonl")
```
:::

:::solution lens.py
```python
"""blazelens: many log formats, one picture.

    python lens.py deploy             create the tables and functions
    python lens.py load FILE.jsonl    fill the table Raw with the lines of a file
    python lens.py ask FILE.kql       run a query and print the answer (- reads it from the keyboard)
    python lens.py test               run every test in tests/

It talks to the Kusto emulator on this computer. For a real cluster, set LENS_CLUSTER and LENS_DATABASE and run `az login`.
"""

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

CLUSTER = os.environ.get("LENS_CLUSTER", "http://127.0.0.1:8080").rstrip("/")
DATABASE = os.environ.get("LENS_DATABASE", "NetDefaultDB")
HERE = Path(__file__).parent


class LensError(Exception):
    """Something the person at the keyboard can do something about."""


def token() -> dict:
    """The emulator asks for nothing. A cluster wants a token, and the Azure CLI has one."""
    if CLUSTER.startswith("http://"):
        return {}
    if not hasattr(token, "kept"):
        command = ["az", "account", "get-access-token", "--resource", CLUSTER, "--query", "accessToken", "-o", "tsv"]
        try:
            done = subprocess.run(command, capture_output=True, text=True, check=True)
        except (OSError, subprocess.CalledProcessError) as err:
            raise LensError("no token for the cluster: install the Azure CLI and run `az login`") from err
        token.kept = {"Authorization": "Bearer " + done.stdout.strip()}
    return token.kept


def kusto(text: str) -> tuple[list[str], list[list]]:
    """Send a query, or a command (which begins with a dot). Returns the names of the columns, and the rows."""
    kind = "mgmt" if text.lstrip().startswith(".") else "query"
    body = json.dumps({"db": DATABASE, "csl": text}).encode()
    head = {"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"} | token()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{CLUSTER}/v1/rest/{kind}", body, head), timeout=300) as answer:
            first = json.load(answer)["Tables"][0]
    except urllib.error.HTTPError as err:
        raise LensError(reason(err.read().decode())) from None
    except OSError as err:
        raise LensError(f"no answer from {CLUSTER}: {err}") from None
    for row in first["Rows"]:
        if isinstance(row, dict):  # a query that fails half-way says so in place of a row
            raise LensError(reason(json.dumps(row)))
    return [column["ColumnName"] for column in first["Columns"]], first["Rows"]


def reason(text: str) -> str:
    """The useful sentence in a long error."""
    try:
        error = json.loads(text).get("error", {})
        return error.get("@message") or error.get("message") or text[:500]
    except (ValueError, AttributeError):
        return text[:500]


def without_comments(text: str) -> str:
    """A command has to begin with its dot, so the comment lines above it go."""
    return re.sub(r"\A(\s*//[^\n]*\n)+", "", text)


def deploy() -> None:
    for folder in ("tables", "functions"):
        for path in sorted((HERE / folder).glob("*.kql")):
            try:
                kusto(without_comments(path.read_text(encoding="utf-8")))
            except LensError as err:
                raise LensError(f"{folder}/{path.name}: {err}") from None
            print(f"ok  {folder}/{path.name}")


def load(path: str) -> None:
    rows = Path(path).read_text(encoding="utf-8").splitlines()
    kusto(".clear table Raw data")
    for first in range(0, len(rows), 1000):
        kusto(".ingest inline into table Raw with (format='json') <|\n" + "\n".join(rows[first : first + 1000]))
    print(f"{kusto('Raw | count')[1][0][0]} lines in Raw")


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


def table(names: list[str], rows: list[list]) -> str:
    grid = [names, *([cell(value) for value in row] for row in rows)]
    wide = [max(len(line[n]) for line in grid) for n in range(len(names))]
    number = [bool(rows) and all(isinstance(row[n], (int, float)) for row in rows) for n in range(len(names))]
    text = [
        "  ".join(v.rjust(w) if right else v.ljust(w) for v, w, right in zip(line, wide, number)).rstrip() for line in grid
    ]
    return "\n".join([text[0], "  ".join("-" * w for w in wide), *text[1:]])


def ask(path: str) -> None:
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    print(table(*kusto(text)))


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
            names, rows = kusto(query)
            trouble = table(names, rows[:5]) if rows else ""
        except LensError as err:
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
        case "load", [path]:
            load(path)
        case "ask", [path]:
            ask(path)
        case "test", []:
            test()
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (LensError, OSError) as err:
        raise SystemExit(f"lens: {err}") from None
```
:::

:::solution tables/01-raw.kql
```kql
// Every line of every log, exactly as it came. Nothing is changed here, ever.
.create-merge table Raw (No: long, Feed: string, Line: string) with (
    docstring = "Every log line as it came"
)
```
:::

:::solution functions/10-parse-firewall.kql
```kql
.create-or-alter function with (docstring = "Firewall lines (CEF) as columns")
ParseFirewall(T: (No: long, Feed: string, Line: string)) {
    T
    | where Feed == "firewall"
    | parse Line with "CEF:" * "|" * "|" * "|" * "|" * "|" * "|" * "|" Pairs
    | parse-kv Pairs as (
        rt: long, src: string, dst: string, dpt: int, act: string, ["in"]: long, out: long, request: string
    ) with (pair_delimiter = " ", kv_delimiter = "=", greedy = true)
    | project No, At = unixtime_milliseconds_todatetime(rt), Source = src, Target = dst, Port = dpt,
              Action = act, Received = ["in"], Sent = out
}
```
:::

:::solution functions/11-parse-sshd.kql
```kql
.create-or-alter function with (docstring = "sshd on web-01 as columns. It writes no year, and shows the time in Berlin")
ParseSshd(T: (No: long, Feed: string, Line: string), year: int = 2026) {
    T
    | where Feed == "sshd"
    | parse Line with Month: string " " Rest
    | extend Rest = trim_start(" ", Rest)
    | parse Rest with Day: string " " Clock: string " " Host: string " " * ": " Text
    | extend Login = extract_all(
        @"^(Accepted|Failed) (\w+) for (?:invalid user )?(.*) from (\S+) port \d+ ssh2$", Text)[0]
    | extend Local = todatetime(strcat(Month, " ", Day, " ", year, " ", Clock))
    | project No, At = datetime_local_to_utc(Local, "Europe/Berlin"), Host, Result = tostring(Login[0]),
              Method = tostring(Login[1]), User = tostring(Login[2]), Source = tostring(Login[3]), Text
}
```
:::

:::solution functions/12-parse-windows.kql
```kql
.create-or-alter function with (docstring = "Windows logons as columns: 4624 worked, 4625 failed")
ParseWindows(T: (No: long, Feed: string, Line: string)) {
    T
    | where Feed == "windows"
    | extend Part = parse_csv(Line)
    | where array_length(Part) == 6
    | project No, At = todatetime(Part[1]), EventId = toint(Part[0]), Computer = tostring(Part[2]),
              User = tostring(Part[3]), LogonType = toint(Part[4]), Source = tostring(Part[5])
}
```
:::

:::solution functions/13-parse-cloud.kql
```kql
.create-or-alter function with (docstring = "Calls to the cloud's API as columns")
ParseCloud(T: (No: long, Feed: string, Line: string)) {
    T
    | where Feed == "cloud"
    | extend Event = parse_json(Line)
    | project No, At = todatetime(Event.eventTime), User = tostring(Event.identity.user),
              Source = tostring(Event.sourceIp), Operation = tostring(Event.operation),
              Result = tostring(Event.outcome.result), Thing = tostring(Event.resources[0].name)
}
```
:::

:::solution functions/14-parse-vpn.kql
```kql
.create-or-alter function with (docstring = "Tunnels that open and close, as columns")
ParseVpn(T: (No: long, Feed: string, Line: string)) {
    T
    | where Feed == "vpn"
    | parse-kv Line as (["time"]: string, user: string, event: string, client: string, assigned: string)
        with (pair_delimiter = " ", kv_delimiter = "=", quote = '"')
    | project No, At = todatetime(["time"]), User = user, Event = event, Client = client, Assigned = assigned
}
```
:::

:::solution functions/15-parse-dhcp.kql
```kql
.create-or-alter function with (docstring = "Addresses given to laptops in the office, as columns")
ParseDhcp(T: (No: long, Feed: string, Line: string)) {
    T
    | where Feed == "dhcp"
    | extend Part = parse_csv(Line)
    | project No, At = todatetime(strcat(Part[1], " ", Part[2])), Event = tostring(Part[3]),
              Address = tostring(Part[4]), Computer = tostring(Part[5])
}
```
:::

:::solution functions/20-unread.kql
```kql
.create-or-alter function with (docstring = "Lines that no parser could give a time to. Somebody should read them")
Unread() {
    let read = union
        (Raw | invoke ParseFirewall()), (Raw | invoke ParseSshd()), (Raw | invoke ParseWindows()),
        (Raw | invoke ParseCloud()), (Raw | invoke ParseVpn()), (Raw | invoke ParseDhcp())
        | where isnotnull(At)
        | project No;
    Raw
    | join kind=leftanti read on No
    | project No, Feed, Line
}
```
:::

:::solution ask/feeds.kql
```kql
Raw
| summarize Lines = count() by Feed
| join kind=leftouter (Unread() | summarize Unread = count() by Feed) on Feed
| project Feed, Lines, Unread = coalesce(Unread, 0)
| order by Lines desc
```
:::

:::solution ask/unread.kql
```kql
Unread()
| project No, Feed, Line = strcat(substring(Line, 0, 60), iff(strlen(Line) > 60, "...", ""))
| order by No asc
```
:::

:::solution tests/parsers.kql
```kql
// Each test returns what's wrong. No rows means that it passed.

// test: a firewall line with an escaped = in the address that was asked for
datatable(No: long, Feed: string, Line: string) [
    1, "firewall", @"CEF:0|Cinder|Gate|4.2|100|Connection allowed|3|rt=1796635637000 src=203.0.113.5 dst=192.0.2.10 dpt=443 act=allow request=/?src\=10.0.0.1 dst\=10.0.0.2 in=5 out=7"]
| invoke ParseFirewall()
| where not(At == datetime(2026-12-07 09:27:17) and Source == "203.0.113.5" and Target == "192.0.2.10" and Received == 5 and Sent == 7)

// test: the clock of web-01 in winter and in summer
datatable(No: long, Feed: string, Line: string, Expected: datetime) [
    1, "sshd", "Dec 10 15:06:41 web-01 sshd[7]: Accepted password for a from 192.0.2.1 port 1 ssh2", datetime(2026-12-10 14:06:41),
    2, "sshd", "Jul  1 15:06:41 web-01 sshd[7]: Accepted password for a from 192.0.2.1 port 1 ssh2", datetime(2026-07-01 13:06:41)]
| as Cases
| invoke ParseSshd()
| join kind=inner Cases on No
| where isnull(At) or At != Expected

// test: a user name that looks like the rest of the line
datatable(No: long, Feed: string, Line: string) [
    1, "sshd", "Dec 10 15:06:41 web-01 sshd[7]: Failed password for invalid user x from 10.0.0.1 port 22 ssh2 from 203.0.113.5 port 99 ssh2"]
| invoke ParseSshd()
| where Source != "203.0.113.5" or User != "x from 10.0.0.1 port 22 ssh2"

// test: hours behind UTC in the VPN log
datatable(No: long, Feed: string, Line: string) [
    1, "vpn", 'time="2026-12-10 10:50:00 -0500" user="Noor Aziz" event=connected client=203.0.113.85 assigned=10.8.0.11']
| invoke ParseVpn()
| where not(At == datetime(2026-12-10 15:50:00) and User == "Noor Aziz" and Assigned == "10.8.0.11")

// test: DHCP writes the month first
datatable(No: long, Feed: string, Line: string) [1, "dhcp", "10,12/07/26,08:00:12,Assign,10.0.1.20,WS-01.corp.example.org"]
| invoke ParseDhcp()
| where isnull(At) or At != datetime(2026-12-07 08:00:12)

// test: half a line never gets a time
datatable(No: long, Feed: string, Line: string) [
    1, "cloud", '{"eventTime":"2026-12-08T10:15:00Z","identity":{"user":"Paul@corp',
    2, "cloud", ""]
| invoke ParseCloud()
| where isnotnull(At)

// test: every line is either read or listed as unread
let read = toscalar(union
    (Raw | invoke ParseFirewall()), (Raw | invoke ParseSshd()), (Raw | invoke ParseWindows()),
    (Raw | invoke ParseCloud()), (Raw | invoke ParseVpn()), (Raw | invoke ParseDhcp())
    | where isnotnull(At) | count);
print Lines = toscalar(Raw | count), Read = read, Unread = toscalar(Unread() | count)
| where Lines != Read + Unread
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
> - What can you repair if you've kept the raw line, and what if you haven't?
> - What does `invoke` do, and why do the parsers not begin with `Raw`?
> - Which part of a line from sshd can an attacker choose?
> - Why is a query that returns what's wrong a good test?

## Checkpoint

Six logs, six sets of columns, and a short list of what couldn't be read. But "the user" is `CORP\mira` in one of them, `Mira@corp.example.org` in the next and `Mira Chen` in the third. In F1.2 they become one person.
