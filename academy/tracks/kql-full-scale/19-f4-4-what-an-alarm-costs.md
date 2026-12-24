---
title: "F4.4: What an alarm costs"
group: "Level 4: Expert (firedrill)"
summary: Meet a company with other habits, choose limits by what they catch and what they cost, check them on worlds that you haven't tuned for, and work out how many alarms are real when attacks are rare.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

Rules with limits that you can defend. Not "six, because it felt right", but six because of this:

```text
$ python choose.py 5
rule     limit            chosen on           checked on   true rate of catching
guess        6    29 of 30, 0 false    26 of 30, 0 false   70% to 95%
pulse        1    30 of 30, 0 false    30 of 30, 0 false   89% to 100%
spread       4    27 of 30, 5 false    27 of 30, 5 false   74% to 97%
```

The limits were chosen on 60 companies and then tried on 60 others. The last column says how good the rule really is, as far as anybody can know after 30 attacks.

## What you'll learn

- Why no false alarms in the drill mean nothing in another company
- The curve: every possible limit, what it catches and what it costs
- Tuning on one half, checking on the other
- Exceptions with a reason and an end
- Why most alarms are false, even with a good rule

## Step 1: another company

The rules from F4.3 made no false alarm in 60 companies. The worlds from number 101 on are companies in which people do other things:

```python
def other_habits(world: World) -> None:
    """A company that you haven't seen. Nobody here does anything bad either."""
    backup, helper = world.pick(LAPTOPS), world.pick(LAPTOPS)
    for minute in range(world.between(0, 1200), 2880, 20):  # photos, day and night
        world.add(minute * 60 + 11, backup, "user" + backup[-2:], "connection", "192.0.2.10")
    for day in range(2):
        for _ in range(world.between(1, 3)):  # the help desk looks at other people's laptops
            at, laptop = (
                day * DAY + world.between(9, 16) * 3600 + world.between(0, 3599),
                world.pick(LAPTOPS),
            )
            if laptop != helper:
                world.add(at, laptop, "help", "login", helper)
        for guest in world.rng.sample(range(1, 21), 5):  # people without a desk of their own today
            at, desk = (
                day * DAY + world.between(9, 16) * 3600 + world.between(0, 3599),
                world.pick(LAPTOPS),
            )
            server = world.pick(SERVERS)
            for miss in range(world.pick([0, 0, 0, 1, 1, 2, 3, 5])):
                world.add(at - 15 * (miss + 1), server, f"user{guest:02}", "login failed", desk)
            world.add(at, server, f"user{guest:02}", "login", desk)
```

Somebody saves photos, day and night. The help desk logs in on other people's laptops, because that's its job. Some people have no desk of their own and mistype somewhere else each day. Nothing about that is bad. The attacks are the same as before.

```text
$ python drill.py play 101 160
60 worlds, 116236 events, 90 attacks
$ python drill.py ask ask/score.kql
Rule    Attacks  Caught  FalseAlarms
------  -------  ------  -----------
guess        30      29          111
pulse        30      30           59
spread       30      29           16
```

From 0 to nearly 200. The rules hadn't learned what an attack is. They'd learned what the people in **my** worlds do. This happens with every rule that's written at one desk and used at another, and it's called *overfitting*.

> [!PITFALL]
> These companies come from the same head as the first ones. Yours has habits that nobody thought of. Before a rule goes live, let it run over a month of your own events, without alarms, and read what it would have said.

## Step 2: how strong is a sign?

Until now, each rule decided for itself what's enough. From now on, a rule says how **strong** a sign is, and one place decides:

```kql
// The rules say how strong a sign is. What's strong enough is decided here, and nowhere else.
.create-or-alter function with (docstring = "How strong a sign has to be")
Limits() {
    datatable(Rule: string, Limit: long) ["guess", 6, "pulse", 20, "spread", 4]
}
```

`Signs` returns everything, weak or strong. That makes something new possible. You don't have to try out one limit after the other, because one run knows the answer for all of them:

```kql
.create-or-alter function with (
    docstring = "What every possible limit would catch, and what it would cost")
Curve(S: (World: long, Rule: string, At: datetime, Host: string, Strength: long),
      Real: (World: long, Attack: string, Hosts: dynamic, First: datetime, Last: datetime)) {
    let Judged = S
        | join kind=leftouter (Real | mv-expand Host = Hosts to typeof(string)) on World, Host
        | extend There = isnotempty(Attack) and At between ((First - 1h) .. (Last + 1h))
        | summarize Hit = countif(There and Rule == Attack) > 0, There = countif(There) > 0
            by World, Rule, Host, Strength;
    // A machine that the attacker was on is no false alarm, whatever else is said about it
    let Touched = Judged | where There | distinct World, Rule, Host;
    Judged
    | join kind=leftouter (Touched | extend Mine = true) on World, Rule, Host
    | mv-expand Limit = range(1, Strength) to typeof(long)
    | summarize Caught = count_distinctif(World, Hit),
        FalseAlarms = count_distinctif(strcat(World, " ", Host), isnull(Mine))
        by Rule, Limit
}
```

A sign with the strength 5 would raise an alarm for the limits 1, 2, 3, 4 and 5. So `mv-expand` makes five rows of it, and then it's only counting.

```text
$ python drill.py ask ask/curve.kql
Rule    Limit  Caught  FalseAlarms
------  -----  ------  -----------
guess       1      29          189
guess       2      29          141
guess       3      29          111
guess       4      29           58
guess       5      29           57
guess       6      29            0
guess       7      29            0
guess       8      29            0
guess       9      29            0
guess      10      29            0
guess      11      29            0
guess      12      29            0
guess      13       1            0
guess      14       1            0
guess      15       1            0
pulse       4      30            0
pulse       8      30            0
pulse      12      30            0
pulse      16      30            0
pulse      20      30            0
pulse      24      30            0
pulse      28      30            0
pulse      32      30            0
pulse      36      18            0
spread      1      29           16
spread      2      29           16
spread      3      29           12
spread      4      27            5
spread      5      20            1
spread      6       7            0
```

Read it from the top to the bottom, for each rule. With a higher limit, you catch less and pay less. There's no right limit in this table. There's only the question of what you want to pay.

## Step 3: a budget

Ask the people who have to answer the alarms how many false ones they can take. If they say "five in a hundred days for each rule", that's a number you can calculate with:

```python
def main(alarms: str = "5") -> None:
    budget, seen, unseen = float(alarms) * DAYS / 100, curve(SEEN), curve(UNSEEN)
    of = len(SEEN) // 2  # every second world is attacked
    print(
        f"{'rule':8}{'limit':>6}   {'chosen on':>18}   {'checked on':>18}   true rate of catching"
    )
    for rule, limits in seen.items():
        good = [(caught, -limit) for limit, (caught, false) in limits.items() if false <= budget]
        caught, limit = max(good, default=(0, 0))
```

Of all limits that keep to the budget, take the one that catches the most. If several catch the same, take the lowest, because it leaves the attacker less room.

Then comes the most important line: the result is checked on companies that weren't there when you chose. The numbers from the first half are always a little too good, because you picked the limit that fits them. Only the second half is honest, and only **once**. If you look at it, change something and look again, it's part of the first half.

```text
$ python choose.py 0
rule     limit            chosen on           checked on   true rate of catching
guess        6    29 of 30, 0 false    26 of 30, 0 false   70% to 95%
pulse        1    30 of 30, 0 false    30 of 30, 0 false   89% to 100%
spread       6     7 of 30, 0 false     2 of 30, 0 false   2% to 21%
$ python choose.py 20
rule     limit            chosen on           checked on   true rate of catching
guess        6    29 of 30, 0 false    26 of 30, 0 false   70% to 95%
pulse        1    30 of 30, 0 false    30 of 30, 0 false   89% to 100%
spread       1   29 of 30, 16 false   29 of 30, 11 false   83% to 99%
```

- **guess** has a clear answer. At 6, nobody mistypes any more, and the attacks are still far away.
- **spread** has none. With no false alarms at all, it's worthless. With a budget of five, it catches 27 of 30.
- **pulse** says 1. That's a trap. After the exception in the next step, there's nobody left in these companies who comes near the rule, so every limit looks the same. The data doesn't say that 1 is good. It says nothing. So we leave it at 20.

> [!NOTE]
> **27 of 30 isn't 90 percent.** Throw a coin with "caught" on 90 of 100 sides, and in 30 throws you may see 25 or 29. The last column turns that around: with 27 of 30, the true rate is somewhere between 74 and 97 percent. If you need to know it better, invent more worlds. And no false alarm in 120 days doesn't mean "never". It means that there are probably fewer than three in 120 days.

## Step 4: when no limit helps

The photos that are saved day and night were 59 false alarms, and no limit separates them from a program that calls home. In F4.2, you saw why: in these columns, they're the same.

A person can separate them. They ask the owner of the laptop, and then they write it down:

```kql
// What a person has looked at and found harmless. Every line has a reason, and an end.
.create-merge table Known (Rule: string, Thing: string, Why: string, Ends: datetime)

.set-or-replace Known <|
    datatable(Rule: string, Thing: string, Why: string, Ends: datetime) [
        "pulse", "192.0.2.0/24", "photo backup, asked the owner", datetime(2027-06-30)]
```

It's a table and not a line in the rule, so that everybody can see what the rules don't look at. Each line has a reason and an end. On that day, somebody has to look again. Without an end, such a list only ever gets longer, and nobody dares to delete a line, because nobody remembers why it's there.

It has a price as well. An attacker who gets their orders through the same photo service isn't seen by `Pulse` any more. That's why an exception should be as small as possible: this one network, not "all photo services", and only for this rule.

## Step 5: what does the attacker get for it?

A higher limit for `Guess` and `Spread` means fewer false alarms. But every step costs something on the other side as well. Let the attacker from F4.2 look at the new limits:

```text
$ python evade.py
guess: 45 of 75 mixtures get through. The smallest ones:
    sources 4
pulse: 12 of 24 mixtures get through. The smallest ones:
    sleeps 1
spread: 12 of 16 mixtures get through. The smallest ones:
    sources 2
```

With the limit 3, the attacker needed six machines for guessing. Now four are enough. For spreading, two are enough in place of six. That's the real price of the quiet, and it isn't in any score.

So there are three numbers for each limit: what it catches, how often it cries wolf, and what it costs to get around it. If somebody shows you only the first two, ask for the third.

> [!NOTE]
> While this lesson was being written, `evade.py` found something else here: waiting half an hour between two tries was suddenly enough again. That wasn't the limit, but a mistake. If somebody logs in from the same laptop in between, there are two good logins, and `Guess` reported the first one with its few failures, and not the one with the most. With the low limit, that had never mattered. No score had shown it. The repaired lines are in `functions/10-guess.kql`, and there's a test for it in `40-curve.kql`.

## Break it: most alarms are false

`Spread` catches 27 of 30 and makes five false alarms in 120 days. That sounds good. In the drill, 27 of 32 alarms are real. But in the drill, every second company is attacked within two days. How is it with you?

```kql
// 27 of 30 attacks caught, 5 false alarms in 120 days. How many alarms are real?
let Caught = 27.0 / 30;
let FalseADay = 5.0 / 120;
datatable(DaysBetweenAttacks: long) [2, 20, 200, 2000]
| extend RealADay = Caught / DaysBetweenAttacks
| project DaysBetweenAttacks, RealOf100Alarms = round(100 * RealADay / (RealADay + FalseADay), 1)
```
```text
$ python drill.py ask ask/odds.kql
DaysBetweenAttacks  RealOf100Alarms
------------------  ---------------
                 2             91.5
                20             51.9
               200              9.7
              2000              1.1
```

If an attack comes every two days, 91 of 100 alarms are real. If one comes every 200 days, it's ten. If it's one in 2,000 days, it's one, and **nothing about the rule has changed**. When what you look for is rare, nearly all of the alarms are about something else, however good the rule is.

That's no reason to throw it away. One real alarm in a hundred is still an attack that you've found. But it tells you what to do: make each alarm quick to answer, and let weak signs count only together. In sparktrail, a case was worth something because six different rules pointed to the same machines (F3.4).

```text
$ python drill.py play 101 160
60 worlds, 116236 events, 90 attacks
$ python drill.py test
10 tests, 0 failed
```

The first test in `tests/40-curve.kql` compares the curve with the score. Both count the same thing in different ways, so they have to agree.

## Practice

**1.** Your colleague tunes on all 120 companies, since more data is better. What do they lose?

:::answer
They lose the only honest number. The limits may even be a little better, but nobody knows how good they are. If you want both, divide the worlds into five parts, tune on four and check on the fifth, and do that five times, with another fifth each time. That's called cross-validation. With invented worlds it's easier, of course: make new ones.
:::

**2.** With a budget of 20, `choose.py` picks the limit 1 for `Spread`, although 2 has the same numbers. Would you follow it?

:::answer
No. A sign with the strength 1 is one login on one quiet laptop. In these worlds, nobody does only that, so 1 and 2 look the same here, and in yours they won't. When the data can't tell two limits apart, your knowledge has to. The program only knows its numbers.
:::

**3.** Somebody wants to add the help desk to `Known`, so that `Spread` is quiet. Write the line, and say what you'd want to know first.

:::solution
```kql
"spread", "ws-07", "help desk, runs until the new tool is there", datetime(2027-01-31)
```

That's the machine of the help desk, and it's a big hole: it can log in everywhere, so it's exactly the machine that an attacker wants. It would be better to have a rule only for it, for example that it logs in on no more than three laptops a day, and never at night. The most powerful machines should get the fewest exceptions, and in real life it's the other way round.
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


def other_habits(world: World) -> None:
    """A company that you haven't seen. Nobody here does anything bad either."""
    backup, helper = world.pick(LAPTOPS), world.pick(LAPTOPS)
    for minute in range(world.between(0, 1200), 2880, 20):  # photos, day and night
        world.add(minute * 60 + 11, backup, "user" + backup[-2:], "connection", "192.0.2.10")
    for day in range(2):
        for _ in range(world.between(1, 3)):  # the help desk looks at other people's laptops
            at, laptop = (
                day * DAY + world.between(9, 16) * 3600 + world.between(0, 3599),
                world.pick(LAPTOPS),
            )
            if laptop != helper:
                world.add(at, laptop, "help", "login", helper)
        for guest in world.rng.sample(range(1, 21), 5):  # people without a desk of their own today
            at, desk = (
                day * DAY + world.between(9, 16) * 3600 + world.between(0, 3599),
                world.pick(LAPTOPS),
            )
            server = world.pick(SERVERS)
            for miss in range(world.pick([0, 0, 0, 1, 1, 2, 3, 5])):
                world.add(at - 15 * (miss + 1), server, f"user{guest:02}", "login failed", desk)
            world.add(at, server, f"user{guest:02}", "login", desk)


def invent(
    number: int, attacks: dict | None = None, web: bool = True, seed: int | None = None
) -> World:
    """World number so and so. Every second one is attacked, unless you say what should happen.
    From 101 on, the people have other habits."""
    world = World(number, seed)
    world.staff(web)
    if number > 100:
        other_habits(world)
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

:::solution choose.py
```python
"""Chooses the limits on one half of the worlds, and checks them on the half that it hasn't seen.

python choose.py ALARMS     at most so many false alarms of each rule in 100 days
"""

import sys
from math import sqrt

import drill
from world import invent

SEEN, UNSEEN = range(101, 161), range(161, 221)
DAYS = 2 * len(SEEN)


def curve(numbers: range) -> dict[str, dict[int, tuple[int, int]]]:
    """For each rule and limit: attacks caught, false alarms."""
    drill.play([invent(number) for number in numbers])
    found: dict = {}
    for row in drill.kusto(
        "Events | invoke Signs() | invoke Curve(Truth) | order by Rule asc, Limit asc"
    ):
        found.setdefault(row["Rule"], {})[row["Limit"]] = (row["Caught"], row["FalseAlarms"])
    return found


def between(hits: int, of: int) -> str:
    """The range in which the true rate lies, 19 times out of 20 (Wilson)."""
    z, rate = 1.96, hits / of
    middle, wide = (
        rate + z * z / (2 * of),
        z * sqrt(rate * (1 - rate) / of + z * z / (4 * of * of)),
    )
    low, high = (middle - wide) / (1 + z * z / of), (middle + wide) / (1 + z * z / of)
    return f"{low:.0%} to {min(high, 1):.0%}"


def main(alarms: str = "5") -> None:
    budget, seen, unseen = float(alarms) * DAYS / 100, curve(SEEN), curve(UNSEEN)
    of = len(SEEN) // 2  # every second world is attacked
    print(
        f"{'rule':8}{'limit':>6}   {'chosen on':>18}   {'checked on':>18}   true rate of catching"
    )
    for rule, limits in seen.items():
        good = [(caught, -limit) for limit, (caught, false) in limits.items() if false <= budget]
        caught, limit = max(good, default=(0, 0))
        if not caught:
            print(f"{rule:8}  no limit keeps to the budget and catches anything")
            continue
        now = unseen[rule].get(-limit, (0, 0))
        cells = [f"{c} of {of}, {f} false" for c, f in (limits[-limit], now)]
        print(f"{rule:8}{-limit:>6}   {cells[0]:>18}   {cells[1]:>18}   {between(now[0], of)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
```
:::

:::solution tables/02-known.kql
```kql
// What a person has looked at and found harmless. Every line has a reason, and an end.
.create-merge table Known (Rule: string, Thing: string, Why: string, Ends: datetime)

.set-or-replace Known <|
    datatable(Rule: string, Thing: string, Why: string, Ends: datetime) [
        "pulse", "192.0.2.0/24", "photo backup, asked the owner", datetime(2027-06-30)]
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
        | where Peer != Home or Home == "";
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

:::solution functions/20-pulse.kql
```kql
// Hiding the pace is cheap, and so is a second address. Being quiet all night is expensive,
// because then the attacker can only work while people do.
.create-or-alter function with (
    docstring = "Talks to a network that few others know, around the clock")
Pulse(T: (World: long, At: datetime, Host: string, User: string, Kind: string, Peer: string),
      hours: long = 8) {
    let Calls = T
        | where Kind == "connection"
        | extend Network = strcat(extract(@"^\d+\.\d+\.\d+", 0, Peer), ".0/24");
    Calls
    | summarize Hours = count_distinct(bin(At, 1h)), At = min(At) by World, Host, Network
    | where Hours >= hours
    | join kind=inner (
        Calls | summarize Machines = count_distinct(Host) by World, Network | where Machines <= 2
        ) on World, Network
    | project World, Rule = "pulse", At, Host, Strength = Hours, Thing = Network,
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
       many: long = 1, within: timespan = 1d) {
    let Logins = T | where Kind == "login" and Peer != Host | project World, Peer, Host, At;
    let Quiet = Logins
        | summarize Visitors = count_distinct(Peer) by World, Host
        | where Visitors <= 3
        | project World, Host;
    Logins
    | join kind=inner Quiet on World, Host
    | summarize At = min(At), Last = max(At), Machines = count_distinct(Host) by World, Peer
    | where Machines >= many and Last - At <= within
    | project World, Rule = "spread", At, Host = Peer, Strength = Machines, Thing = Peer,
        What = strcat("logs in on ", Machines, " machines that are left alone otherwise")
}
```
:::

:::solution functions/40-findings.kql
```kql
// The rules say how strong a sign is. What's strong enough is decided here, and nowhere else.
.create-or-alter function with (docstring = "How strong a sign has to be")
Limits() {
    datatable(Rule: string, Limit: long) ["guess", 6, "pulse", 20, "spread", 4]
}

.create-or-alter function with (docstring = "The exceptions that haven't ended yet")
Valid(K: (Rule: string, Thing: string, Ends: datetime), day: datetime) {
    K | where Ends > day
}

.create-or-alter function with (docstring = "Everything that the rules see, strong or weak")
Signs(T: (World: long, Id: long, At: datetime, Host: string, User: string, Kind: string,
          Peer: string)) {
    let Good = T | invoke Clean();
    union (Good | invoke Guess()), (Good | invoke Pulse()), (Good | invoke Spread())
    | join kind=leftanti (Known | invoke Valid(datetime(2026-12-21))) on Rule, Thing
}

.create-or-alter function with (docstring = "The signs that are strong enough")
Findings(T: (World: long, Id: long, At: datetime, Host: string, User: string, Kind: string,
             Peer: string)) {
    T
    | invoke Signs()
    | join kind=inner Limits() on Rule
    | where Strength >= Limit
    | project World, Rule, At, Host, Strength, What
}
```
:::

:::solution functions/60-curve.kql
```kql
.create-or-alter function with (
    docstring = "What every possible limit would catch, and what it would cost")
Curve(S: (World: long, Rule: string, At: datetime, Host: string, Strength: long),
      Real: (World: long, Attack: string, Hosts: dynamic, First: datetime, Last: datetime)) {
    let Judged = S
        | join kind=leftouter (Real | mv-expand Host = Hosts to typeof(string)) on World, Host
        | extend There = isnotempty(Attack) and At between ((First - 1h) .. (Last + 1h))
        | summarize Hit = countif(There and Rule == Attack) > 0, There = countif(There) > 0
            by World, Rule, Host, Strength;
    // A machine that the attacker was on is no false alarm, whatever else is said about it
    let Touched = Judged | where There | distinct World, Rule, Host;
    Judged
    | join kind=leftouter (Touched | extend Mine = true) on World, Rule, Host
    | mv-expand Limit = range(1, Strength) to typeof(long)
    | summarize Caught = count_distinctif(World, Hit),
        FalseAlarms = count_distinctif(strcat(World, " ", Host), isnull(Mine))
        by Rule, Limit
}
```
:::

:::solution ask/curve.kql
```kql
Events
| invoke Signs()
| invoke Curve(Truth)
| where Rule != "pulse" or Limit % 4 == 0
| order by Rule asc, Limit asc
```
:::

:::solution ask/odds.kql
```kql
// 27 of 30 attacks caught, 5 false alarms in 120 days. How many alarms are real?
let Caught = 27.0 / 30;
let FalseADay = 5.0 / 120;
datatable(DaysBetweenAttacks: long) [2, 20, 200, 2000]
| extend RealADay = Caught / DaysBetweenAttacks
| project DaysBetweenAttacks, RealOf100Alarms = round(100 * RealADay / (RealADay + FalseADay), 1)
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
| summarize Got = strcat_array(make_list(strcat(Rule, " ", Host, " ", Strength)), ", ")
| where Got != "guess srv-1 6"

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
| summarize Got = strcat_array(make_list(strcat(Rule, " ", Host, " ", Strength)), ", ")
| where Got != "pulse ws-01 30"

// test: one machine logs in on five laptops
range Id from 1 to 5 step 1
| project World = 1, Id, At = datetime(2026-12-21 03:00) + Id * 1m, Host = strcat("ws-1", Id),
    User = "svc", Kind = "login", Peer = "ws-01"
| invoke Findings()
| summarize Got = strcat_array(make_list(strcat(Rule, " ", Host, " ", Strength)), ", ")
| where Got != "spread ws-01 5"
```
:::

:::solution tests/40-curve.kql
```kql
// test: the curve and the score say the same about today's limits
let S = materialize(Events | invoke Signs());
S
| invoke Curve(Truth)
| join kind=inner Limits() on Rule, Limit
| join kind=fullouter (Events | invoke Findings() | invoke Score(Truth)) on Rule
| where Caught != Caught1 or FalseAlarms != FalseAlarms1

// test: every exception has a reason and an end
Known
| where isempty(Why) or isnull(Ends) or Ends > datetime(2026-12-21) + 370d

// test: the strongest sign counts, and not the first one
let T = range Id from 1 to 10 step 1
    | project World = 1, Id, At = datetime(2026-12-21 10:00) + Id * 1m, Host = "srv-1",
        User = "user09", Kind = iff(Id in (3, 10), "login", "login failed"), Peer = "ws-01";
let Home = range Id from 11 to 13 step 1
    | project World = 1, Id, At = datetime(2026-12-21 08:00) + Id * 1m, Host = "srv-2",
        User = "user09", Kind = "login", Peer = "ws-09";
union T, Home
| invoke Signs()
| where Rule == "guess"
| summarize Strength = max(Strength)
| where Strength != 8
```
:::

Delete `old/10-guess.kql`, `old/20-pulse.kql`, `old/30-spread.kql`. It has done its job.

## Self-check

> [!CHECK]
> - What did the rules learn in the first 60 companies?
> - Why are the limits checked on worlds that weren't used for choosing them?
> - What belongs into a line of `Known`?
> - Why are most alarms false if attacks are rare?

## Checkpoint

You know what your rules catch, what they cost and how to get around them. In F4.5, somebody changes a line in one of them. Would you notice?
