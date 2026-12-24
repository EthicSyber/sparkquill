---
title: "F4.2: Two of three"
group: "Level 4: Expert (pyregrid)"
summary: Cut one server off from the others while it still answers questions, count who gets wrong answers, and keep what nobody could confirm until somebody can.
decks: [nosql]
labs: [linux-networking, bash-basics]
tags: [nosql, cassandra, python]
---
## What you'll build

A pyregrid that goes on working when a server dies, and that loses nothing when two of them do:

```text
$ docker compose ps --format '{{.Service}} {{.State}}' -a
north1 running
north2 running
north3 exited
$ python -m pyregrid saw 203.0.113.9 gate-oslo e1 "port scan"
confirmed
```
```text
$ docker compose ps --format '{{.Service}} {{.State}}' -a
north1 running
north2 exited
north3 exited
$ python -m pyregrid saw 203.0.113.9 gate-oslo e2 "login, 40 tries"
not confirmed, kept in spool/
```

Later, when the servers are back:

```text
$ python -m pyregrid send
1 sent
$ python -m pyregrid when 203.0.113.9
2026-12-24 22:25  203.0.113.9       gate-oslo   login, 40 tries
2026-12-24 22:25  203.0.113.9       gate-oslo   port scan
```

## What you'll learn

- **Consistency levels**: how many have to say yes
- Why two of three for writing and two of three for reading is enough
- **Hints** and **read repair**: how a server catches up
- What "I don't know whether it worked" means, and why writing twice is the answer

## Step 1: how many have to say yes?

Each row has three copies. The coordinator always sends a write to all three. The question is only how long it waits: until `ONE` has confirmed it, or `QUORUM`, that's more than half, so two of three, or `ALL`. For reading, it's the same: how many copies does it compare before it answers?

You choose that for each statement. This isn't a setting of the database, it's a decision about each question.

## Break it: the server that hears nothing

A dead server is easy. Nobody gets an answer from it. A server that's alive but **cut off** is worse. `lab/levels.py` breaks the line between `north3` and the other two. Programs can still reach all three, and `north3` has no idea what it's missing. Then 300 rows are written with each level, and both sides are asked for them:

```text
$ python -m lab.levels
north3 is cut off. The others noticed after about 22 s.

written with  confirmed   read with  from north1   from north3
ONE                 300   ONE        0 missing     300 missing
QUORUM              300   ONE        0 missing     300 missing
QUORUM              300   QUORUM     0 missing     no answer
ALL                   0   ONE        -             -

The line is back.
  at once:  300 missing when north3 is asked with ONE
            0 missing when it's asked with QUORUM
  3 s later: 0 missing with ONE
```

Read the lines one by one:

- **ONE and ONE**: `north3` answers at once, politely, and it's wrong 300 times out of 300. No error, nothing in the log. "This address has never been seen before."
- **QUORUM and ONE**: careful when writing doesn't help if you're careless when reading.
- **QUORUM and QUORUM**: `north3` can't find a second server, so it says `Unavailable`. And `north1` knows everything. Nobody gets a wrong answer.
- **ALL**: not a single write goes through. One missing server, and everything stands still. With `ALL`, three servers are less safe than one, because there are three that can fail.

Why is the third line always right? Two have confirmed the write. Two are asked when reading. There are only three. So at least one of those who are asked **has it**. As a rule: written copies plus read copies must be more than all copies, `W + R > N`.

The driver only sees one server at a time, so it goes on to the next one if one is `Unavailable`. That's why, in pyregrid, you don't notice anything of a cut-off server.

## Step 2: how it catches up

Look at the lower part once more. The line is back, and `north3` still lacks what it has missed. Three things help it:

- **Hints.** For each write that `north3` should have had, the coordinator has made a note. When `north3` is back, it gets them. That took some seconds here. The notes are kept for three hours (`max_hint_window`). Whoever is away for longer has a hole.
- **Read repair.** When it was asked with `QUORUM`, two copies were compared, the newer one won, and the older one was written over. So the question itself has repaired the row.
- **Repair**, as a job of its own that compares everything. You'll need it in F4.4, and there it's a matter of life and death.

> [!WARNING]
> Hints are a help, not a promise. They're on the disk of the coordinator, and if it dies, they're gone with it. You'll see in F4.6 how many that can be.

## Step 3: "I don't know"

With a write, three things can happen, not two:

- It's **confirmed**.
- It's **refused**: `Unavailable`. The coordinator knew that there were too few and didn't even start. Nothing is written.
- **Nobody knows**: a timeout. It's been sent, and too few have answered. Perhaps they have it, perhaps not. Cassandra takes nothing back. The row may turn up later, when a hint is delivered.

You can't get rid of the third one. It's the same in every system with a network in it. You can only make it harmless, and there's one way for that: **send it again, and make sure that twice is the same as once.** Sightings are like that since F4.1, because the event is part of the key.

So the program doesn't need to know what went wrong. If it isn't confirmed, it's kept:

```python
NOT_CONFIRMED = (RequestExecutionException, OperationTimedOut, NoHostAvailable)
```
```python
def add(session: Callable[[], Session], one: Sighting, place: Path = PLACE) -> bool:
    """True: confirmed. False: it may be there or not, and it's kept to be sent again."""
    try:
        sightings.add(session(), one)
    except NOT_CONFIRMED:
        keep(one, place)
        return False
    return True
```

One file for each sighting, with the same trick as in F3.2: it gets its real name when it's complete. And when sending, a file goes away only after the servers have confirmed it:

```python
def send(session: Session, place: Path = PLACE) -> int:
    """A file goes away only when the servers have confirmed it. If we die in between, it's sent twice. That's fine."""
    sent = 0
    for file in sorted(place.glob("*.json")):
        fields = json.loads(file.read_text())
        sightings.add(session, Sighting(**fields | {"at": datetime.fromisoformat(fields["at"])}))
        file.unlink(missing_ok=True)
        sent += 1
    return sent
```

If the program dies between the confirmation and `unlink`, the sighting is sent twice. That's the harmless side. The other order would lose it.

What's **not** in `NOT_CONFIRMED` matters, too: a mistake in the statement (`InvalidRequest`) comes up at once. It'd be wrong the next time as well, and the spool would only hide it.

```text
$ python -m unittest 2>&1 | tail -3
Ran 7 tests in 5.341s

OK
```

## Practice

**1.** The page that shows the last 20 sightings is opened a hundred times more often than anything is written. Can you read with `ONE`?

:::answer
With `W + R > N`, reading from one means writing to all three, and then no write goes through when a server is missing. So you'd have to live with old answers. For a page that somebody looks at, that may be fine. For the question "have we ever seen this?" it isn't, because a wrong "no" looks exactly like a right one. Decide it for each question, and write down why.
:::

**2.** You have five copies and use `QUORUM`. How many servers may be missing? And with four copies?

:::answer
With five, `QUORUM` is three, so two may be missing. With four it's three as well, so only one may be missing, the same as with three copies. The fourth costs space and brings nothing. That's why the number is nearly always odd.
:::

**3.** Two analysts look at the spool of a gate, and both call `python -m pyregrid send` at the same time. What happens?

:::answer
Both read the same files and both send them. That's harmless, it's the same row twice. Then both want to delete the file, and the second one finds nothing. That's why it says `missing_ok=True`. It can also happen that one of them can't read a file any more, because the other one was faster. Then it ends with an error, and the files that are left are still there for the next time.
:::

## The files

:::solution .gitignore
```text
__pycache__/
*.log
spool/
```
:::

:::solution pyregrid/__main__.py
```python
"""python -m pyregrid COMMAND

deploy                               make the tables
saw INDICATOR SENSOR EVENT [NOTE]    write down what a sensor has seen, just now
send                                 send again what the servers couldn't confirm
when INDICATOR                       when was this seen last, and by whom?
sensor NAME                          what has this sensor seen in this hour?
"""

import sys
from datetime import UTC, datetime

from . import sightings, spool
from .db import connect, deploy
from .sightings import Sighting


def show(one: Sighting) -> None:
    print(f"{one.at:%Y-%m-%d %H:%M}  {one.indicator:<18}{one.sensor:<12}{one.note}")


def main(command: str = "", *args: str) -> None:
    if command == "deploy":
        return deploy()
    now = datetime.now(UTC)
    match command, *args:
        case ["saw", indicator, sensor, event, *note]:
            sure = spool.add(connect, Sighting(indicator, now, sensor, event, *note))
            print("confirmed" if sure else "not confirmed, kept in spool/")
        case ["send"]:
            print(spool.send(connect()), "sent")
        case ["when", indicator]:
            for one in sightings.latest(connect(), indicator):
                show(one)
        case ["sensor", name]:
            for one in sightings.of_sensor(connect(), name, now):
                show(one)
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution pyregrid/spool.py
```python
"""Sightings that the servers couldn't confirm wait here, one file for each, until somebody sends them again."""

import json
import os
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from cassandra import OperationTimedOut, RequestExecutionException
from cassandra.cluster import NoHostAvailable, Session

from . import sightings
from .sightings import Sighting

PLACE = Path(os.environ.get("PYREGRID_SPOOL", "spool"))
# Too few servers, too slow, or nobody there at all. A wrong statement isn't in this list: sending it again won't help.
NOT_CONFIRMED = (RequestExecutionException, OperationTimedOut, NoHostAvailable)


def keep(one: Sighting, place: Path) -> None:
    """The file gets its real name when it's complete, so nobody ever reads half of one (F3.2)."""
    place.mkdir(parents=True, exist_ok=True)
    new = place / f"{uuid4().hex}.new"
    with open(new, "w") as file:
        json.dump(one._asdict() | {"at": one.at.isoformat()}, file)
        file.flush()
        os.fsync(file.fileno())
    new.rename(new.with_suffix(".json"))


def add(session: Callable[[], Session], one: Sighting, place: Path = PLACE) -> bool:
    """True: confirmed. False: it may be there or not, and it's kept to be sent again."""
    try:
        sightings.add(session(), one)
    except NOT_CONFIRMED:
        keep(one, place)
        return False
    return True


def send(session: Session, place: Path = PLACE) -> int:
    """A file goes away only when the servers have confirmed it. If we die in between, it's sent twice. That's fine."""
    sent = 0
    for file in sorted(place.glob("*.json")):
        fields = json.loads(file.read_text())
        sightings.add(session, Sighting(**fields | {"at": datetime.fromisoformat(fields["at"])}))
        file.unlink(missing_ok=True)
        sent += 1
    return sent
```
:::

:::solution tests/test_spool.py
```python
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from cassandra import ConsistencyLevel, OperationTimedOut, Unavailable
from cassandra.cluster import NoHostAvailable

from pyregrid import spool
from pyregrid.sightings import Sighting, latest

from .base import Case


class Spool(Case):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.place = Path(folder.name) / "spool"
        self.one = Sighting(f"{self.mine}/ip", datetime(2026, 12, 24, 12, tzinfo=UTC), "s", "e1", "Grüße")

    def test_nothing_is_kept_when_all_goes_well(self):
        self.assertTrue(spool.add(lambda: self.session, self.one, self.place))
        self.assertFalse(self.place.exists())

    def test_kept_and_sent_later(self):
        def nobody():
            raise problem

        problems = [
            NoHostAvailable("nobody there", {}),
            OperationTimedOut(),
            Unavailable("too few", ConsistencyLevel.QUORUM, 2, 1),
        ]
        for problem in problems:
            self.assertFalse(spool.add(nobody, self.one, self.place))
        self.assertEqual(latest(self.session, self.one.indicator), [])
        self.assertEqual(spool.send(self.session, self.place), 3)
        self.assertEqual(spool.send(self.session, self.place), 0)
        self.assertEqual(latest(self.session, self.one.indicator), [self.one])

    def test_a_file_stays_when_sending_fails(self):
        spool.keep(self.one, self.place)
        with self.assertRaises(AttributeError):
            spool.send(None, self.place)
        self.assertEqual(len(list(self.place.glob("*.json"))), 1)
```
:::

:::solution lab/levels.py
```python
"""python -m lab.levels: north3 can't reach the others any more. Who notices, with which levels?"""

import time

from cassandra import ConsistencyLevel, Unavailable
from cassandra.cluster import Session
from cassandra.pool import Host

from pyregrid.db import connect, deploy

from .servers import cut, heal, wait_until

COUNT, LEVELS = 300, [("ONE", "ONE"), ("QUORUM", "ONE"), ("QUORUM", "QUORUM"), ("ALL", "ONE")]


def write(session: Session, host: Host, level: str) -> int:
    """How many of the 300 were confirmed?"""
    insert = session.prepare("INSERT INTO days (indicator, day) VALUES (?, '2026-12-24')")
    insert.consistency_level = ConsistencyLevel.name_to_value[level]
    done = 0
    for n in range(COUNT):
        try:
            session.execute(insert, [f"levels/{level}/{n}"], host=host)
            done += 1
        except Unavailable:
            pass
    return done


def missing(session: Session, host: Host, written: str, level: str) -> str:
    """Of those, how many does this server not find? Some servers would rather say nothing than something wrong."""
    question = session.prepare("SELECT day FROM days WHERE indicator = ?")
    question.consistency_level = ConsistencyLevel.name_to_value[level]
    try:
        gone = sum(session.execute(question, [f"levels/{written}/{n}"], host=host).one() is None for n in range(COUNT))
    except Unavailable:
        return "no answer"
    return f"{gone} missing"


def main() -> None:
    deploy()
    session = connect()
    session.execute("TRUNCATE days", timeout=60)
    time.sleep(1)  # the driver finds the other servers in the background
    hosts = {f"north{host.endpoint.port - 9140}": host for host in session.cluster.metadata.all_hosts()}
    cut("north3")
    try:
        took = wait_until("north1", "north3", up=False) + wait_until("north3", "north1", up=False)
        print(f"north3 is cut off. The others noticed after about {took:.0f} s.\n")
        print(f"{'written with':<14}{'confirmed':>9}   {'read with':<11}{'from north1':<14}{'from north3':<14}")
        done = {level: write(session, hosts["north1"], level) for level in ("ONE", "QUORUM", "ALL")}
        for w, r in LEVELS:
            answers = [missing(session, hosts[name], w, r) if done[w] else "-" for name in ("north1", "north3")]
            print(f"{w:<14}{done[w]:>9}   {r:<11}{answers[0]:<14}{answers[1]:<14}")
    finally:
        heal("north3")
    wait_until("north1", "north3", up=True)
    start = time.monotonic()
    print("\nThe line is back.")
    print("  at once: ", missing(session, hosts["north3"], "QUORUM", "ONE"), "when north3 is asked with ONE")
    print("           ", missing(session, hosts["north3"], "QUORUM", "QUORUM"), "when it's asked with QUORUM")
    while missing(session, hosts["north3"], "ONE", "ONE") != "0 missing":
        time.sleep(0.5)
        if time.monotonic() - start > 60:
            break
    print(f"  {time.monotonic() - start:.0f} s later: {missing(session, hosts['north3'], 'ONE', 'ONE')} with ONE")


if __name__ == "__main__":
    main()
```
:::

:::solution lab/servers.py
```python
"""Cutting lines and starting servers, for the experiments."""

import re
import subprocess
import time

ADDRESS = {"north1": "10.77.0.11", "north2": "10.77.0.12", "north3": "10.77.0.13"}


def compose(*args: str, check: bool = True) -> str:
    return subprocess.run(["docker", "compose", *args], check=check, capture_output=True, text=True).stdout


def cut(*alone: str) -> None:
    """These servers and the others can't reach each other any more. Programs on this computer still reach all of them."""
    others = [address for name, address in ADDRESS.items() if name not in alone]
    for name in alone:
        compose("exec", "-T", name, "sh", "-c", "; ".join(f"ip route replace blackhole {one}" for one in others))


def heal(*alone: str) -> None:
    """A server that isn't running has lost its routes anyway."""
    for name in compose("ps", "--services", "--status", "running").split():
        if name in alone:
            compose("exec", "-T", name, "ip", "route", "flush", "type", "blackhole")


def seen_by(name: str) -> dict[str, bool]:
    """What this server believes about all of them: up or not."""
    status = compose("exec", "-T", name, "nodetool", "status", check=False)
    return {address: up == "U" for up, address in re.findall(r"^([UD])N\s+(\S+)", status, re.MULTILINE)}


def wait_until(by: str, name: str, up: bool, seconds: int = 90) -> float:
    start = time.monotonic()
    while seen_by(by).get(ADDRESS[name]) != up:
        if time.monotonic() - start > seconds:
            raise TimeoutError(f"{by} still thinks that {name} is {'down' if up else 'up'}")
        time.sleep(0.5)
    return time.monotonic() - start
```
:::

## Self-check

> [!CHECK]
> - Why is `QUORUM` for writing not enough if you read with `ONE`?
> - What's the difference between `Unavailable` and a timeout?
> - Who writes hints, and when are they no help?
> - What has to be true of a write so that you may repeat it?

## Checkpoint

A server may be missing, and nobody notices. Two may be missing, and nothing is lost. All of that works because writing twice is the same as writing once. In [F4.3](/tracks/nosql-full-scale/f4-3-last-one-wins) two people write something **different**, and then "the last one wins" isn't good enough.
