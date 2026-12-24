---
title: "F3.2: From machine to machine"
group: "Level 3: Engine (sparktrail)"
summary: Turn logins into a graph, follow somebody from server to server, and see that a map without a clock sends you to places where they never were.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

Somebody got into `srv-03` on Tuesday at 19:13. Where could they have gone from there?

```text
$ python trail.py ask ask/reach.kql
Start   Since                Host    Arrived              Way
------  -------------------  ------  -------------------  --------------------
srv-03  2026-12-22 19:13:30  srv-09  2026-12-22 19:51:00  ["srv-09"]
srv-03  2026-12-22 19:13:30  srv-12  2026-12-22 20:40:00  ["srv-09", "srv-12"]
```

To `srv-09`, and from there to `srv-12`. The function follows every login that starts where the last one ended, up to four steps far.

## What you'll learn

- `make-graph` and `graph-match`: logins as a map
- Why a way through a network needs a clock
- Taking many starts at once
- A judge that simply tries everything

## Step 1: a map of logins

In a table, a login is a row. In a **graph**, it's an arrow from one machine to another. The machines are the *nodes*, and the arrows are called *edges*. A `join` can follow one arrow. For the second, you need another `join`, and for "one to four", you need all of them. A graph says it in one line:

```kql
let Hops = T
    | where Kind == "login" and Peer != "" and Peer != Host
    | project From = Peer, To = Host, At;
let Machines = union (Hops | project Name = From), (Hops | project Name = To) | distinct Name
    | extend IsStart = Name in ((Starts | project Start));
Hops
| make-graph From --> To with Machines on Name
| graph-match cycles = none (a)-[way*1..4]->(b)
    where a.IsStart
    project Start = a.Name, Host = b.Name, Times = map(way, At), Way = map(way, To)
```

- `make-graph From --> To` makes an arrow out of every row, and `with Machines on Name` gives the nodes their properties.
- `(a)-[way*1..4]->(b)` is a picture of what you look for: from `a` to `b`, over one to four arrows. The picture is the query.
- `cycles = none` means that no machine is visited twice. Without it, somebody could go back and forth between two servers forever.
- `way` holds all arrows on the way, so `map(way, At)` is the list of their times.

`where a.IsStart` is important for another reason. The engine can begin at a few machines, and doesn't have to look for ways from everywhere to everywhere.

## Break it: a map without a clock

Here's the function without its one line about time:

```text
$ python trail.py try break/3-no-clock.kql
deployed break/3-no-clock.kql
$ python trail.py judge
BrokenIn: 2000 worlds, 89 with something to find, 0 disagreements
Reach: 2000 worlds, 1296 with something to find, 786 disagreements
     00:36:00  a  login  c
     01:18:00  c  login  b
     00:25:00  b  start
    engine: [('b', 1500, 'a', 2160), ('b', 1500, 'c', 4680)]
    judge:  [('b', 1500, 'c', 4680)]
```

Look at the small world. Somebody starts at `b`, goes to `c` at 1:18, and on to `a` at 0:36. They'd have to leave `c` before they were there. On a map without a clock, that's a perfectly good way, because all arrows exist at the same time.

It's an easy mistake to make, because the answers look so convincing. In the real data, it does this:

```kql
let Starts = datatable(Start: string, Since: datetime) ["ws-21", datetime(2026-12-22 13:00)];
Events
| invoke Reach(Starts)
| count
```

```text
Count
-----
   11
```

And with the clock:

```kql
let Starts = datatable(Start: string, Since: datetime) ["ws-21", datetime(2026-12-22 13:00)];
Events
| invoke Reach(Starts)
| count
```

```text
Count
-----
    4
```

Eleven servers instead of four. In a real case, somebody would have taken all eleven off the network, one after the other, and would have lost the evening.

## Step 2: the clock

```kql
| where tostring(Times) == tostring(array_sort_asc(Times))
| join kind=inner Starts on Start
| extend Arrived = todatetime(Times[-1])
| where todatetime(Times[0]) >= Since and Arrived <= Since + within
| summarize arg_min(Arrived, Way) by Start, Since, Host
```

- A way counts only if its times are in order. Compare the list with itself after sorting. Two lists can't be compared with `==`, but their texts can.
- The first step must come after the start, and the last one before the time is up.
- Often there are many ways to the same machine. `arg_min(Arrived, Way)` keeps the one that **arrives first**, and that isn't always the shortest one.

> [!NOTE]
> The times in the logs come from different machines. If the clock of one is two minutes slow, a real step can seem to come too early, and it falls out. Allow for that if your clocks aren't in step. In F4.3 you'll measure what it does to you.

## Step 3: many starts at once

`Reach` doesn't take one start, but a table of them. So one function's answer can be the next one's question:

```kql
let Starts = Events | invoke BrokenIn() | project Start = Host, Since = At;
Events
| invoke Reach(Starts)
| order by Arrived asc
```

`srv-05`, the server of the forgotten password, is also in `Starts`. It isn't in the answer, because nobody went on from there.

And here are the four machines that could be reached from `ws-21`, where the attack on `srv-03` came from:

```kql
let Starts = datatable(Start: string, Since: datetime) ["ws-21", datetime(2026-12-22 13:00)];
Events
| invoke Reach(Starts)
| extend Way = strcat_array(Way, " > ")
| project Host, Arrived, Way
```

```text
Host    Arrived              Way
------  -------------------  ------------------------
srv-06  2026-12-22 13:59:06  srv-06
srv-03  2026-12-22 13:31:05  srv-03
srv-09  2026-12-22 19:51:00  srv-03 > srv-09
srv-12  2026-12-22 20:40:00  srv-03 > srv-09 > srv-12
```

Read this list with care. `Reach` says where somebody **could** have gone, with the logins that there were. The person at `ws-21` went on working in the afternoon and opened file shares as always, and that's why `srv-06` is in it. A login has an account, but an attacker who sits on a server can take over the accounts of others there, so `Reach` doesn't look at names. That's the right question for "what do we have to check?", and the wrong one for "what did they do?".

## Step 4: a judge that tries everything

```python
def go(start: str, since: int, here: str, now: int, seen: set[str]) -> None:
    """Try every way there is, step by step."""
    for source, target, at in logins:
        possible = source == here and now <= at <= since + within
        if possible and target not in seen and len(seen) <= steps:
            key = (start, since, target)
            found[key] = min(at, found.get(key, at))
            go(start, since, target, at, seen | {target})
```

It stands on a machine, looks for every login that leaves from here at a possible time, goes there, and does the same again. It never plans, and it never leaves anything out. In a company with 25,000 events it would be busy for ages. With eleven logins, it's done at once.

The worlds are drawn so that something happens: five machines, few minutes, one or two starts.

```python
def world(rng) -> list[dict]:
    """Five machines, some logins between them, and one or two starts."""
    events = []
    for _ in range(rng.randint(2, 11)):
        at = rng.randint(0, 80) * 60
        here, there = rng.sample("abcde", 2)
        there = there if rng.random() > 0.05 else here  # some log in on themselves
        events.append({"At": at, "Host": here, "Kind": "login", "Peer": there})
    for _ in range(rng.randint(1, 2)):
        at = rng.randint(0, 40) * 60
        events.append({"At": at, "Host": rng.choice("abc"), "Kind": "start", "Peer": ""})
    return events
```

A few logins go from a machine to itself. That's in there because it exists in real logs, and nobody thinks of it when they write a query.

```text
$ python trail.py judge
BrokenIn: 2000 worlds, 89 with something to find, 0 disagreements
Reach: 2000 worlds, 1296 with something to find, 0 disagreements
$ python trail.py test
7 tests, 0 failed
```

## Practice

**1.** The judge compares the machine and the time of arrival, but not `Way`. Why? What could go wrong because of it, and what helps?

:::answer
Two ways can arrive at the same moment, and then both answers are right. If the judge asked for exactly one of them, it would complain about nothing. But so it wouldn't notice a wrong `Way` either. A check that accepts every right answer helps: take the way from the engine, go along it login by login, and see that each one exists, that the times are in order and that it ends at the right time.
:::

**2.** Which account was used for each step? Add it to `Way`, so that it says `srv-09 as svc-deploy`.

:::solution
Take the account into the table `Hops`, and use it in the last `project`:

```kql
let Hops = T
    | where Kind == "login" and Peer != "" and Peer != Host
    | project From = Peer, To = Host, At, Name = strcat(Host, " as ", User);
```

```kql
Way = map(way, Name)
```

`T` needs the column too, so add `User: string` to its columns in the first line, and to `COLUMNS` in the judge.
:::

**3.** Turn the question around: `srv-12` was found with the password database copied. From where could somebody have come?

:::answer
Turn all arrows around and let time run backwards. In the pattern, `a` is now the machine where you look for the beginning, and `b.Name == "srv-12"` is fixed. The times still have to be in order, but the **last** one must come before the moment of the copy, and you want the latest departure and not the earliest arrival. If you write it, write the judge first. It's easy to turn one thing too many.
:::

## The files

:::solution functions/20-reach.kql
```kql
// Peer is where a login comes from, and Host is where it goes: a step from Peer to Host.
.create-or-alter function with (
    docstring = "Where somebody could have gone from a start, and when at the earliest")
Reach(T: (At: datetime, Host: string, Kind: string, Peer: string),
      Starts: (Start: string, Since: datetime), within: timespan = 12h) {
    let Hops = T
        | where Kind == "login" and Peer != "" and Peer != Host
        | project From = Peer, To = Host, At;
    let Machines = union (Hops | project Name = From), (Hops | project Name = To) | distinct Name
        | extend IsStart = Name in ((Starts | project Start));
    Hops
    | make-graph From --> To with Machines on Name
    | graph-match cycles = none (a)-[way*1..4]->(b)
        where a.IsStart
        project Start = a.Name, Host = b.Name, Times = map(way, At), Way = map(way, To)
    | where tostring(Times) == tostring(array_sort_asc(Times))
    | join kind=inner Starts on Start
    | extend Arrived = todatetime(Times[-1])
    | where todatetime(Times[0]) >= Since and Arrived <= Since + within
    | summarize arg_min(Arrived, Way) by Start, Since, Host
    | project Start, Since, Host, Arrived, Way
}
```
:::

:::solution judge/the_reach.py
```python
"""Reach: where could somebody have gone who sat at a start at a time? Only by logins, each one after the one before, in at
most four steps and within the time."""

from .compare import seconds

NAME = "Reach"
COLUMNS = "At: datetime, Host: string, Kind: string, Peer: string"
QUERY = """let Starts = T | where Kind == 'start' | project Start = Host, Since = At;
T | invoke Reach(Starts, within = 1h) | project Start, Since, Host, Arrived"""


def world(rng) -> list[dict]:
    """Five machines, some logins between them, and one or two starts."""
    events = []
    for _ in range(rng.randint(2, 11)):
        at = rng.randint(0, 80) * 60
        here, there = rng.sample("abcde", 2)
        there = there if rng.random() > 0.05 else here  # some log in on themselves
        events.append({"At": at, "Host": here, "Kind": "login", "Peer": there})
    for _ in range(rng.randint(1, 2)):
        at = rng.randint(0, 40) * 60
        events.append({"At": at, "Host": rng.choice("abc"), "Kind": "start", "Peer": ""})
    return events


def rename(name: str, value, world: str):
    return world + value if name in ("Host", "Peer") and value else value


def read(row: dict) -> tuple[str, tuple]:
    world, start = row["Start"].split("/")
    return world, (start, seconds(row["Since"]), row["Host"].split("/")[1], seconds(row["Arrived"]))


def judge(events: list[dict], steps: int = 4, within: int = 3600) -> set[tuple]:
    logins = [(e["Peer"], e["Host"], e["At"]) for e in events if e["Kind"] == "login"]
    found: dict[tuple, int] = {}

    def go(start: str, since: int, here: str, now: int, seen: set[str]) -> None:
        """Try every way there is, step by step."""
        for source, target, at in logins:
            possible = source == here and now <= at <= since + within
            if possible and target not in seen and len(seen) <= steps:
                key = (start, since, target)
                found[key] = min(at, found.get(key, at))
                go(start, since, target, at, seen | {target})

    for e in events:
        if e["Kind"] == "start":
            go(e["Host"], e["At"], e["Host"], e["At"], {e["Host"]})
    return {(*key, at) for key, at in found.items()}
```
:::

:::solution ask/reach.kql
```kql
let Starts = Events | invoke BrokenIn() | project Start = Host, Since = At;
Events
| invoke Reach(Starts)
| order by Arrived asc
```
:::

:::solution break/3-no-clock.kql
```kql
.create-or-alter function with (
    docstring = "Where somebody could have gone from a start, and when at the earliest")
Reach(T: (At: datetime, Host: string, Kind: string, Peer: string),
      Starts: (Start: string, Since: datetime), within: timespan = 12h) {
    let Hops = T
        | where Kind == "login" and Peer != "" and Peer != Host
        | project From = Peer, To = Host, At;
    let Machines = union (Hops | project Name = From), (Hops | project Name = To) | distinct Name
        | extend IsStart = Name in ((Starts | project Start));
    Hops
    | make-graph From --> To with Machines on Name
    | graph-match cycles = none (a)-[way*1..4]->(b)
        where a.IsStart
        project Start = a.Name, Host = b.Name, Times = map(way, At), Way = map(way, To)
    | join kind=inner Starts on Start
    | extend Arrived = todatetime(Times[-1])
    | where todatetime(Times[0]) >= Since and Arrived <= Since + within
    | summarize arg_min(Arrived, Way) by Start, Since, Host
    | project Start, Since, Host, Arrived, Way
}
```
:::

:::solution tests/20-reach.kql
```kql
// test: nobody goes on before they have arrived
let T = datatable(At: datetime, Host: string, Kind: string, Peer: string) [
    datetime(2026-01-01 00:36), "a", "login", "c",
    datetime(2026-01-01 01:18), "c", "login", "b"];
T
| invoke Reach(datatable(Start: string, Since: datetime) ["b", datetime(2026-01-01)])
| where Host != "c"

// test: the way that arrives first, and not the shortest one
let T = datatable(At: datetime, Host: string, Kind: string, Peer: string) [
    datetime(2026-01-01 00:10), "b", "login", "a",
    datetime(2026-01-01 00:20), "c", "login", "b",
    datetime(2026-01-01 00:50), "c", "login", "a"];
T
| invoke Reach(datatable(Start: string, Since: datetime) ["a", datetime(2026-01-01)])
| where Host == "c" and tostring(Way) != '["b","c"]'

// test: from the broken-in server to two others
let Starts = Events | invoke BrokenIn() | where Host == "srv-03" | project Start = Host, Since = At;
Events
| invoke Reach(Starts)
| summarize Ways = tostring(array_sort_asc(make_list(strcat_array(Way, " "))))
| where Ways != '["srv-09","srv-09 srv-12"]'
```
:::

Delete `break/1-one-counter.kql`, `break/2-one-for-each-way.kql`. It has done its job.

## Self-check

> [!CHECK]
> - What are the nodes here, and what are the edges?
> - Why does a graph need the times of its edges?
> - What does `Reach` say, and what doesn't it say?
> - Why does the judge accept only one time of arrival, but every way?

## Checkpoint

You know where they could go. In F3.3 you find the wire on which they get their orders.
