---
title: "N8: Live updates"
group: "Part 4: NoSQL in applications"
summary: React to changes as they happen - MongoDB change streams, Redis streams with consumer groups for a job queue that can't lose work, retries, acknowledgements and idempotent handlers.
---
## What you'll build

Until now every hunt ran when you asked it to. A real detection should notice an attack **while it happens**, and tell someone, reliably. "Reliably" is the hard part: programs crash, networks drop, and a message sent while nobody is listening is gone. In this module you'll build a small pipeline that survives all of that:

1. SSH events are written to MongoDB, as before.
2. A **watcher** follows new events with a MongoDB **change stream**, counts failed logins per address in Redis, and queues an alert when an address crosses a threshold.
3. **Workers** take alerts from a Redis **stream** as a **consumer group**, deliver them, and acknowledge each one only after it's delivered.

The project is **alertd**. Here it is surviving a crash of the watcher and a crash of a worker without losing or repeating an alert:

```text
== the watcher crashes
crashed while handling failed login 40, before saving the position
== and is started again
resuming from the saved position
alert queued: 203.0.113.45 reached 20 failures in the 2026-03-12 02:10 window
alert queued: 198.51.100.66 reached 20 failures in the 2026-03-12 02:15 window
watched 136 failed logins (1 already counted before a restart), queued 2 alert(s)
== worker-1 crashes
worker-1: read 2 alert(s), then crashed before acknowledging
== worker-2, once they've waited (here: at once)
worker-2: took over 2 alert(s) another consumer never finished
ALERT 2026-03-12 02:10  203.0.113.45: 20 failed logins in 5 minutes
ALERT 2026-03-12 02:15  198.51.100.66: 20 failed logins in 5 minutes
```

## What you'll learn

- MongoDB **change streams**: watching inserts, updates and deletes, filtering them, and **resume tokens**
- Running MongoDB as a **replica set**, which change streams need
- Redis **streams**: `XADD`, `XRANGE`, consumer groups, `XREADGROUP`, `XACK`, the pending list
- Recovering work from a crashed consumer with **`XAUTOCLAIM`**, and **dead-lettering** work that always fails
- **At-least-once** delivery, and **idempotent** handlers that make repeats harmless
- Atomic multi-step updates in Redis with a **Lua script**
- **Pub/sub**: for live viewers, and why it's the wrong tool for a job queue

You need the setup from [N0](/tracks/nosql-foundations/n00-setup), Python 3.12+ with `pymongo` and `redis` ([N5](/tracks/nosql-foundations/n05-python-data-layer)), and the Redis basics from [N3](/tracks/nosql-foundations/n03-leaderboard-and-sessions).

## Step 1: a replica set

Change streams read MongoDB's **oplog**, the log of every change that a replica set's members copy from one another. A standalone server (like the `mongo` container from N0) has no oplog, so change streams need a **replica set**. One member is enough for development. Start a second container for it, on port 27018 so it doesn't clash with the first:

```text
$ docker run -d --name mongo-rs -p 127.0.0.1:27018:27018 -v mongo-rs-data:/data/db mongo:8 --replSet rs0 --port 27018
$ docker exec mongo-rs mongosh --quiet --port 27018 --eval 'rs.initiate({ _id: "rs0", members: [{ _id: 0, host: "localhost:27018" }] })'
{ ok: 1, ... }
```

- `--replSet rs0` starts `mongod` as a member of a replica set called `rs0`; `rs.initiate()` (once) creates the set.
- `--port 27018` makes the server listen on 27018 **inside** the container too, so the member's name, `localhost:27018`, works both inside the container and from your machine. Drivers connect to the names in the replica set's configuration, so that name has to be reachable from where your program runs.

```text
[ { name: 'localhost:27018', state: 'PRIMARY' } ]
```

Programs connect with `mongodb://localhost:27018/?replicaSet=rs0`. alertd uses that as its default.

## Step 2: change streams

A **change stream** is a cursor that never ends: instead of returning the documents that exist, it waits and returns each change as it happens. A short script shows what arrives:

```python
"""n8_changes.py: what a change stream delivers, and how resuming works."""
from datetime import datetime, timezone

from pymongo import MongoClient

db = MongoClient("mongodb://localhost:27018/?replicaSet=rs0").watch_demo
db.events.drop()
db.create_collection("events")

with db.events.watch(max_await_time_ms=500) as stream:
    db.events.insert_one({"_id": 1, "ip": "203.0.113.45", "result": "failure",
                          "ts": datetime(2026, 3, 12, 2, 14, tzinfo=timezone.utc)})
    db.events.update_one({"_id": 1}, {"$set": {"reviewed": True}})
    db.events.delete_one({"_id": 1})
    for _ in range(3):
        change = stream.try_next()
        print(change["operationType"], {k: change[k] for k in ("documentKey", "fullDocument", "updateDescription")
                                       if k in change})
    token = stream.resume_token
    print("resume token:", list(token), "of", len(token["_data"]), "characters")

# While nobody is watching, two more events arrive...
db.events.insert_many([{"_id": 2, "ip": "198.51.100.66"}, {"_id": 3, "ip": "198.51.100.67"}])

# ...and a watcher that resumes from the token gets exactly those, nothing missed or repeated.
with db.events.watch(resume_after=token, max_await_time_ms=500) as stream:
    while (change := stream.try_next()) is not None:
        print("after resuming:", change["operationType"], change["documentKey"])
db.client.drop_database("watch_demo")
```

```text
insert {'documentKey': {'_id': 1}, 'fullDocument': {'_id': 1, 'ip': '203.0.113.45', 'result': 'failure', 'ts': datetime.datetime(2026, 3, 12, 2, 14)}}
update {'documentKey': {'_id': 1}, 'updateDescription': {'updatedFields': {'reviewed': True}, 'removedFields': [], 'truncatedArrays': []}}
delete {'documentKey': {'_id': 1}}
resume token: ['_data'] of 166 characters
after resuming: insert {'_id': 2}
after resuming: insert {'_id': 3}
```

Each change says what happened (`operationType`), to which document (`documentKey`), and with what: the whole new document for an insert, just the changed fields for an update. You can pass `watch()` an aggregation **pipeline** to filter and reshape changes on the server; alertd only wants inserted failures:

```python
pipeline = [{"$match": {"operationType": "insert", "fullDocument.result": "failure"}}]
```

Every change has a **resume token** (its `_id`, also `stream.resume_token`): an opaque position in the oplog. Open a new stream with `resume_after=token` and it carries on from exactly that point, so a watcher that saves its token can stop and restart without missing or repeating a change, as the last two lines show. The oplog is a fixed size, though, so a token stays usable only while its position is still in the oplog: hours or days on a busy server, depending on its size. A watcher that's down longer than that has to start again from the current data.

> [!NOTE]
> `try_next()` returns the next change, or `None` if nothing arrived within `max_await_time_ms`. A real watcher loops for ever; alertd's `--until-idle` stops at the first `None`, which makes it easy to run step by step.

## Step 3: counting, safely

For each failed login, the watcher works out its 5-minute window and adds one to a counter in Redis, `alertd:count:<ip>:<window>`. When the counter reaches 20, it queues an alert. That's three small steps, and a crash between any two of them would be a bug:

- counted, but the alert never queued: a missed attack,
- the position saved before the work: on restart, a change is skipped,
- the work done but the position not saved: on restart, the change is **replayed** and counted twice.

The last one can't be avoided: a crash can always come between doing the work and recording that it's done. So the work is made **idempotent**: doing it twice has the same effect as once. The watcher remembers each event it has counted, and the remembering, the counting and the queueing happen in one **Lua script**, which Redis runs with nothing else in between:

```python
RECORD = """
if redis.call('SET', KEYS[1], 1, 'NX', 'EX', 86400) == false then
    return 0                                         -- seen before: a replay after a restart
end
local count = redis.call('INCR', KEYS[2])
redis.call('EXPIRE', KEYS[2], 3600)
if count == tonumber(ARGV[1]) then
    redis.call('XADD', KEYS[3], '*', 'ip', ARGV[2], 'window', ARGV[3], 'failures', count)
    return 2                                         -- this event raised an alert
end
return 1
"""
```

`SET ... NX` sets the key only if it doesn't exist, so it succeeds only the first time an event is seen. `count == threshold` is true for exactly one event per window, so each burst raises exactly one alert, however many failures follow. A script either runs completely or not at all, so no crash can split the steps. The watcher saves its resume token **after** the script:

```python
            r.set(config.TOKEN, json_util.dumps(change["_id"]))   # after the work, never before
```

Try it: `reset` empties everything and records "now" as the starting position, `feed` inserts a scripted stretch of events (scanners making a few guesses each, and two bursts), and `--stop-after 40` crashes the watcher on purpose at the worst moment, after the work and before saving the position:

```text
$ python3 -m alertd reset
events and alerts emptied; the watcher will start from this moment
$ python3 -m alertd feed
inserted 196 events (175 failed logins)
$ python3 -m alertd watch --stop-after 40
resuming from the saved position
crashed while handling failed login 40, before saving the position
$ python3 -m alertd watch --until-idle
resuming from the saved position
alert queued: 203.0.113.45 reached 20 failures in the 2026-03-12 02:10 window
alert queued: 198.51.100.66 reached 20 failures in the 2026-03-12 02:15 window
watched 136 failed logins (1 already counted before a restart), queued 2 alert(s)
```

The restart replayed the change it crashed on, recognised it, and counted everything once: 203.0.113.45's burst reached 20 exactly once, even though it made 30 guesses.

## Step 4: Redis streams

The watcher's `XADD` put each alert on a Redis **stream**: an append-only log of entries, each with an ID and a few fields. Unlike a list, reading a stream doesn't remove anything, and many readers can each keep their own place. The basics, with IDs written out so they're easy to follow (normally you pass `*` and Redis makes the ID from the time):

```text
> XADD jobs 1-1 ip 203.0.113.45 failures 20
"1-1"
> XADD jobs 1-2 ip 198.51.100.66 failures 20
"1-2"
> XADD jobs 1-3 ip 198.51.100.77 failures 20
"1-3"
> XLEN jobs
(integer) 3
> XRANGE jobs - +
1) 1) "1-1"
   2) 1) "ip"
      2) "203.0.113.45"
      3) "failures"
      4) "20"
2) 1) "1-2"
   2) 1) "ip"
      2) "198.51.100.66"
      3) "failures"
      4) "20"
3) 1) "1-3"
   2) 1) "ip"
      2) "198.51.100.77"
      3) "failures"
      4) "20"
```

A **consumer group** shares a stream's entries out among workers: each entry goes to one consumer in the group. A consumer reads new entries with `XREADGROUP ... >`; Redis then puts each entry on the group's **pending list** until the consumer acknowledges it with `XACK`:

```text
> XGROUP CREATE jobs notifiers 0
OK
> XREADGROUP GROUP notifiers worker-1 COUNT 2 STREAMS jobs >
1) 1) "jobs"
   2) 1) 1) "1-1"
         2) 1) "ip"
            2) "203.0.113.45"
            3) "failures"
            4) "20"
      2) 1) "1-2"
         2) 1) "ip"
            2) "198.51.100.66"
            3) "failures"
            4) "20"
> XACK jobs notifiers 1-1
(integer) 1
> XPENDING jobs notifiers
1) (integer) 1
2) "1-2"
3) "1-2"
4) 1) 1) "worker-1"
      2) "1"
```

worker-1 took two entries and acknowledged one. Entry `1-2` is still pending: worker-1 might be working on it, or it might have crashed. If it never comes back, another consumer can **claim** it, but only after it has been idle long enough that worker-1 is surely gone. `XAUTOCLAIM` does that in one step (here with an idle time of 0, so it takes over at once):

```text
> XAUTOCLAIM jobs notifiers worker-2 0 0-0 COUNT 10
1) "0-0"
2) 1) 1) "1-2"
      2) 1) "ip"
         2) "198.51.100.66"
         3) "failures"
         4) "20"
3) (empty array)
> XREADGROUP GROUP notifiers worker-2 COUNT 10 STREAMS jobs >
1) 1) "jobs"
   2) 1) 1) "1-3"
         2) 1) "ip"
            2) "198.51.100.77"
            3) "failures"
            4) "20"
> XPENDING jobs notifiers - + 10
1) 1) "1-2"
   2) "worker-2"
   3) (integer) 0
   4) (integer) 2
2) 1) "1-3"
   2) "worker-2"
   3) (integer) 0
   4) (integer) 1
```

worker-2 now holds `1-2` (claimed) and `1-3` (new), and the pending list counts how many times each has been handed out. That count is how a worker spots an entry that keeps failing.

> [!TIP]
> Streams grow until you trim them. `XADD alerts MAXLEN ~ 100000 * ...` keeps about the last 100,000 entries; `XTRIM` does the same on its own. Trim by age or length, but never below what consumers might still need to read.

## Step 5: delivering each alert

alertd's deliverer is a consumer in the group `notifiers`. Each round, it first takes over alerts that another consumer left unacknowledged for a minute (`XAUTOCLAIM`), then reads new ones (`XREADGROUP`), and handles each:

```python
def handle(r, alert_id, fields, notify, out):
    if deliveries(r, alert_id) > config.MAX_DELIVERIES:
        r.xadd(config.DEAD, {**fields, "alert_id": alert_id})
        r.xack(config.STREAM, config.GROUP, alert_id)
        out(f"dead-lettered {fields['ip']} {fields['window']} after {config.MAX_DELIVERIES} failed attempts")
        return
    marker = f"{config.PREFIX}:delivered:{alert_id}"
    if not r.exists(marker):
        notify(alert_id, fields)                    # if this raises, there's no ACK: it'll be retried
        r.set(marker, 1, ex=7 * 86400)
        r.publish(config.CHANNEL, json.dumps(fields))
    r.xack(config.STREAM, config.GROUP, alert_id)
```

The order is the whole design:

1. **Deliver**, then **mark** it delivered, then **acknowledge**. A crash before the ACK leaves the alert pending, so another worker claims it, sees the marker, and only acknowledges. Nothing is lost.
2. If delivery **fails** (the chat service is down, say), there's no ACK, so it's retried by the next claim.
3. An alert that has been handed out more than `MAX_DELIVERIES` times is **dead-lettered**: copied to `alertd:alerts:dead` for a person to look at, and acknowledged, so one bad alert can't be retried for ever while the others wait.

This is **at-least-once** delivery. There's one moment it can still repeat: a crash after `notify()` and before the marker is set. No code can close that gap from this side, because sending a message and recording that you sent it are two separate actions. The fix belongs to the receiver: every alert carries its ID, so a chat bot or ticket system that remembers IDs it has seen makes the whole chain **effectively once**.

Here a worker reads both alerts and crashes. Another worker, checking straight away, can't take them yet (they haven't been idle for a minute), and later takes them over and delivers each once:

```text
$ python3 -m alertd status
alerts in the stream: 2, waiting for a consumer: 2, taken but not acknowledged: 0, dead-lettered: 0
$ python3 -m alertd deliver --consumer worker-1 --crash-after-read
worker-1: read 2 alert(s), then crashed before acknowledging
$ python3 -m alertd status
alerts in the stream: 2, waiting for a consumer: 0, taken but not acknowledged: 2, dead-lettered: 0
$ python3 -m alertd deliver --consumer worker-2
worker-2: delivered or skipped 0 alert(s)
$ python3 -m alertd deliver --consumer worker-2 --claim-idle-ms 0
worker-2: took over 2 alert(s) another consumer never finished
ALERT 2026-03-12 02:10  203.0.113.45: 20 failed logins in 5 minutes
ALERT 2026-03-12 02:15  198.51.100.66: 20 failed logins in 5 minutes
worker-2: delivered or skipped 2 alert(s)
$ python3 -m alertd deliver --consumer worker-3 --claim-idle-ms 0
worker-3: delivered or skipped 0 alert(s)
$ python3 -m alertd status
alerts in the stream: 2, waiting for a consumer: 0, taken but not acknowledged: 0, dead-lettered: 0
```

The tests cover the cases a demo can't easily show: an alert delivered and marked but not acknowledged (not sent again), and an alert whose delivery always fails (dead-lettered after three attempts, while the other alert gets through).

## Step 6: pub/sub, and why the queue isn't pub/sub

Redis also has **pub/sub**: `PUBLISH channel message` sends a message to every client **subscribed** to the channel right now. It's perfect for "show this on every open dashboard", and alertd publishes each delivered alert to `alertd:live` for exactly that. But a message published when nobody is subscribed goes nowhere:

```text
> PUBLISH alertd:live "an alert nobody will ever see"
(integer) 0
```

`(integer) 0` is the number of clients that received it. There's no history, no acknowledgement and no retry: a subscriber that's restarting, or a network blip, means lost messages. That's fine for a live view, which will show the next one, and wrong for work that must be done. For jobs, use a stream with a consumer group.

## Practice

**1.** Make the watcher also alert when a single address fails against **five or more different usernames** in one window (a small spray), once per window.

:::hint
Keep a set per address and window, `SADD` the username, and alert when `SCARD` first reaches 5, inside the same script, so it stays atomic and idempotent.
:::

:::solution
Add a key and an argument, and these lines right after the `EXPIRE` on the count, before the threshold check, so one event can raise both alerts:

```lua
redis.call('SADD', KEYS[4], ARGV[4])
redis.call('EXPIRE', KEYS[4], 3600)
if redis.call('SCARD', KEYS[4]) == 5 and redis.call('SET', KEYS[4] .. ':alerted', 1, 'NX', 'EX', 3600) then
    redis.call('XADD', KEYS[3], '*', 'ip', ARGV[2], 'window', ARGV[3], 'kind', 'usernames', 'failures', count)
end
```

with `KEYS[4]` = `alertd:users:<ip>:<window>` and `ARGV[4]` the username. `SADD` of a name that's already in the set changes nothing, so a replay can't push the size past 5 twice; the `:alerted` key makes doubly sure there's one alert. The scripted feed has no such address: the scanners each try one username, the bursts one each.
:::

**2.** A worker's notifier fails for one alert every time. Without dead-lettering, what would happen to the queue?

:::answer
The alert would stay pending for ever. Every minute a worker would claim it, fail, and leave it, and if workers take claimed alerts first (as alertd does), one poisoned alert could keep a worker busy retrying while new alerts wait behind it. A delivery limit plus a dead-letter stream moves it aside, keeps the others flowing, and leaves it somewhere a person will look. (Watch the dead-letter stream's length: alertd's `status` shows it.)
:::

**3.** The watcher is down for a week. When it starts again, its saved resume token fails with "resume point may no longer be in the oplog". What are the options?

:::answer
The changes in between are gone from the oplog, so the stream can't replay them. Start a new stream from now (as `reset` does), and catch up on the missed week with a normal query: N4's and N7's hunts over the events collection, by time, find the same bursts. Then make sure it doesn't happen again: alert when the watcher stops, and size the oplog to cover the longest outage you'd accept (`replSetResizeOplog`, or `oplogMinRetentionHours`).
:::

## Project solution

> [!PROJECT]
> Build **alertd**: a watcher that follows failed logins with a change stream, saves its resume token after each change, and counts per address and window in an atomic, idempotent Lua script; a deliverer in a consumer group that claims abandoned alerts, delivers, marks and acknowledges, and dead-letters alerts that keep failing; pub/sub for live viewers; tests for every crash; and a scripted session.

:::solution Project solution
```text
alertd/
├── alertd/
│   ├── __init__.py
│   ├── __main__.py
│   ├── config.py
│   ├── deliver.py
│   ├── feed.py
│   └── watch.py
├── tests/
│   ├── __init__.py          (empty)
│   └── test_alertd.py
├── check.sh
├── expected.txt
└── session.sh
```

`alertd/config.py`:

```python
"""Names, limits and connections, in one place. Servers come from the environment."""
import os

import redis
from pymongo import MongoClient

GROUP = "notifiers"                   # the consumer group that delivers alerts


def configure(db=None, prefix=None):
    """Set the database and the Redis key names (the tests use their own)."""
    global DB, PREFIX, STREAM, DEAD, CHANNEL, TOKEN
    DB = db or os.environ.get("ALERTD_DB", "hunt_live")
    PREFIX = prefix or os.environ.get("ALERTD_PREFIX", "alertd")   # every Redis key starts with this
    STREAM = f"{PREFIX}:alerts"           # the job queue: one entry per alert
    DEAD = f"{PREFIX}:alerts:dead"        # alerts that failed MAX_DELIVERIES times
    CHANNEL = f"{PREFIX}:live"            # pub/sub, for anyone watching right now
    TOKEN = f"{PREFIX}:resume-token"      # where the watcher got to in the change stream


configure()

THRESHOLD = 20                        # failures from one address in one window raise an alert
WINDOW_MINUTES = 5
MAX_DELIVERIES = 3                    # after this many failed attempts, an alert is dead-lettered
CLAIM_IDLE_MS = 60_000                # an alert unacknowledged this long is taken over


def connect():
    """(MongoDB database, Redis client). Change streams need a replica set."""
    client = MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27018/?replicaSet=rs0"),
                         tz_aware=True, serverSelectionTimeoutMS=3000)
    r = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
    return client[DB], r
```

`alertd/watch.py`:

```python
"""The watcher: follow new events in MongoDB with a change stream, count failed logins per
address per 5-minute window in Redis, and queue an alert the moment a count reaches the threshold.

Safe to stop at any moment and start again: it resumes from the last change it saved, and
counting is idempotent, so a change seen twice is counted once.
"""
from bson import json_util

from . import config

# One atomic step in Redis: remember this event, count it, and queue an alert if this event is
# the one that reached the threshold. A script runs with nothing else in between, so a crash
# can't leave an event counted but its alert never queued.
RECORD = """
if redis.call('SET', KEYS[1], 1, 'NX', 'EX', 86400) == false then
    return 0                                         -- seen before: a replay after a restart
end
local count = redis.call('INCR', KEYS[2])
redis.call('EXPIRE', KEYS[2], 3600)
if count == tonumber(ARGV[1]) then
    redis.call('XADD', KEYS[3], '*', 'ip', ARGV[2], 'window', ARGV[3], 'failures', count)
    return 2                                         -- this event raised an alert
end
return 1
"""


def window_of(ts):
    return ts.replace(minute=ts.minute - ts.minute % config.WINDOW_MINUTES, second=0, microsecond=0)


def watch(db, r, stop_after=None, until_idle=False, out=print):
    """Process failed-login inserts. until_idle: stop once there's nothing new, instead of
    waiting for ever. stop_after: crash on purpose while handling that change, after its work
    but before saving the position, the worst moment, so the restart has to replay it."""
    record = r.register_script(RECORD)
    saved = r.get(config.TOKEN)
    resume = json_util.loads(saved) if saved else None
    pipeline = [{"$match": {"operationType": "insert", "fullDocument.result": "failure"}}]
    seen = alerts = replayed = 0
    with db.events.watch(pipeline, resume_after=resume, max_await_time_ms=500) as stream:
        if resume is not None:
            out("resuming from the saved position")
        while True:
            change = stream.try_next()
            if change is None:
                if until_idle:
                    break
                continue
            event = change["fullDocument"]
            window = window_of(event["ts"]).strftime("%Y-%m-%d %H:%M")
            result = record(keys=[f"{config.PREFIX}:seen:{event['_id']}",
                                  f"{config.PREFIX}:count:{event['ip']}:{window}", config.STREAM],
                            args=[config.THRESHOLD, event["ip"], window])
            if result == 2:
                out(f"alert queued: {event['ip']} reached {config.THRESHOLD} failures in the {window} window")
                alerts += 1
            replayed += result == 0
            seen += 1
            if seen == stop_after:
                out(f"crashed while handling failed login {seen}, before saving the position")
                return seen, alerts, replayed
            r.set(config.TOKEN, json_util.dumps(change["_id"]))   # after the work, never before
    out(f"watched {seen} failed logins ({replayed} already counted before a restart), queued {alerts} alert(s)")
    return seen, alerts, replayed
```

`alertd/deliver.py`:

```python
"""The deliverer: take alerts from the Redis stream as one consumer in a consumer group, deliver
each one, and acknowledge it only once it has been delivered.

Delivery is at least once: an alert whose consumer dies before acknowledging is taken over by
another consumer (XAUTOCLAIM). A "delivered" marker per alert skips repeats, so the only way to
see an alert twice is a crash in the instant between delivering it and marking it delivered.
"""
import json

import redis

from . import config


def ensure_group(r):
    try:
        # id "0": the group starts from the first entry; MKSTREAM creates the stream if needed
        r.xgroup_create(config.STREAM, config.GROUP, id="0", mkstream=True)
    except redis.ResponseError as err:
        if "BUSYGROUP" not in str(err):            # the group already exists: fine
            raise


def print_alert(alert_id, fields):
    print(f"ALERT {fields['window']}  {fields['ip']}: {fields['failures']} failed logins in 5 minutes")


def deliveries(r, alert_id):
    """How many times this alert has been handed to a consumer (from the pending list)."""
    info = r.xpending_range(config.STREAM, config.GROUP, min=alert_id, max=alert_id, count=1)
    return info[0]["times_delivered"] if info else 0


def handle(r, alert_id, fields, notify, out):
    if deliveries(r, alert_id) > config.MAX_DELIVERIES:
        r.xadd(config.DEAD, {**fields, "alert_id": alert_id})
        r.xack(config.STREAM, config.GROUP, alert_id)
        out(f"dead-lettered {fields['ip']} {fields['window']} after {config.MAX_DELIVERIES} failed attempts")
        return
    marker = f"{config.PREFIX}:delivered:{alert_id}"
    if not r.exists(marker):
        notify(alert_id, fields)                    # if this raises, there's no ACK: it'll be retried
        r.set(marker, 1, ex=7 * 86400)
        r.publish(config.CHANNEL, json.dumps(fields))
    r.xack(config.STREAM, config.GROUP, alert_id)


def deliver(r, consumer, notify=print_alert, once=True, claim_idle_ms=config.CLAIM_IDLE_MS,
            crash_after_read=False, out=print):
    """Deliver what's waiting. once: stop when nothing is left instead of waiting for more.
    crash_after_read: read a batch and stop without acknowledging, as a crashed worker would."""
    ensure_group(r)
    handled = 0
    while True:
        # first, alerts another consumer took but never acknowledged for claim_idle_ms
        _, claimed, _ = r.xautoclaim(config.STREAM, config.GROUP, consumer,
                                     min_idle_time=claim_idle_ms, start_id="0-0", count=10)
        if claimed:
            out(f"{consumer}: took over {len(claimed)} alert(s) another consumer never finished")
        batch = claimed
        if not batch:
            reply = r.xreadgroup(config.GROUP, consumer, {config.STREAM: ">"}, count=10,
                                 block=None if once else 5000)
            batch = reply[0][1] if reply else []
        if crash_after_read:
            out(f"{consumer}: read {len(batch)} alert(s), then crashed before acknowledging")
            return handled
        for alert_id, fields in batch:
            try:
                handle(r, alert_id, fields, notify, out)
                handled += 1
            except Exception as err:                # one bad alert mustn't stop the others
                out(f"{consumer}: delivering {fields.get('ip')} failed ({err}); it will be retried")
        if not batch and once:
            return handled
```

`alertd/feed.py`:

```python
"""Insert a scripted stretch of SSH events, as servers would: background noise from many
addresses (a few failures each), and two bursts that should raise alerts."""
from datetime import datetime, timedelta, timezone

START = datetime(2026, 3, 12, 2, 10, tzinfo=timezone.utc)


def events():
    rows = []
    for n in range(40):                                   # 40 scanners, 3 guesses each
        for k in range(3):
            rows.append((START + timedelta(seconds=n * 7 + k * 60), f"198.51.100.{100 + n}", "root", "failure"))
    for n in range(30):                                   # a burst: 30 guesses in a minute
        rows.append((START + timedelta(minutes=2, seconds=n * 2), "203.0.113.45", "admin", "failure"))
    for n in range(25):                                   # another, in the next window
        rows.append((START + timedelta(minutes=6, seconds=n * 3), "198.51.100.66", "deploy", "failure"))
    rows.append((START + timedelta(minutes=8), "198.51.100.66", "deploy", "success"))
    for n in range(20):                                   # staff, working normally
        rows.append((START + timedelta(seconds=n * 30), f"192.0.2.{10 + n}", f"user{n:03d}", "success"))
    return sorted(rows)


def feed(db):
    docs = [{"ts": ts, "host": "bastion-01", "ip": ip, "user": user, "result": result,
             "method": "password" if result == "failure" or ip.startswith("198") else "publickey"}
            for ts, ip, user, result in events()]
    db.events.insert_many(docs)
    failures = sum(d["result"] == "failure" for d in docs)
    return len(docs), failures
```

`alertd/__main__.py`:

```python
"""alertd: watch SSH events for bursts of failed logins, and deliver the alerts.

    python3 -m alertd reset                     empty the events and alerts, and start watching from now
    python3 -m alertd feed                      insert a scripted stretch of events
    python3 -m alertd watch [--until-idle] [--stop-after N]
    python3 -m alertd deliver [--consumer NAME] [--wait] [--crash-after-read] [--claim-idle-ms MS]
    python3 -m alertd status                    queue length, pending and dead-lettered alerts
    python3 -m alertd tail [--seconds N]        print alerts as they're delivered (pub/sub)

MONGODB_URI (a replica set) and REDIS_URL choose the servers.
"""
import argparse
import sys
import time

from bson import json_util

from . import config
from .deliver import deliver, ensure_group
from .feed import feed
from .watch import watch


def main(argv=None):
    parser = argparse.ArgumentParser(prog="alertd")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("reset")
    sub.add_parser("feed")
    p = sub.add_parser("watch")
    p.add_argument("--until-idle", action="store_true", help="stop when there's nothing new")
    p.add_argument("--stop-after", type=int, help="stop after N changes, as if it crashed")
    p = sub.add_parser("deliver")
    p.add_argument("--consumer", default="worker-1")
    p.add_argument("--wait", action="store_true", help="keep waiting for new alerts")
    p.add_argument("--crash-after-read", action="store_true")
    p.add_argument("--claim-idle-ms", type=int, default=config.CLAIM_IDLE_MS)
    sub.add_parser("status")
    sub.add_parser("tail").add_argument("--seconds", type=float, default=5)
    args = parser.parse_args(argv)

    db, r = config.connect()
    if args.command == "reset":
        db.events.drop()
        db.create_collection("events")
        r.delete(*r.keys(f"{config.PREFIX}:*") or ["-"])
        with db.events.watch() as stream:             # a stream opened now: its position is "now"
            r.set(config.TOKEN, json_util.dumps(stream.resume_token))
        ensure_group(r)
        print("events and alerts emptied; the watcher will start from this moment")
    elif args.command == "feed":
        total, failures = feed(db)
        print(f"inserted {total} events ({failures} failed logins)")
    elif args.command == "watch":
        watch(db, r, stop_after=args.stop_after, until_idle=args.until_idle)
    elif args.command == "deliver":
        n = deliver(r, args.consumer, once=not args.wait, claim_idle_ms=args.claim_idle_ms,
                    crash_after_read=args.crash_after_read)
        if not args.crash_after_read:
            print(f"{args.consumer}: delivered or skipped {n} alert(s)")
    elif args.command == "status":
        groups = {g["name"]: g for g in r.xinfo_groups(config.STREAM)}
        g = groups.get(config.GROUP, {})
        print(f"alerts in the stream: {r.xlen(config.STREAM)}, waiting for a consumer: {g.get('lag', 0)}, "
              f"taken but not acknowledged: {g.get('pending', 0)}, dead-lettered: {r.xlen(config.DEAD)}")
    elif args.command == "tail":
        pubsub = r.pubsub(ignore_subscribe_messages=True)
        pubsub.subscribe(config.CHANNEL)
        end = time.monotonic() + args.seconds
        while time.monotonic() < end:
            message = pubsub.get_message(timeout=0.2)
            if message:
                print("live:", message["data"])
        pubsub.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

`alertd/__init__.py`:

```python
"""alertd: raise an alert when one address fails too many SSH logins, and deliver each alert once."""
```

`tests/test_alertd.py`:

```python
"""Tests for alertd against a real replica set and Redis, each with its own database and keys."""
import unittest
import uuid

from bson import json_util

from alertd import config
from alertd.deliver import deliver, ensure_group
from alertd.feed import feed
from alertd.watch import watch


def quiet(*args):
    pass


class AlertdTest(unittest.TestCase):
    def setUp(self):
        name = "alertd_test_" + uuid.uuid4().hex[:8]
        config.configure(db=name, prefix=name)
        self.db, self.r = config.connect()
        self.db.create_collection("events")
        with self.db.events.watch() as stream:
            self.r.set(config.TOKEN, json_util.dumps(stream.resume_token))
        ensure_group(self.r)
        self.sent = []

    def tearDown(self):
        self.db.client.drop_database(self.db.name)
        keys = self.r.keys(f"{config.PREFIX}:*")
        if keys:
            self.r.delete(*keys)
        self.db.client.close()
        self.r.close()
        config.configure()

    def notify(self, alert_id, fields):
        self.sent.append(fields["ip"])

    def alerts(self):
        return [fields["ip"] for _, fields in self.r.xrange(config.STREAM)]

    def test_one_alert_per_burst_and_none_for_scanners(self):
        self.assertEqual(feed(self.db), (196, 175))
        self.assertEqual(watch(self.db, self.r, until_idle=True, out=quiet), (175, 2, 0))
        self.assertEqual(self.alerts(), ["203.0.113.45", "198.51.100.66"])

    def test_a_crash_before_saving_the_position_is_replayed_without_double_counting(self):
        feed(self.db)
        for stop in (10, 60, 61):                 # crash three times, at different moments
            watch(self.db, self.r, stop_after=stop, out=quiet)
        seen, alerts, replayed = watch(self.db, self.r, until_idle=True, out=quiet)
        self.assertEqual(self.alerts(), ["203.0.113.45", "198.51.100.66"])
        self.assertEqual(replayed, 1)            # the change the last crash was handling
        self.assertEqual(self.r.get(f"{config.PREFIX}:count:203.0.113.45:2026-03-12 02:10"), "30")

    def test_a_crashed_consumers_alerts_are_taken_over_and_sent_once(self):
        feed(self.db)
        watch(self.db, self.r, until_idle=True, out=quiet)
        deliver(self.r, "a", notify=self.notify, crash_after_read=True, out=quiet)
        self.assertEqual(deliver(self.r, "b", notify=self.notify, out=quiet), 0)   # not idle long enough
        deliver(self.r, "b", notify=self.notify, claim_idle_ms=0, out=quiet)
        deliver(self.r, "c", notify=self.notify, claim_idle_ms=0, out=quiet)
        self.assertEqual(self.sent, ["203.0.113.45", "198.51.100.66"])
        self.assertEqual(self.r.xpending(config.STREAM, config.GROUP)["pending"], 0)

    def test_delivered_but_not_acknowledged_is_not_sent_again(self):
        feed(self.db)
        watch(self.db, self.r, until_idle=True, out=quiet)
        (_, [(alert_id, fields), _]), = self.r.xreadgroup(config.GROUP, "a", {config.STREAM: ">"})
        self.notify(alert_id, fields)                                      # sent...
        self.r.set(f"{config.PREFIX}:delivered:{alert_id}", 1)              # ...marked, then a crash
        deliver(self.r, "b", notify=self.notify, claim_idle_ms=0, out=quiet)
        self.assertEqual(self.sent, ["203.0.113.45", "198.51.100.66"])

    def test_an_alert_that_always_fails_is_dead_lettered(self):
        feed(self.db)
        watch(self.db, self.r, until_idle=True, out=quiet)

        def flaky(alert_id, fields):
            if fields["ip"] == "203.0.113.45":
                raise ConnectionError("the chat service is down")
            self.notify(alert_id, fields)

        for attempt in range(config.MAX_DELIVERIES + 2):
            deliver(self.r, f"w{attempt}", notify=flaky, claim_idle_ms=0, out=quiet)
        self.assertEqual(self.sent, ["198.51.100.66"])
        dead = self.r.xrange(config.DEAD)
        self.assertEqual([f["ip"] for _, f in dead], ["203.0.113.45"])
        self.assertEqual(self.r.xpending(config.STREAM, config.GROUP)["pending"], 0)


if __name__ == "__main__":
    unittest.main()
```

`session.sh`:

```bash
#!/bin/sh
# session.sh - a scripted run: events arrive, the watcher crashes and resumes, a worker crashes
# and another takes over, and a live viewer watches. Uses the database hunt_session and Redis
# keys starting with session:. Set PYTHON to an interpreter with pymongo and redis.
set -u
cd "$(dirname "$0")"
export ALERTD_DB=hunt_session ALERTD_PREFIX=session
py=${PYTHON:-python3}
ad() { "$py" -m alertd "$@" 2>&1; }
echo "== reset";                          ad reset
echo "== events arrive";                  ad feed
echo "== the watcher crashes";            ad watch --stop-after 40
echo "== and is started again";           ad watch --until-idle
echo "== nothing new";                    ad watch --until-idle
echo "== status";                         ad status
echo "== worker-1 crashes";               ad deliver --consumer worker-1 --crash-after-read
echo "== status";                         ad status
echo "== worker-2, a moment later";       ad deliver --consumer worker-2
echo "== worker-2, once they've waited (here: at once)"
ad tail --seconds 3 > live.txt &
sleep 1
ad deliver --consumer worker-2 --claim-idle-ms 0
wait
echo "== what a live viewer saw";         cat live.txt; rm -f live.txt
echo "== status";                         ad status
"$py" -c "
from alertd import config
db, r = config.connect()
db.client.drop_database(db.name)
r.delete(*r.keys(config.PREFIX + ':*'))"
```

`expected.txt`:

```text
== reset
events and alerts emptied; the watcher will start from this moment
== events arrive
inserted 196 events (175 failed logins)
== the watcher crashes
resuming from the saved position
crashed while handling failed login 40, before saving the position
== and is started again
resuming from the saved position
alert queued: 203.0.113.45 reached 20 failures in the 2026-03-12 02:10 window
alert queued: 198.51.100.66 reached 20 failures in the 2026-03-12 02:15 window
watched 136 failed logins (1 already counted before a restart), queued 2 alert(s)
== nothing new
resuming from the saved position
watched 0 failed logins (0 already counted before a restart), queued 0 alert(s)
== status
alerts in the stream: 2, waiting for a consumer: 2, taken but not acknowledged: 0, dead-lettered: 0
== worker-1 crashes
worker-1: read 2 alert(s), then crashed before acknowledging
== status
alerts in the stream: 2, waiting for a consumer: 0, taken but not acknowledged: 2, dead-lettered: 0
== worker-2, a moment later
worker-2: delivered or skipped 0 alert(s)
== worker-2, once they've waited (here: at once)
worker-2: took over 2 alert(s) another consumer never finished
ALERT 2026-03-12 02:10  203.0.113.45: 20 failed logins in 5 minutes
ALERT 2026-03-12 02:15  198.51.100.66: 20 failed logins in 5 minutes
worker-2: delivered or skipped 2 alert(s)
== what a live viewer saw
live: {"ip": "203.0.113.45", "window": "2026-03-12 02:10", "failures": "20"}
live: {"ip": "198.51.100.66", "window": "2026-03-12 02:15", "failures": "20"}
== status
alerts in the stream: 2, waiting for a consumer: 0, taken but not acknowledged: 0, dead-lettered: 0
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - run the tests and the scripted session against a real replica set and Redis.
#   PYTHON=.venv/bin/python sh check.sh       (MONGODB_URI and REDIS_URL if not the defaults)
set -eu
cd "$(dirname "$0")"
py=${PYTHON:-python3}
if ! out=$("$py" -m unittest -q 2>&1); then
    echo "$out" >&2
    exit 1
fi
echo "tests: $(echo "$out" | grep '^Ran'), all passed"
PYTHON=$py sh session.sh > actual.txt
if diff -u expected.txt actual.txt; then
    echo "session: output matches"
    rm actual.txt
else
    echo "session: output differs (see above)" >&2
    exit 1
fi
```

```text
$ PYTHON=.venv/bin/python sh check.sh
tests: Ran 5 tests in 3.107s, all passed
session: output matches
```
:::

> [!CHALLENGE]
> Run the pieces for real: `python3 -m alertd watch` in one terminal, `python3 -m alertd deliver --wait` in two more, and `python3 -m alertd tail --seconds 600` in a fourth. Then make N7's `gen.py` write events slowly into `hunt_live` on the replica set, and kill and restart each process at random while it runs. Count the alerts at the end: each burst should appear exactly once.

## Quick reference

| Task | Command |
|---|---|
| a one-member replica set | `mongod --replSet rs0`, then `rs.initiate()` once |
| watch a collection | `with coll.watch(pipeline) as stream: stream.try_next()` |
| only some changes | `pipeline=[{"$match": {"operationType": "insert", "fullDocument.x": ...}}]` |
| resume | save `change["_id"]`; `coll.watch(resume_after=token)` |
| add to a stream | `XADD stream * field value ...` |
| read a range | `XRANGE stream - +` |
| create a group | `XGROUP CREATE stream group 0 MKSTREAM` |
| read as a consumer | `XREADGROUP GROUP group consumer COUNT n STREAMS stream >` |
| done with an entry | `XACK stream group id` |
| who has what | `XPENDING stream group`, or `XPENDING stream group - + 10` for details |
| take over stuck entries | `XAUTOCLAIM stream group consumer min-idle-ms 0-0` |
| several steps atomically | a Lua script: `EVAL` (redis-py: `register_script`) |
| broadcast to whoever is listening | `PUBLISH channel message`, `SUBSCRIBE channel` |

## Self-check

1. Why do change streams need a replica set?

:::answer
They're built on the oplog, the log of changes that replica set members copy from the primary. A standalone server doesn't keep one, so there's nothing for a change stream to read.
:::

2. The watcher saves its resume token **after** processing each change. What would go wrong if it saved it before?

:::answer
A crash between saving and processing would skip that change for good: on restart, the stream resumes after it. Saving afterwards means a crash can only cause a replay, which the idempotent script makes harmless.
:::

3. What does `XACK` do, and what happens to an entry a consumer reads but never acknowledges?

:::answer
`XACK` removes an entry from the group's pending list: "this one is done". An entry that's read but never acknowledged stays pending under that consumer. Nobody else gets it from `XREADGROUP ... >`, but after it has been idle long enough, another consumer can take it over with `XCLAIM` or `XAUTOCLAIM`.
:::

4. Why can't alertd promise "exactly once" delivery on its own?

:::answer
Delivering a message and recording that it was delivered are two separate actions, and a crash can always fall between them. Then a retry delivers it again. alertd narrows the gap with its delivered marker, and includes the alert's ID so that the receiver can ignore a repeat. Together, that makes delivery effectively once.
:::

5. When is pub/sub the right tool, and when is a stream?

:::answer
Pub/sub for live, disposable updates to whoever is connected now, like a dashboard, where a missed message doesn't matter. A stream with a consumer group for work that must be done: entries are stored, each is handed to one worker, acknowledged when done, and retried or dead-lettered when not.
:::
