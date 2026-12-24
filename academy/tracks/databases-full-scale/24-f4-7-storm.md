---
title: "F4.7: The storm"
group: "Level 4: Expert (kilnvault)"
summary: Send accidents by the dozen through nine servers while people work, let a program check every promise, plant six mistakes on purpose, and write down honestly what has been proved and what hasn't.
decks: [sql, nosql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, nosql, mongodb, python, testing, blue-team]
---
## What you'll build

Five minutes of bad weather. Servers die, freeze and lose their network while eight people go on writing and reading:

```text
$ python -m lab.storm 300 2
   2.0  kill a for 1 s
   4.0  pause c for 9 s
  11.1  warden: a is the new primary: a has (1, 101615688), b has (1, 101615688)
  14.0  kill b for 9 s
  28.0  pause a for 9 s
  37.5  cut eu1 for 9 s
  51.5  pause eu3 for 4 s
  56.5  kill eu3 for 4 s
  61.5  cut c for 4 s
   ...
 276.5  kill c for 4 s
 281.0  pause a for 4 s
 285.5  cut a for 4 s
 290.0  kill a for 9 s
 292.4  warden: a is the new primary: a has (3, 171389488), b has (3, 171389488), c has (3, 171389488)
all promises kept
46,221 answers, 0 unknown, longest wait 9.3 s, 36 accidents, now on timeline 4
and from the shelf: 20261224-155244: 32,331 entries, the last one from 15:57:45, all seals fit. It took 2 s
```

Your own storm has the same plan, but other numbers. In the end, only one line counts: `all promises kept`.

## What you'll learn

- Accidents from a seed, so that a storm can be repeated
- Mistakes planted on purpose, to test the test
- Promises in writing, and what isn't promised
- What a storm proves, and what it doesn't

## Step 1: the plan comes from the dice

In F4.3 to F4.6, you decided which server fails, and when. So you've tested what you thought of. The real accidents are the others.

```python
def plan(seconds: float, seed: int) -> list[tuple[float, str, str, float]]:
    """When, what, to whom, and for how long. The same seed gives the same storm."""
    dice, when, result = random.Random(seed), 2.0, []
    while when < seconds - 5:
        name = dice.choice([*SERVERS] * 2 + [*BOXES])  # each one with PostgreSQL gets it twice as often
        long = dice.choice([1, 4, 9])
        result.append((when, dice.choice([*ACCIDENTS]), name, long))
        when += long + dice.choice([0.5, 1, 5])
    return result
```

There are three accidents, and each has its own character:

| Accident | What the others see | What makes it nasty |
|---|---|---|
| `kill` | the line is dead | the server comes back and thinks nothing has happened |
| `cut` | silence | the server itself is alive, and so are the programs that still talk to it |
| `pause` | silence | it wakes up, and in its own mind not a second has gone by |

The dice have a **seed**. Seed 2 gives the same accidents at the same times today and next year. If a storm breaks something, you can call it up again.

> [!NOTE]
> Only the *plan* is the same again. Eleven servers and eight people never do exactly the same thing twice. A rare mistake may need a few tries with the same seed.

Only one accident happens at a time, because that's what we've promised: **any one** of the three servers. Two at once would be allowed to stop everything. But even then, nothing confirmed may be lost.

## Step 2: everything runs at once

```python
def storm(seconds: float, seed: int, say=print, read=surely_last) -> tuple[list[str], str]:
    """Returns the broken promises, and a line about what happened."""
    vault, everybody, start = fresh(), SERVERS | BOXES, time.monotonic()
    warden = Warden(lambda text: say(f"{time.monotonic() - start:6.1f}  warden: {text}"))
    watching = threading.Thread(target=warden.watch)
    watching.start()

    def accidents() -> None:
        for when, what, name, long in plan(seconds, seed):
            time.sleep(max(0, when - (time.monotonic() - start)))
            say(f"{time.monotonic() - start:6.1f}  {what} {name} for {long} s")
            for act, pause in (what, long), (ACCIDENTS[what], 0):
                with suppress(RuntimeError):  # the warden may have been faster
                    getattr(everybody[name], act)()
                time.sleep(pause)

    with closing(vault), closing(Evidence()) as store:
        history = work(vault, seconds, during=accidents, read=read, files=store).lines
        try:
            servers.wait_for(servers.healthy, 90)
            servers.wait_for(lambda: all(map(evidence.leader, evidence.REGIONS)))
        finally:
            warden.stop.set()
            watching.join()
        with psycopg.connect(ADMIN) as conn:
            bad = chains(conn) + promises(conn, history) + files(conn, store)
            timelines = servers.primary().timeline()
    told = Counter(line["result"] for line in history)
    longest = max(line["to"] - line["from"] for line in history)
    return bad, (
        f"{told['ok']:,} answers, {told['unknown']} unknown, longest wait {longest:.1f} s, "
        f"{len(plan(seconds, seed))} accidents, now on timeline {timelines}"
```

There are three parts, and they know nothing of each other:

- **People** write, read and hand in files. They note what they were told, and when.
- **The dice** break one server after the other.
- **The warden** from F4.4 repairs. Nobody tells it what has been broken.

After the storm, everybody has to get well again. Only then does the checker go through all of it: every chain, every confirmation, every answer and every file. It asks the primary, and doesn't care how the data got there. At the very end, the backup is restored as well.

## Break it: six planted mistakes

"All promises kept" sounds good. But a checker that never finds anything would say the same. So you take away one precaution at a time, and look whether the storm notices:

```python
MISTAKES = [
    ("one server is enough", one_server, surely_last),
    ("a new key for each attempt", lambda: mock.patch.object(cases, "add_entry", new_key), surely_last),
    ("the first copy becomes primary", lambda: mock.patch.object(Server, "position", alphabet), surely_last),
    (
        "a rewind is never needed",
        lambda: mock.patch.object(Server, "rejoin", lambda server, _: server.start()),
        surely_last,
    ),
    ("reading without a confirmation", nullcontext, last),
    ("w: 1 for the files", lambda: mock.patch.object(Evidence.__init__, "__defaults__", ONE), surely_last),
]
```

Each mistake gets up to four storms of 45 seconds:

```text
$ python -m lab.mistakes
one server is enough            storm 2: lost: 'person 6, entry 474 (20be0d5d ... (101 in all)
a new key for each attempt      storm 2: lost: 'person 7, entry 437 (74b792f0 ... (10 in all)
the first copy becomes primary  storm 2: the servers don't get well again ... (1 in all)
a rewind is never needed        storm 2: the servers don't get well again ... (1 in all)
reading without a confirmation  not noticed in 4 storms
w: 1 for the files              not noticed in 4 storms
```

Four of six are found, and each of them only in the second storm. So one storm isn't enough. With the third and the fourth mistake, the servers never find their way back together.

The last two are the interesting ones. **The storm doesn't notice them**, although both are real mistakes. You've seen each of them do harm: thousands of old answers in F4.4, and thousands of files gone in F4.6. Why not here?

- **Reading without a confirmation** is only dangerous while an old primary goes on running. Here, the warden can always switch it off. In F4.4, we took that switch away.
- **`w: 1`** loses the most when somebody goes on talking to a primary that's cut off. In the storm everybody goes through the router, and the router can't reach it either. In F4.6, we wrote to it directly.

So the storm doesn't replace the labs and the tests from the other lessons. Each of them can do something that the dice don't come up with. And now you know that because you've *tried* it. "All promises kept" from a checker that nobody has tested is worth nothing.

> [!NOTE]
> My storm found a real mistake too, and nobody had planted it: the one with the timelines in F4.4. It turned up while I was testing these six.

## Step 3: the promises, in writing

The most important file of the project has no code in it:

```markdown
# What kilnvault promises

Each line is checked by a program: `python -m lab.storm`, `python -m kilnvault check` and the tests.

1. **A customer sees their own data and nobody else's.**
2. **What's confirmed is there.** Any one of the three servers with PostgreSQL may be lost, and any one in each region of MongoDB.
3. **An entry is there once**, however often it was sent.
4. **Entries are never changed.** They're numbered without gaps, and each one is sealed together with the one before.
5. **Every file that an entry speaks of is there**, and it's the one that was handed in.
6. **No old answers.** Whoever reads sees everything that was confirmed before they asked.
7. **What's deleted by mistake comes back**, as long as the shelf is there.

## What it doesn't promise

- **That it always answers.** With only one server of three, it says no. A wrong answer would be worse.
- **That "unknown" means no.** Whoever gets no answer asks again with the same key.
- **Anything when the shelf and two servers burn together.** Keep a copy of the shelf in another building.
- **Anything against a person who can log in as `postgres` on all machines.** They can write a new chain with new seals. Send the last seal of each case to the customer every day, and it shows.
- **That files can be handed in without `map` and `router`.** There's only one of each here, and the storm leaves them alone. In real life, `map` is a replica set of three, and there are several routers.
- **That the warden lives.** If it's gone, nothing gets lost, but nobody repairs either.
```

The second half is as important as the first. Everybody who uses a system assumes something about it. If the limit is written down, somebody can decide in peace whether it's good enough. If not, they find out at night.

> [!TIP]
> Look for a sentence like this in the documentation of every database you use: "What happens to a confirmed write when a server fails?" If you can't find one, build the storm for it. You have all the parts now.

## Step 4: a storm for every push

```bash
#!/usr/bin/env bash
# Everything that has to be right before a release: the tests, and a storm of accidents.
# Another seed each week finds more than the same one every day: bash check.sh 60 "$(date +%V)"
set -euo pipefail
cd "$(dirname "$0")"
docker compose up -d --quiet-pull
python -m unittest
python -m lab.storm "${1:-60}" "${2:-1}"
```

```yaml
name: check
on:
  push:
  pull_request:
  schedule:
    - cron: "0 3 * * 1" # every Monday, with a new seed
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - run: pip install -r requirements.txt
      - run: bash check.sh 60 "$GITHUB_RUN_NUMBER"
```

The tests always run with the same seeds, so a red test means that *you* have changed something. The storm gets a new seed on each run, because it's meant to look for what nobody knows yet. If one fails, write down its seed.

> [!NOTE]
> `check.sh` ran on Linux with Docker for this lesson. The workflow file hasn't run on GitHub yet. If a runner there is too small for eleven servers, start with `python -m unittest tests.test_servers tests.test_warden`.

## What this storm doesn't show

- **A disk that lies.** Some say "stored" and only have it in memory. Then even a quorum doesn't help if both lose power.
- **A network that's only half broken**, where a reaches b, but b doesn't reach a. Or one that's slow and loses every tenth packet.
- **Clocks that disagree.** All containers have the clock of your computer.
- **Three separate buildings.** Here everything runs on one machine, and the waiting times are much too good.
- **The map and the router** of MongoDB. There's only one of each, and the dice leave them alone.
- **A gap that I know of.** If a new primary dies in the few milliseconds before its timeline is on the shelf, the next one takes the same number. Nothing confirmed gets lost, but if the first one comes back, the warden can't tell the two apart. The dice haven't hit that yet.
- **Everything the checker doesn't ask.** It finds broken promises only if they're in its list.

A storm can show that there *is* a mistake. It can never show that there's none. But each one that passes makes it less likely, and that's more than most systems have.

> [!TIP]
> If you want to go on, read about **Jepsen**. It tests real databases in the same way, with accidents and a checker of the history, and has found broken promises in many well-known ones.

## Practice

**1.** Your storm fails with seed 17, but only every third time. What do you do?

:::answer
Keep the seed, and make the storm smaller: fewer people, only the accidents around the moment of the mistake, and that ten times in a row. If it still fails, take away the next accident. In the end there are often only two or three left, and then you can think about them. Whatever you do, don't start the test again until it's green. One in three is a real mistake that will happen at a customer's too.
:::

**2.** Two servers with PostgreSQL fail at once. What should happen? Try it: `python -c "from kilnvault.servers import SERVERS; SERVERS['b'].kill(); SERVERS['c'].kill()"`

:::hint
Which promise still holds, and which one was never made?
:::

:::answer
Nothing gets confirmed any more. If `a` was the primary, it goes on running and can still read, but nobody signs its entries. `look`, which only gives confirmed answers, gives none either. The warden can't choose a new primary, since it needs two promises. That's right: the one that's left can't know whether the others are dead or have gone on without it. When one of them comes back, everything goes on. `SERVERS['b'].start()` and the same for c gets them back.
:::

**3.** Write down one promise for a system that you use every day, such as your backup or your notes. How would you test it?

:::answer
For example: "What I saved yesterday is there today, even if my laptop is stolen tonight." The test is to take another device and get back one certain file from yesterday, without touching the laptop. Most people have never tried it. A promise that nobody checks is a hope.
:::

## The files

:::solution PROMISES.md
```markdown
# What kilnvault promises

Each line is checked by a program: `python -m lab.storm`, `python -m kilnvault check` and the tests.

1. **A customer sees their own data and nobody else's.**
2. **What's confirmed is there.** Any one of the three servers with PostgreSQL may be lost, and any one in each region of MongoDB.
3. **An entry is there once**, however often it was sent.
4. **Entries are never changed.** They're numbered without gaps, and each one is sealed together with the one before.
5. **Every file that an entry speaks of is there**, and it's the one that was handed in.
6. **No old answers.** Whoever reads sees everything that was confirmed before they asked.
7. **What's deleted by mistake comes back**, as long as the shelf is there.

## What it doesn't promise

- **That it always answers.** With only one server of three, it says no. A wrong answer would be worse.
- **That "unknown" means no.** Whoever gets no answer asks again with the same key.
- **Anything when the shelf and two servers burn together.** Keep a copy of the shelf in another building.
- **Anything against a person who can log in as `postgres` on all machines.** They can write a new chain with new seals. Send the last seal of each case to the customer every day, and it shows.
- **That files can be handed in without `map` and `router`.** There's only one of each here, and the storm leaves them alone. In real life, `map` is a replica set of three, and there are several routers.
- **That the warden lives.** If it's gone, nothing gets lost, but nobody repairs either.
```
:::

:::solution tests/test_storm.py
```python
import unittest

from lab.storm import ACCIDENTS, plan


class Storm(unittest.TestCase):
    """The plan only. The storm itself is `python -m lab.storm`, and check.sh runs both."""

    def test_the_same_seed_gives_the_same_storm(self):
        self.assertEqual(plan(300, 7), plan(300, 7))
        self.assertNotEqual(plan(300, 7), plan(300, 8))

    def test_one_accident_ends_before_the_next_begins(self):
        accidents = plan(3600, 1)
        for (when, _, _, long), (after, _, _, _) in zip(accidents, accidents[1:]):
            self.assertLess(when + long, after)

    def test_an_hour_has_every_accident_on_all_nine_servers(self):
        self.assertEqual(len({(what, name) for _, what, name, _ in plan(3600, 1)}), len(ACCIDENTS) * 9)


if __name__ == "__main__":
    unittest.main()
```
:::

:::solution lab/mistakes.py
```python
"""Take away one precaution at a time. Does the storm notice? python -m lab.mistakes"""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from unittest import mock

from pymongo.write_concern import WriteConcern

from kilnvault import cases, evidence, servers
from kilnvault.evidence import Evidence
from kilnvault.servers import Server
from kilnvault.work import last, surely_last

from . import storm

add_entry = cases.add_entry
tried: set[uuid.UUID] = set()
ONE = (evidence.ROUTER, WriteConcern(w=1))


@contextmanager
def one_server() -> Iterator[None]:
    servers.everywhere("synchronous_standby_names", "")
    yield


def new_key(conn, case_no, person, what, key, *more):
    """The first attempt has the right key, and each one after it a new one."""
    if key in tried:
        key = uuid.uuid4()
    tried.add(key)
    return add_entry(conn, case_no, person, what, key, *more)


def alphabet(server: Server) -> tuple[int, int]:
    return 1, -ord(server.name)


# What, a function that makes the mistake for as long as a `with` lasts, and how people read
MISTAKES = [
    ("one server is enough", one_server, surely_last),
    ("a new key for each attempt", lambda: mock.patch.object(cases, "add_entry", new_key), surely_last),
    ("the first copy becomes primary", lambda: mock.patch.object(Server, "position", alphabet), surely_last),
    (
        "a rewind is never needed",
        lambda: mock.patch.object(Server, "rejoin", lambda server, _: server.start()),
        surely_last,
    ),
    ("reading without a confirmation", nullcontext, last),
    ("w: 1 for the files", lambda: mock.patch.object(Evidence.__init__, "__defaults__", ONE), surely_last),
]

if __name__ == "__main__":
    for name, mistake, read in MISTAKES:
        found = "not noticed in 4 storms"
        for seed in range(1, 5):
            servers.new()
            evidence.new()
            try:
                with mistake():
                    bad, _ = storm.storm(45, seed, lambda text: None, read)
            except TimeoutError:
                bad = ["the servers don't get well again"]
            if bad:
                found = f"storm {seed}: {bad[0][:36]} ... ({len(bad)} in all)"
                break
        print(f"{name:32}{found}", flush=True)
```
:::

:::solution lab/storm.py
```python
"""Accidents from a seed, on nine servers, while people work. Then every promise is checked. python -m lab.storm [SECONDS] [SEED]"""

import random
import sys
import threading
import time
from collections import Counter
from contextlib import closing, suppress

import psycopg

from kilnvault import backup, evidence, servers
from kilnvault.check import chains, files, promises
from kilnvault.db import ADMIN
from kilnvault.evidence import BOXES, Evidence
from kilnvault.servers import SERVERS
from kilnvault.warden import Warden
from kilnvault.work import surely_last, work

from .start import fresh

ACCIDENTS = {"kill": "start", "cut": "join", "pause": "go_on"}


def plan(seconds: float, seed: int) -> list[tuple[float, str, str, float]]:
    """When, what, to whom, and for how long. The same seed gives the same storm."""
    dice, when, result = random.Random(seed), 2.0, []
    while when < seconds - 5:
        name = dice.choice([*SERVERS] * 2 + [*BOXES])  # each one with PostgreSQL gets it twice as often
        long = dice.choice([1, 4, 9])
        result.append((when, dice.choice([*ACCIDENTS]), name, long))
        when += long + dice.choice([0.5, 1, 5])
    return result


def storm(seconds: float, seed: int, say=print, read=surely_last) -> tuple[list[str], str]:
    """Returns the broken promises, and a line about what happened."""
    vault, everybody, start = fresh(), SERVERS | BOXES, time.monotonic()
    warden = Warden(lambda text: say(f"{time.monotonic() - start:6.1f}  warden: {text}"))
    watching = threading.Thread(target=warden.watch)
    watching.start()

    def accidents() -> None:
        for when, what, name, long in plan(seconds, seed):
            time.sleep(max(0, when - (time.monotonic() - start)))
            say(f"{time.monotonic() - start:6.1f}  {what} {name} for {long} s")
            for act, pause in (what, long), (ACCIDENTS[what], 0):
                with suppress(RuntimeError):  # the warden may have been faster
                    getattr(everybody[name], act)()
                time.sleep(pause)

    with closing(vault), closing(Evidence()) as store:
        history = work(vault, seconds, during=accidents, read=read, files=store).lines
        try:
            servers.wait_for(servers.healthy, 90)
            servers.wait_for(lambda: all(map(evidence.leader, evidence.REGIONS)))
        finally:
            warden.stop.set()
            watching.join()
        with psycopg.connect(ADMIN) as conn:
            bad = chains(conn) + promises(conn, history) + files(conn, store)
            timelines = servers.primary().timeline()
    told = Counter(line["result"] for line in history)
    longest = max(line["to"] - line["from"] for line in history)
    return bad, (
        f"{told['ok']:,} answers, {told['unknown']} unknown, longest wait {longest:.1f} s, "
        f"{len(plan(seconds, seed))} accidents, now on timeline {timelines}"
    )


if __name__ == "__main__":
    seconds, seed = (int(arg) for arg in (sys.argv[1:] + ["60", "1"][len(sys.argv) - 1 :]))
    servers.new()
    evidence.new()
    backup.backup()
    bad, line = storm(seconds, seed)
    print("\n".join(bad[:10]) or "all promises kept")
    print(line)
    if not bad:
        print("and from the shelf:", backup.drill())
    sys.exit(bool(bad))
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# Everything that has to be right before a release: the tests, and a storm of accidents.
# Another seed each week finds more than the same one every day: bash check.sh 60 "$(date +%V)"
set -euo pipefail
cd "$(dirname "$0")"
docker compose up -d --quiet-pull
python -m unittest
python -m lab.storm "${1:-60}" "${2:-1}"
```
:::

:::solution .github/workflows/ci.yml
```yaml
name: check
on:
  push:
  pull_request:
  schedule:
    - cron: "0 3 * * 1" # every Monday, with a new seed
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - run: pip install -r requirements.txt
      - run: bash check.sh 60 "$GITHUB_RUN_NUMBER"
```
:::

## Self-check

> [!CHECK]
> - Why does the storm have a seed, and why isn't it exactly the same each time anyway?
> - Why do you plant mistakes in your own program?
> - Which planted mistakes were hard to find, and what does that say about the checker?
> - What does kilnvault do when only one of three servers is left, and why is that right?

## Checkpoint

You've built four projects. **cinderstock** knows what's there, **smokebell** loses no alarm, **embertongue** means the same everywhere, and **kilnvault** keeps its word while servers fail.

What they have in common isn't a database. It's a way of working: **write down what you promise, break it on purpose, and let a program check it.** That's worth more than any single setting, and it works for the next database too, the one that doesn't exist yet.
