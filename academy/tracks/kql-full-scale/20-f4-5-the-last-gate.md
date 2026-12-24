---
title: "F4.5: The last gate"
group: "Level 4: Expert (firedrill)"
summary: Put mistakes into your own rules to test the tests, promise what the rules must catch, and build the gate that every change has to pass.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

One command between a changed rule and the live system. It runs the tests, checks the promises, and then puts 16 mistakes into the rules, one after the other, to see whether anybody notices:

```text
$ bash check.sh
deployed
60 worlds, 116236 events, 90 attacks
16 tests, 0 failed
all promises kept in 60 worlds
  tests  -       events aren't made single
  tests  -       names of peers keep their capitals
  tests  worlds  every account is strange everywhere
  tests  worlds  home is where somebody is least often
  tests  worlds  failures after the good login count
  tests  -       patience is enough to get through
  -      worlds  failures of all machines are mixed
  tests  -       calls are counted, and not hours
  tests  -       popular networks count too
  tests  worlds  every address counts for itself
  -      worlds  servers count too
  -      worlds  one other visitor makes a machine busy
  tests  -       patience is enough to get through
  tests  -       a machine that logs in on itself counts
  tests  worlds  one sign more than promised is needed
  tests  -       exceptions never end
16 mistakes planted, 0 unnoticed
```

## What you'll learn

- *Mutation testing*: testing the tests
- Why a green test can be worth nothing
- Finding a line of code that does nothing
- Promises as numbers, and a gate
- What a drill can't show

## Step 1: promises

What may somebody rely on who builds on your rules? Write it down, so that a program can check it:

```json
{
  "worlds": [221, 280],
  "guess": { "caught": 24, "false": 3 },
  "pulse": { "caught": 27, "false": 3 },
  "spread": { "caught": 24, "false": 9 }
}
```

The gate invents the worlds 221 to 280, which nobody has used for tuning, and compares. The numbers have some room: `spread` caught 27 of 30 in F4.4, and 24 are promised. A promise without any room fails each time that somebody changes a little thing, and after the third time, people stop looking.

```python
def broken() -> list[str]:
    """The promises that aren't kept. The worlds have to be there already."""
    words = []
    for row in drill.kusto("Events | invoke Findings() | invoke Score(Truth)"):
        promise = PROMISES[row["Rule"]]
        if row["Caught"] < promise["caught"]:
            words.append(
                f"{row['Rule']} caught {row['Caught']} of {row['Attacks']}, and promised {promise['caught']}"
            )
        if row["FalseAlarms"] > promise["false"]:
            words.append(
                f"{row['Rule']} had {row['FalseAlarms']} false alarms, and promised {promise['false']} at most"
            )
    return words
```

## Step 2: test the tests

You have ten tests, and all of them pass. Would they fail if a rule were wrong? There's a simple way to find out: **make it wrong**.

```python
PLANTED = [
    (
        "05-clean",
        "summarize take_any(At, Host, User, Kind, Peer) by World, Id",
        "where true",
        "events aren't made single",
    ),
    ("05-clean", "Peer = tolower(Peer)", "Peer = Peer", "names of peers keep their capitals"),
    ("10-guess", "Peer != Home", "true", "every account is strange everywhere"),
    (
        "10-guess",
        "arg_max(Times, Peer)",
        "arg_min(Times, Peer)",
        "home is where somebody is least often",
    ),
    (
        "10-guess",
        "((In - within) .. In)",
        "(In .. (In + within))",
        "failures after the good login count",
    ),
    (
        "10-guess",
        "within: timespan = 12h",
        "within: timespan = 10m",
        "patience is enough to get through",
    ),
    (
        "10-guess",
        "on World, Host, Peer\n    | where At",
        "on World, Host\n    | where At",
        "failures of all machines are mixed",
    ),
    ("20-pulse", "count_distinct(bin(At, 1h))", "count()", "calls are counted, and not hours"),
```

Each line has a file, a piece of text in it, what to put in its place, and what's wrong then. These are mistakes that really happen: `<=` for `>=`, a forgotten column in a `join`, a window in the wrong direction. The program deploys the broken rule, runs all tests and checks the promises. If something complains, the mistake has been noticed.

## Break it: eight of seventeen

Here's the first run, with the tests that you had at the end of F4.4:

```text
$ python drill.py test
10 tests, 0 failed
$ python gate.py --planted
all promises kept in 60 worlds
  -      -       events aren't made single
  tests  -       names of peers keep their capitals
  tests  worlds  every account is strange everywhere
  -      -       an account without a home isn't strange
  tests  worlds  home is where somebody is least often
  tests  worlds  failures after the good login count
  -      -       patience is enough to get through
  -      worlds  failures of all machines are mixed
  -      -       calls are counted, and not hours
  -      -       popular networks count too
  tests  worlds  every address counts for itself
  -      worlds  servers count too
  -      worlds  one other visitor makes a machine busy
  -      -       patience is enough to get through
  -      -       a machine that logs in on itself counts
  tests  worlds  one sign more than promised is needed
  -      -       exceptions never end
17 mistakes planted, 8 unnoticed
```

Eight mistakes went through, and all of the lights were green. You could switch off the removal of doubles, and nobody would say a word. Look at three of them.

**"events aren't made single".** But there was a test for this, in F4.3! Here it is once more:

```kql
// test: an event that arrives twice counts once
let T = range Id from 1 to 4 step 1
    | project World = 1, Id, At = datetime(2026-12-21 10:00) + Id * 1m, Host = "srv-1",
        User = "user09", Kind = iff(Id == 4, "login", "login failed"), Peer = "ws-01";
union T, T, T
| invoke Findings()
```

Three failures are tripled, and nothing may be reported. But `user09` has only one good login in this test, and it's from `ws-01`. So that's where the account is at home, and `Guess` never reports anybody at home, whether there are three failures or nine hundred. **The test was green for the wrong reason.** A test that expects "nothing" is always in danger of this. The new one first makes sure that the account is at home elsewhere, and expects a number:

```kql
// test: an event that arrives twice counts once
let T = datatable(
    World: long, Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string) [
    1, 1, datetime(2026-12-21 08:00), "srv-2", "user09", "login",        "ws-09",
    1, 2, datetime(2026-12-21 08:01), "srv-2", "user09", "login",        "ws-09",
    1, 3, datetime(2026-12-21 10:01), "srv-1", "user09", "login failed", "ws-01",
    1, 4, datetime(2026-12-21 10:02), "srv-1", "user09", "login failed", "ws-01",
    1, 5, datetime(2026-12-21 10:03), "srv-1", "user09", "login",        "ws-01"];
union T, T, T
| invoke Signs()
| where Rule == "guess"
| summarize Strength = max(Strength)
| where Strength != 2
```

**"an account without a home isn't strange".** The rule had a condition, `Peer != Home or Home == ""`, and without the second half, everything is still the same. Think it through: if an account has no home, `Home` is empty, and `Peer` never is. So they're different anyway. No test could ever notice the mistake, because **it isn't one**. The line did nothing. It's gone now, and the rule is shorter.

**"patience is enough to get through".** That's the ten-minute window from F4.1. Somebody could put it back, for speed perhaps, and with it the hole that you closed in F4.2. The attacks in the promised worlds are all quick, so the promises can't see it either. Every hole that `evade.py` has found and that you've closed needs a test of its own.

The five others got tests, too:

```kql
// test: somebody with a lot of patience
let T = range Id from 1 to 7 step 1
    | project World = 1, Id, At = datetime(2026-12-21 08:00) + Id * 90m, Host = "srv-1",
        User = "user09", Kind = iff(Id == 7, "login", "login failed"), Peer = "ws-01";
let Home = range Id from 11 to 13 step 1
    | project World = 1, Id, At = datetime(2026-12-21 08:00) + Id * 1m, Host = "srv-2",
        User = "user09", Kind = "login", Peer = "ws-09";
union T, Home
| invoke Findings()
| summarize Rules = make_set(Rule)
| where Rules !has "guess"

// test: a hundred calls in one hour are one hour
range Id from 1 to 100 step 1
| project World = 1, Id, At = datetime(2026-12-21 10:00) + Id * 30s, Host = "ws-01",
    User = "user01", Kind = "connection", Peer = "198.51.100.1"
| invoke Findings()

// test: what three machines talk to all night isn't strange
range Id from 0 to 89 step 1
| project World = 1, Id, At = datetime(2026-12-21) + (Id / 3) * 1h, Host = strcat("ws-0", Id % 3),
    User = "user01", Kind = "connection", Peer = "198.51.100.1"
| invoke Findings()

// test: a slow walk through five laptops
range Id from 1 to 5 step 1
| project World = 1, Id, At = datetime(2026-12-21 03:00) + Id * 3h, Host = strcat("ws-1", Id),
    User = "svc", Kind = "login", Peer = "ws-01"
| invoke Findings()
| count
| where Count != 1

// test: a machine that logs in on itself goes nowhere
range Id from 1 to 4 step 1
| project World = 1, Id, At = datetime(2026-12-21 03:00) + Id * 1m,
    Host = iff(Id == 4, "ws-01", strcat("ws-1", Id)), User = "svc", Kind = "login", Peer = "ws-01"
| invoke Findings()

// test: an exception ends
datatable(Rule: string, Thing: string, Ends: datetime) [
    "pulse", "192.0.2.0/24",    datetime(2026-12-20),
    "pulse", "198.51.100.0/24", datetime(2027-01-01)]
| invoke Valid(datetime(2026-12-21))
| where Thing != "198.51.100.0/24"
```

> [!TIP]
> When you repair a rule, first write the test that fails, and only then repair. Then you've seen it fail once, and you know that it can.

## Step 3: who noticed what?

Go back to the table at the top. Three mistakes were only noticed by the worlds, and eight only by the tests. You need both. A test knows one situation exactly. The worlds know what happens when everything comes together.

It takes some seconds for each mistake, so it isn't something for every keystroke. Before a change goes live, it's well spent.

## Step 4: the gate

```bash
#!/usr/bin/env bash
# The way to the live rules, here and on GitHub: tests, promises, planted mistakes
set -euo pipefail
cd "$(dirname "$0")"
for try in $(seq 60); do
  if echo 'print 1' | python drill.py ask - >/dev/null 2>&1; then break; fi
  if [ "$try" = 60 ]; then echo "the engine doesn't answer" >&2; exit 1; fi
  sleep 2
done
python drill.py deploy
python drill.py play 101 160
python drill.py test
python gate.py --planted
```

A change to a rule goes this way: somebody writes it, a second person reads it, `check.sh` runs on GitHub, and only then is it deployed. If a promise can't be kept any more, that isn't forbidden. But then somebody has to change `promises.json`, in the same change, where everybody can see it. "We now catch 20 of 30, because the alarms were too many" is a decision. It shouldn't happen by accident.

The dates in `Findings` are fixed, because the worlds always play in the same week. In your own system, use `now()` for the end of the exceptions, and keep the parameter `day`, so that it can still be tested. The workflow file is written like the one in F1.5, and it hasn't been run on GitHub.

## What the drill can't show

You've built a machine that says "all promises kept". That sentence is dangerous, so write down next to it what it doesn't mean:

- **The attacker comes from your head.** They only use tricks that somebody has thought of. Read reports about real attacks, and bring each new trick into `world.py`.
- **The people do, too.** The real ones are stranger.
- **Only what's in the table can be seen.** If a machine sends nothing, every rule about it is worth nothing, and all of the lights are green.
- **An alarm isn't an answer.** Whether somebody reads it at three in the morning and knows what to do isn't in any score. That has to be practiced with people, and it's the better part of a real drill.

## Practice

**1.** Plant three more mistakes. Which ones would you choose?

:::answer
The ones that you've made yourself, or that you've seen in a review. Some good candidates: `min` for `max` in a `summarize`, `leftouter` for `inner`, a forgotten `distinct`, a limit that's off by one, a comparison with capital letters. Look at the history of your rules: every repair in it is a mistake that somebody really made.
:::

**2.** Somebody writes a program that plants mistakes everywhere by itself: it turns around each comparison and removes each line. It finds 300 that nobody notices. What do you do with them?

:::answer
Don't write 300 tests. Many of them will be like the condition with the home: they change nothing that matters. Begin with those in the lines that decide whether there's an alarm. And look out for lines that can be removed altogether without anybody noticing, because perhaps they should be.
:::

**3.** A real attack gets past all three rules. What do you change, and in which order?

:::answer
First `world.py`: teach the drill to play this attack, with its knobs. Then run it, and see that it isn't caught. If it is, the drill doesn't play it correctly yet, or the events never arrived. Then repair the rule, or write a new one, and look at the false alarms, the budget and the holes. Then the test and the promise. The rule comes third, although everybody wants to begin with it.
:::

## The files

:::solution gate.py
```python
"""The last gate before the rules go live: are the promises kept, in worlds without any tuning?

python gate.py            check promises.json
python gate.py --planted  put mistakes into the rules, one after the other, and see who notices
"""

import json
import sys

import drill
from world import invent

PROMISES = json.loads((drill.HERE / "promises.json").read_text(encoding="utf-8"))
PLANTED = [
    (
        "05-clean",
        "summarize take_any(At, Host, User, Kind, Peer) by World, Id",
        "where true",
        "events aren't made single",
    ),
    ("05-clean", "Peer = tolower(Peer)", "Peer = Peer", "names of peers keep their capitals"),
    ("10-guess", "Peer != Home", "true", "every account is strange everywhere"),
    (
        "10-guess",
        "arg_max(Times, Peer)",
        "arg_min(Times, Peer)",
        "home is where somebody is least often",
    ),
    (
        "10-guess",
        "((In - within) .. In)",
        "(In .. (In + within))",
        "failures after the good login count",
    ),
    (
        "10-guess",
        "within: timespan = 12h",
        "within: timespan = 10m",
        "patience is enough to get through",
    ),
    (
        "10-guess",
        "on World, Host, Peer\n    | where At",
        "on World, Host\n    | where At",
        "failures of all machines are mixed",
    ),
    ("20-pulse", "count_distinct(bin(At, 1h))", "count()", "calls are counted, and not hours"),
    ("20-pulse", "Machines <= 2", "Machines <= 200", "popular networks count too"),
    (
        "20-pulse",
        'strcat(extract(@"^\\d+\\.\\d+\\.\\d+", 0, Peer), ".0/24")',
        "Peer",
        "every address counts for itself",
    ),
    ("30-spread", "Visitors <= 3", "Visitors <= 300", "servers count too"),
    ("30-spread", "Visitors <= 3", "Visitors <= 1", "one other visitor makes a machine busy"),
    (
        "30-spread",
        "within: timespan = 1d",
        "within: timespan = 1h",
        "patience is enough to get through",
    ),
    ("30-spread", " and Peer != Host", "", "a machine that logs in on itself counts"),
    (
        "40-findings",
        "Strength >= Limit",
        "Strength > Limit",
        "one sign more than promised is needed",
    ),
    ("40-findings", "where Ends > day", "where true", "exceptions never end"),
]


def broken() -> list[str]:
    """The promises that aren't kept. The worlds have to be there already."""
    words = []
    for row in drill.kusto("Events | invoke Findings() | invoke Score(Truth)"):
        promise = PROMISES[row["Rule"]]
        if row["Caught"] < promise["caught"]:
            words.append(
                f"{row['Rule']} caught {row['Caught']} of {row['Attacks']}, and promised {promise['caught']}"
            )
        if row["FalseAlarms"] > promise["false"]:
            words.append(
                f"{row['Rule']} had {row['FalseAlarms']} false alarms, and promised {promise['false']} at most"
            )
    return words


def failing() -> int:
    """How many tests fail."""
    count = 0
    for _, query in drill.tests():
        try:
            count += bool(drill.kusto(query))
        except drill.DrillError:
            count += 1
    return count


def planted() -> int:
    unnoticed = 0
    for name, good, bad, what in PLANTED:
        path = drill.HERE / "functions" / f"{name}.kql"
        text = path.read_text(encoding="utf-8")
        if text.count(good) != 1:
            raise drill.DrillError(f"{name}: can't plant '{what}', because the place has changed")
        drill.run_text(text.replace(good, bad), name)
        tests, promises = failing(), len(broken())
        drill.run_text(text, name)
        unnoticed += not (tests or promises)
        print(f"  {'tests' if tests else '-':7}{'worlds' if promises else '-':8}{what}")
    print(f"{len(PLANTED)} mistakes planted, {unnoticed} unnoticed")
    return unnoticed


def main(*how: str) -> None:
    first, last = PROMISES["worlds"]
    drill.play([invent(number) for number in range(first, last + 1)])
    words = broken()
    print("\n".join(words) or f"all promises kept in {last - first + 1} worlds")
    if words or (how == ("--planted",) and planted()):
        raise SystemExit(1)


if __name__ == "__main__":
    main(*sys.argv[1:])
```
:::

:::solution promises.json
```json
{
  "worlds": [221, 280],
  "guess": { "caught": 24, "false": 3 },
  "pulse": { "caught": 27, "false": 3 },
  "spread": { "caught": 24, "false": 9 }
}
```
:::

:::solution functions/10-guess.kql
```kql
// Accounts are at home on the machine from which they log in most often. Mistyping at home is
// normal. Failing somewhere else isn't, with one account or many, in ten minutes or ten hours.
.create-or-alter function with (
    docstring = "Failed logins with accounts that don't belong there, and then a good one")
Guess(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
      many: long = 1, within: timespan = 12h) {
    let Home = T
        | where Kind == "login"
        | summarize Times = count() by World, User, Peer
        | summarize arg_max(Times, Peer) by World, User
        | project World, User, Home = Peer;
    let Strange = T
        | where Kind in ("login", "login failed")
        | join kind=leftouter Home on World, User
        | where Peer != Home;
    Strange
    | where Kind == "login failed"
    | join kind=inner (
        T | where Kind == "login" | project World, Host, Peer, In = At
        ) on World, Host, Peer
    | where At between ((In - within) .. In)
    | summarize Failures = count(), Accounts = count_distinct(User) by World, Host, Peer, In
    | where Failures >= many
    | as Tries
    | join kind=inner (
        Tries | summarize Failures = max(Failures) by World, Host, Peer  // the strongest sign ...
        ) on World, Host, Peer, Failures
    | summarize arg_min(In, Failures, Accounts) by World, Host, Peer  // ... at its earliest
    | project World, Rule = "guess", At = In, Host, Strength = Failures, Thing = Peer,
        What = strcat(Failures, " failed logins with ", Accounts, " strange accounts from ", Peer,
            ", then a good one")
}
```
:::

:::solution tests/20-pipes.kql
```kql
// test: an event that arrives twice counts once
let T = datatable(
    World: long, Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string) [
    1, 1, datetime(2026-12-21 08:00), "srv-2", "user09", "login",        "ws-09",
    1, 2, datetime(2026-12-21 08:01), "srv-2", "user09", "login",        "ws-09",
    1, 3, datetime(2026-12-21 10:01), "srv-1", "user09", "login failed", "ws-01",
    1, 4, datetime(2026-12-21 10:02), "srv-1", "user09", "login failed", "ws-01",
    1, 5, datetime(2026-12-21 10:03), "srv-1", "user09", "login",        "ws-01"];
union T, T, T
| invoke Signs()
| where Rule == "guess"
| summarize Strength = max(Strength)
| where Strength != 2

// test: capitals make no difference
datatable(
    World: long, Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string) [
    1, 1, datetime(2026-12-21), "SRV-1", "User01", "login", "WS-01"]
| invoke Clean()
| where Host != "srv-1" or User != "user01" or Peer != "ws-01"
```
:::

:::solution tests/50-planted.kql
```kql
// test: somebody with a lot of patience
let T = range Id from 1 to 7 step 1
    | project World = 1, Id, At = datetime(2026-12-21 08:00) + Id * 90m, Host = "srv-1",
        User = "user09", Kind = iff(Id == 7, "login", "login failed"), Peer = "ws-01";
let Home = range Id from 11 to 13 step 1
    | project World = 1, Id, At = datetime(2026-12-21 08:00) + Id * 1m, Host = "srv-2",
        User = "user09", Kind = "login", Peer = "ws-09";
union T, Home
| invoke Findings()
| summarize Rules = make_set(Rule)
| where Rules !has "guess"

// test: a hundred calls in one hour are one hour
range Id from 1 to 100 step 1
| project World = 1, Id, At = datetime(2026-12-21 10:00) + Id * 30s, Host = "ws-01",
    User = "user01", Kind = "connection", Peer = "198.51.100.1"
| invoke Findings()

// test: what three machines talk to all night isn't strange
range Id from 0 to 89 step 1
| project World = 1, Id, At = datetime(2026-12-21) + (Id / 3) * 1h, Host = strcat("ws-0", Id % 3),
    User = "user01", Kind = "connection", Peer = "198.51.100.1"
| invoke Findings()

// test: a slow walk through five laptops
range Id from 1 to 5 step 1
| project World = 1, Id, At = datetime(2026-12-21 03:00) + Id * 3h, Host = strcat("ws-1", Id),
    User = "svc", Kind = "login", Peer = "ws-01"
| invoke Findings()
| count
| where Count != 1

// test: a machine that logs in on itself goes nowhere
range Id from 1 to 4 step 1
| project World = 1, Id, At = datetime(2026-12-21 03:00) + Id * 1m,
    Host = iff(Id == 4, "ws-01", strcat("ws-1", Id)), User = "svc", Kind = "login", Peer = "ws-01"
| invoke Findings()

// test: an exception ends
datatable(Rule: string, Thing: string, Ends: datetime) [
    "pulse", "192.0.2.0/24",    datetime(2026-12-20),
    "pulse", "198.51.100.0/24", datetime(2027-01-01)]
| invoke Valid(datetime(2026-12-21))
| where Thing != "198.51.100.0/24"
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# The way to the live rules, here and on GitHub: tests, promises, planted mistakes
set -euo pipefail
cd "$(dirname "$0")"
for try in $(seq 60); do
  if echo 'print 1' | python drill.py ask - >/dev/null 2>&1; then break; fi
  if [ "$try" = 60 ]; then echo "the engine doesn't answer" >&2; exit 1; fi
  sleep 2
done
python drill.py deploy
python drill.py play 101 160
python drill.py test
python gate.py --planted
```
:::

:::solution .github/workflows/check.yml
```yaml
name: check
on: [push, pull_request]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    services:
      kusto:
        image: mcr.microsoft.com/azuredataexplorer/kustainer-linux:latest
        env: { ACCEPT_EULA: "Y" }
        ports: ["8080:8080"]
        options: --memory 4g
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - run: bash check.sh
```
:::

## Self-check

> [!CHECK]
> - What does it mean if a planted mistake isn't noticed?
> - How can a test be green for the wrong reason?
> - What's the difference between a test and a promise?
> - What does "all promises kept" not say?

## Checkpoint

That's the end of the track. You began with six kinds of messy logs, and brought them into one shape. You built a database that never loses a line, and an engine that makes a story out of small signs. And now you have a drill that says how much all of that is worth.

Take it to work. Choose **one** rule that you already use, invent ten quiet companies and ten attacks for it, and measure. You'll be surprised, and it's better to be surprised today.
