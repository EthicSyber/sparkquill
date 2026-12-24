---
title: "F3.6: The machine that finds what you didn't think of"
group: "Level 3: Engine (embertongue)"
summary: Let a program invent rules and events until two databases disagree, make the case as small as possible, find out what even that can't see, then ship and measure.
decks: [sql, kql, nosql]
labs: [linux-pipes-and-text]
tags: [sql, kql, mongodb, python, blue-team]
---
## What you'll build

A machine that makes up rules nobody would ever write, and events to go with them, and asks all three databases and the judge:

```text
$ python -m embertongue fuzz 20 1
1,400 random rules, and sql, kql, mongo and the judge agree on all of them
```

And everything around it that a tool needs to be released: finished files, one command that checks it all, and numbers for the speed.

## What you'll learn

- Random tests that can be repeated
- Shrinking: from 60 events and a monster of a rule to one line
- Finding out what your tests **don't** find
- Shipping translated rules, and measuring them

## Step 1: dice with a memory

This is called **differential testing** or fuzzing: give the same input to several programs, and see whether they agree. You don't have to know the right answer. That's what makes it so strong.

```python
class Dice(random.Random):
    """Everything follows from one number, so every case can be repeated."""

    def text(self) -> str:
        """Mostly short and similar, so that events and rules have something to do with each other."""
        return (
            self.choice(TEXTS[1:])
            if self.random() < 0.4
            else "".join(self.choice("aAb%.$ é") for _ in range(self.randint(1, 3)))
        )
```

Two things make the dice good:

**They're loaded.** Truly random text never matches truly random text, and every rule would find nothing. So the alphabet is `aAb%.$ é`, the texts are short, and an event's values come from a pool of three. Times jump by 299.999, 300 or 300.001 seconds, right around the edge of a window.

**They have a memory.** Everything follows from one number, the seed. "Seed 4711" is a complete bug report.

## Step 2: make it small

What the machine finds first looks horrible: a rule with nine conditions, inside each other, and 60 events. So it tries everything that's **one step simpler**:

```python
def smaller(node: Node) -> Iterator[Node]:
    """Everything that's one step simpler than this."""
    match node:
        case Not(part):
            yield part
            yield from map(Not, smaller(part))
```
```python
case And(parts) | Or(parts):
    yield from parts
    for n, part in enumerate(parts):
        if len(parts) > 2:
            yield type(node)(parts[:n] + parts[n + 1 :])
        for less in smaller(part):
            yield type(node)((*parts[:n], less, *parts[n + 1 :]))
```

Is the trouble still there? Then go on from there. Leave out half of the events, then a quarter, then single ones. Then remove field after field. It stops when nothing can be taken away any more.

## Break it: plant the mistakes

How do you know whether the machine is any good? Put in mistakes yourself, and see how long it takes. Here are all the ones from the last lessons, and some for counting:

```bash
python -m lab.mistakes sql   # and kql, and mongo
```

| Language | Planted mistake | Found after so many rules |
|---|---|---|
| SQL | no coalesce | 9 |
| SQL | lower() without COLLATE | 480 |
| SQL | LIKE '%...%' | 75 |
| SQL | quotes not doubled | 4 |
| SQL | cast without a look | 3 |
| SQL | sum() of nothing | 70 |
| SQL | no look back before the span | 26 |
| KQL | numbers without isnotnull | 177 |
| KQL | `=~` for `==` | **not found in a minute** |
| KQL | tolower() | 1,040 |
| KQL | has for contains | 306 |
| KQL | ipv4_is_in_range | 18 |
| KQL | join without a kind | 23 |
| KQL | a missing user counts as a name | 187 |
| KQL | join on the same slot only | 26 |
| KQL | dcount() for count_distinct() | **not found in a minute** |
| MongoDB | no $ifNull | 11 |
| MongoDB | $lt without a look at null | 11 |
| MongoDB | no $literal | 13 |
| MongoDB | $regexMatch with the text as it is | 27 |
| MongoDB | endswith: found at length minus length | 64 |
| MongoDB | a missing user counts as a name | 164 |

Look at what's left of the monsters. One event, one condition, and you see the reason straight away:

```text
== LIKE '%...%': found after 75 rules
sql and the judge disagree about: command contains "%"
    only sql finds {'command': ' .'}
    event at 10:30:02.004000 {'command': ' .'}
== sum() of nothing: found after 70 rules
sql and the judge disagree about: port is missing
    by host in 3600s when sum(bytes) == 0
    only the judge finds ('i',) with 1 hits from 10:10:00.001000
    event at 10:10:00.001000 {'host': 'I'}
== tolower(): found after 1040 rules
kql and the judge disagree about: port in (1)
    by source in 30s when distinct(source) < 4
    only the judge finds ('É',) with 1 hits from 11:05:00.000000
    only kql finds ('é',) with 1 hits from 11:05:00.000000
    event at 11:05:00.000000 {'source': 'É', 'port': 1}
== join on the same slot only: found after 26 rules
kql and the judge disagree about: port > 0
    by host in 3600s when sum(bytes) >= 9
    only the judge finds ('bb%',) with 1 hits from 11:10:32.001000
    event at 10:10:59.999000 {'host': 'bb%', 'port': 12, 'bytes': 7}
    event at 11:10:32.001000 {'host': 'bb%', 'port': 2147483648, 'bytes': 7}
```

And now the two lines that say **not found**. They're the most valuable ones in the table.

**`=~`** needs a rule with `é` and an event with exactly `É` in the same field, and that hardly ever comes up by chance. The orderly list from F3.2 finds it at once, with 24 wrong conditions. So you need both: **the list for what you know, and the dice for what you don't.**

**`dcount()`** is worse, because both are blind there. It estimates, but with a handful of values the estimate is exact. There are at most 61 events in one of our random worlds. On a large amount of data it looks like this:

```sql
range x from 1 to 3000 step 1
| extend user = strcat("user", x)
| summarize dcount(user), count_distinct(user)
```

| Different names | `dcount` says | `count_distinct` says |
|---|---|---|
| 1,000 | 1,000 | 1,000 |
| 2,000 | 2,004 | 2,000 |
| 3,000 | 3,001 | 3,000 |
| 10,000 | 10,035 | 10,000 |

A single name too many, and it takes thousands of names before you see it. No small test will ever find that. It was the manual that told me. **A machine finds only what can happen in the world that you built for it.** So write down what your world doesn't have. Ours has no large amounts, no events that arrive late, and no two programs at the same time.

## Step 3: ship it

Whoever uses the rules shouldn't need Python. So the finished queries go into the repository too:

```text
$ python -m embertongue build built rules/*.rule
built/admin-from-outside: .sql .kql .mongo.json
built/data-goes-out: .sql .kql .mongo.json
built/many-names: .sql .kql .mongo.json
built/many-passwords: .sql .kql .mongo.json
built/odd-download: .sql .kql .mongo.json
```

Why put something in Git that can be made at any time? Because then you see in a pull request what a small change in `sql.py` does to **every** rule. `check.sh` makes them again and compares:

```bash
#!/usr/bin/env bash
# Everything that has to be right before a release: the tests, the rules on a whole day, the files we ship, and random rules.
set -euo pipefail
cd "$(dirname "$0")"
python -m unittest
python lab/world.py > day.jsonl
python -m embertongue compare day.jsonl rules/*.rule
python -m embertongue build new rules/*.rule > /dev/null
diff -r built new && rm -r new
python -m embertongue fuzz "${1:-60}"
```

GitHub does the same with every push, with all three databases as services (`.github/workflows/ci.yml` below).

> [!NOTE]
> I ran `check.sh` here with all three databases, and it passed. The file for GitHub Actions follows GitHub's manual, but it hasn't run on GitHub yet. If something's wrong in it, the likely place is the start of the KQL engine, which takes the longest.

## Step 4: how fast is it?

One million events in a month, and `many-names` over all of it and over one hour:

```text
$ python -m lab.big
1,000,000 events in 30 days          the whole month     one hour of it
sql                                       625 ms, 1 found            4 ms, 1 found
kql                                       637 ms, 1 found           57 ms, 1 found
mongo                                   4,247 ms, 1 found           17 ms, 1 found
```

All three find the same one attack. An index on the time makes the difference between the columns, in PostgreSQL and in MongoDB. The KQL engine has that built in for every table.

> [!WARNING]
> Don't read this as "which database is the best". It's one computer with four cores, one rule, and a translation whose first aim is to be right. In real use, KQL runs spread over many machines. What the numbers do tell you: **being exact costs you milliseconds, and not minutes.**

What did the exact text comparison cost, the one with `translate` instead of `=~`? You can measure that yourself now. Change it, and the machine will tell you what you lose.

## Practice

**1.** Your colleague has fixed a bug, and the machine is quiet for a minute. Is that enough?

:::answer
Look at the table: `tolower()` was found only after 1,040 rules. A minute covers a few thousand. That's fine for every push. For a release, let it run overnight, with a new seed. And put the small case that the machine found into the ordinary tests, so that it's checked every time and not by chance.
:::

**2.** You suspect that most of the random rules find nothing at all, and so test very little. How do you find out?

:::hint
Count, don't guess. Where would you put the counter?
:::

:::solution
Let the dice run without a database, and count:

```python
from embertongue.fuzz import Dice
from embertongue.meaning import results

none = some = 0
for seed in range(200):
    dice = Dice(seed)
    events = dice.events()
    for _ in range(25):
        found = results(dice.rule(), events, dice.span(events))
        none, some = none + (not found), some + bool(found)
print(none, some)
```

About two thirds of the rules find nothing here. That's a lot, and still useful, because "nothing" can be wrong too. If it were 95%, the dice would need more loading.
:::

**3.** Add a fourth language, such as SQLite. What do you need?

:::answer
A file like `sql.py` with `condition` and `query`, a class in `engines.py` with `fill` and `run`, and three lines in the tests. You'll meet a new set of answers: SQLite's `lower()` knows only A to Z, there's no type for addresses, and it has no type for times either. The machine will show you the rest, probably within the first ten rules.
:::

## The files

The folder `built/` isn't printed here. You make it with `python -m embertongue build built rules/*.rule`.

:::solution embertongue/__main__.py
```python
"""python -m embertongue check RULE... | sql RULE | kql RULE | mongo RULE
python -m embertongue find RULE EVENTS.jsonl | compare EVENTS.jsonl RULE...
python -m embertongue fuzz [SECONDS] [SEED] | build FOLDER RULE..."""

import json
import sys
from pathlib import Path

from . import events, fuzz, kql, mongo, sql
from .compare import difference
from .engines import wanted
from .meaning import results
from .parse import RuleError
from .rule import load


def main(command: str = "", *args: str) -> None:
    match command, args:
        case "check", [_, *_]:
            for path in args:
                rule = load(path)
                print(f"ok  {rule.name}: {rule.title}")
        case "find", [path, data]:
            stored, rule = {event["id"]: event for event in events.load(data)}, load(path)
            found = results(rule, list(stored.values()))
            for row in found[:10]:
                if rule.when:
                    print(f"{' '.join(map(str, row[:-2]))}  from {row[-1]:%H:%M:%S}, {row[-2]} times")
                    continue
                event = stored[row[0]]
                rest = "  ".join(
                    f"{name}={value}" for name, value in event.items() if name not in ("id", "at") and value is not None
                )
                print(f"{row[0]:>5}  {event['at']:%H:%M:%S}  {rest}")
            print(f"{len(found)} {'groups' if rule.when else 'events'}")
        case "sql", [path]:
            print(sql.query(load(path)))
        case "kql", [path]:
            print(kql.query(load(path)))
        case "mongo", [path]:
            print(json.dumps(mongo.query(load(path)), indent=2, ensure_ascii=False))
        case "compare", [data, _, *_]:
            stored, bad, engines = events.load(data), 0, [make() for make in wanted()]
            for engine in engines:
                engine.fill(stored)
            for path in args[1:]:
                rule = load(path)
                troubles = [trouble for engine in engines if (trouble := difference(engine, rule, stored))]
                print(
                    "\n".join(troubles)
                    or f"{rule.name}: {', '.join(e.name for e in engines)} and the judge agree on {len(results(rule, stored))}"
                )
                bad |= bool(troubles)
            sys.exit(bad)
        case "fuzz", [*numbers] if len(numbers) <= 2:
            sys.exit(fuzz.run([make() for make in wanted()], *map(int, numbers or ["30"])) >= 0)
        case "build", [folder, _, *_]:
            out = Path(folder)
            out.mkdir(parents=True, exist_ok=True)
            for path in args[1:]:
                rule = load(path)
                (out / f"{rule.name}.sql").write_text(sql.query(rule) + "\n", encoding="utf-8")
                (out / f"{rule.name}.kql").write_text(kql.query(rule) + "\n", encoding="utf-8")
                (out / f"{rule.name}.mongo.json").write_text(
                    json.dumps(mongo.query(rule), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
                )
                print(f"{out}/{rule.name}: .sql .kql .mongo.json")
        case _:
            sys.exit(__doc__)


try:
    main(*sys.argv[1:])
except (RuleError, ValueError, OSError) as err:
    sys.exit(f"embertongue: {err}")
```
:::

:::solution embertongue/fuzz.py
```python
"""Random rules and random events, until two of them disagree. Then make the case as small as it gets."""

import random
import time
from collections.abc import Iterator
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from .compare import difference
from .events import FIELDS, clean
from .nasty import NUMBERS, TEXTS
from .rule import Rule, Span
from .tree import And, Call, Compare, Field, Missing, Node, Not, OneOf, Or, Within

START = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)
NETS = ["10.0.0.0/8", "10.0.0.1/32", "0.0.0.0/0", "128.0.0.0/1"]


class Dice(random.Random):
    """Everything follows from one number, so every case can be repeated."""

    def text(self) -> str:
        """Mostly short and similar, so that events and rules have something to do with each other."""
        return (
            self.choice(TEXTS[1:])
            if self.random() < 0.4
            else "".join(self.choice("aAb%.$ é") for _ in range(self.randint(1, 3)))
        )

    def number(self) -> int:
        return self.choice(NUMBERS[1:]) if self.random() < 0.5 else self.randint(0, 12)

    def constant(self, name: str) -> str | int:
        return self.text() if FIELDS[name] is str else self.number()

    def node(self, depth: int) -> Node:
        if depth and self.random() < 0.6:
            kind = self.choice([Not, And, Or])
            return (
                Not(self.node(depth - 1))
                if kind is Not
                else kind(tuple(self.node(depth - 1) for _ in range(self.randint(2, 3))))
            )
        name = self.choice(list(FIELDS))
        left = Field(name)
        match self.randrange(6):
            case 0:
                return Missing(left)
            case 1:
                return OneOf(left, tuple(self.constant(name) for _ in range(self.randint(1, 4))))
            case 2 if FIELDS[name] is str:
                return Within(left, self.choice(NETS))
        ops = ["==", "contains", "startswith", "endswith"] if FIELDS[name] is str else ["==", "<", "<=", ">", ">="]
        return Compare(left, self.choice(ops), self.constant(name))

    def when(self, depth: int) -> Node:
        if depth and self.random() < 0.5:
            return self.choice(
                [
                    lambda: Not(self.when(depth - 1)),
                    lambda: And((self.when(depth - 1), self.when(depth - 1))),
                    lambda: Or((self.when(depth - 1), self.when(depth - 1))),
                ]
            )()
        call = self.choice(
            [Call("count"), Call("distinct", self.choice(list(FIELDS))), Call("sum", self.choice(["port", "bytes"]))]
        )
        return Compare(
            call, self.choice(["==", "<", "<=", ">", ">="]), self.number() if call.name == "sum" else self.randint(0, 6)
        )

    def rule(self) -> Rule:
        rule = Rule("random", "", "low", self.node(3))
        if self.random() < 0.5:
            return rule
        by = tuple(self.sample(list(FIELDS), self.randint(1, 2)))
        return replace(rule, find=self.node(1), by=by, seconds=self.choice([1, 30, 300, 3600]), when=self.when(2))

    def events(self) -> list[dict]:
        """Few different values, and many times that are exactly one window apart."""
        pool = {name: [None, *(self.constant(name) for _ in range(3))] for name in FIELDS}
        steps = [0, 0.001, 1, 30, 299.999, 300, 300.001, 3600]
        times = [START]
        for _ in range(self.randint(0, 60)):
            times.append(self.choice(times[-5:]) + timedelta(seconds=self.choice(steps)))
        return [
            clean({"id": n, "at": at} | {name: self.choice(pool[name]) for name in FIELDS})
            for n, at in enumerate(times, 1)
        ]

    def span(self, events: list[dict]) -> Span | None:
        if self.random() < 0.5:
            return None
        first, last = sorted(self.choice(events)["at"] for _ in range(2))
        return Span(first, last)


def smaller(node: Node) -> Iterator[Node]:
    """Everything that's one step simpler than this."""
    match node:
        case Not(part):
            yield part
            yield from map(Not, smaller(part))
        case And(parts) | Or(parts):
            yield from parts
            for n, part in enumerate(parts):
                if len(parts) > 2:
                    yield type(node)(parts[:n] + parts[n + 1 :])
                for less in smaller(part):
                    yield type(node)((*parts[:n], less, *parts[n + 1 :]))
        case OneOf(left, values) if len(values) > 1:
            for n in range(len(values)):
                yield OneOf(left, values[:n] + values[n + 1 :])
        case Compare(left, op, str(text)) if len(text) > 1:
            yield Compare(left, op, text[1:])
            yield Compare(left, op, text[:-1])


def smaller_rules(rule: Rule) -> Iterator[Rule]:
    if rule.when:
        yield replace(rule, by=(), seconds=0, when=None)
        yield from (replace(rule, when=when) for when in smaller(rule.when))
        yield from (
            replace(rule, by=tuple(name for name in rule.by if name != gone)) for gone in rule.by if len(rule.by) > 1
        )
    yield from (replace(rule, find=find) for find in smaller(rule.find))


def shrink(engine, rule: Rule, events: list[dict], span: Span | None) -> tuple[Rule, list[dict], Span | None]:
    """Try everything that's a little simpler. As long as the trouble is still there, go on from there."""

    def trouble(rule: Rule, events: list[dict], span: Span | None) -> bool:
        engine.fill(events)
        return bool(difference(engine, rule, events, span))

    if span and trouble(rule, events, None):
        span = None
    going = True
    while going:
        going = False
        engine.fill(events)
        for less in smaller_rules(rule):
            if difference(engine, less, events, span):
                rule, going = less, True
                break
        size = max(len(events) // 2, 1)
        while size and len(events) > 1:
            for first in range(0, len(events), size):
                less = events[:first] + events[first + size :]
                if less and trouble(rule, less, span):
                    events, going = less, True
                    break
            else:
                size //= 2
        for n, event in enumerate(events):
            for name in FIELDS:
                less = [*events[:n], event | {name: None}, *events[n + 1 :]]
                if event[name] is not None and trouble(rule, less, span):
                    events, event, going = less, less[n], True
    engine.fill(events)
    return rule, events, span


def run(engines: list, seconds: float, seed: int | None = None, rules: int = 25, say=print) -> int:
    """Returns the number of rules that were tried before the first trouble, or -1 if there was none."""
    end, tried = time.monotonic() + seconds, 0
    seed = random.randrange(10**6) if seed is None else seed
    while time.monotonic() < end:
        dice = Dice(seed)
        events = dice.events()
        for engine in engines:
            engine.fill(events)
        for _ in range(rules):
            rule, span = dice.rule(), dice.span(events)
            tried += 1
            for engine in engines:
                if difference(engine, rule, events, span):
                    say(f"seed {seed}, after {tried} rules. The smallest case:")
                    rule, events, span = shrink(engine, rule, events, span)
                    say(
                        difference(engine, rule, events, span) or "It's gone. Is somebody else using the same database?"
                    )
                    if span:
                        say(f"    asked for {span.since:%H:%M:%S.%f} to {span.until:%H:%M:%S.%f}")
                    for event in events:
                        say(
                            f"    event at {event['at']:%H:%M:%S.%f} "
                            + str({k: v for k, v in event.items() if k not in ("id", "at") and v is not None})
                        )
                    return tried
        seed += 1
    say(
        f"{tried:,} random rules, and {', '.join(engine.name for engine in engines)} and the judge agree on all of them"
    )
    return -1
```
:::

:::solution tests/test_fuzz.py
```python
import unittest
from unittest import mock

from embertongue import fuzz, meaning
from embertongue.parse import parse
from embertongue.tree import Missing


class Pretender:
    """An engine without a database. It asks the judge, and can be given a mistake."""

    name = "pretender"

    def __init__(self, holds=meaning.holds) -> None:
        self.holds = holds

    def fill(self, events: list[dict]) -> None:
        self.events = events

    def run(self, rule, span=None) -> list[tuple]:
        with mock.patch.object(meaning, "holds", self.holds):
            return meaning.results(rule, self.events, span)


class Fuzz(unittest.TestCase):
    def test_no_mistake_no_trouble(self):
        self.assertEqual(fuzz.run([Pretender()], 1, seed=1, say=lambda text: None), -1)

    def test_a_mistake_is_found_and_made_small(self):
        right = meaning.holds

        def wrong(node, event):
            return False if isinstance(node, Missing) else right(node, event)

        lines: list[str] = []
        self.assertGreater(fuzz.run([Pretender(wrong)], 10, seed=1, say=lines.append), 0)
        text = "\n".join(lines)
        self.assertIn("is missing", text)
        self.assertEqual(text.count("event at"), 1)

    def test_simpler_means_simpler(self):
        steps = list(fuzz.smaller(parse('not (user == "ab" and port in (1, 2))')))
        self.assertIn(parse('user == "ab" and port in (1, 2)'), steps)
        self.assertIn(parse('not (user == "b" and port in (1, 2))'), steps)
        self.assertIn(parse('not (user == "ab" and port in (1))'), steps)

    def test_the_same_seed_gives_the_same_case(self):
        one, two = fuzz.Dice(5), fuzz.Dice(5)
        self.assertEqual((one.events(), one.rule()), (two.events(), two.rule()))
```
:::

:::solution lab/big.py
```python
"""A month of events in all three databases, and one rule. How long does each one take? python -m lab.big [MILLIONS]"""

import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from embertongue.engines import ENGINES
from embertongue.events import clean, load
from embertongue.rule import Span
from embertongue.rule import load as load_rule

START, DAYS = datetime(2026, 12, 14, tzinfo=timezone.utc), 30


def month(total: int) -> list[dict]:
    """The day from lab/world.py, and around it many ordinary events."""
    dice, day = random.Random(1), load("day.jsonl")
    result = list(day)
    for number in range(len(day) + 1, total + 1):
        result.append(
            clean(
                {
                    "id": number,
                    "at": START + timedelta(milliseconds=dice.randrange(DAYS * 86_400_000)),
                    "kind": dice.choice(["login_ok", "login_ok", "login_failed", "network"]),
                    "user": f"user{dice.randrange(3000)}",
                    "source": f"10.20.{dice.randrange(30)}.{dice.randrange(256)}",
                    "bytes": dice.randrange(100_000),
                }
            )
        )
    return result


if __name__ == "__main__":
    events = month(int(float(sys.argv[1] if len(sys.argv) > 1 else 1) * 1_000_000))
    rule = load_rule(Path("rules/many-names.rule"))
    hour = Span(START + timedelta(hours=3), START + timedelta(hours=4))
    print(f"{len(events):,} events in {DAYS} days          the whole month     one hour of it")
    for name, make in ENGINES.items():
        engine = make()
        engine.fill(events)
        if name == "sql":
            engine.conn.execute("CREATE INDEX ON events (at); ANALYZE events")
        elif name == "mongo":
            engine.table.create_index("at")
        times = []
        for span in None, hour:
            start = time.perf_counter()
            rows = engine.run(rule, span)
            times.append(f"{(time.perf_counter() - start) * 1000:>12,.0f} ms, {len(rows)} found")
        print(f"{name:32}", *times)
```
:::

:::solution lab/mistakes.py
```python
"""Translations that look right. How long does it take the machine to find out? python -m lab.mistakes sql|kql|mongo"""

import re
import sys
from unittest import mock

from embertongue import fuzz, kql, mongo, sql
from embertongue.engines import ENGINES
from embertongue.events import FIELDS
from embertongue.meaning import small
from embertongue.rule import Span
from embertongue.tree import Compare, Field, Within


def other(module, op: str, new):
    """`condition` as it is, except for one operator."""
    old = module.condition
    return lambda node: (
        new(module, node.left, node.right)
        if isinstance(node, Compare) and node.op == op and isinstance(node.left, Field)
        else old(node)
    )


def range_function(node, old=kql.condition):
    if isinstance(node, Within):
        return f"ipv4_is_in_range({kql.column(node.left.name)}, '{node.net}')"
    return old(node)


MISTAKES = {
    "sql": [
        (
            "no coalesce",
            sql,
            "condition",
            lambda node, old=sql.condition: old(node).replace("coalesce(", "(").replace(", false)", ")"),
        ),
        (
            "lower() without COLLATE",
            sql,
            "field",
            lambda f: f'lower("{f.name}")' if FIELDS[f.name] is str else f'"{f.name}"',
        ),
        (
            "LIKE '%...%'",
            sql,
            "condition",
            other(sql, "contains", lambda m, f, v: f"coalesce({m.field(f)} LIKE '%' || {m.value(v)} || '%', false)"),
        ),
        ("quotes not doubled", sql, "value", lambda v: str(v) if isinstance(v, int) else f"'{small(v)}'"),
        ("cast without a look", sql, "within", lambda f, net: f"coalesce(\"{f.name}\"::inet <<= '{net}', false)"),
    ],
    "kql": [
        ("numbers without isnotnull", kql, "there", lambda left, text: text),
        (
            "=~ for ==",
            kql,
            "condition",
            other(
                kql,
                "==",
                lambda m, f, v: m.there(f, f"{m.column(f.name)} {'=~' if isinstance(v, str) else '=='} {m.value(v)}"),
            ),
        ),
        (
            "tolower()",
            kql,
            "field",
            lambda f: f"tolower({kql.column(f.name)})" if FIELDS[f.name] is str else kql.column(f.name),
        ),
        (
            "has for contains",
            kql,
            "condition",
            other(kql, "contains", lambda m, f, v: f"{m.column(f.name)} has {m.value(v)}"),
        ),
        ("ipv4_is_in_range", kql, "condition", range_function),
    ],
    "mongo": [
        ("no $ifNull", mongo, "raw", lambda f: f"${mongo.PATHS[f.name]}"),
        (
            "$lt without a look at null",
            mongo,
            "condition",
            other(mongo, "<", lambda m, f, v: {"$lt": [m.field(f), m.value(v)]}),
        ),
        ("no $literal", mongo, "value", small),
        (
            "$regexMatch with the text as it is",
            mongo,
            "condition",
            other(mongo, "contains", lambda m, f, v: {"$regexMatch": {"input": m.raw(f), "regex": v, "options": "i"}}),
        ),
        (
            "endswith: found at length minus length",
            mongo,
            "condition",
            other(
                mongo,
                "endswith",
                lambda m, f, v: {
                    "$eq": [
                        {"$indexOfCP": [m.field(f), m.value(v)]},
                        {"$subtract": [{"$strLenCP": m.field(f)}, len(v)]},
                    ]
                },
            ),
        ),
    ],
}


MISTAKES["sql"] += [
    (
        "sum() of nothing",
        sql,
        "counted",
        lambda call, old=sql.counted: old(call).replace("coalesce(sum", "(sum").replace(", 0)", ")"),
    ),
    ("no look back before the span", Span, "first", lambda span, rule: span.since),
]
MISTAKES["kql"] += [
    ("join without a kind", kql, "query", lambda *args, old=kql.query: old(*args).replace("join kind=inner", "join")),
    (
        "a missing user counts as a name",
        kql,
        "counted",
        lambda call, old=kql.counted: old(call).replace("isnotempty(", "true or isnotempty("),
    ),
    (
        "join on the same slot only",
        kql,
        "query",
        lambda *args, old=kql.query: re.sub(r"pack_array\((bin.*?\)), .*?\)\)? to", r"pack_array(\1) to", old(*args)),
    ),
    (
        "dcount() for count_distinct()",
        kql,
        "counted",
        lambda call, old=kql.counted: old(call).replace("count_distinctif", "dcountif"),
    ),
]
MISTAKES["mongo"] += [
    (
        "a missing user counts as a name",
        mongo,
        "told",
        lambda call: {"$size": f"${mongo.number(call)}"} if call.name == "distinct" else f"${mongo.number(call)}",
    ),
]

if __name__ == "__main__":
    name = sys.argv[1]
    engine = ENGINES[name]()
    for title, module, function, wrong in MISTAKES[name]:
        lines: list[str] = []
        with mock.patch.object(module, function, wrong):
            tried = fuzz.run([engine], 60, seed=1, say=lines.append)
        print(f"== {title}: " + (f"found after {tried} rules" if tried >= 0 else "not found in a minute"))
        print("\n".join(line for line in "\n".join(lines[1:]).split("\n") if line))
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# Everything that has to be right before a release: the tests, the rules on a whole day, the files we ship, and random rules.
set -euo pipefail
cd "$(dirname "$0")"
python -m unittest
python lab/world.py > day.jsonl
python -m embertongue compare day.jsonl rules/*.rule
python -m embertongue build new rules/*.rule > /dev/null
diff -r built new && rm -r new
python -m embertongue fuzz "${1:-60}"
```
:::

:::solution .github/workflows/ci.yml
```yaml
name: check
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    services:
      postgres:
        image: postgres:19
        env: { POSTGRES_PASSWORD: dev }
        ports: ["5539:5432"]
        options: --health-cmd "pg_isready -U postgres" --health-interval 2s --health-retries 30
      kql:
        image: mcr.microsoft.com/azuredataexplorer/kustainer-linux:latest
        env: { ACCEPT_EULA: "Y" }
        ports: ["8089:8080"]
        options: --memory 4g
      mongo:
        image: mongo:8
        ports: ["27019:27017"]
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - run: pip install -r requirements.txt
      - name: Wait for the KQL engine
        run: |
          for _ in $(seq 60); do
            curl -sf -H 'Content-Type: application/json' -d '{"db":"NetDefaultDB","csl":"print 1"}' http://127.0.0.1:8089/v1/rest/query > /dev/null && exit 0
            sleep 2
          done
          exit 1
      - run: bash check.sh 120
```
:::

## Self-check

> [!CHECK]
> - Why do you not need to know the right answer for differential testing?
> - Why are loaded dice better than fair ones?
> - Which two planted mistakes did the machine not find, and why not?
> - Why are the translated files in Git, although they can be made at any time?

## Checkpoint

You've built a language, a judge, three translators, and a machine that keeps watch over them. This is how compilers and databases are tested too.

And you know something now that many people learn only from an outage: **the same question isn't the same question in every database.** In level 4, there's one question again, but the servers that answer it fail, one after the other.
