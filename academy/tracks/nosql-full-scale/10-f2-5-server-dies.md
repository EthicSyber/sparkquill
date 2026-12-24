---
title: "F2.5: The server dies"
group: "Level 2: Running (flashgate)"
summary: Give Redis a replica and three sentinels, count what a failover loses, choose what you're ready to pay for less, and keep the gate open while nobody is in charge.
decks: [nosql]
labs: [linux-processes, linux-networking]
tags: [nosql, redis, mongodb, python]
---
## What you'll build

The gate stands in front of everything. If it doesn't answer, the company is closed. Until now, one Redis decides that. Now there are two, and three small programs that watch them. Two customers come all the time, Ada with a good key, and Eve with one that was revoked. After two seconds, the primary is killed:

```text
$ python -m lab.outage
second        ok (redis)       ok (memory)   revoked (redis)  revoked (memory)     slowest
0                     47                 0                47                 0        3 ms
1                     46                 0                46                 0        4 ms
2                      8                40                 8                40       14 ms
3                      0                49                 0                50        3 ms
4                      0                50                 0                49        7 ms
5                     35                11                35                11        4 ms
6                     47                 0                47                 0        3 ms
7                      9                 0                 9                 0        2 ms
```

For about three seconds, there's no Redis that takes writes. Ada gets in all the same, and Eve doesn't. `(memory)` means that the gate decided without Redis. Nobody waited for it.

## What you'll learn

- **Sentinel**: who decides that a server is dead, and who takes over
- What a failover loses, measured, and three ways to pay for less
- What to do while Redis is away: open, closed, or something better
- To tell an outage from your own mistakes

## Step 1: two servers and three witnesses

A **replica** copies every change from the primary, a moment later. If the primary dies, somebody has to notice, and somebody has to decide that the replica is in charge now. A single watcher isn't enough for that: maybe it's the watcher whose cable is loose. So there are three **sentinels**. If two of them can't reach the primary for a second, they choose one of them to do the switch.

```bash
#!/bin/sh
# Two Redis servers and three sentinels, all in one container, so that every address is 127.0.0.1 for everybody.
# On real machines each of them has its own.
start() { # NAME PROGRAM...: start it, and again five seconds after it dies
  while true; do "$@"; sleep 5; done &
}

for port in 6391 6392; do
  mkdir -p /data/$port
  [ -f /data/$port/redis.conf ] || cat > /data/$port/redis.conf <<CONF
port $port
bind 0.0.0.0
protected-mode no
dir /data/$port
pidfile /data/$port/pid
appendonly yes
loadmodule /usr/local/lib/redis/modules/redisbloom.so
replica-announce-ip 127.0.0.1
$([ $port = 6392 ] && echo "replicaof 127.0.0.1 6391")
CONF
  start redis-server /data/$port/redis.conf
done

for port in 6491 6492 6493; do
  mkdir -p /data/$port
  [ -f /data/$port/sentinel.conf ] || cat > /data/$port/sentinel.conf <<CONF
port $port
bind 0.0.0.0
protected-mode no
dir /data/$port
sentinel announce-ip 127.0.0.1
sentinel monitor gate 127.0.0.1 6391 2
sentinel down-after-milliseconds gate 1000
sentinel failover-timeout gate 5000
CONF
  start redis-server /data/$port/sentinel.conf --sentinel
done
wait
```

Everything is in one container here, since all of it has to have the same address for your computer and for the others. In real life, these are three computers at least, because a sentinel on the computer that just died can't vote.

The program no longer knows an address. It asks the sentinels who's in charge:

```python
def connect(db: int = 0) -> Redis:
    """Asks the sentinels who's in charge, and asks again after every lost connection.

    Whoever asks the gate is waiting, so give up early, and don't try again: the gate has something better to do."""
    limits: dict = {"socket_connect_timeout": 0.25, "socket_timeout": 0.25, "retry": Retry(NoBackoff(), 0)}
    places = [(host, int(port)) for host, port in (place.split(":") for place in SENTINELS.split())]
    return Sentinel(places, **limits).master_for("gate", db=db, decode_responses=True, **limits)
```

`Retry(NoBackoff(), 0)` says: don't try again. By itself, the library repeats a failed command a few times with pauses. That's kind for most programs. Here a customer is waiting, and you have a better plan.

> [!WARNING]
> There's no password here, and `protected-mode no`. That's only fine because the ports are bound to your own computer. A Redis that's open to the network gets taken over within hours.

## Break it: confirmed, and gone

The replica is **a moment** behind. If the primary dies in that moment, the last changes die with it, although Redis has confirmed them. Usually it's a few milliseconds. It's more when the line between the two is bad, and that's just when servers tend to go away.

`lab/lost.py` cuts the line between the two, goes on writing for three seconds, kills the primary, and mends the line. Then it asks the new primary for everything that was confirmed. It does that with three settings:

```text
$ python -m lab.lost
nothing          22,039 confirmed  15,151 lost     2.3 s without a primary
min-replicas      7,534 confirmed       0 lost     2.2 s without a primary
WAIT              2,056 confirmed       0 lost     2.2 s without a primary
```

**nothing** is how Redis comes. More than half of the numbers were confirmed and are gone. No error, no warning.

**min-replicas** tells the primary to refuse writes when no replica has been heard of for a second or two. The primary stopped by itself, and hardly anything was lost: in some runs nothing, in others a write or two. There's always a moment in which it doesn't know yet. So this makes the window small, but it doesn't close it. And the price: if the **replica** dies, the primary stops as well, although it's fine.

**WAIT** asks after each write whether a replica has it. Nothing is confirmed that isn't in two places. And look at the first column: each write now takes a trip more. It isn't a guarantee either. `WAIT` can't take a write back, so "not confirmed" means "maybe", and in rare cases, a replica that didn't have it can be chosen.

> [!NOTE]
> Redis with a replica gives you speed and a quick recovery. It doesn't promise that a confirmed write survives. If you need that, use a database that asks a majority before it says yes, like MongoDB with `w: "majority"`. That's why the truth has been in MongoDB from the start.

## Step 2: what do you lose, and who cares?

So go through your data, one by one, and ask what happens if the last second is gone:

| What | If the last second is gone |
|---|---|
| Clocks | A customer gets a few requests more. Nobody cares. |
| Slots | Two reports too many, for 30 seconds. |
| Bills | We bill a bit too little. Decided in F2.4. |
| A new key | The customer's key doesn't work. **Bad.** |
| A revoked key | A stolen key works again. **Very bad.** |
| A banned address | They're back in. **Bad.** |

The last three are rare, small, and in MongoDB. So the cure is simple: say them again. Every few seconds, the collector tells Redis everything that has changed in the last ten minutes:

```python
def tell(redis: Redis, entries: list[dict]) -> None:
    """Copy keys from MongoDB to Redis. If Redis isn't there, sync() does it later."""
    pipe = redis.pipeline(transaction=False)
    for entry in entries:
        pipe.hset(name(entry["_id"], "key"), mapping={"state": entry["state"], **PLANS[entry["plan"]]})
    with suppress(*AWAY):
        pipe.execute()


def sync(redis: Redis, exact: Database, everything: bool = False) -> int:
    """Tell Redis again what has changed in the last ten minutes. A new primary may have missed the end."""
    lately = {"$gte": datetime.now(UTC) - timedelta(minutes=10)}
    told = 0
    for part in batched(exact.keys.find({} if everything else {"changed": lately}), 1000):
        tell(redis, list(part))
        told += len(part)
    addresses.sync(redis, exact, {} if everything else {"at": lately})
    return told
```

Telling Redis the same thing twice doesn't hurt. A lost change is back after five seconds, and you don't need to know whether anything was lost at all. This is cheaper than `WAIT` with every request, and it's safer.

And `python -m flashgate sync` copies all keys to a Redis that's empty.

## Step 3: while nobody is in charge

It takes about two seconds until the replica takes over. What should the gate say until then? There are two obvious answers:

- **closed**: nobody gets in. All customers have an outage because of a helper.
- **open**: everybody gets in. That's what many limiters do, and for a pure limiter it's right. But ours also checks the keys. Whoever can bring down Redis would have free entry.

There's a third one: **use what you know**. MongoDB has the keys. It's slower, but it's there. And for ten seconds, the gate can remember what it was told:

```python
class Memory:
    """Each gate counts for itself. With four gates, a key may pass four times as often. Nothing is billed."""

    def __init__(self, store: Database):
        self.store, self.lock = store, threading.Lock()
        self.known: dict[str, tuple[float, dict | None]] = {}
        self.clocks: dict[str, float] = {}

    def entry(self, id: str) -> dict | None:
        """What MongoDB says about this key, at most ten seconds old."""
        at, entry = self.known.get(id, (0.0, None))
        if not at or time.monotonic() - at > FRESH:
            entry = self.store.keys.find_one({"_id": id})
            if len(self.known) > 100_000:
                self.known.clear()
            self.known[id] = (time.monotonic(), entry)
        return entry
```

Each gate has its own clocks in its own memory. With four gates, a customer can get four times their limit, for three seconds. You can live with that. And nothing is billed. Those are smaller promises, and somebody has to write them down. You'll do that in F2.6.

The gate decides which of the two to ask:

```python
def check(self, key: str, address: str = "", cost: int = 1, ticket: str = "", now: int | None = None) -> Answer:
    """Ask Redis. If it doesn't answer, leave it alone for a second and use what we know ourselves."""
    if time.monotonic() >= self.away_until:
        try:
            return self.ask_redis(key, address, cost, ticket, now)
        except AWAY:
            self.away_until = time.monotonic() + 1
    try:
        return self.memory.check(id_of(key), address, cost)
    except PyMongoError:
        return Answer("not now", wait=1, by="memory")
```

After a failure, it leaves Redis alone for a second. Without that, every request would first wait a quarter of a second for a server that isn't there. (In the lab only the program dies, so its computer refuses the connection at once. When a whole computer disappears, nobody answers.) With the pause, one request per second pays for finding out. This is called a **circuit breaker**.

If MongoDB is gone too, there's nothing left to know, and the answer is `not now`, 503. Even that comes quickly.

## Step 4: your own mistakes are not an outage

The first version of this gate said `except RedisError`. That's the parent of all errors that the library knows. All tests passed, and the outage in the lab looked perfect. The numbers were odd, though: nearly all answers came from `memory`, even before anything was killed.

The new servers were started without the module for Bloom filters. So `BF.EXISTS` failed in every single call, and the gate politely concluded that Redis was away. A safety net had hidden a mistake, and it would have gone on hiding it, with every customer on the slow way and no bills at all.

```python
# These mean that Redis is away. Any other error is a mistake of ours, and has to be seen.
AWAY = (ConnectionError, TimeoutError, ReadOnlyError)
```

Only what means "I can't reach it" counts as an outage. Everything else has to be loud:

```python
def test_our_own_mistakes_are_not_an_outage(self):
    self.redis.function_flush()
    with self.assertRaises(ResponseError):
        self.gate.check("fg_x")
```

> [!PITFALL]
> Whenever you write a fallback, also build a way to see that it's being used. A number of answers by `memory` per minute is enough. A fallback that nobody notices is a new normal.

```text
$ python -m unittest 2>&1 | tail -3
Ran 30 tests in 8.759s

OK
```

## Practice

**1.** Why three sentinels, and not two?

:::answer
Two of them have to agree. With only two, one failure is enough and nobody can switch any more. And it's usually the same failure: the computer with the primary dies, and the sentinel on it dies too. With three on three computers, any one of them may go. A fourth doesn't help, because then three have to agree on who does the switch.
:::

**2.** The old primary isn't dead. Its network cable was loose for ten seconds, and there's a new primary by now. What happens to the writes that it still took?

:::answer
They're gone. When it comes back, the sentinels tell it that it's a replica now. It throws its own data away and copies the new primary. Until then, there were two primaries, and a program that could only reach the old one was writing into nothing. `min-replicas-to-write 1` limits this to a second or two, since the old one has lost its replica and stops.
:::

**3.** `FRESH` is ten seconds. What speaks for a minute, and what for zero?

:::answer
With zero, every request asks MongoDB while Redis is away. Ten thousand a second may be too much, and then you have two outages. With a minute, a stolen key works for up to a minute after it was revoked, if Redis happens to be away. Ten seconds is a promise that you can explain to a customer. And it only counts while Redis is away. Otherwise, revoking works at once.
:::

## The files

The two servers have a volume of their own, so everything starts empty: `docker compose down -v`, `docker compose up -d --wait`, `python -m flashgate deploy`. (If you want to keep the old keys, leave out `-v` and run `python -m flashgate sync`.)

:::solution compose.yml
```yaml
services:
  redis:
    image: redis:8
    command: sh /servers/pair.sh
    init: true
    ports: ["127.0.0.1:6391-6392:6391-6392", "127.0.0.1:6491-6493:6491-6493"]
    volumes: ["pair:/data", "./servers:/servers:ro"]
    healthcheck:
      test: redis-cli -p 6492 sentinel ckquorum gate | grep -q ^OK && redis-cli -p 6492 sentinel replicas gate | grep -q 639
      interval: 1s
      retries: 60
  mongo:
    image: mongo:8
    ports: ["127.0.0.1:27032:27017"]
    volumes: ["mongo:/data/db"]
    healthcheck: { test: "mongosh --quiet --eval 'db.hello().ok'", interval: 2s, retries: 30 }
volumes:
  pair:
  mongo:
```
:::

:::solution servers/pair.sh
```bash
#!/bin/sh
# Two Redis servers and three sentinels, all in one container, so that every address is 127.0.0.1 for everybody.
# On real machines each of them has its own.
start() { # NAME PROGRAM...: start it, and again five seconds after it dies
  while true; do "$@"; sleep 5; done &
}

for port in 6391 6392; do
  mkdir -p /data/$port
  [ -f /data/$port/redis.conf ] || cat > /data/$port/redis.conf <<CONF
port $port
bind 0.0.0.0
protected-mode no
dir /data/$port
pidfile /data/$port/pid
appendonly yes
loadmodule /usr/local/lib/redis/modules/redisbloom.so
replica-announce-ip 127.0.0.1
$([ $port = 6392 ] && echo "replicaof 127.0.0.1 6391")
CONF
  start redis-server /data/$port/redis.conf
done

for port in 6491 6492 6493; do
  mkdir -p /data/$port
  [ -f /data/$port/sentinel.conf ] || cat > /data/$port/sentinel.conf <<CONF
port $port
bind 0.0.0.0
protected-mode no
dir /data/$port
sentinel announce-ip 127.0.0.1
sentinel monitor gate 127.0.0.1 6391 2
sentinel down-after-milliseconds gate 1000
sentinel failover-timeout gate 5000
CONF
  start redis-server /data/$port/sentinel.conf --sentinel
done
wait
```
:::

:::solution flashgate/__main__.py
```python
"""python -m flashgate COMMAND

deploy               load the gate into Redis
new OWNER PLAN       make an API key (free, team or large)
check KEY [ADDRESS]  may this key pass?
revoke KEY           take a key back
ban ADDRESS WHY      nobody gets in from there
free ADDRESS         they may come back
knocking             who tries wrong keys?
seen KEY             from how many addresses was a key used today?
collect              bring the counts to MongoDB, again and again
sync                 copy all keys to an empty Redis
invoice MONTH        what everybody has used, for example 2026-12
serve [PORT]         answer over HTTP
"""

import sys
import time

from redis.exceptions import RedisError

from . import addresses, bills, keys
from .db import connect, deploy, store
from .gate import Gate
from .server import server


def main(command: str = "", *args: str) -> None:
    redis, exact = connect(), store()
    gate = Gate(redis, exact)
    match command, *args:
        case ["deploy"]:
            deploy(redis, exact)
            print("the gate is loaded")
        case ["new", owner, plan]:
            print(keys.new(redis, exact, owner, plan))
        case ["check", key, *address]:
            answer = gate.check(key, *address)
            print(f"{answer.word}, {answer.left} left" + (f", wait {answer.wait:.1f} s" if answer.wait else ""))
        case ["revoke", key]:
            keys.revoke(redis, exact, key)
        case ["ban", address, why]:
            addresses.ban(redis, exact, address, why)
        case ["free", address]:
            addresses.free(exact, address)
        case ["knocking"]:
            for address, times in addresses.knocking(redis)[:5]:
                print(f"{address:<16}{times:>7,}")
        case ["seen", key]:
            print(f"about {gate.seen_from(key):,} addresses")
        case ["collect"]:
            while True:
                try:
                    keys.sync(redis, exact)
                    if moved := bills.collect(redis, exact):
                        print(f"{moved} counts", flush=True)
                except RedisError as error:
                    print(f"later: {error}", flush=True)
                time.sleep(5)
        case ["sync"]:
            print(f"{keys.sync(redis, exact, everything=True)} keys")
        case ["invoice", month]:
            for row in bills.invoice(exact, month):
                print(f"{row['_id']:<10}{row['requests']:>10,} requests, keys used: {row['keys']}")
        case ["serve", *port]:
            at = int(port[0]) if port else 8391
            print(f"listening on http://127.0.0.1:{at}", flush=True)
            server(gate, at).serve_forever()
        case _:
            sys.exit(__doc__)


try:
    main(*sys.argv[1:])
except keys.Refused as why:
    sys.exit(f"no: {why}")
except KeyboardInterrupt:
    pass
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
from redis import Redis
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


def ban(redis: Redis, store: Database, address: str, why: str) -> None:
    address = clean(address)
    entry = {"why": why, "at": datetime.now(UTC)}
    store.bans.update_one({"_id": address}, {"$setOnInsert": entry}, upsert=True)
    tell(redis, [address])


def tell(redis: Redis, addresses: list[str]) -> None:
    """Add to the filters. If Redis isn't there, sync() does it later."""
    pipe = redis.pipeline(transaction=False)
    for part in shards():  # every shard has the whole list, so a request needs to ask only one server
        pipe.execute_command("BF.INSERT", banned(part), "CAPACITY", ROOM, "ERROR", WRONG, "ITEMS", *addresses)
    with suppress(*AWAY):
        pipe.execute()


def sync(redis: Redis, store: Database, since: dict) -> None:
    for part in batched(store.bans.find(since, {"_id": 1}), 1000):
        tell(redis, [ban["_id"] for ban in part])


def free(store: Database, address: str) -> None:
    """The filter can't forget. It goes on saying "maybe", and MongoDB says no."""
    store.bans.delete_one({"_id": clean(address)})


def knocked(redis: Redis, address: str) -> None:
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


def knocking(redis: Redis) -> list[tuple[str, int]]:
    """The addresses that tried the most wrong keys."""
    found = []
    for top in map(knocks, shards()):
        if redis.exists(top):
            row = redis.execute_command("TOPK.LIST", top, "WITHCOUNT")
            found += zip(row[::2], map(int, row[1::2]), strict=True)
    return sorted(found, key=lambda pair: (-pair[1], pair[0]))[:TOP]
```
:::

:::solution flashgate/answer.py
```python
"""What the gate says."""

from typing import NamedTuple


class Answer(NamedTuple):
    word: str  # ok, slow down, too many at once, too large, unknown, revoked, banned, not now
    left: int = 0
    wait: float = 0  # seconds until it's worth trying again

    by: str = "redis"  # or "memory", while Redis is away

    @property
    def ok(self) -> bool:
        return self.word == "ok"
```
:::

:::solution flashgate/db.py
```python
"""The connection, the code that lives in Redis, and the names of the keys."""

import os
from pathlib import Path

from pymongo import MongoClient
from pymongo.database import Database
from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import ConnectionError, ReadOnlyError, TimeoutError
from redis.retry import Retry
from redis.sentinel import Sentinel

SENTINELS = os.environ.get("FLASHGATE_SENTINELS", "127.0.0.1:6491 127.0.0.1:6492 127.0.0.1:6493")
MONGO = os.environ.get("FLASHGATE_MONGO", "mongodb://127.0.0.1:27032/?directConnection=true")
CODE = Path(__file__).with_name("gate.lua")
SHARDS = 64

# These mean that Redis is away. Any other error is a mistake of ours, and has to be seen.
AWAY = (ConnectionError, TimeoutError, ReadOnlyError)


def connect(db: int = 0) -> Redis:
    """Asks the sentinels who's in charge, and asks again after every lost connection.

    Whoever asks the gate is waiting, so give up early, and don't try again: the gate has something better to do."""
    limits: dict = {"socket_connect_timeout": 0.25, "socket_timeout": 0.25, "retry": Retry(NoBackoff(), 0)}
    places = [(host, int(port)) for host, port in (place.split(":") for place in SENTINELS.split())]
    return Sentinel(places, **limits).master_for("gate", db=db, decode_responses=True, **limits)


def store(name: str = "flashgate") -> Database:
    """MongoDB holds what has to be exact and what has to last."""
    return MongoClient(MONGO, tz_aware=True, serverSelectionTimeoutMS=2000)[name]


def deploy(redis: Redis, exact: Database) -> None:
    redis.function_load(CODE.read_text(), replace=True)
    exact.usage.create_index({"minute": 1, "id": 1})
    exact.keys.create_index({"owner": 1})
    exact.keys.create_index({"changed": 1})


def shard(id: str) -> str:
    return f"{{{int(id[:4], 16) % SHARDS:02}}}"


def bill(shard: str) -> str:
    return f"{shard}:bill"


def shards() -> list[str]:
    return [f"{{{n:02}}}" for n in range(SHARDS)]


def banned(shard: str) -> str:
    return f"{shard}:banned"


def name(id: str, what: str) -> str:
    """{07}:key:3f2a... Everything about one API key begins with the same number in braces. F2.6 shows why."""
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
from redis import Redis
from redis.exceptions import RedisError

from . import addresses
from .answer import Answer
from .db import AWAY, banned, bill, name, shard
from .keys import id_of
from .memory import Memory


class Gate:
    def __init__(self, redis: Redis, store: Database):
        self.redis, self.store = redis, store
        self.memory, self.away_until = Memory(store), 0.0

    def check(self, key: str, address: str = "", cost: int = 1, ticket: str = "", now: int | None = None) -> Answer:
        """Ask Redis. If it doesn't answer, leave it alone for a second and use what we know ourselves."""
        if time.monotonic() >= self.away_until:
            try:
                return self.ask_redis(key, address, cost, ticket, now)
            except AWAY:
                self.away_until = time.monotonic() + 1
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
from redis import Redis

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


def new(redis: Redis, exact: Database, owner: str, plan: str) -> str:
    """Make a key. This is the only moment when anybody can read it."""
    if plan not in PLANS:
        raise Refused(f"there's no plan {plan}, only {', '.join(PLANS)}")
    key = "fg_" + secrets.token_urlsafe(24)
    entry = {"_id": id_of(key), "owner": owner, "plan": plan, "state": "active", "changed": datetime.now(UTC)}
    exact.keys.insert_one(entry)
    tell(redis, [entry])
    return key


def revoke(redis: Redis, exact: Database, key: str) -> None:
    """From the next request on, this key opens nothing."""
    entry = exact.keys.find_one_and_update(
        {"_id": id_of(key)},
        {"$set": {"state": "revoked", "changed": datetime.now(UTC)}},
        return_document=ReturnDocument.AFTER,
    )
    if entry is None:
        raise Refused("there's no such key")
    tell(redis, [entry])


def tell(redis: Redis, entries: list[dict]) -> None:
    """Copy keys from MongoDB to Redis. If Redis isn't there, sync() does it later."""
    pipe = redis.pipeline(transaction=False)
    for entry in entries:
        pipe.hset(name(entry["_id"], "key"), mapping={"state": entry["state"], **PLANS[entry["plan"]]})
    with suppress(*AWAY):
        pipe.execute()


def sync(redis: Redis, exact: Database, everything: bool = False) -> int:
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

:::solution flashgate/memory.py
```python
"""The gate without Redis: fewer promises, but it stays open for people with a key."""

import threading
import time

from pymongo.database import Database

from .addresses import is_banned
from .answer import Answer
from .keys import PLANS

FRESH = 10.0  # seconds that we believe what MongoDB said


class Memory:
    """Each gate counts for itself. With four gates, a key may pass four times as often. Nothing is billed."""

    def __init__(self, store: Database):
        self.store, self.lock = store, threading.Lock()
        self.known: dict[str, tuple[float, dict | None]] = {}
        self.clocks: dict[str, float] = {}

    def entry(self, id: str) -> dict | None:
        """What MongoDB says about this key, at most ten seconds old."""
        at, entry = self.known.get(id, (0.0, None))
        if not at or time.monotonic() - at > FRESH:
            entry = self.store.keys.find_one({"_id": id})
            if len(self.known) > 100_000:
                self.known.clear()
            self.known[id] = (time.monotonic(), entry)
        return entry

    def check(self, id: str, address: str, cost: int) -> Answer:
        entry = self.entry(id)
        if entry is None or entry["state"] != "active":
            return Answer(entry["state"] if entry else "unknown", by="memory")
        if address and is_banned(self.store, address):
            return Answer("banned", by="memory")
        plan = PLANS[entry["plan"]]
        step = 60 / plan["limit"]
        with self.lock:
            now = time.monotonic()
            after = max(self.clocks.get(id, 0.0), now) + step * cost
            if after - now > step * plan["burst"]:
                return Answer("slow down", wait=after - now - step * plan["burst"], by="memory")
            self.clocks[id] = after
        return Answer("ok", left=int(plan["burst"] - (after - now) / step), by="memory")
```
:::

:::solution flashgate/server.py
```python
"""The gate over HTTP. A web server asks it about each request (nginx: auth_request) and passes on what gets a 200."""

import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .addresses import clean
from .gate import Gate

STATUS = {"ok": 200, "slow down": 429, "too many at once": 429, "too large": 413, "banned": 403, "not now": 503}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    gate: Gate

    def do_GET(self) -> None:
        key = self.headers.get("Authorization", "").removeprefix("Bearer ")
        # Only our own web server may set this header. It listens on this computer, and so do we.
        address = clean(self.headers.get("X-Real-IP", self.client_address[0]))
        answer = self.gate.check(key, address)
        body = f"{answer.word}\n".encode()
        self.send_response(STATUS.get(answer.word, 401))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Left", str(answer.left))
        if answer.wait:
            self.send_header("Retry-After", str(math.ceil(answer.wait)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_) -> None:
        pass


def server(gate: Gate, port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), type("Bound", (Handler,), {"gate": gate}))
```
:::

:::solution tests/base.py
```python
import unittest

from flashgate.db import connect, deploy, store
from flashgate.gate import Gate


class Case(unittest.TestCase):
    """Every test begins with an empty database 1 in Redis, and an empty one in MongoDB."""

    def setUp(self):
        self.redis = connect(1)
        self.redis.flushdb()
        self.addCleanup(self.redis.close)
        self.store = store("flashgate_test")
        self.store.client.drop_database(self.store.name)
        self.addCleanup(self.store.client.close)
        deploy(self.redis, self.store)
        self.gate = Gate(self.redis, self.store)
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
        for stored in self.redis.scan_iter():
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

:::solution tests/test_limits.py
```python
import random
import threading
import time

from flashgate import keys
from flashgate.db import name
from flashgate.gate import Answer

from .base import Case

SECOND = 1_000_000
START = 1_800_000_000 * SECOND


class Limits(Case):
    def setUp(self):
        super().setUp()
        self.key = keys.new(self.redis, self.store, "ada", "free")  # one a second, ten at once

    def ask(self, at: float, cost: int = 1) -> Answer:
        return self.gate.check(self.key, cost=cost, now=START + round(at * SECOND))

    def test_ten_at_once_then_one_a_second(self):
        self.assertEqual([self.ask(0).left for _ in range(10)], [9, 8, 7, 6, 5, 4, 3, 2, 1, 0])
        self.assertEqual(self.ask(0)[:3], ("slow down", 0, 1.0))
        self.assertEqual(self.ask(0.75)[:3], ("slow down", 0, 0.25))
        self.assertTrue(self.ask(1).ok)
        self.assertFalse(self.ask(1.5).ok)
        self.assertEqual(self.ask(11).left, 9)

    def test_whoever_waits_as_told_gets_in(self):
        dice, at = random.Random(1), 0.0
        for _ in range(300):
            at, cost = at + dice.random() * 3, dice.randint(1, 10)
            answer = self.ask(at, cost)
            if answer.word == "slow down":
                self.assertFalse(self.ask(at + answer.wait - 0.001, cost).ok)
                at += answer.wait
                self.assertTrue(self.ask(at, cost).ok)
        self.ask(at + 100, 10)
        refused = self.ask(at + 100, 7)
        self.assertEqual(refused.wait, 7)
        self.assertFalse(self.ask(at + 106.99, 7).ok)
        self.assertTrue(self.ask(at + 107, 7).ok)

    def test_never_more_than_promised_in_any_stretch(self):
        dice, at, passed = random.Random(2), 0.0, []
        for _ in range(3000):
            at += dice.choice([0, 0, 0.01, 0.3, 1, 1, 20 * dice.random() ** 6])
            cost = dice.choice([1, 1, 1, 2, 5])
            if self.ask(at, cost).ok:
                passed.append((at, cost))
        for first in range(0, len(passed), 7):
            total = 0
            for when, cost in passed[first:]:
                total += cost
                self.assertLessEqual(total, 10 + (when - passed[first][0]) + 0.001)

    def test_too_large_is_not_wait(self):
        self.assertEqual(self.ask(0, 11)[:3], ("too large", 10, 0))

    def test_many_at_the_same_time(self):
        got = []

        def work() -> None:
            got.extend(self.ask(0).ok for _ in range(10))

        crowd = [threading.Thread(target=work) for _ in range(20)]
        [thread.start() for thread in crowd]
        [thread.join() for thread in crowd]
        self.assertEqual(sum(got), 10)

    def test_nothing_is_left_behind(self):
        self.gate.check(self.key)
        clock = name(keys.id_of(self.key), "clock")
        self.assertLessEqual(self.redis.pttl(clock), 1001)
        time.sleep(1.05)
        self.assertFalse(self.redis.exists(clock))


class Slots(Case):
    def setUp(self):
        super().setUp()
        self.key = keys.new(self.redis, self.store, "ada", "free")

    def test_two_slow_ones_side_by_side(self):
        with self.gate.slow(self.key) as one, self.gate.slow(self.key) as two:
            self.assertEqual((one.ok, two.ok), (True, True))
            with self.gate.slow(self.key) as three:
                self.assertEqual((three.word, three.left), ("too many at once", 8))
            self.assertTrue(self.gate.check(self.key).ok)
        with self.gate.slow(self.key) as four:
            self.assertTrue(four.ok)

    def test_a_slot_comes_back_when_its_program_dies(self):
        for ticket in ("a", "b"):
            self.gate.check(self.key, ticket=ticket, now=START)
        self.assertEqual(self.gate.check(self.key, ticket="c", now=START + 10 * SECOND).wait, 20)
        self.assertTrue(self.gate.check(self.key, ticket="c", now=START + 30 * SECOND).ok)
```
:::

:::solution tests/test_memory.py
```python
import time
from unittest.mock import patch

from pymongo.errors import ServerSelectionTimeoutError
from redis import Redis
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
        self.gate.away_until = time.monotonic()
        self.gate.check(self.key)
        self.assertEqual(self.asked.call_count, 2)

    def test_without_both_there_is_an_answer_too(self):
        with patch.object(self.gate.memory, "store") as store:
            store.keys.find_one.side_effect = ServerSelectionTimeoutError("gone")
            self.assertEqual(self.gate.check(self.key).word, "not now")


class Mistakes(Case):
    def test_our_own_mistakes_are_not_an_outage(self):
        self.redis.function_flush()
        with self.assertRaises(ResponseError):
            self.gate.check("fg_x")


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
        for filter in self.redis.scan_iter("*:banned"):
            self.redis.delete(filter)
        self.assertTrue(self.gate.check(key, "192.0.2.1").ok)
        keys.sync(self.redis, self.store)
        self.assertEqual(self.gate.check(key, "192.0.2.1").word, "banned")

    def test_an_empty_redis_is_filled_again(self):
        made = [keys.new(self.redis, self.store, f"owner{n}", "team") for n in range(50)]
        self.store.keys.update_many({}, {"$unset": {"changed": 1}})
        for key in self.redis.scan_iter("*:key:*"):
            self.redis.delete(key)
        self.assertEqual(keys.sync(self.redis, self.store), 0)
        self.assertEqual(keys.sync(self.redis, self.store, everything=True), 50)
        self.assertEqual({self.gate.check(key).word for key in made}, {"ok"})

    def test_making_a_key_while_redis_is_away(self):
        nowhere = Redis(port=1, decode_responses=True)
        key = keys.new(nowhere, self.store, "ada", "free")
        keys.sync(self.redis, self.store)
        self.assertTrue(self.gate.check(key).ok)
```
:::

:::solution lab/lost.py
```python
"""Kill the primary while its replica is a moment behind. What was confirmed, and is gone?  python -m lab.lost"""

import threading
import time

from redis import Redis
from redis.exceptions import RedisError

from flashgate.db import connect

from .servers import healthy, line, primary, signal


def experiment(how: str) -> None:
    old = healthy()
    other = 6391 + 6392 - old
    redis = connect(1)
    redis.flushdb()
    redis.config_set("min-replicas-to-write", 1 if how == "min-replicas" else 0)
    redis.config_set("min-replicas-max-lag", 1)
    confirmed, refused, stop = [], 0, threading.Event()

    def write() -> None:
        nonlocal refused
        n = 0
        while not stop.is_set():
            n += 1
            try:
                redis.set(f"n{n}", 1)
                if how != "WAIT" or redis.wait(1, 100) >= 1:
                    confirmed.append(n)
                else:
                    refused += 1
            except RedisError:
                refused += 1
                time.sleep(0.01)

    writer = threading.Thread(target=write)
    writer.start()
    time.sleep(1)
    line(other, up=False)
    time.sleep(3)
    signal(old, "KILL")
    begin = time.monotonic()
    line(other, up=True)
    while primary() in (old, 0):
        time.sleep(0.05)
    away = time.monotonic() - begin
    time.sleep(0.5)
    stop.set()
    writer.join()
    healthy()
    there = {int(key[1:]) for key in connect(1).scan_iter(count=5000)}
    lost = [n for n in confirmed if n not in there]
    print(f"{how:<13}{len(confirmed):>10,} confirmed{len(lost):>8,} lost{away:>8.1f} s without a primary", flush=True)
    for port in (old, other):
        Redis(port=port).config_set("min-replicas-to-write", 0)


for how in ("nothing", "min-replicas", "WAIT"):
    experiment(how)
connect(1).flushdb()
```
:::

:::solution lab/outage.py
```python
"""Customers at the gate while the primary dies.  python -m lab.outage"""

import threading
import time
from collections import Counter

from flashgate import keys
from flashgate.db import connect, deploy, store
from flashgate.gate import Gate

from .servers import healthy, signal

old = healthy()
redis, exact = connect(1), store("flashgate_lab")
redis.flushdb()
exact.client.drop_database(exact.name)
deploy(redis, exact)
good, bad = keys.new(redis, exact, "ada", "large"), keys.new(redis, exact, "eve", "large")
keys.revoke(redis, exact, bad)
gate, seconds, stop = Gate(redis, exact), {}, threading.Event()
begin = time.monotonic()


def customer(key: str) -> None:
    while not stop.is_set():
        asked = time.monotonic()
        answer = gate.check(key)
        took = time.monotonic() - asked
        second = seconds.setdefault(int(asked - begin), (Counter(), []))
        second[0][f"{answer.word} ({answer.by})"] += 1
        second[1].append(took)
        time.sleep(0.02)


crowd = [threading.Thread(target=customer, args=[key]) for key in (good, bad)]
[thread.start() for thread in crowd]
time.sleep(2)
signal(old, "KILL")
time.sleep(5)
stop.set()
[thread.join() for thread in crowd]
columns = ["ok (redis)", "ok (memory)", "revoked (redis)", "revoked (memory)"]
print("second" + "".join(f"{column:>18}" for column in columns) + f"{'slowest':>12}")
for second, (words, took) in sorted(seconds.items()):
    print(
        f"{second:<6}" + "".join(f"{words.pop(column, 0):>18}" for column in columns) + f"{max(took) * 1000:>9.0f} ms"
    )
    assert not words, words  # nobody got any other answer
exact.client.drop_database(exact.name)
```
:::

:::solution lab/servers.py
```python
"""Doing bad things to the servers in the container."""

import subprocess
import time

from redis import Redis
from redis.exceptions import RedisError
from redis.sentinel import Sentinel

SENTINEL = Sentinel([("127.0.0.1", port) for port in (6491, 6492, 6493)], socket_timeout=0.5)


def signal(port: int, name: str) -> None:
    """KILL ends it at once, without a last word to anybody."""
    command = f"kill -{name} $(cat /data/{port}/pid)"
    subprocess.run(["docker", "compose", "exec", "-T", "redis", "sh", "-c", command], check=True)


def line(replica: int, up: bool) -> None:
    """Cut the line between the primary and its replica, or mend it. (The replica gets a wrong password.)"""
    server = Redis(port=replica)
    server.config_set("masteruser", "default" if up else "nobody")
    server.config_set("masterauth", "" if up else "wrong")
    if not up:
        Redis(port=6391 + 6392 - replica).execute_command("CLIENT", "KILL", "TYPE", "replica")


def primary() -> int:
    """The port of the server that's in charge, or 0 if there's none just now."""
    try:
        return SENTINEL.discover_master("gate")[1]
    except RedisError:
        return 0


def healthy() -> int:
    """Wait until there's a primary with a replica that keeps up. Returns the port of the primary."""
    while True:
        try:
            port = primary() or 1
            info = Redis(port=port, socket_timeout=0.5).info("replication")
            fine = info["role"] == "master" and info.get("slave0", {}).get("state") == "online"
            if fine and info["slave0"]["lag"] <= 1 and SENTINEL.discover_slaves("gate"):
                return port
        except (RedisError, KeyError):
            pass
        time.sleep(0.3)
```
:::

Not needed any more: `lab/dying.py`, `lab/events.py`, `lab/killed.py`.

## Self-check

> [!CHECK]
> - What does it mean that Redis confirmed a write?
> - What does `min-replicas-to-write` cost?
> - Why is it safe to say everything again every five seconds?
> - Why is `except RedisError` dangerous in a fallback?

## Checkpoint

One server can die, and the customers don't notice. But all the work is still done by one Redis. In F2.6 the work is split among three, with three more to take over, and then all of them get killed, one after the other, for 40 seconds, while a judge counts.
