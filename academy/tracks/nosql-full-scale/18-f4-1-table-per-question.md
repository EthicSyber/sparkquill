---
title: "F4.1: A table for each question"
group: "Level 4: Expert (pyregrid)"
summary: Start a cluster of three Cassandra servers, learn how a row finds its place, and see what happens to a table when its key is chosen badly.
decks: [nosql]
labs: [linux-networking]
tags: [nosql, cassandra, python]
---
## What you'll build

An address turns up in an alert. The first question is always the same: **have we seen this before?** When, and where? To answer it, somebody has to keep everything that all sensors have ever seen, millions of rows a day, and find a handful of them at once. And it must never be closed. If the memory is gone, everybody works blind.

That's **pyregrid**. It runs on Cassandra, first on three servers, and from F4.5 on six in two regions, of which one can be cut off from the other.

```text
$ python -m pyregrid deploy
$ python -m pyregrid saw 203.0.113.9 gate-oslo e1 "port scan"
$ python -m pyregrid saw 203.0.113.9 gate-lyon e1 "login, 40 tries"
$ python -m pyregrid saw 2001:db8::77 gate-oslo e2 "port scan"
$ python -m pyregrid when 203.0.113.9
2026-12-24 22:23  203.0.113.9       gate-lyon   login, 40 tries
2026-12-24 22:23  203.0.113.9       gate-oslo   port scan
$ python -m pyregrid sensor gate-oslo
2026-12-24 22:23  2001:db8::77      gate-oslo   port scan
2026-12-24 22:23  203.0.113.9       gate-oslo   port scan
```

## What you'll learn

- How a row finds its servers, without anybody keeping a list
- **Partitions** and the order inside of them
- To begin with the questions and not with the data
- What a badly chosen key costs, measured

## Step 1: three servers

You need Docker with about 3 GB of memory for this lesson, and about 6 GB from F4.5 on.

```text
$ docker compose up -d --wait 2>&1 | tail -3
 Container pyregrid-north2-1 Healthy
 Container pyregrid-north3-1 Healthy
 Container pyregrid-north1-1 Healthy
$ docker compose exec north1 nodetool status | tail -5
--  Address     Load        Tokens  Owns (effective)  Host ID                               Rack
UN  10.77.0.11  85.84 KiB   1       100.0%            03ac1885-e0c0-40f4-a3f3-ca125581b7df  a
UN  10.77.0.13  115.34 KiB  1       100.0%            849d2121-8270-4501-b1c7-607eee3426b4  c
UN  10.77.0.12  96.47 KiB   1       100.0%            6e983b19-a12e-4549-9d5c-83a88b766d08  b
```

`UN` means *up* and *normal*. There's no primary here, and that's the big difference to MongoDB and to Redis. All three are the same. You can send any question to any of them. The one that you've asked finds out who has the answer, and for this one question it's the **coordinator**.

Two things in `compose.yml` are only there because everything runs on one computer: each server has its own port, and only half a gigabyte of memory. `servers/start.sh` is an ordinary shell script for the settings that the image doesn't offer as variables.

## Step 2: how a row finds its place

Cassandra turns the key of a row into a number, its **token**. All possible numbers form a ring, and each server owns a part of it. A copy goes to the server that owns the token, and two more to the next ones in other racks. So whoever knows the key can work out where the row is. Nobody has to look it up, and nobody has to keep a list.

You know the idea from F2.6: there it was `CRC16(name) % 16384`. And inside of each server is what you built in level 3: a log, a table in memory, sorted files, Bloom filters, merging. That's an LSM engine, as peatbed is one.

From this follows the most important rule. **To read something, you have to know its key.** Without it, the only way is to ask all servers for everything.

## Step 3: begin with the questions

In MongoDB, you made one document and then indexes for the questions. Here you go the other way. First write down the questions:

1. When was this address seen last, and by whom?
2. What has this sensor seen in this hour?

Then make **one table for each question**, with a key that is the question:

```sql
-- One table for each question. The part in double brackets is the partition: it decides which servers have the row.

-- When was this seen? The newest first.
CREATE TABLE IF NOT EXISTS by_indicator (
    indicator text,
    day date,
    at timestamp,
    sensor text,
    event text,
    note text,
    PRIMARY KEY ((indicator, day), at, sensor, event)
) WITH CLUSTERING ORDER BY (at DESC, sensor ASC, event ASC);

-- On which days was it seen at all?
CREATE TABLE IF NOT EXISTS days (
    indicator text,
    day date,
    PRIMARY KEY (indicator, day)
) WITH CLUSTERING ORDER BY (day DESC);

-- What has this sensor seen in this hour?
CREATE TABLE IF NOT EXISTS by_sensor (
    sensor text,
    hour timestamp,
    at timestamp,
    event text,
    indicator text,
    note text,
    PRIMARY KEY ((sensor, hour), at, event)
) WITH CLUSTERING ORDER BY (at DESC, event ASC);
```

It looks like SQL. It isn't. Read the `PRIMARY KEY` in two parts:

- The part in double brackets is the **partition**, here the address and the day. It decides about the servers. All rows of one partition are together, on the same three servers and next to each other in the file.
- What follows is the **order** inside of the partition. The newest comes first, so "the latest 20" means: go to the beginning and read 20 rows.

`sensor` and `event` are in the key for another reason. Two sensors can see the same address in the same millisecond. If the key were only the time, the second one would write over the first. In Cassandra an `INSERT` never complains that a row exists already. It just writes.

That has a good side, too: the same sighting written twice is still one row. You'll see in the next lesson how much that's worth.

> [!NOTE]
> The same thing is stored twice, and that's on purpose. Space is cheap, and a question that has to search is expensive. In a relational database, this would be a mistake.

## Step 4: write to all, read from one

```python
def add_async(session: Session, one: Sighting) -> list[ResponseFuture]:
    """Three writes that go out at the same time."""
    at = one.at.astimezone(UTC)
    by_indicator = "INSERT INTO by_indicator (indicator, day, at, sensor, event, note) VALUES (?, ?, ?, ?, ?, ?)"
    by_sensor = "INSERT INTO by_sensor (sensor, hour, at, event, indicator, note) VALUES (?, ?, ?, ?, ?, ?)"
    days = "INSERT INTO days (indicator, day) VALUES (?, ?)"
    changes = [
        (by_indicator, (one.indicator, at.date(), at, one.sensor, one.event, one.note)),
        (by_sensor, (one.sensor, hour_of(at), at, one.event, one.indicator, one.note)),
        (days, (one.indicator, at.date())),
    ]
    return [session.execute_async(prepared(session, text), values) for text, values in changes]
```

Three writes, sent at the same time. They aren't a transaction. If the program dies in between, one table may have the row and another one not. The cure is simple here: write it again. The whole of F4.2 is about that.

Reading goes backwards from day to day, until there's enough:

```python
def latest(session: Session, indicator: str, count: int = 20) -> list[Sighting]:
    """Go back day by day until there's enough."""
    found: list[Sighting] = []
    for (day,) in session.execute(prepared(session, "SELECT day FROM days WHERE indicator = ?"), [indicator]):
        found += of_day(session, indicator, day.date(), count - len(found))
        if len(found) >= count:
            break
    return found
```

Without `days`, the program would have to try each day, and for an address that nobody has ever seen, it'd do so until the end of time.

The connection knows the ring as well:

```python
def cluster(region: str = "north") -> Cluster:
    """Knows all servers after a moment, and asks one that has the row itself."""
    profile = ExecutionProfile(
        load_balancing_policy=TokenAwarePolicy(DCAwareRoundRobinPolicy(local_dc=region), shuffle_replicas=True),
        consistency_level=ConsistencyLevel.QUORUM,
        request_timeout=5,
    )
    places = [(host, int(port)) for host, port in (place.split(":") for place in SERVERS.split())]
    # Version 5 of the protocol has an error that this driver doesn't know by name (you'll meet it in F4.3).
    return Cluster(places, execution_profiles={EXEC_PROFILE_DEFAULT: profile}, protocol_version=4)
```

`TokenAwarePolicy` works out the token in the program and asks a server that has the row itself. That saves a trip. For this the statement has to be **prepared**: only then does the driver know which of the values is the key. (`QUORUM` is the subject of the next lesson.)

## Break it: the wrong key

Why not simply `PRIMARY KEY (indicator, at)`? Then you wouldn't need days, nor a table for them. Here are 60,000 invented sightings from 20 days. One address scans everybody and is behind every third of them, as it is in real life:

```text
$ python -m lab.shapes
the partition         how many  rows in the largest  after a year
(indicator)             17,313               20,019       365,346
(day)                       21                3,129      the same
(indicator, day)        38,150                1,055      the same
(sensor, hour)          22,005                   11      the same

rows     found   ALLOW FILTERING   a table of its own
20,000       0           20.3 ms               9.5 ms
40,000       2           35.7 ms               5.8 ms
60,000       2           66.2 ms               4.8 ms
```

**The first table** shows how the rows would be divided with four different keys.

With the address alone, the scanner has 20,019 rows in one partition after 20 days, and it grows for as long as it scans. A partition is never divided. It lives on its three servers, however many you buy. It has to fit on their disks, and it's merged and repaired in one piece. The usual advice is to stay below 100 MB. A table like this works for months, and then it doesn't.

With the day alone, the partitions have an end, but look at **where** the work is: everything that all sensors write today goes into one partition, to the same three servers. The other ones have a holiday, and tomorrow it's the turn of the next three.

Address and day together have an end, **and** they're spread over many keys.

**The second table** asks for the hour of one sensor in the table that's made for addresses. Cassandra refuses that at first, and tells you which words would make it do so: `ALLOW FILTERING`. That means "read everything, and throw away what doesn't fit". It gets slower with each row that somebody adds. The table of its own takes the same time, always. At 60,000 rows you can still live with the difference. With a thousand million rows, one of them is a few milliseconds, and the other one is a question that takes the cluster down.

> [!PITFALL]
> `ALLOW FILTERING` works in every test, because in tests, tables are small. If Cassandra asks for it, it's telling you that a table is missing.

```text
$ python -m unittest 2>&1 | tail -3
Ran 4 tests in 5.002s

OK
```

## Practice

**1.** A third question comes up: "which **different** addresses did gate-oslo see today?" Which table do you make?

:::solution
```sql
CREATE TABLE IF NOT EXISTS of_sensor_day (
    sensor text,
    day date,
    indicator text,
    PRIMARY KEY ((sensor, day), indicator)
);
```

The address is part of the key, so each of them is there once, however often it's written. The partition has as many rows as there are different addresses in a day. If a sensor sees millions of them, put a number from 0 to 15 into the partition as well, made from the address, and ask for all sixteen at the same time.
:::

**2.** For each sighting, the program also writes a row into `days`, though it's nearly always there already. Is that a waste?

:::answer
It's a third of all writes, so it's worth a thought. The program could remember which pairs it has written today and leave out the rest. What it must not do is ask the database first. A read costs more than the write that it saves. If it forgets what it knows after a restart, no harm is done: it just writes them once more.
:::

**3.** Why does `PRIMARY KEY ((sensor, hour), at, event)` not need the `indicator`?

:::answer
Because `event` is the sensor's own number for what it saw, and one event has one address. So sensor, time and event say exactly which one it is. In `by_indicator` it's the other way round, there the sensor has to be in the key: two sensors may both have an event `e1`, as in the example at the top.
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
networks:
  grid: { ipam: { config: [{ subnet: 10.77.0.0/24 }] } }
```
:::

:::solution requirements.txt
```text
cassandra-driver>=3.29
```
:::

:::solution .gitignore
```text
__pycache__/
*.log
```
:::

:::solution servers/start.sh
```bash
#!/bin/sh
# Starts one Cassandra server: start.sh PORT TOKEN
# All of them are 127.0.0.1 for programs on your computer, each with its own port. To each other, they have real
# addresses. The token says where the server's part of the ring begins. In a new cluster, nobody has any data to hand
# over, so all of them may start at the same time (auto_bootstrap: false).
settings=/etc/cassandra/cassandra.yaml
if ! grep -q "^auto_bootstrap" $settings; then
  sed -i "s/^native_transport_port:.*/native_transport_port: $1/; s/^num_tokens:.*/num_tokens: 1/" $settings
  printf 'initial_token: "%s"\nauto_bootstrap: false\n' "$2" >> $settings
fi
exec docker-entrypoint.sh cassandra -f
```
:::

:::solution schema/001-sightings.cql
```sql
-- One table for each question. The part in double brackets is the partition: it decides which servers have the row.

-- When was this seen? The newest first.
CREATE TABLE IF NOT EXISTS by_indicator (
    indicator text,
    day date,
    at timestamp,
    sensor text,
    event text,
    note text,
    PRIMARY KEY ((indicator, day), at, sensor, event)
) WITH CLUSTERING ORDER BY (at DESC, sensor ASC, event ASC);

-- On which days was it seen at all?
CREATE TABLE IF NOT EXISTS days (
    indicator text,
    day date,
    PRIMARY KEY (indicator, day)
) WITH CLUSTERING ORDER BY (day DESC);

-- What has this sensor seen in this hour?
CREATE TABLE IF NOT EXISTS by_sensor (
    sensor text,
    hour timestamp,
    at timestamp,
    event text,
    indicator text,
    note text,
    PRIMARY KEY ((sensor, hour), at, event)
) WITH CLUSTERING ORDER BY (at DESC, event ASC);
```
:::

`pyregrid/__init__.py` is empty.

:::solution pyregrid/__main__.py
```python
"""python -m pyregrid COMMAND

deploy                               make the tables
saw INDICATOR SENSOR EVENT [NOTE]    write down what a sensor has seen, just now
when INDICATOR                       when was this seen last, and by whom?
sensor NAME                          what has this sensor seen in this hour?
"""

import sys
from datetime import UTC, datetime

from . import sightings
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
            sightings.add(connect(), Sighting(indicator, now, sensor, event, *note))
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

:::solution pyregrid/db.py
```python
"""The connection, the prepared statements, and the schema."""

import os
from functools import cache
from pathlib import Path

from cassandra import ConsistencyLevel
from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile, Session
from cassandra.policies import DCAwareRoundRobinPolicy, TokenAwarePolicy
from cassandra.query import PreparedStatement

SERVERS = os.environ.get("PYREGRID_SERVERS", "127.0.0.1:9141 127.0.0.1:9142 127.0.0.1:9143")
KEYSPACE = os.environ.get("PYREGRID_KEYSPACE", "pyregrid")
SCHEMA = Path(__file__).parent.parent / "schema"


def cluster(region: str = "north") -> Cluster:
    """Knows all servers after a moment, and asks one that has the row itself."""
    profile = ExecutionProfile(
        load_balancing_policy=TokenAwarePolicy(DCAwareRoundRobinPolicy(local_dc=region), shuffle_replicas=True),
        consistency_level=ConsistencyLevel.QUORUM,
        request_timeout=5,
    )
    places = [(host, int(port)) for host, port in (place.split(":") for place in SERVERS.split())]
    # Version 5 of the protocol has an error that this driver doesn't know by name (you'll meet it in F4.3).
    return Cluster(places, execution_profiles={EXEC_PROFILE_DEFAULT: profile}, protocol_version=4)


def connect(region: str = "north", keyspace: str | None = KEYSPACE) -> Session:
    return cluster(region).connect(keyspace)


def deploy(keyspace: str = KEYSPACE) -> None:
    session = connect(keyspace=None)
    session.execute(
        f"CREATE KEYSPACE IF NOT EXISTS {keyspace} WITH replication = {{'class': 'NetworkTopologyStrategy', 'north': 3}}"
    )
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

:::solution pyregrid/sightings.py
```python
"""What was seen, when, and by whom."""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import NamedTuple

from cassandra.cluster import ResponseFuture, Session

from .db import prepared


class Sighting(NamedTuple):
    indicator: str  # an address, a domain, the fingerprint of a file
    at: datetime
    sensor: str
    event: str  # the sensor's own number for it, so that the same event is always the same row
    note: str = ""


def hour_of(at: datetime) -> datetime:
    return at.replace(minute=0, second=0, microsecond=0)


def add_async(session: Session, one: Sighting) -> list[ResponseFuture]:
    """Three writes that go out at the same time."""
    at = one.at.astimezone(UTC)
    by_indicator = "INSERT INTO by_indicator (indicator, day, at, sensor, event, note) VALUES (?, ?, ?, ?, ?, ?)"
    by_sensor = "INSERT INTO by_sensor (sensor, hour, at, event, indicator, note) VALUES (?, ?, ?, ?, ?, ?)"
    days = "INSERT INTO days (indicator, day) VALUES (?, ?)"
    changes = [
        (by_indicator, (one.indicator, at.date(), at, one.sensor, one.event, one.note)),
        (by_sensor, (one.sensor, hour_of(at), at, one.event, one.indicator, one.note)),
        (days, (one.indicator, at.date())),
    ]
    return [session.execute_async(prepared(session, text), values) for text, values in changes]


def add(session: Session, one: Sighting) -> None:
    """If this fails, some of the tables may have it. Do it again: the same row is written over itself."""
    for answer in add_async(session, one):
        answer.result()


def latest(session: Session, indicator: str, count: int = 20) -> list[Sighting]:
    """Go back day by day until there's enough."""
    found: list[Sighting] = []
    for (day,) in session.execute(prepared(session, "SELECT day FROM days WHERE indicator = ?"), [indicator]):
        found += of_day(session, indicator, day.date(), count - len(found))
        if len(found) >= count:
            break
    return found


def of_day(session: Session, indicator: str, day: date, count: int) -> Iterator[Sighting]:
    text = "SELECT at, sensor, event, note FROM by_indicator WHERE indicator = ? AND day = ? LIMIT ?"
    for at, sensor, event, note in session.execute(prepared(session, text), [indicator, day, count]):
        yield Sighting(indicator, at.replace(tzinfo=UTC), sensor, event, note)


def of_sensor(session: Session, sensor: str, hour: datetime) -> Iterator[Sighting]:
    text = "SELECT indicator, at, event, note FROM by_sensor WHERE sensor = ? AND hour = ?"
    for indicator, at, event, note in session.execute(prepared(session, text), [sensor, hour_of(hour.astimezone(UTC))]):
        yield Sighting(indicator, at.replace(tzinfo=UTC), sensor, event, note)
```
:::

:::solution tests/__init__.py
```python
import os

os.environ["PYREGRID_KEYSPACE"] = "pyregrid_test"  # here, because this file runs before anything of ours is loaded
```
:::

:::solution tests/base.py
```python
import unittest
from uuid import uuid4

from pyregrid.db import connect, deploy


class Case(unittest.TestCase):
    """All tests share the tables. Each one gets a name of its own to put in front of its keys, which is much faster."""

    @classmethod
    def setUpClass(cls):
        deploy()
        cls.session = connect()
        cls.addClassCleanup(cls.session.cluster.shutdown)

    def setUp(self):
        self.mine = uuid4().hex[:8]
```
:::

:::solution tests/test_sightings.py
```python
from datetime import UTC, datetime, timedelta

from pyregrid.sightings import Sighting, add, latest, of_sensor

from .base import Case

NOON = datetime(2026, 12, 24, 12, 0, tzinfo=UTC)


class Sightings(Case):
    def saw(self, at: datetime, event: str, what: str = "ip", sensor: str = "s") -> Sighting:
        one = Sighting(f"{self.mine}/{what}", at, f"{self.mine}/{sensor}", event)
        add(self.session, one)
        return one

    def test_the_newest_first_over_many_days(self):
        made = [self.saw(NOON - timedelta(days=n // 3, minutes=n), f"e{n}") for n in range(12)]
        self.saw(NOON, "other", what="another ip")
        self.assertEqual(latest(self.session, f"{self.mine}/ip"), made)
        self.assertEqual(latest(self.session, f"{self.mine}/ip", 5), made[:5])
        self.assertEqual(latest(self.session, f"{self.mine}/nothing"), [])

    def test_the_same_event_twice_is_one_row(self):
        one = self.saw(NOON, "e1")
        self.saw(NOON, "e1")
        self.assertEqual(latest(self.session, one.indicator), [one])

    def test_two_events_in_the_same_moment_are_two(self):
        self.saw(NOON, "e1")
        self.saw(NOON, "e2")
        self.saw(NOON, "e1", sensor="t")
        self.assertEqual(len(latest(self.session, f"{self.mine}/ip")), 3)

    def test_one_hour_of_a_sensor(self):
        self.saw(NOON - timedelta(seconds=1), "before")
        made = [self.saw(NOON + timedelta(minutes=n), f"e{n}", what=f"ip{n}") for n in (59, 30, 0)]
        self.saw(NOON + timedelta(hours=1), "after")
        self.assertEqual(list(of_sensor(self.session, f"{self.mine}/s", NOON + timedelta(minutes=7))), made)
        there = (NOON + timedelta(minutes=7)).astimezone(tz=None)
        self.assertEqual(list(of_sensor(self.session, f"{self.mine}/s", there)), made)
```
:::

`lab/__init__.py` is empty.

:::solution lab/shapes.py
```python
"""python -m lab.shapes: how large do partitions get, and what does a question cost while the table grows?"""

import random
import time
from collections import Counter
from datetime import UTC, datetime, timedelta

from cassandra.cluster import Session
from cassandra.concurrent import execute_concurrent_with_args

from pyregrid.db import connect, deploy
from pyregrid.sightings import Sighting, hour_of

KEYSPACE, COUNT, DAYS = "pyregrid_lab", 60_000, 20
NOW = datetime(2026, 12, 24, 12, tzinfo=UTC)


def made_up() -> list[Sighting]:
    """One address scans everybody and is behind every third sighting. The others are seen now and then."""
    r, rows = random.Random(1), []
    for n in range(COUNT):
        at = NOW - timedelta(seconds=r.randrange(1, DAYS * 86400))
        who = "203.0.113.9" if r.random() < 1 / 3 else f"2001:db8::{r.randrange(20_000):x}"
        rows.append(Sighting(who, at, f"gate-{r.randrange(50)}", f"e{n}"))
    return rows


def sizes(rows: list[Sighting]) -> None:
    shapes = {
        "(indicator)": lambda one: one.indicator,
        "(day)": lambda one: one.at.date(),
        "(indicator, day)": lambda one: (one.indicator, one.at.date()),
        "(sensor, hour)": lambda one: (one.sensor, hour_of(one.at)),
    }
    print(f"{'the partition':<20}{'how many':>10}{'rows in the largest':>21}{'after a year':>14}")
    for name, key in shapes.items():
        rows_of = Counter(map(key, rows))
        largest = max(rows_of.values())
        year = f"{largest * 365 // DAYS:,}" if name == "(indicator)" else "the same"
        print(f"{name:<20}{len(rows_of):>10,}{largest:>21,}{year:>14}")


def fill(session: Session, rows: list[Sighting]) -> None:
    first = session.prepare("INSERT INTO by_indicator (indicator, day, at, sensor, event) VALUES (?, ?, ?, ?, ?)")
    second = session.prepare("INSERT INTO by_sensor (sensor, hour, at, event, indicator) VALUES (?, ?, ?, ?, ?)")
    values = [(one.indicator, one.at.date(), one.at, one.sensor, one.event) for one in rows]
    execute_concurrent_with_args(session, first, values, concurrency=200)
    values = [(one.sensor, hour_of(one.at), one.at, one.event, one.indicator) for one in rows]
    execute_concurrent_with_args(session, second, values, concurrency=200)


def ask(session: Session, text: str, values: list, times: int = 60) -> tuple[int, float]:
    """How many rows, and the time in the middle, in milliseconds. The first ones don't count: Java is still warming up."""
    question, took = session.prepare(text), []
    for _ in range(times):
        start = time.perf_counter()
        rows = list(session.execute(question, values))
        took.append(time.perf_counter() - start)
    return len(rows), sorted(took[times // 2 :])[times // 4] * 1000


def main() -> None:
    rows = made_up()
    sizes(rows)
    connect(keyspace=None).execute(f"DROP KEYSPACE IF EXISTS {KEYSPACE}", timeout=30)
    deploy(KEYSPACE)
    session, step, hour = connect(keyspace=KEYSPACE), COUNT // 3, hour_of(NOW - timedelta(hours=1))
    print(f"\n{'rows':<8}{'found':>6}{'ALLOW FILTERING':>18}{'a table of its own':>21}")
    for n in range(0, COUNT, step):
        fill(session, rows[n : n + step])
        search = "SELECT * FROM by_indicator WHERE sensor = ? AND at >= ? AND at < ? ALLOW FILTERING"
        found, slow = ask(session, search, ["gate-7", hour, hour + timedelta(hours=1)])
        same, fast = ask(session, "SELECT * FROM by_sensor WHERE sensor = ? AND hour = ?", ["gate-7", hour])
        assert found == same
        print(f"{n + step:<8,}{found:>6}{slow:>15.1f} ms{fast:>18.1f} ms")


if __name__ == "__main__":
    main()
```
:::

## Self-check

> [!CHECK]
> - How does a program find out which servers have a row?
> - What are the two parts of a primary key for?
> - Why are partitions with the day alone bad, even though none of them grows for ever?
> - What does `ALLOW FILTERING` tell you?

## Checkpoint

You have a cluster in which nobody is the boss, and two tables that each answer one question. But the rows are on three servers, and until now all three were there. In [F4.2](/tracks/nosql-full-scale/f4-2-two-of-three) one of them hears nothing any more, and it still answers.
