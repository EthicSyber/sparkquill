---
title: Counters and rate limits
group: Redis
summary: Atomic counters, daily counters that expire, MULTI/EXEC and pipelines, fixed-window and sliding-window rate limiters, and Lua scripts for logic that must run as one step.
---
Counting things fast, from many servers at once, is one of Redis's best jobs: page views, login failures, API calls per key. And a counter with an expiry is a **rate limiter**, the defence against password guessing, scraping and runaway clients.

## Counters that reset themselves

Put the period in the key and give it an expiry, and old counters clean themselves up:

```text
> INCR views:product:7:2026-12-01
(integer) 1
> INCR views:product:7:2026-12-01
(integer) 2
> EXPIRE views:product:7:2026-12-01 172800 NX
(integer) 1
> TTL views:product:7:2026-12-01
(integer) 172800
```

`EXPIRE ... NX` (Redis 7+) only sets the expiry if the key has none, so calling it on every increment doesn't keep pushing the expiry back. A hash holds many related counters under one key: `HINCRBY views:2026-12-01 product:7 1`.

## Several commands as one: MULTI and EXEC

`INCR` then `EXPIRE` are two commands. If the client crashed between them, the key would never expire. `MULTI` queues commands and `EXEC` runs them all together, with no other client's command in between:

```text
> MULTI
OK
> INCR login:fail:ada
QUEUED
> EXPIRE login:fail:ada 900
QUEUED
> EXEC
1) (integer) 1
2) (integer) 1
```

Redis transactions don't roll back: if one queued command fails (say, `INCR` on a non-number), the others still run. They guarantee *together and uninterrupted*, not *all or nothing*.

Client libraries send a whole batch in one network round trip with a **pipeline**; with `transaction=True` (the default in redis-py) the batch is wrapped in `MULTI`/`EXEC`.

## Rate limiting

A rate limiter answers "has this client made more than *N* requests in the last *T* seconds?". Two common designs:

- **Fixed window**: one counter per client per block of time (`10:05:00` to `10:05:59`). One `INCR` per request; very cheap. But a client can send *N* requests at the end of one block and *N* more at the start of the next.
- **Sliding window**: a sorted set of the client's request times. Each request removes entries older than *T*, adds itself and counts. Exact, at the cost of storing every request in the window.

```python
"""Two rate limiters on Redis: a fixed window and a sliding window."""
import redis

r = redis.Redis(port=6380, decode_responses=True)


def allow_fixed(client: str, limit: int, window: int, now: float) -> bool:
    """At most `limit` requests per `window` seconds, counted in fixed blocks of time."""
    block = int(now // window)
    key = f"rl:fixed:{client}:{block}"
    pipe = r.pipeline()                # MULTI ... EXEC: both commands run together
    pipe.incr(key)
    pipe.expire(key, window)
    count, _ = pipe.execute()
    return count <= limit


def allow_sliding(client: str, limit: int, window: int, now: float, request_id: str) -> bool:
    """At most `limit` requests in the last `window` seconds, whenever you look."""
    key = f"rl:sliding:{client}"
    pipe = r.pipeline()
    pipe.zremrangebyscore(key, "-inf", now - window)   # forget requests older than the window
    pipe.zadd(key, {request_id: now})                   # record this one
    pipe.zcard(key)                                     # how many are left in the window
    pipe.expire(key, window)
    _, _, count, _ = pipe.execute()
    if count > limit:
        r.zrem(key, request_id)                         # refused requests don't count
        return False
    return True


for key in r.scan_iter("rl:*"):     # start clean (SCAN, never KEYS, on a real server)
    r.delete(key)
client = "203.0.113.5"
start = 1_796_119_200.0          # 2026-12-01 10:00:00 UTC, the start of a minute

print("fixed window, 3 per 60 s:")
for t in [0, 55, 56, 57, 60, 61, 62, 63]:
    ok = allow_fixed(client, 3, 60, start + t)
    print(f"  t={t:>2}s {'allowed' if ok else 'refused'}")

print("sliding window, 3 per 60 s:")
for n, t in enumerate([0, 55, 56, 57, 60, 61, 62, 63]):
    ok = allow_sliding(client, 3, 60, start + t, f"req-{n}")
    print(f"  t={t:>2}s {'allowed' if ok else 'refused'}")
```

The test sends the same eight requests to both, with the clock passed in so the result is repeatable:

```text
fixed window, 3 per 60 s:
  t= 0s allowed
  t=55s allowed
  t=56s allowed
  t=57s refused
  t=60s allowed
  t=61s allowed
  t=62s allowed
  t=63s refused
sliding window, 3 per 60 s:
  t= 0s allowed
  t=55s allowed
  t=56s allowed
  t=57s refused
  t=60s allowed
  t=61s refused
  t=62s refused
  t=63s refused
```

Both refuse the fourth request in the first minute. But when the clock passes 60 seconds, the fixed window starts a fresh block and allows three more at once: five requests in eight seconds (55 to 62), more than the limit of 3 per minute. The sliding window still remembers 55 and 56, so it allows only one.

> [!TIP]
> Key the limit on what an attacker can't easily change. Per IP address stops a simple script; per account (`rl:login:ada`) stops guessing one user's password from many addresses. Login forms usually need both. Return HTTP **429 Too Many Requests** with a `Retry-After` header when you refuse.

## Lua scripts: logic as one step

When a decision needs a read *and* a write ("increment, and if this is the first request, set the expiry"), a **Lua script** runs on the server as one atomic command:

```text
> EVAL "local n = redis.call('INCR', KEYS[1]) if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end return n" 1 rl:script:203.0.113.5 60
(integer) 1
> EVAL "local n = redis.call('INCR', KEYS[1]) if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end return n" 1 rl:script:203.0.113.5 60
(integer) 2
> TTL rl:script:203.0.113.5
(integer) 60
```

Pass key names in `KEYS` and values in `ARGV` rather than building the script text from input. Load a script once with `SCRIPT LOAD` (or `FUNCTION LOAD` for named server-side functions) and call it by its hash with `EVALSHA`; client libraries do this for you.

> [!WARNING]
> A script blocks the whole server while it runs. Keep scripts short, and never loop over a large number of keys inside one.

## Quick reference

| You want | Write |
|---|---|
| count | `INCR k` |
| count per day, auto-cleaned | `INCR k:2026-12-01` + `EXPIRE k:2026-12-01 172800 NX` |
| run commands together | `MULTI` ... `EXEC` |
| cheap rate limit | fixed window: `INCR` + `EXPIRE` |
| exact rate limit | sliding window: `ZREMRANGEBYSCORE`, `ZADD`, `ZCARD` |
| read-then-write as one step | `EVAL` a Lua script |
