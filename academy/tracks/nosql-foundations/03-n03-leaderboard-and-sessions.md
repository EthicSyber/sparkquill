---
title: "N3: A game's leaderboard and sessions"
group: "Part 2: Key-value"
summary: Build the live data for an online game in Redis - player profiles in hashes, a season leaderboard in a sorted set, recent matches in capped lists, sessions that expire, a login lockout with MULTI and EXPIRE, and a daily active count with HyperLogLog.
labs: [bash-basics]
---
## What you'll build

An online game keeps its permanent records (accounts, purchases) in a database, but the data that changes every second lives in Redis: who's top of the leaderboard, who's logged in, who's guessing passwords. You'll design that data and build it as a file of Redis commands, with a check that proves the answers:

```text
$ sh check.sh
all answers match
$ redis-cli -n 3 ZRANGE leaderboard:season-1 0 2 REV WITHSCORES
1) "grace"
2) "1380"
3) "alan"
4) "1250"
5) "ada"
6) "1200"
```

## What you'll learn

- Designing key names, and picking a Redis type for each job
- **Hashes** for profiles: `HSET`, `HGET`, `HGETALL`, `HINCRBY`
- **Sorted sets** for rankings: `ZADD`, `ZINCRBY`, `ZRANGE ... REV`, `ZREVRANK`, `ZSCORE`, `BYSCORE`
- **Lists** capped at the newest few items: `LPUSH` and `LTRIM`
- **Expiry** for sessions: `EXPIRE` and `TTL`, and sliding expiry
- A login lockout with `INCR`, `EXPIRE ... NX` and `MULTI`/`EXEC`
- Counting distinct players with **HyperLogLog**
- Keeping a project in its own Redis database number

You'll need Redis from [N0](/tracks/nosql-foundations/n00-setup).

## Step 1: plan the keys

Redis has no tables. Every value lives under a key, and the key names are your schema, so plan them first. Use `type:id` names, separated by colons:

| Key | Type | Holds |
|---|---|---|
| `player:<name>` | hash | profile: display name, country, level, join date |
| `leaderboard:season-1` | sorted set | every player, scored by rating |
| `matches:<name>` | list | the player's 5 most recent matches |
| `session:<token>` | hash, with a TTL | who is logged in with this token |
| `login:fail:<name>` | string counter, with a TTL | wrong passwords in the last 15 minutes |
| `active:<date>` | HyperLogLog | distinct players seen that day |

> [!TIP]
> Put the season, date or other "period" in the key name (`leaderboard:season-1`, `active:2026-12-01`). A new season is a new key, the old one is kept for history, and nothing has to be reset.

## Step 2: player profiles in hashes

A hash keeps an object's fields under one key, and you can read or change one field without touching the others:

```text
> HSET player:ada name "Ada" country UK level 12 joined 2026-09-01
(integer) 4
> HSET player:grace name "Grace" country US level 15 joined 2026-09-04
(integer) 4
> HGET player:ada level
"12"
> HINCRBY player:ada level 1
(integer) 13
> HGETALL player:ada
1) "name"
2) "Ada"
3) "country"
4) "UK"
5) "level"
6) "13"
7) "joined"
8) "2026-09-01"
```

`HINCRBY` is atomic: two servers levelling Ada up at the same moment both count. Every value comes back as a string (`"13"`); converting to numbers is the application's job.

## Step 3: the leaderboard

A **sorted set** holds unique members, each with a numeric **score**, always kept in score order. That's a leaderboard with no sorting work at all:

```text
> ZADD leaderboard:season-1 1200 ada 950 alan 1430 grace 700 linus
(integer) 4
> ZRANGE leaderboard:season-1 0 -1 REV WITHSCORES
1) "grace"
2) "1430"
3) "ada"
4) "1200"
5) "alan"
6) "950"
7) "linus"
8) "700"
```

`REV` lists from the highest score; `0 -1` means "from the first to the last". After a match, adjust both players' ratings with `ZINCRBY`. Alan beats Grace:

```text
> ZINCRBY leaderboard:season-1 300 alan
"1250"
> ZINCRBY leaderboard:season-1 -50 grace
"1380"
> ZRANGE leaderboard:season-1 0 2 REV WITHSCORES
1) "grace"
2) "1380"
3) "alan"
4) "1250"
5) "ada"
6) "1200"
```

The questions a game screen asks are all one command:

```text
> ZREVRANK leaderboard:season-1 alan
(integer) 1
> ZSCORE leaderboard:season-1 alan
"1250"
> ZCARD leaderboard:season-1
(integer) 4
> ZRANGE leaderboard:season-1 1000 1300 BYSCORE
1) "ada"
2) "alan"
> ZCOUNT leaderboard:season-1 1000 +inf
(integer) 3
```

Alan's rank is `1`: ranks count from 0, so he's second. `BYSCORE` finds players in a rating band (handy for matchmaking), and `ZCOUNT` counts them.

> [!NOTE]
> Sorted sets stay fast with millions of members: adding a score or finding a rank takes time proportional to the logarithm of the size, so a million players costs only a few dozen steps.

## Step 4: recent matches, capped

Each player's match history is a list. Push the newest result onto the front, then trim, so it never holds more than 5:

```text
> LPUSH matches:alan "2026-11-28 won vs ada +40" "2026-11-29 lost vs grace -30" "2026-11-30 won vs linus +25"
(integer) 3
> LPUSH matches:alan "2026-12-01 won vs grace +300" "2026-12-02 won vs ada +35" "2026-12-03 lost vs ada -20"
(integer) 6
> LTRIM matches:alan 0 4
OK
> LRANGE matches:alan 0 -1
1) "2026-12-03 lost vs ada -20"
2) "2026-12-02 won vs ada +35"
3) "2026-12-01 won vs grace +300"
4) "2026-11-30 won vs linus +25"
5) "2026-11-29 lost vs grace -30"
```

Six went in, five stayed. In a program you'd send `LPUSH` and `LTRIM` together after every match, so the list can't grow past its limit.

## Step 5: sessions that expire

When a player logs in, the game creates a random **token**, stores who it belongs to, and gives the token to the player's app. Every request sends the token back:

```text
> HSET session:tok-7Qx9 player ada started 2026-12-01T10:00
(integer) 2
> EXPIRE session:tok-7Qx9 1800
(integer) 1
> TTL session:tok-7Qx9
(integer) 1800
> HGET session:tok-7Qx9 player
"ada"
```

The session ends by itself 30 minutes (1,800 seconds) after it was last refreshed. On each request the game calls `EXPIRE session:<token> 1800` again (**sliding expiry**), so active players stay logged in. Logging out is `DEL session:tok-7Qx9`, which ends the session immediately. An unknown or expired token simply isn't there:

```text
> HGETALL session:tok-unknown
(empty array)
```

> [!WARNING]
> A real token must be long and random, generated by a cryptographic random generator (`secrets.token_urlsafe(32)` in Python, `crypto.randomUUID()` in JavaScript), never a counter or a timestamp. Anyone who can guess a token is logged in as that player. `tok-7Qx9` is only a readable stand-in for the examples.

## Step 6: lock out password guessing

Count wrong passwords per player, in a window that forgets them after 15 minutes. The first failure must set the expiry; later ones must not push it back, or an attacker who keeps guessing would never be released, and neither would the real player. `EXPIRE ... NX` only sets an expiry if there isn't one. `MULTI` and `EXEC` send the two commands as one unit, so a crash between them can't leave a counter that never expires:

```text
> MULTI
OK
> INCR login:fail:linus
QUEUED
> EXPIRE login:fail:linus 900 NX
QUEUED
> EXEC
1) (integer) 1
2) (integer) 1
> MULTI
OK
> INCR login:fail:linus
QUEUED
> EXPIRE login:fail:linus 900 NX
QUEUED
> EXEC
1) (integer) 2
2) (integer) 0
> GET login:fail:linus
"2"
> TTL login:fail:linus
(integer) 900
```

The game checks the counter before trying a password: at 5 or more, it refuses without even checking, and tells the player to try later. A correct login deletes the counter. ([Counters and rate limits](/nosql-reference/counters-and-rate-limits) compares this fixed window with a sliding window.)

## Step 7: how many players today?

Counting distinct players exactly means storing every name, for example with a set (`SADD` then `SCARD`). For millions of players a day, a **HyperLogLog** gives the count within about 1% using 12 KB, however many players there are:

```text
> PFADD active:2026-12-01 ada alan grace ada alan
(integer) 1
> PFCOUNT active:2026-12-01
(integer) 3
> SADD active-exact:2026-12-01 ada alan grace ada alan
(integer) 3
> SCARD active-exact:2026-12-01
(integer) 3
```

Five logins, three distinct players: both agree. The set grows with every player; the HyperLogLog never does, but it can't list who was there.

## Step 8: a database of its own

A Redis server has numbered databases, 0 to 15 by default. Using its own number keeps a project away from your other experiments, and makes "start fresh" safe: `FLUSHDB` empties only the database you're in. `redis-cli -n 3` connects to database 3:

```text
> SELECT 3
OK
> SET project "game"
OK
> DBSIZE
(integer) 1
> FLUSHDB
OK
> DBSIZE
(integer) 0
> SELECT 0
OK
```

> [!PITFALL]
> `FLUSHDB` and `FLUSHALL` delete without asking. Run them only on a database you know is yours, and never against a shared or production server. On real servers, an [ACL](/nosql-reference/securing-mongodb-and-redis) that doesn't grant them is the safety net.

## Practice

**1.** Ada levels up twice and moves to country `IE`. Change her profile and show it.

:::solution
```text
> HSET player:ada name "Ada" country UK level 12 joined 2026-09-01
(integer) 0
> HINCRBY player:ada level 2
(integer) 14
> HSET player:ada country IE
(integer) 0
> HGETALL player:ada
1) "name"
2) "Ada"
3) "country"
4) "IE"
5) "level"
6) "14"
7) "joined"
8) "2026-09-01"
```
:::

**2.** Who is ranked directly above and below Ada? Get the players around her position in one command.

:::hint
Find her rank with `ZREVRANK`, then `ZRANGE ... REV` from one before to one after it.
:::

:::solution
```text
> ZADD leaderboard:season-1 1200 ada 1250 alan 1380 grace 700 linus
(integer) 0
> ZREVRANK leaderboard:season-1 ada
(integer) 2
> ZRANGE leaderboard:season-1 1 3 REV WITHSCORES
1) "alan"
2) "1250"
3) "ada"
4) "1200"
5) "linus"
6) "700"
```

Ada is at rank 2, so ranks 1 to 3 are the player above her, Ada, and the player below.
:::

**3.** Grace's account is closed. Remove her everywhere: profile, leaderboard and match history.

:::solution
```text
> HSET player:grace name "Grace" country US level 15 joined 2026-09-04
(integer) 0
> LPUSH matches:grace "2026-12-01 lost vs alan -50"
(integer) 1
> DEL player:grace matches:grace
(integer) 2
> ZREM leaderboard:season-1 grace
(integer) 1
> ZRANGE leaderboard:season-1 0 -1 REV
1) "alan"
2) "ada"
3) "linus"
```

`DEL` takes several keys at once. The leaderboard is one shared key, so Grace is removed from it with `ZREM` rather than `DEL`.
:::

## Project solution

> [!PROJECT]
> Write `game.redis`, a file of Redis commands that builds the game's data from nothing (four players, the leaderboard after Alan's win over Grace, a match history, a session, three failed logins for Linus, and today's active players) and asks: the top three, Alan's rank and score, the players rated 1000 to 1300, and Grace's profile. Label each answer with `ECHO`. Save a checked run as `expected.txt`, and write `check.sh` to rebuild and compare, using database 3.

:::hint
Start the file with `FLUSHDB`, and run it with `redis-cli -n 3 --no-raw < game.redis`. `--no-raw` keeps the `(integer)` and `1)` markers that `redis-cli` normally drops when its output isn't a terminal, so the output reads the same as at the prompt.
:::

:::solution Project solution
`game.redis`:

```text
FLUSHDB
HSET player:ada name "Ada" country UK level 12 joined 2026-09-01
HSET player:alan name "Alan" country UK level 9 joined 2026-09-03
HSET player:grace name "Grace" country US level 15 joined 2026-09-04
HSET player:linus name "Linus" country FI level 7 joined 2026-10-11
ZADD leaderboard:season-1 1200 ada 950 alan 1430 grace 700 linus
ZINCRBY leaderboard:season-1 300 alan
ZINCRBY leaderboard:season-1 -50 grace
LPUSH matches:alan "2026-12-01 won vs grace +300"
LPUSH matches:grace "2026-12-01 lost vs alan -50"
ECHO "top three"
ZRANGE leaderboard:season-1 0 2 REV WITHSCORES
ECHO "alan's rank (0 = first) and score"
ZREVRANK leaderboard:season-1 alan
ZSCORE leaderboard:season-1 alan
ECHO "players between 1000 and 1300"
ZRANGE leaderboard:season-1 1000 1300 BYSCORE
ECHO "grace's profile"
HGETALL player:grace
ECHO "a session that expires after 30 minutes idle"
HSET session:tok-7Qx9 player ada started 2026-12-01T10:00
EXPIRE session:tok-7Qx9 1800
TTL session:tok-7Qx9
ECHO "three wrong passwords for linus, counted for 15 minutes"
MULTI
INCR login:fail:linus
EXPIRE login:fail:linus 900 NX
EXEC
INCR login:fail:linus
INCR login:fail:linus
GET login:fail:linus
TTL login:fail:linus
ECHO "players active today (approximate distinct count)"
PFADD active:2026-12-01 ada alan grace ada alan
PFCOUNT active:2026-12-01
```

`check.sh`:

```bash
#!/bin/sh
# check.sh: rebuild the game data in Redis database 3 and compare with expected.txt
set -e
cd "$(dirname "$0")"
redis-cli -p "${REDIS_PORT:-6379}" -n 3 --no-raw < game.redis > actual.txt
diff -u expected.txt actual.txt
echo "all answers match"
```

`REDIS_PORT` lets you point it at another port; it defaults to 6379.

```text
all answers match
"top three"
1) "grace"
2) "1380"
3) "alan"
4) "1250"
5) "ada"
6) "1200"
```

The second half of that output is lines 11 to 17 of `expected.txt`: the top three.
:::

## Quick reference

| Task | Command |
|---|---|
| object with fields | `HSET k f v [f v ...]`, `HGET`, `HGETALL`, `HINCRBY` |
| add or set scores | `ZADD k score member [...]` |
| change a score | `ZINCRBY k delta member` |
| top N | `ZRANGE k 0 N-1 REV WITHSCORES` |
| a member's rank | `ZREVRANK k member` (0 = top) |
| members in a score range | `ZRANGE k min max BYSCORE`, `ZCOUNT k min max` |
| newest N | `LPUSH k v` then `LTRIM k 0 N-1` |
| expire | `EXPIRE k seconds`, `TTL k`; `EXPIRE k s NX` only if none |
| commands as one unit | `MULTI` ... `EXEC` |
| distinct count | `PFADD k v...`, `PFCOUNT k` |
| another database | `redis-cli -n 3`, `SELECT 3` |

## Self-check

1. Why is the leaderboard a sorted set rather than a hash of player to score?

:::answer
A sorted set keeps members ordered by score at all times, so the top N, a player's rank and a score range are each one fast command. A hash would need every score read and sorted by the application on every request.
:::

2. What would go wrong if the lockout used `EXPIRE login:fail:linus 900` without `NX`?

:::answer
Every failed attempt would reset the 15 minutes. An attacker who keeps guessing slowly would keep the counter alive forever, and the real player would stay locked out as long as the guessing continued.
:::

3. Why `LTRIM` after `LPUSH`?

:::answer
To keep only the newest five entries. Without it the list grows with every match, forever.
:::

4. When is HyperLogLog the wrong choice?

:::answer
When you need the exact number, or need to know *who* was counted. It only gives an approximate count of distinct items, and can't list them.
:::
