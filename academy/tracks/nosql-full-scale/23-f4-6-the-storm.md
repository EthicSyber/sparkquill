---
title: "F4.6: The storm"
group: "Level 4: Expert (pyregrid)"
summary: Write down what pyregrid promises, let six versions of it run through one storm on six servers, and let a judge find out which five of them have a mistake.
decks: [nosql]
labs: [linux-processes]
tags: [nosql, cassandra, python]
---
## What you'll build

Two regions, six servers, and 36 seconds in which nearly everything goes wrong. At the same time, six versions of pyregrid are at work. One is right. In each of the others somebody has made a mistake that looks harmless. The judge doesn't know the programs. It only knows the promises:

```text
$ python -m lab.storm
    2 s  north1 can't reach the others
   10 s  north1 is back, and the line between the regions breaks
   15 s  north1 dies
   16 s  south3 freezes
   24 s  south3 dies
   26 s  the line is back, and the servers start again

The right one took 899 sightings and heard yes to 4 decisions.
Missing in one of the regions: 29. After repairing: 0.

  right     kept every promise
  careless  1: 30 sightings are missing
  alone     3: 18 numbers were given to two people; 3: 18 decisions aren't in the history
  counter   4: 6 of 10 totals are wrong
  no plan   5: 26 forgotten sightings are still there
  strict    2: nobody answered for 34 s
```

## What you'll learn

- To write promises that a program can check
- To test many versions in **one** storm
- What hints can't do, in numbers
- What each planted mistake looks like from the outside

## Step 1: the promises

```markdown
# What pyregrid promises

As long as no region loses more than one server, and also while the regions can't reach each other:

1. **Nothing is lost.** Each sighting that a collector has taken is found in both regions, in both tables, once everything is back, repaired, and sent again.
2. **Always open.** In each region, no more than 15 seconds go by without a confirmed sighting.
3. **One decision at a time.** Whoever hears "yes" is in the history, with this number, and nobody else has it.
4. **Exact totals.** A total is the number of sightings that the running collectors have taken.
5. **Forgotten is forgotten.** After the next sweep, nothing is left in any table, whatever has arrived late.

# What it doesn't promise

- That a region knows at once what happened in the other one. While the line is broken, it knows nothing.
- That anybody can decide while the regions can't reach each other. "I don't know" is better than two answers.
- Totals after a collector has died: the sightings since its last second are in the tables, but not in the total.
- Anything after two servers of one region have lost their disks.
```

Compare that with F2.6. There, one of the promises allowed for a loss. Here there's a longer second part: **what it doesn't promise**. It's the more useful one of the two. Somebody who builds on pyregrid can live with nearly everything, but they have to know it beforehand.

Each promise has a number in it, or the words "each", "nobody", "nothing". So a program can check it. "Highly available" can't be checked.

## Step 2: programs that take notes

`lab/world.py` is what runs in one region: a collector with 25 sightings a second, an analyst who decides as fast as possible, somebody who forgets, and somebody who knocks at the door and measures how long it takes to hear a "yes". It uses the real modules from `pyregrid`, nothing is imitated. At the end, it writes down what it was **told**: this sighting was taken, this decision counts.

```python
def forgetter(self) -> None:
    """Both regions see the same address. One of them is told to forget it, and one sighting is late, as always."""
    number = 0
    while time.monotonic() < self.end - 3:
        who, number = f"{self.name}/gone {number}", number + 1
        for n in range(3):
            spool.add(lambda: self.session, Sighting(who, datetime.now(UTC), self.region, f"{n}"), self.spool)
        late = Sighting(who, datetime.now(UTC), self.region, "late")
        time.sleep(2)
        if (number % 2 == 0) == (self.region == "north"):
            self.forget(who)
        spool.keep(late, self.spool)
```

Whoever forgets makes it as hard as possible: both regions see the same address, only one of them deletes it, and one sighting always arrives late.

## Step 3: the accidents

```python
def accidents(r: random.Random) -> None:
    """In each region, one server gets into trouble and dies. In the south, that happens while the line is broken."""
    a, b, start = f"north{r.randint(1, 3)}", f"south{r.randint(1, 3)}", time.monotonic()

    def at(second: float, what: str) -> None:
        time.sleep(max(0, start + second - time.monotonic()))
        print(f"  {second:>3.0f} s  {what}", flush=True)

    at(2, f"{a} can't reach the others")
    cut(a)
    at(10, f"{a} is back, and the line between the regions breaks")
    heal(a)
    cut(*SOUTH)
    at(15, f"{a} dies")
    compose("kill", a)
    at(16, f"{b} freezes")
    compose("exec", "-T", b, "pkill", "-STOP", "-f", "CassandraDaemon")
    at(24, f"{b} dies")
    compose("kill", b)
    at(26, "the line is back, and the servers start again")
    heal(*SOUTH)
    compose("start", a, b)
```

The seed only chooses which servers are hit. The rest is always the same, because each accident is there for a reason:

- First, one server in the north is **cut off** for eight seconds. It still takes writes and keeps them for itself, and then it has to say that it couldn't reach a majority. Those are the writes of which nobody knows whether they've worked.
- Then the line breaks, and each region is alone. A little later, that same server dies.
- In the south, a server **freezes** while the line is broken. That's worse than being dead, because its connections stay open, and whoever asks it waits. With Java this happens for real, when the memory is being tidied up. This one never wakes up. Whatever it was told in its last eight seconds is gone, and so are its hints for the north.

## Step 4: a judge for six

One storm takes more than two minutes, most of it waiting until six servers have started again. Six storms for six versions would take a quarter of an hour. So all of them run through the same one, each with its own names in the same tables:

```python
MISTAKES = {
    "right": lambda: patch.object(collect, "OPEN", 100),  # that's what it is anyway
    "careless": lambda: patch.object(spool, "keep", lambda one, place: None),
    "alone": lambda: patch.object(verdicts, "EVERYWHERE", ConsistencyLevel.LOCAL_SERIAL),
    "counter": lambda: patch.object(collect, "Totals", OneMore),
    "no plan": lambda: patch.object(forget, "forget", forget._remove),
    "strict": lambda: patch.object(collect, "OPEN", 100),  # its mistake is in the connection, see main
}
```

That has a second advantage. All six have had the same bad luck. If one of them breaks a promise and another one doesn't, it's because of the program and not because of the weather.

The judge compares what the programs were told with what's in the tables, in both regions. For decisions, that's these lines:

```python
told = Counter((case, version) for case, version, _ in self.all(name, "yes"))
if twice := sum(count > 1 for count in told.values()):
    found.append(f"3: {twice} numbers were given to two people")
written = {(c, v.version, str(v.change)) for c in {c for c, _ in told} for v in history(session, c, 10_000)}
if lost := sum(tuple(one) not in written for one in self.all(name, "yes")):
    found.append(f"3: {lost} decisions aren't in the history")
```

## Step 5: what the storm shows

Go through the result at the top line by line.

- **careless** believes that a write which failed can be forgotten. Only a few sightings in a hundred are missing, all from a few bad seconds. In daily life, nobody would ever notice.
- **alone** uses `LOCAL_SERIAL`, because it's faster. It's the only one that could decide during the whole storm, and people were told things that aren't true.
- **counter** uses `seen + 1` and tries again if there's an error. The server that was cut off had counted for itself first and then said that it couldn't confirm it. So another one counted the same thing again.
- **no plan** deletes, and doesn't write down what. Everything that arrives late stays for good.
- **strict** is the interesting one. It writes with `QUORUM` over both regions, "to be on the safe side". It loses nothing. But it was closed for as long as the line was broken. (If its totals are wrong as well, then that's the same thing once more: the last ones couldn't be written either.) More safety in the wrong place is a mistake like any other.

And then there's the line above the results: how many sightings of the **right** version were missing in one of the regions, after all servers were up again and had time to deliver their hints. They were hints that died with a server, or that nobody wrote because the server that should have written them was frozen. No program did anything wrong. `nodetool repair` brought them back, all of them. In F4.4, you ran repairs because of the dead. This is the other reason.

> [!NOTE]
> One storm is one sample. While this lesson was written, **careless** got away once, with a storm that was a little milder. So run a few seeds before you believe a result, in either direction.
>
> The judge looks at the end, not at what happened in between. A sighting that couldn't be found for two minutes and was there afterwards doesn't count as lost. If that matters for you, it has to be in the promises, and then somebody has to measure it.

## Step 6: when real accidents come

You can't run a real cluster with a storm script. What you need there is the list of what to look at, and this level has written it for you:

| Look at | Because |
|---|---|
| Servers that are down, for how long | after 3 hours there are no more hints, after 10 days it must not come back (F4.2, F4.4) |
| When the last repair was finished | everything that's deleted depends on it (F4.4) |
| Files in the spool of each gate | sightings that nobody has confirmed (F4.2) |
| The clocks | a wrong one wins against everybody (F4.3) |
| The largest partition, the most tombstones in a read | `nodetool tablestats` (F4.1, F4.4) |
| Decisions that failed for want of a majority | the line between the regions (F4.5) |

```text
$ python -m unittest 2>&1 | tail -3
Ran 20 tests in 25.617s

OK
```

`.github/workflows/test.yml` runs the tests with each push and the storm once a week. A storm needs time and luck, so it's nothing for each push.

## Practice

**1.** Plant a mistake of your own: write sightings with `ONE`, read with `LOCAL_QUORUM`. Does the judge find it?

:::answer
Probably not. The judge looks at the end, after the repair, and by then every copy that was written anywhere has reached all the others. For `ONE` to lose something, a server would have to lose its **disk**, before it could pass on what only it had. This storm doesn't do that. So either add that accident (`docker compose rm -f -v` for a server, and then replace it), or add a promise like "what was confirmed can be read at once in the same region". That a mistake isn't found says something about the storm. You know that from F3.6.
:::

**2.** Two servers in the south die at the same time. Which promises still hold?

:::answer
In the south there's no `LOCAL_QUORUM` any more. The collector there fills its spool, so nothing is lost, only late, and promise 1 holds in the end. Promise 2 is broken for the south. Decisions still need four of six, and there are exactly four, so they work, as long as the line is fine and nobody else is missing. Forgetting goes through the north. That's why the first sentence in `PROMISES.md` speaks of one server for each region.
:::

**3.** Your company has one building and wants a memory for ten million sightings a day. Do you recommend pyregrid?

:::answer
Ten million a day is about 120 a second. One PostgreSQL does that, with partitions by day, and the questions of the next month can be anything, not only those for which there's a table. A replica covers the case that the server dies. Cassandra is worth its trouble when it has to be **several places at once**, all of them open for writing, or when the amount is too much for one computer. Whoever chooses it gets a second job as well: repairs, clocks, tombstones. To know that and say no is worth as much as knowing how it's done.
:::

## The files

:::solution PROMISES.md
```markdown
# What pyregrid promises

As long as no region loses more than one server, and also while the regions can't reach each other:

1. **Nothing is lost.** Each sighting that a collector has taken is found in both regions, in both tables, once everything is back, repaired, and sent again.
2. **Always open.** In each region, no more than 15 seconds go by without a confirmed sighting.
3. **One decision at a time.** Whoever hears "yes" is in the history, with this number, and nobody else has it.
4. **Exact totals.** A total is the number of sightings that the running collectors have taken.
5. **Forgotten is forgotten.** After the next sweep, nothing is left in any table, whatever has arrived late.

# What it doesn't promise

- That a region knows at once what happened in the other one. While the line is broken, it knows nothing.
- That anybody can decide while the regions can't reach each other. "I don't know" is better than two answers.
- Totals after a collector has died: the sightings since its last second are in the tables, but not in the total.
- Anything after two servers of one region have lost their disks.
```
:::

:::solution tests/test_judge.py
```python
"""The judge has to be judged as well: does it notice what's wrong when we tell it something wrong?"""

from datetime import UTC, datetime
from unittest.mock import patch

from pyregrid.sightings import Sighting, add
from pyregrid.totals import Totals
from pyregrid.verdicts import decide

from .base import Case

with patch.dict("os.environ"):  # the storm wants tables of its own, and we want ours
    from lab.storm import Judge


class TheJudge(Case):
    def setUp(self):
        super().setUp()
        self.judge = Judge.__new__(Judge)
        self.judge.sessions = {"north": self.session}
        nothing = {"taken": [], "yes": [], "forgotten": [], "longest wait": 1.0}
        self.judge.heard = {self.mine: {region: dict(nothing) for region in ("north", "south")}}
        self.north = self.judge.heard[self.mine]["north"]
        self.at = datetime.now(UTC)

    def tell(self, **what) -> list[str]:
        self.north.update(what)
        return [text[0] for text in self.judge.broken(self.mine)]

    def test_all_is_well(self):
        name, totals = f"{self.mine}/0", Totals(self.session)
        add(self.session, Sighting(name, self.at, f"{self.mine}/north", "e1"))
        totals.add(name)
        totals.write()
        done = decide(self.session, f"{self.mine}/case", "malicious", "", "", 0)
        yes = [[f"{self.mine}/case", 1, str(done.change)]]
        self.assertEqual(self.tell(taken=[[name, self.at.isoformat(), "e1"]], yes=yes), [])

    def test_each_promise_can_be_broken(self):
        name = f"{self.mine}/0"
        self.assertEqual(self.tell(taken=[[name, self.at.isoformat(), "e1"]]), ["1", "4"])
        self.assertEqual(self.tell(taken=[], **{"longest wait": 16.0}), ["2"])
        twice = [[name, 1, "one"], [name, 1, "another"]]
        self.assertEqual(self.tell(yes=twice, **{"longest wait": 1.0}), ["3", "3"])
        add(self.session, Sighting(name, self.at, "s", "e1"))
        self.assertEqual(self.tell(yes=[], forgotten=[name]), ["5"])
```
:::

:::solution lab/storm.py
```python
"""python -m lab.storm [SEED]: servers die and the line breaks, while six versions of the program are at work.

One of them is right. The others have a mistake each. A judge who only knows PROMISES.md has to find out which is which.
"""

import json
import os
import random
import subprocess
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

os.environ["PYREGRID_KEYSPACE"] = "pyregrid_storm"

from pyregrid import spool
from pyregrid.db import REGIONS, connect, deploy
from pyregrid.forget import sweep
from pyregrid.sightings import latest, of_sensor
from pyregrid.totals import total
from pyregrid.verdicts import history

from .servers import SOUTH, compose, cut, heal, wait_until
from .world import MISTAKES

LENGTH = 36


def accidents(r: random.Random) -> None:
    """In each region, one server gets into trouble and dies. In the south, that happens while the line is broken."""
    a, b, start = f"north{r.randint(1, 3)}", f"south{r.randint(1, 3)}", time.monotonic()

    def at(second: float, what: str) -> None:
        time.sleep(max(0, start + second - time.monotonic()))
        print(f"  {second:>3.0f} s  {what}", flush=True)

    at(2, f"{a} can't reach the others")
    cut(a)
    at(10, f"{a} is back, and the line between the regions breaks")
    heal(a)
    cut(*SOUTH)
    at(15, f"{a} dies")
    compose("kill", a)
    at(16, f"{b} freezes")
    compose("exec", "-T", b, "pkill", "-STOP", "-f", "CassandraDaemon")
    at(24, f"{b} dies")
    compose("kill", b)
    at(26, "the line is back, and the servers start again")
    heal(*SOUTH)
    compose("start", a, b)


class Judge:
    def __init__(self, folder: Path):
        self.sessions = {region: connect(region) for region in REGIONS}
        self.heard = {
            name: {region: json.loads((folder / f"{name}-{region}.heard").read_text()) for region in REGIONS}
            for name in MISTAKES
        }

    def all(self, name: str, what: str) -> Iterable:
        return [one for region in REGIONS for one in self.heard[name][region][what]]

    def missing(self, name: str) -> int:
        """Taken, and not found in one of the regions, or in one of the tables."""
        gone = 0
        for session in self.sessions.values():
            found = {(one.indicator, one.event) for n in range(10) for one in latest(session, f"{name}/{n}", 10_000)}
            hours = {(region, at[:13]) for region in REGIONS for _, at, _ in self.heard[name][region]["taken"]}
            for region, hour in hours:
                seen = of_sensor(session, f"{name}/{region}", datetime.fromisoformat(f"{hour}:00:00+00:00"))
                found |= {("by sensor", one.event) for one in seen}
            for indicator, _, event in self.all(name, "taken"):
                gone += (indicator, event) not in found or ("by sensor", event) not in found
        return gone

    def broken(self, name: str) -> list[str]:
        """Which promises didn't it keep?"""
        found, session = [], self.sessions["north"]
        if gone := self.missing(name):
            found.append(f"1: {gone} sightings are missing")
        if (wait := max(self.heard[name][region]["longest wait"] for region in REGIONS)) > 15:
            found.append(f"2: nobody answered for {wait:.0f} s")
        told = Counter((case, version) for case, version, _ in self.all(name, "yes"))
        if twice := sum(count > 1 for count in told.values()):
            found.append(f"3: {twice} numbers were given to two people")
        written = {(c, v.version, str(v.change)) for c in {c for c, _ in told} for v in history(session, c, 10_000)}
        if lost := sum(tuple(one) not in written for one in self.all(name, "yes")):
            found.append(f"3: {lost} decisions aren't in the history")
        taken = Counter(indicator for indicator, *_ in self.all(name, "taken"))
        count = total
        if name == "counter":
            text = "SELECT seen FROM lab_counter WHERE indicator = %s"
            count = lambda session, one: session.execute(text, [one]).one().seen
        if wrong := sum(count(session, one) != number for one, number in taken.items()):
            found.append(f"4: {wrong} of {len(taken)} totals are wrong")
        left = sum(len(latest(there, who)) for there in self.sessions.values() for who in self.all(name, "forgotten"))
        if left:
            found.append(f"5: {left} forgotten sightings are still there")
        return found


def main(seed: int) -> bool:
    deploy()
    session = connect()
    session.execute("CREATE TABLE IF NOT EXISTS lab_counter (indicator text PRIMARY KEY, seen counter)", timeout=30)
    for table in ("by_indicator", "by_sensor", "days", "totals", "verdicts", "forgotten", "lab_counter"):
        session.execute(f"TRUNCATE {table}", timeout=60)
    with tempfile.TemporaryDirectory() as place:
        folder = Path(place)
        orders = [[sys.executable, "-m", "lab.world", n, r, str(LENGTH), place] for n in MISTAKES for r in REGIONS]
        programs = [subprocess.Popen(order) for order in orders]
        while len(list(folder.glob("*.ready"))) < len(programs):
            assert all(program.poll() is None for program in programs)
            time.sleep(0.05)
        (folder / "go").touch()
        accidents(random.Random(seed))
        assert all(program.wait() == 0 for program in programs)
        for by, name in [("north1", s) for s in SOUTH] + [("south1", f"north{n}") for n in (1, 2, 3)]:
            wait_until(by, name, up=True)
        judge = Judge(folder)
        for name in MISTAKES:
            for region, there in judge.sessions.items():
                spool.send(there, folder / f"{name}-{region}")
        time.sleep(15)  # for the hints
        early = judge.missing("right")
        compose("exec", "-T", "north1", "nodetool", "repair", "-full", "pyregrid_storm")
        print(f"\nThe right one took {len(judge.all('right', 'taken')):,} sightings", end=" ")
        print(f"and heard yes to {len(judge.all('right', 'yes'))} decisions.")
        print(f"Missing in one of the regions: {early}. After repairing: {judge.missing('right')}.")
        sweep(session)
        time.sleep(2)
        verdict = {name: judge.broken(name) for name in MISTAKES}
    print()
    for name, broken in verdict.items():
        print(f"  {name:<10}{'; '.join(broken) or 'kept every promise'}")
    return not verdict.pop("right") and all(verdict.values())


if __name__ == "__main__":
    sys.exit(not main(int(sys.argv[1]) if len(sys.argv) > 1 else 1))
```
:::

:::solution lab/world.py
```python
"""One region's programs in the storm: a collector, an analyst, and somebody who forgets.

python -m lab.world NAME REGION SECONDS FOLDER. The name says which mistake is planted, if any. At the end, it writes
down what it was told, for the judge.
"""

import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from cassandra import ConsistencyLevel
from cassandra.cluster import EXEC_PROFILE_DEFAULT, Session

from pyregrid import collect, forget, spool, verdicts
from pyregrid.db import connect, prepared
from pyregrid.sightings import Sighting, add
from pyregrid.totals import Totals

CASES, PACE = 3, 0.04


class OneMore(Totals):
    """The planted mistake "counter": tell the servers to add one, and tell them again if it fails."""

    def __init__(self, session: Session):
        super().__init__(session)
        self.pool, self.open = ThreadPoolExecutor(8), []

    def add(self, indicator: str, count: int = 1) -> None:
        self.open.append(self.pool.submit(self.one_more, indicator))

    def one_more(self, indicator: str) -> None:
        more = prepared(self.session, "UPDATE lab_counter SET seen = seen + 1 WHERE indicator = ?")
        while True:
            try:
                return self.session.execute(more, [indicator])
            except spool.NOT_CONFIRMED:
                pass

    def write(self) -> None:
        for one in self.open:
            one.result()
        self.open.clear()


MISTAKES = {
    "right": lambda: patch.object(collect, "OPEN", 100),  # that's what it is anyway
    "careless": lambda: patch.object(spool, "keep", lambda one, place: None),
    "alone": lambda: patch.object(verdicts, "EVERYWHERE", ConsistencyLevel.LOCAL_SERIAL),
    "counter": lambda: patch.object(collect, "Totals", OneMore),
    "no plan": lambda: patch.object(forget, "forget", forget._remove),
    "strict": lambda: patch.object(collect, "OPEN", 100),  # its mistake is in the connection, see main
}


class World:
    def __init__(self, name: str, region: str, seconds: float, folder: Path):
        self.name, self.region, self.session = name, region, connect(region)
        if name == "strict":  # a majority of all six for each sighting, "to be on the safe side"
            self.session.get_execution_profile(EXEC_PROFILE_DEFAULT).consistency_level = ConsistencyLevel.QUORUM
        (folder / f"{name}-{region}.ready").touch()
        while not (folder / "go").exists():  # all begin at the same time
            time.sleep(0.05)
        self.spool, self.end = folder / f"{name}-{region}", time.monotonic() + seconds
        self.heard = {"taken": [], "yes": [], "forgotten": [], "longest wait": 0.0}

    def lines(self):
        """What the sensor sends: 25 sightings each second, of ten addresses."""
        n = 0
        while time.monotonic() < self.end:
            indicator, now, n = f"{self.name}/{n % 10}", datetime.now(UTC).isoformat(), n + 1
            self.heard["taken"].append([indicator, now, f"{self.region}{n}"])
            yield json.dumps({"indicator": indicator, "at": now, "event": f"{self.region}{n}"})
            time.sleep(PACE)

    def collector(self) -> None:
        collect.collect(self.session, f"{self.name}/{self.region}", self.lines(), self.spool)

    def door(self) -> None:
        """Is somebody there? Asked again and again, by somebody who measures how long it takes to hear a yes."""
        last = time.monotonic()
        while time.monotonic() < self.end:
            try:
                add(self.session, Sighting(f"{self.name}/door", datetime.now(UTC), self.region, uuid4().hex))
                self.heard["longest wait"] = max(self.heard["longest wait"], time.monotonic() - last)
                last = time.monotonic()
            except spool.NOT_CONFIRMED:
                pass
            time.sleep(0.2)
        self.heard["longest wait"] = max(self.heard["longest wait"], time.monotonic() - last)

    def analyst(self) -> None:
        n = 0
        while time.monotonic() < self.end:
            case, n = f"{self.name}/case {n % CASES}", n + 1
            try:
                now = verdicts.history(self.session, case, 1)
                done = verdicts.decide(self.session, case, "malicious", self.region, "", now[0].version if now else 0)
                self.heard["yes"].append([case, done.version, str(done.change)])
            except (verdicts.Overtaken, *spool.NOT_CONFIRMED):
                pass
            time.sleep(0.2)

    def forgetter(self) -> None:
        """Both regions see the same address. One of them is told to forget it, and one sighting is late, as always."""
        number = 0
        while time.monotonic() < self.end - 3:
            who, number = f"{self.name}/gone {number}", number + 1
            for n in range(3):
                spool.add(lambda: self.session, Sighting(who, datetime.now(UTC), self.region, f"{n}"), self.spool)
            late = Sighting(who, datetime.now(UTC), self.region, "late")
            time.sleep(2)
            if (number % 2 == 0) == (self.region == "north"):
                self.forget(who)
            spool.keep(late, self.spool)

    def forget(self, who: str) -> None:
        while time.monotonic() < self.end + 60:  # when it can't be done, nobody hears that it's done
            try:
                forget.forget(self.session, who)
                self.heard["forgotten"].append(who)
                return
            except spool.NOT_CONFIRMED:
                time.sleep(0.2)

    def run(self) -> dict:
        work = [threading.Thread(target=job) for job in (self.collector, self.door, self.analyst, self.forgetter)]
        for thread in work:
            thread.start()
        for thread in work:
            thread.join()
        self.session.cluster.shutdown()
        return self.heard


if __name__ == "__main__":
    name, region, seconds, folder = sys.argv[1:]
    with MISTAKES[name]():
        heard = World(name, region, float(seconds), Path(folder)).run()
    (Path(folder) / f"{name}-{region}.heard").write_text(json.dumps(heard))
```
:::

:::solution .github/workflows/test.yml
```yaml
name: test
on:
  push:
  pull_request:
  schedule: [{ cron: "0 3 * * 1" }] # the storm, every Monday
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: "3.13" }
      - run: pip install -r requirements.txt
      - run: docker compose up -d --wait
      - run: python -m unittest
      - if: github.event_name == 'schedule'
        run: python -m lab.storm $GITHUB_RUN_NUMBER
```
:::

## Self-check

> [!CHECK]
> - Why is a list of what's **not** promised part of the promises?
> - What's better about six versions in one storm than one storm each?
> - Why were sightings missing although no program had made a mistake?
> - How can too much safety break a promise?

## Checkpoint

That's the end of the track. You've built four things: an archive of documents that change their shape (blazebook), a gate where every trip counts (flashgate), the engine that's inside of such databases (peatbed), and a memory in two places that can lose each other (pyregrid).

All four came down to the same few ideas. Write down the plan before you act. Make twice the same as once. Decide for each kind of data what may be old. And don't believe a program until somebody has tried to break it, and a judge who doesn't know it was watching.

If you'd like to go on, the [database track](/tracks/databases-full-scale) puts PostgreSQL, Redis, KQL and MongoDB together in one system. And the best next project is one of your own, with a page of promises before the first line of code.
