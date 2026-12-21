---
title: Redis data types
group: Redis
summary: Hashes for objects, lists for queues and recent items, sets for membership and tags, sorted sets for leaderboards and time windows, plus bitmaps, HyperLogLog and JSON, with when to use each.
---
A Redis key holds one value of one type. Picking the right type is most of Redis design: each has commands that do a common job in one atomic step.

| Type | Holds | Typical use |
|---|---|---|
| string | text, a number or bytes | cache entries, counters, flags |
| hash | field-value pairs | an object: a user, a session, a cart |
| list | strings in order | queues, the latest N items |
| set | unique strings | tags, "who has seen this", membership |
| sorted set | unique strings, each with a score | leaderboards, priority queues, time windows |
| stream | an append-only log | event streams, durable queues: see [streams and pub/sub](/nosql-reference/streams-and-pubsub) |

## Hashes: objects

A hash stores the fields of one object under one key. You can read or change single fields without touching the rest:

```text
> HSET user:42 name "Ada Lovelace" city London plan pro logins 0
(integer) 4
> HGET user:42 city
"London"
> HMGET user:42 name plan missing
1) "Ada Lovelace"
2) "pro"
3) (nil)
> HINCRBY user:42 logins 1
(integer) 1
> HSET user:42 city Cambridge
(integer) 0
> HGETALL user:42
1) "name"
2) "Ada Lovelace"
3) "city"
4) "Cambridge"
5) "plan"
6) "pro"
7) "logins"
8) "1"
> HDEL user:42 plan
(integer) 1
> HEXISTS user:42 plan
(integer) 0
```

Compared with storing the whole user as one JSON string, a hash lets two clients change different fields at the same time without overwriting each other. Since Redis 7.4, single hash fields can also expire (`HEXPIRE`).

## Lists: queues and "latest N"

A list is ordered. Push onto either end, pop from either end:

```text
> RPUSH jobs "resize:img1" "resize:img2" "email:welcome:42"
(integer) 3
> LLEN jobs
(integer) 3
> LPOP jobs
"resize:img1"
> LRANGE jobs 0 -1
1) "resize:img2"
2) "email:welcome:42"
```

`RPUSH` plus `LPOP` is a first-in, first-out queue. Workers usually use the blocking form, `BLPOP jobs 5`, which waits up to 5 seconds for an item instead of polling.

To keep "the 5 most recent", push to the front and trim:

```text
> LPUSH recent:42 "/products/1" "/products/4" "/cart"
(integer) 3
> LPUSH recent:42 "/products/7" "/checkout" "/orders/13"
(integer) 6
> LTRIM recent:42 0 4
OK
> LRANGE recent:42 0 -1
1) "/orders/13"
2) "/checkout"
3) "/products/7"
4) "/cart"
5) "/products/4"
```

`LRANGE key 0 -1` means "from the first element to the last". Negative indexes count from the end.

> [!NOTE]
> A popped list item is gone. If a worker crashes after `LPOP` but before finishing, the job is lost. For jobs that must not be lost, use a stream with consumer groups, which keeps each entry until a worker acknowledges it.

## Sets: unique members

```text
> SADD product:1:tags wired rgb mechanical
(integer) 3
> SADD product:1:tags rgb
(integer) 0
> SMEMBERS product:1:tags
1) "wired"
2) "rgb"
3) "mechanical"
> SISMEMBER product:1:tags wireless
(integer) 0
> SCARD product:1:tags
(integer) 3
```

The second `SADD` returned 0: `rgb` was already a member. Set operations answer questions across sets in one command:

```text
> SADD seen:article:1 ada alan grace
(integer) 3
> SADD seen:article:2 alan grace linus
(integer) 3
> SINTER seen:article:1 seen:article:2
1) "alan"
2) "grace"
> SUNION seen:article:1 seen:article:2
1) "linus"
2) "alan"
3) "grace"
4) "ada"
> SDIFF seen:article:1 seen:article:2
1) "ada"
```

Who read both articles, who read either, who read the first but not the second.

## Sorted sets: ranked by score

Each member has a number, its **score**, and the set is always kept in score order. That makes rankings instant:

```text
> ZADD leaderboard 1200 ada 950 alan 1430 grace 1100 linus
(integer) 4
> ZINCRBY leaderboard 300 alan
"1250"
> ZRANGE leaderboard 0 2 REV WITHSCORES
1) "grace"
2) "1430"
3) "alan"
4) "1250"
5) "ada"
6) "1200"
> ZREVRANK leaderboard ada
(integer) 2
> ZSCORE leaderboard linus
"1100"
> ZCOUNT leaderboard 1000 1300
(integer) 3
```

`ZRANGE ... REV` lists from the highest score; `ZREVRANK` is a 0-based position counting from the top, so 2 means Ada is third. `ZINCRBY` is atomic, so a game server can add points from many players at once.

Scores can be timestamps, which turns a sorted set into a **time window**: add each event with its time as the score, then count or remove by time range. [Counters and rate limits](/nosql-reference/counters-and-rate-limits) builds a sliding-window rate limiter this way.

```text
> ZADD logins:ada 1764583200 "login-1" 1764583500 "login-2" 1764586800 "login-3"
(integer) 3
> ZRANGE logins:ada 1764583000 1764584000 BYSCORE
1) "login-1"
2) "login-2"
> ZREMRANGEBYSCORE logins:ada -inf 1764584000
(integer) 2
> ZCARD logins:ada
(integer) 1
```

## Smaller tools

| Type | Does | Example |
|---|---|---|
| bitmap | one bit per number: very compact yes/no flags | `SETBIT active:2026-12-01 42 1`, `BITCOUNT active:2026-12-01` |
| HyperLogLog | counts **distinct** items approximately (within about 1%) in 12 KB, however many | `PFADD visitors:today 203.0.113.5`, `PFCOUNT visitors:today` |
| geospatial | coordinates, "within 5 km" | `GEOADD shops -0.1276 51.5072 london`, `GEOSEARCH` |
| JSON | JSON documents with path updates (built in since Redis 8) | `JSON.SET cart:42 $ '{"items":[]}'` |

```text
> PFADD visitors:2026-12-01 203.0.113.5 198.51.100.7 203.0.113.5 192.0.2.44
(integer) 1
> PFCOUNT visitors:2026-12-01
(integer) 3
```

Four addresses went in, one of them twice; HyperLogLog counted three distinct visitors without storing the addresses themselves.

## Which type?

| You need | Use |
|---|---|
| a cached value | string with `EX` |
| an object you update field by field | hash |
| a simple work queue, newest items | list |
| unique members, overlaps between groups | set |
| a ranking, a time window, a priority queue | sorted set |
| a durable queue or event log | stream |
| unique count of a huge number of things | HyperLogLog |
