---
title: "F2.4: Nothing unbilled"
group: "Level 2: Running (flashgate)"
summary: Count every request that passed and bring the counts from Redis to MongoDB exactly once, with a program that may be killed at any moment.
decks: [nosql]
labs: [linux-processes, linux-scheduled-tasks]
tags: [nosql, redis, mongodb, python]
---
## What you'll build

Customers pay for what they use. So at the end of the month there's a bill, and it should be right:

```text
$ python -m flashgate invoice 2026-12
ada           10,680 requests, keys used: 2
ben            2,820 requests, keys used: 1
```

Counting is easy, because Redis sees every request anyway. The hard part is the way from there to MongoDB. There's a program that carries the counts, and programs die: a new version is installed, the computer is restarted, the memory is full. Then something is billed twice, or never.

`lab/dying.py` carries the same 20,000 requests in three ways, with a program that dies now and then:

```text
$ python -m lab.dying
add then delete         61 deaths  used 20,000  billed 20,310
delete then add         38 deaths  used 20,000  billed 19,620
write final numbers     66 deaths  used 20,000  billed 20,000
```

The third one dies just as often, and its bill is right. It has no transaction, and it doesn't know that it died. In this lesson you'll see what makes it right, and it's the most useful idea of this whole level.

## What you'll learn

- "At least once", "at most once", and what to do since there's no "exactly once"
- **Final numbers**: data that can be written twice without harm
- Counts in place of events, and what you lose with them
- What Redis keeps when it's killed

## Step 1: count or write down?

There are two ways to remember what was used. **Events**: one line for each request, in a stream. **Counts**: one number for each key.

```text
$ python -m lab.events
events    26.81 MB for 600,000 requests
counts     0.08 MB for 600,000 requests
```

That's **one minute** of a busy API. Events could tell you later what each request was, and from where. You don't need that for a bill, and it costs 300 times as much. A stream makes sense when each thing matters by itself, like an order or an alarm.

So it's a count. The function that lets a request in counts it, in the same breath:

```lua
-- The bill: one number for each key and minute. A minute that's over never changes again.
redis.call('HINCRBY', keys[6], string.format('%d|%s', now / MINUTE, args[5]), cost)
```

There's no gap between "passed" and "counted". A request that was refused never gets to this line. And the name of the number has the **minute** in it. That's the trick, as you'll see.

## Step 2: two databases, no transaction

The counts have to leave Redis, because memory is expensive and a bill has to last for ten years. So one program reads from Redis, writes to MongoDB, and deletes in Redis. Those are two databases, and no transaction holds both of them. At some point, one has it done and the other hasn't. If the program dies right there, what then?

- **Add, then delete.** It dies in between: MongoDB has the number, and Redis has it still. The next run adds it again. That's **at least once**, and above it's 310 requests too many.
- **Delete, then add.** It dies in between: Redis has deleted, and MongoDB has nothing. That's **at most once**, and above it's 380 too few.

You can't get out of this by changing the order. What you can change is what's written.

## Step 3: final numbers

`$inc` by 60 does something else the second time. `$set` to 60 doesn't. So don't write **what has been added**, but **what it is**. That only works if the number doesn't change any more, because otherwise you'd write a number that's old a moment later.

When does a count stop changing? When its minute is over. That's why the minute is in its name:

```python
def collect(redis: Redis, exact: Database, now: int | None = None) -> int:
    """Bring every minute that's over to MongoDB. Can be killed anywhere, and run twice."""
    this = (now if now is not None else redis.time()[0]) // 60
    moved = 0
    for key in map(bill, shards()):
        done = {field: int(count) for field, count in redis.hscan_iter(key) if int(field.split("|")[0]) <= this - REST}
        if done:
            write(exact, done)
            redis.hdel(key, *done)
            moved += len(done)
    return moved
```
```python
def write(exact: Database, counts: dict[str, int]) -> None:
    """The count of a minute is final, so writing it again changes nothing."""
    changes = []
    for field, count in counts.items():
        minute, id = field.split("|")
        at = datetime.fromtimestamp(int(minute) * 60, UTC)
        changes.append(UpdateOne({"_id": field}, {"$set": {"minute": at, "id": id, "n": count}}, upsert=True))
    exact.usage.bulk_write(changes, ordered=False)
```

`_id` is minute and key, so there's one document for each number. The program can die at any point:

- before writing: nothing has happened, and the next run does it
- between writing and deleting: the next run writes the same number to the same place, and deletes it
- after deleting: done

This is **at least once**, plus work that may be repeated. Together, it's what people mean by "exactly once". The word for work like this is **idempotent**. In F1.3 you did the same with the key of an action.

`collect` waits until a minute has been over for a while. All times come from the clock of one Redis, so no late request can turn up. The extra minute costs nothing, and it'll help in F2.5, when another server with another clock takes over.


## Step 4: the bill

```python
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

One line for each key and minute is a lot, though: with a thousand customers it's over a million a day. In F1.5 you built daily numbers from runs, with a list of days that were done. The same works here, from minutes to days, and then the minutes can go after a few months with a TTL index.

Keys now have a place in MongoDB as well, with their owner. Redis only has what the gate needs to decide:

```python
def new(redis: Redis, exact: Database, owner: str, plan: str) -> str:
    """Make a key. This is the only moment when anybody can read it."""
    if plan not in PLANS:
        raise Refused(f"there's no plan {plan}, only {', '.join(PLANS)}")
    key = "fg_" + secrets.token_urlsafe(24)
    exact.keys.insert_one({"_id": id_of(key), "owner": owner, "plan": plan, "state": "active"})
    redis.hset(name(id_of(key), "key"), mapping={"state": "active", **PLANS[plan]})
    return key
```

First the truth, then the copy, as with the banned addresses.

## Break it: kill Redis

The collector may die. But what if Redis dies, with the counts of the last two minutes in it? Try it. A program asks a thousand times, one after the other, and writes down each yes. Then Redis is killed, without a chance to save anything:

```text
$ python -m lab.killed
1,000 passed, Redis was killed, and 1,000 are on the bill
```

It's all there, because of one word in `compose.yml`: `--appendonly yes`. Every change is written to a file. But it's not quite safe. Redis hands the change to the operating system at once, and tells the disk **once a second** to really write it. If only Redis dies, the operating system still has everything. If the power goes, up to a second is lost.

There's `appendfsync always`, which waits for the disk on every write, and it makes each answer slower. Is a second of requests worth that? For flashgate, no: the company loses a few cents, and no customer pays too much. That's a decision, and it belongs into the contract with yourself: **we may bill too little, never too much**. In F2.6 it's written down as a promise.

> [!WARNING]
> Without `appendonly`, Redis only saves a picture of everything from time to time, by default after an hour if little has changed. For a cache that's fine. For a bill it isn't.

## Step 5: a test that dies

```python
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
```

The collector dies in every second round: before the delete, after it, or after the write. At the end, the bills have to be equal to what the customers really used. `patch.object` puts a dying version in place of the real function, so you can choose exactly where it happens. `kill -9` would hit those moments once in a thousand tries.

And `test_december_ends` is there because of one line in `invoice`. The month after December is January of another year, and that mistake shows up once a year, on the one night when bills are written.

```text
$ python -m unittest 2>&1 | tail -3
Ran 20 tests in 4.817s

OK
```

## Practice

**1.** Two collectors run at the same time, by accident. What goes wrong?

:::answer
Nothing. Both read the same final numbers, both write the same documents, and both delete. The second delete finds nothing. It's wasted work, and no harm. Two collectors with `$inc` would bill nearly everything twice.
:::

**2.** A customer's plan has 100,000 requests a month included. The gate should say no after that. Where do you count it?

:::answer
In the function, with one more number for each key and month, like `{07}:month:3f2a...:2026-12`. The decision needs it with every request, so it has to be in Redis. The bill still comes from the minutes in MongoDB. If Redis loses its data, the number for the month can be added up again from there. It's a copy, and you know how to rebuild it.
:::

**3.** After an accident, the counts of a day may have been written wrong. You still have the log files of the web server. How do you repair it?

:::answer
Count the log files by key and minute, and write those numbers with the same `_id` and `$set`. It doesn't matter what was there before, and you can do it twice. With `$inc`, you'd first have to find out what's wrong with each number. That's one more gift of final numbers: repairing is the same as doing it again.
:::

## The files

Keys are now stored in MongoDB as well, so make new ones. Those from the last lesson have no owner there.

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
invoice MONTH        what everybody has used, for example 2026-12
serve [PORT]         answer over HTTP
"""

import sys
import time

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
                if moved := bills.collect(redis, exact):
                    print(f"{moved} counts", flush=True)
                time.sleep(5)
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

:::solution flashgate/bills.py
```python
"""From counts in Redis to bills in MongoDB, each request once."""

from datetime import UTC, datetime

from pymongo import UpdateOne
from pymongo.database import Database
from redis import Redis

from .db import bill, shards

REST = 2  # minutes. The one that's running is still counted, and the one before may get a late one.


def collect(redis: Redis, exact: Database, now: int | None = None) -> int:
    """Bring every minute that's over to MongoDB. Can be killed anywhere, and run twice."""
    this = (now if now is not None else redis.time()[0]) // 60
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
from redis import Redis

URL = os.environ.get("FLASHGATE_REDIS", "redis://127.0.0.1:6391")
MONGO = os.environ.get("FLASHGATE_MONGO", "mongodb://127.0.0.1:27032/?directConnection=true")
CODE = Path(__file__).with_name("gate.lua")
SHARDS = 64


def connect(url: str = URL) -> Redis:
    """Whoever asks the gate is waiting, so give up early."""
    return Redis.from_url(url, decode_responses=True, socket_connect_timeout=0.25, socket_timeout=0.25)


def store(name: str = "flashgate") -> Database:
    """MongoDB holds what has to be exact and what has to last."""
    return MongoClient(MONGO, tz_aware=True, serverSelectionTimeoutMS=2000)[name]


def deploy(redis: Redis, exact: Database) -> None:
    redis.function_load(CODE.read_text(), replace=True)
    exact.usage.create_index({"minute": 1, "id": 1})
    exact.keys.create_index({"owner": 1})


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

:::solution flashgate/gate.lua
```lua
#!lua name=flashgate

-- May this request pass? One call answers everything, and nobody else gets in between.
-- KEYS: the record of the API key, its clock, its slots, where it was used from,
-- the banned addresses, and the bill of its shard.
-- ARGS: what the request costs, a ticket if it wants a slot, the address it comes from,
-- 1 if somebody has made sure that this address isn't banned, the id of the key,
-- and for tests the time in microseconds.
-- Returns the answer, how much is left, and how many microseconds to wait.
local MINUTE = 60 * 1000 * 1000
local LEASE = 30 * 1000 * 1000 -- a slot that nobody gives back is free again after this

local function clock(given)
    if given then return tonumber(given) end
    local time = redis.call('TIME')
    return tonumber(time[1]) * 1000000 + tonumber(time[2])
end

local function check(keys, args)
    local cost, ticket, address, now = tonumber(args[1]), args[2], args[3], clock(args[6])
    if address ~= '' and args[4] ~= '1' and redis.call('BF.EXISTS', keys[5], address) == 1 then
        return { 'maybe banned', 0, 0 }
    end
    local record = redis.call('HMGET', keys[1], 'state', 'limit', 'burst', 'slots')
    if not record[1] then return { 'unknown', 0, 0 } end
    if record[1] ~= 'active' then return { record[1], 0, 0 } end

    -- Each request pushes the clock of its key forward by `step`. It may run ahead of the real time by `ahead`.
    local step = MINUTE / tonumber(record[2])
    local ahead = step * tonumber(record[3])
    local before = math.max(tonumber(redis.call('GET', keys[2]) or '0'), now)
    local after = before + step * cost
    local left = math.floor((ahead - (before - now)) / step + 1e-6)
    if step * cost > ahead then return { 'too large', left, 0 } end
    if after - now > ahead + 1 then return { 'slow down', left, math.ceil(after - now - ahead) } end

    if ticket ~= '' then
        redis.call('ZREMRANGEBYSCORE', keys[3], '-inf', now)
        if redis.call('ZCARD', keys[3]) >= tonumber(record[4]) and not redis.call('ZSCORE', keys[3], ticket) then
            local first = redis.call('ZRANGE', keys[3], 0, 0, 'WITHSCORES')
            return { 'too many at once', left, tonumber(first[2]) - now }
        end
        redis.call('ZADD', keys[3], string.format('%.0f', now + LEASE), ticket)
        redis.call('PEXPIRE', keys[3], LEASE / 1000)
    end
    redis.call('SET', keys[2], string.format('%.0f', after), 'PX', math.ceil((after - now) / 1000) + 1)
    if address ~= '' and redis.call('PFADD', keys[4], address) == 1 then
        redis.call('EXPIRE', keys[4], 86400, 'NX')
    end
    -- The bill: one number for each key and minute. A minute that's over never changes again.
    redis.call('HINCRBY', keys[6], string.format('%d|%s', now / MINUTE, args[5]), cost)
    return { 'ok', left - cost, 0 }
end

-- The slow request is over. KEYS: the slots.  ARGS: the ticket.
local function leave(keys, args)
    return redis.call('ZREM', keys[1], args[1])
end

redis.register_function('fg_check', check)
redis.register_function('fg_leave', leave)
```
:::

:::solution flashgate/gate.py
```python
"""Asking the gate."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import NamedTuple
from uuid import uuid4

from pymongo.database import Database
from redis import Redis

from . import addresses
from .db import banned, bill, name, shard
from .keys import id_of


class Answer(NamedTuple):
    word: str  # ok, slow down, too many at once, too large, unknown, revoked, banned
    left: int = 0
    wait: float = 0  # seconds until it's worth trying again

    @property
    def ok(self) -> bool:
        return self.word == "ok"


class Gate:
    def __init__(self, redis: Redis, store: Database):
        self.redis, self.store = redis, store

    def check(self, key: str, address: str = "", cost: int = 1, ticket: str = "", now: int | None = None) -> Answer:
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
            if answer.ok:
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
from hashlib import sha256

from pymongo.database import Database
from redis import Redis

from .db import name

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
    exact.keys.insert_one({"_id": id_of(key), "owner": owner, "plan": plan, "state": "active"})
    redis.hset(name(id_of(key), "key"), mapping={"state": "active", **PLANS[plan]})
    return key


def revoke(redis: Redis, exact: Database, key: str) -> None:
    """From the next request on, this key opens nothing."""
    done = exact.keys.update_one({"_id": id_of(key)}, {"$set": {"state": "revoked"}})
    if not done.matched_count:
        raise Refused("there's no such key")
    redis.hset(name(id_of(key), "key"), "state", "revoked")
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
        self.redis = connect("redis://127.0.0.1:6391/1")
        self.redis.flushdb()
        self.addCleanup(self.redis.close)
        self.store = store("flashgate_test")
        self.store.client.drop_database(self.store.name)
        self.addCleanup(self.store.client.close)
        deploy(self.redis, self.store)
        self.gate = Gate(self.redis, self.store)
```
:::

:::solution tests/test_addresses.py
```python
from flashgate import addresses, keys
from flashgate.db import banned, shard

from .base import Case


class Addresses(Case):
    def setUp(self):
        super().setUp()
        self.key = keys.new(self.redis, self.store, "ada", "large")

    def test_ban_and_free(self):
        addresses.ban(self.redis, self.store, "2001:DB8::0:7", "scans us")
        self.assertEqual(self.gate.check(self.key, "2001:db8::7").word, "banned")
        self.assertTrue(self.gate.check(self.key, "2001:db8::8").ok)
        addresses.free(self.store, "2001:db8::7")
        self.assertTrue(self.gate.check(self.key, "2001:db8::7").ok)

    def test_a_filter_that_is_wrong_locks_nobody_out(self):
        """The worst filter of all says "maybe" to everybody."""
        innocent = [f"198.51.100.{n}" for n in range(100)]
        self.redis.execute_command("BF.MADD", banned(shard(keys.id_of(self.key))), *innocent)
        got = [self.gate.check(self.key, address) for address in innocent]
        self.assertEqual({answer.word for answer in got}, {"ok"})
        self.assertGreaterEqual(got[-1].left, 900)

    def test_from_how_many_addresses(self):
        for n in range(500):
            self.gate.check(self.key, f"192.0.2.{n % 250}")
        self.assertAlmostEqual(self.gate.seen_from(self.key), 250, delta=10)

    def test_who_knocks(self):
        for n in range(300):
            self.gate.check("fg_guess", f"198.51.100.{n % 100}")
        for _ in range(50):
            self.gate.check("fg_guess", "203.0.113.9")
        first, second, *_ = addresses.knocking(self.redis)
        self.assertEqual(first, ("203.0.113.9", 50))
        self.assertEqual(second[1], 3)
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
        self.assertEqual([key for key in self.redis.scan_iter() if key.endswith(":bill")], [])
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
        self.assertEqual(self.gate.check(key), ("ok", 9, 0))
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
        self.assertEqual(self.ask(0), ("slow down", 0, 1.0))
        self.assertEqual(self.ask(0.75), ("slow down", 0, 0.25))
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
        self.assertEqual(self.ask(0, 11), ("too large", 10, 0))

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

:::solution lab/dying.py
```python
"""Three ways to carry counts from Redis to MongoDB, by a program that dies now and then.  python -m lab.dying"""

import random

from flashgate.db import connect, store

ROUNDS, EACH = 2000, 10


class Dies(Exception):
    pass


def maybe_die(dice: random.Random) -> None:
    if dice.random() < 0.02:
        raise Dies


def add_then_delete(redis, exact, dice) -> None:
    n = int(redis.get("count") or 0)
    maybe_die(dice)
    exact.bill.update_one({"_id": "ada"}, {"$inc": {"n": n}}, upsert=True)
    maybe_die(dice)
    redis.decrby("count", n)


def delete_then_add(redis, exact, dice) -> None:
    n = int(redis.getdel("count") or 0)
    maybe_die(dice)
    exact.bill.update_one({"_id": "ada"}, {"$inc": {"n": n}}, upsert=True)


def write_final_numbers(redis, exact, dice) -> None:
    """Each round has its own name, and its number doesn't change any more."""
    for name, n in redis.hgetall("counts").items():
        maybe_die(dice)
        exact.bill.update_one({"_id": name}, {"$set": {"n": int(n)}}, upsert=True)
        maybe_die(dice)
        redis.hdel("counts", name)


redis, exact = connect("redis://127.0.0.1:6391/1"), store("flashgate_lab")
for carry in (add_then_delete, delete_then_add, write_final_numbers):
    redis.flushdb()
    exact.client.drop_database(exact.name)
    dice, deaths = random.Random(5), 0
    for round in range(ROUNDS):
        redis.incrby("count", EACH)
        redis.hincrby("counts", f"round {round}", EACH)
        try:
            carry(redis, exact, dice)
        except Dies:
            deaths += 1
    carry(redis, exact, random.Random(1))
    billed = sum(row["n"] for row in exact.bill.find())
    print(f"{carry.__name__.replace('_', ' '):<22}{deaths:>4} deaths  used {ROUNDS * EACH:,}  billed {billed:,}")
redis.flushdb()
exact.client.drop_database(exact.name)
```
:::

:::solution lab/events.py
```python
"""A minute of traffic: one event for each request, or one number for each key.  python -m lab.events"""

from flashgate.db import connect

REQUESTS, KEYS = 600_000, 1000

redis = connect("redis://127.0.0.1:6391/1")
redis.flushdb()
for first in range(0, REQUESTS, 10_000):
    pipe = redis.pipeline(transaction=False)
    for n in range(first, first + 10_000):
        pipe.xadd("events", {"key": f"{n % KEYS:032x}", "cost": 1})
    pipe.execute()
for n in range(KEYS):
    redis.hset("counts", f"29966667|{n:032x}", REQUESTS // KEYS)
for name in ("events", "counts"):
    print(f"{name:<8}{redis.memory_usage(name, samples=0) / 1e6:>7.2f} MB for {REQUESTS:,} requests")
redis.flushdb()
```
:::

:::solution lab/killed.py
```python
"""Kill Redis right after a thousand requests, and look at the bill.  python -m lab.killed"""

import subprocess
import time

from redis.exceptions import RedisError

from flashgate import bills, keys
from flashgate.db import connect, store
from flashgate.gate import Gate

redis, exact = connect(), store("flashgate_lab")
exact.client.drop_database(exact.name)
gate, key = Gate(redis, exact), keys.new(redis, exact, "ada", "large")
passed = sum(gate.check(key).ok for _ in range(1000))
subprocess.run(["docker", "compose", "kill", "-s", "KILL", "redis"], check=True, capture_output=True)
subprocess.run(["docker", "compose", "start", "redis"], check=True, capture_output=True)
while True:
    try:
        redis.ping()
        break
    except RedisError:
        time.sleep(0.1)
bills.collect(redis, exact, now=int(time.time()) + 600)
billed = sum(row["n"] for row in exact.usage.find({"id": keys.id_of(key)}))
print(f"{passed:,} passed, Redis was killed, and {billed:,} are on the bill")
exact.client.drop_database(exact.name)
```
:::

Not needed any more: `lab/memory.py`.

## Self-check

> [!CHECK]
> - Why doesn't it help to change the order of writing and deleting?
> - What makes a number final?
> - What does "idempotent" mean, in one sentence?
> - What's lost if Redis is killed, and what if the power goes?

## Checkpoint

Each request is on one bill, no matter who dies. Except for one case: when Redis dies, the counts are safe, but for that long the gate is closed. No customer gets in. In F2.5 there's a second Redis, and you'll find out what gets lost when it takes over.
