---
title: "How to: cache and store sessions with Redis from Python"
group: How to
summary: Connecting with redis-py, a caching decorator with TTLs and invalidation, server-side sessions in hashes with sliding expiry, pipelines, and connection settings for real apps.
---
`redis-py` is the standard Redis client for Python. Each Redis command is a method with the same name in lowercase: `r.set`, `r.get`, `r.hset`, `r.zadd`.

```bash
uv add redis          # or: pip install redis
```

## Two helpers

```python
"""Two everyday Redis jobs in Python: a cache decorator and server-side sessions."""
import functools
import json
import secrets

import redis

r = redis.Redis(port=6380, decode_responses=True)


def cached(prefix: str, ttl: int):
    """Cache a function's JSON-serialisable result in Redis, keyed by its arguments."""
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*args):
            key = f"cache:{prefix}:" + ":".join(map(str, args))
            hit = r.get(key)
            if hit is not None:
                return json.loads(hit)
            value = fn(*args)
            r.set(key, json.dumps(value), ex=ttl)
            return value
        wrapper.invalidate = lambda *args: r.delete(f"cache:{prefix}:" + ":".join(map(str, args)))
        return wrapper
    return decorate


calls = 0


@cached("exchange-rate", ttl=600)
def exchange_rate(base: str, quote: str) -> float:
    global calls
    calls += 1                       # stands in for a slow call to another service
    return {"GBP:USD": 1.27, "EUR:USD": 1.08}[f"{base}:{quote}"]


SESSION_TTL = 30 * 60                # 30 minutes of inactivity


def create_session(user_id: int, role: str) -> str:
    token = secrets.token_urlsafe(32)                      # unguessable, 43 characters
    key = f"session:{token}"
    r.hset(key, mapping={"user_id": user_id, "role": role})
    r.expire(key, SESSION_TTL)
    return token


def get_session(token: str) -> dict | None:
    key = f"session:{token}"
    data = r.hgetall(key)
    if not data:
        return None
    r.expire(key, SESSION_TTL)                             # sliding expiry: activity keeps it alive
    return data


def end_session(token: str) -> None:
    r.delete(f"session:{token}")


if __name__ == "__main__":
    exchange_rate.invalidate("GBP", "USD")
    print([exchange_rate("GBP", "USD") for _ in range(3)], "calls to the service:", calls)
    exchange_rate.invalidate("GBP", "USD")
    print(exchange_rate("GBP", "USD"), "calls to the service:", calls)

    token = create_session(42, "editor")
    print("token length:", len(token))
    print("session:", get_session(token), "ttl:", r.ttl(f"session:{token}"))
    print("guessed token:", get_session("not-a-real-token"))
    end_session(token)
    print("after logout:", get_session(token))
```

```text
[1.27, 1.27, 1.27] calls to the service: 1
1.27 calls to the service: 2
token length: 43
session: {'user_id': '42', 'role': 'editor'} ttl: 1800
guessed token: None
after logout: None
```

## How they work

**Connecting.** `redis.Redis(...)` keeps a connection pool; create one when the program starts and share it. `decode_responses=True` returns `str` instead of `bytes`. Every value comes back as a string, which is why the session's `user_id` reads `'42'`: convert it yourself, or store JSON.

**The cache decorator.** The key is built from a prefix and the function's arguments, so `exchange_rate("GBP", "USD")` and `exchange_rate("EUR", "USD")` are cached separately. Three calls reached the slow service once; after `invalidate`, the next call fetched a fresh value. Values are stored as JSON, which keeps them readable from any language. Never use `pickle` for cached data: anyone who can write to Redis could then run code in your program when it loads the value.

**Sessions.** The session id is the key's only secret, so it comes from `secrets.token_urlsafe(32)`: 256 random bits that nobody can guess. The session's data stays on the server in a hash; the browser only gets the token, in a cookie marked `HttpOnly`, `Secure` and `SameSite`. Every read pushes the expiry back to 30 minutes (**sliding expiry**), so active users stay logged in and idle sessions disappear by themselves. Logging out deletes the key, which ends the session everywhere at once, something a token the server doesn't store can't do.

> [!TIP]
> To log a user out of every device, keep a set of their session tokens (`SADD user:42:sessions <token>`) and delete them all. Change the session token after login and after any change of privilege, so a token an attacker planted before login is worthless.

## Fewer round trips: pipelines

Each command is a network round trip. A **pipeline** sends many at once and reads all the replies together:

```python
pipe = r.pipeline()
for product_id in range(1, 11):
    pipe.get(f"cache:product:{product_id}")
cached = pipe.execute()            # ten GETs, one round trip
```

`r.pipeline()` wraps the batch in `MULTI`/`EXEC` by default, so it also runs as one uninterrupted unit; `r.pipeline(transaction=False)` skips that when you only want speed. For many keys of the same kind, `r.mget([...])` does the same job in one command.

## Connection settings for a real app

```python
import os
import redis

r = redis.Redis.from_url(
    os.environ["REDIS_URL"],          # e.g. rediss://cache_app:PASSWORD@cache.internal:6379/0
    decode_responses=True,
    socket_timeout=2,                 # don't hang a web request on a slow Redis
    health_check_interval=30,
)
```

`rediss://` (two s's) means TLS. The user should be a least-privilege ACL user like `cache_app` in [securing MongoDB and Redis](/nosql-reference/securing-mongodb-and-redis).

Decide what happens when Redis is down. For a **cache**, catch `redis.exceptions.ConnectionError` and fall back to the database, so the site gets slower but keeps working. For **sessions**, there's no fallback: users are logged out until it's back, which is why session stores usually run with persistence and a replica.

For asyncio code, the same package has an async client: `import redis.asyncio as redis`, then `await r.get(key)`.
