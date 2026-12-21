---
title: "N7: A million events"
group: "Part 4: NoSQL in applications"
summary: Scale the SSH hunt to a million events - generate them, find the slow queries with explain and the profiler, design compound indexes with the ESR rule, and compare one document per event with the bucket pattern and time series collections.
---
## What you'll build

[N4](/tracks/nosql-foundations/n04-ssh-log-hunt)'s hunt ran on about four hundred events, where every query is instant. A real fleet logs that many in a minute. In this module you'll generate **a million** SSH login events for a month across ten servers, with the same kinds of attack hidden inside, and make every detection fast without changing a single answer.

The project is **hunt-at-scale**: a generator, the hunt's queries, the indexes they need, a bucket collection for the one question no index can help, and a benchmark that shows each query's plan and proves the answers didn't change:

```text
query                          ms      keys      docs  answer      plan
ip_history                    0.8        61        61  18f3958be9  IXSCAN ip_ts
user_failures                 1.0        20        20  0465f8c89d  IXSCAN user_result_ts
top_failing_ips               5.6     20882         0  c8446f7360  PROJECTION_COVERED, IXSCAN failures_ts_ip
...
```

## What you'll learn

- Generating a million realistic events quickly, with **`insert_many`** in batches
- Finding slow queries with the **profiler**, and reading **`explain("executionStats")`**
- **Compound indexes** in Equality, Sort, Range order (the **ESR rule**), and **covered** queries
- **Partial** indexes for "only failures", and **TTL** indexes for "only the last 30 days"
- Queries an index can't help, and rewrites that let it
- The **bucket pattern**, and MongoDB's **time series collections**
- Measuring every change: before and after, with the same answers

You need the setup from [N0](/tracks/nosql-foundations/n00-setup), Python 3.12+ with `pymongo` ([N5](/tracks/nosql-foundations/n05-python-data-layer)), and about 300 MB of free disk space.

## Step 1: a million events

`gen.py` writes a month (March 2026) of logins for ten servers: 200 staff logging in with keys from the office, a constant background of scanners guessing passwords from all over the internet, and three attacks, the same kinds you hunted in N4:

- a **brute force**: 2,400 guesses at `bastion-01` in about 40 minutes on 12 March,
- a slow **password spray**: one guess every 15 to 25 minutes for five days, a different username each time,
- a **break-in**: 60 failed passwords for `deploy` on `build-02`, then one that works, on 21 March.

Every address comes from the ranges reserved for documentation, so none is real, and a fixed seed makes the same million events on every run:

```python
"""gen.py: a month of SSH login events for a fleet of ten servers, a million of them, with three
attacks hidden inside. The same seed gives the same million events on every run.

    python3 gen.py [--db hunt] [--count 1000000]

Every address is from the ranges reserved for documentation (RFC 5737), so none is real:
192.0.2.0/24 is the office, 198.51.100.0/24 and 203.0.113.0/24 are "the internet".
"""
import argparse
import os
import random
import time
from datetime import datetime, timedelta, timezone

from pymongo import MongoClient

START = datetime(2026, 3, 1, tzinfo=timezone.utc)
DAYS = 30
HOSTS = [f"{kind}-{n:02d}" for kind in ("web", "db", "build") for n in range(1, 4)] + ["bastion-01"]
STAFF = [f"user{n:03d}" for n in range(1, 201)]
GUESSES = ["root", "admin", "test", "ubuntu", "oracle", "pi", "postgres", "git", "user", "guest",
           "ftp", "jenkins", "deploy", "support", "backup", "www-data", "mysql", "nagios", "tomcat", "vagrant"]
BATCH = 10_000


def events(count, rng):
    """Yield (ts, host, user, ip, result, method) tuples; not in time order."""
    made = 0

    def at(day, seconds):
        return START + timedelta(days=day, seconds=seconds)

    # The three attacks first, so they're always there whatever the count.
    # 1. Brute force: 2,400 guesses at bastion-01 in about 40 minutes on 12 March.
    t = 11 * 86400 + 2 * 3600 + 14 * 60
    for _ in range(2400):
        yield at(0, t), "bastion-01", rng.choice(GUESSES), "203.0.113.45", "failure", "password"
        t += rng.choice((1, 1, 2))
        made += 1
    # 2. A slow password spray: one guess every 15-25 minutes for five days, a new name each time.
    t = 14 * 86400
    while t < 19 * 86400:
        yield at(0, t), "web-01", rng.choice(STAFF + GUESSES), "198.51.100.7", "failure", "password"
        t += rng.randint(15 * 60, 25 * 60)
        made += 1
    # 3. A break-in: 60 failed passwords for deploy on build-02, then one that works, on 21 March.
    t = 20 * 86400 + 1 * 3600 + 3 * 60
    for _ in range(60):
        yield at(0, t), "build-02", "deploy", "198.51.100.23", "failure", "password"
        t += rng.randint(4, 9)
        made += 1
    yield at(0, t + 5), "build-02", "deploy", "198.51.100.23", "success", "password"
    made += 1

    # Everything else: staff logging in with keys from the office (about 45%), and the constant
    # background of scanners guessing passwords from all over the internet (about 55%).
    scanners = [f"198.51.100.{n}" for n in range(30, 255)] + [f"203.0.113.{n}" for n in range(60, 255)]
    home = {user: f"192.0.2.{rng.randint(10, 250)}" for user in STAFF}
    while made < count:
        day = rng.randrange(DAYS)
        if rng.random() < 0.45:
            user = rng.choice(STAFF)
            seconds = rng.randint(7, 19) * 3600 + rng.randrange(3600)       # working hours
            result = "success" if rng.random() < 0.995 else "failure"
            yield at(day, seconds), rng.choice(HOSTS), user, home[user], result, "publickey"
        else:
            ip = scanners[min(int(rng.expovariate(1 / 60)), len(scanners) - 1)]  # a few scan a lot
            yield at(day, rng.randrange(86400)), rng.choice(HOSTS), rng.choice(GUESSES), ip, "failure", "password"
        made += 1


def main():
    parser = argparse.ArgumentParser(description="Generate a month of SSH login events.")
    parser.add_argument("--db", default="hunt")
    parser.add_argument("--count", type=int, default=1_000_000)
    args = parser.parse_args()
    client = MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27017"))
    client.drop_database(args.db)                         # start clean: events, indexes, buckets
    coll = client[args.db].events
    rng = random.Random(2026)
    rows = sorted(events(args.count, rng))                 # a log is written in time order
    started = time.perf_counter()
    for i in range(0, len(rows), BATCH):
        coll.insert_many(
            [{"ts": ts, "host": host, "user": user, "ip": ip, "result": result, "method": method}
             for ts, host, user, ip, result, method in rows[i:i + BATCH]],
            ordered=False)                                  # the server may write a batch in any order
    seconds = time.perf_counter() - started
    print(f"inserted {len(rows):,} events in {seconds:.1f} s ({len(rows) / seconds:,.0f} a second)")


if __name__ == "__main__":
    main()
```

```text
$ python3 gen.py
inserted 1,000,000 events in 7.2 s (138,055 a second)
```

```js
db.events.findOne({ ip: "198.51.100.23", result: "success" }, { _id: 0 })
```

```text
{
  ts: ISODate('2026-03-21T01:09:35.000Z'),
  host: 'build-02',
  user: 'deploy',
  ip: '198.51.100.23',
  result: 'success',
  method: 'password'
}
```

Two things make it fast. **`insert_many`** sends 10,000 documents in one request instead of 10,000 requests, and **`ordered=False`** lets the server write them in any order (and carry on past a bad document instead of stopping). The difference is large:

```text
20,000 x insert_one, no extra indexes          5.97 s
1 x insert_many(20,000), no extra indexes      0.10 s
1 x insert_many(20,000), 3 more indexes        0.19 s
```

One request per document spends almost all its time waiting for the network round trip. The last line is a reminder that **indexes cost writes**: every index is one more structure to update for every insert. Index what you query, not everything.

## Step 2: the questions, and how slow they are

`bench.py` asks the hunt's questions. Each is an ordinary query or pipeline you've written before:

```python
QUERIES = {
    # An incident view: everything one address did, in order.
    "ip_history": {"find": {"ip": "198.51.100.23"}, "sort": {"ts": 1}},
    # The last failures for one account in a week, newest first (equality, sort, range).
    "user_failures": {"find": {"user": "deploy", "result": "failure", "ts": {"$gte": day(15), "$lt": day(22)}},
                      "sort": {"ts": -1}, "limit": 20},
    # Who failed most on one day?
    "top_failing_ips": {"pipeline": [
        {"$match": {**FAILED, "ts": {"$gte": day(12), "$lt": day(13)}}},
        {"$group": {"_id": "$ip", "failures": {"$sum": 1}}},
        {"$sort": {"failures": -1, "_id": 1}},
        {"$limit": 5}]},
    ...
}
```

(the full list is in the project solution). For each, it takes the middle of three timings, asks the server **how** it ran the query with `explain`, and hashes the answer. Here's the collection with no indexes but `_id`:

```text
$ python3 bench.py
query                          ms      keys      docs  answer      plan
ip_history                  174.4         0   1000000  18f3958be9  COLLSCAN
user_failures               303.0         0   1000000  0465f8c89d  COLLSCAN
top_failing_ips             291.0         0   1000000  c8446f7360  COLLSCAN
bursts                      321.1         0   1000000  fd5df157c0  COLLSCAN
success_after_failures      692.1         0   1000000  ea3440d19b  COLLSCAN
spray                       253.3         0   1000000  9ab88a8cf5  COLLSCAN
spray_buckets            (no failures_daily collection yet)
one_day_expr                272.1         0   1000000  844e2fe60b  COLLSCAN
one_day_range               164.4         0   1000000  844e2fe60b  COLLSCAN
```

Every query reads all **1,000,000** documents (`docs`) through a **COLLSCAN**, a collection scan: no index, so the server looks at every document to find the few that match. `ip_history` returns 61 events and reads a million to find them. (`spray_buckets` uses a collection that Step 7 creates.)

## Step 3: finding slow queries in a running system

A benchmark is how you test a change. In production, the server tells you which queries are slow. The **profiler** records every operation slower than a threshold into the `system.profile` collection:

```js
db.setProfilingLevel(1, { slowms: 100 })
```

```text
{
  was: 0,
  slowms: 100,
  slowinprogms: Long('5000'),
  sampleRate: 1,
  ok: 1
}
```

```js
db.events.find({ ip: "198.51.100.23" }).sort({ ts: 1 }).toArray().length
```

```text
61
```

```js
db.system.profile.find({ ns: "hunt.events" }, { op: 1, "command.filter": 1, millis: 1, docsExamined: 1, nreturned: 1, planSummary: 1, _id: 0 })
  .sort({ ts: -1 }).limit(1).toArray()
```

```text
[
  {
    op: 'query',
    command: { filter: { ip: '198.51.100.23' } },
    docsExamined: 1000000,
    nreturned: 61,
    millis: 206,
    planSummary: 'COLLSCAN'
  }
]
```

`planSummary: 'COLLSCAN'` with `docsExamined: 1000000` and `nreturned: 61` is the signature of a missing index: the server did a million units of work for 61 results. Level 1 records only slow operations, so it's cheap enough to leave on; level 2 records everything (for a short investigation only), and level 0 turns it off. Without the profiler, the server log has the same information for operations over `slowms`.

```js
db.setProfilingLevel(0)
```

```text
{
  was: 1,
  slowms: 100,
  slowinprogms: Long('5000'),
  sampleRate: 1,
  ok: 1
}
```

> [!TIP]
> The ratio to look for, in the profiler and in `explain`, is **examined to returned**. Examining 61 documents to return 61 is perfect. Examining a million to return 61 is a missing or unusable index. Time alone can mislead: a slow query on an idle laptop is a disaster on a busy server.

## Step 4: indexes that follow the questions

Each index in `indexes.py` exists for one or more of the questions:

```python
"""indexes.py: the indexes the hunt needs, one per question it asks. Run after gen.py.

    python3 indexes.py [--db hunt] [--drop]     --drop removes them again, to compare
"""
import argparse
import os
import time

from pymongo import MongoClient

INDEXES = {
    # equality on ip, then ts for the sort and for "the 10 minutes before" (ip_history, the $lookup)
    "ip_ts": {"keys": [("ip", 1), ("ts", 1)]},
    # Equality, Sort, Range: user and result are equalities, ts is both the sort and the range
    "user_result_ts": {"keys": [("user", 1), ("result", 1), ("ts", -1)]},
    # only failures, by time, with the address: small, and enough to answer the day reports alone
    "failures_ts_ip": {"keys": [("ts", 1), ("ip", 1)], "partialFilterExpression": {"result": "failure"}},
    # any event by time
    "ts": {"keys": [("ts", 1)]},
    # only the rare logins that worked with a password: a tiny index that the outer $match of
    # success_after_failures can use. A plain index on result would also match "failure", half
    # the collection, and tempt the planner into fetching 550,000 documents through it.
    "password_logins": {"keys": [("result", 1), ("method", 1)],
                        "partialFilterExpression": {"result": "success", "method": "password"}},
}


def main():
    parser = argparse.ArgumentParser(description="Create (or drop) the hunt's indexes.")
    parser.add_argument("--db", default="hunt")
    parser.add_argument("--drop", action="store_true")
    args = parser.parse_args()
    db = MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27017"))[args.db]
    for name, spec in INDEXES.items():
        if args.drop:
            if name in db.events.index_information():
                db.events.drop_index(name)
            continue
        started = time.perf_counter()
        options = {k: v for k, v in spec.items() if k != "keys"}
        db.events.create_index(spec["keys"], name=name, **options)
        print(f"{name:<16} built in {time.perf_counter() - started:5.1f} s")
    sizes = db.command("collStats", "events")["indexSizes"]
    print("index sizes (MB): " + ", ".join(f"{n} {s / 2**20:.1f}" for n, s in sizes.items()))


if __name__ == "__main__":
    main()
```

### The ESR rule

A compound index is sorted by its first field, then by the second within each value of the first, and so on, like a phone book sorted by surname and then first name. The order of the fields decides which queries it can help. The rule of thumb is **ESR**: put fields tested for **E**quality first, then the field you **S**ort by, then fields with a **R**ange condition.

`user_failures` asks for `user: "deploy"` and `result: "failure"` (equalities), sorted by `ts` (sort), within a week of `ts` (range). In the index `user_result_ts`, all of deploy's failures sit together, already in time order, so the server jumps to them and walks the week backwards. Put `ts` first and the server has to walk through every event of the week, for everyone, picking out deploy's. Here's the difference for *all* of deploy's failures that week (no limit), with each index forced in turn:

```text
$ python3 indexes.py
ip_ts            built in   1.8 s
user_result_ts   built in   1.1 s
failures_ts_ip   built in   0.8 s
ts               built in   0.6 s
password_logins  built in   0.3 s
index sizes (MB): _id_ 10.3, ip_ts 12.6, user_result_ts 11.6, failures_ts_ip 13.7, ts 10.5, password_logins 0.0
```

```js
db.events.createIndex({ ts: -1, user: 1, result: 1 }, { name: "ts_first" })
```

```text
ts_first
```

```js
const filter = { user: "deploy", result: "failure", ts: { $gte: ISODate("2026-03-15"), $lt: ISODate("2026-03-22") } };
["user_result_ts", "ts_first"].map(name => {
  const s = db.events.find(filter).sort({ ts: -1 }).hint(name).explain("executionStats").executionStats;
  return { index: name, keysExamined: s.totalKeysExamined, docsExamined: s.totalDocsExamined, returned: s.nReturned };
})
```

```text
[
  {
    index: 'user_result_ts',
    keysExamined: 6519,
    docsExamined: 6519,
    returned: 6519
  },
  {
    index: 'ts_first',
    keysExamined: 193597,
    docsExamined: 6519,
    returned: 6519
  }
]
```

```js
db.events.dropIndex("ts_first")
```

With the right order, the keys examined equal the results. With `ts` first, the server walks the whole week. (With `limit(20)` the gap is smaller, because the walk stops after 20 matches, but it grows with every user who logs in less often than deploy.) `hint()` forces a particular index, which is useful for comparisons like this one; in an application, leave the choice to the planner.

### Covered queries and partial indexes

`failures_ts_ip` has two more tricks. It's **partial**: `partialFilterExpression: { result: "failure" }` means only failures are in it, so it's smaller than a full index on `ts` and `ip`, and a query can use it only if its filter includes `result: "failure"`. And it holds everything the day reports need, `ts` and `ip`, so those queries are **covered**: answered from the index alone, without reading a single document (`docs` is 0, plan `PROJECTION_COVERED`).

`password_logins` is partial in the other direction: it holds only the few logins that **succeeded with a password**, which is where `success_after_failures` starts. A full index on `result` would be a trap. It would also match `result: "failure"`, half the collection, and the planner could pick it for a query over failures and then fetch 550,000 documents one by one through it, slower than just scanning.

## Step 5: after

```text
$ python3 bench.py
query                          ms      keys      docs  answer      plan
ip_history                    1.1        61        61  18f3958be9  IXSCAN ip_ts
user_failures                 1.1        20        20  0465f8c89d  IXSCAN user_result_ts
top_failing_ips               5.5     20882         0  c8446f7360  PROJECTION_COVERED, IXSCAN failures_ts_ip
bursts                       20.0     20882         0  fd5df157c0  PROJECTION_COVERED, IXSCAN failures_ts_ip
success_after_failures        1.0         1         1  ea3440d19b  IXSCAN password_logins
spray                       243.8         0   1000000  9ab88a8cf5  COLLSCAN
spray_buckets            (no failures_daily collection yet)
one_day_expr                251.8         0   1000000  844e2fe60b  COLLSCAN
one_day_range                 3.5     35860         0  844e2fe60b  COUNT_SCAN ts
```

Every answer hash is the same as before; most queries are hundreds of times faster. Two lines still read a million documents, for two different reasons.

## Step 6: when the index can't help

`one_day_expr` and `one_day_range` count the same day's events:

```python
    "one_day_expr": {"count": {"$expr": {"$and": [{"$eq": [{"$month": "$ts"}, 3]}, {"$eq": [{"$dayOfMonth": "$ts"}, 12]}]}}},
    "one_day_range": {"count": {"ts": {"$gte": day(12), "$lt": day(13)}}},
```

The index `ts` is sorted by `ts`, but `$dayOfMonth` computes a new value from each document's `ts`, and the index knows nothing about that value, so the server has to compute it for all million documents. The range compares `ts` itself, so the server walks the index from 12 March to 13 March, and with `COUNT_SCAN` it doesn't even fetch the documents. Write conditions on the **stored field**, not on a function of it: a range instead of "day of month equals", `ts >= x` instead of "`ts` minus a week is after `y`".

`spray` is different. It asks about **every** failure of the month (550,000 of them), grouped by address. No index makes reading half a million documents cheap: the work is in the reading. That needs a different shape of data.

## Step 7: the bucket pattern

The spray question only needs, for each address, which usernames it tried. A **bucket** document summarises many events: here, one document per address per day, with that day's failure count and the set of usernames tried. That's the **bucket pattern** from [schema design](/nosql-reference/schema-design):

```python
"""buckets.py: the bucket pattern. One document per address per day, holding that day's count of
failed logins and the usernames tried, so month-long questions read thousands of small documents
instead of a million events.

    python3 buckets.py [--db hunt]      build failures_daily from every event (once)

From then on, whatever writes an event also calls record(), which keeps its bucket up to date.
"""
import argparse
import os

from pymongo import MongoClient


def build(db):
    db.failures_daily.drop()
    db.events.aggregate([
        {"$match": {"result": "failure"}},
        {"$group": {"_id": {"ip": "$ip", "day": {"$dateTrunc": {"date": "$ts", "unit": "day"}}},
                    "failures": {"$sum": 1}, "users": {"$addToSet": "$user"}}},
        {"$project": {"_id": 0, "ip": "$_id.ip", "day": "$_id.day", "failures": 1, "users": 1}},
        {"$merge": {"into": "failures_daily"}},
    ])
    db.failures_daily.create_index([("ip", 1), ("day", 1)], unique=True)
    return db.failures_daily.count_documents({})


def record(db, event):
    """Add one failed login to its bucket, creating the bucket if it's the first of the day."""
    if event["result"] != "failure":
        return
    day = event["ts"].replace(hour=0, minute=0, second=0, microsecond=0)
    db.failures_daily.update_one(
        {"ip": event["ip"], "day": day},
        {"$inc": {"failures": 1}, "$addToSet": {"users": event["user"]}},
        upsert=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the daily failure buckets.")
    parser.add_argument("--db", default="hunt")
    args = parser.parse_args()
    db = MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27017"))[args.db]
    print(f"failures_daily: {build(db):,} buckets from {db.events.count_documents({'result': 'failure'}):,} failures")
```

`build()` creates the buckets once from the existing events with `$merge`. From then on, `record()` keeps them up to date as events arrive: one upsert per failure, `$inc` for the count and `$addToSet` for the username, both atomic. The unique index on `(ip, day)` makes sure two writers can't create the same bucket twice.

```text
$ python3 buckets.py
failures_daily: 12,493 buckets from 552,859 failures
```

```js
db.failures_daily.findOne({ ip: "198.51.100.7" }, { _id: 0, users: { $slice: 5 } })
```

```text
{
  failures: 72,
  users: [ 'user101', 'user126', 'user151', 'user130', 'user164' ],
  ip: '198.51.100.7',
  day: ISODate('2026-03-15T00:00:00.000Z')
}
```

The spray query over 12,493 buckets instead of a million events:

```python
    "spray_buckets": {"coll": "failures_daily", "pipeline": [
        {"$unwind": "$users"},
        {"$group": {"_id": "$ip", "users": {"$addToSet": "$users"}}},
        {"$project": {"users": {"$size": "$users"}}},
        {"$match": {"users": {"$gte": 50}}},
        {"$sort": {"_id": 1}}]},
```

```text
$ python3 bench.py
query                          ms      keys      docs  answer      plan
ip_history                    0.7        61        61  18f3958be9  IXSCAN ip_ts
user_failures                 0.5        20        20  0465f8c89d  IXSCAN user_result_ts
top_failing_ips               4.6     20882         0  c8446f7360  PROJECTION_COVERED, IXSCAN failures_ts_ip
bursts                       22.1     20882         0  fd5df157c0  PROJECTION_COVERED, IXSCAN failures_ts_ip
success_after_failures        1.2         1         1  ea3440d19b  IXSCAN password_logins
spray                       228.3         0   1000000  9ab88a8cf5  COLLSCAN
spray_buckets                23.7         0     12493  9ab88a8cf5  COLLSCAN
one_day_expr                412.4         0   1000000  844e2fe60b  COLLSCAN
one_day_range                 5.5     35860         0  844e2fe60b  COUNT_SCAN ts
```

`spray_buckets` is about ten times faster than `spray`, with the same answer hash. The cost is the one you always pay for a summary: extra writes, and a second copy of the facts that has to be kept right. Choose the bucket size from the questions: per day suits "over the month"; per hour would suit "over the day".

## Step 8: time series collections

Events like these (a timestamp, a few labels, a measurement) are common enough that MongoDB has a collection type for them. A **time series collection** stores documents in buckets automatically, grouped by a **meta field** and by time, and compresses them:

```js
db.events_ts.drop();
db.events.aggregate([
  { $project: { _id: 0 } },
  { $out: { db: "hunt", coll: "events_ts", timeseries: { timeField: "ts", metaField: "host", granularity: "seconds" } } }
]);
const regular = db.events.stats(), series = db.events_ts.stats();
({ regular_MB: +(regular.storageSize / 2 ** 20).toFixed(1), regular_indexes_MB: +(regular.totalIndexSize / 2 ** 20).toFixed(1),
   timeseries_MB: +(series.storageSize / 2 ** 20).toFixed(1), buckets: db.system.buckets.events_ts.countDocuments() })
```

```text
{
  regular_MB: 31,
  regular_indexes_MB: 58.6,
  timeseries_MB: 7.9,
  buckets: 7181
}
```

The same million events take about a quarter of the disk space, stored as a few thousand internal buckets. You read and write it like any collection, and the server unpacks the buckets for you:

```js
db.events_ts.countDocuments({ ts: { $gte: ISODate("2026-03-12"), $lt: ISODate("2026-03-13") } })
```

```text
35860
```

The same 35,860 as `one_day_range`. Time series collections are the right choice for append-only measurements that you query by time and label: metrics, sensor readings, logs. They're the wrong choice for documents you update or delete one by one (both are limited), or that need unique indexes. A security log is append-only, so `events` could well be one; the bucket collection above, which is updated constantly, couldn't.

```js
db.events_ts.drop()
```

## Step 9: keeping only what you need

A month of events is a million documents; a year is twelve million, and most of it will never be read. A **TTL index** (time to live) deletes documents automatically once a date field is older than a limit. A background task checks about once a minute:

```js
db.recent_alerts.drop();
db.recent_alerts.createIndex({ raised_at: 1 }, { expireAfterSeconds: 30 * 24 * 3600 });
db.recent_alerts.getIndexes().filter(i => "expireAfterSeconds" in i)
```

```text
[
  {
    v: 2,
    key: { raised_at: 1 },
    name: 'raised_at_1',
    expireAfterSeconds: 2592000
  }
]
```

On `events` itself the generated data would vanish immediately (March 2026 is more than 30 days ago), so the TTL index here is on a small collection of its own. A time series collection has the same feature built in: `expireAfterSeconds` in its options.

```js
db.recent_alerts.drop()
```

## Practice

**1.** An analyst often asks "every event on one server in one hour, newest first": `{ host: "web-01", ts: { $gte: ..., $lt: ... } }` sorted by `ts` descending. Which index would you create? Check it with `explain`.

:::solution
`host` is an equality and `ts` is both the sort and the range, so the ESR index is `{ host: 1, ts: -1 }`:

```js
db.events.createIndex({ host: 1, ts: -1 }, { name: "host_ts" });
const s = db.events.find({ host: "web-01", ts: { $gte: ISODate("2026-03-12T02:00:00Z"), $lt: ISODate("2026-03-12T03:00:00Z") } })
  .sort({ ts: -1 }).explain("executionStats");
({ index: JSON.stringify(s.queryPlanner.winningPlan).match(/"indexName":"(\w+)"/)[1],
   keys: s.executionStats.totalKeysExamined, docs: s.executionStats.totalDocsExamined, returned: s.executionStats.nReturned })
```

```text
{ index: 'host_ts', keys: 65, docs: 65, returned: 65 }
```

As many keys and documents examined as returned. (`{ ts: -1, host: 1 }` would also work, less well: it reads the hour's events for every server and skips the other nine servers' keys.)

```js
db.events.dropIndex("host_ts")
```
:::

**2.** Count the failed logins on 21 March. Can `failures_ts_ip` answer it without reading any documents?

:::solution
```js
const q = { result: "failure", ts: { $gte: ISODate("2026-03-21"), $lt: ISODate("2026-03-22") } };
const s = JSON.stringify(db.events.explain("executionStats").aggregate([{ $match: q }, { $count: "n" }]));
({ failures: db.events.countDocuments(q), index: s.match(/"indexName":"(\w+)"/)[1],
   docsExamined: Number(s.match(/"totalDocsExamined":(\d+)/)[1]) })
```

```text
{ failures: 18460, index: 'failures_ts_ip', docsExamined: 0 }
```

Yes: the filter includes `result: "failure"`, so the partial index is allowed, and counting needs nothing but the index entries. No document was read.
:::

**3.** The spray buckets are per day. An attacker spreads a spray over 40 days instead of five. Does `spray_buckets` still find it? What if an attacker uses 20 addresses, two usernames each?

:::answer
Over 40 days: yes, as long as the buckets are kept for 40 days. The query unions the usernames across all of an address's buckets, whatever their days. If buckets older than 30 days were deleted (with TTL, say), a slow enough spray would slip under the threshold: keep summaries longer than the patterns you hunt. Twenty addresses with two names each: no. Each address tried only two usernames, far below 50. That needs a different question, such as "many addresses trying the same small set of usernames", grouped by username (or by the network the addresses share) instead of by address.
:::

## Project solution

> [!PROJECT]
> Build **hunt-at-scale**: `gen.py` (a million repeatable events with three attacks), `bench.py` (the hunt's queries, timed and explained, with answer hashes), `indexes.py` (one index per question, in ESR order, partial where it pays), `buckets.py` (daily failure buckets, built once and kept up to date), and a `check.sh` that compares every plan before and after and proves no answer changed.

:::solution Project solution
`gen.py` is in Step 1, `indexes.py` in Step 4 and `buckets.py` in Step 7.

`bench.py`:

```python
"""bench.py: run the hunt's queries on a million events, and show how each one is executed.

    python3 bench.py [--db hunt] [--plans]

For each query: the time (the middle of three runs), how many index keys and documents the
server examined, the plan (COLLSCAN reads every document; IXSCAN uses the named index), and a
short hash of the answer, so you can see that an index changed the speed but not the answer.
--plans prints only what doesn't depend on the machine (no times), for check.sh to compare.
"""
import argparse
import hashlib
import json
import os
import statistics
import time
from datetime import datetime, timezone

from pymongo import MongoClient


def day(d, hour=0):
    return datetime(2026, 3, d, hour, tzinfo=timezone.utc)


FAILED = {"result": "failure"}

QUERIES = {
    # An incident view: everything one address did, in order.
    "ip_history": {"find": {"ip": "198.51.100.23"}, "sort": {"ts": 1}},
    # The last failures for one account in a week, newest first (equality, sort, range).
    "user_failures": {"find": {"user": "deploy", "result": "failure", "ts": {"$gte": day(15), "$lt": day(22)}},
                      "sort": {"ts": -1}, "limit": 20},
    # Who failed most on one day?
    "top_failing_ips": {"pipeline": [
        {"$match": {**FAILED, "ts": {"$gte": day(12), "$lt": day(13)}}},
        {"$group": {"_id": "$ip", "failures": {"$sum": 1}}},
        {"$sort": {"failures": -1, "_id": 1}},
        {"$limit": 5}]},
    # Brute force: 100 or more failures from one address in a 5-minute window, on one day.
    "bursts": {"pipeline": [
        {"$match": {**FAILED, "ts": {"$gte": day(12), "$lt": day(13)}}},
        {"$group": {"_id": {"ip": "$ip", "window": {"$dateTrunc": {"date": "$ts", "unit": "minute", "binSize": 5}}},
                    "failures": {"$sum": 1}}},
        {"$match": {"failures": {"$gte": 100}}},
        {"$sort": {"_id.window": 1, "_id.ip": 1}}]},
    # The finding that matters: a password login that worked, after failures from the same address.
    "success_after_failures": {"pipeline": [
        {"$match": {"result": "success", "method": "password"}},
        {"$lookup": {"from": "events", "let": {"ip": "$ip", "t": "$ts"}, "as": "before", "pipeline": [
            {"$match": {"$expr": {"$and": [
                {"$eq": ["$ip", "$$ip"]}, {"$eq": ["$result", "failure"]},
                {"$gte": ["$ts", {"$dateSubtract": {"startDate": "$$t", "unit": "minute", "amount": 10}}]},
                {"$lt": ["$ts", "$$t"]}]}}},
            {"$count": "n"}]}},
        {"$match": {"before.n": {"$gte": 10}}},
        {"$project": {"_id": 0, "ts": 1, "user": 1, "ip": 1, "host": 1, "failures_before": {"$first": "$before.n"}}}]},
    # A password spray: one address trying 50 or more different usernames over the month.
    "spray": {"pipeline": [
        {"$match": FAILED},
        {"$group": {"_id": "$ip", "users": {"$addToSet": "$user"}}},
        {"$project": {"users": {"$size": "$users"}}},
        {"$match": {"users": {"$gte": 50}}},
        {"$sort": {"_id": 1}}]},
    # The same question, from the daily buckets that buckets.py keeps (a few thousand documents).
    "spray_buckets": {"coll": "failures_daily", "pipeline": [
        {"$unwind": "$users"},
        {"$group": {"_id": "$ip", "users": {"$addToSet": "$users"}}},
        {"$project": {"users": {"$size": "$users"}}},
        {"$match": {"users": {"$gte": 50}}},
        {"$sort": {"_id": 1}}]},
    # Events on 12 March, written two ways: computing on every document, or a range.
    "one_day_expr": {"count": {"$expr": {"$and": [{"$eq": [{"$month": "$ts"}, 3]}, {"$eq": [{"$dayOfMonth": "$ts"}, 12]}]}}},
    "one_day_range": {"count": {"ts": {"$gte": day(12), "$lt": day(13)}}},
}


def run(coll, q):
    if "find" in q:
        cursor = coll.find(q["find"], {"_id": 0}).sort(list(q["sort"].items()))
        return list(cursor.limit(q.get("limit", 0)))
    if "count" in q:
        return [coll.count_documents(q["count"])]
    return list(coll.aggregate(q["pipeline"]))


def explain(db, q):
    coll = q.get("coll", "events")
    if "find" in q:
        cmd = {"find": coll, "filter": q["find"], "projection": {"_id": 0}, "sort": q["sort"]}
        if "limit" in q:
            cmd["limit"] = q["limit"]
    elif "count" in q:
        cmd = {"aggregate": coll, "pipeline": [{"$match": q["count"]}, {"$count": "n"}], "cursor": {}}
    else:
        cmd = {"aggregate": coll, "pipeline": q["pipeline"], "cursor": {}}
    return db.command({"explain": cmd, "verbosity": "executionStats"})


def walk(node, found):
    """Collect the numbers and plan stages out of an explain result, wherever they are nested."""
    if isinstance(node, dict):
        stats = node.get("executionStats")
        if isinstance(stats, dict) and "totalDocsExamined" in stats:
            found["docs"] += stats["totalDocsExamined"]
            found["keys"] += stats["totalKeysExamined"]
        if node.get("stage") in ("COLLSCAN", "IXSCAN", "EXPRESS_IXSCAN", "COUNT_SCAN", "PROJECTION_COVERED"):
            name = node["stage"] + (f" {node['indexName']}" if "indexName" in node else "")
            if name not in found["stages"]:
                found["stages"].append(name)
        for key, value in node.items():
            if key not in ("rejectedPlans", "allPlansExecution"):
                walk(value, found)
    elif isinstance(node, list):
        for item in node:
            walk(item, found)
    return found


def main():
    parser = argparse.ArgumentParser(description="Time the hunt's queries and show their plans.")
    parser.add_argument("--db", default="hunt")
    parser.add_argument("--plans", action="store_true", help="leave out the times")
    args = parser.parse_args()
    db = MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27017"), tz_aware=True)[args.db]
    if not args.plans:
        print(f"{'query':<24} {'ms':>8} {'keys':>9} {'docs':>9}  {'answer':<10}  plan")
    collections = db.list_collection_names()
    for name, q in QUERIES.items():
        if q.get("coll", "events") not in collections:
            print(f"{name:<24} (no {q['coll']} collection yet)")
            continue
        times = []
        for _ in range(1 if args.plans else 3):
            start = time.perf_counter()
            rows = run(db[q.get("coll", "events")], q)
            times.append((time.perf_counter() - start) * 1000)
        answer = hashlib.sha256(json.dumps(rows, default=str, sort_keys=True).encode()).hexdigest()[:10]
        found = walk(explain(db, q), {"docs": 0, "keys": 0, "stages": []})
        plan = ", ".join(found["stages"])
        if args.plans:
            print(f"{name:<24} {found['keys']:>9} {found['docs']:>9}  {answer}  {plan}")
        else:
            print(f"{name:<24} {statistics.median(times):>8.1f} {found['keys']:>9} {found['docs']:>9}  {answer}  {plan}")


if __name__ == "__main__":
    main()
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - generate the million events in a scratch database, run every query before and after
# the indexes and buckets, compare the plans with the expected files, and make sure no index
# changed an answer. Takes about a minute.   PYTHON=.venv/bin/python sh check.sh
set -eu
cd "$(dirname "$0")"
py=${PYTHON:-python3}
db=hunt_check
"$py" gen.py --db "$db"
"$py" bench.py --db "$db" --plans > actual-before.txt
"$py" indexes.py --db "$db" > /dev/null
"$py" buckets.py --db "$db"
"$py" bench.py --db "$db" --plans > actual-after.txt
"$py" -c "from pymongo import MongoClient; MongoClient().drop_database('$db')"
status=0
for stage in before after; do
    if diff -u "expected-$stage.txt" "actual-$stage.txt"; then
        echo "$stage: every plan and answer matches"
    else
        echo "$stage: differs (see above)" >&2
        status=1
    fi
done
# the 4th column is the answer's hash: it must be the same before and after for every query
if awk '$4 ~ /^[0-9a-f]+$/ && length($4) == 10 { if ($1 in seen && seen[$1] != $4) bad = 1; seen[$1] = $4 } END { exit bad }' \
        actual-before.txt actual-after.txt; then
    echo "indexes and buckets changed no answer"
else
    echo "an answer changed!" >&2
    status=1
fi
[ $status -eq 0 ] && rm actual-before.txt actual-after.txt
exit $status
```

`expected-before.txt`:

```text
ip_history                       0   1000000  18f3958be9  COLLSCAN
user_failures                    0   1000000  0465f8c89d  COLLSCAN
top_failing_ips                  0   1000000  c8446f7360  COLLSCAN
bursts                           0   1000000  fd5df157c0  COLLSCAN
success_after_failures           0   1000000  ea3440d19b  COLLSCAN
spray                            0   1000000  9ab88a8cf5  COLLSCAN
spray_buckets            (no failures_daily collection yet)
one_day_expr                     0   1000000  844e2fe60b  COLLSCAN
one_day_range                    0   1000000  844e2fe60b  COLLSCAN
```

`expected-after.txt`:

```text
ip_history                      61        61  18f3958be9  IXSCAN ip_ts
user_failures                   20        20  0465f8c89d  IXSCAN user_result_ts
top_failing_ips              20882         0  c8446f7360  PROJECTION_COVERED, IXSCAN failures_ts_ip
bursts                       20882         0  fd5df157c0  PROJECTION_COVERED, IXSCAN failures_ts_ip
success_after_failures           1         1  ea3440d19b  IXSCAN password_logins
spray                            0   1000000  9ab88a8cf5  COLLSCAN
spray_buckets                    0     12493  9ab88a8cf5  COLLSCAN
one_day_expr                     0   1000000  844e2fe60b  COLLSCAN
one_day_range                35860         0  844e2fe60b  COUNT_SCAN ts
```

```text
$ PYTHON=.venv/bin/python sh check.sh
inserted 1,000,000 events in 7.2 s (138,107 a second)
failures_daily: 12,493 buckets from 552,859 failures
before: every plan and answer matches
after: every plan and answer matches
indexes and buckets changed no answer
```

The plans and hashes are the same on every machine with MongoDB 8, because the data is generated the same way everywhere. The check uses its own database, `hunt_check`, and drops it at the end.
:::

> [!CHALLENGE]
> Make `gen.py` stream events into MongoDB "live" (one batch a second, with the clock moving forward), calling `buckets.record()` for each failure, and keep the hunt running against it. Then turn the events into a time series collection with `expireAfterSeconds` for 30 days, and measure which queries get faster and which get slower.

## Quick reference

| Task | MongoDB |
|---|---|
| bulk insert | `insert_many(docs, ordered=False)` in batches of thousands |
| how a query ran | `.explain("executionStats")`: `totalKeysExamined`, `totalDocsExamined`, `nReturned` |
| record slow operations | `db.setProfilingLevel(1, { slowms: 100 })`, then `db.system.profile.find()` |
| compound index order | Equality, then Sort, then Range |
| index only some documents | `createIndex(keys, { partialFilterExpression: { result: "failure" } })` |
| answer from the index alone | project only indexed fields: `PROJECTION_COVERED`, `docsExamined: 0` |
| force an index (testing only) | `.hint("index_name")` |
| delete old documents | `createIndex({ date: 1 }, { expireAfterSeconds: n })` |
| condition an index can use | `ts: { $gte: a, $lt: b }`, not `$expr` on `$dayOfMonth` |
| summary per group and period | bucket documents, `upsert` with `$inc` and `$addToSet` |
| measurements over time | `createCollection(name, { timeseries: { timeField, metaField } })` |

## Self-check

1. `explain` shows `totalDocsExamined: 1000000` and `nReturned: 61`. What does that tell you?

:::answer
The server read every document to find 61 matches: a collection scan, because there's no index it can use for this filter (or the filter is written so that it can't use one). A good plan examines about as many as it returns.
:::

2. Why is `{ user: 1, result: 1, ts: -1 }` better than `{ ts: -1, user: 1, result: 1 }` for "all of deploy's failures this week, newest first"?

:::answer
With the equality fields first, all of deploy's failures are next to each other in the index, already sorted by time, so the server reads exactly the ones it returns. With `ts` first, the week's entries for every user are mixed together, and the server has to walk through all of them to pick out deploy's.
:::

3. What makes a query "covered", and why does it matter?

:::answer
Every field the query filters on and returns is in the index, so the server answers from the index alone and never reads the documents (`docsExamined: 0`). Index entries are small and sorted, and documents are bigger and scattered on disk, so skipping them saves most of the work.
:::

4. When is a bucket collection worth its cost?

:::answer
When a frequent question needs a summary over many events, such as counts or sets over days, that no index can make cheap because the work is reading the events themselves. The cost is an extra write for every event and a second copy of the facts to keep right, so it pays off for questions asked often over data that's written once.
:::

5. Why might adding an index make a query slower?

:::answer
If the index matches a large part of the collection (like an index on `result`, where "failure" is half of everything), using it means fetching each matching document separately through the index, which is slower than reading the collection in one sweep. Every index also slows down every write. Measure before and after.
:::
