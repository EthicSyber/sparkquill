---
title: "F4.1: What really happened"
group: "Level 4: Expert (firedrill)"
summary: Invent companies in which you know every attack, and count for each rule what it catches, what it misses and how often it cries wolf.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

A rule fires, or it doesn't. In a real company, you never learn whether it should have. **firedrill** is a place where you do: it invents companies with people and attackers, remembers what it did, and lets your rules look at the events without telling them.

```text
$ python drill.py play
60 worlds, 107018 events, 90 attacks
$ python drill.py ask ask/score.kql
Rule    Attacks  Caught  FalseAlarms
------  -------  ------  -----------
guess        30      30           50
pulse        30      30           59
spread       30      30            1
```

Three rules, and all 90 attacks are caught. In five lessons, you'll see how little that means. An attacker will read your rules. The pipes will break. The company will be another one. And at the end, somebody will put mistakes into the rules, to see whether you'd notice.

## What you'll learn

- *Ground truth*: data in which you know the answer
- What counts as "caught", and what as a false alarm
- Why a rule that's right 97 percent of the time can be useless
- Looking at false alarms by kind

## Step 1: a company from a seed

You need Python 3.11 or newer and a place where KQL runs, as in [level 1](/tracks/kql-full-scale/f1-1-six-logs). Use an empty database. Make a folder `firedrill`, copy the files from the end of this lesson into it, and run `python drill.py deploy`.

`world.py` makes a company with 20 laptops and 5 servers, and lets it live for two days. The most important part is the one about people:

```python
def staff(self, web: bool) -> None:
    """People at work. Some do things that look bad. Without the web, there are far fewer events."""
    forgetful = {self.pick(LAPTOPS): self.between(3, 9) for _ in range(3)}
    ticker = self.pick(LAPTOPS)
    for day in range(2):
        for n, laptop in enumerate(LAPTOPS, 1):
            user, start = f"user{n:02}", day * DAY + 8 * 3600 + self.between(-2400, 3600)
            for _ in range(self.between(4, 9)):
                at, server = start + self.between(0, 8 * 3600), self.pick(SERVERS)
                for miss in range(self.pick([0, 0, 0, 0, 0, 0, 1, 1, 2])):
                    self.add(at - 9 * (miss + 1), server, user, "login failed", laptop)
                self.add(at, server, user, "login", laptop)
            if web:
                self.surf(laptop, user, start)
            if laptop in forgetful and day == 1:  # the password is new since yesterday
                at = start + self.between(0, 900)
                for miss in range(forgetful[laptop]):
                    moment = at + self.between(15, 40) * miss
                    self.add(moment, "srv-1", user, "login failed", laptop)
                self.add(at + 420, "srv-1", user, "login", laptop)
            if web and laptop == ticker:  # somebody wants to know the weather all day long
                for beat in range(48):
                    moment = start + 600 * beat + self.between(0, 5)
                    self.add(moment, laptop, user, "connection", "192.0.2.77")
        for minute in range(0, 1440, 60):  # a task with an expired password. It never gets in
            self.add(
                day * DAY + minute * 60 + 5, "srv-2", "svc-report", "login failed", "srv-3"
            )
    at = DAY + 17 * 3600 + self.between(0, 3600)  # patch evening
    for server in SERVERS[1:]:
        at += self.between(200, 900)
        self.add(at, server, "admin", "login", "srv-1")
```

They mistype. Three of them changed the password yesterday and don't remember. Somebody wants to know the weather all day long. A task with an expired password fails once an hour, for weeks, and nobody cares. An administrator goes through all servers in the evening. **Without these people, every rule is perfect.** If you build a drill for your own company, put your time into the harmless part.

Then comes the attacker, with three tricks: guess a password, call home, and spread from one laptop to other machines. Every second company is attacked. The other ones have a quiet life, and that's just as important.

Each world has a number, and the number is the seed. World 17 is the same today and next year, on your computer and on mine.

## Step 2: write down the truth

```kql
// What the machines said. World is the number of an invented company.
.create-merge table Events (
    World: long, Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string)

// What really happened. No rule may read this.
.create-merge table Truth (
    World: long, Attack: string, Hosts: dynamic, First: datetime, Last: datetime)
```

```kql
Truth
| where World == 1
| project Attack, Hosts = strcat_array(Hosts, " "), First, Last
```

```text
Attack  Hosts                                      First                Last
------  -----------------------------------------  -------------------  -------------------
guess   srv-2 ws-14                                2026-12-21 09:45:43  2026-12-21 09:51:27
pulse   ws-03                                      2026-12-21 12:21:25  2026-12-22 23:00:50
spread  ws-16 srv-4 srv-3 ws-19 ws-06 ws-07 ws-01  2026-12-22 03:00:00  2026-12-22 03:12:13
```

`Truth` is written by the same program that plays the attacker. That's the whole secret. In real data, somebody would have to go through the events and decide what was an attack, and they'd overlook exactly the ones that your rules overlook too.

The three rules are simple ones, as you find them in many collections:

```kql
.create-or-alter function with (docstring = "Many failed logins on the same way, then a good one")
Guess(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
      many: long = 5, within: timespan = 10m) {
    let Good = T | where Kind == "login" | project World, Host, Peer, At;
    T
    | where Kind == "login failed"
    | join kind=inner (Good | project World, Host, Peer, In = At) on World, Host, Peer
    | where At between ((In - within) .. In)
    | summarize Failures = count() by World, Host, Peer, In
    | where Failures >= many
    | summarize Failures = max(Failures), At = min(In) by World, Host, Peer
```

The other two are in the files. `Pulse` looks for a steady pace to an address that few others call, and `Spread` for a machine that logs in on five others within an hour.

## Step 3: what does "caught" mean?

That sounds like an easy question. Take ten minutes for it, because every number in this level depends on the answer.

```kql
// An attack is caught if the rule for it says something about one of its machines, around its
// time. Everything that a rule says about machines without an attack is a false alarm.
.create-or-alter function with (docstring = "Attacks that were caught")
Caught(F: (World: long, Rule: string, At: datetime, Host: string),
       Real: (World: long, Attack: string, Hosts: dynamic, First: datetime, Last: datetime)) {
    Real
    | mv-expand Host = Hosts to typeof(string)
    | join kind=inner F on World, Host
    | where Rule == Attack and At between ((First - 1h) .. (Last + 1h))
    | distinct World, Attack
```

- One attack counts **once**, whether there are three findings about it or thirty.
- The rule must name one of the machines, at about the right time. An alarm on the right machine two days later is no use to anybody.
- The right rule must say it. `Spread` isn't praised for an attack that `Guess` should have found.

And a false alarm is a finding about a machine on which no attacker was. If a rule stumbles upon the attacker for the wrong reason, that's no merit, but it's no false alarm either: somebody will look, and will find something.

## Break it: 97 percent

Your manager wants **one** number. There are 60 companies with 25 machines and two days each, so there are 3,000 times that a machine had a day. How often was the answer right?

```kql
let F = Events | invoke Findings() | project World, Rule, At, Host;
let Days = 60 * 25 * 2;
print Days = Days, FalseAlarms = toscalar(F | invoke Wrong(Truth) | count)
| extend Right = strcat(round(100.0 * (Days - FalseAlarms) / Days, 1), " percent")
| extend RightIfAllRulesAreOff = strcat(round(100.0 * (Days - 90) / Days, 1), " percent")
```

```text
Days  FalseAlarms  Right         RightIfAllRulesAreOff
----  -----------  ------------  ---------------------
3000          110  96.3 percent  97.0 percent
```

Over 96 percent! But look at the last column. Switch off all rules, never raise an alarm, and you're right even more often, because on most days nothing happens. This number is called *accuracy*. When what you look for is rare, it says nothing.

Ask two questions instead, and never put the answers into one number:

- Of all attacks, how many did we catch? This is called **recall**.
- Of all alarms, how many were about an attack? This is called **precision**.

`Guess` has caught 30 of 30. But 50 times, it sent somebody to a person who had forgotten a password. More than every second alarm was for nothing, and after a week, nobody hurries any more.

## Step 4: who cries wolf?

```kql
let F = Events | invoke Findings();
F
| project World, Rule, At, Host
| invoke Wrong(Truth)
| join kind=inner (F | summarize take_any(What) by World, Rule, Host) on World, Rule, Host
| extend Kind = replace_regex(What, "[0-9]+", "N")
| summarize Alarms = count(), Example = take_any(What) by Rule, Kind
| project Rule, Alarms, Example
| order by Rule asc, Alarms desc
```
```text
$ python drill.py ask ask/false-alarms.kql
Rule    Alarms  Example
------  ------  -------------------------------------------
guess       50  7 failed logins from ws-08, then a good one
pulse       59  calls 192.0.2.77 about every 600 s
spread       1  logs in on 5 machines in a short time
```

This is the most useful query of the lesson. It doesn't show 110 alarms but three **kinds** of them, because the numbers in the sentences are replaced by `N` before counting. Two habits make nearly all of the noise: new passwords and the weather. In F4.2 you'll repair both.

## Practice

**1.** Is it fair that every second company in the drill is attacked? What does it do to recall and to precision?

:::answer
For recall it's fine, since that only looks at attacks. You need many of them, or the number says little. For precision it's far from the truth. In reality, there are a hundred or a thousand quiet days for each attack, and all of them bring false alarms. So precision out of a drill is always too good. In F4.4 you'll work it out for a real life.
:::

**2.** Set `Guess` to three failures instead of five, with `Events | invoke Guess(many = 3)`, and send that through `Score`. What do you expect?

:::answer
Nothing gets better, because there's nothing left to catch, and there are more false alarms: everybody who mistypes three times is in. When all attacks are caught, the drill can't tell you any more how good a rule is. It's too easy. That's the next lesson.
:::

**3.** Somebody says: "We don't need invented data. We replay the attack of last year." What's good about it, and what's missing?

:::answer
It's real, and no invention is. Do it as well. But it's one attack, so you learn whether you'd catch **that** one. The rule was probably written after it, for it. And the data of last year has people's names in it, so think about who may see it.
:::

## The files

:::solution world.py
```python
"""Invents a small company for two days, from a seed: 20 laptops, 5 servers, people with habits,
and up to three attacks.

It returns the events and the truth: what the attacker did, on which machines and when. The rules
never see the truth.
"""

import random

DAY = 86400
LAPTOPS = [f"ws-{n:02}" for n in range(1, 21)]
SERVERS = [f"srv-{n}" for n in range(1, 6)]

# What the attacker does if nobody tells them to be careful
ATTACKS = {
    "guess": {"tries": 12, "gap": 30, "sources": 1, "accounts": 1},
    "pulse": {"every": 600, "jitter": 0.2, "addresses": 1, "sleeps": 0},
    "spread": {"machines": 6, "gap": 120, "sources": 1},
}


class World:
    def __init__(self, number: int, seed: int | None = None):
        self.number, self.rng = (
            number,
            random.Random(f"firedrill {number if seed is None else seed}"),
        )
        self.events: list[dict] = []
        self.truth: list[dict] = []

    def between(self, low: int, high: int) -> int:
        return low + int(self.rng.random() * (high - low + 1))

    def pick(self, things):
        return things[int(self.rng.random() * len(things))]

    def add(self, at: float, host: str, user: str, kind: str, peer: str) -> None:
        self.events.append(
            {
                "World": self.number,
                "Id": 0,
                "At": int(at),
                "Host": host,
                "User": user,
                "Kind": kind,
                "Peer": peer,
            }
        )

    def staff(self, web: bool) -> None:
        """People at work. Some do things that look bad. Without the web, there are far fewer events."""
        forgetful = {self.pick(LAPTOPS): self.between(3, 9) for _ in range(3)}
        ticker = self.pick(LAPTOPS)
        for day in range(2):
            for n, laptop in enumerate(LAPTOPS, 1):
                user, start = f"user{n:02}", day * DAY + 8 * 3600 + self.between(-2400, 3600)
                for _ in range(self.between(4, 9)):
                    at, server = start + self.between(0, 8 * 3600), self.pick(SERVERS)
                    for miss in range(self.pick([0, 0, 0, 0, 0, 0, 1, 1, 2])):
                        self.add(at - 9 * (miss + 1), server, user, "login failed", laptop)
                    self.add(at, server, user, "login", laptop)
                if web:
                    self.surf(laptop, user, start)
                if laptop in forgetful and day == 1:  # the password is new since yesterday
                    at = start + self.between(0, 900)
                    for miss in range(forgetful[laptop]):
                        moment = at + self.between(15, 40) * miss
                        self.add(moment, "srv-1", user, "login failed", laptop)
                    self.add(at + 420, "srv-1", user, "login", laptop)
                if web and laptop == ticker:  # somebody wants to know the weather all day long
                    for beat in range(48):
                        moment = start + 600 * beat + self.between(0, 5)
                        self.add(moment, laptop, user, "connection", "192.0.2.77")
            for minute in range(0, 1440, 60):  # a task with an expired password. It never gets in
                self.add(
                    day * DAY + minute * 60 + 5, "srv-2", "svc-report", "login failed", "srv-3"
                )
        at = DAY + 17 * 3600 + self.between(0, 3600)  # patch evening
        for server in SERVERS[1:]:
            at += self.between(200, 900)
            self.add(at, server, "admin", "login", "srv-1")

    def surf(self, laptop: str, user: str, start: int) -> None:
        for _ in range(self.between(8, 16)):
            self.add(
                start + self.between(0, 8 * 3600),
                laptop,
                user,
                "connection",
                f"203.0.113.{self.between(1, 60)}",
            )
        at = start
        while at < start + 8 * 3600:  # updates
            self.add(at, laptop, user, "connection", "203.0.113.200")
            at += self.between(1700, 1900)

    def guess(self, tries: int, gap: int, sources: int, accounts: int) -> None:
        start = at = self.between(9, 14) * 3600 + self.between(0, 3599)
        target, machines = self.pick(SERVERS), self.rng.sample(LAPTOPS, sources)
        names = [f"user{n:02}" for n in self.rng.sample(range(1, 21), accounts)]
        for n in range(tries):
            self.add(at, target, names[n % accounts], "login failed", machines[n % sources])
            at += gap * (0.8 + 0.4 * self.rng.random())
        self.add(
            at, target, names[(tries - 1) % accounts], "login", machines[(tries - 1) % sources]
        )
        self.note("guess", [target, *machines], start, at)

    def pulse(self, every: int, jitter: float, addresses: int, sleeps: int) -> None:
        laptop, start = self.pick(LAPTOPS), self.between(9, 14) * 3600 + self.between(0, 3599)
        at, n = start, 0
        while at < 2 * DAY - 3600:
            at_work = 8 * 3600 <= at % DAY < 17 * 3600
            if self.rng.random() > 0.1 and (at_work or not sleeps):
                self.add(
                    at,
                    laptop,
                    "user" + laptop[-2:],
                    "connection",
                    f"198.51.100.{50 + n % addresses}",
                )
            at, n = at + every * (1 + jitter * (2 * self.rng.random() - 1)), n + 1
        self.note("pulse", [laptop], start, at)

    def spread(self, machines: int, gap: int, sources: int) -> None:
        start = at = DAY + self.between(1, 5) * 3600
        laptops = self.rng.sample(LAPTOPS, sources)
        targets = self.rng.sample([m for m in LAPTOPS + SERVERS if m not in laptops], machines)
        for n, target in enumerate(targets):
            self.add(at, target, "svc-deploy", "login", laptops[n % sources])
            at += gap * (0.8 + 0.4 * self.rng.random())
        self.note("spread", [*laptops, *targets], start, at)

    def note(self, attack: str, hosts: list[str], first: float, last: float) -> None:
        self.truth.append(
            {
                "World": self.number,
                "Attack": attack,
                "Hosts": hosts,
                "First": int(first),
                "Last": int(last),
            }
        )


def invent(
    number: int, attacks: dict | None = None, web: bool = True, seed: int | None = None
) -> World:
    """World number so and so. Every second one is attacked, unless you say what should happen."""
    world = World(number, seed)
    world.staff(web)
    if attacks is None:
        attacks = ATTACKS if number % 2 else {}
    for name, how in attacks.items():
        getattr(world, name)(**(ATTACKS[name] | how))
    world.events.sort(key=lambda e: e["At"])
    for n, event in enumerate(world.events, 1):
        event["Id"] = n
    return world
```
:::

:::solution drill.py
```python
"""firedrill: a drill for your own detection rules.

    python drill.py deploy              create or update everything in the database
    python drill.py try FILE.kql        deploy one file only. `deploy` brings the good one back
    python drill.py play [FIRST LAST]   invent the worlds with these numbers (1 to 60) and send them in
    python drill.py ask FILE.kql        run a query and print the answer (- reads it from the keyboard)
    python drill.py test                run every test in tests/

It talks to the Kusto emulator on this computer. For a real cluster, set DRILL_CLUSTER and
DRILL_DATABASE and run `az login`.
"""

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from world import World, invent

CLUSTER = os.environ.get("DRILL_CLUSTER", "http://127.0.0.1:8080").rstrip("/")
DATABASE = os.environ.get("DRILL_DATABASE", "NetDefaultDB")
HERE = Path(__file__).parent


class DrillError(Exception):
    """Something the person at the keyboard can do something about."""


class NotNow(DrillError):
    """The engine is away or still starting. The same command may work in a moment."""


def token() -> dict:
    """The emulator asks for nothing. A cluster wants a token, and the Azure CLI has one."""
    if CLUSTER.startswith("http://"):
        return {}
    if not hasattr(token, "kept"):
        command = [
            "az",
            "account",
            "get-access-token",
            "--resource",
            CLUSTER,
            "--query",
            "accessToken",
            "-o",
            "tsv",
        ]
        try:
            done = subprocess.run(command, capture_output=True, text=True, check=True)
        except (OSError, subprocess.CalledProcessError) as err:
            raise DrillError(
                "no token for the cluster: install the Azure CLI and run `az login`"
            ) from err
        token.kept = {"Authorization": "Bearer " + done.stdout.strip()}
    return token.kept


def kusto(text: str) -> list[dict]:
    """Send a query, or a command (which begins with a dot). Returns the rows."""
    first = post(text)[0]
    kusto.names = [column["ColumnName"] for column in first["Columns"]]
    for row in first["Rows"]:
        if isinstance(row, dict):  # a query that fails half-way says so in place of a row
            raise DrillError(reason(json.dumps(row)))
    return [dict(zip(kusto.names, row)) for row in first["Rows"]]


def post(text: str) -> list[dict]:
    """The whole answer, with everything that the engine says about it."""
    kind = "mgmt" if text.lstrip().startswith(".") else "query"
    body = json.dumps({"db": DATABASE, "csl": text}).encode()
    head = {
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json",
    } | token()
    try:
        with urllib.request.urlopen(
            urllib.request.Request(f"{CLUSTER}/v1/rest/{kind}", body, head), timeout=300
        ) as answer:
            return json.load(answer)["Tables"]
    except urllib.error.HTTPError as err:
        text = err.read().decode()
        raise (NotNow if err.code >= 500 or "temporarily" in text else DrillError)(
            reason(text)
        ) from None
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


def run_text(text: str, name: str) -> None:
    """The commands of one .kql file. There's an empty line between two of them."""
    text = re.sub(r"^//.*\n", "", text, flags=re.M)
    for command in re.split(r"\n\n(?=\.)", text.strip()):
        try:
            kusto(command)
        except DrillError as err:
            raise type(err)(f"{name}: {err}") from None


def deploy() -> None:
    """Every .kql file, in the order of the names."""
    for folder in ("tables", "functions"):
        for path in sorted((HERE / folder).glob("*.kql")):
            run_text(path.read_text(encoding="utf-8"), path.name)
    print("deployed")


def iso(seconds: int) -> str:
    """Seconds since Monday morning, as a time."""
    return f"{datetime(2026, 12, 21) + timedelta(seconds=seconds):%Y-%m-%dT%H:%M:%SZ}"


def send(table: str, rows: list[dict]) -> None:
    lines = [
        json.dumps({k: iso(v) if k in ("At", "First", "Last") else v for k, v in row.items()})
        for row in rows
    ]
    for first in range(0, len(lines), 5000):
        batch = "\n".join(lines[first : first + 5000])
        if kusto(f".ingest inline into table {table} with (format='json') <|\n{batch}")[0][
            "HasErrors"
        ]:
            raise DrillError(f"the engine refused rows for {table}")


def play(worlds: list[World]) -> None:
    """Throw away the old worlds and send new ones."""
    kusto(".clear table Events data")
    kusto(".clear table Truth data")
    send("Events", [event for world in worlds for event in world.events])
    send("Truth", [attack for world in worlds for attack in world.truth])


def cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    text = str(value)
    if re.fullmatch(
        r"\d{4}-\d\d-\d\dT[\d:.]+Z", text
    ):  # a time: to the second is enough for people
        return text[:19].replace("T", " ")
    return text


def table(rows: list[dict]) -> str:
    names = kusto.names
    grid = [names, *([cell(row[name]) for name in names] for row in rows)]
    wide = [max(len(line[n]) for line in grid) for n in range(len(names))]
    number = [
        bool(rows) and all(isinstance(row[name], (int, float)) for row in rows) for name in names
    ]
    text = [
        "  ".join(
            v.rjust(w) if right else v.ljust(w) for v, w, right in zip(line, wide, number)
        ).rstrip()
        for line in grid
    ]
    return "\n".join([text[0], "  ".join("-" * w for w in wide), *text[1:]])


def ask(path: str) -> None:
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    print(table(kusto(text)))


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
        except DrillError as err:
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
            run_text(Path(path).read_text(encoding="utf-8"), path)
            print(f"deployed {path}")
        case "play", [] | [_, _]:
            first, last = map(int, rest or (1, 60))
            worlds = [invent(number) for number in range(first, last + 1)]
            play(worlds)
            attacks = sum(len(world.truth) for world in worlds)
            print(
                f"{len(worlds)} worlds, {sum(len(world.events) for world in worlds)} events, {attacks} attacks"
            )
        case "ask", [path]:
            ask(path)
        case "test", []:
            test()
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (DrillError, OSError) as err:
        raise SystemExit(f"drill: {err}") from None
```
:::

:::solution tables/01-tables.kql
```kql
// What the machines said. World is the number of an invented company.
.create-merge table Events (
    World: long, Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string)

// What really happened. No rule may read this.
.create-merge table Truth (
    World: long, Attack: string, Hosts: dynamic, First: datetime, Last: datetime)
```
:::

:::solution functions/10-guess.kql
```kql
.create-or-alter function with (docstring = "Many failed logins on the same way, then a good one")
Guess(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
      many: long = 5, within: timespan = 10m) {
    let Good = T | where Kind == "login" | project World, Host, Peer, At;
    T
    | where Kind == "login failed"
    | join kind=inner (Good | project World, Host, Peer, In = At) on World, Host, Peer
    | where At between ((In - within) .. In)
    | summarize Failures = count() by World, Host, Peer, In
    | where Failures >= many
    | summarize Failures = max(Failures), At = min(In) by World, Host, Peer
    | project World, Rule = "guess", At, Host,
        What = strcat(Failures, " failed logins from ", Peer, ", then a good one")
}
```
:::

:::solution functions/20-pulse.kql
```kql
.create-or-alter function with (docstring = "Calls at a steady pace, to a rare address")
Pulse(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
      unsteady: real = 0.25, least: long = 12) {
    let Middle = (list: dynamic) { tolong(array_sort_asc(list)[array_length(list) / 2]) };
    let Calls = T | where Kind == "connection";
    Calls
    | order by World asc, Host asc, Peer asc, At asc
    | extend Same = World == prev(World) and Host == prev(Host) and Peer == prev(Peer)
    | extend Gap = iff(Same, datetime_diff("second", At, prev(At)), long(null))
    | summarize Times = count(), Gaps = make_list(Gap), At = min(At) by World, Host, Peer
    | where Times >= least
    | extend Every = Middle(Gaps)
    | mv-apply Gap = Gaps to typeof(long) on (summarize Away = make_list(abs(Gap - Every)))
    | extend Off = Middle(Away)
    | where Every >= 60 and Off <= unsteady * Every
    | join kind=inner (
        Calls | summarize Machines = count_distinct(Host) by World, Peer
        ) on World, Peer
    | where Machines <= 2
    | project World, Rule = "pulse", At, Host,
        What = strcat("calls ", Peer, " about every ", Every, " s")
}
```
:::

:::solution functions/30-spread.kql
```kql
.create-or-alter function with (docstring = "One machine logs in on many others in a short time")
Spread(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
       many: long = 5, within: timespan = 1h) {
    let Logins = T | where Kind == "login" | project World, Peer, Host, At;
    Logins
    | join kind=inner (Logins | project World, Peer, Next = Host, Then = At) on World, Peer
    | where Then between (At .. (At + within))
    | summarize Machines = count_distinct(Next) by World, Peer, At
    | where Machines >= many
    | summarize Machines = max(Machines), At = min(At) by World, Peer
    | project World, Rule = "spread", At, Host = Peer,
        What = strcat("logs in on ", Machines, " machines in a short time")
}
```
:::

:::solution functions/40-findings.kql
```kql
.create-or-alter function with (docstring = "What all the rules say")
Findings(T: (World: long, Id: long, At: datetime, Host: string, User: string, Kind: string,
             Peer: string)) {
    union (T | invoke Guess()), (T | invoke Pulse()), (T | invoke Spread())
}
```
:::

:::solution functions/50-score.kql
```kql
// An attack is caught if the rule for it says something about one of its machines, around its
// time. Everything that a rule says about machines without an attack is a false alarm.
.create-or-alter function with (docstring = "Attacks that were caught")
Caught(F: (World: long, Rule: string, At: datetime, Host: string),
       Real: (World: long, Attack: string, Hosts: dynamic, First: datetime, Last: datetime)) {
    Real
    | mv-expand Host = Hosts to typeof(string)
    | join kind=inner F on World, Host
    | where Rule == Attack and At between ((First - 1h) .. (Last + 1h))
    | distinct World, Attack
}

.create-or-alter function with (docstring = "Alarms about nothing, each rule and machine once")
Wrong(F: (World: long, Rule: string, At: datetime, Host: string),
      Real: (World: long, Attack: string, Hosts: dynamic, First: datetime, Last: datetime)) {
    let Touched = Real
        | mv-expand Host = Hosts to typeof(string)
        | join kind=inner F on World, Host
        | where At between ((First - 1h) .. (Last + 1h))
        | distinct World, Rule, Host;
    F
    | distinct World, Rule, Host
    | join kind=leftanti Touched on World, Rule, Host
}

.create-or-alter function with (docstring = "One line for each rule")
Score(F: (World: long, Rule: string, At: datetime, Host: string),
      Real: (World: long, Attack: string, Hosts: dynamic, First: datetime, Last: datetime)) {
    let Found = materialize(F | project World, Rule, At, Host);
    Real
    | summarize Attacks = count() by Rule = Attack
    | join kind=leftouter (
        Found | invoke Caught(Real) | summarize Caught = count() by Rule = Attack
        ) on Rule
    | join kind=leftouter (
        Found | invoke Wrong(Real) | summarize FalseAlarms = count() by Rule
        ) on Rule
    | project Rule, Attacks, Caught = coalesce(Caught, 0), FalseAlarms = coalesce(FalseAlarms, 0)
    | order by Rule asc
}
```
:::

:::solution ask/false-alarms.kql
```kql
let F = Events | invoke Findings();
F
| project World, Rule, At, Host
| invoke Wrong(Truth)
| join kind=inner (F | summarize take_any(What) by World, Rule, Host) on World, Rule, Host
| extend Kind = replace_regex(What, "[0-9]+", "N")
| summarize Alarms = count(), Example = take_any(What) by Rule, Kind
| project Rule, Alarms, Example
| order by Rule asc, Alarms desc
```
:::

:::solution ask/score.kql
```kql
Events
| invoke Findings()
| invoke Score(Truth)
```
:::

:::solution tests/30-score.kql
```kql
// test: one attack is caught once, and only a machine without an attack is a false alarm
let Real = datatable(World: long, Attack: string, Hosts: dynamic, First: datetime, Last: datetime) [
    1, "guess", dynamic(["a", "b"]), datetime(2026-12-21 10:00), datetime(2026-12-21 11:00),
    2, "guess", dynamic(["a"]),      datetime(2026-12-21 10:00), datetime(2026-12-21 11:00)];
datatable(World: long, Rule: string, At: datetime, Host: string) [
    1, "guess", datetime(2026-12-21 10:30), "a",
    1, "guess", datetime(2026-12-21 10:40), "b",
    1, "guess", datetime(2026-12-21 10:30), "c",
    2, "guess", datetime(2026-12-21 20:00), "a"]
| invoke Score(Real)
| where Attacks != 2 or Caught != 1 or FalseAlarms != 2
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
> - Why does the drill need people who do nothing bad?
> - When is an attack caught, and what's a false alarm?
> - Why is accuracy of no use here?
> - What are recall and precision?

## Checkpoint

You can measure a rule. So far, the attacker does what everybody expects. In F4.2, they've read your rules.
