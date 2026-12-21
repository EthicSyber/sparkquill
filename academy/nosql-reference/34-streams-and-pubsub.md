---
title: Streams and pub/sub
group: Redis
summary: Publish/subscribe for live notifications, streams as a durable log with XADD and XRANGE, consumer groups that share work and acknowledge it, recovering stuck messages, and when to use which.
---
Redis has two ways to pass messages between programs. **Pub/sub** delivers a message to whoever is listening right now, and forgets it. **Streams** store messages in a log, so readers can catch up, share the work, and confirm each message was handled.

## Pub/sub: fire and forget

A publisher sends to a **channel**; every client subscribed to that channel at that moment receives it:

```text
# terminal 1                        # terminal 2
> SUBSCRIBE alerts                  > PUBLISH alerts "disk 91% on web-1"
1) "subscribe"                      (integer) 1
2) "alerts"
3) (integer) 1
1) "message"
2) "alerts"
3) "disk 91% on web-1"
```

`PUBLISH` returns how many subscribers received the message. With nobody listening, the message is simply lost:

```text
> PUBLISH alerts "nobody hears this"
(integer) 0
```

Use pub/sub for live, disposable updates: "refresh your view", chat typing indicators, telling every server to drop a cached value. `PSUBSCRIBE alerts:*` subscribes to every channel matching a pattern.

## Streams: a durable log

A stream is an append-only list of entries. Each entry has an id and a few field-value pairs. `XADD key * field value ...` appends, and `*` lets Redis choose the id: the current time in milliseconds, a dash and a sequence number. These examples give explicit ids so the output is repeatable:

```text
> XADD orders:events 1796119200000-0 type placed order 13 total 199.00
"1796119200000-0"
> XADD orders:events 1796119260000-0 type paid order 13
"1796119260000-0"
> XADD orders:events 1796119500000-0 type placed order 14 total 34.99
"1796119500000-0"
> XLEN orders:events
(integer) 3
> XRANGE orders:events - +
1) 1) "1796119200000-0"
   2) 1) "type"
      2) "placed"
      3) "order"
      4) "13"
      5) "total"
      6) "199.00"
2) 1) "1796119260000-0"
   2) 1) "type"
      2) "paid"
      3) "order"
      4) "13"
3) 1) "1796119500000-0"
   2) 1) "type"
      2) "placed"
      3) "order"
      4) "14"
      5) "total"
      6) "34.99"
```

`XRANGE key - +` reads everything from the oldest (`-`) to the newest (`+`); give ids or times to read part of it, and `COUNT n` to page. Entries stay until you trim them, so a reader that was offline can catch up from the last id it saw:

```text
> XREAD COUNT 10 STREAMS orders:events 1796119200000-0
1) 1) "orders:events"
   2) 1) 1) "1796119260000-0"
         2) 1) "type"
            2) "paid"
            3) "order"
            4) "13"
      2) 1) "1796119500000-0"
         2) 1) "type"
            2) "placed"
            3) "order"
            4) "14"
            5) "total"
            6) "34.99"
```

`XREAD` returns entries **after** the id you give. Add `BLOCK 5000` and it waits up to five seconds for new ones, which is how a consumer listens live.

Trim old entries so the stream doesn't grow forever: `XADD orders:events MAXLEN ~ 100000 * ...` keeps about the last 100,000 (`~` lets Redis trim efficiently in whole blocks).

## Consumer groups: sharing the work

With a **consumer group**, several workers share one stream: each entry goes to one worker, and stays **pending** until that worker acknowledges it with `XACK`. A worker that crashes leaves its entries pending, and another worker can claim them.

```text
> XADD jobs 1-0 task resize image a.png
"1-0"
> XADD jobs 2-0 task resize image b.png
"2-0"
> XADD jobs 3-0 task email user 42
"3-0"
> XGROUP CREATE jobs workers 0
OK
> XREADGROUP GROUP workers w1 COUNT 2 STREAMS jobs >
1) 1) "jobs"
   2) 1) 1) "1-0"
         2) 1) "task"
            2) "resize"
            3) "image"
            4) "a.png"
      2) 1) "2-0"
         2) 1) "task"
            2) "resize"
            3) "image"
            4) "b.png"
> XREADGROUP GROUP workers w2 COUNT 2 STREAMS jobs >
1) 1) "jobs"
   2) 1) 1) "3-0"
         2) 1) "task"
            2) "email"
            3) "user"
            4) "42"
> XACK jobs workers 1-0 3-0
(integer) 2
> XPENDING jobs workers
1) (integer) 1
2) "2-0"
3) "2-0"
4) 1) 1) "w1"
      2) "1"
```

- `XGROUP CREATE jobs workers 0` makes the group, starting from the beginning (`$` would mean "only new entries").
- `>` means "entries never delivered to anyone in this group". Worker `w1` got jobs 1 and 2; `w2` got job 3.
- After the acks, `XPENDING` shows one entry still pending: job 2, held by `w1`.

If `w1` crashed, another worker takes over entries that have been pending too long:

```text
> XAUTOCLAIM jobs workers w3 0 0-0 COUNT 10
1) "0-0"
2) 1) 1) "2-0"
      2) 1) "task"
         2) "resize"
         3) "image"
         4) "b.png"
3) (empty array)
> XPENDING jobs workers
1) (integer) 1
2) "2-0"
3) "2-0"
4) 1) 1) "w3"
      2) "1"
```

The `0` is the minimum idle time in milliseconds; a real worker would use something like `60000` so it only steals jobs that have been stuck for a minute. `XAUTOCLAIM` returned job 2 to worker `w3`, and `XPENDING` now shows it held by `w3`. Once `w3` finishes, it acknowledges it with `XACK` like any other.

## Which one?

| You need | Use |
|---|---|
| live notifications; missing some is fine | pub/sub |
| an event log readers can replay | stream with `XRANGE` / `XREAD` |
| a job queue where no job may be lost | stream with a consumer group, `XACK` and `XAUTOCLAIM` |
| a simple queue where losing a job on a crash is acceptable | list with `LPUSH` / `BRPOP` |
| huge volumes, many teams, weeks of retention | a dedicated log such as Kafka |

> [!TIP]
> A consumer group delivers each entry *at least once*: after a crash and a claim, a job can run twice. Make handlers safe to repeat, for example by recording the entry id of each job you finish and skipping ids you've seen.
