---
title: "How to: query MongoDB from Python"
group: How to
summary: A small data layer with pymongo - connecting with timeouts, find and sort, aggregation, Decimal128 and dates, atomic updates that return the new value, handling duplicate keys, and connection settings for real apps.
---
`pymongo` is MongoDB's official Python driver. Its methods mirror the shell's, with snake_case names: `find_one`, `insert_many`, `update_one`, `find_one_and_update`. Filters and updates are plain Python dicts.

```bash
uv add pymongo        # or: pip install pymongo
```

## The data layer

The module below wraps four jobs the shop needs: a product list, a "best customers" report, taking stock safely, and adding a customer. Each function hides the query, so the rest of the program never builds filters from raw input.

```python
"""A small data layer for the shop database with pymongo."""
from datetime import datetime, timezone

from pymongo import ASCENDING, MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError

client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=3000, tz_aware=True)
db = client["shop"]


def products_in(category: str) -> list[dict]:
    cursor = db.products.find({"category": category}, {"_id": 1, "name": 1, "price": 1}).sort("price", ASCENDING)
    return [{**p, "price": p["price"].to_decimal()} for p in cursor]


def customer_totals() -> list[dict]:
    pipeline = [
        {"$match": {"status": {"$ne": "cancelled"}}},
        {"$unwind": "$items"},
        {"$group": {"_id": "$customer_id",
                    "spent": {"$sum": {"$multiply": ["$items.qty", "$items.unit_price"]}}}},
        {"$lookup": {"from": "customers", "localField": "_id", "foreignField": "_id", "as": "c"}},
        {"$unwind": "$c"},
        {"$project": {"_id": 0, "name": "$c.name", "spent": 1}},
        {"$sort": {"spent": -1}},
        {"$limit": 3},
    ]
    return [{"name": r["name"], "spent": r["spent"].to_decimal()} for r in db.orders.aggregate(pipeline)]


def take_stock(product_id: int, qty: int) -> int | None:
    """Lower the stock if enough is left; return the new level, or None if there wasn't enough."""
    doc = db.products.find_one_and_update(
        {"_id": product_id, "stock": {"$gte": qty}},
        {"$inc": {"stock": -qty}},
        projection={"stock": 1},
        return_document=ReturnDocument.AFTER,
    )
    return None if doc is None else doc["stock"]


def add_customer(name: str, email: str) -> int | None:
    next_id = (db.customers.find_one(sort=[("_id", -1)]) or {"_id": 0})["_id"] + 1
    try:
        db.customers.insert_one({"_id": next_id, "name": name, "email": email, "country": "UK",
                                 "joined": datetime(2026, 12, 1, tzinfo=timezone.utc)})
        return next_id
    except DuplicateKeyError:
        return None


if __name__ == "__main__":
    for p in products_in("audio"):
        print(f"{p['_id']:>3}  {p['name']:<28} {p['price']:>7}")
    print(customer_totals())
    print("take 2 monitors:", take_stock(4, 2))
    print("take 9 monitors:", take_stock(4, 9))
    print("add Hedy:", add_customer("Hedy Lamarr", "hedy@example.com"))
    print("add Ada again:", add_customer("Ada Again", "ada@example.com"))
    print("stored price type:", type(db.products.find_one({"_id": 1})["price"]).__name__)
```

Run against the [sample database](/nosql-reference/sample-database):

```text
 10  Portable speaker               49.00
  7  Noise-cancelling headphones   199.00
[{'name': 'Margaret Hamilton', 'spent': Decimal('583.00')}, {'name': 'Ada Lovelace', 'spent': Decimal('367.47')}, {'name': 'Alan Turing', 'spent': Decimal('298.00')}]
take 2 monitors: 3
take 9 monitors: None
add Hedy: 9
add Ada again: None
stored price type: Decimal128
```

## What each part does

**Connecting.** Create **one** `MongoClient` when the program starts and share it: it holds a pool of connections and is safe to use from many threads. `serverSelectionTimeoutMS=3000` makes a missing server fail after 3 seconds instead of 30. `tz_aware=True` returns dates as timezone-aware UTC `datetime`s; without it you get naive ones, which are easy to mix up with local time.

**Reading.** `find` returns a cursor; iterating it fetches results in batches. `sort("price", ASCENDING)` or `sort([("a", 1), ("b", -1)])` orders them. `find_one` returns a dict or `None`.

**Types.** BSON types arrive as Python types: strings, ints, floats, `datetime`, lists and dicts. Two need care:

| BSON | In Python | Note |
|---|---|---|
| `Decimal128` | `bson.decimal128.Decimal128` | call `.to_decimal()` for a `decimal.Decimal` you can do maths with; wrap a `Decimal` in `Decimal128(...)` to store it |
| `ObjectId` | `bson.objectid.ObjectId` | `str(oid)` for JSON; `ObjectId(text)` to query by one (it raises `InvalidId` on bad input) |

**Atomic stock.** `take_stock` puts the check (`stock >= qty`) in the filter and the change (`$inc`) in the update, so it's one atomic operation: two buyers can't both take the last monitor. `find_one_and_update` with `ReturnDocument.AFTER` returns the new stock level, or `None` when the filter didn't match.

**Duplicate keys.** The `email` field has a unique index, so inserting a second customer with Ada's email raises `DuplicateKeyError`. Catching it is the reliable way to enforce uniqueness: checking first with `find_one` and then inserting leaves a gap in which another request can insert the same email.

> [!PITFALL]
> `add_customer` picks the next `_id` by reading the highest one. Two requests at once could pick the same id; one would then fail with `DuplicateKeyError` rather than corrupt data, but it would fail. Real applications let MongoDB make an `ObjectId`, or hand out numbers with an atomic counter (`find_one_and_update` with `$inc` on a counters document, see [insert, update and delete](/nosql-reference/insert-update-delete)).

## Errors worth catching

| Exception (`pymongo.errors`) | Means |
|---|---|
| `DuplicateKeyError` | a unique index refused the write |
| `WriteError` (code 121) | schema validation refused the document: see [schema validation](/nosql-reference/schema-validation) |
| `ServerSelectionTimeoutError` | no server reachable: wrong URL, server down, network or firewall |
| `OperationFailure` | the server refused the command: bad syntax, no permission, auth failed |
| `AutoReconnect` | the connection dropped mid-operation; retry if the operation is safe to repeat |

Drivers retry a failed write once by default when the network blips (`retryWrites=true`), so most `AutoReconnect`s never reach your code.

## Connection settings for a real app

Put the whole connection string in an environment variable, not in the code:

```bash
export MONGODB_URI="mongodb://shop_app:PASSWORD@db1.internal:27017,db2.internal:27017/shop?replicaSet=rs0&authSource=shop&tls=true"
```

```python
import os
from pymongo import MongoClient

client = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=3000, tz_aware=True)
db = client.get_default_database()     # the database named in the URI: shop
```

The URI names every replica set member (the driver finds the primary and fails over by itself), the user and the database it authenticates against, and TLS. The user should be the least-privilege `shop_app` from [securing MongoDB and Redis](/nosql-reference/securing-mongodb-and-redis).

For async code (FastAPI and other asyncio apps), pymongo has an async client with the same methods: `from pymongo import AsyncMongoClient`, then `await db.products.find_one(...)`. (It replaces the older Motor library.)

## Testing

Point tests at a real MongoDB in a container rather than a mock: queries are where the bugs are. Give each test run its own database name (`shop_test_<random>`), load a small fixture, and drop the database afterwards.
