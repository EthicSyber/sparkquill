---
title: "F4.3: Broken pipes"
group: "Level 4: Expert (firedrill)"
summary: Send the same attacks through pipes that double, shout, lose and lie about the time, and learn which faults must never change an answer and which ones you can only notice.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

The same 60 companies, seven times: once as they are, and six times through a pipe with a fault. For each rule, you see how many attacks are caught and how many false alarms there are.

```text
$ python pipes.py
                           guess             pulse            spread   other findings than before
clean               30 of 30,  0      30 of 30,  0      30 of 30,  0   0
twice               30 of 30,  0      30 of 30,  0      30 of 30,  0   0
shouted             30 of 30,  0      30 of 30,  0      30 of 30,  0   0
mixed up            30 of 30,  0      30 of 30,  0      30 of 30,  0   0
thinned             21 of 30,  4      30 of 30,  0      29 of 30,  0   130
silent              19 of 30,  0      22 of 30,  0      29 of 30,  0   64
wrong clocks        30 of 30,  0      30 of 30,  0      30 of 30,  0   180
```

## What you'll learn

- Two kinds of faults: harmless and harmful
- *Metamorphic* tests: you don't need to know the right answer to see that one is wrong
- Cleaning in one place
- What to do when events are simply gone

## Step 1: six faults

A sender gets no receipt and sends again. An update writes names in capitals. A queue mixes everything up. A disk is full, and a third of the events is lost. A machine sends nothing at all. A clock is ten minutes off. All of that happens somewhere every day, and none of it raises an alarm.

Each fault is a small function that takes a world and damages it:

```python
def twice(world: World, rng: random.Random) -> None:
    """One event in five arrives twice."""
    world.events += [dict(e) for e in world.events if rng.random() < 0.2]


def shouted(world: World, rng: random.Random) -> None:
    """One sender in two writes names in capitals."""
    for e in world.events:
        if rng.random() < 0.5:
            e.update(Host=e["Host"].upper(), User=e["User"].upper(), Peer=e["Peer"].upper())
```

The attack stays the same. Only what you hear of it changes.

## Step 2: what must not change

```python
HARMLESS = [twice, shouted, mixed_up]  # no information is lost, so no answer may change
HARMFUL = [thinned, silent, wrong_clocks]
```

Look at the first three. An event that arrives twice tells you nothing new. `SRV-1` is the same machine as `srv-1`. And the order in which events arrive isn't the order in which they happened. In all three cases, everything that you knew before is still there. So **the answer may not change at all**, not by a single finding.

That's a strong test, and a cheap one. You don't have to know what the right answer is. You ask the same question twice, in two ways that must give the same result. Tests of this kind are called *metamorphic*. Other questions work the same way: does a rule find the same if you add a quiet company to the table? If all times are moved by a week?

The last column counts the findings that differ from the clean run.

## Break it: the rules without the cleaning

`Findings` now begins with a step that wasn't there in F4.2. Here's what happens without it:

```text
$ python pipes.py
                           guess             pulse            spread   other findings than before
clean               30 of 30,  0      30 of 30,  0      30 of 30,  0   0
twice               30 of 30,  0      30 of 30,  0      30 of 30,  0   56
shouted             15 of 30, 27      30 of 30, 30      21 of 30, 21   210
mixed up            30 of 30,  0      30 of 30,  0      30 of 30,  0   0
thinned             21 of 30,  4      30 of 30,  0      29 of 30,  0   130
silent              19 of 30,  0      22 of 30,  0      29 of 30,  0   64
wrong clocks        30 of 30,  0      30 of 30,  0      30 of 30,  0   180
```

Look at the line `shouted`. Half of the senders write in capitals, and `Guess` catches only half of the attacks. There are false alarms for all three rules, too. Everybody has two names now, so the machine where somebody is at home seems to be a strange one.

`twice` is trickier. The same number of attacks is caught, and there are no false alarms. The score is perfect, and yet 56 findings are different: `Guess` counts some failures twice, and says 15 where there were 12. On a day with other limits, that would have been an alarm. The score didn't see it, and the comparison did.

The repair is one function, and all rules get their events from it:

```kql
.create-or-alter function with (docstring = "Each event once, and one spelling for every name")
Clean(T: (World: long, Id: long, At: datetime, Host: string, User: string, Kind: string,
          Peer: string)) {
    T
    | summarize take_any(At, Host, User, Kind, Peer) by World, Id
    | extend Host = tolower(Host), User = tolower(User), Peer = tolower(Peer)
}
```
```kql
.create-or-alter function with (docstring = "What all the rules say")
Findings(T: (World: long, Id: long, At: datetime, Host: string, User: string, Kind: string,
             Peer: string)) {
    let Good = T | invoke Clean();
    union (Good | invoke Guess()), (Good | invoke Pulse()), (Good | invoke Spread())
}
```

Don't build this into each rule. There are three rules today and three hundred next year, and one of them would forget it.

## Step 3: what you can't repair

The other three faults destroy something. No function brings back an event that never came.

- **thinned**: a third of the events is gone. `Guess` misses 9 of 30 attacks, because it needs the one good login at the end, and that one is lost in a third of the cases. `Pulse` doesn't care: whoever talks around the clock is still seen when every third call is missing.
- **silent**: one machine in four sends nothing. If that's the one with the attacker, you see nothing at all.
- **wrong clocks**: no attack is missed. In a window of twelve hours, ten minutes don't matter.

This table says something about your rules that no score on clean data can say. A rule that hangs on **one** event is fragile, and one that hangs on many is robust. If you have the choice, take the second kind, or have two rules that hang on different events.

Now look at the four false alarms of `Guess` in the line `thinned`:

```python
def through(fault=None) -> tuple[set[tuple], dict]:
    worlds = [invent(number) for number in range(1, 61)]
    for world in worlds:
        if fault:
            fault(world, random.Random(f"{fault.__name__} {world.number}"))
    drill.play(worlds)
```
```kql
let F = Events | invoke Findings();
F
| project World, Rule, At, Host
| invoke Wrong(Truth)
| join kind=inner F on World, Rule, Host
| join kind=inner Truth on World, $left.Rule == $right.Attack
| project World, Host, At, Attacked = strcat_array(Hosts, " "), From = First, To = Last
```

```text
World  Host   At                   Attacked     From                 To
-----  -----  -------------------  -----------  -------------------  -------------------
   25  srv-5  2026-12-21 16:02:30  srv-5 ws-10  2026-12-21 13:32:39  2026-12-21 13:38:59
   43  srv-3  2026-12-21 14:02:16  srv-3 ws-18  2026-12-21 09:10:08  2026-12-21 09:16:07
   45  srv-1  2026-12-21 13:32:36  srv-1 ws-14  2026-12-21 09:52:56  2026-12-21 09:58:42
    1  srv-2  2026-12-21 12:37:36  srv-2 ws-14  2026-12-21 09:45:43  2026-12-21 09:51:27
```

All four name the right server, on the right day. The attacker's good login was lost, and hours later the owner of the laptop logged in on the same server. The rule took that for the end of the attack. The score says "false alarm", because the time doesn't fit. A person who gets this alarm would find the attack.

So **read your false alarms one by one** before you change a rule because of them. A score is a rule too, and it can be wrong like any other.

> [!TIP]
> What's lost can't be repaired, but it can be noticed. A machine that sent events every hour and now hasn't for a day deserves an alarm of its own. In emberflume, `Health()` did that (F2.5).

## Step 4: small tests for the big ones

`pipes.py` takes a while. The two repairs also get tests of their own, which take no time:

```kql
// test: an event that arrives twice counts once
let T = range Id from 1 to 4 step 1
    | project World = 1, Id, At = datetime(2026-12-21 10:00) + Id * 1m, Host = "srv-1",

        User = "user09", Kind = iff(Id == 4, "login", "login failed"), Peer = "ws-01";
union T, T, T
| invoke Findings()

// test: capitals make no difference
datatable(
    World: long, Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string) [
    1, 1, datetime(2026-12-21), "SRV-1", "User01", "login", "WS-01"]
| invoke Clean()
| where Host != "srv-1" or User != "user01" or Peer != "ws-01"
```
```text
$ python drill.py test
7 tests, 0 failed
```

Remember the first one of the two. In F4.5 you'll see that it's worth nothing.

## Practice

**1.** Clocks that are ten minutes off do no harm here. Which rule in a real collection would they break?

:::answer
Everything that compares the times of **two** machines closely. "A login on B within a minute after a process started on A" fails with ten minutes of difference, and so does the order of steps in F3.2. A rule that only looks at events of one machine doesn't care, because all of its times are wrong in the same way.
:::

**2.** Write a fault `renamed`: every laptop gets a new name at noon on the second day. Is it harmless or harmful?

:::answer
Harmful, if nothing in the data connects the old name with the new one. Then the accounts have new homes, and a program that calls home is cut into two. If each event also had a number of the device that never changes, it would be harmless: the information would still be there. It's a good argument for collecting that number.
:::

**3.** Which harmless fault is missing in `HARMLESS`, although it happens all the time?

:::solution
For example, events from outside the time that you ask about, or another time zone in the text of the event. Or additional machines that nobody attacks:

```python
def crowded(world: World, rng: random.Random) -> None:
    """There are also machines that only log in on themselves."""
    for n in range(50):
        world.events.append(dict(World=world.number, Id=10**6 + n, At=n * 60, Host=f"tv-{n}",
                                 User=f"tv-{n}", Kind="login", Peer=f"tv-{n}"))
```
:::

## The files

:::solution pipes.py
```python
"""Sends the same worlds through broken pipes, and asks what the rules still see.

python pipes.py
"""

import random

import drill
from world import World, invent


def twice(world: World, rng: random.Random) -> None:
    """One event in five arrives twice."""
    world.events += [dict(e) for e in world.events if rng.random() < 0.2]


def shouted(world: World, rng: random.Random) -> None:
    """One sender in two writes names in capitals."""
    for e in world.events:
        if rng.random() < 0.5:
            e.update(Host=e["Host"].upper(), User=e["User"].upper(), Peer=e["Peer"].upper())


def mixed_up(world: World, rng: random.Random) -> None:
    """Nothing arrives in order."""
    rng.shuffle(world.events)


def thinned(world: World, rng: random.Random) -> None:
    """One event in three is lost."""
    world.events = [e for e in world.events if rng.random() > 1 / 3]


def silent(world: World, rng: random.Random) -> None:
    """One machine in four sends nothing at all."""
    quiet = {host for host in sorted({e["Host"] for e in world.events}) if rng.random() < 0.25}
    world.events = [e for e in world.events if e["Host"] not in quiet]


def wrong_clocks(world: World, rng: random.Random) -> None:
    """Every machine's clock is up to ten minutes off."""
    off = {host: rng.randint(-600, 600) for host in sorted({e["Host"] for e in world.events})}
    for e in world.events:
        e["At"] = max(0, e["At"] + off[e["Host"]])


HARMLESS = [twice, shouted, mixed_up]  # no information is lost, so no answer may change
HARMFUL = [thinned, silent, wrong_clocks]


def findings() -> set[tuple]:
    rows = drill.kusto(
        "Events | invoke Findings() | project World, Rule, Host = tolower(Host), At, What = tolower(What)"
    )
    return {tuple(row.values()) for row in rows}


def through(fault=None) -> tuple[set[tuple], dict]:
    worlds = [invent(number) for number in range(1, 61)]
    for world in worlds:
        if fault:
            fault(world, random.Random(f"{fault.__name__} {world.number}"))
    drill.play(worlds)
    return findings(), {
        row["Rule"]: row for row in drill.kusto("Events | invoke Findings() | invoke Score(Truth)")
    }


def main() -> None:
    clean, score = through()
    print(f"{'':14}" + "".join(f"{rule:>18}" for rule in score) + "   other findings than before")
    for fault in [None, *HARMLESS, *HARMFUL]:
        found, score = through(fault)
        cells = "".join(
            f"{row['Caught']:>7} of {row['Attacks']}, {row['FalseAlarms']:>2} -"[:-2].rjust(18)
            for row in score.values()
        )
        print(
            f"{fault.__name__.replace('_', ' ') if fault else 'clean':14}{cells}   {len(found ^ clean)}"
        )


if __name__ == "__main__":
    main()
```
:::

:::solution functions/05-clean.kql
```kql
.create-or-alter function with (docstring = "Each event once, and one spelling for every name")
Clean(T: (World: long, Id: long, At: datetime, Host: string, User: string, Kind: string,
          Peer: string)) {
    T
    | summarize take_any(At, Host, User, Kind, Peer) by World, Id
    | extend Host = tolower(Host), User = tolower(User), Peer = tolower(Peer)
}
```
:::

:::solution functions/40-findings.kql
```kql
.create-or-alter function with (docstring = "What all the rules say")
Findings(T: (World: long, Id: long, At: datetime, Host: string, User: string, Kind: string,
             Peer: string)) {
    let Good = T | invoke Clean();
    union (Good | invoke Guess()), (Good | invoke Pulse()), (Good | invoke Spread())
}
```
:::

:::solution tests/20-pipes.kql
```kql
// test: an event that arrives twice counts once
let T = range Id from 1 to 4 step 1
    | project World = 1, Id, At = datetime(2026-12-21 10:00) + Id * 1m, Host = "srv-1",

        User = "user09", Kind = iff(Id == 4, "login", "login failed"), Peer = "ws-01";
union T, T, T
| invoke Findings()

// test: capitals make no difference
datatable(
    World: long, Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string) [
    1, 1, datetime(2026-12-21), "SRV-1", "User01", "login", "WS-01"]
| invoke Clean()
| where Host != "srv-1" or User != "user01" or Peer != "ws-01"
```
:::

## Self-check

> [!CHECK]
> - When is a fault harmless?
> - What does a metamorphic test need to know, and what doesn't it?
> - How could a perfect score hide a mistake?
> - Why does `Pulse` survive the loss of a third of the events?

## Checkpoint

The rules hold in the companies that you know. In F4.4 comes one that you don't.
