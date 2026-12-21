---
title: "Redis basics: keys, strings and expiry"
group: Redis
summary: What Redis is for, naming keys, strings and numbers, SET options (EX, NX, XX), atomic counters, expiry and TTL, finding keys safely with SCAN, and how Redis saves to disk.
---
Redis keeps all its data **in memory**, so reads and writes take microseconds. Each value lives under a **key**, and each value has a type: a string, a hash, a list, a set, a sorted set, a stream. Every single command is **atomic**: Redis runs commands one at a time, so two clients can never interleave halfway through one.

That makes it the standard tool for data that must be fast and can be rebuilt if lost: caches, sessions, counters, rate limits, leaderboards, queues. It's usually not the main copy of important data; that stays in a database such as PostgreSQL or MongoDB.

## Strings

```text
> SET greeting "hello, world"
OK
> GET greeting
"hello, world"
> GET nothing-here
(nil)
> EXISTS greeting nothing-here
(integer) 1
> DEL greeting
(integer) 1
```

`(nil)` means the key doesn't exist. `EXISTS` counts how many of the keys you gave exist. Despite the name, a string can hold any bytes up to 512 MB: text, JSON, a serialised object, a small image.

## Naming keys

Redis has one flat space of keys per database, so names carry the structure. The convention is `type:id:field`, separated by colons:

```text
user:42            the user with id 42
user:42:sessions   that user's session ids
session:9f2c1e     one session
cache:product:7    a cached product page
ratelimit:203.0.113.5:2026-12-01T10:05
```

Keep names readable and predictable; tools such as Redis Insight show colon-separated keys as a tree.

## Numbers and atomic counters

Strings that hold whole numbers can be changed with `INCR`, `INCRBY`, `DECR` and `INCRBYFLOAT`. The key is created at 0 if it doesn't exist:

```text
> INCR page:home:views
(integer) 1
> INCR page:home:views
(integer) 2
> INCRBY page:home:views 10
(integer) 12
> DECR page:home:views
(integer) 11
> GET page:home:views
"11"
```

Because `INCR` is one atomic command, a thousand clients incrementing at once never lose a count. Reading the value, adding one in your program and writing it back would.

```text
> SET name "Ada"
OK
> INCR name
(error) ERR value is not an integer or out of range
```

## SET options

| Option | Means |
|---|---|
| `EX seconds`, `PX milliseconds` | expire after this long |
| `EXAT unix-time` | expire at this time |
| `NX` | only set if the key **doesn't** exist |
| `XX` | only set if the key **does** exist |
| `GET` | return the old value |
| `KEEPTTL` | keep the existing expiry |

`NX` is a lock or "first one wins": only one client gets `OK`.

```text
> SET lock:report "worker-1" NX EX 30
OK
> SET lock:report "worker-2" NX EX 30
(nil)
> GET lock:report
"worker-1"
```

The second client got `(nil)`: the lock was taken. The `EX 30` means a crashed worker can't hold the lock forever.

## Expiry and TTL

Any key can expire. `TTL` shows the seconds left, `-1` for a key with no expiry and `-2` for a key that doesn't exist:

```text
> SET session:9f2c1e "user:42" EX 1800
OK
> TTL session:9f2c1e
(integer) 1800
> SET config:theme "dark"
OK
> TTL config:theme
(integer) -1
> TTL no-such-key
(integer) -2
> EXPIRE config:theme 60
(integer) 1
> TTL config:theme
(integer) 60
> PERSIST config:theme
(integer) 1
> TTL config:theme
(integer) -1
```

> [!PITFALL]
> A plain `SET` removes an existing expiry. `SET session:9f2c1e "user:42"` without `EX` (or `KEEPTTL`) turns a session that would have expired into one that lives forever.

```text
> SET session:9f2c1e "user:42" EX 1800
OK
> SET session:9f2c1e "user:42:admin"
OK
> TTL session:9f2c1e
(integer) -1
```

## Several keys at once

`MSET` and `MGET` set and get several keys in one round trip:

```text
> MSET stock:1 12 stock:2 40 stock:3 0
OK
> MGET stock:1 stock:2 stock:3 stock:99
1) "12"
2) "40"
3) "0"
4) (nil)
```

## Finding keys: SCAN, never KEYS

`KEYS pattern` lists every matching key, but it blocks the whole server while it walks millions of keys. On a production server use `SCAN`, which returns a batch of keys and a cursor to continue from (`0` means finished):

```text
> SCAN 0 MATCH stock:* COUNT 100
1) "0"
2) 1) "stock:1"
   2) "stock:3"
   3) "stock:2"
> TYPE stock:1
string
```

In a terminal, `redis-cli --scan --pattern 'stock:*'` runs the whole loop for you.

## Databases, memory and persistence

- A server has numbered databases (`SELECT 0` to `SELECT 15`). Most setups use only 0 and separate data by key prefix instead; Redis Cluster supports only database 0.
- `maxmemory` limits memory; `maxmemory-policy` decides what happens when it's full: `noeviction` refuses writes, `allkeys-lru` removes the least recently used keys (right for a pure cache).
- Redis can save to disk with **RDB** snapshots (every so often) and the **AOF** append-only file (every write, synced every second by default). With neither, a restart loses everything.
- `INFO memory`, `DBSIZE` and `MEMORY USAGE key` show how much space data takes.

```text
> DBSIZE
(integer) 8
> FLUSHDB
OK
> DBSIZE
(integer) 0
```

`FLUSHDB` deletes every key in the current database, and `FLUSHALL` every key in every database, instantly and without asking. On a shared server, [rename or disable them](/nosql-reference/securing-mongodb-and-redis).

## Quick reference

| You want | Command |
|---|---|
| store / read | `SET k v`, `GET k` |
| store with expiry | `SET k v EX 60` |
| only if new | `SET k v NX` |
| count | `INCR k`, `INCRBY k n` |
| expiry left | `TTL k` |
| delete | `DEL k` (or `UNLINK k` to free memory in the background) |
| find keys | `SCAN 0 MATCH p:* COUNT 100` |
