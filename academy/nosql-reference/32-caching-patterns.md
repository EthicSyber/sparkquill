---
title: Caching patterns
group: Redis
summary: Cache-aside with a TTL, invalidating on write, write-through, choosing TTLs, stampedes and how to prevent them, eviction policies, and what never to cache.
---
A **cache** keeps a copy of data that is slow or expensive to get (a database query, a rendered page, an API response) somewhere fast, so the next request can skip the slow part. Redis is the most common place to keep it.

## Cache-aside

The pattern almost every application uses:

1. Look for the key in Redis.
2. **Hit**: return it.
3. **Miss**: read the database, store the result in Redis **with a TTL**, return it.

And when the data changes: write to the database, then **delete** the cached copy, so the next read fetches the new value.

```python
"""Cache-aside: look in Redis first, fall back to MongoDB, store the answer with a TTL."""
import json

import redis
from pymongo import MongoClient

db = MongoClient("mongodb://localhost:27017")["shop"]
cache = redis.Redis(port=6380, decode_responses=True)
TTL = 300  # seconds a cached product stays fresh


def get_product(product_id: int) -> dict | None:
    key = f"cache:product:{product_id}"
    cached = cache.get(key)
    if cached is not None:
        print(f"  hit  {key}")
        return json.loads(cached)
    print(f"  miss {key}: reading MongoDB")
    doc = db.products.find_one({"_id": product_id}, {"name": 1, "price": 1, "stock": 1})
    if doc is None:
        return None
    doc["price"] = str(doc["price"].to_decimal())   # Decimal128 -> "89.00" for JSON
    cache.set(key, json.dumps(doc), ex=TTL)
    return doc


def set_stock(product_id: int, stock: int) -> None:
    """Write to the database first, then delete the cached copy."""
    db.products.update_one({"_id": product_id}, {"$set": {"stock": stock}})
    cache.delete(f"cache:product:{product_id}")


cache.delete("cache:product:1")
print(get_product(1))
print(get_product(1))
print("TTL left:", cache.ttl("cache:product:1"))
set_stock(1, 11)
print(get_product(1))
```

```text
  miss cache:product:1: reading MongoDB
{'_id': 1, 'name': 'Mechanical keyboard', 'price': '89.00', 'stock': 12}
  hit  cache:product:1
{'_id': 1, 'name': 'Mechanical keyboard', 'price': '89.00', 'stock': 12}
TTL left: 300
  miss cache:product:1: reading MongoDB
{'_id': 1, 'name': 'Mechanical keyboard', 'price': '89.00', 'stock': 11}
```

The first read missed and filled the cache; the second was served from Redis. Changing the stock deleted the cached copy, so the next read went back to MongoDB and saw 11.

> [!TIP]
> Delete the cached value on write rather than updating it. If two writes race, "delete" can never leave the cache holding the older value for good; at worst the next read fetches from the database once more.

## Write-through and write-behind

| Pattern | On write | Good for |
|---|---|---|
| **cache-aside** | write the database, delete the cache key | most read-heavy data |
| **write-through** | write the database and the cache together | data that is read right after it's written |
| **write-behind** | write the cache now, the database later in batches | very high write rates that can tolerate losing a few writes |

Write-behind makes Redis the only copy for a while, so a crash loses data. Only use it for data you can afford to lose, such as view counts.

## Choosing a TTL

Every cached value should expire. The TTL is how stale you're willing to let data get:

| Data | TTL |
|---|---|
| a product page, a blog post | minutes to an hour, plus delete-on-write |
| an exchange rate, a weather reading | as long as the source updates |
| a user's permissions | short (seconds to a minute): a removed permission must take effect quickly |
| the result of an expensive report | until the next scheduled run |

Add a little randomness to TTLs (`300 + random(0, 30)` seconds) so thousands of keys cached at the same moment don't all expire at the same moment.

## Stampedes

When a popular key expires, every request that arrives before it's refilled misses at once, and they all hit the database together: a **cache stampede**. Ways to prevent it:

- **A lock**: the first request to miss takes a short lock with `SET lock:key 1 NX EX 10` and recomputes; the others wait briefly and read the cache again, or serve the stale value.
- **Refresh early**: when a value is near its expiry, one request recomputes it in the background while the others keep using the old one.
- **Never expire, refresh on a schedule**: for a handful of very hot keys, a background job rewrites them every minute.

```text
> SET lock:cache:product:1 "1" NX EX 10
OK
> SET lock:cache:product:1 "1" NX EX 10
(nil)
```

Only the first `SET ... NX` succeeds, so only one request rebuilds the value.

## When memory is full

Set `maxmemory` and an eviction policy on a cache server, so Redis removes old keys instead of refusing writes:

| `maxmemory-policy` | Removes |
|---|---|
| `noeviction` (default) | nothing: writes fail with an OOM error |
| `allkeys-lru` | the least recently used keys: the usual choice for a cache |
| `allkeys-lfu` | the least frequently used keys |
| `volatile-lru`, `volatile-ttl` | only keys that have a TTL |

```text
> CONFIG GET maxmemory-policy
1) "maxmemory-policy"
2) "noeviction"
```

Use `noeviction` on a Redis that holds data you can't rebuild (queues, sessions), and a separate instance or an `allkeys-` policy for the cache.

## What not to cache

- **Anything per user under a shared key.** `cache:account-page` cached for one user and served to another is a data leak. Put the user id in the key (`cache:account:42`), or don't cache it.
- **Secrets in plain text.** Redis is often less protected than the database. Don't cache passwords, tokens or full card numbers.
- **Data that must be exactly current**: balances, stock at checkout. Read those from the database, and use the cache for the product page around them.
