---
title: "F1.5: Totals that add up"
group: "Level 1: Solid (embertrail)"
summary: Subtotals with CUBE, numbers that must never be added, a page that wins everywhere and loses overall, and a nightly report that checks itself.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

People will take your report and do arithmetic with it. They'll add two lines, or take the average of a column. With some numbers that's fine, and with others it gives nonsense. In this lesson the report contains its own totals, so nobody has to:

```text
$ ./trail show totals | sed -n '1,2p; 6,17p'
 channel | device | visits | people | events_per_visit | median_length
---------+--------+--------+--------+------------------+---------------
 friend  | laptop |   6655 |   2505 |             3.82 | 00:03:08
 friend  | phone  |   7397 |   3689 |             3.31 | 00:02:11
 friend  | all    |  14052 |   6013 |             3.55 | 00:02:39
 letter  | laptop |   6533 |   2876 |             4.12 | 00:03:39
 letter  | phone  |   6114 |   3090 |             3.62 | 00:02:47
 letter  | all    |  12647 |   5732 |             3.88 | 00:03:18
 search  | laptop |  16675 |   7230 |             3.53 | 00:02:38
 search  | phone  |  21044 |  10778 |             3.17 | 00:01:53
 search  | all    |  37719 |  17716 |             3.33 | 00:02:15
 all     | laptop |  39955 |  16244 |             3.63 | 00:02:48
 all     | phone  |  48410 |  24252 |             3.23 | 00:02:01
 all     | all    |  88365 |  39758 |             3.41 | 00:02:24
```

Add the visits of phones and laptops, and you get the total. Now try it with the people.

And then embertrail becomes something that runs without you. Every night it refreshes, checks itself, and writes a report. If a check fails, it doesn't write one:

```text
$ ./trail nightly report.txt
wrote report.txt
```

## What you'll learn

- `GROUPING SETS` and `CUBE`: many levels of totals in one query
- Which numbers can be added, and which can't
- **Simpson's paradox**, in real numbers
- Stored views that are refreshed while people read them
- Checks that hold for any data

## Step 1: all the totals at once

You could write four queries: by channel and device, by channel, by device, and for everything. `CUBE (channel, device)` is short for exactly these four:

```sql
-- Visits and people for each device, each channel, and all together. "all" is a name for "not split".
CREATE VIEW report.totals AS
SELECT CASE GROUPING(channel) WHEN 1 THEN 'all' ELSE channel END AS channel,
       CASE GROUPING(device) WHEN 1 THEN 'all' ELSE device END AS device,
       count(*) AS visits, count(DISTINCT person) AS people,
       round(avg(events), 2) AS events_per_visit,
       date_trunc('second', percentile_cont(0.5) WITHIN GROUP (ORDER BY ends - starts)) AS median_length
FROM code.visit
GROUP BY CUBE (channel, device)
ORDER BY GROUPING(channel), channel, GROUPING(device), device;
```

In a line for all devices, the column `device` is NULL. But NULL could also be a device we don't know. `GROUPING(device)` tells them apart: it's 1 when this line isn't split by device. Here it's used to write `all`, and to put the totals under their parts.

If you don't want all combinations, `GROUPING SETS ((device, look), (look))` lets you list the ones you want. `ROLLUP (year, month, day)` is for things that lie inside each other.

## Step 2: what can be added?

```text
      way       | visits | people | events_per_visit | median_length
----------------+--------+--------+------------------+---------------
 phone + laptop |  88365 |  40496 |             3.43 | 00:02:24
 the total      |  88365 |  39758 |             3.41 | 00:02:24
(2 rows)
```

| Number | Can you add the parts? | Why |
|---|---|---|
| visits, money | yes | each visit is in exactly one line |
| people | **no** | Anna has a phone and a laptop, and she's one person |
| an average | **no**, but you can add the sum and the count, and divide again | the parts have different sizes |
| a median | **no**, and nothing helps | it depends on all the values |

The median is right here only by luck. The difference for people looks small, 738 of 40,000. It grows with the number of parts. Add up the people of 13 weeks, and you count your best customers 13 times.

The database has none of these problems, because `CUBE` goes back to the visits for each total. So the rule is: **work out totals from the rows, not from other totals.** If you can't, because there are too many rows, you need numbers that are made for being added. Level 3 is about building those.

## Break it: the page that wins and loses

In November, some browsers got a new sign-up page. It costs money to finish it, so the owner asks which one is better:

```sql
SELECT look, came, signed_up, pct FROM report.looks WHERE device = 'all';
```

```text
 look | came | signed_up | pct
------+------+-----------+------
 new  | 8816 |       838 |  9.5
 old  | 6935 |      1069 | 15.4
(2 rows)
```

The old one, by far. The new page goes in the bin? Now look at the same people again, split by device:

```sql
SELECT device, look, came, signed_up, pct FROM report.looks WHERE device <> 'all';
```

```text
 device | look | came | signed_up | pct
--------+------+------+-----------+------
 laptop | new  | 1252 |       288 | 23.0
 laptop | old  | 5063 |       970 | 19.2
 phone  | new  | 7564 |       550 |  7.3
 phone  | old  | 1872 |        99 |  5.3
(4 rows)
```

On phones the new page is better. On laptops the new page is better too. And for both together it's worse. All these numbers are right!

Look at `came`. The new page was shown mostly to phones, and people on phones rarely sign up, whatever the page looks like. The old one kept most of the laptops. So the total mostly compares phones with laptops, and says hardly anything about the page. This is called **Simpson's paradox**. It can appear wherever the groups you compare are mixed in different ways.

What would have happened if both pages had been shown to the same mix? Take the rate of each device, and give it the same weight on both sides:

```sql
-- What if both pages had been shown to the same mix of phones and laptops?
CREATE VIEW report.looks_fair AS
SELECT look, round(sum(pct * share), 1) AS pct
FROM (SELECT device, look, 100.0 * count(signed_up) / count(*) AS pct,
             sum(count(*)) OVER (PARTITION BY device) / sum(count(*)) OVER () AS share
      FROM code.way
      WHERE came >= '2026-11-01'::timestamp AT TIME ZONE code.zone()
      GROUP BY device, look) x
GROUP BY look ORDER BY look;
```
```text
$ ./trail show looks_fair
 look | pct
------+------
 new  | 13.6
 old  | 10.8
(2 rows)
```

`sum(count(*)) OVER (PARTITION BY device)` is a window over groups. First `GROUP BY` counts, and then the window adds up the counts of both pages for one device. `share` is the same for the old page and the new one, and that's the whole point.

> [!TIP]
> The better way is not to need this. Give the new page to every second browser, by chance, on every device. Then both groups have the same mix from the start.

## Step 3: store the slow part

Each report starts from the raw log and works out people and visits again. That's a second here and two seconds there. Two views do nearly all of the work, so we store their results:

```sql
CREATE MATERIALIZED VIEW code.person_event AS
SELECT key, visitor, coalesce(account, max(account) OVER later, max(account) OVER earlier, visitor) AS person,
       account, name, channel, device, look, amount, at, day
FROM (SELECT *, count(account) OVER (PARTITION BY visitor ORDER BY at DESC, key DESC) AS to_come,
                count(account) OVER (PARTITION BY visitor ORDER BY at, key) AS so_far
      FROM code.event) e
WINDOW later AS (PARTITION BY visitor, to_come), earlier AS (PARTITION BY visitor, so_far);
CREATE UNIQUE INDEX ON code.person_event (key);
CREATE INDEX ON code.person_event (person, at, key);
```

A **materialized view** is a query whose result is kept like a table. It can have indexes. All the reports stay as they are, because the name is the same.

```sql
\timing on
REFRESH MATERIALIZED VIEW code.person_event;
REFRESH MATERIALIZED VIEW code.visit;
SELECT count(*) FROM code.visit;
\timing off
```

```text
Time: 2160.098 ms (00:02.160)
Time: 700.617 ms
 count
-------
 88365
(1 row)

Time: 4.490 ms
```

The first two lines are the work that each report did before. The last one is what's left of it.

The price is that it's old as soon as an event arrives. For a nightly report that's fine. What you must not do is forget it, so `load`, `make` and `nightly` all refresh:

```bash
refresh() {
    sql --single-transaction -c 'REFRESH MATERIALIZED VIEW CONCURRENTLY code.person_event' \
        -c 'REFRESH MATERIALIZED VIEW CONCURRENTLY code.visit'
    sql -c 'ANALYZE code.person_event' -c 'ANALYZE code.visit'
}
```

- `CONCURRENTLY` lets people read the old result until the new one is ready. It needs a unique index, because it compares the old rows with the new ones. Without it, every reader waits.
- Both are in one transaction, so nobody sees new people with old visits.
- `ANALYZE` tells the planner what's in them now.

A deploy drops the schema `code`, so it fills both views again. That takes a few seconds, and it means that a changed rule can never sit next to old results.

## Step 4: promises

What can you check if you don't know the right numbers? Things that have to be **equal**, whatever the data is:

```sql
-- Things that must be equal, whatever the data is. A report that breaks one of them isn't sent.
CREATE VIEW code.promise AS
SELECT what, a, b, a IS NOT DISTINCT FROM b AS kept
FROM (VALUES
    ('every event of the log is in the reports',
        (SELECT count(*) FROM raw.event), (SELECT count(*) FROM code.person_event)),
    ('every event but the payments is in one visit',
        (SELECT count(*) FROM raw.event WHERE name <> 'pay'), (SELECT sum(events) FROM code.visit)),
    ('the days have all the money',
        (SELECT sum(amount) FROM raw.event), (SELECT nullif(sum(money), 0) FROM report.days)),
    ('everyone in the funnel came once',
        (SELECT count(DISTINCT person) FROM code.person_event), (SELECT count(*) FROM code.reached)),
    ('every account is in one cohort',
        (SELECT count(DISTINCT account) FROM raw.event),
        (SELECT coalesce(sum(size), 0) FROM (SELECT DISTINCT cohort, count(*) OVER (PARTITION BY cohort) AS size FROM code.account) c)),
    ('the visits of the channels add up to all',
        (SELECT coalesce(sum(visits), 0) FROM report.totals WHERE channel <> 'all' AND device <> 'all'),
        (SELECT visits FROM report.totals WHERE channel = 'all' AND device = 'all'))
) AS p (what, a, b);
```

Each line works out one number in two ways that have little in common. If an edit to `code.visit` loses events, or a join makes two rows out of one, one of these lines breaks. And it breaks the same night, with real data, not only in a test.

```text
$ psql -X -c 'SELECT * FROM code.promise'
                     what                     |    a     |    b     | kept
----------------------------------------------+----------+----------+------
 every event of the log is in the reports     |   302440 |   302440 | t
 every event but the payments is in one visit |   301095 |   301095 | t
 the days have all the money                  | 12105.00 | 12105.00 | t
 everyone in the funnel came once             |    39758 |    39758 | t
 every account is in one cohort               |     4735 |     4735 | t
 the visits of the channels add up to all     |    88365 |    88365 | t
(6 rows)
```

These checks don't replace the tests. A visit that's cut in the wrong place still has all its events. Tests know the right answer for a small world, and promises watch the big one.

## Step 5: every night

```bash
# Refresh, check the promises, and only then write the report. It ends with 1 if a promise is broken.
nightly() {
    refresh
    local broken report
    broken=$(sql -At -F ': ' -c "SELECT what, a || ' and ' || coalesce(b::text, 'nothing') FROM code.promise WHERE NOT kept")
    if [ -n "$broken" ]; then echo "$broken" >&2; exit 1; fi
    for report in visits totals channels funnel cohorts guide looks_fair; do
        echo "== $report"
        show "$report"
    done | sed 's/ *$//' > "$1.new"
    mv "$1.new" "$1"
    echo "wrote $1"
}
```

First refresh, then check, and write last. The report goes to a second file and gets its name when it's complete, so nobody ever reads half of one. If a promise is broken, the script says which one and ends with 1, and `cron` or your CI sends you a mail:

```sql
INSERT INTO raw.event SELECT 'late', visitor, account, name, channel, device, look, amount, at, sent, received
FROM raw.event ORDER BY key LIMIT 1;
SELECT what, a, b FROM code.promise WHERE NOT kept;
DELETE FROM raw.event WHERE key = 'late';
```

```text
                     what                     |   a    |   b
----------------------------------------------+--------+--------
 every event of the log is in the reports     | 302441 | 302440
 every event but the payments is in one visit | 301096 | 301095
(2 rows)
```

That's what it looks like when an event arrives and nobody refreshes.

`check.sh` runs the tests, makes the whole autumn in a new database, and compares the report with `expected.txt`, line by line. If you change a rule, this file changes too. Then you see in the diff what your change does to the numbers, before the owner sees it.

```text
$ ./check.sh 2>/dev/null
ok   tests/test_cohorts.sql
ok   tests/test_days.sql
ok   tests/test_funnel.sql
ok   tests/test_totals.sql
ok   tests/test_visits.sql
ok   tests/test_visits_twice.sql
ok   the whole autumn
```

## Practice

**1.** Add a line for each **week** to `report.totals`, with a total for the whole time. Which columns can a reader add up?

:::solution
```sql
SELECT CASE GROUPING(date_trunc('week', day)) WHEN 1 THEN 'all' ELSE to_char(date_trunc('week', day), 'YYYY-MM-DD') END AS week,
       count(*) AS visits, count(DISTINCT person) AS people
FROM code.visit
WHERE day >= '2026-11-09'
GROUP BY ROLLUP (date_trunc('week', day))
ORDER BY GROUPING(date_trunc('week', day)), 1;
```

```text
    week    | visits | people
------------+--------+--------
 2026-11-09 |   8805 |   5510
 2026-11-16 |   9279 |   5835
 2026-11-23 |   9835 |   6217
 2026-11-30 |   1471 |   1343
 all        |  29390 |  13940
(5 rows)
```

Only the visits. The weeks have about 18,900 people when you add them up, and there are only 13,940 different ones.
:::

**2.** The average number of events per visit is 3.63 on laptops and 3.23 on phones. Work out the average for all visits from the lines of `report.totals`, without going back to the visits.

:::hint
You need to know how much each line weighs.
:::

:::solution
```sql
SELECT round(sum(events_per_visit * visits) / sum(visits), 2) AS all_visits
FROM report.totals WHERE channel = 'all' AND device <> 'all';
```

```text
 all_visits
------------
       3.41
(1 row)
```

A weighted average gives the right answer, apart from rounding. The plain average of the two is 3.43. It would be right only if there were as many visits on phones as on laptops.
:::

**3.** Think of one more promise for `code.promise`, one that would have caught the calendar mistake from F1.1.

:::answer
The number of lines in `report.days` has to be the number of days from the first to the last: `max(day) - min(day) + 1`. Without the calendar, 7 October is missing, and the two numbers are 90 and 91.
:::

## The files

:::solution .github/workflows/ci.yml
```yaml
name: ci
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        postgres: [16, 17, 18, 19]
    services:
      db:
        image: postgres:${{ matrix.postgres }}
        env: { POSTGRES_PASSWORD: ci }
        ports: ['5432:5432']
        options: --health-cmd "pg_isready -U postgres" --health-interval 2s --health-retries 30
    env: { PGHOST: localhost, PGUSER: postgres, PGPASSWORD: ci }
    steps:
      - uses: actions/checkout@v7
      - run: shellcheck trail check.sh
      - run: ./check.sh
```
:::

:::solution .gitignore
```text
report.txt
*.new
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# The tests, and then the whole autumn: the report has to be the one we've read and approved.
set -euo pipefail
cd "$(dirname "$0")"
./trail test

export PGDATABASE=embertrail_check
dropdb --if-exists "$PGDATABASE"
./trail deploy
./trail make > /dev/null
report=$(mktemp)
./trail nightly "$report" > /dev/null
diff -B expected.txt "$report"
echo "ok   the whole autumn"
dropdb "$PGDATABASE"
```
:::

:::solution code/20_people.sql
```sql
-- Who did it? The account, if someone was signed in. If not, the next account that signs in on
-- the same browser. If there's none, the one before. And if nobody ever signs in: the browser.
CREATE MATERIALIZED VIEW code.person_event AS
SELECT key, visitor, coalesce(account, max(account) OVER later, max(account) OVER earlier, visitor) AS person,
       account, name, channel, device, look, amount, at, day
FROM (SELECT *, count(account) OVER (PARTITION BY visitor ORDER BY at DESC, key DESC) AS to_come,
                count(account) OVER (PARTITION BY visitor ORDER BY at, key) AS so_far
      FROM code.event) e
WINDOW later AS (PARTITION BY visitor, to_come), earlier AS (PARTITION BY visitor, so_far);
CREATE UNIQUE INDEX ON code.person_event (key);
CREATE INDEX ON code.person_event (person, at, key);
```
:::

:::solution code/30_visits.sql
```sql
-- A visit is over when nothing happens for this long.
CREATE FUNCTION code.pause() RETURNS interval LANGUAGE sql IMMUTABLE AS $$ SELECT interval '30 minutes' $$;

-- Each event with the time since the one before. A payment is made by the bank at night, not by a person.
CREATE VIEW code.step AS
SELECT *, at - lag(at) OVER (PARTITION BY person ORDER BY at, key) AS since
FROM code.person_event
WHERE name <> 'pay';

CREATE MATERIALIZED VIEW code.visit AS
SELECT person, nr, min(at) AS starts, max(at) AS ends, count(*) AS events,
       (array_agg(channel ORDER BY at, key))[1] AS channel,
       (array_agg(device ORDER BY at, key))[1] AS device,
       (min(at) AT TIME ZONE code.zone())::date AS day
FROM (SELECT *, count(*) FILTER (WHERE since IS NULL OR since > code.pause())
                    OVER (PARTITION BY person ORDER BY at, key) AS nr
      FROM code.step) s
GROUP BY person, nr;
CREATE UNIQUE INDEX ON code.visit (person, nr);
```
:::

:::solution code/40_funnel.sql
```sql
-- How long somebody has to get to the last step.
CREATE FUNCTION code.patience() RETURNS integer LANGUAGE sql IMMUTABLE AS $$ SELECT 30 $$;

-- One row for each person: when they took each step for the first time AFTER the step before.
CREATE VIEW code.way AS
SELECT person, min(channel) AS channel, min(device) AS device, min(look) AS look,
       min(came) AS came, min(signed_up) AS signed_up, min(uploaded) AS uploaded,
       min(at) FILTER (WHERE name = 'pay' AND at > uploaded) AS paid
FROM (SELECT *, min(at) FILTER (WHERE name = 'upload' AND at > signed_up) OVER (PARTITION BY person) AS uploaded
      FROM (SELECT person, name, at,
                   min(at) FILTER (WHERE name = 'signup') OVER (PARTITION BY person) AS signed_up,
                   first_value(at) OVER way AS came, first_value(channel) OVER way AS channel,
                   first_value(device) OVER way AS device, first_value(look) OVER way AS look
            FROM code.person_event WINDOW way AS (PARTITION BY person ORDER BY at, key)) a) b
GROUP BY person;

-- The same as a number: 1 came, 2 signed up, 3 uploaded, 4 paid, each within the time we allow.
-- "ripe" says whether that time is already over.
CREATE VIEW code.reached AS
SELECT w.*, day, day + code.patience() < last_day AS ripe,
       CASE WHEN paid < ends THEN 4 WHEN uploaded < ends THEN 3 WHEN signed_up < ends THEN 2 ELSE 1 END AS far
FROM code.way w
CROSS JOIN LATERAL (SELECT came + make_interval(days => code.patience()) AS ends, (came AT TIME ZONE code.zone())::date AS day) t
CROSS JOIN (SELECT max(day) AS last_day FROM code.person_event) l;
```
:::

:::solution code/45_cohorts.sql
```sql
-- One row for each account: when it signed up, and the Monday of that week. If the sign-up itself
-- never reached us, the first thing we know of the account has to do.
CREATE VIEW code.account AS
SELECT account, signed_at, date_trunc('week', signed_at AT TIME ZONE code.zone())::date AS cohort
FROM (SELECT account, coalesce(min(at) FILTER (WHERE name = 'signup'), min(at)) AS signed_at
      FROM code.person_event WHERE account IS NOT NULL GROUP BY account) a;

-- In which of its own weeks was an account used? Week 0 is the first seven days after the sign-up.
CREATE VIEW code.used AS
SELECT DISTINCT a.account, a.cohort, extract(epoch FROM e.at - a.signed_at)::bigint / 604800 AS week
FROM code.account a JOIN code.person_event e USING (account)
WHERE e.name <> 'pay' AND e.at >= a.signed_at;

-- Every cohort with every week that is over for ALL of its accounts, also when nobody came.
CREATE VIEW code.retention AS
SELECT c.cohort, c.size, w AS week, count(u.account) AS active
FROM (SELECT cohort, count(*) AS size FROM code.account GROUP BY cohort) c
CROSS JOIN (SELECT max(day) + 1 AS today FROM code.person_event) t
CROSS JOIN LATERAL generate_series(0, (t.today - c.cohort - 7) / 7 - 1) AS w
LEFT JOIN code.used u ON u.cohort = c.cohort AND u.week = w
GROUP BY c.cohort, c.size, w;
```
:::

:::solution code/50_days.sql
```sql
-- Every day from the first event to the last, also the ones on which nothing happened.
CREATE VIEW code.calendar AS
SELECT day, day::timestamp AT TIME ZONE code.zone() AS starts,
       (day + 1)::timestamp AT TIME ZONE code.zone() AS ends
FROM (SELECT min(day) AS first, max(day) AS last FROM code.person_event) x
CROSS JOIN LATERAL (SELECT first + n AS day FROM generate_series(0, last - first) AS n) d;

CREATE VIEW report.days AS
SELECT c.day, to_char(c.day, 'Dy') AS wd,
       extract(epoch FROM c.ends - c.starts)::int / 3600 AS hours,
       count(e.key) AS events,
       count(DISTINCT e.visitor) AS browsers,
       count(*) FILTER (WHERE e.name = 'signup') AS signups,
       coalesce(sum(e.amount), 0) AS money
FROM code.calendar c LEFT JOIN code.person_event e USING (day)
GROUP BY c.day, c.starts, c.ends
ORDER BY c.day;
```
:::

:::solution code/70_totals.sql
```sql
-- Visits and people for each device, each channel, and all together. "all" is a name for "not split".
CREATE VIEW report.totals AS
SELECT CASE GROUPING(channel) WHEN 1 THEN 'all' ELSE channel END AS channel,
       CASE GROUPING(device) WHEN 1 THEN 'all' ELSE device END AS device,
       count(*) AS visits, count(DISTINCT person) AS people,
       round(avg(events), 2) AS events_per_visit,
       date_trunc('second', percentile_cont(0.5) WITHIN GROUP (ORDER BY ends - starts)) AS median_length
FROM code.visit
GROUP BY CUBE (channel, device)
ORDER BY GROUPING(channel), channel, GROUPING(device), device;

-- The old sign-up page and the new one, for people who came in November. Everybody who saw a page counts.
CREATE VIEW report.looks AS
SELECT CASE GROUPING(device) WHEN 1 THEN 'all' ELSE device END AS device, look, count(*) AS came,
       count(signed_up) AS signed_up, round(100.0 * count(signed_up) / count(*), 1) AS pct
FROM code.way
WHERE came >= '2026-11-01'::timestamp AT TIME ZONE code.zone()
GROUP BY GROUPING SETS ((device, look), (look))
ORDER BY GROUPING(device), device, look;

-- What if both pages had been shown to the same mix of phones and laptops?
CREATE VIEW report.looks_fair AS
SELECT look, round(sum(pct * share), 1) AS pct
FROM (SELECT device, look, 100.0 * count(signed_up) / count(*) AS pct,
             sum(count(*)) OVER (PARTITION BY device) / sum(count(*)) OVER () AS share
      FROM code.way
      WHERE came >= '2026-11-01'::timestamp AT TIME ZONE code.zone()
      GROUP BY device, look) x
GROUP BY look ORDER BY look;
```
:::

:::solution code/90_checks.sql
```sql
-- Things that must be equal, whatever the data is. A report that breaks one of them isn't sent.
CREATE VIEW code.promise AS
SELECT what, a, b, a IS NOT DISTINCT FROM b AS kept
FROM (VALUES
    ('every event of the log is in the reports',
        (SELECT count(*) FROM raw.event), (SELECT count(*) FROM code.person_event)),
    ('every event but the payments is in one visit',
        (SELECT count(*) FROM raw.event WHERE name <> 'pay'), (SELECT sum(events) FROM code.visit)),
    ('the days have all the money',
        (SELECT sum(amount) FROM raw.event), (SELECT nullif(sum(money), 0) FROM report.days)),
    ('everyone in the funnel came once',
        (SELECT count(DISTINCT person) FROM code.person_event), (SELECT count(*) FROM code.reached)),
    ('every account is in one cohort',
        (SELECT count(DISTINCT account) FROM raw.event),
        (SELECT coalesce(sum(size), 0) FROM (SELECT DISTINCT cohort, count(*) OVER (PARTITION BY cohort) AS size FROM code.account) c)),
    ('the visits of the channels add up to all',
        (SELECT coalesce(sum(visits), 0) FROM report.totals WHERE channel <> 'all' AND device <> 'all'),
        (SELECT visits FROM report.totals WHERE channel = 'all' AND device = 'all'))
) AS p (what, a, b);
```
:::

:::solution expected.txt
```text
== visits
    week    | visits | people | events | one_page_pct | median_length
------------+--------+--------+--------+--------------+---------------
 2026-08-31 |   2006 |   1401 |    3.0 |         35.5 | 00:01:28
 2026-09-07 |   3880 |   2541 |    3.1 |         33.0 | 00:01:48
 2026-09-14 |   4837 |   3150 |    3.2 |         32.0 | 00:01:53
 2026-09-21 |   5505 |   3578 |    3.3 |         29.8 | 00:02:15
 2026-09-28 |   5933 |   3926 |    3.3 |         31.0 | 00:02:05
 2026-10-05 |   5608 |   3856 |    3.3 |         30.8 | 00:02:09
 2026-10-12 |   7149 |   4565 |    3.4 |         28.6 | 00:02:21
 2026-10-19 |   7758 |   4893 |    3.4 |         27.7 | 00:02:27
 2026-10-26 |   7943 |   4962 |    3.4 |         27.6 | 00:02:33
 2026-11-02 |   8356 |   5237 |    3.5 |         27.4 | 00:02:29
 2026-11-09 |   8805 |   5510 |    3.5 |         26.4 | 00:02:30
 2026-11-16 |   9279 |   5835 |    3.6 |         25.0 | 00:02:44
 2026-11-23 |   9835 |   6217 |    3.6 |         25.6 | 00:02:42
 2026-11-30 |   1471 |   1343 |    3.6 |         23.6 | 00:02:54
(14 rows)

== totals
 channel | device | visits | people | events_per_visit | median_length
---------+--------+--------+--------+------------------+---------------
 ads     | laptop |  10092 |   4838 |             3.34 | 00:02:15
 ads     | phone  |  13855 |   7363 |             3.09 | 00:01:46
 ads     | all    |  23947 |  12066 |             3.20 | 00:01:57
 friend  | laptop |   6655 |   2505 |             3.82 | 00:03:08
 friend  | phone  |   7397 |   3689 |             3.31 | 00:02:11
 friend  | all    |  14052 |   6013 |             3.55 | 00:02:39
 letter  | laptop |   6533 |   2876 |             4.12 | 00:03:39
 letter  | phone  |   6114 |   3090 |             3.62 | 00:02:47
 letter  | all    |  12647 |   5732 |             3.88 | 00:03:18
 search  | laptop |  16675 |   7230 |             3.53 | 00:02:38
 search  | phone  |  21044 |  10778 |             3.17 | 00:01:53
 search  | all    |  37719 |  17716 |             3.33 | 00:02:15
 all     | laptop |  39955 |  16244 |             3.63 | 00:02:48
 all     | phone  |  48410 |  24252 |             3.23 | 00:02:01
 all     | all    |  88365 |  39758 |             3.41 | 00:02:24
(15 rows)

== channels
 channel | came  | signed_up_pct | uploaded_pct | paid_pct
---------+-------+---------------+--------------+----------
 friend  |  3521 |          18.5 |         13.0 |      4.9
 letter  |  2335 |          15.2 |          9.8 |      3.8
 search  | 10478 |          11.5 |          8.3 |      3.1
 ads     |  7177 |           7.1 |          5.1 |      2.1
(4 rows)

== funnel
   step    | people | pct_of_all | pct_of_step_before
-----------+--------+------------+--------------------
 came      |  23511 |      100.0 |
 signed up |   2720 |       11.6 |               11.6
 uploaded  |   1915 |        8.1 |               70.4
 paid      |    736 |        3.1 |               38.4
(4 rows)

== cohorts
   cohort   | size | w0  | w1 | w2 | w3 | w4 | w5 | w6 | w7 | w8 | w9
------------+------+-----+----+----+----+----+----+----+----+----+----
 2026-08-31 |  140 | 100 | 44 | 34 | 26 | 22 | 24 | 26 | 24 | 24 | 19
 2026-09-07 |  229 | 100 | 41 | 33 | 25 | 25 | 21 | 22 | 21 | 21 | 16
 2026-09-14 |  262 | 100 | 42 | 38 | 31 | 22 | 21 | 18 | 19 | 16 | 15
 2026-09-21 |  315 | 100 | 49 | 36 | 30 | 25 | 23 | 21 | 20 | 17 |
 2026-09-28 |  326 | 100 | 46 | 41 | 33 | 25 | 23 | 23 | 19 |    |
 2026-10-05 |  310 | 100 | 48 | 38 | 28 | 25 | 24 | 21 |    |    |
 2026-10-12 |  406 | 100 | 53 | 44 | 40 | 35 | 35 |    |    |    |
 2026-10-19 |  398 | 100 | 56 | 45 | 40 | 40 |    |    |    |    |
 2026-10-26 |  412 | 100 | 54 | 47 | 39 |    |    |    |    |    |
 2026-11-02 |  437 | 100 | 56 | 46 |    |    |    |    |    |    |
 2026-11-09 |  462 | 100 | 60 |    |    |    |    |    |    |    |
 2026-11-16 |  483 | 100 |    |    |    |    |    |    |    |    |
(12 rows)

== guide
 week | before | after | difference | give_or_take
------+--------+-------+------------+--------------
    0 |  100.0 | 100.0 |        0.0 |          0.0
    1 |   45.6 |  55.8 |       10.2 |          3.2
    2 |   37.2 |  45.6 |        8.4 |          3.4
    3 |   29.3 |  39.7 |       10.4 |          3.5
    4 |   24.2 |  37.8 |       13.6 |          4.0
    5 |   22.6 |  35.5 |       12.9 |          5.1
(6 rows)

== looks_fair
 look | pct
------+------
 new  | 13.6
 old  | 10.8
(2 rows)
```
:::

:::solution tests/test_days.sql
```sql
CREATE TEMP TABLE incoming (LIKE raw.event);
\copy incoming FROM 'data/morning.csv' WITH (FORMAT csv, HEADER match)
SELECT test.same('a line that comes twice counts once', code.take_in(), '10 lines, 9 new');
SELECT test.same('and loading the file again changes nothing', code.take_in(), '10 lines, 0 new');

CALL test.refresh();
SET LOCAL timezone = 'America/New_York';
SELECT test.same('the days don''t depend on who asks',
    (SELECT string_agg(concat_ws(' ', day, hours, events, browsers), ', ') FROM report.days),
    '2026-10-24 24 1 1, 2026-10-25 25 6 3, 2026-10-26 24 0 0, 2026-10-27 24 2 1');
```
:::

:::solution tests/test_totals.sql
```sql
CALL test.events(
    '2026-11-02 10:00 phone1 anna signup search phone',
    '2026-11-03 10:00 laptop1 anna login search laptop',
    '2026-11-03 10:00 phone2 - page ads phone');

SELECT test.same('Anna is one person with two devices',
    (SELECT string_agg(concat_ws(' ', channel, device, visits, people), ', ') FROM report.totals),
    'ads phone 1 1, ads all 1 1, search laptop 1 1, search phone 1 1, search all 2 1, all laptop 1 1, all phone 2 2, all all 3 2');
SELECT test.same('all promises are kept', (SELECT string_agg(what, ', ') FROM code.promise WHERE NOT kept), NULL);

-- An event that arrives after the refresh is in the log and not in the reports. Somebody has to notice.
INSERT INTO raw.event SELECT 'late', visitor, account, name, channel, device, look, amount, at, sent, received FROM raw.event LIMIT 1;
SELECT test.same('a broken promise is found', (SELECT string_agg(what, ', ') FROM code.promise WHERE NOT kept),
    'every event of the log is in the reports, every event but the payments is in one visit');
```
:::

:::solution tests/test_visits_twice.sql
```sql
-- The same rule once more, as a loop that a person would write, on a thousand random events.
INSERT INTO raw.event
SELECT 'r' || n, 'b' || v, CASE WHEN n % 7 = 0 THEN 'a' || v END, 'page', 'search', 'phone', 'old', NULL, t, t, t
FROM (SELECT n, ('x' || substr(md5('v' || n), 1, 4))::bit(16)::int % 12 AS v,
             '2026-10-01'::timestamptz + make_interval(mins => ('x' || substr(md5('t' || n), 1, 4))::bit(16)::int % 20000) AS t
      FROM generate_series(1, 1000) AS n) x;

CALL test.refresh();

CREATE FUNCTION pg_temp.by_hand() RETURNS TABLE (person text, starts timestamptz, ends timestamptz, events bigint) LANGUAGE plpgsql AS $$
DECLARE
    e record;
BEGIN
    FOR e IN SELECT p.person, p.at FROM code.person_event p ORDER BY p.person, p.at LOOP
        IF person IS DISTINCT FROM e.person OR e.at > ends + interval '30 minutes' THEN
            IF person IS NOT NULL THEN RETURN NEXT; END IF;
            person := e.person; starts := e.at; events := 0;
        END IF;
        ends := e.at; events := events + 1;
    END LOOP;
    RETURN NEXT;
END $$;

SELECT test.same('there are many visits', (SELECT count(*) > 300 FROM code.visit)::text, 'true');
SELECT test.same('the loop and the query agree',
    (SELECT count(*) FROM (SELECT person, starts, ends, events FROM code.visit) v
     FULL JOIN pg_temp.by_hand() h USING (person, starts, ends, events) WHERE v.person IS NULL OR h.person IS NULL)::text, '0');
```
:::

:::solution tests/tools.sql
```sql
CREATE SCHEMA test;

CREATE FUNCTION test.same(what text, got text, want text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    IF got IS DISTINCT FROM want THEN
        RAISE EXCEPTION '%: got %, want %', what, coalesce(got, 'NULL'), coalesce(want, 'NULL');
    END IF;
END $$;

-- The stored views, inside the transaction of the test.
CREATE PROCEDURE test.refresh() LANGUAGE plpgsql AS $$
BEGIN
    REFRESH MATERIALIZED VIEW code.person_event;
    REFRESH MATERIALIZED VIEW code.visit;
END $$;

-- A short way to write a small world: 'time browser account name', with - for "not signed in".
CREATE PROCEDURE test.events(VARIADIC lines text[]) LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO raw.event (key, visitor, account, name, channel, device, look, amount, at, sent, received)
    SELECT 't' || n || md5(l), w[3], nullif(w[4], '-'), w[5], coalesce(w[6], 'search'), coalesce(w[7], 'phone'), 'old',
           CASE w[5] WHEN 'pay' THEN 9 END, t, t, t
    FROM unnest(lines) WITH ORDINALITY AS x (l, n)
    CROSS JOIN LATERAL (SELECT regexp_split_to_array(l, ' +')) AS y (w)
    CROSS JOIN LATERAL (SELECT (w[1] || ' ' || w[2])::timestamp AT TIME ZONE code.zone()) AS z (t);
    CALL test.refresh();
END $$;
```
:::

:::solution trail
```bash
#!/usr/bin/env bash
# ./trail deploy | load data/morning.csv | make | refresh | nightly report.txt | show days | test
set -euo pipefail
cd "$(dirname "$0")"
export PGDATABASE=${PGDATABASE:-embertrail} PGOPTIONS='-c client_min_messages=warning'

sql() { psql -X -q -v ON_ERROR_STOP=1 "$@"; }
fail() { echo "trail: $*" >&2; exit 2; }

# tables/ holds data, so each file runs once. code/ holds only functions and views, so it's all built again.
deploy() {
    [ "$(sql -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname = '$PGDATABASE'")" = 1 ] ||
        createdb "$PGDATABASE"
    sql -c 'CREATE TABLE IF NOT EXISTS public.deployed (file text PRIMARY KEY, at timestamptz NOT NULL DEFAULT now())'
    local file steps=()
    for file in tables/*.sql; do
        if [ "$(sql -Atc "SELECT count(*) FROM public.deployed WHERE file = '$file'")" = 0 ]; then
            steps+=(-f "$file" -c "INSERT INTO public.deployed (file) VALUES ('$file')")
        fi
    done
    for file in code/*.sql; do steps+=(-f "$file"); done
    sql --single-transaction "${steps[@]}"
}

load() {
    [ -f "$1" ] || fail "there's no file $1"
    sql -At <<SQL
BEGIN;
CREATE TEMP TABLE incoming (LIKE raw.event);
\\copy incoming FROM '$1' WITH (FORMAT csv, HEADER match)
SELECT code.take_in();
COMMIT;
SQL
}

show() {
    [[ $1 =~ ^[a-z_]+$ ]] || fail "that's not a report"
    sql -c "TABLE report.$1"
}

refresh() {
    sql --single-transaction -c 'REFRESH MATERIALIZED VIEW CONCURRENTLY code.person_event' \
        -c 'REFRESH MATERIALIZED VIEW CONCURRENTLY code.visit'
    sql -c 'ANALYZE code.person_event' -c 'ANALYZE code.visit'
}

# Refresh, check the promises, and only then write the report. It ends with 1 if a promise is broken.
nightly() {
    refresh
    local broken report
    broken=$(sql -At -F ': ' -c "SELECT what, a || ' and ' || coalesce(b::text, 'nothing') FROM code.promise WHERE NOT kept")
    if [ -n "$broken" ]; then echo "$broken" >&2; exit 1; fi
    for report in visits totals channels funnel cohorts guide looks_fair; do
        echo "== $report"
        show "$report"
    done | sed 's/ *$//' > "$1.new"
    mv "$1.new" "$1"
    echo "wrote $1"
}

run_tests() {
    export PGDATABASE=${PGDATABASE}_test
    dropdb --if-exists "$PGDATABASE"
    deploy
    sql -f tests/tools.sql
    local file bad=0
    for file in tests/test_*.sql; do
        if sql -o /dev/null -c 'BEGIN' -f "$file" -c 'ROLLBACK'; then echo "ok   $file"; else echo "FAIL $file"; bad=1; fi
    done
    return $bad
}

case "${1:-}" in
    deploy)  deploy ;;
    load)    load "${2:?which file?}"; refresh ;;
    make)    sql -At -f make/autumn.sql; refresh ;;
    refresh) refresh ;;
    nightly) nightly "${2:?which file?}" ;;
    show)    show "${2:?which report?}" ;;
    test)    run_tests ;;
    *)       fail "use deploy, load FILE, make, refresh, nightly FILE, show REPORT or test" ;;
esac
```
:::

`check.sh` has to be executable: `chmod +x check.sh`.

## Self-check

> [!CHECK]
> - What does `GROUPING(device)` tell you that `device IS NULL` doesn't?
> - Why can't you add up people?
> - How can a page be better on every device and worse overall?
> - What does a promise find that a test doesn't, and the other way round?

## Checkpoint

That's level 1. You have a project that turns 300,000 clicks into answers, with tests for the rules and promises for the data. So far all the questions were about time. Level 2 is about connections: who can get where, and through whom.
