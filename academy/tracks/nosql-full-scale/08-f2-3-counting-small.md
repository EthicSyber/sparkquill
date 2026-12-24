---
title: "F2.3: A million things in two megabytes"
group: "Level 2: Running (flashgate)"
summary: Keep out a million addresses with a filter that's sometimes wrong, make sure that nobody innocent pays for it, and count visitors without remembering them.
decks: [nosql]
labs: [linux-networking]
tags: [nosql, redis, mongodb, python]
---
## What you'll build

Somebody tries keys. Thousands an hour, from many addresses. You want to know who it is, and to keep them out:

```text
$ python -m flashgate knocking
203.0.113.9       1,000
198.51.100.0        332
198.51.100.1         92
198.51.100.2         57
198.51.100.3         46
$ python -m flashgate ban 203.0.113.9 "tries keys"
$ python -m flashgate check $(cat key.log) 203.0.113.9
banned, 0 left
$ python -m flashgate seen $(cat key.log)
about 37 addresses
```

The last line can tell you that a key was leaked: a customer who always comes from three addresses is suddenly there from 900.

There are lists out there with a million bad addresses. And for each request, the gate has to ask whether the visitor is on it. In Redis, everything is in memory, and memory costs money. So how much does it cost to know a million things?

```text
$ python -m lab.memory
                        memory     innocent people stopped
a set                  39.6 MB               0 of 100,000
filter, 1%              1.4 MB             504 of 100,000
filter, 0.1%            2.0 MB              49 of 100,000

                        memory         different addresses
a set                  4.69 MB                     100,000
a HyperLogLog          0.01 MB                      99,239
```

Twenty times less memory, if you accept an answer that's **sometimes wrong**. This lesson is about accepting that, without doing harm to anybody.

## What you'll learn

- **Bloom filters**: "surely not" and "maybe"
- Putting an exact check behind an inexact one
- **HyperLogLog**: how many different ones, without knowing which
- **Top-K**: who comes most often
- Which data belongs in Redis, and which in MongoDB

## Step 1: a filter

A **Bloom filter** is a long row of bits, all 0 at first. To add an address, you calculate a few positions from it, seven for example, and set those bits to 1. To ask for one, you calculate the same positions and look:

- one of the bits is 0: this address was **surely never added**
- all of them are 1: it was **probably** added. Or others happen to have set the same bits.

So it's wrong in one direction only. `lab/memory.py` checks that with all one million: not one bad address was missed. Of 100,000 innocent ones, about 500 were stopped. You asked for at most one percent, and got half of that, because the filter still has some room. Ten times fewer mistakes cost only half as much memory again.

A filter never holds the addresses themselves. So it can't list them, and it **can't forget one**. If you set a bit back to 0, you'd remove others that share it.

## Step 2: where the truth is

"Sometimes wrong" isn't good enough to lock somebody out. So there are two places. MongoDB has the list, with the reason and the date. Redis has the filter:

```python
def ban(redis: Redis, store: Database, address: str, why: str) -> None:
    address = clean(address)
    entry = {"why": why, "at": datetime.now(UTC)}
    store.bans.update_one({"_id": address}, {"$setOnInsert": entry}, upsert=True)
    pipe = redis.pipeline(transaction=False)
    for part in shards():  # every shard has the whole list, so a request needs to ask only one server
        pipe.execute_command("BF.INSERT", banned(part), "CAPACITY", ROOM, "ERROR", WRONG, "ITEMS", address)
    pipe.execute()
```

First the truth, then the copy. If the program dies in between, the address is on the list and not in the filter. That's a gap, and in F2.5 you'll close it with a program that copies again.

The function in Redis says "maybe banned" and stops:

```lua
if address ~= '' and args[4] ~= '1' and redis.call('BF.EXISTS', keys[5], address) == 1 then
    return { 'maybe banned', 0, 0 }
end
```

Then, and only then, the gate asks MongoDB. If the address isn't on the list there, the gate comes back with `sure=1`:

```python
for sure in (0, 1):
    args = [cost, ticket, address, sure, *([] if now is None else [now])]
    word, left, wait = self.redis.fcall("fg_check", len(names), *names, *args)
    if word != "maybe banned":
        break
    if addresses.is_banned(self.store, address):
        return Answer("banned")
```

For 99 of 100 honest visitors nothing changes: one trip. One in a hundred pays with two more, a few milliseconds. And nobody is locked out by mistake.

> [!TIP]
> This is a pattern worth remembering: **a fast "surely not" in front of a slow, exact answer.** Databases do that inside, too. In level 3 you'll put such a filter in front of each file of your own storage engine, and save most of the reading.

`free` takes an address off the list in MongoDB. The filter still says "maybe", MongoDB says no, and the visitor gets in, a bit slower than others.

## Step 3: why sixty-four filters?

`pipe.execute()` above adds the address to 64 filters, one for each number in braces. That looks like waste, and it is: 64 times the memory. For our own list of a few thousand addresses, that's about a megabyte.

The reason is the trip. A function can only touch keys that live together. If the filter had a place of its own, then every request would need two trips, one for the filter and one for the key. Copies that are read ten thousand times a second and written ten times a day are cheap.

For a list with a million addresses, you'd decide differently. 64 times 1.4 megabytes are 90. That's still not much, but adding one address costs 64 commands, and loading the list takes 64 million. Then, a filter in the memory of each gate would be the better place.

## Break it: the filter alone

What if you leave out the check in MongoDB? `test_a_filter_that_is_wrong_locks_nobody_out` builds the worst filter there is, one that says "maybe" to all innocent addresses:

```python
def test_a_filter_that_is_wrong_locks_nobody_out(self):
    """The worst filter of all says "maybe" to everybody."""
    innocent = [f"198.51.100.{n}" for n in range(100)]
    self.redis.execute_command("BF.MADD", banned(shard(keys.id_of(self.key))), *innocent)
    got = [self.gate.check(self.key, address) for address in innocent]
    self.assertEqual({answer.word for answer in got}, {"ok"})
```

Now take the check out, and run it:

```text
$ sed -i 's/if addresses.is_banned(self.store, address):/if True:/' flashgate/gate.py
$ python -m unittest -k locks_nobody 2>&1 | grep -A4 ^Assert
AssertionError: Items in the first set but not the second:
'banned'
Items in the second set but not the first:
'ok'
```

Without this test, you'd hear about it from your customers. With one percent wrong and 100,000 visitors, a thousand people can't get in. They write to you that it "doesn't work", and on your computer it does. (Put the line back.)

## Step 4: how many different ones

"From how many addresses was this key used today?" Exactly, that needs a set with all of them. A **HyperLogLog** gives you the number without the set.

The idea: turn each address into a random number, and look at how many zeros it begins with. Half of all numbers begin with one zero, a quarter with two, one in a thousand with ten. If the longest run you've ever seen is ten zeros, you've probably seen about a thousand **different** ones. The same address again gives the same number, and changes nothing. One such guess is rough, so Redis makes 16,384 of them and takes an average.

```lua
if address ~= '' and redis.call('PFADD', keys[4], address) == 1 then
    redis.call('EXPIRE', keys[4], 86400, 'NX')
end
```

It never needs more than about 12 kilobytes, for a thousand addresses or for a billion, and it's usually right to within one percent. The table above shows both. `EXPIRE` with `NX` sets the end only once, 24 hours after the first address, so "today" means "since the first use".

You can also put them together. `PFCOUNT` of seven days counts everybody once who came on any of them. In F1.5 you saw that different people can't be added up over days. This is the way to do it.

## Step 5: who comes most often

Wrong keys come from many addresses, and nearly all of them only once. You want the top 20. **Top-K** keeps that list. It counts all addresses in a small table where several share a cell, and it remembers the names of only the largest:

```python
def knocked(redis: Redis, address: str) -> None:
    """Somebody came with a key that doesn't exist. Remember who does that most."""
    top = knocks(shard(sha256(address.encode()).hexdigest()))
    try:
        redis.execute_command("TOPK.INCRBY", top, address, 1)
```

Each address always goes to the same one of 64 lists, chosen by its fingerprint. So its count is in one place, and to see the top of all of them, the program puts the lists together and sorts.

This is asked after a wrong key, as an extra trip. That's fine: whoever guesses keys may wait.

## Step 6: what lives where

| | Redis | MongoDB |
|---|---|---|
| Banned addresses | a filter, for speed | the list, with why and since when |
| Different visitors, who knocks | roughly, for a day | nothing |
| API keys | everything | nothing |

The last line should make you nervous. If this Redis is gone, all customers are gone. That's for the next lesson.

The header `X-Real-IP` in `server.py` needs a word, too. The gate believes it, because only your own web server can reach the gate. If a stranger could send it, they'd choose their own address with every request, and they could get anybody they like banned.

```text
$ python -m unittest 2>&1 | tail -3
Ran 16 tests in 3.399s

OK
```

## Practice

**1.** The filter has room for 10,000 addresses. What happens with number 10,001?

:::answer
In Redis, the filter grows: a second one is put behind the first, twice as large, and both are asked. It works, but it needs more time and memory than one filter of the right size. So give it the number you expect, and a bit more. Many other Bloom filters can't grow. They fill up with ones, and in the end they say "maybe" to everybody.
:::

**2.** After a year of banning and freeing, half of the filter is addresses that were freed long ago. What do you do?

:::answer
Build a new filter under another name from the list in MongoDB, and then put it in the place of the old one with `RENAME`, which happens in one step. That's possible because the filter is a copy. There's also a **cuckoo filter** (`CF.` in Redis), which can delete. Even then, it's good to be able to build a copy again.
:::

**3.** Which of these may be roughly right: how much a customer has to pay, how many people saw a page, whether a user name is still free, whether a user name is **probably** taken while somebody is typing?

:::answer
The page: yes, nobody cares about one percent. The hint while typing: yes, as long as the exact check comes when they press the button. Whether a name is free: no, two people would get the same one, or somebody couldn't have a name that's free. Money: never. That's what F2.4 is about.
:::

## The files

`gate.py` now has a class, because the gate needs both databases. All tests changed with it. MongoDB is new in `compose.yml`, so run `docker compose up -d --wait` again, and `python -m flashgate deploy`.

:::solution compose.yml
```yaml
services:
  redis:
    image: redis:8
    command: redis-server --port 6391 --appendonly yes
    ports: ["127.0.0.1:6391:6391"]
    volumes: ["redis:/data"]
    healthcheck: { test: redis-cli -p 6391 ping, interval: 1s, retries: 30 }
  mongo:
    image: mongo:8
    ports: ["127.0.0.1:27032:27017"]
    volumes: ["mongo:/data/db"]
    healthcheck: { test: "mongosh --quiet --eval 'db.hello().ok'", interval: 2s, retries: 30 }
volumes:
  redis:
  mongo:
```
:::

:::solution requirements.txt
```text
redis>=6.4
pymongo>=4.10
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
serve [PORT]         answer over HTTP
"""

import sys

from . import addresses, keys
from .db import connect, deploy, store
from .gate import Gate
from .server import server


def main(command: str = "", *args: str) -> None:
    redis, exact = connect(), store()
    gate = Gate(redis, exact)
    match command, *args:
        case ["deploy"]:
            deploy(redis)
            print("the gate is loaded")
        case ["new", owner, plan]:
            print(keys.new(redis, owner, plan))
        case ["check", key, *address]:
            answer = gate.check(key, *address)
            print(f"{answer.word}, {answer.left} left" + (f", wait {answer.wait:.1f} s" if answer.wait else ""))
        case ["revoke", key]:
            keys.revoke(redis, key)
        case ["ban", address, why]:
            addresses.ban(redis, exact, address, why)
        case ["free", address]:
            addresses.free(exact, address)
        case ["knocking"]:
            for address, times in addresses.knocking(redis)[:5]:
                print(f"{address:<16}{times:>7,}")
        case ["seen", key]:
            print(f"about {gate.seen_from(key):,} addresses")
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

from datetime import UTC, datetime
from hashlib import sha256
from ipaddress import ip_address

from pymongo.database import Database
from redis import Redis
from redis.exceptions import ResponseError

from .db import banned, shard, shards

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
    pipe = redis.pipeline(transaction=False)
    for part in shards():  # every shard has the whole list, so a request needs to ask only one server
        pipe.execute_command("BF.INSERT", banned(part), "CAPACITY", ROOM, "ERROR", WRONG, "ITEMS", address)
    pipe.execute()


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


def deploy(redis: Redis) -> None:
    redis.function_load(CODE.read_text(), replace=True)


def shard(id: str) -> str:
    return f"{{{int(id[:4], 16) % SHARDS:02}}}"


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
-- the banned addresses.
-- ARGS: what the request costs, a ticket if it wants a slot, the address it comes from,
-- 1 if somebody has made sure that this address isn't banned, 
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
    local cost, ticket, address, now = tonumber(args[1]), args[2], args[3], clock(args[5])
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
from .db import banned, name, shard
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
        names += [banned(shard(id))]
        for sure in (0, 1):
            args = [cost, ticket, address, sure, *([] if now is None else [now])]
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

:::solution flashgate/server.py
```python
"""The gate over HTTP. A web server asks it about each request (nginx: auth_request) and passes on what gets a 200."""

import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .addresses import clean
from .gate import Gate

STATUS = {"ok": 200, "slow down": 429, "too many at once": 429, "too large": 413, "banned": 403}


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
        self.redis = connect("redis://127.0.0.1:6391/1")
        self.redis.flushdb()
        deploy(self.redis)
        self.addCleanup(self.redis.close)
        self.store = store("flashgate_test")
        self.store.client.drop_database(self.store.name)
        self.addCleanup(self.store.client.close)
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
        self.key = keys.new(self.redis, "ada", "large")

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
        key = keys.new(self.redis, "ada", "free")
        self.assertEqual(self.gate.check(key), ("ok", 9, 0))
        keys.revoke(self.redis, key)
        self.assertEqual(self.gate.check(key).word, "revoked")

    def test_what_is_no_key(self):
        for wrong in ("", "fg_", "fg_" + "x" * 32, "*", "{07}"):
            self.assertEqual(self.gate.check(wrong).word, "unknown")
        with self.assertRaises(keys.Refused):
            keys.revoke(self.redis, "fg_nothing")
        with self.assertRaises(keys.Refused):
            keys.new(self.redis, "ada", "gold")

    def test_the_key_itself_is_nowhere_in_redis(self):
        key = keys.new(self.redis, "ada", "free")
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

        key = keys.new(self.redis, "ada", "free")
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
        self.key = keys.new(self.redis, "ada", "free")  # one a second, ten at once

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
        self.key = keys.new(self.redis, "ada", "free")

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

:::solution lab/memory.py
```python
"""A million banned addresses, exactly and roughly.  python -m lab.memory"""

import random
from ipaddress import IPv4Address

from flashgate.db import connect

COUNT, INNOCENT = 1_000_000, 100_000


def chunks(items: list[str], size: int = 10_000):
    return (items[n : n + size] for n in range(0, len(items), size))


redis = connect("redis://127.0.0.1:6391/1")
redis.flushdb()
numbers = random.Random(3).sample(range(1 << 24, 200 << 24), COUNT + INNOCENT)
all_of_them = [str(IPv4Address(n)) for n in numbers]
bad, good = all_of_them[:COUNT], all_of_them[COUNT:]

print(f"{'':<20}{'memory':>10}{'innocent people stopped':>28}")
for name, wrong in (("a set", None), ("filter, 1%", 0.01), ("filter, 0.1%", 0.001)):
    add, ask = ("SADD", "SMISMEMBER") if wrong is None else ("BF.MADD", "BF.MEXISTS")
    if wrong:
        redis.execute_command("BF.RESERVE", name, wrong, COUNT)
    for part in chunks(bad):
        redis.execute_command(add, name, *part)
    stopped = sum(sum(redis.execute_command(ask, name, *part)) for part in chunks(good))
    missed = sum(len(part) - sum(redis.execute_command(ask, name, *part)) for part in chunks(bad))
    assert missed == 0
    print(f"{name:<20}{redis.memory_usage(name, samples=0) / 1e6:>7.1f} MB{stopped:>16,} of {INNOCENT:,}")

print(f"\n{'':<20}{'memory':>10}{'different addresses':>28}")
for name, add, count in (("a set", "SADD", "SCARD"), ("a HyperLogLog", "PFADD", "PFCOUNT")):
    redis.delete(name)
    for part in chunks(good):
        redis.execute_command(add, name, *part)
    print(f"{name:<20}{redis.memory_usage(name, samples=0) / 1e6:>7.2f} MB{redis.execute_command(count, name):>28,}")
redis.flushdb()
```
:::

Not needed any more: `lab/border.py`.

## Self-check

> [!CHECK]
> - In which direction can a Bloom filter be wrong?
> - What does an honest visitor pay when the filter is wrong?
> - Why can't you take an address out of the filter?
> - How can something count without remembering what it has seen?

## Checkpoint

Rough numbers for rough questions, and an exact check where it hurts somebody. In F2.4 there's nothing rough any more: at the end of the month, every request is on a bill, once, although the program that writes the bills keeps dying.
