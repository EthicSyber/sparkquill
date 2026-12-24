---
title: "F2.6: Six servers and a judge"
group: "Level 2: Running (flashgate)"
summary: Split the gate over a cluster of six Redis servers, write down what it promises, and let a program kill servers and move data while another one checks every promise.
decks: [nosql]
labs: [linux-processes]
tags: [nosql, redis, mongodb, python, cicd]
---
## What you'll build

One Redis can do about a hundred thousand decisions a second, on one processor core. When that isn't enough, you need several that share the work. That's a **cluster**: three primaries, each with a third of the data, and each with a replica.

And how do you know that all of this holds? You've killed servers by hand, one at a time, and looked. In this lesson a program does it, for 40 seconds, while six gates serve 45 customers. At the end, a judge compares what the customers have seen with what you promised:

```text
$ python -m lab.storm
  1.5 s  6392 is killed, a primary
  8.8 s  slots 10923 to 11723 move from 6393 to 6394
 11.7 s  6393 is killed, a primary
 20.1 s  slots 5461 to 6261 move from 6394 to 6391
 22.8 s  6396 is killed, a replica
 31.0 s  5 keys are revoked
 34.2 s  6392 is killed, a replica
 42.2 s  5 keys are revoked

74,773 requests, slowest answer 522 ms, 4 servers killed
passed: 23,928 by Redis and 1,832 from memory; 0 not on a bill
every promise was kept
```

## What you'll learn

- Hash slots, and why everything about one key lives on one server
- What a cluster can't do
- To move data while it's in use
- To write promises that a program can check
- To test the test

## Step 1: slots

Redis Cluster has 16,384 **slots**. The name of a key decides its slot, and each primary has a range of slots. There's nobody in the middle: the program knows which server has which slot and goes there directly.

```text
$ python -m lab.slots
07:key:ada       slot 15668 on 6395
07:clock:ada     slot 12646 on 6395
{07}:key:ada     slot   801 on 6391
{07}:clock:ada   slot   801 on 6391

MGET 07:key:ada 07:clock:ada
  Keys in request don't hash to the same slot

6391:  6262 slots, 26 of our 64 shards
6394:  5462 slots, 19 of our 64 shards
6395:  4660 slots, 19 of our 64 shards
```

The first two names have nothing in common, so they're in different slots. One command can't touch both, **even if the two slots happen to be on the same server today**. Tomorrow one of them may move. That's the greatest limitation of a cluster, and it holds for functions, too: **everything they touch must be in one slot**.

(The storm has moved some slots around, so the servers don't have equal parts any more.)

If a name has something in braces, only that decides. `{07}:key:ada` and `{07}:clock:ada` are always together. That's what the number has been there for since F2.1:

```python
def tag(n: int) -> str:
    return f"{SPACE}{{{n:02}}}"


def shard(id: str) -> str:
    return tag(int(id[:4], 16) % SHARDS)
```

Why 64 numbers, and not one for each customer? `{ada}:key` would work as well for the gate. But some things belong to all customers together: the filter for banned addresses, and the bills that the collector fetches. With 64 numbers, there are 64 filters and 64 bills, and the collector knows their names. With one for each customer, there'd be a filter for each customer. Many more than 64 servers wouldn't make sense with this, and that's a limit you can live with.

> [!NOTE]
> A very large customer is still on one server, since their clock is one number. More servers don't help against one hot key. It's the hot document from F1.3 once more.

## Step 2: what changes in the program

Surprisingly little, because the names were right from the beginning:

```python
def connect() -> RedisCluster:
    """Any server will do to begin with. It knows the others, and which one has what.

    Whoever asks the gate is waiting, so give up early: the gate has something better to do."""
    places = [ClusterNode(host, int(port)) for host, port in (place.split(":") for place in SERVERS.split())]
    return RedisCluster(
        startup_nodes=places,
        decode_responses=True,
        socket_connect_timeout=0.25,
        socket_timeout=0.25,
        retry=Retry(NoBackoff(), 1),
        require_full_coverage=False,  # if one part is away, go on with the others
    )
```

- `connect` names a few servers. The first one that answers knows all the others.
- `require_full_coverage=False`: if a third of the data is away, the other two thirds go on.
- The gate now has a pause for each number and not for all of Redis. If one primary dies, one customer in three is served from memory, and the others notice nothing.
- Commands without a key have to say where to go. `FUNCTION LOAD` goes to all primaries. `TIME` goes to any.

`tests/__init__.py` puts a `test` in front of all names, because a cluster has only one database. There's no `/1` for tests.

## Step 3: move data while it's in use

One of the servers has more to do than the others, or a new one has come. Then slots have to move, with everything in them, while customers use it. Since version 8.4, Redis does this in one command, and the receiving server fetches them:

```python
def move(source: int, target: int, first: int, last: int) -> None:
    """Move slots with everything in them, while they're in use. The target fetches them."""
    ask(target, "CLUSTER", "MIGRATION", "IMPORT", str(first), str(last))
```

It copies the slots like a replica does, then stops writes for a moment, and then the slots belong to the new server. A program that comes to the old place gets the answer `MOVED` with the new address. The library follows it and remembers. With older versions, slots are moved key by key, with `redis-cli --cluster reshard`, and that still works.

## Step 4: write down what you promise

```markdown
# What flashgate promises

While one server at a time dies, or data moves from one server to another:

1. **Always an answer**, within a second.
2. **A good key gets in.** The only other answer it can get is "slow down".
3. **A wrong key never gets in.** A revoked one doesn't either, at the latest 10 seconds after it was revoked.
4. **No key gets much more than its plan.** After an accident it may have its burst once more.
5. **Nobody pays for a request that didn't pass.** What passed while Redis was away is free, and so is what a dying
   server took with it: at most the last second.

What it doesn't promise: anything while MongoDB is away for longer than 10 seconds, or while more than half of the
Redis servers are.
```

This is the most important file of the project. Until now, these were decisions in five lessons. Now they're sentences that can be **wrong**. "The gate is reliable" can't be wrong, so it isn't worth anything. "Always an answer, within a second" can.

The last paragraph is just as important. Every system has a point where it gives up. If you don't write it down, somebody will find it at night.

## Step 5: the storm

Three groups of threads work at the same time:

- **the customers** come with good keys, with wrong ones, and with keys that will be revoked. They write down each answer: when, how long, what, and by whom.
- **the collector** does its normal work.
- **the accidents**: every few seconds, a server dies, slots move, or keys are revoked. The next accident waits until all six servers are healthy again, because "one at a time" is what you promised.

Each promise has a few lines in the judge:

```python
def judge(self) -> list[str]:
    """Compare what the customers saw with every promise."""
    broken, passed = [], defaultdict(Counter)
    slowest = max(took for _, took, *_ in self.seen)
    if slowest > 1:
        broken.append(f"1: an answer took {slowest:.1f} s")
    for at, _, key, word, by in self.seen:
        if word == "ok":
            passed[key][by] += 1
        if key in self.good and word not in ("ok", "slow down"):
            broken.append(f"2: a good key got {word!r}")
        if word == "ok" and key == "fg_wrong":
            broken.append("3: a key that doesn't exist got in")
        if word == "ok" and at - self.revoked.get(key, at) > 10:
            broken.append(f"3: a key got in {at - self.revoked[key]:.0f} s after it was revoked")
    plan, whole = keys.PLANS["team"], time.monotonic() - self.begin
    most = plan["limit"] / 60 * whole + plan["burst"] * (len(self.kills) + 1) * GATES
    broken += [f"4: a key passed {n.total()} times" for n in passed.values() if n.total() > most]
    billed = {
        row["_id"]: row["requests"] for row in bills.invoice(self.exact, time.strftime("%Y-%m", time.gmtime()))
    }
    ids = {entry["_id"]: entry["owner"] for entry in self.exact.keys.find()}
    missing = 0
    for key, count in passed.items():
        bill = billed.get(ids.get(keys.id_of(key)), 0)
        missing += count["redis"] - bill
        if bill > count.total():
            broken.append(f"5: {count.total()} passed and {bill} are on the bill")
    near = sum(word == "ok" and any(0 <= kill - at < 1 for kill in self.kills) for at, _, _, word, _ in self.seen)
    if missing > near:
        broken.append(f"5: {missing} requests are missing on the bills, and only {near} may be")
```

Look at how the last one deals with what's allowed to go wrong. It doesn't say "nothing may be missing". That isn't what you promised. It counts how many requests passed in the last second before a server died, and no more than that may be missing. Usually, it's none.

## Break it: judge the judge

A test that has never failed hasn't shown anything yet. Maybe the gate is good. Maybe the judge is blind. So plant mistakes and see if it finds them. First the "open" from F2.5, where everybody gets in while Redis is away:

```text
$ python -m lab.storm 1 open | tail -5
76,133 requests, slowest answer 520 ms, 4 servers killed
passed: 24,247 by Redis and 1,331 from memory; 0 not on a bill
BROKEN
3: a key that doesn't exist got in
```

And a collector that doesn't wait until a minute is over:

```text
$ python -m lab.storm 1 hasty | tail -4
77,590 requests, slowest answer 525 ms, 4 servers killed
passed: 25,134 by Redis and 1,347 from memory; 23920 not on a bill
BROKEN
5: 23920 requests are missing on the bills, and only 2993 may be
```

This is what F2.4 was about. The collector writes 40, deletes, and the minute goes on. Next time it writes 25 to the same place. Final numbers only work when they're final.

The third mistake is a gate that never asks MongoDB a second time. In an outage, it would let keys in that were revoked long ago:

```text
$ python -m lab.storm 1 stale | tail -3
74,711 requests, slowest answer 523 ms, 4 servers killed
passed: 23,793 by Redis and 254 from memory; 0 not on a bill
every promise was kept
```

**Every promise was kept.** The mistake is there, and the judge didn't see it. Why? Think it through: to be caught, a key must be asked while Redis is away, so that the gate remembers it. Then it's revoked. And more than ten seconds later, the **same** part of Redis has to be away again. In 40 seconds, that hardly ever comes together.

So the storm covers a lot, and not this. You could let it run for an hour. Or you write a small test that puts together exactly what's needed, with a clock that you turn by hand:

```python
def test_after_ten_seconds_a_revoked_key_is_out(self):
    self.assertTrue(self.gate.check(self.key).ok)
    keys.revoke(self.redis, self.store, self.key)
    self.assertTrue(self.gate.check(self.key).ok)
    with patch("flashgate.memory.time") as clock:
        clock.monotonic.return_value = time.monotonic() + 10.1
        self.assertEqual(self.gate.check(self.key).word, "revoked")
```

That one finds the mistake every time, in a few milliseconds. A storm is good at finding what you **didn't** think of. For what you did think of, write a test.

```text
$ python -m unittest 2>&1 | tail -3
Ran 30 tests in 7.711s

OK
```

> [!NOTE]
> The storm gets its accidents from a seed. The same number means the same plan, but not the same second for everything, because the servers are real. If a seed finds something, run it a few times. In levels 3 and 4 you'll go further.

## Practice

**1.** How often must a storm run before you believe it?

:::answer
There's no such number. But you can ask what it has **covered**. Did it kill a primary, a replica, a server that was just receiving slots? Did a key get revoked while its server was away? Print a table of such moments with a count. A zero in it tells you more than a hundred runs without an error.
:::

**2.** Your boss wants promise 5 to be exact: every request that passed is on the bill. What does it cost?

:::answer
Then a request may only pass when it's safe in two places, so `WAIT` in each check. That's a trip more for every customer, and the gate has to close while there's no replica, because it can't be sure any more. Also, nothing could pass from memory. The honest answer has two numbers in it: what a few lost seconds cost in a year, and what the slower gate costs. Usually, that's the end of the wish.
:::

**3.** All three primaries end up on the same computer. How does that happen, and what do you do?

:::answer
After each failover, a replica becomes a primary, wherever it is. After enough accidents, any distribution is possible. Then one computer dies, and with it more than half of the primaries, and the rest can't vote for anybody. So check it regularly, and move back with `CLUSTER FAILOVER` on the replica of your choice. That's a switch in good order, and nothing gets lost.
:::

## The files

:::solution compose.yml
```yaml
services:
  redis:
    image: redis:8
    command: sh /servers/cluster.sh
    init: true
    ports: ["127.0.0.1:6391-6396:6391-6396"]
    volumes: ["cluster:/data", "./servers:/servers:ro"]
    healthcheck:
      test: test -f /data/made && redis-cli -p 6396 cluster info | grep -q cluster_state:ok
      interval: 1s
      retries: 60
  mongo:
    image: mongo:8
    ports: ["127.0.0.1:27032:27017"]
    volumes: ["mongo:/data/db"]
    healthcheck: { test: "mongosh --quiet --eval 'db.hello().ok'", interval: 2s, retries: 30 }
volumes:
  cluster:
  mongo:
```
:::

:::solution PROMISES.md
```markdown
# What flashgate promises

While one server at a time dies, or data moves from one server to another:

1. **Always an answer**, within a second.
2. **A good key gets in.** The only other answer it can get is "slow down".
3. **A wrong key never gets in.** A revoked one doesn't either, at the latest 10 seconds after it was revoked.
4. **No key gets much more than its plan.** After an accident it may have its burst once more.
5. **Nobody pays for a request that didn't pass.** What passed while Redis was away is free, and so is what a dying
   server took with it: at most the last second.

What it doesn't promise: anything while MongoDB is away for longer than 10 seconds, or while more than half of the
Redis servers are.
```
:::

:::solution servers/cluster.sh
```bash
#!/bin/sh
# Six Redis servers in one container, so that every address is 127.0.0.1 for everybody. Three hold the data, and each
# of them has a replica. On real machines each has its own, and never next to its own replica.
# The servers talk to each other on a second port, 10,000 higher. Nothing outside of the container can reach it here.
# Where something could, Redis wants TLS between them (tls-cluster), and it's right.
start() { # PROGRAM...: start it, and again three seconds after it dies
  while true; do "$@"; sleep 3; done &
}

for port in 6391 6392 6393 6394 6395 6396; do
  mkdir -p /data/$port
  start redis-server --port $port --bind 0.0.0.0 --protected-mode no --dir /data/$port --pidfile /data/$port/pid \
    --appendonly yes --cluster-enabled yes --cluster-node-timeout 1000 --cluster-announce-ip 127.0.0.1 \
    --cluster-bus-port-protected-mode no \
    --loadmodule /usr/local/lib/redis/modules/redisbloom.so
done
sleep 2
if [ ! -f /data/made ]; then
  redis-cli --cluster create 127.0.0.1:6391 127.0.0.1:6392 127.0.0.1:6393 127.0.0.1:6394 127.0.0.1:6395 127.0.0.1:6396 \
    --cluster-replicas 1 --cluster-yes && touch /data/made
fi
wait
```
:::

:::solution flashgate/addresses.py
```python
"""Banned addresses: a filter in Redis that's fast and sometimes wrong, and a list in MongoDB that's right."""

from contextlib import suppress
from datetime import UTC, datetime
from hashlib import sha256
from ipaddress import ip_address
from itertools import batched

from pymongo.database import Database
from redis.cluster import RedisCluster
from redis.exceptions import ResponseError

from .db import AWAY, banned, shard, shards

ROOM = 10_000  # addresses in one filter. It grows when there are more.
WRONG = 0.01  # how often a filter may say "maybe" for an address that isn't in it
TOP = 20


def clean(address: str) -> str:
    """One way to write each address: 2001:DB8::0:1 is 2001:db8::1."""
    return ip_address(address).compressed


def knocks(shard: str) -> str:
    return f"{shard}:knocks"


def is_banned(store: Database, address: str) -> bool:
    return store.bans.find_one({"_id": address}) is not None


def ban(redis: RedisCluster, store: Database, address: str, why: str) -> None:
    address = clean(address)
    entry = {"why": why, "at": datetime.now(UTC)}
    store.bans.update_one({"_id": address}, {"$setOnInsert": entry}, upsert=True)
    tell(redis, [address])


def tell(redis: RedisCluster, addresses: list[str]) -> None:
    """Add to the filters. If Redis isn't there, sync() does it later."""
    pipe = redis.pipeline(transaction=False)
    for part in shards():  # every shard has the whole list, so a request needs to ask only one server
        pipe.execute_command("BF.INSERT", banned(part), "CAPACITY", ROOM, "ERROR", WRONG, "ITEMS", *addresses)
    with suppress(*AWAY):
        pipe.execute()


def sync(redis: RedisCluster, store: Database, since: dict) -> None:
    for part in batched(store.bans.find(since, {"_id": 1}), 1000):
        tell(redis, [ban["_id"] for ban in part])


def free(store: Database, address: str) -> None:
    """The filter can't forget. It goes on saying "maybe", and MongoDB says no."""
    store.bans.delete_one({"_id": clean(address)})


def knocked(redis: RedisCluster, address: str) -> None:
    """Somebody came with a key that doesn't exist. Remember who does that most."""
    top = knocks(shard(sha256(address.encode()).hexdigest()))
    try:
        redis.execute_command("TOPK.INCRBY", top, address, 1)
    except ResponseError:  # there's no list yet, or somebody else has just made it
        try:
            redis.execute_command("TOPK.RESERVE", top, TOP, 500, 5, 0.9)
        except ResponseError:
            pass
        redis.execute_command("TOPK.INCRBY", top, address, 1)


def knocking(redis: RedisCluster) -> list[tuple[str, int]]:
    """The addresses that tried the most wrong keys."""
    found = []
    for top in map(knocks, shards()):
        if redis.exists(top):
            row = redis.execute_command("TOPK.LIST", top, "WITHCOUNT")
            found += zip(row[::2], map(int, row[1::2]), strict=True)
    return sorted(found, key=lambda pair: (-pair[1], pair[0]))[:TOP]
```
:::

:::solution flashgate/bills.py
```python
"""From counts in Redis to bills in MongoDB, each request once."""

from datetime import UTC, datetime

from pymongo import UpdateOne
from pymongo.database import Database
from redis.cluster import RedisCluster

from .db import bill, shards

REST = 2  # minutes. The one that's running is still counted, and the one before may get a late one.


def collect(redis: RedisCluster, exact: Database, now: int | None = None) -> int:
    """Bring every minute that's over to MongoDB. Can be killed anywhere, and run twice."""
    this = (now if now is not None else redis.time(target_nodes=RedisCluster.RANDOM)[0]) // 60
    moved = 0
    for key in map(bill, shards()):
        done = {field: int(count) for field, count in redis.hscan_iter(key) if int(field.split("|")[0]) <= this - REST}
        if done:
            write(exact, done)
            redis.hdel(key, *done)
            moved += len(done)
    return moved


def write(exact: Database, counts: dict[str, int]) -> None:
    """The count of a minute is final, so writing it again changes nothing."""
    changes = []
    for field, count in counts.items():
        minute, id = field.split("|")
        at = datetime.fromtimestamp(int(minute) * 60, UTC)
        changes.append(UpdateOne({"_id": field}, {"$set": {"minute": at, "id": id, "n": count}}, upsert=True))
    exact.usage.bulk_write(changes, ordered=False)


def invoice(exact: Database, month: str) -> list[dict]:
    """Requests and keys per owner. `month` is 2026-12."""
    first = datetime.strptime(month, "%Y-%m").replace(tzinfo=UTC)
    after = first.replace(year=first.year + first.month // 12, month=first.month % 12 + 1)
    owner = {"from": "keys", "localField": "_id", "foreignField": "_id", "as": "key"}
    return list(
        exact.usage.aggregate(
            [
                {"$match": {"minute": {"$gte": first, "$lt": after}}},
                {"$group": {"_id": "$id", "n": {"$sum": "$n"}}},
                {"$lookup": owner},
                {"$group": {"_id": {"$first": "$key.owner"}, "requests": {"$sum": "$n"}, "keys": {"$sum": 1}}},
                {"$sort": {"requests": -1, "_id": 1}},
            ]
        )
    )
```
:::

:::solution flashgate/db.py
```python
"""The connection, the code that lives in Redis, and the names of the keys."""

import os
from pathlib import Path

from pymongo import MongoClient
from pymongo.database import Database
from redis.backoff import NoBackoff
from redis.cluster import ClusterNode, RedisCluster
from redis.exceptions import ClusterError, ConnectionError, ReadOnlyError, SlotNotCoveredError, TimeoutError
from redis.retry import Retry

SERVERS = os.environ.get("FLASHGATE_REDIS", " ".join(f"127.0.0.1:{port}" for port in range(6391, 6397)))
SPACE = os.environ.get("FLASHGATE_SPACE", "")  # put in front of every name, so that tests can have their own
MONGO = os.environ.get("FLASHGATE_MONGO", "mongodb://127.0.0.1:27032/?directConnection=true")
CODE = Path(__file__).with_name("gate.lua")
SHARDS = 64

# These mean that Redis is away. Any other error is a mistake of ours, and has to be seen.
AWAY = (ConnectionError, TimeoutError, ReadOnlyError, ClusterError, SlotNotCoveredError)


def connect() -> RedisCluster:
    """Any server will do to begin with. It knows the others, and which one has what.

    Whoever asks the gate is waiting, so give up early: the gate has something better to do."""
    places = [ClusterNode(host, int(port)) for host, port in (place.split(":") for place in SERVERS.split())]
    return RedisCluster(
        startup_nodes=places,
        decode_responses=True,
        socket_connect_timeout=0.25,
        socket_timeout=0.25,
        retry=Retry(NoBackoff(), 1),
        require_full_coverage=False,  # if one part is away, go on with the others
    )


def store(name: str = "flashgate") -> Database:
    """MongoDB holds what has to be exact and what has to last."""
    return MongoClient(MONGO, tz_aware=True, serverSelectionTimeoutMS=2000)[name]


def deploy(redis: RedisCluster, exact: Database) -> None:
    redis.function_load(CODE.read_text(), replace=True)
    exact.usage.create_index({"minute": 1, "id": 1})
    exact.keys.create_index({"owner": 1})
    exact.keys.create_index({"changed": 1})


def tag(n: int) -> str:
    return f"{SPACE}{{{n:02}}}"


def shard(id: str) -> str:
    return tag(int(id[:4], 16) % SHARDS)


def shards() -> list[str]:
    return [tag(n) for n in range(SHARDS)]


def bill(shard: str) -> str:
    return f"{shard}:bill"


def banned(shard: str) -> str:
    return f"{shard}:banned"


def name(id: str, what: str) -> str:
    """{07}:key:3f2a... Everything about one API key begins with the same number in braces. They live on one server."""
    return f"{shard(id)}:{what}:{id}"
```
:::

:::solution flashgate/gate.py
```python
"""Asking the gate."""

import time
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from uuid import uuid4

from pymongo.database import Database
from pymongo.errors import PyMongoError
from redis.cluster import RedisCluster
from redis.exceptions import RedisError

from . import addresses
from .answer import Answer
from .db import AWAY, banned, bill, name, shard
from .keys import id_of
from .memory import Memory


class Gate:
    def __init__(self, redis: RedisCluster, store: Database):
        self.redis, self.store = redis, store
        self.memory = Memory(store)
        self.away: dict[str, float] = {}  # until when we leave a shard alone

    def check(self, key: str, address: str = "", cost: int = 1, ticket: str = "", now: int | None = None) -> Answer:
        """Ask Redis. If it doesn't answer, leave this shard alone for a second and use what we know ourselves."""
        part = shard(id_of(key))
        if time.monotonic() >= self.away.get(part, 0.0):
            try:
                return self.ask_redis(key, address, cost, ticket, now)
            except AWAY:
                self.away[part] = time.monotonic() + 1
        try:
            return self.memory.check(id_of(key), address, cost)
        except PyMongoError:
            return Answer("not now", wait=1, by="memory")

    def ask_redis(self, key: str, address: str, cost: int, ticket: str, now: int | None) -> Answer:
        id = id_of(key)
        names = [name(id, what) for what in ("key", "clock", "slots", "from")]
        names += [banned(shard(id)), bill(shard(id))]
        for sure in (0, 1):
            args = [cost, ticket, address, sure, id, *([] if now is None else [now])]
            word, left, wait = self.redis.fcall("fg_check", len(names), *names, *args)
            if word != "maybe banned":
                break
            if addresses.is_banned(self.store, address):
                return Answer("banned")
        if word == "unknown" and address:
            with suppress(*AWAY):  # the list may be on a server that's away
                addresses.knocked(self.redis, address)
        return Answer(word, left, wait / 1e6)

    @contextmanager
    def slow(self, key: str, address: str = "", cost: int = 1) -> Iterator[Answer]:
        """For requests that take a while: holds one of the key's slots until the block ends."""
        ticket = uuid4().hex
        answer = self.check(key, address, cost, ticket)
        try:
            yield answer
        finally:
            if answer.ok and answer.by == "redis":
                with suppress(RedisError):  # the slot ends by itself
                    self.redis.fcall("fg_leave", 1, name(id_of(key), "slots"), ticket)

    def seen_from(self, key: str) -> int:
        """From how many different addresses was this key used today? Right to about one percent."""
        return self.redis.pfcount(name(id_of(key), "from"))
```
:::

:::solution flashgate/keys.py
```python
"""API keys: making them, and taking them back."""

import secrets
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from itertools import batched

from pymongo import ReturnDocument
from pymongo.database import Database
from redis.cluster import RedisCluster

from . import addresses
from .db import AWAY, name

PLANS = {  # requests a minute, how many of them at once, and how many slow ones side by side
    "free": {"limit": 60, "burst": 10, "slots": 2},
    "team": {"limit": 600, "burst": 100, "slots": 10},
    "large": {"limit": 6000, "burst": 1000, "slots": 50},
}


class Refused(Exception):
    """You can't do that, and the text says why."""


def id_of(key: str) -> str:
    """What we store in place of the key. Nobody can get from here back to the key."""
    return sha256(key.encode()).hexdigest()[:32]


def new(redis: RedisCluster, exact: Database, owner: str, plan: str) -> str:
    """Make a key. This is the only moment when anybody can read it."""
    if plan not in PLANS:
        raise Refused(f"there's no plan {plan}, only {', '.join(PLANS)}")
    key = "fg_" + secrets.token_urlsafe(24)
    entry = {"_id": id_of(key), "owner": owner, "plan": plan, "state": "active", "changed": datetime.now(UTC)}
    exact.keys.insert_one(entry)
    tell(redis, [entry])
    return key


def revoke(redis: RedisCluster, exact: Database, key: str) -> None:
    """From the next request on, this key opens nothing."""
    entry = exact.keys.find_one_and_update(
        {"_id": id_of(key)},
        {"$set": {"state": "revoked", "changed": datetime.now(UTC)}},
        return_document=ReturnDocument.AFTER,
    )
    if entry is None:
        raise Refused("there's no such key")
    tell(redis, [entry])


def tell(redis: RedisCluster, entries: list[dict]) -> None:
    """Copy keys from MongoDB to Redis. If Redis isn't there, sync() does it later."""
    pipe = redis.pipeline(transaction=False)
    for entry in entries:
        pipe.hset(name(entry["_id"], "key"), mapping={"state": entry["state"], **PLANS[entry["plan"]]})
    with suppress(*AWAY):
        pipe.execute()


def sync(redis: RedisCluster, exact: Database, everything: bool = False) -> int:
    """Tell Redis again what has changed in the last ten minutes. A new primary may have missed the end."""
    lately = {"$gte": datetime.now(UTC) - timedelta(minutes=10)}
    told = 0
    for part in batched(exact.keys.find({} if everything else {"changed": lately}), 1000):
        tell(redis, list(part))
        told += len(part)
    addresses.sync(redis, exact, {} if everything else {"at": lately})
    return told
```
:::

:::solution tests/__init__.py
```python
import os

os.environ["FLASHGATE_SPACE"] = "test"  # here, because this file runs before anything of ours is loaded
```
:::

:::solution tests/base.py
```python
import unittest

from flashgate.db import connect, deploy, store
from flashgate.gate import Gate


class Case(unittest.TestCase):
    """Every test begins without any `test{..}:...` in Redis, and with an empty database in MongoDB."""

    def setUp(self):
        self.redis = connect()
        for key in list(self.redis.scan_iter("test{*")):
            self.redis.delete(key)
        self.addCleanup(self.redis.close)
        self.store = store("flashgate_test")
        self.store.client.drop_database(self.store.name)
        self.addCleanup(self.store.client.close)
        deploy(self.redis, self.store)
        self.gate = Gate(self.redis, self.store)
```
:::

:::solution tests/test_bills.py
```python
import random
from unittest.mock import patch

from flashgate import bills, keys

from .base import Case

MINUTE = 60_000_000
START = 1_798_000_020 * 1_000_000 // MINUTE * MINUTE  # the beginning of a minute in December 2026


class Dies(Exception):
    pass


class Bills(Case):
    def use(self, key: str, minute: int, times: int) -> None:
        for _ in range(times):
            self.assertTrue(self.gate.check(key, now=START + minute * MINUTE).ok)

    def collect(self, minute: int) -> int:
        return bills.collect(self.redis, self.store, now=(START + minute * MINUTE) // 1_000_000)

    def test_only_what_passed_is_billed(self):
        key = keys.new(self.redis, self.store, "ada", "free")
        self.use(key, 0, 10)
        self.assertFalse(self.gate.check(key, now=START).ok)
        self.assertFalse(self.gate.check("fg_wrong", now=START).ok)
        self.collect(2)
        self.assertEqual(bills.invoice(self.store, "2026-12"), [{"_id": "ada", "requests": 10, "keys": 1}])

    def test_a_minute_waits_until_it_is_over(self):
        key = keys.new(self.redis, self.store, "ada", "large")
        self.use(key, 0, 3)
        self.assertEqual((self.collect(0), self.collect(1), self.collect(2), self.collect(3)), (0, 0, 1, 0))

    def test_december_ends(self):
        self.assertEqual(bills.invoice(self.store, "2026-12"), [])
        self.assertEqual(bills.invoice(self.store, "2026-01"), [])

    def test_each_request_once_though_the_collector_dies_everywhere(self):
        dice, used = random.Random(4), {}
        real_write, real_hdel = bills.write, self.redis.hdel

        def write(*args) -> None:
            real_write(*args)
            if dice.random() < 0.3:
                raise Dies

        def hdel(*args) -> None:
            if dice.random() < 0.3:
                raise Dies
            real_hdel(*args)
            if dice.random() < 0.3:
                raise Dies

        mine = {owner: keys.new(self.redis, self.store, owner, "large") for owner in ("ada", "ben", "kai")}
        deaths = 0
        with patch.object(bills, "write", write), patch.object(self.redis, "hdel", hdel):
            for minute in range(40):
                for owner, key in mine.items():
                    times = dice.randrange(5)
                    self.use(key, minute, times)
                    used[owner] = used.get(owner, 0) + times
                try:
                    self.collect(minute)
                except Dies:
                    deaths += 1
        self.collect(42)
        self.assertGreater(deaths, 10)
        self.assertEqual({row["_id"]: row["requests"] for row in bills.invoice(self.store, "2026-12")}, used)
        self.assertEqual([key for key in self.redis.scan_iter("test{*") if key.endswith(":bill")], [])
```
:::

:::solution tests/test_gate.py
```python
import threading
import urllib.error
import urllib.request

from flashgate import keys
from flashgate.server import server

from .base import Case


class Keys(Case):
    def test_a_key_opens_until_it_is_revoked(self):
        key = keys.new(self.redis, self.store, "ada", "free")
        self.assertEqual(self.gate.check(key)[:3], ("ok", 9, 0))
        keys.revoke(self.redis, self.store, key)
        self.assertEqual(self.gate.check(key).word, "revoked")

    def test_what_is_no_key(self):
        for wrong in ("", "fg_", "fg_" + "x" * 32, "*", "{07}"):
            self.assertEqual(self.gate.check(wrong).word, "unknown")
        with self.assertRaises(keys.Refused):
            keys.revoke(self.redis, self.store, "fg_nothing")
        with self.assertRaises(keys.Refused):
            keys.new(self.redis, self.store, "ada", "gold")

    def test_the_key_itself_is_nowhere_in_redis(self):
        key = keys.new(self.redis, self.store, "ada", "free")
        self.gate.check(key)
        for stored in self.redis.scan_iter("test{*"):
            self.assertNotIn(key, stored)
            if self.redis.type(stored) == "hash":
                self.assertNotIn(key, str(self.redis.hgetall(stored)))


class Http(Case):
    def test_the_right_status(self):
        door = server(self.gate, 0)
        threading.Thread(target=door.serve_forever, daemon=True).start()
        self.addCleanup(door.server_close)
        self.addCleanup(door.shutdown)

        def ask(key: str) -> tuple[int, str | None]:
            request = urllib.request.Request(
                f"http://127.0.0.1:{door.server_port}", headers={"Authorization": f"Bearer {key}"}
            )
            try:
                with urllib.request.urlopen(request) as answer:
                    return answer.status, answer.headers["X-Left"]
            except urllib.error.HTTPError as error:
                error.close()
                return error.code, error.headers["Retry-After"]

        key = keys.new(self.redis, self.store, "ada", "free")
        self.assertEqual(ask(key), (200, "9"))
        self.gate.check(key, cost=9)
        self.assertEqual(ask(key), (429, "1"))
        self.assertEqual(ask("fg_wrong"), (401, None))
```
:::

:::solution tests/test_memory.py
```python
import time
from unittest.mock import patch

from pymongo.errors import ServerSelectionTimeoutError
from redis.exceptions import ConnectionError as NoRedis
from redis.exceptions import ResponseError

from flashgate import addresses, keys
from flashgate.db import name

from .base import Case


class WithoutRedis(Case):
    def setUp(self):
        super().setUp()
        self.key = keys.new(self.redis, self.store, "ada", "free")
        away = patch.object(self.gate, "ask_redis", side_effect=NoRedis("gone"))
        self.asked = away.start()
        self.addCleanup(away.stop)

    def test_people_with_a_key_get_in(self):
        got = [self.gate.check(self.key) for _ in range(12)]
        self.assertEqual([answer.word for answer in got], ["ok"] * 10 + ["slow down"] * 2)
        self.assertEqual({answer.by for answer in got}, {"memory"})
        self.assertEqual(self.gate.check("fg_wrong").word, "unknown")

    def test_banned_addresses_stay_out(self):
        addresses.ban(self.redis, self.store, "192.0.2.1", "scans us")
        self.assertEqual(self.gate.check(self.key, "192.0.2.1").word, "banned")

    def test_after_ten_seconds_a_revoked_key_is_out(self):
        self.assertTrue(self.gate.check(self.key).ok)
        keys.revoke(self.redis, self.store, self.key)
        self.assertTrue(self.gate.check(self.key).ok)
        with patch("flashgate.memory.time") as clock:
            clock.monotonic.return_value = time.monotonic() + 10.1
            self.assertEqual(self.gate.check(self.key).word, "revoked")

    def test_redis_is_left_alone_for_a_second(self):
        for _ in range(20):
            self.gate.check(self.key)
        self.assertEqual(self.asked.call_count, 1)
        self.gate.away.clear()
        self.gate.check(self.key)
        self.assertEqual(self.asked.call_count, 2)

    def test_without_both_there_is_an_answer_too(self):
        with patch.object(self.gate.memory, "store") as store:
            store.keys.find_one.side_effect = ServerSelectionTimeoutError("gone")
            self.assertEqual(self.gate.check(self.key).word, "not now")


class Mistakes(Case):
    def test_our_own_mistakes_are_not_an_outage(self):
        with patch.object(self.redis, "fcall", side_effect=ResponseError("Function not found")):
            self.assertRaises(ResponseError, self.gate.check, "fg_x")


class Sync(Case):
    def test_a_new_primary_that_missed_the_end(self):
        key = keys.new(self.redis, self.store, "ada", "free")
        keys.revoke(self.redis, self.store, key)
        self.redis.hset(name(keys.id_of(key), "key"), "state", "active")  # as if the last write had been lost
        self.assertTrue(self.gate.check(key).ok)
        keys.sync(self.redis, self.store)
        self.assertEqual(self.gate.check(key).word, "revoked")

    def test_a_ban_that_got_lost(self):
        key = keys.new(self.redis, self.store, "ada", "free")
        addresses.ban(self.redis, self.store, "192.0.2.1", "scans us")
        for filter in list(self.redis.scan_iter("test{*:banned")):
            self.redis.delete(filter)
        self.assertTrue(self.gate.check(key, "192.0.2.1").ok)
        keys.sync(self.redis, self.store)
        self.assertEqual(self.gate.check(key, "192.0.2.1").word, "banned")

    def test_an_empty_redis_is_filled_again(self):
        made = [keys.new(self.redis, self.store, f"owner{n}", "team") for n in range(50)]
        self.store.keys.update_many({}, {"$unset": {"changed": 1}})
        for key in list(self.redis.scan_iter("test{*:key:*")):
            self.redis.delete(key)
        self.assertEqual(keys.sync(self.redis, self.store), 0)
        self.assertEqual(keys.sync(self.redis, self.store, everything=True), 50)
        self.assertEqual({self.gate.check(key).word for key in made}, {"ok"})

    def test_making_a_key_while_redis_is_away(self):
        with patch.object(self.redis, "pipeline") as pipeline:
            pipeline.return_value.execute.side_effect = NoRedis("gone")
            key = keys.new(self.redis, self.store, "ada", "free")
        self.assertEqual(self.gate.check(key).word, "unknown")
        keys.sync(self.redis, self.store)
        self.assertTrue(self.gate.check(key).ok)
```
:::

:::solution lab/servers.py
```python
"""Looking at the six servers, and doing bad things to them."""

import subprocess
import time

from redis import Redis
from redis.exceptions import RedisError

PORTS = range(6391, 6397)


def run(command: str) -> str:
    whole = ["docker", "compose", "exec", "-T", "redis", "sh", "-c", command]
    return subprocess.run(whole, check=True, capture_output=True, text=True).stdout


def kill(port: int) -> None:
    run(f"kill -9 $(cat /data/{port}/pid)")


def ask(port: int, *command: str):
    """One server's own answer, not the cluster's."""
    with Redis(port=port, socket_timeout=1, socket_connect_timeout=0.3, decode_responses=True) as server:
        return server.execute_command(*command)


def primaries() -> dict[int, list[tuple[int, int]]]:
    """Which ports are in charge, and of which slots."""
    for port in PORTS:
        try:
            found: dict[int, list[tuple[int, int]]] = {}
            for first, last, main, *_ in ask(port, "CLUSTER", "SLOTS"):
                found.setdefault(main[1], []).append((first, last))
            return found
        except RedisError:
            continue
    return {}


def healthy() -> bool:
    """All six are there, and every primary has its replica at hand."""
    try:
        infos = [Redis(port=port, socket_timeout=1, socket_connect_timeout=0.3).info("replication") for port in PORTS]
        mains = [info for info in infos if info["role"] == "master"]
        linked = all(info.get("slave0", {}).get("state") == "online" for info in mains)
        return len(mains) == 3 and linked and "cluster_state:ok" in str(ask(6391, "CLUSTER", "INFO"))
    except RedisError:
        return False


def wait_until_healthy() -> None:
    while not healthy():
        time.sleep(0.2)


def move(source: int, target: int, first: int, last: int) -> None:
    """Move slots with everything in them, while they're in use. The target fetches them."""
    ask(target, "CLUSTER", "MIGRATION", "IMPORT", str(first), str(last))
```
:::

:::solution lab/slots.py
```python
"""Where things are, and what a cluster can't do.  python -m lab.slots"""

from redis.exceptions import RedisError

from flashgate.db import connect, tag

from .servers import ask, primaries

redis = connect()
for key in ("07:key:ada", "07:clock:ada", "{07}:key:ada", "{07}:clock:ada"):
    print(f"{key:<16} slot {redis.keyslot(key):>5} on {redis.get_node_from_key(key).port}")
port = redis.get_node_from_key("07:key:ada").port
try:
    ask(port, "MGET", "07:key:ada", "07:clock:ada")
except RedisError as error:
    print(f"\nMGET 07:key:ada 07:clock:ada\n  {error}\n")
for port, ranges in sorted(primaries().items()):
    mine = [n for n in range(64) if redis.get_node_from_key(tag(n)).port == port]
    slots = sum(last - first + 1 for first, last in ranges)
    print(f"{port}: {slots:>5} slots, {len(mine)} of our 64 shards")
```
:::

:::solution lab/storm.py
```python
"""Customers, accidents, and a judge.  python -m lab.storm [SEED] [open | hasty | stale]"""

import random
import sys
import threading
import time
from collections import Counter, defaultdict

from flashgate import bills, keys, memory
from flashgate.answer import Answer
from flashgate.db import AWAY, connect, deploy, store
from flashgate.gate import Gate

from . import servers

SECONDS, GATES, CUSTOMERS = 40, 6, 30


class Storm:
    def __init__(self, seed: int):
        self.dice, self.redis, self.exact = random.Random(seed), connect(), store("flashgate_lab")
        self.exact.client.drop_database(self.exact.name)
        for key in list(self.redis.scan_iter(count=1000)):
            self.redis.delete(key)
        deploy(self.redis, self.exact)
        make = lambda n: keys.new(self.redis, self.exact, f"owner{n}", "team")
        self.good = [make(n) for n in range(CUSTOMERS)]
        self.doomed = [make(100 + n) for n in range(15)]
        self.revoked: dict[str, float] = {}
        self.seen: list[tuple[float, float, str, str, str]] = []  # when, how long, key, word, by
        self.kills: list[float] = []
        self.stop, self.begin = threading.Event(), time.monotonic()

    def say(self, text: str) -> None:
        print(f"{time.monotonic() - self.begin:>5.1f} s  {text}", flush=True)

    def customers(self, gate: Gate, seed: int) -> None:
        dice = random.Random(seed)
        while not self.stop.is_set():
            key = dice.choice([*self.good, *self.doomed, "fg_wrong"])
            asked = time.monotonic()
            answer = gate.check(key)
            self.seen.append((asked, time.monotonic() - asked, key, answer.word, answer.by))
            time.sleep(0.002)

    def collector(self) -> None:
        while not self.stop.is_set():
            try:
                keys.sync(self.redis, self.exact)
                bills.collect(self.redis, self.exact)
            except AWAY:
                pass
            self.stop.wait(2)

    def accident(self) -> None:
        what = self.dice.choice(["primary", "primary", "replica", "move", "revoke"])
        mains = sorted(servers.primaries())
        if what == "revoke" and len(self.revoked) < len(self.doomed):
            for key in self.doomed[len(self.revoked) :][:5]:
                keys.revoke(self.redis, self.exact, key)
                self.revoked[key] = time.monotonic()
            self.say("5 keys are revoked")
        elif what == "move":
            source, target = self.dice.sample(mains, 2)
            first, last = servers.primaries()[source][0]
            last = min(last, first + 800)
            servers.move(source, target, first, last)
            self.say(f"slots {first} to {last} move from {source} to {target}")
        else:
            port = self.dice.choice(mains if what == "primary" else sorted(set(servers.PORTS) - set(mains)))
            self.kills.append(time.monotonic())
            servers.kill(port)
            self.say(f"{port} is killed, a {'primary' if port in mains else 'replica'}")

    def run(self) -> None:
        crowd = [threading.Thread(target=self.collector)]
        for n in range(GATES):
            crowd.append(threading.Thread(target=self.customers, args=[Gate(self.redis, self.exact), n]))
        [thread.start() for thread in crowd]
        while time.monotonic() - self.begin < SECONDS:
            time.sleep(self.dice.uniform(1, 3))
            servers.wait_until_healthy()
            self.accident()
        time.sleep(3)
        self.stop.set()
        [thread.join() for thread in crowd]
        servers.wait_until_healthy()
        bills.collect(self.redis, self.exact, now=int(time.time()) + 600)

    def judge(self) -> list[str]:
        """Compare what the customers saw with every promise."""
        broken, passed = [], defaultdict(Counter)
        slowest = max(took for _, took, *_ in self.seen)
        if slowest > 1:
            broken.append(f"1: an answer took {slowest:.1f} s")
        for at, _, key, word, by in self.seen:
            if word == "ok":
                passed[key][by] += 1
            if key in self.good and word not in ("ok", "slow down"):
                broken.append(f"2: a good key got {word!r}")
            if word == "ok" and key == "fg_wrong":
                broken.append("3: a key that doesn't exist got in")
            if word == "ok" and at - self.revoked.get(key, at) > 10:
                broken.append(f"3: a key got in {at - self.revoked[key]:.0f} s after it was revoked")
        plan, whole = keys.PLANS["team"], time.monotonic() - self.begin
        most = plan["limit"] / 60 * whole + plan["burst"] * (len(self.kills) + 1) * GATES
        broken += [f"4: a key passed {n.total()} times" for n in passed.values() if n.total() > most]
        billed = {
            row["_id"]: row["requests"] for row in bills.invoice(self.exact, time.strftime("%Y-%m", time.gmtime()))
        }
        ids = {entry["_id"]: entry["owner"] for entry in self.exact.keys.find()}
        missing = 0
        for key, count in passed.items():
            bill = billed.get(ids.get(keys.id_of(key)), 0)
            missing += count["redis"] - bill
            if bill > count.total():
                broken.append(f"5: {count.total()} passed and {bill} are on the bill")
        near = sum(word == "ok" and any(0 <= kill - at < 1 for kill in self.kills) for at, _, _, word, _ in self.seen)
        if missing > near:
            broken.append(f"5: {missing} requests are missing on the bills, and only {near} may be")
        by = sum(passed.values(), Counter())
        print(
            f"\n{len(self.seen):,} requests, slowest answer {slowest * 1000:.0f} ms, {len(self.kills)} servers killed"
        )
        print(f"passed: {by['redis']:,} by Redis and {by['memory']:,} from memory; {missing} not on a bill")
        return list(dict.fromkeys(broken))


def main(seed: str = "1", mistake: str = "") -> None:
    if mistake == "open":  # without Redis, everybody may pass
        memory.Memory.check = lambda *_: Answer("ok", by="memory")
    if mistake == "hasty":  # the collector doesn't wait until a minute is over
        bills.REST = 0
    if mistake == "stale":  # the memory never asks MongoDB again
        memory.FRESH = 1e9
    servers.wait_until_healthy()
    storm = Storm(int(seed))
    storm.run()
    broken = storm.judge()
    print("\n".join(["BROKEN", *broken[:5]]) if broken else "every promise was kept")
    sys.exit(1 if broken else 0)


main(*sys.argv[1:])
```
:::

:::solution .github/workflows/test.yml
```yaml
name: test
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: "3.14" }
      - run: pip install -r requirements.txt
      - run: docker compose up -d --wait
      - run: python -m unittest
```
:::

Not needed any more: `lab/lost.py`, `lab/outage.py`, `servers/pair.sh`.

## Self-check

> [!CHECK]
> - Which part of `{07}:key:ada` decides where it lives?
> - What can a function in a cluster not do?
> - What makes a promise good enough to be checked?
> - Why do you plant mistakes?

## Checkpoint

That's level 2. The gate decides in one trip, the limits are fair, a million addresses fit into two megabytes, every request is on one bill, and servers may die. You also know what it doesn't do, and that's written down.

You've used Redis and MongoDB like machines with a lid on them. In [level 3](/tracks/nosql-full-scale), you take the lid off and build one yourself: files, crashes, and all.
