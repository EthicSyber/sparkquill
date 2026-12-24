---
title: "F4.5: Two regions"
group: "Level 4: Expert (pyregrid)"
summary: Add a second region while the first one is running, break the line between them, and find out what each side may still do on its own and what it mustn't.
decks: [nosql]
labs: [linux-networking]
tags: [nosql, cassandra, python]
---
## What you'll build

Three servers in the north, three in the south, and each side has everything. When you add the south, the north doesn't stop for a moment:

```text
$ docker compose up -d --wait 2>&1 | tail -1
 Container pyregrid-north3-1 Healthy
$ docker compose exec north1 nodetool status | grep -E "Data|^UN"
Datacenter: north
UN  10.77.0.11  93.54 KiB  1       100.0%            5796dd50-d61d-4e58-a46f-d678fc8ef1cd  a
UN  10.77.0.13  86.5 KiB   1       100.0%            186576f6-63a4-4ff3-acaa-81e66dfa54e1  c
UN  10.77.0.12  45.93 KiB  1       100.0%            f93d4f0b-d679-49fc-be0f-d99d26c4dbd1  b
Datacenter: south
UN  10.77.0.23  51.24 KiB  1       0.0%              17ebbcca-5dbc-425f-a383-828fde34bc22  c
UN  10.77.0.22  97.03 KiB  1       0.0%              5df2c207-5322-4138-8ff8-436141a868ad  b
UN  10.77.0.21  86.49 KiB  1       0.0%              eaa8a739-84f6-42bf-8e0f-25ec3622f1cf  a
$ python -m pyregrid when 203.0.113.9 | tail -1
seen 1046 times by collectors
```

## What you'll learn

- To add a region to a running cluster, in the right order
- `LOCAL_QUORUM`: safe at home, and a little late in the other place
- What happens to both sides when the line breaks, measured
- Why some things have to be impossible then
- To move to the other region when your own is gone

## Step 1: a region joins

The new servers have `CASSANDRA_DC: south` in `compose.yml`, and that's nearly all. They know the others, and they have nothing to do yet: in the column `Owns`, they have 0%. Which regions have copies is a matter of the keyspace:

```python
copies = "{'class': 'NetworkTopologyStrategy', 'north': 3, 'south': 3}"
session.execute(f"CREATE KEYSPACE IF NOT EXISTS {keyspace} WITH replication = {copies}", timeout=30)
session.execute(f"ALTER KEYSPACE {keyspace} WITH replication = {copies}", timeout=30)
```

```text
$ python -m pyregrid deploy
$ PYREGRID_REGION=south python -m pyregrid when 203.0.113.9 | tail -1
seen 0 times by collectors
```

From now on, each new sighting goes to six servers. But the south lacks everything from before. And it doesn't say "I don't have that yet". It says **never seen**. All three of its copies are empty, so a majority agrees. So no program may ask here until the servers have fetched what was there before:

```text
$ for n in 1 2 3; do docker compose exec -T south$n nodetool rebuild north; done
$ PYREGRID_REGION=south python -m pyregrid when 203.0.113.9 | tail -1
seen 1046 times by collectors
```

> [!PITFALL]
> The order is: servers, then the keyspace, then `rebuild`, and only then the programs. Whoever lets the programs in first gets wrong answers without a single error.

## Step 2: safe at home

There are six copies now. `QUORUM` would be four of six, so each write would have to wait for at least one server on the other side. That's 30 to 150 milliseconds, depending on how far away it is. And if the line breaks, neither side has four.

So the connection now says `LOCAL_QUORUM`:

```python
def cluster(region: str) -> Cluster:
    """Only asks servers in this region, and is content when two of its three have answered."""
    profile = ExecutionProfile(
        load_balancing_policy=TokenAwarePolicy(DCAwareRoundRobinPolicy(local_dc=region), shuffle_replicas=True),
        consistency_level=ConsistencyLevel.LOCAL_QUORUM,
        request_timeout=5,
```

That's two of the three at home. The other three get the write as well, at the same moment, but nobody waits for them. At home everything from F4.2 holds. In the other region, you may see a sighting a moment later. For the question "have we seen this before?" that's a good deal.

## Break it: the line

For a decision it isn't. `IF NOT EXISTS` also has a local version, `LOCAL_SERIAL`, and it's tempting, because it's faster. `lab/regions.py` lets both regions decide about the same address at the same time. Who hears a "yes"? First with a line that's fine, then with a broken one:

```text
$ python -m lab.regions
who hears yes?                        nobody       one       both
line fine, LOCAL_SERIAL                    0        70        130
line fine, SERIAL                          0       200          0
line broken, LOCAL_SERIAL                  0         0         20
line broken, SERIAL                       20         0          0

Sightings while the line is broken:
  north: 100 confirmed in 0.6 s
  south: 100 confirmed in 1.2 s
  north knows 100 from the north and 0 from the south
  south knows 0 from the north and 100 from the south

The line is back. After 21 s:
  north knows 100 from the north and 100 from the south
  south knows 100 from the north and 100 from the south
```

Look at the first line of the table. **Nothing is broken there**, and still both hear a "yes" most of the time. Each region has a majority of its own, and the two majorities have no server in common. So both are right, in their own world. Later the last write wins, and one of the two decisions is gone, though somebody was told that it counts.

With `SERIAL`, there's one majority, four of six, and there can't be two of those. The price is in the last line of the table: with a broken line, **nobody** gets to decide. That isn't a weakness of Cassandra. It can't be any other way. If two sides can't hear each other, then either both may decide, and they can contradict each other, or not both may. This is known as the **CAP theorem**, and now you've measured it.

In the lower part you see the other choice. Both regions go on collecting, and neither knows anything of the other. After the line is back, hints bring everything across. That's fine, because two sightings never contradict each other. They're only added. And totals as in F4.3, one row for each program, can be added up as well.

So it's not a question of "available or consistent" for a whole database. It's a question for **each kind of data**:

| | While the line is broken | Why |
|---|---|---|
| Sightings, totals | both go on | they can be put together later |
| Decisions | nobody decides | two answers would be worse than none |
| Reading decisions | what this side knows, and it says so | an old answer with a warning helps more than none |

The third line looks like this in the program:

```python
    found = verdicts.history(session, indicator)
except spool.NOT_CONFIRMED:
    print("The regions can't reach each other. As far as this one knows:")
    found = verdicts.as_far_as_we_know(session, indicator)
```

```text
$ python -m pyregrid decide 203.0.113.9 harmless jon "our own scanner" 1
not written: too few servers to decide. Try again when the regions can reach each other.
$ PYREGRID_REGION=south python -m pyregrid verdict 203.0.113.9
The regions can't reach each other. As far as this one knows:
  1  2026-12-24 22:34  malicious  mira    40 logins
```

> [!TIP]
> If you have to be able to decide even without one of the regions, you need a third one, as small as you like. Then one side can always make a majority together with it. MongoDB does the same with its members, and that's why the best number of regions is three.

## Step 3: when your own region is gone

A program in the north asks servers in the north. If they're all gone, it could sit there and wait. Or it moves:

```python
def connect(region: str | None = None, keyspace: str | None = KEYSPACE) -> Session:
    """At home. If home doesn't answer, in the other region, and then the newest rows may be missing there."""
    for place in [region] if region else sorted(REGIONS, key=lambda name: name != HOME):
        there = cluster(place)
        try:
            session = there.connect(keyspace)
            if keyspace:
                session.execute("SELECT day FROM days WHERE indicator = 'is a majority there?'")
            return session
        except (NoHostAvailable, RequestExecutionException, OperationTimedOut) as problem:
            there.shutdown()
            last = problem
    raise last
```

```text
$ docker compose ps -a --format '{{.Service}} {{.State}}'
north1 exited
north2 exited
north3 exited
south1 running
south2 running
south3 running
$ python -m pyregrid when 203.0.113.9 2>/dev/null | tail -1
seen 1046 times by collectors
```

What's the price? What the north confirmed in its last moments may not have arrived in the south. It isn't lost, it's on the disks in the north, but you don't see it until they're back. So look at which rows a region that you move to may be lacking, **before** it's the day for it. Here it's sightings of a few moments, and nobody makes a wrong decision because of them.

Also, `connect` doesn't only look whether somebody is there. It asks a real question at `LOCAL_QUORUM`. A region with one server out of three takes connections, and then it can't answer anything.

```text
$ python -m unittest 2>&1 | tail -3
Ran 18 tests in 28.212s

OK
```

## Practice

**1.** `connect` decides once, at the start. What happens to a collector that's been running for days when its region goes down? And why not simply move back and forth all the time?

:::answer
Its writes fail, everything goes to the spool, and nothing is lost, only late. It could make a new connection after a minute of failures. But don't let it be too quick, neither there nor back. If all programs move at the first hiccup, the other region gets twice the load at the very moment when something is wrong anyway. Then it goes down, too.
:::

**2.** For a week, the line between the regions is so bad that hints are thrown away. How do you notice, and what do you do?

:::answer
After three hours, no more hints are written, so the regions differ, and nobody sees an error. Watch the hints that are waiting and those that were dropped (`nodetool tpstats` shows dropped messages), and how long the line was down. Afterwards, run a full repair over both regions. As this has to be done within `gc_grace_seconds`, you have three days left.
:::

**3.** Mira works in the north and Jon in the south. Both only look at addresses of their own region. Do they still need `SERIAL`?

:::answer
If you can rely on it that each address belongs to **one** region, then decisions about it may be made there with `LOCAL_SERIAL`, and they work with a broken line, too. That's a good design, and it's called a *home region*. But the program has to enforce it, for example with the region as a column that's checked, not a rule on a wiki page. As soon as somebody helps out in the other region, you have two winners.
:::

## The files

:::solution compose.yml
```yaml
x-settings: &settings
  CASSANDRA_CLUSTER_NAME: pyregrid
  CASSANDRA_SEEDS: 10.77.0.11
  CASSANDRA_ENDPOINT_SNITCH: GossipingPropertyFileSnitch
  CASSANDRA_BROADCAST_RPC_ADDRESS: 127.0.0.1
  CASSANDRA_DC: north
  MAX_HEAP_SIZE: 512M # much too little for real work, and enough for three servers on one computer
  HEAP_NEWSIZE: 128M
x-server: &server
  image: cassandra:5
  init: true
  cap_add: [NET_ADMIN] # so that F4.5 can cut the line between two regions
  volumes: ["./servers:/servers:ro"]
  healthcheck: # often while it starts, and then once a minute, because each look starts a small Java of its own
    test: nodetool info | grep -q "Native Transport active.*true"
    start_period: 3m
    start_interval: 5s
    interval: 60s
    timeout: 20s
services:
  north1:
    <<: *server
    command: sh /servers/start.sh 9141 -9223372036854775808
    environment: { <<: *settings, CASSANDRA_RACK: a }
    ports: ["127.0.0.1:9141:9141"]
    networks: { grid: { ipv4_address: 10.77.0.11 } }
  north2:
    <<: *server
    command: sh /servers/start.sh 9142 -3074457345618258603
    environment: { <<: *settings, CASSANDRA_RACK: b }
    ports: ["127.0.0.1:9142:9142"]
    networks: { grid: { ipv4_address: 10.77.0.12 } }
  north3:
    <<: *server
    command: sh /servers/start.sh 9143 3074457345618258602
    environment: { <<: *settings, CASSANDRA_RACK: c }
    ports: ["127.0.0.1:9143:9143"]
    networks: { grid: { ipv4_address: 10.77.0.13 } }
  south1:
    <<: *server
    command: sh /servers/start.sh 9144 -9223372036854775708
    environment: { <<: *settings, CASSANDRA_DC: south, CASSANDRA_RACK: a }
    ports: ["127.0.0.1:9144:9144"]
    networks: { grid: { ipv4_address: 10.77.0.21 } }
  south2:
    <<: *server
    command: sh /servers/start.sh 9145 -3074457345618258503
    environment: { <<: *settings, CASSANDRA_DC: south, CASSANDRA_RACK: b }
    ports: ["127.0.0.1:9145:9145"]
    networks: { grid: { ipv4_address: 10.77.0.22 } }
  south3:
    <<: *server
    command: sh /servers/start.sh 9146 3074457345618258702
    environment: { <<: *settings, CASSANDRA_DC: south, CASSANDRA_RACK: c }
    ports: ["127.0.0.1:9146:9146"]
    networks: { grid: { ipv4_address: 10.77.0.23 } }
networks:
  grid: { ipam: { config: [{ subnet: 10.77.0.0/24 }] } }
```
:::

:::solution pyregrid/__main__.py
```python
"""python -m pyregrid COMMAND

deploy                               make the tables
saw INDICATOR SENSOR EVENT [NOTE]    write down what a sensor has seen, just now
collect SENSOR                       read sightings from standard input, one JSON object in each line
send                                 send again what the servers couldn't confirm
when INDICATOR                       when was this seen last, and by whom?
sensor NAME                          what has this sensor seen in this hour?
verdict INDICATOR                    what do we think of it, and since when?
decide INDICATOR VERDICT WHO WHY AFTER
                                     AFTER is the version that you have seen (0 if there's none)
forget INDICATOR                     delete everything about it
sweep                                delete again what has arrived late (run it every hour)
"""

import sys
from datetime import UTC, datetime

from cassandra import Unavailable

from . import sightings, spool, verdicts
from .collect import collect
from .db import connect, deploy
from .forget import forget, sweep
from .sightings import Sighting
from .totals import total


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
        case ["collect", sensor]:
            print("{} confirmed, {} kept in spool/".format(*collect(connect(), sensor, sys.stdin)))
        case ["send"]:
            print(spool.send(connect()), "sent")
        case ["when", indicator]:
            session = connect()
            for one in sightings.latest(session, indicator):
                show(one)
            print("seen", total(session, indicator), "times by collectors")
        case ["sensor", name]:
            for one in sightings.of_sensor(connect(), name, now):
                show(one)
        case ["verdict", indicator]:
            session = connect()
            try:
                found = verdicts.history(session, indicator)
            except spool.NOT_CONFIRMED:
                print("The regions can't reach each other. As far as this one knows:")
                found = verdicts.as_far_as_we_know(session, indicator)
            for v in found:
                print(f"{v.version:>3}  {v.at:%Y-%m-%d %H:%M}  {v.verdict:<11}{v.who:<8}{v.why}")
        case ["decide", indicator, verdict, who, why, after]:
            try:
                print("version", verdicts.decide(connect(), indicator, verdict, who, why, int(after)).version)
            except verdicts.Overtaken as other:
                sys.exit(f"not written: {other}")
            except Unavailable:
                sys.exit("not written: too few servers to decide. Try again when the regions can reach each other.")
        case ["forget", indicator]:
            print(forget(connect(), indicator), "sightings deleted")
        case ["sweep"]:
            print(sweep(connect()), "late sightings deleted")
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution pyregrid/db.py
```python
"""The connection, the prepared statements, and the schema."""

import os
from functools import cache
from pathlib import Path

from cassandra import ConsistencyLevel, OperationTimedOut, RequestExecutionException
from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile, NoHostAvailable, Session
from cassandra.policies import DCAwareRoundRobinPolicy, TokenAwarePolicy
from cassandra.query import PreparedStatement

REGIONS = ("north", "south")
HOME = os.environ.get("PYREGRID_REGION", "north")  # where this program runs
SERVERS = os.environ.get("PYREGRID_SERVERS", " ".join(f"127.0.0.1:{port}" for port in range(9141, 9147)))
KEYSPACE = os.environ.get("PYREGRID_KEYSPACE", "pyregrid")
SCHEMA = Path(__file__).parent.parent / "schema"


def cluster(region: str) -> Cluster:
    """Only asks servers in this region, and is content when two of its three have answered."""
    profile = ExecutionProfile(
        load_balancing_policy=TokenAwarePolicy(DCAwareRoundRobinPolicy(local_dc=region), shuffle_replicas=True),
        consistency_level=ConsistencyLevel.LOCAL_QUORUM,
        request_timeout=5,
    )
    places = [(host, int(port)) for host, port in (place.split(":") for place in SERVERS.split())]
    # Version 5 of the protocol has an error that this driver doesn't know by name (F4.3).
    return Cluster(places, execution_profiles={EXEC_PROFILE_DEFAULT: profile}, protocol_version=4)


def connect(region: str | None = None, keyspace: str | None = KEYSPACE) -> Session:
    """At home. If home doesn't answer, in the other region, and then the newest rows may be missing there."""
    for place in [region] if region else sorted(REGIONS, key=lambda name: name != HOME):
        there = cluster(place)
        try:
            session = there.connect(keyspace)
            if keyspace:
                session.execute("SELECT day FROM days WHERE indicator = 'is a majority there?'")
            return session
        except (NoHostAvailable, RequestExecutionException, OperationTimedOut) as problem:
            there.shutdown()
            last = problem
    raise last


def deploy(keyspace: str = KEYSPACE) -> None:
    session = connect(keyspace=None)
    copies = "{'class': 'NetworkTopologyStrategy', 'north': 3, 'south': 3}"
    session.execute(f"CREATE KEYSPACE IF NOT EXISTS {keyspace} WITH replication = {copies}", timeout=30)
    session.execute(f"ALTER KEYSPACE {keyspace} WITH replication = {copies}", timeout=30)
    session.set_keyspace(keyspace)
    for file in sorted(SCHEMA.glob("*.cql")):
        lines = [line for line in file.read_text().splitlines() if not line.startswith("--")]
        for statement in filter(str.strip, "\n".join(lines).split(";")):
            session.execute(statement, timeout=30)
    session.cluster.shutdown()


@cache
def prepared(session: Session, text: str) -> PreparedStatement:
    """The servers read each statement once, and the driver learns which part of it is the partition."""
    return session.prepare(text)
```
:::

:::solution pyregrid/verdicts.py
```python
"""What we think of an address. Two people must never decide the same thing at the same time without noticing."""

import random
import time
from datetime import UTC, datetime
from typing import NamedTuple
from uuid import UUID, uuid4

from cassandra import ConsistencyLevel, ReadTimeout, WriteTimeout
from cassandra.cluster import ResultSet, Session
from cassandra.query import BoundStatement

from .db import prepared

EVERYWHERE = ConsistencyLevel.SERIAL  # a majority of all servers. LOCAL_SERIAL would let each region decide alone.


class Verdict(NamedTuple):
    version: int
    verdict: str
    who: str
    why: str
    at: datetime
    change: UUID


class Overtaken(Exception):
    """Somebody else has decided in the meantime. `now` is what they said."""

    def __init__(self, now: Verdict):
        super().__init__(f"{now.who} has decided in the meantime: {now.verdict}")
        self.now = now


def ask(session: Session, text: str, values: list, tries: int = 8) -> ResultSet:
    """When many people want the same row, a question can fail because the others were in the way. Then ask again.

    Only for questions that may be asked twice! For an INSERT, that means: look whose row it is.
    """
    question: BoundStatement = prepared(session, text).bind(values)
    if text.startswith("SELECT"):
        question.consistency_level = EVERYWHERE
    else:
        question.serial_consistency_level = EVERYWHERE
    while True:
        tries -= 1
        try:
            return session.execute(question)
        except (WriteTimeout, ReadTimeout):  # it may be there or not
            if not tries:
                raise
            time.sleep(random.uniform(0, 0.1))  # not all at the same moment again


def history(session: Session, indicator: str, count: int = 20) -> list[Verdict]:
    """The newest first. SERIAL also completes a decision that somebody has begun and not finished."""
    text = "SELECT version, verdict, who, why, at, change FROM verdicts WHERE indicator = ? LIMIT ?"
    return [Verdict(*row) for row in ask(session, text, [indicator, count])]


def as_far_as_we_know(session: Session, indicator: str, count: int = 20) -> list[Verdict]:
    """When the other region can't be reached: what this one has heard of. There may be something newer over there."""
    text = "SELECT version, verdict, who, why, at, change FROM verdicts WHERE indicator = ? LIMIT ?"
    return [Verdict(*row) for row in session.execute(prepared(session, text), [indicator, count])]


def decide(session: Session, indicator: str, verdict: str, who: str, why: str, after: int) -> Verdict:
    """`after` is the version you've seen, or 0 if there was none. If there's a newer one by now, look at it first."""
    mine = Verdict(after + 1, verdict, who, why, datetime.now(UTC), uuid4())
    text = "INSERT INTO verdicts (indicator, version, verdict, who, why, at, change) VALUES (?, ?, ?, ?, ?, ?, ?)"
    answer = ask(session, text + " IF NOT EXISTS", [indicator, *mine]).one()
    if answer.applied or answer.change == mine.change:  # ours already, from a try whose answer got lost
        return mine
    raise Overtaken(history(session, indicator, 1)[0])
```
:::

:::solution tests/test_regions.py
```python
from unittest.mock import patch

from pyregrid import db
from pyregrid.verdicts import as_far_as_we_know, decide, history

from .base import Case


class Regions(Case):
    def test_when_home_is_gone_the_other_region_answers(self):
        with patch.object(db, "HOME", "atlantis"), patch.object(db, "REGIONS", ("south", "atlantis")):
            session = db.connect()
        self.addCleanup(session.cluster.shutdown)
        self.assertEqual({host.datacenter for host in session.get_pool_state()}, {"south"})

    def test_a_decision_from_the_north_counts_in_the_south(self):
        south = db.connect("south")
        self.addCleanup(south.cluster.shutdown)
        first = decide(self.session, self.mine, "suspicious", "mira", "", 0)
        self.assertEqual(history(south, self.mine)[0].change, first.change)
        second = decide(south, self.mine, "harmless", "jon", "", first.version)
        self.assertEqual(history(self.session, self.mine)[0].change, second.change)
        self.assertLessEqual(len(as_far_as_we_know(self.session, self.mine)), 2)
```
:::

:::solution lab/regions.py
```python
"""python -m lab.regions: the line between the two regions breaks. What still works, and what does each one know?"""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from unittest.mock import patch
from uuid import uuid4

from cassandra import ConsistencyLevel
from cassandra.cluster import Session

from pyregrid import verdicts
from pyregrid.db import REGIONS, connect
from pyregrid.sightings import Sighting, add, latest
from pyregrid.spool import NOT_CONFIRMED

from .servers import SOUTH, cut, heal, wait_until

COUNT, RUN = 100, uuid4().hex[:8]


def write(session: Session, region: str) -> str:
    done, start = 0, time.monotonic()
    for n in range(COUNT):
        add(session, Sighting(f"{RUN}/{region}/{n}", datetime.now(UTC), region, f"e{n}"))
        done += 1
    return f"{done} confirmed in {time.monotonic() - start:.1f} s"


def known(session: Session, region: str) -> int:
    return sum(len(latest(session, f"{RUN}/{region}/{n}")) for n in range(COUNT))


def both_decide(sessions: dict[str, Session], level: int, count: int) -> str:
    """Each time, both regions want to write version 1. Who hears "yes"?"""

    def one(region: str, name: str) -> bool:
        try:
            return bool(verdicts.decide(sessions[region], name, "malicious", region, "", 0))
        except (verdicts.Overtaken, *NOT_CONFIRMED):
            return False

    winners = [0, 0, 0]
    with patch.object(verdicts, "EVERYWHERE", level), ThreadPoolExecutor(2) as pool:
        for _ in range(count):
            name = str(uuid4())
            winners[sum(pool.map(one, REGIONS, [name] * 2))] += 1
    return f"{winners[0]:>10}{winners[1]:>10}{winners[2]:>11}"


def main() -> None:
    sessions = {region: connect(region) for region in REGIONS}
    print(f"{'who hears yes?':<34}{'nobody':>10}{'one':>10}{'both':>11}")
    print(f"{'line fine, LOCAL_SERIAL':<34}{both_decide(sessions, ConsistencyLevel.LOCAL_SERIAL, 200)}")
    print(f"{'line fine, SERIAL':<34}{both_decide(sessions, ConsistencyLevel.SERIAL, 200)}")
    cut(*SOUTH)
    try:
        for a, b in [("north1", "south1"), ("north2", "south3"), ("south2", "north3")]:
            wait_until(a, b, up=False)
        time.sleep(3)
        print(f"{'line broken, LOCAL_SERIAL':<34}{both_decide(sessions, ConsistencyLevel.LOCAL_SERIAL, 20)}")
        print(f"{'line broken, SERIAL':<34}{both_decide(sessions, ConsistencyLevel.SERIAL, 20)}")
        print("\nSightings while the line is broken:")
        for region in REGIONS:
            print(f"  {region}: {write(sessions[region], region)}")
        for region in REGIONS:
            print(f"  {region} knows", " and ".join(f"{known(sessions[region], r)} from the {r}" for r in REGIONS))
    finally:
        heal(*SOUTH)
    wait_until("north1", "south1", up=True)
    start = time.monotonic()
    while sum(known(sessions[a], b) for a in REGIONS for b in REGIONS) < 4 * COUNT and time.monotonic() - start < 90:
        time.sleep(0.5)
    print(f"\nThe line is back. After {time.monotonic() - start:.0f} s:")
    for region in REGIONS:
        print(f"  {region} knows", " and ".join(f"{known(sessions[region], r)} from the {r}" for r in REGIONS))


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

ADDRESS = {f"north{n}": f"10.77.0.1{n}" for n in (1, 2, 3)} | {f"south{n}": f"10.77.0.2{n}" for n in (1, 2, 3)}
SOUTH = ("south1", "south2", "south3")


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
> - What does a new region answer before `rebuild`, and why is that dangerous?
> - Why do two regions with `LOCAL_SERIAL` both hear a "yes"?
> - Which data may be written on both sides of a broken line?
> - What does the program tell people when it can't know the newest state?

## Checkpoint

You've decided for each kind of data what may be old, and what must never be said twice. Those are promises. In [F4.6](/tracks/nosql-full-scale/f4-6-the-storm) they're written down, and then servers freeze, die, and lose each other, while a judge takes notes.
