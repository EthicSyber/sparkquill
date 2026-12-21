---
title: "S4: Hunting in an SSH log"
group: "Part 2: Reports and analysis"
summary: Load three days of SSH login events into SQLite and hunt through them like an analyst - top attacking addresses, brute-force bursts, password sprays, machine-speed timing, and the success that came after the failures.
labs: [linux-pipes-and-text]
---
## What you'll build

A server's SSH log is a record of everyone who tried to get in. You'll load three days of it into SQLite and write `hunt.sql`, a set of detections that find:

- the addresses with the most failed logins
- **brute force**: hundreds of guesses in a few minutes
- a **password spray**: one guess at a time, many usernames, spread over days
- attempts at machine speed, from the time between them
- the finding that matters most: **a successful login right after a run of failures**

It's the same hunt the [C4 logwatch](/tracks/c-foundations/c04-logwatch) tool does in C, and the KQL threat-hunting track will do in Microsoft Sentinel. In SQL, each question is a query.

## What you'll learn

- Generating test data with a script, and importing a CSV into a staging table
- `GROUP BY` and `HAVING` as detection rules with thresholds
- `COUNT(DISTINCT ...)` to spot one source trying many accounts
- Bucketing timestamps into time windows with `unixepoch()`
- `LAG()` to measure the gap between events from the same source
- Correlated subqueries to ask "what happened just before this event?"
- An index that makes those lookups fast, and a view that saves a detection

This module uses SQLite (3.38 or newer, for `unixepoch()`). The challenge at the end ports it to PostgreSQL.

## Step 1: make the log

Real auth logs contain real addresses and usernames, so this module generates its own. Every address comes from the blocks reserved for documentation (RFC 5737: `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), so none belongs to anyone. Save this as `make_auth_log.py`:

```python
"""Write auth.csv: three days of SSH login events for one server, with attacks mixed in.

Every IP address is from the ranges reserved for documentation (RFC 5737), so none is real.
The output is the same on every run.  Usage: python3 make_auth_log.py
"""
import csv
import datetime as dt
import random

rng = random.Random(2026)
START = dt.datetime(2026, 3, 1)
events = []


def add(when, user, ip, result, method="password"):
    events.append((when.strftime("%Y-%m-%d %H:%M:%S"), user, ip, result, method))


# Normal work: staff log in with keys from the office, on working days and hours.
staff = {"alice": "192.0.2.10", "bob": "192.0.2.11", "deploy": "192.0.2.20"}
for day in range(3):
    for user, ip in staff.items():
        for _ in range(rng.randint(2, 4)):
            when = START + dt.timedelta(days=day, hours=rng.randint(8, 17), minutes=rng.randint(0, 59),
                                        seconds=rng.randint(0, 59))
            add(when, user, ip, "success", "publickey")
    # now and then someone mistypes a password once
    add(START + dt.timedelta(days=day, hours=9, minutes=rng.randint(0, 59)), "bob", "192.0.2.11", "failure")

# A brute-force burst: one address, common usernames, several tries a second for ten minutes.
when = START + dt.timedelta(days=1, hours=2, minutes=14)
for n in range(240):
    add(when, rng.choice(["root", "admin", "test", "ubuntu", "oracle", "pi"]), "203.0.113.45", "failure")
    when += dt.timedelta(seconds=rng.choice([1, 2, 3]))

# A slow password spray: a different username every half hour or so, for two days.
names = ["admin", "backup", "git", "jenkins", "postgres", "support", "www-data", "ftp", "user",
         "guest", "mysql", "nagios", "tomcat", "minecraft", "steam", "vagrant"]
when = START + dt.timedelta(hours=3)
while when < START + dt.timedelta(days=2, hours=3):
    add(when, rng.choice(names), "198.51.100.7", "failure")
    when += dt.timedelta(minutes=rng.randint(20, 45))

# The one that matters: failures against a real account, then a password login that works.
when = START + dt.timedelta(days=2, hours=1, minutes=3)
for _ in range(38):
    add(when, "deploy", "198.51.100.23", "failure")
    when += dt.timedelta(seconds=rng.randint(4, 9))
add(when + dt.timedelta(seconds=6), "deploy", "198.51.100.23", "success", "password")

events.sort()
with open("auth.csv", "w", newline="") as f:
    out = csv.writer(f)
    out.writerow(["ts", "username", "src_ip", "result", "method"])
    out.writerows(events)
print(f"wrote auth.csv: {len(events)} events")
```

```text
$ python3 make_auth_log.py
wrote auth.csv: 392 events
$ head -3 auth.csv
ts,username,src_ip,result,method
2026-03-01 03:00:00,postgres,198.51.100.7,failure,password
2026-03-01 03:43:00,tomcat,198.51.100.7,failure,password
```

The seed is fixed, so your `auth.csv` is identical to the one this page used, and your answers will match.

## Step 2: load it

Import the CSV into a **staging** table (every column text), then copy it into a typed table. The staging step is where you'd clean messy data; see [import and export CSV](/sql-reference/how-to-import-and-export-csv).

```sql
CREATE TABLE events (
    id        INTEGER PRIMARY KEY,
    ts        TEXT NOT NULL,          -- 'YYYY-MM-DD HH:MM:SS', UTC
    username  TEXT NOT NULL,
    src_ip    TEXT NOT NULL,
    result    TEXT NOT NULL CHECK (result IN ('success', 'failure')),
    method    TEXT NOT NULL
) STRICT;
```

```text
$ sqlite3 hunt.db
sqlite> .import --csv auth.csv staging
sqlite> CREATE TABLE events ( ... as above ... ) STRICT;
sqlite> INSERT INTO events (ts, username, src_ip, result, method)
   ...>     SELECT ts, username, src_ip, result, method FROM staging;
sqlite> DROP TABLE staging;
```

Get a feel for the data before hunting:

```sql
SELECT result, method, COUNT(*) AS events
FROM events
GROUP BY result, method
ORDER BY events DESC;
```

```text
  result |   method  | events
---------+-----------+--------
 failure | password  |    367
 success | publickey |     24
 success | password  |      1
(3 rows)
```

```sql
SELECT MIN(ts) AS first, MAX(ts) AS last, COUNT(DISTINCT src_ip) AS addresses FROM events;
```

```text
        first        |         last        | addresses
---------------------+---------------------+-----------
 2026-03-01 03:00:00 | 2026-03-03 17:56:31 |         6
(1 row)
```

## Step 3: who fails the most?

The first detection is a plain `GROUP BY` with a threshold in `HAVING`:

```sql
SELECT src_ip,
       COUNT(*) AS failures,
       COUNT(DISTINCT username) AS usernames,
       MIN(ts) AS first_seen,
       MAX(ts) AS last_seen
FROM events
WHERE result = 'failure'
GROUP BY src_ip
HAVING COUNT(*) >= 10
ORDER BY failures DESC;
```

```text
     src_ip    | failures | usernames |      first_seen     |      last_seen
---------------+----------+-----------+---------------------+---------------------
 203.0.113.45  |      240 |         6 | 2026-03-02 02:14:00 | 2026-03-02 02:22:07
 198.51.100.7  |       86 |        16 | 2026-03-01 03:00:00 | 2026-03-03 02:42:00
 198.51.100.23 |       38 |         1 | 2026-03-03 01:03:00 | 2026-03-03 01:07:08
(3 rows)
```

Three addresses stand out, and they behave differently:

- `203.0.113.45`: 240 failures, 6 usernames, all inside a few minutes. **Brute force.**
- `198.51.100.7`: 86 failures across 16 usernames, spread over two days. A **password spray**, kept slow to stay under lockout and alerting thresholds.
- `198.51.100.23`: 38 failures, always the same username. **Someone targeting one real account.**

Bob's three typos never reach the threshold, which is the point of having one.

> [!TIP]
> `COUNT(DISTINCT username)` is the column that tells sprays from typos: one person mistyping their own password tries one username; an attacker tries many.

## Step 4: bursts in time windows

A total over three days hides *how fast* the guesses came. Count failures per address per 10-minute window. `unixepoch(ts)` turns a timestamp into seconds since 1970; dividing by 600 and multiplying back rounds it down to the start of its 10-minute window:

```sql
SELECT src_ip,
       datetime(unixepoch(ts) / 600 * 600, 'unixepoch') AS window_start,
       COUNT(*) AS failures
FROM events
WHERE result = 'failure'
GROUP BY src_ip, window_start
HAVING COUNT(*) >= 20
ORDER BY window_start;
```

```text
     src_ip    |     window_start    | failures
---------------+---------------------+----------
 203.0.113.45  | 2026-03-02 02:10:00 |      178
 203.0.113.45  | 2026-03-02 02:20:00 |       62
 198.51.100.23 | 2026-03-03 01:00:00 |       38
(3 rows)
```

`unixepoch(ts) / 600` is integer division, which is exactly what makes the buckets. The brute force fills two windows, and the attack on `deploy` fills one: 38 guesses in about four minutes. The spray never shows up here: it never makes more than one attempt in a window. That's why one rule is never enough.

## Step 5: machine speed

People can't type a password every two seconds. `LAG(ts)` is the previous event's timestamp **from the same address** (`PARTITION BY src_ip`), so the difference is the gap between attempts:

```sql
WITH gaps AS (
    SELECT src_ip,
           unixepoch(ts) - unixepoch(LAG(ts) OVER (PARTITION BY src_ip ORDER BY ts, id)) AS gap
    FROM events
    WHERE result = 'failure'
)
SELECT src_ip,
       COUNT(gap) AS gaps,
       MIN(gap) AS fastest_s,
       ROUND(AVG(gap), 1) AS average_s
FROM gaps
GROUP BY src_ip
HAVING COUNT(gap) >= 10
ORDER BY average_s;
```

```text
     src_ip    | gaps | fastest_s | average_s
---------------+------+-----------+-----------
 203.0.113.45  |  239 |         1 |       2.0
 198.51.100.23 |   37 |         4 |       6.7
 198.51.100.7  |   85 |      1200 |    2020.2
(3 rows)
```

Two addresses average a few seconds between tries: scripts. The spray averages over half an hour, deliberately slow. The first event from each address has no previous one, so its gap is NULL, and `COUNT(gap)` skips it. [Window functions](/sql-reference/window-functions) covers `LAG`.

## Step 6: the success after the failures

Failed logins are noise on any internet-facing server. A **successful** login from an address that was failing a moment ago is an incident. For each success, count the failures from the same address in the hour before it:

```sql
WITH checked AS (
    SELECT s.ts, s.username, s.src_ip, s.method,
           (SELECT COUNT(*)
            FROM events AS f
            WHERE f.src_ip = s.src_ip
              AND f.result = 'failure'
              AND f.ts >= datetime(s.ts, '-1 hour')
              AND f.ts < s.ts) AS failures_before
    FROM events AS s
    WHERE s.result = 'success'
)
SELECT * FROM checked
WHERE failures_before >= 5
ORDER BY ts;
```

```text
          ts         | username |     src_ip    |  method  | failures_before
---------------------+----------+---------------+----------+-----------------
 2026-03-03 01:07:21 | deploy   | 198.51.100.23 | password |              38
(1 row)
```

The inner `SELECT` is **correlated**: it uses `s.src_ip` and `s.ts` from the outer row, so it's answered once per success. One login matches: `deploy`, by password, after 38 failures. That's the account to lock and the server to investigate.

Notice what *didn't* match: Bob's success after his own typo (one failure is below the threshold), and every key-based login from the office.

## Step 7: make it fast, and save it

The subquery in Step 6 looks up "failures from this address in this time range" once per success. With an index on `(src_ip, ts)`, that's a quick search instead of a scan of the whole table:

```sql
CREATE INDEX events_ip_time ON events (src_ip, ts);
```

```sql
EXPLAIN QUERY PLAN
SELECT COUNT(*) FROM events AS f
WHERE f.src_ip = '198.51.100.23' AND f.result = 'failure'
  AND f.ts >= '2026-03-03 00:06:00' AND f.ts < '2026-03-03 01:06:00';
```

```text
QUERY PLAN
`--SEARCH f USING INDEX events_ip_time (src_ip=? AND ts>? AND ts<?)
```

On 392 rows it doesn't matter; on a real server's year of logs, it's the difference between seconds and hours. See [indexes and query plans](/sql-reference/indexes-and-query-plans).

Save the main detection as a **view**, so anyone can run it by name:

```sql
CREATE VIEW failed_by_ip AS
SELECT src_ip, COUNT(*) AS failures, COUNT(DISTINCT username) AS usernames,
       MIN(ts) AS first_seen, MAX(ts) AS last_seen
FROM events
WHERE result = 'failure'
GROUP BY src_ip;

SELECT src_ip, failures, usernames FROM failed_by_ip WHERE failures >= 10 ORDER BY failures DESC;
```

```text
     src_ip    | failures | usernames
---------------+----------+-----------
 203.0.113.45  |      240 |         6
 198.51.100.7  |       86 |        16
 198.51.100.23 |       38 |         1
(3 rows)
```

## Practice

**1.** Which usernames were tried by more than one attacking address?

:::hint
Group failures by `username`, and count distinct `src_ip`.
:::

:::solution
```sql
SELECT username, COUNT(DISTINCT src_ip) AS addresses, COUNT(*) AS attempts
FROM events
WHERE result = 'failure'
GROUP BY username
HAVING COUNT(DISTINCT src_ip) > 1
ORDER BY addresses DESC, attempts DESC;
```

```text
 username | addresses | attempts
----------+-----------+----------
 admin    |         2 |       37
(1 row)
```

`admin` was tried by both the brute force and the spray.
:::

**2.** Failures per hour of the day (0 to 23), across all three days. When do attacks happen?

:::hint
`strftime('%H', ts)` is the hour as text.
:::

:::solution
```sql
SELECT strftime('%H', ts) AS hour, COUNT(*) AS failures
FROM events
WHERE result = 'failure'
GROUP BY hour
ORDER BY failures DESC
LIMIT 3;
```

```text
 hour | failures
------+----------
 02   |      244
 01   |       42
 09   |        6
(3 rows)
```

The 02:00 hour holds the brute-force burst, and 01:00 the attack on `deploy`; both at night, when nobody's watching.
:::

**3.** List every address that ever **succeeded**, with how many successes and failures each has. Which one doesn't belong?

:::solution
```sql
SELECT src_ip,
       SUM(result = 'success') AS successes,
       SUM(result = 'failure') AS failures
FROM events
GROUP BY src_ip
HAVING SUM(result = 'success') > 0
ORDER BY failures DESC;
```

```text
     src_ip    | successes | failures
---------------+-----------+----------
 198.51.100.23 |         1 |       38
 192.0.2.11    |         9 |        3
 192.0.2.10    |         6 |        0
 192.0.2.20    |         9 |        0
(4 rows)
```

In SQLite a comparison is 1 or 0, so `SUM(result = 'success')` counts matches (in PostgreSQL, write `COUNT(*) FILTER (WHERE result = 'success')`). Every successful address is an office address except `198.51.100.23`.
:::

## Project solution

> [!PROJECT]
> Write `hunt.sql`: the table, the index, the `failed_by_ip` view, and the detections from Steps 3 to 6, each with a comment naming it. Write `hunt.sh`, which builds `hunt.db` from `auth.csv` and runs `hunt.sql`, and `check.sh`, which compares the findings with `expected.txt`.

:::hint
`.import --csv` creates the staging table itself, so `hunt.sh` can run `.import` first and then `hunt.sql`, which moves the rows into `events`. Use `-bail` so a failed step stops the script.
:::

:::solution Project solution
`hunt.sql`:

```sql
-- hunt.sql: SSH log detections (SQLite 3.38+). hunt.sh imports auth.csv into `staging` first.
.bail on

CREATE TABLE events (
    id        INTEGER PRIMARY KEY,
    ts        TEXT NOT NULL,          -- 'YYYY-MM-DD HH:MM:SS', UTC
    username  TEXT NOT NULL,
    src_ip    TEXT NOT NULL,
    result    TEXT NOT NULL CHECK (result IN ('success', 'failure')),
    method    TEXT NOT NULL
) STRICT;

INSERT INTO events (ts, username, src_ip, result, method)
SELECT ts, username, src_ip, result, method FROM staging;
DROP TABLE staging;

CREATE INDEX events_ip_time ON events (src_ip, ts);

CREATE VIEW failed_by_ip AS
SELECT src_ip, COUNT(*) AS failures, COUNT(DISTINCT username) AS usernames,
       MIN(ts) AS first_seen, MAX(ts) AS last_seen
FROM events
WHERE result = 'failure'
GROUP BY src_ip;

.print '== addresses with 10 or more failures'
SELECT src_ip, failures, usernames, first_seen, last_seen
FROM failed_by_ip
WHERE failures >= 10
ORDER BY failures DESC;

.print '== bursts: 20 or more failures in a 10-minute window'
SELECT src_ip,
       datetime(unixepoch(ts) / 600 * 600, 'unixepoch') AS window_start,
       COUNT(*) AS failures
FROM events
WHERE result = 'failure'
GROUP BY src_ip, window_start
HAVING COUNT(*) >= 20
ORDER BY window_start;

.print '== machine speed: average gap between failures under 10 seconds'
WITH gaps AS (
    SELECT src_ip,
           unixepoch(ts) - unixepoch(LAG(ts) OVER (PARTITION BY src_ip ORDER BY ts, id)) AS gap
    FROM events
    WHERE result = 'failure'
)
SELECT src_ip, COUNT(gap) AS gaps, MIN(gap) AS fastest_s, ROUND(AVG(gap), 1) AS average_s
FROM gaps
GROUP BY src_ip
HAVING COUNT(gap) >= 10 AND AVG(gap) < 10
ORDER BY average_s;

.print '== success after 5 or more failures in the hour before'
WITH checked AS (
    SELECT s.ts, s.username, s.src_ip, s.method,
           (SELECT COUNT(*)
            FROM events AS f
            WHERE f.src_ip = s.src_ip
              AND f.result = 'failure'
              AND f.ts >= datetime(s.ts, '-1 hour')
              AND f.ts < s.ts) AS failures_before
    FROM events AS s
    WHERE s.result = 'success'
)
SELECT ts, username, src_ip, method, failures_before
FROM checked
WHERE failures_before >= 5
ORDER BY ts;
```

`hunt.sh`:

```bash
#!/bin/sh
# hunt.sh - build hunt.db from auth.csv and run the detections: sh hunt.sh [-csv|-box]
set -eu
mode=${1:--box}
[ -f auth.csv ] || python3 make_auth_log.py
rm -f hunt.db
sqlite3 -bail hunt.db ".import --csv auth.csv staging"
sqlite3 -bail -noheader "$mode" hunt.db < hunt.sql
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - rerun the hunt and compare the findings: sh check.sh
set -eu
sh hunt.sh -csv > actual.txt
if diff -u expected.txt actual.txt; then
    echo "all findings match"
    rm -f actual.txt
else
    echo "findings differ (see above)" >&2
    exit 1
fi
```

`expected.txt`:

```text
== addresses with 10 or more failures
203.0.113.45,240,6,"2026-03-02 02:14:00","2026-03-02 02:22:07"
198.51.100.7,86,16,"2026-03-01 03:00:00","2026-03-03 02:42:00"
198.51.100.23,38,1,"2026-03-03 01:03:00","2026-03-03 01:07:08"
== bursts: 20 or more failures in a 10-minute window
203.0.113.45,"2026-03-02 02:10:00",178
203.0.113.45,"2026-03-02 02:20:00",62
198.51.100.23,"2026-03-03 01:00:00",38
== machine speed: average gap between failures under 10 seconds
203.0.113.45,239,1,2.0
198.51.100.23,37,4,6.7
== success after 5 or more failures in the hour before
"2026-03-03 01:07:21",deploy,198.51.100.23,password,38
```
:::

> [!CHALLENGE]
> Port the hunt to PostgreSQL: load the CSV with `\copy`, make `ts` a `timestamptz`, and replace `unixepoch(ts) / 600 * 600` with `date_bin('10 minutes', ts, TIMESTAMPTZ '2026-01-01')` and `datetime(s.ts, '-1 hour')` with `s.ts - INTERVAL '1 hour'`. Then generate a much bigger log (change the loop counts in the generator) and compare the plans with and without the index.

## Quick reference

| Task | SQL (SQLite) |
|---|---|
| threshold rule | `GROUP BY src_ip HAVING COUNT(*) >= 10` |
| one source, many accounts | `COUNT(DISTINCT username)` |
| 10-minute buckets | `datetime(unixepoch(ts) / 600 * 600, 'unixepoch')` |
| gap since the previous event | `unixepoch(ts) - unixepoch(LAG(ts) OVER (PARTITION BY src_ip ORDER BY ts))` |
| what happened just before | a correlated subquery on the same table with a time range |
| an hour earlier | `datetime(ts, '-1 hour')` |
| count matches | `SUM(result = 'success')` (SQLite), `COUNT(*) FILTER (WHERE ...)` (PostgreSQL) |

## Self-check

1. Why doesn't the 10-minute window rule catch the password spray, and which rule does?

:::answer
The spray makes one attempt every 20 to 45 minutes, so no window ever holds 20 failures. The per-address total with `COUNT(DISTINCT username)` catches it: 86 failures over 16 usernames.
:::

2. What does `LAG(ts) OVER (PARTITION BY src_ip ORDER BY ts)` return for an address's first event?

:::answer
NULL: there's no earlier row in that address's partition. `COUNT(gap)` ignores it, and `MIN` and `AVG` skip NULLs too.
:::

3. Why is a success after failures more important than the failures themselves?

:::answer
Failures mean someone tried; a success means they got in. Internet-facing SSH sees constant failed guesses, but a success from an address that was guessing is a likely compromised account, and needs action now.
:::
