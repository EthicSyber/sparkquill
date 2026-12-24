---
title: "F2.2: Fair limits"
group: "Level 2: Running (flashgate)"
summary: Watch a limit of 60 let 119 requests through, replace the counter with a single point in time, and give out places for slow requests that come back even when a program dies.
decks: [nosql]
labs: [bash-basics]
tags: [nosql, redis, python]
---
## What you'll build

The gate says 60 a minute. But who decides when a minute begins? Until now, it began with the first request. `lab/border.py` lets a client in who knows that. They send one request, wait for 59 seconds, and then ask as fast as they can. The program counts how many get through in the worst minute, for three ways to count:

```text
$ python -m lab.border
           most in a minute (limit 60)   memory for a key with limit 6,000
window                             119                            25 bytes
log                                 60                       226,438 bytes
clock                               69                            24 bytes
```

The first line is your gate from F2.1. **119 in one minute, with a limit of 60.** The second way is exact and takes thousands of times more memory. The third one is what you build now: nearly exact, and it needs one number.

## What you'll learn

- Why counting per minute lets twice as many through
- **GCRA**, a limiter that remembers a single point in time
- Bursts: how much at once, apart from how much in total
- Places for slow requests, with an end date
- To test time without waiting

## Step 1: three ways to count

**A window** counts from its first request on and begins again after a minute. At the border, two full loads come close together: one just before, one just after.

**A log** remembers when each request came. "How many in the last 60 seconds?" always has the right answer. But with a limit of 6,000, it keeps 6,000 times for each key, and the busiest customers cost the most.

**A clock** turns the question around. With 60 a minute, one request is worth one second. So each key has a clock, and every request pushes it forward by one second. The clock may run ahead of the real time, but only by ten seconds:

```python
def clock(burst: int = 10):
    """Remember one time. Each request pushes it forward."""
    step, state = MINUTE / LIMIT, {"clock": 0.0}

    def ask(now: float) -> bool:
        after = max(state["clock"], now) + step
        if after - now <= step * burst + 1e-9:
            state["clock"] = after
            return True
        return False

    return ask
```

Say it's 12:00:00, and ten requests come at once. The key's clock then says 12:00:10. That's as far as it may go, so the eleventh is refused. A second later the real time has caught up by one, and one more fits. Whoever asks once a second is never refused at all.

This is called **GCRA**, generic cell rate algorithm. It was made for telephone networks. You'll find it under other names, too: the **leaky bucket** and the **token bucket** behave the same way.

So a limit is now two numbers. How much in total (60 a minute), and how much **at once** (10). That's why the worst minute in the table is 69 and not 60: ten at once at the beginning, and then one with each second. That's no accident at a border. It's what you promise, and you can write it into the contract.

## Step 2: into the function

```python
PLANS = {  # requests a minute, how many of them at once, and how many slow ones side by side
    "free": {"limit": 60, "burst": 10, "slots": 2},
    "team": {"limit": 600, "burst": 100, "slots": 10},
    "large": {"limit": 6000, "burst": 1000, "slots": 50},
}
```

```lua
-- Each request pushes the clock of its key forward by `step`. It may run ahead of the real time by `ahead`.
local step = MINUTE / tonumber(record[2])
local ahead = step * tonumber(record[3])
local before = math.max(tonumber(redis.call('GET', keys[2]) or '0'), now)
local after = before + step * cost
local left = math.floor((ahead - (before - now)) / step + 1e-6)
if step * cost > ahead then return { 'too large', left, 0 } end
if after - now > ahead + 1 then return { 'slow down', left, math.ceil(after - now - ahead) } end
```

Everything is in microseconds. With 6,000 a minute, `step` is 10,000 of them, or a hundredth of a second.

There are two ways to say no here. **slow down** means that it works later, and the gate says when. The clock is `after - now` ahead and may be `ahead`, so the rest is the time to wait. **too large** means that it never works: a request that costs 11 doesn't fit into a burst of 10, however long you wait. If the gate said "slow down" for that, an honest program would wait and try again, forever.

Twelve requests, as fast as `curl` can, and then one more to see what the gate says:

```text
$ for i in $(seq 12); do curl -s -H "Authorization: Bearer $(cat key.log)" localhost:8391; done | uniq -c
     10 ok
      2 slow down
$ curl -si -H "Authorization: Bearer $(cat key.log)" localhost:8391 | tr -d '\r' | grep -v '^[SD]'
HTTP/1.1 429 Too Many Requests
Content-Length: 10
X-Left: 0
Retry-After: 1

slow down
```

And the key cleans up after itself. Once the real time has caught up, the clock says nothing that the real time doesn't say. So it gets exactly that lifetime:

```lua
redis.call('SET', keys[2], string.format('%.0f', after), 'PX', math.ceil((after - now) / 1000) + 1)
```

A customer who isn't there costs nothing. There's no job that sweeps up.

## Step 3: whose time is it?

```lua
local function clock(given)
    if given then return tonumber(given) end
    local time = redis.call('TIME')
    return tonumber(time[1]) * 1000000 + tonumber(time[2])
end
```

The time comes from Redis and not from the program that asks. You have four gates on four computers, and their clocks differ. If one is two seconds ahead, it would push the key's clock two seconds ahead for all. There's one Redis, so there's one time.

But tests need to say what time it is. That's what the last argument is for. With it, a test runs through an hour in milliseconds, and it always gets the same answer:

```python
def test_ten_at_once_then_one_a_second(self):
    self.assertEqual([self.ask(0).left for _ in range(10)], [9, 8, 7, 6, 5, 4, 3, 2, 1, 0])
```
```python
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
```

The second test is the promise itself: in **every** stretch of time, a key gets its burst, plus one for each second. It's checked for 3,000 random requests, and not for the three examples that you thought of.

## Break it: the slow ones

A customer has one request that takes 20 seconds: a report over a whole year. The limiter lets ten at once in, and then one a second. After half a minute, twenty reports are running side by side, and the database behind the API lies on the ground. The customer never broke the limit.

For those you need another kind of limit: not how many **per minute**, but how many **at the same time**. The obvious way is a number, up by one at the beginning, down by one at the end. And if the program dies in the middle? Then nobody counts down. The number stays too high, for good. After two crashes, this customer has no places left, and nobody can see why.

So count **who** is there, and until when:

```lua
if ticket ~= '' then
    redis.call('ZREMRANGEBYSCORE', keys[3], '-inf', now)
    if redis.call('ZCARD', keys[3]) >= tonumber(record[4]) and not redis.call('ZSCORE', keys[3], ticket) then
        local first = redis.call('ZRANGE', keys[3], 0, 0, 'WITHSCORES')
        return { 'too many at once', left, tonumber(first[2]) - now }
    end
    redis.call('ZADD', keys[3], string.format('%.0f', now + LEASE), ticket)
    redis.call('PEXPIRE', keys[3], LEASE / 1000)
end
```

A sorted set holds a ticket for each slow request, sorted by the time when it ends. Before counting, the ones that are over get thrown out. A place that nobody gives back is free again after 30 seconds. This is a **lease**: you get something for a while, not until you return it.

Look at the order once more. The slot is taken before the clock is pushed, and if there's no slot, the function ends. Then the request hasn't cost anything either.

In Python, `with` gives the place back, whatever happens inside:

```python
@contextmanager
def slow(redis: Redis, key: str, cost: int = 1) -> Iterator[Answer]:
    """For requests that take a while: holds one of the key's slots until the block ends."""
    ticket = uuid4().hex
    answer = check(redis, key, cost, ticket)
    try:
        yield answer
    finally:
        if answer.ok:
            redis.fcall("fg_leave", 1, name(id_of(key), "slots"), ticket)
```

> [!PITFALL]
> A lease ends whether the work is done or not. If your reports can take 40 seconds, with a lease of 30 there may be more of them than you allowed. Either make the lease longer than the longest work, or renew it on the way. A longer lease has a price as well: after a crash, the place is gone for that long.

```text
$ python -m unittest 2>&1 | tail -3
Ran 12 tests in 2.892s

OK
```

## Practice

**1.** A customer wants 60 a minute, but all 60 at once must be fine. Which numbers do you write into the plan, and what's now the most in one minute?

:::answer
Limit 60, burst 60. In the worst minute, it's 119 again: 60 at once, and one more with each second after that. That's what the window did, but now you know it, and you decided it. With "at most 60 in every minute and all of them at once", only the log can help.
:::

**2.** A search costs 1, an export costs 5. What changes in the gate?

:::answer
Nothing. That's what `cost` is for: an export pushes the clock by five steps. The web server has to say what a request costs, since only it knows the address that's asked for. Costs are a good way to bring "how many" closer to "how much work".
:::

**3.** Write `fg_renew`, which makes a slot last for another 30 seconds, but only if it's still there.

:::solution
```lua
local function renew(keys, args)
    local ends = clock() + LEASE
    local changed = redis.call('ZADD', keys[1], 'XX', 'CH', string.format('%.0f', ends), args[1])
    redis.call('PEXPIRE', keys[1], LEASE / 1000)
    return changed
end

redis.register_function('fg_renew', renew)
```

`XX` changes only what exists. If the answer is 0, the slot is gone. Somebody else may have it now, and the program should stop its work, or at least say so.
:::

## The files

A window counted in `used`, and a clock is called `clock`, so old counters are simply never read again. They end by themselves. Keys made in F2.1 don't have a burst, so make new ones.

:::solution flashgate/gate.lua
```lua
#!lua name=flashgate

-- May this request pass? One call answers everything, and nobody else gets in between.
-- KEYS: the record of the API key, its clock, its slots.
-- ARGS: what the request costs, a ticket if it wants a slot, and for tests the time in microseconds.
-- Returns the answer, how much is left, and how many microseconds to wait.
local MINUTE = 60 * 1000 * 1000
local LEASE = 30 * 1000 * 1000 -- a slot that nobody gives back is free again after this

local function clock(given)
    if given then return tonumber(given) end
    local time = redis.call('TIME')
    return tonumber(time[1]) * 1000000 + tonumber(time[2])
end

local function check(keys, args)
    local cost, ticket, now = tonumber(args[1]), args[2] or '', clock(args[3])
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

from redis import Redis

from .db import name
from .keys import id_of


class Answer(NamedTuple):
    word: str  # ok, slow down, too many at once, too large, unknown, revoked
    left: int
    wait: float  # seconds until it's worth trying again

    @property
    def ok(self) -> bool:
        return self.word == "ok"


def check(redis: Redis, key: str, cost: int = 1, ticket: str = "", now: int | None = None) -> Answer:
    id = id_of(key)
    names = [name(id, what) for what in ("key", "clock", "slots")]
    word, left, wait = redis.fcall("fg_check", len(names), *names, cost, ticket, *([] if now is None else [now]))
    return Answer(word, left, wait / 1e6)


@contextmanager
def slow(redis: Redis, key: str, cost: int = 1) -> Iterator[Answer]:
    """For requests that take a while: holds one of the key's slots until the block ends."""
    ticket = uuid4().hex
    answer = check(redis, key, cost, ticket)
    try:
        yield answer
    finally:
        if answer.ok:
            redis.fcall("fg_leave", 1, name(id_of(key), "slots"), ticket)
```
:::

:::solution flashgate/keys.py
```python
"""API keys: making them, and taking them back."""

import secrets
from hashlib import sha256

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


def new(redis: Redis, owner: str, plan: str) -> str:
    """Make a key. This is the only moment when anybody can read it."""
    if plan not in PLANS:
        raise Refused(f"there's no plan {plan}, only {', '.join(PLANS)}")
    key = "fg_" + secrets.token_urlsafe(24)
    redis.hset(name(id_of(key), "key"), mapping={"owner": owner, "state": "active", **PLANS[plan]})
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

STATUS = {"ok": 200, "slow down": 429, "too many at once": 429, "too large": 413}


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

:::solution tests/test_gate.py
```python
import threading
import urllib.error
import urllib.request

from flashgate import gate, keys
from flashgate.server import server

from .base import Case


class Keys(Case):
    def test_a_key_opens_until_it_is_revoked(self):
        key = keys.new(self.redis, "ada", "free")
        self.assertEqual(gate.check(self.redis, key), ("ok", 9, 0))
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
        self.assertEqual(ask(key), (200, "9"))
        gate.check(self.redis, key, cost=9)
        self.assertEqual(ask(key), (429, "1"))
        self.assertEqual(ask("fg_wrong"), (401, None))
```
:::

:::solution tests/test_limits.py
```python
import random
import threading
import time

from flashgate import gate, keys
from flashgate.db import name

from .base import Case

SECOND = 1_000_000
START = 1_800_000_000 * SECOND


class Limits(Case):
    def setUp(self):
        super().setUp()
        self.key = keys.new(self.redis, "ada", "free")  # one a second, ten at once

    def ask(self, at: float, cost: int = 1) -> gate.Answer:
        return gate.check(self.redis, self.key, cost, now=START + round(at * SECOND))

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
        gate.check(self.redis, self.key)
        clock = name(keys.id_of(self.key), "clock")
        self.assertLessEqual(self.redis.pttl(clock), 1001)
        time.sleep(1.05)
        self.assertFalse(self.redis.exists(clock))


class Slots(Case):
    def setUp(self):
        super().setUp()
        self.key = keys.new(self.redis, "ada", "free")

    def test_two_slow_ones_side_by_side(self):
        with gate.slow(self.redis, self.key) as one, gate.slow(self.redis, self.key) as two:
            self.assertEqual((one.ok, two.ok), (True, True))
            with gate.slow(self.redis, self.key) as three:
                self.assertEqual((three.word, three.left), ("too many at once", 8))
            self.assertTrue(gate.check(self.redis, self.key).ok)
        with gate.slow(self.redis, self.key) as four:
            self.assertTrue(four.ok)

    def test_a_slot_comes_back_when_its_program_dies(self):
        for ticket in ("a", "b"):
            gate.check(self.redis, self.key, ticket=ticket, now=START)
        self.assertEqual(gate.check(self.redis, self.key, ticket="c", now=START + 10 * SECOND).wait, 20)
        self.assertTrue(gate.check(self.redis, self.key, ticket="c", now=START + 30 * SECOND).ok)
```
:::

:::solution lab/border.py
```python
"""Three ways to count, and a client who knows how you count.  python -m lab.border"""

from collections import deque

from flashgate.db import connect

LIMIT, MINUTE = 60, 60.0


def window():
    """Count from the first request on. Begin again after a minute."""
    state = {"end": 0.0, "used": 0}

    def ask(now: float) -> bool:
        if now >= state["end"]:
            state.update(end=now + MINUTE, used=0)
        state["used"] += 1
        return state["used"] <= LIMIT

    return ask


def log():
    """Remember the time of every request of the last minute."""
    times: deque[float] = deque()

    def ask(now: float) -> bool:
        while times and times[0] <= now - MINUTE:
            times.popleft()
        if len(times) < LIMIT:
            times.append(now)
            return True
        return False

    return ask


def clock(burst: int = 10):
    """Remember one time. Each request pushes it forward."""
    step, state = MINUTE / LIMIT, {"clock": 0.0}

    def ask(now: float) -> bool:
        after = max(state["clock"], now) + step
        if after - now <= step * burst + 1e-9:
            state["clock"] = after
            return True
        return False

    return ask


def most_in_a_minute(ask) -> int:
    """One request at the start, then silence. From second 59 on, ask as fast as you can."""
    passed = [0.0] if ask(0.0) else []
    for hundredth in range(5900, 13000):
        if ask(hundredth / 100):
            passed.append(hundredth / 100)
    return max(sum(1 for time in passed if first <= time < first + MINUTE) for first in passed)


redis = connect("redis://127.0.0.1:6391/1")
redis.flushdb()
now = 1_800_000_000_000_000
redis.set("window", 6000)
redis.zadd("log", {f"{now + n * 10_000}-{n}": now + n * 10_000 for n in range(6000)})
redis.set("clock", now)
print(f"{'':<8}{'most in a minute (limit 60)':>30}{'memory for a key with limit 6,000':>36}")
for how in (window, log, clock):
    print(f"{how.__name__:<8}{most_in_a_minute(how()):>30}{redis.memory_usage(how.__name__, samples=0):>30,} bytes")
redis.flushdb()
```
:::

Not needed any more: `lab/line.py`, `lab/load.sh`, `lab/trips.py`.

## Self-check

> [!CHECK]
> - How do 119 requests get through a limit of 60?
> - What does the one number say that GCRA keeps?
> - Why is "too large" not the same as "slow down"?
> - Why is a lease better than counting up and down?

## Checkpoint

The gate is fair, and it needs 24 bytes per customer to be that. Then the attackers come: a million addresses that you want to keep out. In F2.3 you'll remember a million things in the space of a photo.
