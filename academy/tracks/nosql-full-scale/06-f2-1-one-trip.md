---
title: "F2.1: One trip"
group: "Level 2: Running (flashgate)"
summary: Build a gate that every request to an API has to pass, measure what it costs to ask Redis five questions in place of one, and put the whole decision into a function that runs inside Redis.
decks: [nosql]
labs: [linux-networking]
tags: [nosql, redis, python]
---
## What you'll build

A company sells an API. Every request comes with a key, and somebody has to decide: does this key exist, may it still be used, and has it asked too often? That's **flashgate**. It stands in front of the API, and for every single request the customer waits for it. Six thousand times a minute, or sixty thousand.

So this level is about a place where time matters more than anything. In level 1 you designed documents. Here you design **trips**: how often does a program ask, and what can happen between two questions?

```text
$ python -m flashgate deploy
the gate is loaded
$ python -m flashgate new ada free | tee key.log
fg_j-wMnQlAZzwQxM4mAG0TQlKGkaxXjLU1
$ python -m flashgate check $(cat key.log)
ok, 59 left
$ python -m flashgate check fg_guess
unknown, 0 left
$ python -m flashgate revoke $(cat key.log); python -m flashgate check $(cat key.log)
revoked, 0 left
```

And over HTTP, as a web server would ask:

```text
$ curl -si -H "Authorization: Bearer $(cat ben.log)" localhost:8391 | tr -d '\r' | grep -v '^[SD]'
HTTP/1.1 200 OK
Content-Length: 3
X-Left: 59

ok
```

## What you'll learn

- To count trips, and why they decide how fast you are
- **Race conditions** between two questions, measured
- **Redis Functions**: a small program that lives in the database
- To store keys so that a thief can't use them
- To give up early when somebody is waiting

## Step 1: keys that nobody can steal

A key is like a password. If somebody gets a copy of your Redis, they shouldn't get the keys of all customers as well. So only a fingerprint of the key is stored, made with SHA-256:

```python
def id_of(key: str) -> str:
    """What we store in place of the key. Nobody can get from here back to the key."""
    return sha256(key.encode()).hexdigest()[:32]
```
```python
def new(redis: Redis, owner: str, plan: str) -> str:
    """Make a key. This is the only moment when anybody can read it."""
    if plan not in PLANS:
        raise Refused(f"there's no plan {plan}, only {', '.join(PLANS)}")
    key = "fg_" + secrets.token_urlsafe(24)
    redis.hset(name(id_of(key), "key"), mapping={"owner": owner, "state": "active", "limit": PLANS[plan]})
    return key
```

For passwords, a fast hash like this is wrong, because people choose passwords that can be guessed. A key from `secrets.token_urlsafe(24)` has 192 random bits. Nobody guesses that, however fast they try. And we need the speed, since the key is hashed for every request.

The letters `fg_` at the front are there for people. Whoever finds `fg_...` in a public repository knows what it is, and tools that search for leaked secrets can know it too.

## Step 2: names

```python
def name(id: str, what: str) -> str:
    """{07}:key:3f2a... Everything about one API key begins with the same number in braces. F2.6 shows why."""
    return f"{{{int(id[:4], 16) % SHARDS:02}}}:{what}:{id}"
```

Redis has no tables. The name of a key is all the order there is, so it's made in one place. `{07}` is a number from 0 to 63 that comes from the fingerprint. For now it does nothing. It'd be hard to add later, though, when a million names are out there, so it's there from the first day. In F2.6 it decides on which server the key lives.

## Step 3: the obvious way, and its price

To decide, the program needs to know: is the key active, what's its limit, how much has it used? Then it counts one more, and the first time, it sets when the counter ends. Five questions. Here it is, one by one:

```python
def one_by_one(redis, key: str) -> bool:
    id = keys.id_of(key)
    if redis.hget(name(id, "key"), "state") != "active":
        return False
    limit = int(redis.hget(name(id, "key"), "limit"))
    if int(redis.get(name(id, "used")) or 0) >= limit:
        return False
    if redis.incr(name(id, "used")) == 1:
        redis.expire(name(id, "used"), 60)
    return True
```

On your computer, Redis answers in a tenth of a millisecond, and you wouldn't notice a thing. In a data centre, the line between two machines takes longer. `lab/line.py` is such a line: a small program in the middle that delays everything by half a millisecond each way. Now there are three ways to ask, and two columns:

```text
$ python -m lab.trips
                   one request    500 at once, limit 60
one by one              7.6 ms               68 passed
in one go               2.1 ms               60 passed
with a function         2.0 ms               60 passed
```

**On the left**: seven milliseconds against less than two. Redis has the same work in all three cases. The rest is waiting for the line. In a pipeline, the program sends all its commands in one go and gets all the answers in one go. With a function it sends one command.

> [!NOTE]
> Speed in Redis is the number of trips. Before you make a command faster, count how often you ask.

## Break it: between two questions

**On the right**, fifty threads use the same key at the same time. The limit is 60 requests a minute. One by one, more than 60 get through. Two threads read "59 used", both see that there's room for one more, and both go through. Between the question and the count there's a gap, and at that moment somebody else stands in it.

It's a few too many here. On a slower line the gap is wider, and with more threads more fit into it. It's the same mistake as **write skew** in F1.3: look first, act later.

The pipeline doesn't have the gap, because it counts first and looks afterwards. But look at what it does to people who come too often:

```python
def in_one_go(redis, key: str) -> bool:
    """A pipeline: ask for everything, count in any case, and decide here."""
    id = keys.id_of(key)
    pipe = redis.pipeline()
    pipe.hmget(name(id, "key"), "state", "limit").incr(name(id, "used")).expire(name(id, "used"), 60, nx=True)
    (state, limit), used, _ = pipe.execute()
    return state == "active" and used <= int(limit)
```

It counts refused requests as well. A program that tries again every second is never let in until the counter ends. And it counts for keys that don't exist: whoever sends a million invented keys gets a million counters in your memory. A pipeline can't say "only if". That needs a decision, and the decision has to be made where the data is.

## Step 4: the decision moves in

```lua
#!lua name=flashgate

-- May this request pass? One call answers everything, and nobody else gets in between.
-- KEYS: the record of the API key, its counter.  ARGS: how much the request costs.
-- Returns the answer, how much is left, and how many milliseconds to wait.
local WINDOW = 60000

local function check(keys, args)
    local cost = tonumber(args[1])
    local record = redis.call('HMGET', keys[1], 'state', 'limit')
    if not record[1] then return { 'unknown', 0, 0 } end
    if record[1] ~= 'active' then return { record[1], 0, 0 } end

    local limit, used = tonumber(record[2]), tonumber(redis.call('GET', keys[2]) or '0')
    if used + cost > limit then return { 'slow down', limit - used, redis.call('PTTL', keys[2]) } end
    redis.call('INCRBY', keys[2], cost)
    if used == 0 then redis.call('PEXPIRE', keys[2], WINDOW) end
    return { 'ok', limit - used - cost, 0 }
end

redis.register_function('fg_check', check)
```

That's Lua, a small language that Redis has inside. You need to know five things to read it: `local` makes a variable, `KEYS` and `ARGS` come as lists that start at **1**, `..` joins texts, `redis.call` runs a command, and a value that isn't there comes back as `false`.

While a function runs, **nobody else is served**. That's why there's no gap. It's also why a function has to be short: if it takes a second, everybody waits for a second.

Then there's the order of the lines. Everything that can end in a refusal comes first, and the first change comes after the last refusal. A refused request leaves no trace, not even a counter.

`deploy` loads the library into the server, where it stays. Redis saves it with the data and copies it to replicas:

```python
def deploy(redis: Redis) -> None:
    redis.function_load(CODE.read_text(), replace=True)
```

> [!NOTE]
> You may know `EVAL` with a script in it. That works the same, but the script belongs to the program that sends it, and Redis only keeps it for a while. A function belongs to the database. It has a name, it's loaded once when you deploy, and `FUNCTION LIST` shows what's there.

All keys that a function touches have to come in through `KEYS`. Redis on one server doesn't check that. A cluster does, so it's a good habit.

## Step 5: how much can it take?

`lab/load.sh` uses a tool that comes with Redis. 50 clients make 200,000 calls, with a key that has an enormous limit:

```text
$ sh lab/load.sh
fcall fg_check 2 {00}:key:x {00}:used:x 1: 69468.57 requests per second, p50=0.535 msec
```

That's one Redis on one processor core, with the whole decision in every call. The largest plan is a hundred a second. So the next lessons can afford to put more into the function, and that's what they'll do.

## Step 6: whoever waits, waits for us

```python
def connect(url: str = URL) -> Redis:
    """Whoever asks the gate is waiting, so give up early."""
    return Redis.from_url(url, decode_responses=True, socket_connect_timeout=0.25, socket_timeout=0.25)
```

Without these two limits, a program waits for a Redis that's gone until the operating system gives up, and that can take minutes. All requests of all customers would hang on it. A quarter of a second is a hundred times more than a normal answer takes. If it isn't there by then, it isn't coming. In this lesson, the customer then sees an error. What to say in place of it is a question of its own, and the whole of F2.5.

```text
$ python -m unittest 2>&1 | tail -3
Ran 7 tests in 0.638s

OK
```

## Practice

**1.** A colleague wants to keep the limit of each key in the memory of the gate, to save the `HMGET`. What do you gain?

:::answer
Nearly nothing. The call to Redis has to be made anyway, for the counter, and inside of Redis the `HMGET` takes about a microsecond. What you lose is that a change counts at once: a revoked key would go on working until each gate forgets what it knows. If you want to save something, save a **trip**, not a command.
:::

**2.** Write a function `fg_peek` that says how much is left, without counting anything. A page for customers will show it.

:::solution
```lua
local function peek(keys, args)
    local limit = redis.call('HGET', keys[1], 'limit')
    if not limit then return -1 end
    return tonumber(limit) - tonumber(redis.call('GET', keys[2]) or '0')
end

redis.register_function{ function_name = 'fg_peek', callback = peek, flags = { 'no-writes' } }
```

With the flag `no-writes`, Redis lets you call it with `FCALL_RO`, also on a replica, and it refuses if the function tries to change something after all.
:::

**3.** `if not record[1]` in the function looks at the first field. What would happen with `if record[1] == nil`?

:::answer
Every unknown key would get past this line. A value that isn't there comes from `redis.call` as `false`, not as `nil`. The next line would compare `false` with `'active'`, and return `false` as the word. In Lua, only `nil` and `false` count as "no", so `not record[1]` is right for both. `test_what_is_no_key` is there because this is so easy to get wrong.
:::

## The files

:::solution compose.yml
```yaml
services:
  redis:
    image: redis:8
    command: redis-server --port 6391 --appendonly yes
    ports: ["127.0.0.1:6391:6391"]
    volumes: ["redis:/data"]
    healthcheck: { test: redis-cli -p 6391 ping, interval: 1s, retries: 30 }
volumes:
  redis:
```
:::

:::solution requirements.txt
```text
redis>=6.4
```
:::

:::solution .gitignore
```text
__pycache__/
.venv/
```
:::

`flashgate/__init__.py` is empty.

:::solution flashgate/__main__.py
```python
"""python -m flashgate COMMAND

deploy               load the gate into Redis
new OWNER PLAN       make an API key (free, team or large)
check KEY            may this key pass?
revoke KEY           take a key back
serve [PORT]         answer over HTTP
"""

import sys

from . import gate, keys
from .db import connect, deploy
from .server import server


def main(command: str = "", *args: str) -> None:
    redis = connect()
    match command, *args:
        case ["deploy"]:
            deploy(redis)
            print("the gate is loaded")
        case ["new", owner, plan]:
            print(keys.new(redis, owner, plan))
        case ["check", key]:
            answer = gate.check(redis, key)
            print(f"{answer.word}, {answer.left} left" + (f", wait {answer.wait:.1f} s" if answer.wait else ""))
        case ["revoke", key]:
            keys.revoke(redis, key)
        case ["serve", *port]:
            at = int(port[0]) if port else 8391
            print(f"listening on http://127.0.0.1:{at}", flush=True)
            server(redis, at).serve_forever()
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

:::solution flashgate/db.py
```python
"""The connection, the code that lives in Redis, and the names of the keys."""

import os
from pathlib import Path

from redis import Redis

URL = os.environ.get("FLASHGATE_REDIS", "redis://127.0.0.1:6391")
CODE = Path(__file__).with_name("gate.lua")
SHARDS = 64


def connect(url: str = URL) -> Redis:
    """Whoever asks the gate is waiting, so give up early."""
    return Redis.from_url(url, decode_responses=True, socket_connect_timeout=0.25, socket_timeout=0.25)


def deploy(redis: Redis) -> None:
    redis.function_load(CODE.read_text(), replace=True)


def name(id: str, what: str) -> str:
    """{07}:key:3f2a... Everything about one API key begins with the same number in braces. F2.6 shows why."""
    return f"{{{int(id[:4], 16) % SHARDS:02}}}:{what}:{id}"
```
:::

:::solution flashgate/gate.lua
```lua
#!lua name=flashgate

-- May this request pass? One call answers everything, and nobody else gets in between.
-- KEYS: the record of the API key, its counter.  ARGS: how much the request costs.
-- Returns the answer, how much is left, and how many milliseconds to wait.
local WINDOW = 60000

local function check(keys, args)
    local cost = tonumber(args[1])
    local record = redis.call('HMGET', keys[1], 'state', 'limit')
    if not record[1] then return { 'unknown', 0, 0 } end
    if record[1] ~= 'active' then return { record[1], 0, 0 } end

    local limit, used = tonumber(record[2]), tonumber(redis.call('GET', keys[2]) or '0')
    if used + cost > limit then return { 'slow down', limit - used, redis.call('PTTL', keys[2]) } end
    redis.call('INCRBY', keys[2], cost)
    if used == 0 then redis.call('PEXPIRE', keys[2], WINDOW) end
    return { 'ok', limit - used - cost, 0 }
end

redis.register_function('fg_check', check)
```
:::

:::solution flashgate/gate.py
```python
"""Asking the gate."""

from typing import NamedTuple

from redis import Redis

from .db import name
from .keys import id_of


class Answer(NamedTuple):
    word: str  # ok, slow down, unknown, revoked
    left: int
    wait: float  # seconds until it's worth trying again

    @property
    def ok(self) -> bool:
        return self.word == "ok"


def check(redis: Redis, key: str, cost: int = 1) -> Answer:
    id = id_of(key)
    word, left, wait = redis.fcall("fg_check", 2, name(id, "key"), name(id, "used"), cost)
    return Answer(word, left, wait / 1000)
```
:::

:::solution flashgate/keys.py
```python
"""API keys: making them, and taking them back."""

import secrets
from hashlib import sha256

from redis import Redis

from .db import name

PLANS = {"free": 60, "team": 600, "large": 6000}  # requests a minute


class Refused(Exception):
    """You can't do that, and the text says why."""


def id_of(key: str) -> str:
    """What we store in place of the key. Nobody can get from here back to the key."""
    return sha256(key.encode()).hexdigest()[:32]


def new(redis: Redis, owner: str, plan: str) -> str:
    """Make a key. This is the only moment when anybody can read it."""
    if plan not in PLANS:
        raise Refused(f"there's no plan {plan}, only {', '.join(PLANS)}")
    key = "fg_" + secrets.token_urlsafe(24)
    redis.hset(name(id_of(key), "key"), mapping={"owner": owner, "state": "active", "limit": PLANS[plan]})
    return key


def revoke(redis: Redis, key: str) -> None:
    """From the next request on, this key opens nothing."""
    record = name(id_of(key), "key")
    if not redis.exists(record):
        raise Refused("there's no such key")
    redis.hset(record, "state", "revoked")
```
:::

:::solution flashgate/server.py
```python
"""The gate over HTTP. A web server asks it about each request (nginx: auth_request) and passes on what gets a 200."""

import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from redis import Redis

from . import gate

STATUS = {"ok": 200, "slow down": 429}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    redis: Redis

    def do_GET(self) -> None:
        key = self.headers.get("Authorization", "").removeprefix("Bearer ")
        answer = gate.check(self.redis, key)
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


def server(redis: Redis, port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), type("Bound", (Handler,), {"redis": redis}))
```
:::

`tests/__init__.py` is empty.

:::solution tests/base.py
```python
import unittest

from flashgate.db import connect, deploy


class Case(unittest.TestCase):
    """Every test begins with an empty database 1. The gate itself is in database 0."""

    def setUp(self):
        self.redis = connect("redis://127.0.0.1:6391/1")
        self.redis.flushdb()
        deploy(self.redis)
        self.addCleanup(self.redis.close)
```
:::

:::solution tests/test_gate.py
```python
import threading
import urllib.error
import urllib.request

from flashgate import gate, keys
from flashgate.db import name
from flashgate.server import server

from .base import Case


class Keys(Case):
    def test_a_key_opens_until_it_is_revoked(self):
        key = keys.new(self.redis, "ada", "free")
        self.assertEqual(gate.check(self.redis, key), ("ok", 59, 0))
        keys.revoke(self.redis, key)
        self.assertEqual(gate.check(self.redis, key).word, "revoked")

    def test_what_is_no_key(self):
        for wrong in ("", "fg_", "fg_" + "x" * 32, "*", "{07}"):
            self.assertEqual(gate.check(self.redis, wrong).word, "unknown")
        with self.assertRaises(keys.Refused):
            keys.revoke(self.redis, "fg_nothing")
        with self.assertRaises(keys.Refused):
            keys.new(self.redis, "ada", "gold")

    def test_the_key_itself_is_nowhere_in_redis(self):
        key = keys.new(self.redis, "ada", "free")
        gate.check(self.redis, key)
        for stored in self.redis.scan_iter():
            self.assertNotIn(key, stored)
            if self.redis.type(stored) == "hash":
                self.assertNotIn(key, str(self.redis.hgetall(stored)))


class Limits(Case):
    def test_sixty_and_no_more(self):
        key, got = keys.new(self.redis, "ada", "free"), []

        def work() -> None:
            got.extend(gate.check(self.redis, key).word for _ in range(10))

        crowd = [threading.Thread(target=work) for _ in range(20)]
        [thread.start() for thread in crowd]
        [thread.join() for thread in crowd]
        self.assertEqual((got.count("ok"), got.count("slow down")), (60, 140))

    def test_it_says_how_long_to_wait(self):
        key = keys.new(self.redis, "ada", "free")
        self.assertEqual(gate.check(self.redis, key, cost=58).left, 2)
        refused = gate.check(self.redis, key, cost=3)
        self.assertEqual((refused.word, refused.left), ("slow down", 2))
        self.assertAlmostEqual(refused.wait, 60, delta=1)
        self.assertTrue(gate.check(self.redis, key, cost=2).ok)

    def test_the_counter_goes_away_by_itself(self):
        key = keys.new(self.redis, "ada", "free")
        gate.check(self.redis, key)
        self.assertGreater(self.redis.pttl(name(keys.id_of(key), "used")), 59_000)


class Http(Case):
    def test_the_right_status(self):
        door = server(self.redis, 0)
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
        self.assertEqual(ask(key), (200, "59"))
        gate.check(self.redis, key, cost=59)
        self.assertEqual(ask(key), (429, "60"))
        self.assertEqual(ask("fg_wrong"), (401, None))
```
:::

`lab/__init__.py` is empty.

:::solution lab/line.py
```python
"""A line with a delay, as between two machines in a data centre. Everything takes HALF seconds each way."""

import socket
import threading
import time

HALF = 0.0005


def carry(source: socket.socket, target: socket.socket) -> None:
    try:
        while data := source.recv(65536):
            end = time.perf_counter() + HALF
            while time.perf_counter() < end:  # sleep() isn't exact enough for half a millisecond
                time.sleep(0)
            target.sendall(data)
    except OSError:
        pass
    target.close()


def line(port: int) -> str:
    """Returns the address of Redis at the other end of the line."""
    ear = socket.create_server(("127.0.0.1", 0))

    def listen() -> None:
        while True:
            near, _ = ear.accept()
            far = socket.create_connection(("127.0.0.1", port))
            for end in (near, far):
                end.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            threading.Thread(target=carry, args=[near, far], daemon=True).start()
            threading.Thread(target=carry, args=[far, near], daemon=True).start()

    threading.Thread(target=listen, daemon=True).start()
    return f"redis://127.0.0.1:{ear.getsockname()[1]}"
```
:::

:::solution lab/load.sh
```bash
# How many decisions can one Redis make?  sh lab/load.sh
redis="docker compose exec redis"
$redis redis-cli -p 6391 hset "{00}:key:x" state active limit 1000000000 > /dev/null
$redis redis-benchmark -p 6391 -q -n 200000 -c 50 fcall fg_check 2 "{00}:key:x" "{00}:used:x" 1 | tr '\r' '\n' | tail -1
$redis redis-cli -p 6391 del "{00}:key:x" "{00}:used:x" > /dev/null
```
:::

:::solution lab/trips.py
```python
"""The same decision, in three ways.  python -m lab.trips"""

import threading
import time

from flashgate import gate, keys
from flashgate.db import connect, deploy, name

from .line import line


def one_by_one(redis, key: str) -> bool:
    id = keys.id_of(key)
    if redis.hget(name(id, "key"), "state") != "active":
        return False
    limit = int(redis.hget(name(id, "key"), "limit"))
    if int(redis.get(name(id, "used")) or 0) >= limit:
        return False
    if redis.incr(name(id, "used")) == 1:
        redis.expire(name(id, "used"), 60)
    return True


def in_one_go(redis, key: str) -> bool:
    """A pipeline: ask for everything, count in any case, and decide here."""
    id = keys.id_of(key)
    pipe = redis.pipeline()
    pipe.hmget(name(id, "key"), "state", "limit").incr(name(id, "used")).expire(name(id, "used"), 60, nx=True)
    (state, limit), used, _ = pipe.execute()
    return state == "active" and used <= int(limit)


def with_a_function(redis, key: str) -> bool:
    return gate.check(redis, key).ok


def crowd(redis, how, key: str) -> int:
    """Fifty at once, ten requests each. How many get through?"""
    passed = []

    def work() -> None:
        passed.extend(how(redis, key) for _ in range(10))

    threads = [threading.Thread(target=work) for _ in range(50)]
    [thread.start() for thread in threads]
    [thread.join() for thread in threads]
    return sum(passed)


near, far = connect(), connect(line(6391))
deploy(near)
print(f"{'':<18}{'one request':>12}{'500 at once, limit 60':>25}")
for how in (one_by_one, in_one_go, with_a_function):
    key, took = keys.new(near, "lab", "large"), []
    for _ in range(300):
        begin = time.perf_counter()
        how(far, key)
        took.append((time.perf_counter() - begin) * 1000)
    through = crowd(near, how, keys.new(near, "lab", "free"))
    print(f"{how.__name__.replace('_', ' '):<18}{sorted(took)[150]:>9.1f} ms{through:>17} passed")
```
:::

## Self-check

> [!CHECK]
> - Why is the pipeline as fast as the function, and still not enough?
> - What does it mean for everybody else that a function runs alone?
> - Why is SHA-256 right for these keys, and wrong for passwords?
> - Why does the first change come after the last refusal?

## Checkpoint

Commit. The gate counts, and nobody slips through. But it counts in minutes that begin and end, and a clever customer knows when. In F2.2 you'll see how they get twice as much as they paid for.
