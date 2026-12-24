---
title: "F3.3: The steady pulse"
group: "Level 3: Engine (sparktrail)"
summary: Find a program that calls home at a steady pace although it's late, early or silent now and then, and learn why the middle of a list is harder than it sounds.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

A program on a broken-in laptop has to ask for its orders. It calls the same address again and again. Its authors know that you look for that, so it's never on time, and sometimes it leaves out a call. It still has a pulse:

```text
$ python trail.py ask ask/beats.kql
Peer           Machines  Pairs  Every  Off  Times
-------------  --------  -----  -----  ---  -----
203.0.113.200        60     60   1766   68     50
srv-02               12     12    300    0    864
198.51.100.50         1      1    626   89     92
```

The first address brings updates to 60 laptops. The second one is a server where 12 machines report that they're alive. The third one is called by a single machine.

## What you'll learn

- Why averages and searching for periods fail here
- The *median* gap, and the median distance from it
- `percentile` and what it really gives you
- Using what others do as a yardstick

## Step 1: what doesn't work

KQL has functions that find periods in a series. They're made for daily and weekly ups and downs. Here are a server that reports every five minutes, and the laptop:

```kql
Events
| where Kind == "connection"
| where Peer in ("198.51.100.50", "srv-02") and Host in ("ws-21", "srv-05")
| where At between (datetime(2026-12-22 14:00) .. datetime(2026-12-23 06:00))
| make-series Calls = count()
    on At from datetime(2026-12-22 14:00) to datetime(2026-12-23 06:00) step 1m by Host, Peer
| extend (Pace, Score) = series_periods_detect(Calls, 2.0, 120.0, 1)
| project Host, Peer, Pace, Score
```
```text
$ python trail.py ask ask/pace.kql
Host    Peer           Pace    Score
------  -------------  ------  ---------------------
srv-05  srv-02         [5.0]   [1.0]
ws-21   198.51.100.50  [10.0]  [0.18181818181818185]
```

For the server, it's perfect: a pace of 5 minutes, and a score of 1. For the laptop, the function guesses 10, which is about right, but the score is so low that the same could be said of anybody who reads the news. A period means that the beat is still in step after a hundred calls. This program waits **about** ten minutes after each call, so every delay moves all later ones.

The average gap? The laptop asks for updates every half an hour. Because it's switched off at night, its average gap to the update server is 72 minutes.

## Step 2: the gap in the middle

So look at the gaps, and only at them. Sort them, and take the one in the middle. That's the **median**. A few calls that are missing make a few gaps twice as long, and the middle hardly moves.

Then do the same again. How far is each gap away from the middle one? Sort these distances, and take the middle of them. It's called the *median absolute deviation*, and it says how steady the pulse is. Again, a few wild values don't matter.

```kql
// The middle comes from a sorted list. percentile() is an estimate, and in a list with an even
// number of values it takes the other middle.
.create-or-alter function with (docstring = "Calls at a steady pace, if some are late or missing")
Beats(T: (At: datetime, Host: string, Kind: string, Peer: string),
      least: long = 12, unsteady: real = 0.35) {
    let Middle = (list: dynamic) { tolong(array_sort_asc(list)[array_length(list) / 2]) };
    let Calls = T | where Kind == "connection" | distinct Host, Peer, At;
    Calls
    | order by Host asc, Peer asc, At asc
    | extend Same = Host == prev(Host) and Peer == prev(Peer)
    | extend Gap = iff(Same, datetime_diff("second", At, prev(At)), long(null))
    | summarize Times = count(), Gaps = make_list(Gap), First = min(At), Last = max(At)
        by Host, Peer
    | where Times >= least
    | extend Every = Middle(Gaps)
    | mv-apply Gap = Gaps to typeof(long) on (summarize Away = make_list(abs(Gap - Every)))
    | extend Off = Middle(Away)
    | where Every >= 60 and Off <= unsteady * Every
    | join kind=inner (Calls | summarize Machines = count_distinct(Host) by Peer) on Peer
    | project Host, Peer, Times, Every, Off, Machines, First, Last
}
```

`Off <= 0.35 * Every` means: at least half of the gaps are no more than 35 percent away from the usual one. `mv-apply` goes through a list, row by row, and gives back something for each list.

Before anything else, there's `distinct`. Two calls in the same second would make a gap of 0, and a program that opens five connections at once would have a "pace" of nothing.

## Step 3: what do the others do?

`Beats` finds 73 pairs, and 72 of them are harmless. A steady pulse alone isn't bad. Computers are steady. `Machines` says how many machines call the same address, and that separates them at one glance:

```kql
Events
| invoke Beats()
| where Machines <= 2
| project Host, Peer, Times, Every, Off, First, Last
```

```text
Host   Peer           Times  Every  Off  First                Last
-----  -------------  -----  -----  ---  -------------------  -------------------
ws-21  198.51.100.50     92    626   89  2026-12-22 13:18:20  2026-12-23 05:41:07
```

That's `ws-21` again, from where somebody later guessed the password of `srv-03`. It calls about every ten minutes, all evening and all night, while its owner was asleep. And the first call was at 13:18, six hours **before** the break-in.

> [!PITFALL]
> "Few others do it" is a good sign, and not a proof. A new program that one person tries out looks the same. And if an attacker is on 30 laptops, their address isn't rare any more. In F3.5 this rule will fall silent for that reason.

## Break it: the middle is an estimate

KQL has a function for this: `percentile(Gap, 50)` is the median. It's shorter, and the first draft had it. Here's that draft before the judge:

```text
$ python trail.py try break/4-percentile.kql
deployed break/4-percentile.kql
$ python trail.py judge
Beats: 2000 worlds, 1373 with something to find, 851 disagreements
     00:09:29  a  connection  x
     00:11:11  a  connection  x
     00:12:55  a  connection  x
     00:13:58  a  connection  x
     00:14:41  a  connection  x
    engine: [('a', 'x', 5, 63, 20, 1)]
    judge:  []
BrokenIn: 2000 worlds, 89 with something to find, 0 disagreements
Reach: 2000 worlds, 1296 with something to find, 0 disagreements
```

In the small world, the gaps are 102, 104, 63 and 43 seconds. Sorted: 43, 63, 102, 104. Four numbers have no middle. `percentile` took 63, and the judge took 102. Neither of them is wrong. But one of them says "steady pulse", and the other one doesn't.

There's more to it. The documentation of `percentile` says that it's an estimate, like `dcount` in F2.1. For a chart, that's fine. In a function that others build on, "the median" must be a number that anybody can work out again with paper and pencil. So `Beats` sorts the list itself, and says in its comment which middle it takes.

```text
$ python trail.py judge
Beats: 2000 worlds, 1373 with something to find, 0 disagreements
BrokenIn: 2000 worlds, 89 with something to find, 0 disagreements
Reach: 2000 worlds, 1296 with something to find, 0 disagreements
```

Look at the second number here, too: 1,373 of 2,000 worlds have something to find. The worlds are built so that many pulses are just steady enough, or just not. That's where mistakes live.

## Step 4: the judge

```python
def middle(numbers: list[int]) -> int:
    return sorted(numbers)[len(numbers) // 2]


def judge(events: list[dict], least: int = 5, unsteady: float = 0.35) -> set[tuple]:
    calls: dict[tuple, set[int]] = {}
    for e in events:
        calls.setdefault((e["Host"], e["Peer"]), set()).add(e["At"])
    found = set()
    for (host, peer), times in calls.items():
        if len(times) < least:
            continue
        ordered = sorted(times)
        gaps = [b - a for a, b in zip(ordered, ordered[1:])]
        every = middle(gaps)
        off = middle([abs(gap - every) for gap in gaps])
        if every >= 60 and off <= unsteady * every:
            found.add((host, peer, len(times), every, off, sum(p == peer for _, p in calls)))
    return found
```

It's nearly the text of step 2. If you can explain a function to somebody, you can write its judge.

```text
$ python trail.py test
10 tests, 0 failed
```

## Practice

**1.** The program gets a new version. It now waits between one and nineteen minutes, all equally likely. Does `Beats` still find it? Work it out before you try.

:::answer
The middle gap is about ten minutes. The distances from it lie evenly between zero and nine minutes, so their middle is 4.5 minutes, or 45 percent. That's more than 35, and the pulse isn't found. With 50 percent, you'd catch it, and also many people. In level 4 you'll learn to put a price on that.
:::

**2.** Sizes help, too. A program that asks for orders gets the answer "nothing new" most of the time, so its calls have nearly the same size. Which column would you add?

:::solution
The same idea, for the bytes in `Detail`: the middle size, and the middle distance from it.

```kql
| summarize Sizes = make_list(tolong(extract("[0-9]+", 0, Detail))) by Host, Peer
| extend Size = Middle(Sizes)
```

Here, the program answers with 1 to 3 KB each time, and web pages have up to 900. Don't make it a condition at once. Show it first, and look at it for a week.
:::

**3.** A laptop is closed at night. What does that do to the average gap, and what to the middle one?

:::answer
If there are 48 calls a day, there's one gap of 16 hours for each 47 of half an hour. The average goes up from 30 minutes to about 50. The middle one stays where it was, since 47 of 48 gaps haven't changed.
:::

## The files

:::solution functions/30-beats.kql
```kql
// The middle comes from a sorted list. percentile() is an estimate, and in a list with an even
// number of values it takes the other middle.
.create-or-alter function with (docstring = "Calls at a steady pace, if some are late or missing")
Beats(T: (At: datetime, Host: string, Kind: string, Peer: string),
      least: long = 12, unsteady: real = 0.35) {
    let Middle = (list: dynamic) { tolong(array_sort_asc(list)[array_length(list) / 2]) };
    let Calls = T | where Kind == "connection" | distinct Host, Peer, At;
    Calls
    | order by Host asc, Peer asc, At asc
    | extend Same = Host == prev(Host) and Peer == prev(Peer)
    | extend Gap = iff(Same, datetime_diff("second", At, prev(At)), long(null))
    | summarize Times = count(), Gaps = make_list(Gap), First = min(At), Last = max(At)
        by Host, Peer
    | where Times >= least
    | extend Every = Middle(Gaps)
    | mv-apply Gap = Gaps to typeof(long) on (summarize Away = make_list(abs(Gap - Every)))
    | extend Off = Middle(Away)
    | where Every >= 60 and Off <= unsteady * Every
    | join kind=inner (Calls | summarize Machines = count_distinct(Host) by Peer) on Peer
    | project Host, Peer, Times, Every, Off, Machines, First, Last
}
```
:::

:::solution judge/the_beats.py
```python
"""Beats: calls from one machine to one address that come back at a steady pace. Sort the gaps between them and take the one
in the middle. Then see how far the gaps are away from it, and take the middle of that too."""

NAME = "Beats"
COLUMNS = "At: datetime, Host: string, Kind: string, Peer: string"
QUERY = "T | invoke Beats(least = 5) | project Host, Peer, Times, Every, Off, Machines"


def world(rng) -> list[dict]:
    """Two machines, two addresses. Every pair has its own pace and its own sloppiness, and some calls are missing."""
    events = []
    for host in "ab":
        for peer in "xy":
            at, pace, sloppy = rng.randint(0, 900), rng.choice([20, 59, 60, 61, 300, 600]), rng.choice([0, 0.1, 0.35, 0.7, 1])
            for _ in range(rng.choice([0, 3, 4, 5, 6, 9, 15])):
                if rng.random() > 0.15:
                    events.append({"At": at, "Host": host, "Kind": "connection", "Peer": peer})
                at += round(pace * (1 + sloppy * (rng.random() * 2 - 1)))
    return events


def rename(name: str, value, world: str):
    return world + value if name in ("Host", "Peer") else value


def read(row: dict) -> tuple[str, tuple]:
    world, host = row["Host"].split("/")
    return world, (host, row["Peer"].split("/")[1], row["Times"], row["Every"], row["Off"], row["Machines"])


def middle(numbers: list[int]) -> int:
    return sorted(numbers)[len(numbers) // 2]


def judge(events: list[dict], least: int = 5, unsteady: float = 0.35) -> set[tuple]:
    calls: dict[tuple, set[int]] = {}
    for e in events:
        calls.setdefault((e["Host"], e["Peer"]), set()).add(e["At"])
    found = set()
    for (host, peer), times in calls.items():
        if len(times) < least:
            continue
        ordered = sorted(times)
        gaps = [b - a for a, b in zip(ordered, ordered[1:])]
        every = middle(gaps)
        off = middle([abs(gap - every) for gap in gaps])
        if every >= 60 and off <= unsteady * every:
            found.add((host, peer, len(times), every, off, sum(p == peer for _, p in calls)))
    return found
```
:::

:::solution ask/beats.kql
```kql
Events
| invoke Beats()
| summarize Pairs = count(), Every = min(Every), Off = max(Off), Times = max(Times) by Peer, Machines
| order by Machines desc
```
:::

:::solution ask/pace.kql
```kql
Events
| where Kind == "connection"
| where Peer in ("198.51.100.50", "srv-02") and Host in ("ws-21", "srv-05")
| where At between (datetime(2026-12-22 14:00) .. datetime(2026-12-23 06:00))
| make-series Calls = count()
    on At from datetime(2026-12-22 14:00) to datetime(2026-12-23 06:00) step 1m by Host, Peer
| extend (Pace, Score) = series_periods_detect(Calls, 2.0, 120.0, 1)
| project Host, Peer, Pace, Score
```
:::

:::solution break/4-percentile.kql
```kql
.create-or-alter function with (docstring = "Calls at a steady pace, if some are late or missing")
Beats(T: (At: datetime, Host: string, Kind: string, Peer: string),
      least: long = 12, unsteady: real = 0.35) {
    let Calls = T | where Kind == "connection" | distinct Host, Peer, At;
    Calls
    | order by Host asc, Peer asc, At asc
    | extend Same = Host == prev(Host) and Peer == prev(Peer)
    | extend Gap = iff(Same, datetime_diff("second", At, prev(At)), long(null))
    | summarize Times = count(), Gaps = make_list(Gap), Every = tolong(percentile(Gap, 50)),
        First = min(At), Last = max(At)
        by Host, Peer
    | where Times >= least
    | mv-apply Gap = Gaps to typeof(long) on (
        summarize Off = tolong(percentile(abs(Gap - Every), 50)))
    | where Every >= 60 and Off <= unsteady * Every
    | join kind=inner (Calls | summarize Machines = count_distinct(Host) by Peer) on Peer
    | project Host, Peer, Times, Every, Off, Machines, First, Last
}
```
:::

:::solution tests/30-beats.kql
```kql
// test: missing beats don't hide the pace
range N from 1 to 40 step 1
| where N % 5 != 0
| extend At = datetime(2026-01-01) + N * 5m
| project At, Host = "ws-1", Kind = "connection", Peer = "198.51.100.1"
| invoke Beats()
| summarize Found = count(), Every = max(Every)
| where Found != 1 or Every != 300

// test: a person has no pace
print Seconds = dynamic([0, 4, 9, 700, 712, 4000, 4003, 4010, 9000, 9900, 9904, 12000, 12600, 12610])
| mv-expand Seconds to typeof(long)
| extend At = datetime(2026-01-01) + Seconds * 1s
| project At, Host = "ws-1", Kind = "connection", Peer = "203.0.113.1"
| invoke Beats()

// test: only one steady caller is alone with its address
Events
| invoke Beats()
| where Machines <= 2
| summarize Found = count(), Peer = take_any(Peer), Host = take_any(Host)
| where Found != 1 or Peer != "198.51.100.50" or Host != "ws-21"
```
:::

Delete `break/3-no-clock.kql`. It has done its job.

## Self-check

> [!CHECK]
> - Why does a search for periods fail when each call waits for "about ten minutes"?
> - What do a few missing calls do to the middle gap?
> - Which two reasons speak against `percentile` in this function?
> - What does the number of machines tell you, and what doesn't it?

## Checkpoint

You have three functions, and each has found a piece. In F3.4 they become one story.
