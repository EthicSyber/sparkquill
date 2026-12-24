---
title: "F3.5: Too many ways"
group: "Level 3: Engine (sparktrail)"
summary: Run the engine over 2.5 million events, see it stop at a thousand, swap its slowest part while the judge watches, and let every change prove itself.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

An engine that others can rely on. One command goes from an empty database to a full check, on your computer and on GitHub:

```text
$ bash check.sh
25691 events in data/events.jsonl
deployed
25691 events
16 tests, 0 failed
Beats: 2000 worlds, 1373 with something to find, 0 disagreements
BrokenIn: 2000 worlds, 89 with something to find, 0 disagreements
Cases: 2000 worlds, 2000 with something to find, 0 disagreements
Reach: 2000 worlds, 1296 with something to find, 0 disagreements
```

## What you'll learn

- Growing test data inside of the engine
- Why size isn't what stops you
- Replacing a part, with a judge that says whether it's still right
- Keeping what's expensive, and reading less
- What "rare" means when everybody has it

## Step 1: a hundred companies

Your engine works on 25,000 events. A small company has that in an hour. You needn't invent more data in Python, since the engine can copy what it has:

```kql
.set-or-replace Many <|
    range Company from 1 to 100 step 1
    | extend Join = 1
    | join kind=inner hint.strategy=broadcast (Events | extend Join = 1) on Join
    | extend Name = strcat("c", Company, "-")
    | project
        Id = Company * 100000 + Id,
        At,
        Host = strcat(Name, Host),
        User = strcat(Name, User),
        Kind,
        Peer = iff(Peer matches regex "^(ws|srv)-", strcat(Name, Peer), Peer),
        Detail
```

Every company gets its own names. `srv-03` of company 17 is `c17-srv-03`.

```kql
Many
| summarize Events = count(), Machines = count_distinct(Host)
```

```text
 Events  Machines
-------  --------
2569100      7200
```

And now the whole hunt over it:

```kql
Many
| invoke Findings(datetime(2026-12-22))
| invoke Stories()
| where Rules > 1
| extend Company = extract("^c[0-9]+", 0, tostring(Machines[0]))
| summarize Cases = count(), Companies = count_distinct(Company), Largest = max(Findings)
```
```text
$ python trail.py ask big/hunt.kql
Cases  Companies  Largest
-----  ---------  -------
  100        100        4
```

It works, and it found the attack in all of the hundred companies. That was the easy part.

## Break it: a small company with busy servers

There's a company with only twelve servers. Scripts run on them that log in from each one to each other one, all day long. In eight hours, that's about a thousand logins:

```kql
// Twelve servers, and scripts that log in from each one to each other one
set servertimeout = 60s;
let logins_each_way = 8;
let T = range N from 0 to 144 * logins_each_way - 1 step 1
    | extend From = N % 12, To = N / 12 % 12
    | where From != To
    | extend At = datetime(2026-12-22) + N * 25s
    | project At, Host = strcat("srv-", To), Kind = "login", Peer = strcat("srv-", From);
let Starts = datatable(Start: string, Since: datetime) ["srv-0", datetime(2026-12-22)];
T
| invoke Reach(Starts)
| summarize Machines = count(), Last = max(Arrived)
| extend Logins = toscalar(T | count)
```

This is what `Reach` from F3.2 does with it:

```text
$ python trail.py ask break/6-busy.kql
trail: Query timed out
```

2.5 million events were no problem, and a thousand stop it. We gave it a minute, and it wasn't done.

Do the sum. From `srv-0`, there are 11 servers to go to, then 10, then 9, then 8. That's 7,920 ways with four steps. But between two servers there isn't one arrow, but eight, and each of them is another way. So it's 7,920 times 8 times 8 times 8 times 8, and that's 32 million. With 20 logins each, it's over a billion. The graph looks at **ways**, and there are far more of them than machines.

> [!TIP]
> Ask of every query what it counts up to, and not only how many rows go in. Joins, graphs and `mv-expand` can make a lot out of a little.

## Step 2: forget the ways

Nobody asked for all ways. The question was when somebody could **be** on each machine, at the earliest. And if you know that for three steps, you know it for four: take every machine that you've reached, take every login that leaves it later, and keep the earliest arrival for each target.

```kql
// Peer is where a login comes from, and Host is where it goes: a step from Peer to Host.
// Before F3.5 this was a graph-match over all ways. The judge says that the answers are the same.
.create-or-alter function with (
    docstring = "Where somebody could have gone from a start, and when at the earliest")
Reach(T: (At: datetime, Host: string, Kind: string, Peer: string),
      Starts: (Start: string, Since: datetime), within: timespan = 12h) {
    let Hops = materialize(
        T
        | where Kind == "login" and Peer != "" and Peer != Host
        | where At >= toscalar(Starts | summarize min(Since))
        | where At <= toscalar(Starts | summarize max(Since)) + within
        | project From = Peer, To = Host, At);
    let Round = (
        Known: (Start: string, Since: datetime, Host: string, Arrived: datetime, Way: dynamic)) {
        union Known, (
            Known
            | join kind=inner hint.strategy=broadcast Hops on $left.Host == $right.From
            | where At >= Arrived and At <= Since + within and array_length(Way) < 4
            | extend Way = array_concat(Way, pack_array(To))
            | project Start, Since, Host = To, Arrived = At, Way)
        | summarize arg_min(Arrived, Way) by Start, Since, Host
    };
    Starts
    | project Start, Since, Host = Start, Arrived = Since, Way = dynamic([])
    | invoke Round()
    | invoke Round()
    | invoke Round()
    | invoke Round()
    | where Host != Start
}
```

`Round` is a function inside of the function, and it's called four times. After each round, there's **one** row for each machine. Whether there are eight logins between two servers or eight thousand, the next round begins with twelve rows.

Why may you throw all later arrivals away? Because whoever is there earlier can take every login that the later one could take, and maybe some more. Being early never hurts. Without that thought, the short version would be wrong. If the question were, for example, "who stayed at least an hour on each machine", you'd have to think again.

```text
$ python trail.py deploy
deployed
$ python trail.py ask break/6-busy.kql
Machines  Last                 Logins
--------  -------------------  ------
      11  2026-12-22 00:55:00    1056
```

And is it still right? This is the moment for which you built the judge:

```text
$ python trail.py judge 5000 7
Beats: 5000 worlds, 3405 with something to find, 0 disagreements
BrokenIn: 5000 worlds, 282 with something to find, 0 disagreements
Cases: 5000 worlds, 5000 with something to find, 0 disagreements
Reach: 5000 worlds, 3207 with something to find, 0 disagreements
```

Everything inside has changed, and no answer has. Nobody who uses `Reach` has to know about it. The busy company goes into the tests, with 26,400 logins this time, so that nobody brings the graph back because it's prettier:

```kql
// test: a busy company doesn't stop the engine
let T = range N from 0 to 144 * 200 - 1 step 1
    | extend From = N % 12, To = N / 12 % 12
    | where From != To
    | extend At = datetime(2026-12-22) + N * 1s
    | project At, Host = strcat("srv-", To), Kind = "login", Peer = strcat("srv-", From);
T
| invoke Reach(datatable(Start: string, Since: datetime) ["srv-0", datetime(2026-12-22)])
| summarize Machines = count()
| where Machines != 11
```

> [!NOTE]
> The graph wasn't a mistake. For small and quiet networks it's the clearest way to say it, and you needed it to understand the question. First make it right, then make it fast, and keep the judge for in between.

## Step 3: read once

How much does the hunt read?

```text
$ python trail.py cost big/hunt.kql
105333100 rows read, in 41 of 41 extents
```

`Many` has 2.5 million rows, so the engine went through the table 41 times. Each rule reads it, some more than once, and `Cases` and `Stories` use the findings again and again. Each time, they may be worked out anew. A name in KQL is a text that's put in, and not a result that's kept.

Findings are worth keeping anyway, for the people who read them. So let the rules run once, and write down what they found:

```kql
.set-or-replace Found <|
    Many
    | invoke Findings(datetime(2026-12-22))
```

```text
$ python trail.py ask big/keep.kql
```

```kql
Found
| invoke Stories()
| where Rules > 1
| extend Company = extract("^c[0-9]+", 0, tostring(Machines[0]))
| summarize Cases = count(), Companies = count_distinct(Company), Largest = max(Findings)
```
```text
$ python trail.py ask big/kept.kql
Cases  Companies  Largest
-----  ---------  -------
  100        100        4
$ python trail.py cost big/kept.kql
8000 rows read, in 5 of 5 extents
```

The same answer from 8,000 rows. The rules still have to read the table, but once a night is enough, and everybody who looks at the cases during the day reads only the small table.

## Step 4: what's rare?

Look at the result once more. In F3.4, the case had nine findings. Here, the largest one has four. Which rules have fallen silent?

```kql
Found
| summarize Findings = count() by Rule
| order by Rule asc
```

```text
Rule        Findings
----------  --------
big upload       100
broken in        200
new way         1300
```

No rare process, no rare service and no beat. `updater64` runs on two servers of each company, and on 200 in all. For a rule that asks "who else has that?", it's a popular program. The address to which the laptops call home is just as popular.

You'd see the same with a real wave of attacks, when the same tool hits everybody in one night. "Rare" is always rare **among somebody**. Here, that's one company:

```kql
Many
| where Host startswith "c17-"
| invoke Findings(datetime(2026-12-22))
| invoke Stories()
| project Case, Rules, Findings
| take 1
```

```text
Case  Rules  Findings
----  -----  --------
   3      6         9
```

Nobody has to be stupid for such a mistake. All tests passed, and all judges agreed. The functions do what they say, and the question was wrong.

## Step 5: from now on, always

```bash
#!/usr/bin/env bash
# From an empty database to an engine that agrees with its judge, here and on GitHub
set -euo pipefail
cd "$(dirname "$0")"
for try in $(seq 60); do
  if echo 'print 1' | python trail.py ask - >/dev/null 2>&1; then break; fi
  if [ "$try" = 60 ]; then echo "the engine doesn't answer" >&2; exit 1; fi
  sleep 2
done
python make_world.py
python trail.py deploy
python trail.py load data/events.jsonl
python trail.py test
python trail.py judge 2000 "${SEED:-1}"
```

On GitHub, the number of the run is the seed. So every run plays with worlds that no run has seen before. If one of them fails, the number is in the log, and `SEED=` with this number gives you the same worlds at home.

> [!WARNING]
> Not everybody likes tests with dice, because a change can fail for a reason that has nothing to do with it. That's a mistake that was there all the time, and now you know it. Repair it, make a small test out of the small world, and go on. Never just press "run again".

The workflow file at the end of this lesson is written like the one in F1.5, but it hasn't been run on GitHub.

## What's not in it

- The judges only know tiny worlds. A mistake that needs a thousand events isn't found.
- Both sides come from the same head. If you misunderstood the question, so did the judge.
- Clocks that are wrong, and events that are missing. That's level 4.

## Practice

**1.** `Reach` stops after four steps. What would it cost to allow six, before and after the change?

:::answer
Before: two more steps, each with up to seven more servers and eight logins to each of them. In the busy company, that's 32 million times 56 times 48. After: two more lines with `invoke Round()`, a 6 in place of the 4 in the condition, and each round begins with twelve rows. The judge has to allow six steps as well, or it will complain.
:::

**2.** Make "rare" work for a hundred companies at once.

:::solution
Count within each company. Every event needs a column for it, here taken from the name:

```kql
| extend Company = tostring(split(Host, "-")[0])
| summarize arg_min(At, User) by Company, Kind, Detail, Host
```

And then count the machines `by Company, Kind, Detail`. Do the same in `Beats` for `Machines`. Then ask a second question that a single company can't ask: which rare programs turned up in **several** companies in the same night? That one finds the wave.
:::

**3.** `big/keep.kql` replaces everything in `Found` each time. How would you do it if it ran every night?

:::answer
Add to it instead, with a tag for each night, so that a second run doesn't double anything (F2.1). The numbers in `Id` begin at 1 each time, so they need the night in them. A new way that was found on Tuesday isn't new on Wednesday, so give the rules enough days before the time you ask about. And decide what happens to a case that goes on for two nights: `Cases` can link the findings of both, if you give it both.
:::

## The files

:::solution functions/20-reach.kql
```kql
// Peer is where a login comes from, and Host is where it goes: a step from Peer to Host.
// Before F3.5 this was a graph-match over all ways. The judge says that the answers are the same.
.create-or-alter function with (
    docstring = "Where somebody could have gone from a start, and when at the earliest")
Reach(T: (At: datetime, Host: string, Kind: string, Peer: string),
      Starts: (Start: string, Since: datetime), within: timespan = 12h) {
    let Hops = materialize(
        T
        | where Kind == "login" and Peer != "" and Peer != Host
        | where At >= toscalar(Starts | summarize min(Since))
        | where At <= toscalar(Starts | summarize max(Since)) + within
        | project From = Peer, To = Host, At);
    let Round = (
        Known: (Start: string, Since: datetime, Host: string, Arrived: datetime, Way: dynamic)) {
        union Known, (
            Known
            | join kind=inner hint.strategy=broadcast Hops on $left.Host == $right.From
            | where At >= Arrived and At <= Since + within and array_length(Way) < 4
            | extend Way = array_concat(Way, pack_array(To))
            | project Start, Since, Host = To, Arrived = At, Way)
        | summarize arg_min(Arrived, Way) by Start, Since, Host
    };
    Starts
    | project Start, Since, Host = Start, Arrived = Since, Way = dynamic([])
    | invoke Round()
    | invoke Round()
    | invoke Round()
    | invoke Round()
    | where Host != Start
}
```
:::

:::solution break/6-busy.kql
```kql
// Twelve servers, and scripts that log in from each one to each other one
set servertimeout = 60s;
let logins_each_way = 8;
let T = range N from 0 to 144 * logins_each_way - 1 step 1
    | extend From = N % 12, To = N / 12 % 12
    | where From != To
    | extend At = datetime(2026-12-22) + N * 25s
    | project At, Host = strcat("srv-", To), Kind = "login", Peer = strcat("srv-", From);
let Starts = datatable(Start: string, Since: datetime) ["srv-0", datetime(2026-12-22)];
T
| invoke Reach(Starts)
| summarize Machines = count(), Last = max(Arrived)
| extend Logins = toscalar(T | count)
```
:::

:::solution big/grow.kql
```kql
.set-or-replace Many <|
    range Company from 1 to 100 step 1
    | extend Join = 1
    | join kind=inner hint.strategy=broadcast (Events | extend Join = 1) on Join
    | extend Name = strcat("c", Company, "-")
    | project
        Id = Company * 100000 + Id,
        At,
        Host = strcat(Name, Host),
        User = strcat(Name, User),
        Kind,
        Peer = iff(Peer matches regex "^(ws|srv)-", strcat(Name, Peer), Peer),
        Detail
```
:::

:::solution big/hunt.kql
```kql
Many
| invoke Findings(datetime(2026-12-22))
| invoke Stories()
| where Rules > 1
| extend Company = extract("^c[0-9]+", 0, tostring(Machines[0]))
| summarize Cases = count(), Companies = count_distinct(Company), Largest = max(Findings)
```
:::

:::solution big/keep.kql
```kql
.set-or-replace Found <|
    Many
    | invoke Findings(datetime(2026-12-22))
```
:::

:::solution big/kept.kql
```kql
Found
| invoke Stories()
| where Rules > 1
| extend Company = extract("^c[0-9]+", 0, tostring(Machines[0]))
| summarize Cases = count(), Companies = count_distinct(Company), Largest = max(Findings)
```
:::

:::solution big/one-day.kql
```kql
Many
| where At >= datetime(2026-12-23)
| summarize count()
```
:::

:::solution tests/50-size.kql
```kql
// test: a busy company doesn't stop the engine
let T = range N from 0 to 144 * 200 - 1 step 1
    | extend From = N % 12, To = N / 12 % 12
    | where From != To
    | extend At = datetime(2026-12-22) + N * 1s
    | project At, Host = strcat("srv-", To), Kind = "login", Peer = strcat("srv-", From);
T
| invoke Reach(datatable(Start: string, Since: datetime) ["srv-0", datetime(2026-12-22)])
| summarize Machines = count()
| where Machines != 11
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# From an empty database to an engine that agrees with its judge, here and on GitHub
set -euo pipefail
cd "$(dirname "$0")"
for try in $(seq 60); do
  if echo 'print 1' | python trail.py ask - >/dev/null 2>&1; then break; fi
  if [ "$try" = 60 ]; then echo "the engine doesn't answer" >&2; exit 1; fi
  sleep 2
done
python make_world.py
python trail.py deploy
python trail.py load data/events.jsonl
python trail.py test
python trail.py judge 2000 "${SEED:-1}"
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
        env: { SEED: "${{ github.run_number }}" }
```
:::

Delete `break/5-neighbor.kql`. It has done its job.

## Self-check

> [!CHECK]
> - Why does a thousand logins stop a query that takes 2.5 million events easily?
> - Why is it enough to keep the earliest arrival?
> - What did you need before you could swap `Reach` without fear?
> - Why did three rules fall silent although nothing was broken?

## Checkpoint

You've written an engine: five functions with a judge for four of them, one story out of 25,000 events, and a check that finds new worlds each day. But everything that it catches was planted by you, in the way that you know. In level 4, the attacker fights back.
