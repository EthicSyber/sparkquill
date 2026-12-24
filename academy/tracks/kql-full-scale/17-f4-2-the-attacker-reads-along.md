---
title: "F4.2: The attacker reads along"
group: "Level 4: Expert (firedrill)"
summary: Let a program try every mixture of tricks to find the smallest one that gets past your rules, repair the rules, and watch the price go up.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

An attacker who has read your rules, and has all the time in the world to look for a hole:

```text
$ python evade.py
guess: 63 of 75 mixtures get through. The smallest ones:
    sources 4
    gap 180
pulse: 8 of 24 mixtures get through. The smallest ones:
    addresses 40
    jitter 0.9
spread: 14 of 16 mixtures get through. The smallest ones:
    sources 2
    gap 1800
```

That's the result for the rules from F4.1, which caught 90 of 90. To get past `Guess`, it's enough to wait three minutes between two tries. By the end of this lesson, the smallest hole will be a lot more expensive.

## What you'll learn

- *Evasion*: what an attacker has to change so that a rule says nothing
- Searching for a hole with a machine
- Which signs are cheap to change, and which aren't
- Knowing where a rule ends

## Step 1: knobs

In `world.py`, each attack has numbers that the attacker can turn:

```python
ATTACKS = {
    "guess": {"tries": 12, "gap": 30, "sources": 1, "accounts": 1},
    "pulse": {"every": 600, "jitter": 0.2, "addresses": 1, "sleeps": 0},
    "spread": {"machines": 6, "gap": 120, "sources": 1},
}
```

`evade.py` has a list of values for each of them, from comfortable to tiresome:

```python
TRICKS = {
    "guess": {
        "gap": [30, 60, 180, 600, 1800],
        "sources": [1, 2, 4, 6, 12],
        "accounts": [1, 3, 12],
    },
    "pulse": {"jitter": [0.2, 0.5, 0.9], "addresses": [1, 2, 4, 40], "sleeps": [0, 1]},
    "spread": {"gap": [120, 600, 1800, 7200], "sources": [1, 2, 3, 6]},
}
TRIES = 6  # worlds for each mixture
```

`gap` is the time between two tries. `sources` is the number of machines from which it's done, and an attacker first has to **have** four machines before they can use them. `accounts` is the number of accounts that they try. With `sleeps`, the program only calls home while people are at work.

## Step 2: every mixture

There are 75 mixtures for `guess`, 24 for `pulse` and 16 for `spread`. The program plays each one in six companies, sends everything to the engine at once and asks which worlds were caught. If at most two of six are, the mixture gets through.

A list of 63 mixtures that work would help nobody. So only the smallest ones are shown:

```python
def smaller(a: dict, b: dict) -> bool:
    """Is a the same trick as b, with less effort in at least one place and with more in none?"""
    return a != b and all(a[knob] <= b[knob] for knob in a)
```

If waiting three minutes is enough, "three minutes **and** two machines" is no news. What's left are the cheapest ways past the rule, and they're the ones that you have to think about.

> [!NOTE]
> All of this happens in your own database, with invented events. It's the same work that an attacker does with a copy of your rules, and many collections of rules are public. It's better if you've done it first.

## Step 3: what's cheap, and what isn't?

Read the list at the top as an attacker's shopping list:

- **A longer gap** costs nothing but time, and attackers have time.
- **A wilder pace** costs one line of code. Forty addresses cost a little money.
- **Being quiet at night** costs a lot: whoever wants to work has to do it while people watch.
- **Four machines instead of one** cost a lot too. Each has to be broken into first.

A good rule doesn't look at what's cheap to change. The old ones looked only at that: how fast, how steady, how many in one hour. So don't turn the numbers in them. Look for another sign.

**Guess.** What does an attacker do that somebody with a bad memory doesn't? They fail **somewhere else**. People mistype at their own desk, with their own account. So the new rule first learns where each account is at home:

```kql
// Accounts are at home on the machine from which they log in most often. Mistyping at home is
// normal. Failing somewhere else isn't, with one account or many, in ten minutes or ten hours.
.create-or-alter function with (
    docstring = "Failed logins with accounts that don't belong there, and then a good one")
Guess(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
      many: long = 3, within: timespan = 12h) {
    let Home = T
        | where Kind == "login"
        | summarize Times = count() by World, User, Peer
        | summarize arg_max(Times, Peer) by World, User
        | project World, User, Home = Peer;
    let Strange = T
        | where Kind in ("login", "login failed")
        | join kind=leftouter Home on World, User
        | where Peer != Home or Home == "";
    Strange
    | where Kind == "login failed"
    | join kind=inner (
        T | where Kind == "login" | project World, Host, Peer, In = At
        ) on World, Host, Peer
    | where At between ((In - within) .. In)
    | summarize Failures = count(), Accounts = count_distinct(User) by World, Host, Peer, In
    | where Failures >= many
    | summarize arg_min(In, Failures, Accounts) by World, Host, Peer
    | project World, Rule = "guess", At = In, Host,
        What = strcat(Failures, " failed logins with ", Accounts, " strange accounts from ", Peer,
            ", then a good one")
}
```

There's no pace in it any more, and the limit is lower than before, although the old one had fifty false alarms.

**Pulse.** The pace is gone, too. What stays is that somebody talks to a network that hardly anybody knows, and does so at noon, at midnight and at four in the morning:

```kql
// Hiding the pace is cheap, and so is a second address. Being quiet all night is expensive,
// because then the attacker can only work while people do.
.create-or-alter function with (
    docstring = "Talks to a network that few others know, around the clock")
Pulse(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
      hours: long = 20) {
    let Calls = T
        | where Kind == "connection"
        | extend Network = strcat(extract(@"^\d+\.\d+\.\d+", 0, Peer), ".0/24");
    Calls
    | summarize Hours = count_distinct(bin(At, 1h)), At = min(At) by World, Host, Network
    | where Hours >= hours
    | join kind=inner (
        Calls | summarize Machines = count_distinct(Host) by World, Network | where Machines <= 2
        ) on World, Network
    | project World, Rule = "pulse", At, Host,
        What = strcat("talks to ", Network, " in ", Hours, " different hours")
}
```

**Spread.** Everybody logs in on servers, so logins on servers say nothing. But who logs in on other people's laptops?

```kql
// Everybody logs in on servers. Hardly anybody logs in on other people's laptops, so a few of
// them are enough.
.create-or-alter function with (
    docstring = "One machine logs in on many that hardly anybody logs in on")
Spread(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
       many: long = 2, within: timespan = 1d) {
    let Logins = T | where Kind == "login" and Peer != Host | project World, Peer, Host, At;
    let Quiet = Logins
        | summarize Visitors = count_distinct(Peer) by World, Host
        | where Visitors <= 3
        | project World, Host;
    Logins
    | join kind=inner Quiet on World, Host
    | summarize At = min(At), Last = max(At), Machines = count_distinct(Host) by World, Peer
    | where Machines >= many and Last - At <= within
    | project World, Rule = "spread", At, Host = Peer,
        What = strcat("logs in on ", Machines, " machines that are left alone otherwise")
}
```

```text
$ python drill.py deploy
deployed
$ python drill.py play
60 worlds, 107018 events, 90 attacks
$ python drill.py ask ask/score.kql
Rule    Attacks  Caught  FalseAlarms
------  -------  ------  -----------
guess        30      30            0
pulse        30      30            0
spread       30      30            0
```

All attacks caught, and the false alarms went from 110 to none.

> [!PITFALL]
> No false alarms at all in 120 days? Be suspicious. The same person invented the people and the rules, and knew about the weather. In F4.4 you'll meet a company with other habits.

## Step 4: search again

```text
$ python evade.py
guess: 30 of 75 mixtures get through. The smallest ones:
    sources 6
pulse: 12 of 24 mixtures get through. The smallest ones:
    sleeps 1
spread: 4 of 16 mixtures get through. The smallest ones:
    sources 6
```

Compare it with the list at the top.

- To guess a password, waiting doesn't help any more, and other accounts don't either. The attacker needs six machines, and each of them can fail only twice.
- To call home, a wild pace and forty addresses are useless. The program has to sleep at night.
- To spread to six machines, six are needed to do it from.

There are still holes. The program only knows the tricks in its list, too: all forty addresses lie in one network, and somebody who rents them in forty networks gets through. There always are holes. But they've become expensive, and what the attacker does in place of it can be seen elsewhere: whoever takes over six laptops leaves traces on six laptops.

## Break it: the weather and the thief

Could you lower the limit, to catch the program that sleeps? In the data, it now looks like this: one laptop talks to an address that nobody else uses, every ten minutes, during working hours. Here's the person who looks at the weather: one laptop talks to an address that nobody else uses, every ten minutes, during working hours.

```kql
Events
| invoke Pulse(hours = 8)
| project World, Rule, At, Host
| invoke Wrong(Truth)
| summarize FalseAlarms = count()
```

```text
FalseAlarms
-----------
         59
```

(Run `python drill.py play` first, because `evade.py` has put its own worlds into the table.) With eight hours in place of twenty, you'd catch the sleeping program, and also 59 people with an umbrella. **In these columns, the two are the same.** No limit and no cleverness will separate them. You need something that isn't in the table yet: who owns the address, how much is sent, which program on the laptop does it. Knowing that is worth more than a tenth version of the rule, because now you know what to collect.

```text
$ python drill.py test
5 tests, 0 failed
```

## Practice

**1.** Invent a trick that isn't in `TRICKS` and that gets past the new `Guess`. What does it cost?

:::answer
One is to guess a user's password from **that user's own** laptop, if the attacker is already there. The account is at home, so nothing is strange. The cost: they get in only as somebody whose laptop they already have. Another one is to try passwords against something that doesn't write to your table, such as a stolen file. Then no rule on earth sees it, and it doesn't cost much. Write such things down as well.
:::

**2.** The new `Guess` calls the machine from which an account logs in **most often** its home. How does an attacker use that?

:::answer
They log in successfully with the stolen account more often than its owner, for example once a minute for an hour. Then the attacker's machine is the home, and from now on the owner is a stranger. It helps to learn the homes from last month and not from the days that you check, and to have an alarm for an account whose home changes.
:::

**3.** Put a price on each knob, so that `evade.py` can sort the holes from cheap to expensive. Which numbers would you take?

:::answer
There's no right answer, but you can begin with time. A longer gap costs `tries * gap`, and a machine costs as long as you think it takes to break into one, perhaps a day. The numbers will be wrong, and that's all right. What you need is the order, and the talk about it with a colleague is worth more than the numbers.
:::

## The files

:::solution evade.py
```python
"""Plays the attacker who has read your rules: tries every mixture of tricks, and looks for the
smallest one that works.

    python evade.py
"""

from itertools import product

import drill
from world import ATTACKS, invent

TRICKS = {
    "guess": {
        "gap": [30, 60, 180, 600, 1800],
        "sources": [1, 2, 4, 6, 12],
        "accounts": [1, 3, 12],
    },
    "pulse": {"jitter": [0.2, 0.5, 0.9], "addresses": [1, 2, 4, 40], "sleeps": [0, 1]},
    "spread": {"gap": [120, 600, 1800, 7200], "sources": [1, 2, 3, 6]},
}
TRIES = 6  # worlds for each mixture


def mixtures(attack: str) -> list[dict]:
    return [dict(zip(TRICKS[attack], values)) for values in product(*TRICKS[attack].values())]


def smaller(a: dict, b: dict) -> bool:
    """Is a the same trick as b, with less effort in at least one place and with more in none?"""
    return a != b and all(a[knob] <= b[knob] for knob in a)


def main() -> None:
    plans = [(attack, how) for attack in TRICKS for how in mixtures(attack)]
    worlds = [
        invent(1 + n * TRIES + k, {attack: how}, web=False)
        for n, (attack, how) in enumerate(plans)
        for k in range(TRIES)
    ]
    drill.play(worlds)
    caught = {
        row["World"] for row in drill.kusto("Events | invoke Findings() | invoke Caught(Truth)")
    }
    for attack in TRICKS:
        escaped = []
        for n, (name, how) in enumerate(plans):
            if (
                name == attack
                and sum(1 + n * TRIES + k in caught for k in range(TRIES)) <= TRIES // 3
            ):
                escaped.append(how)
        least = [a for a in escaped if not any(smaller(b, a) for b in escaped)]
        print(
            f"{attack}: {len(escaped)} of {len(mixtures(attack))} mixtures get through. The smallest ones:"
        )
        for how in least:
            changed = {
                knob: value for knob, value in how.items() if value != ATTACKS[attack][knob]
            }
            print(
                "    "
                + (
                    ", ".join(f"{knob} {value}" for knob, value in changed.items())
                    or "nothing has to change"
                )
            )


if __name__ == "__main__":
    main()
```
:::

:::solution functions/10-guess.kql
```kql
// Accounts are at home on the machine from which they log in most often. Mistyping at home is
// normal. Failing somewhere else isn't, with one account or many, in ten minutes or ten hours.
.create-or-alter function with (
    docstring = "Failed logins with accounts that don't belong there, and then a good one")
Guess(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
      many: long = 3, within: timespan = 12h) {
    let Home = T
        | where Kind == "login"
        | summarize Times = count() by World, User, Peer
        | summarize arg_max(Times, Peer) by World, User
        | project World, User, Home = Peer;
    let Strange = T
        | where Kind in ("login", "login failed")
        | join kind=leftouter Home on World, User
        | where Peer != Home or Home == "";
    Strange
    | where Kind == "login failed"
    | join kind=inner (
        T | where Kind == "login" | project World, Host, Peer, In = At
        ) on World, Host, Peer
    | where At between ((In - within) .. In)
    | summarize Failures = count(), Accounts = count_distinct(User) by World, Host, Peer, In
    | where Failures >= many
    | summarize arg_min(In, Failures, Accounts) by World, Host, Peer
    | project World, Rule = "guess", At = In, Host,
        What = strcat(Failures, " failed logins with ", Accounts, " strange accounts from ", Peer,
            ", then a good one")
}
```
:::

:::solution functions/20-pulse.kql
```kql
// Hiding the pace is cheap, and so is a second address. Being quiet all night is expensive,
// because then the attacker can only work while people do.
.create-or-alter function with (
    docstring = "Talks to a network that few others know, around the clock")
Pulse(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
      hours: long = 20) {
    let Calls = T
        | where Kind == "connection"
        | extend Network = strcat(extract(@"^\d+\.\d+\.\d+", 0, Peer), ".0/24");
    Calls
    | summarize Hours = count_distinct(bin(At, 1h)), At = min(At) by World, Host, Network
    | where Hours >= hours
    | join kind=inner (
        Calls | summarize Machines = count_distinct(Host) by World, Network | where Machines <= 2
        ) on World, Network
    | project World, Rule = "pulse", At, Host,
        What = strcat("talks to ", Network, " in ", Hours, " different hours")
}
```
:::

:::solution functions/30-spread.kql
```kql
// Everybody logs in on servers. Hardly anybody logs in on other people's laptops, so a few of
// them are enough.
.create-or-alter function with (
    docstring = "One machine logs in on many that hardly anybody logs in on")
Spread(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
       many: long = 2, within: timespan = 1d) {
    let Logins = T | where Kind == "login" and Peer != Host | project World, Peer, Host, At;
    let Quiet = Logins
        | summarize Visitors = count_distinct(Peer) by World, Host
        | where Visitors <= 3
        | project World, Host;
    Logins
    | join kind=inner Quiet on World, Host
    | summarize At = min(At), Last = max(At), Machines = count_distinct(Host) by World, Peer
    | where Machines >= many and Last - At <= within
    | project World, Rule = "spread", At, Host = Peer,
        What = strcat("logs in on ", Machines, " machines that are left alone otherwise")
}
```
:::

:::solution old/10-guess.kql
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

:::solution old/20-pulse.kql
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

:::solution old/30-spread.kql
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

:::solution tests/10-rules.kql
```kql
// test: strange accounts and then a good login
let T = range Id from 1 to 7 step 1
    | project World = 1, Id, At = datetime(2026-12-21 10:00) + Id * 1m, Host = "srv-1",

        User = "user09", Kind = iff(Id == 7, "login", "login failed"), Peer = "ws-01";
let Home = range Id from 11 to 13 step 1
    | project World = 1, Id, At = datetime(2026-12-21 08:00) + Id * 1m, Host = "srv-2",
        User = "user09", Kind = "login", Peer = "ws-09";
union T, Home
| invoke Findings()
| summarize Got = strcat_array(make_list(strcat(Rule, " ", Host)), ", ")
| where Got != "guess srv-1"

// test: somebody mistypes at their own desk
range Id from 1 to 12 step 1
| project World = 1, Id, At = datetime(2026-12-21 10:00) + Id * 1m, Host = "srv-1",
    User = "user09", Kind = iff(Id > 9, "login", "login failed"), Peer = "ws-09"
| invoke Findings()

// test: calls around the clock to a network that nobody else knows
range Id from 1 to 30 step 1
| project World = 1, Id, At = datetime(2026-12-21) + Id * 1h, Host = "ws-01",
    User = "user01", Kind = "connection", Peer = strcat("198.51.100.", Id)
| invoke Findings()
| summarize Got = strcat_array(make_list(strcat(Rule, " ", Host)), ", ")
| where Got != "pulse ws-01"

// test: one machine logs in on five laptops
range Id from 1 to 5 step 1
| project World = 1, Id, At = datetime(2026-12-21 03:00) + Id * 1m, Host = strcat("ws-1", Id),
    User = "svc", Kind = "login", Peer = "ws-01"
| invoke Findings()
| summarize Got = strcat_array(make_list(strcat(Rule, " ", Host)), ", ")
| where Got != "spread ws-01"
```
:::

## Self-check

> [!CHECK]
> - Why does the program only show the smallest mixtures?
> - Which signs can an attacker change for free?
> - What do you do when an attack and a habit look the same?
> - Why is a lower limit possible in the new `Guess`?

## Checkpoint

The rules are better than before, as long as every event arrives. In F4.3 they don't.
