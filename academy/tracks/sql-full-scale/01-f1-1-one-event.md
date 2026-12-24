---
title: "F1.1: One event, one row, one day"
group: "Level 1: Solid (embertrail)"
summary: Take in a click log that arrives late, twice and with wrong clocks, and count its days so that everybody gets the same numbers.
decks: [sql]
labs: [bash-basics, linux-pipes-and-text]
tags: [sql, postgresql]
---
## What you'll build

Ember Vault is an invented web app for locking away small files. You can try it, sign up, and pay after two weeks. Its pages send an event for everything people do, and after three months there are 300,000 of them. The owner has simple questions. How many people come? Where do we lose them? Do they stay?

**embertrail** answers them in SQL. In this level it learns to see visits, funnels and cohorts. In this lesson it learns the thing everything else rests on, which is counting a day:

```text
$ ./trail make
305446 lines, 302440 new
$ ./trail show days | sed -n '1,2p; 36,41p; 55,59p'
    day     | wd  | hours | events | browsers | signups | money
------------+-----+-------+--------+----------+---------+--------
 2026-10-04 | Sun |    24 |   2874 |      811 |      51 |  54.00
 2026-10-05 | Mon |    24 |   3024 |      891 |      49 | 108.00
 2026-10-06 | Tue |    24 |   3185 |      890 |      49 | 117.00
 2026-10-07 | Wed |    24 |      0 |        0 |       0 |      0
 2026-10-08 | Thu |    24 |   3037 |      853 |      53 |  90.00
 2026-10-09 | Fri |    24 |   2937 |      863 |      39 |  81.00
 2026-10-23 | Fri |    24 |   3877 |     1065 |      60 | 171.00
 2026-10-24 | Sat |    24 |   3869 |     1048 |      53 | 117.00
 2026-10-25 | Sun |    25 |   4011 |     1052 |      56 |  90.00
 2026-10-26 | Mon |    24 |   3879 |     1037 |      56 | 117.00
 2026-10-27 | Tue |    24 |   4094 |     1078 |      57 | 225.00
```

Two lines are worth a second look. On 7 October nothing happened at all, and the report says so. And 25 October had 25 hours.

## What you'll learn

- Why an event needs **three** times, and how to repair a wrong clock with them
- Loading the same file twice without counting anything twice
- What a day is: time zones, summer time, and a calendar without holes
- Test data that's the same for everybody

You need PostgreSQL 16 or newer, `psql` and `bash`. [S0](/tracks/sql-foundations/s00-setup) shows how to install them; on Windows, use WSL. All output here comes from PostgreSQL 19, and the project is tested on 16 to 19.

## The plan

```text
raw.event        ->  code.event        ->  report.days
what was sent        one clock,            answers
never changed        one zone
```

Each part is a **schema**, a folder inside the database. Only `raw` has a table. `code` and `report` have views and functions, which store nothing. So you can change your mind about any rule and run `./trail deploy` again, and all of the past is counted the new way.

## Step 1: an event is a row that never changes

```sql
CREATE TABLE raw.event (
    key      text        PRIMARY KEY,      -- made by the browser, so sending twice does no harm
    visitor  text        NOT NULL,         -- the cookie of one browser
    account  text,                         -- only while someone is signed in
    name     text        NOT NULL CHECK (name IN ('page', 'signup', 'login', 'upload', 'pay')),
    channel  text        NOT NULL,         -- how the visit began: search, ads, friend or letter
    device   text        NOT NULL,         -- phone or laptop
    look     text        NOT NULL,         -- which sign-up page this browser gets: old or new
    amount   numeric(8,2),
    at       timestamptz NOT NULL,         -- when it happened, by the clock of the device
    sent     timestamptz NOT NULL,         -- when it was sent, by the same clock
    received timestamptz NOT NULL          -- when it arrived, by our clock
);
```

There's one row for each thing that happened. Nobody updates these rows. A visitor who signs up doesn't change an old row, they add a new one.

`key` is made in the browser, before the event is sent. That sounds like a detail, but it decides whether your numbers can be right. On a bad connection, a phone sends an event, gets no answer, and sends it again. Without a key you can't tell a page that was read twice from an event that was sent twice.

```sql
-- Move the lines from "incoming" into the log. What we already have is left alone.
CREATE FUNCTION code.take_in() RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    lines bigint; fresh bigint;
BEGIN
    SELECT count(*) INTO lines FROM incoming;
    INSERT INTO raw.event SELECT * FROM incoming ON CONFLICT (key) DO NOTHING;
    GET DIAGNOSTICS fresh = ROW_COUNT;
    RETURN format('%s lines, %s new', lines, fresh);
END $$;
```

`ON CONFLICT (key) DO NOTHING` skips what we have. Now you can load a file twice, or two files that overlap, and the result is the same. Here's a small file with ten lines, and one of them comes twice:

```text
$ PGDATABASE=embertrail_small ./trail deploy
$ PGDATABASE=embertrail_small ./trail load data/morning.csv
10 lines, 9 new
$ PGDATABASE=embertrail_small ./trail load data/morning.csv
10 lines, 0 new
```

## Step 2: three times, one truth

Look at two of those lines:

```text
$ grep -E '^(m05|m07)' data/morning.csv
m05,b-cleo-phone,,page,friend,phone,old,,2019-12-31 23:10:00Z,2019-12-31 23:10:02Z,2026-10-25 09:15:30Z
m07,b-anna-phone,,page,search,phone,old,,2026-10-25 22:40:00Z,2026-10-26 06:05:00Z,2026-10-26 06:05:00Z
```

`m05` says it happened in 2019. That phone lost its clock when its battery ran out. `m07` happened on Sunday night and arrived on Monday morning, because Anna was on a train.

If you believe the device, Cleo's visit is seven years old. If you believe the server, Anna came on Monday. Both are wrong. But the device sends **two** times with its own clock: when it happened, and when it sent the event. The difference between them is right even when the clock isn't:

```text
at + (received - sent)

m05   23:10:00 + (09:15:30 - 23:10:02)  =  25 October, 09:15:28
m07   22:40:00 + (06:05:00 - 06:05:00)  =  25 October, 22:40:00
```

`received - sent` is how wrong the device's clock is, plus the short time on the network. In SQL it's one line, and `LATERAL` gives the result a name that the rest of the query can use:

```sql
-- The log with one clock (ours) and the day in our zone.
CREATE VIEW code.event AS
SELECT key, visitor, account, name, channel, device, look, amount, t.at,
       (t.at AT TIME ZONE code.zone())::date AS day
FROM raw.event e
CROSS JOIN LATERAL (SELECT e.at + (e.received - e.sent) AS at) t;
```

> [!NOTE]
> This can't help when the clock is changed **between** the event and the sending. It's rare, and you'd see it as an event from the future. The first practice task looks for those.

## Break it: whose day is it?

"How many events on 25 October?" You'd write this:

```sql
SELECT at::date AS day, count(*) FROM code.event GROUP BY 1 ORDER BY 1;
```

Two people run it on the ten lines of the small file. One sits in Berlin, and the other one in New York:

```text
    day     | count
------------+-------
 2026-10-24 |     1
 2026-10-25 |     6
 2026-10-27 |     2
(3 rows)

    day     | count
------------+-------
 2026-10-24 |     4
 2026-10-25 |     3
 2026-10-27 |     2
(3 rows)
```

There's no error and no warning, and the numbers are different. A `timestamptz` is a moment. It has no day until you say where. If you don't say it, PostgreSQL takes the time zone of the **session**, and that depends on who's asking.

So the zone is a decision of the project, and it's written down once:

```sql
-- The place whose midnight ends the day in our reports.
CREATE FUNCTION code.zone() RETURNS text LANGUAGE sql IMMUTABLE AS $$ SELECT 'Europe/Berlin' $$;
```

`(at AT TIME ZONE code.zone())::date` first turns the moment into what a clock on the wall in Berlin shows, and then takes the date of that. It gives the same answer to everybody.

## Step 3: a calendar without holes

`GROUP BY` can only make groups from rows that exist. A day without events has no rows, so it has no line. Somebody who reads the report sees 6 October and then 8 October, and doesn't notice anything. The worst day of the autumn is the one that's missing.

The days have to come from somewhere else:

```sql
-- Every day from the first event to the last, also the ones on which nothing happened.
CREATE VIEW code.calendar AS
SELECT day, day::timestamp AT TIME ZONE code.zone() AS starts,
       (day + 1)::timestamp AT TIME ZONE code.zone() AS ends
FROM (SELECT min(day) AS first, max(day) AS last FROM code.event) x
CROSS JOIN LATERAL (SELECT first + n AS day FROM generate_series(0, last - first) AS n) d;

CREATE VIEW report.days AS
SELECT c.day, to_char(c.day, 'Dy') AS wd,
       extract(epoch FROM c.ends - c.starts)::int / 3600 AS hours,
       count(e.key) AS events,
       count(DISTINCT e.visitor) AS browsers,
       count(*) FILTER (WHERE e.name = 'signup') AS signups,
       coalesce(sum(e.amount), 0) AS money
FROM code.calendar c LEFT JOIN code.event e USING (day)
GROUP BY c.day, c.starts, c.ends
ORDER BY c.day;
```

- `generate_series` makes the numbers from 0 to the last day, and `first + n` is a date. Counting in days avoids all trouble with hours.
- `day::timestamp AT TIME ZONE code.zone()` goes the other way: "midnight on the wall in Berlin" becomes a moment. The distance between two midnights is 24 hours on most days, 23 on one Sunday in March, and 25 on one in October.
- `count(e.key)` counts events. `count(*)` would count the row that `LEFT JOIN` makes for an empty day, so 7 October would have one event.

Why show the hours? On 25 October there's more of everything, because there's more day. If you compare Sundays, you have to know that.

> [!PITFALL]
> `day * 24 hours` isn't the same as a number of days. `starts + interval '24 hours'` on 25 October is 11 p.m. on the same day. Add days to a `date`, and turn it into a moment as the last step.

## Step 4: an autumn that's the same for everybody

You need a lot of events to learn on, and you need to know what's right. `make/autumn.sql` invents 40,000 people. It should look like chance, but `random()` gives you other numbers than me. So the dice are made of text:

```sql
CREATE FUNCTION pg_temp.dice(what text) RETURNS double precision LANGUAGE sql IMMUTABLE AS $$
    SELECT ('x' || substr(md5(what), 1, 8))::bit(32)::bigint / 4294967296.0::double precision
$$;
```

`md5` turns any text into 32 hexadecimal digits that look random and never change. Eight of them are a number between 0 and 4,294,967,295, and we divide it so that it's between 0 and 1. `dice('signs17')` decides whether person 17 signs up, today, tomorrow, and on your computer.

There's a second reason to invent data. We've hidden things in it: a lost day, a change on 12 October that made people stay, and a new page whose numbers look worse than they are. In the next lessons you'll find them. With real data you'd never know whether a query found the truth, or just something.

## Step 5: tests

Each test file runs in a second database, inside `BEGIN` and `ROLLBACK`, so tests can't disturb each other or your data. The whole test tool is one function that compares two texts and complains.

```sql
CREATE TEMP TABLE incoming (LIKE raw.event);
\copy incoming FROM 'data/morning.csv' WITH (FORMAT csv, HEADER match)
SELECT test.same('a line that comes twice counts once', code.take_in(), '10 lines, 9 new');
SELECT test.same('and loading the file again changes nothing', code.take_in(), '10 lines, 0 new');

SET LOCAL timezone = 'America/New_York';
SELECT test.same('the days don''t depend on who asks',
    (SELECT string_agg(concat_ws(' ', day, hours, events, browsers), ', ') FROM report.days),
    '2026-10-24 24 1 1, 2026-10-25 25 6 3, 2026-10-26 24 0 0, 2026-10-27 24 2 1');
```

`SET LOCAL timezone` is the important line. A test on your own computer always runs in your own zone, so it would never find the mistake from above. This one asks from New York on purpose.

```text
$ ./trail test
ok   tests/test_days.sql
```

## Practice

**1.** Look for events from the future: ones where our corrected time is later than the time at which they arrived. Then think of a reason why there can't be any in this formula, unless `at` is later than `sent`.

:::solution
```sql
SELECT count(*) FROM raw.event WHERE at + (received - sent) > received;
```

The condition is the same as `at > sent`: something was sent before it happened. That's only possible if the clock was set back in between. In our data there are none. In real data you'd put such events aside and count them.
:::

**2.** Which hour of the day has the most events? And how many events are there between 2 and 3 in the morning on 25 October, compared with other nights?

:::hint
`extract(hour FROM at AT TIME ZONE code.zone())`
:::

:::solution
```sql
SELECT extract(hour FROM at AT TIME ZONE code.zone()) AS hour, count(*)
FROM code.event GROUP BY 1 ORDER BY 2 DESC LIMIT 3;

SELECT day, count(*) FROM code.event
WHERE extract(hour FROM at AT TIME ZONE code.zone()) = 2 AND day BETWEEN '2026-10-23' AND '2026-10-27'
GROUP BY 1 ORDER BY 1;
```

```text
 hour | count
------+-------
   20 | 15664
   17 | 15324
   21 | 15231
(3 rows)

    day     | count
------------+-------
 2026-10-23 |   102
 2026-10-24 |    80
 2026-10-25 |   171
 2026-10-26 |   105
 2026-10-27 |   124
(5 rows)
```

On that Sunday the clock on the wall shows 2 o'clock twice, and events from both hours land in the same group. That's why this night has so many more than the others.
:::

**3.** The owner moves to Lisbon and wants the reports for that zone. What do you change, and what happens to the numbers of September?

:::answer
One line, in `code.zone()`, and then `./trail deploy`. The numbers of September change too, because an event at half past midnight in Berlin belongs to the day before in Lisbon. That's right, but tell people before they compare the new report with an old one.
:::

## The files

Make a folder `embertrail` with `tables`, `code`, `tests`, `make` and `data` in it. Run `chmod +x trail` once.

:::solution code/00_schemas.sql
```sql
-- Everything in these two schemas is built again by each deploy. Tables never go in here.
DROP SCHEMA IF EXISTS code, report CASCADE;
CREATE SCHEMA code;
CREATE SCHEMA report;
```
:::

:::solution code/10_events.sql
```sql
-- The place whose midnight ends the day in our reports.
CREATE FUNCTION code.zone() RETURNS text LANGUAGE sql IMMUTABLE AS $$ SELECT 'Europe/Berlin' $$;

-- Move the lines from "incoming" into the log. What we already have is left alone.
CREATE FUNCTION code.take_in() RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    lines bigint; fresh bigint;
BEGIN
    SELECT count(*) INTO lines FROM incoming;
    INSERT INTO raw.event SELECT * FROM incoming ON CONFLICT (key) DO NOTHING;
    GET DIAGNOSTICS fresh = ROW_COUNT;
    RETURN format('%s lines, %s new', lines, fresh);
END $$;

-- The log with one clock (ours) and the day in our zone.
CREATE VIEW code.event AS
SELECT key, visitor, account, name, channel, device, look, amount, t.at,
       (t.at AT TIME ZONE code.zone())::date AS day
FROM raw.event e
CROSS JOIN LATERAL (SELECT e.at + (e.received - e.sent) AS at) t;
```
:::

:::solution code/50_days.sql
```sql
-- Every day from the first event to the last, also the ones on which nothing happened.
CREATE VIEW code.calendar AS
SELECT day, day::timestamp AT TIME ZONE code.zone() AS starts,
       (day + 1)::timestamp AT TIME ZONE code.zone() AS ends
FROM (SELECT min(day) AS first, max(day) AS last FROM code.event) x
CROSS JOIN LATERAL (SELECT first + n AS day FROM generate_series(0, last - first) AS n) d;

CREATE VIEW report.days AS
SELECT c.day, to_char(c.day, 'Dy') AS wd,
       extract(epoch FROM c.ends - c.starts)::int / 3600 AS hours,
       count(e.key) AS events,
       count(DISTINCT e.visitor) AS browsers,
       count(*) FILTER (WHERE e.name = 'signup') AS signups,
       coalesce(sum(e.amount), 0) AS money
FROM code.calendar c LEFT JOIN code.event e USING (day)
GROUP BY c.day, c.starts, c.ends
ORDER BY c.day;
```
:::

:::solution data/morning.csv
```text
key,visitor,account,name,channel,device,look,amount,at,sent,received
m01,b-anna-phone,,page,search,phone,old,,2026-10-24 21:58:10Z,2026-10-24 21:58:11Z,2026-10-24 21:58:11Z
m02,b-anna-phone,,page,search,phone,old,,2026-10-24 22:03:40Z,2026-10-24 22:03:41Z,2026-10-24 22:03:41Z
m03,b-ben-laptop,,page,ads,laptop,old,,2026-10-25 00:30:00Z,2026-10-25 00:30:01Z,2026-10-25 00:30:01Z
m04,b-ben-laptop,,page,ads,laptop,old,,2026-10-25 01:30:00Z,2026-10-25 01:30:01Z,2026-10-25 01:30:01Z
m04,b-ben-laptop,,page,ads,laptop,old,,2026-10-25 01:30:00Z,2026-10-25 01:30:01Z,2026-10-25 01:30:01Z
m05,b-cleo-phone,,page,friend,phone,old,,2019-12-31 23:10:00Z,2019-12-31 23:10:02Z,2026-10-25 09:15:30Z
m06,b-cleo-phone,a-cleo,signup,friend,phone,old,,2019-12-31 23:14:00Z,2019-12-31 23:14:02Z,2026-10-25 09:19:30Z
m07,b-anna-phone,,page,search,phone,old,,2026-10-25 22:40:00Z,2026-10-26 06:05:00Z,2026-10-26 06:05:00Z
m08,b-anna-laptop,,page,search,laptop,old,,2026-10-27 17:00:00Z,2026-10-27 17:00:01Z,2026-10-27 17:00:01Z
m09,b-anna-laptop,a-anna,signup,search,laptop,old,,2026-10-27 17:04:00Z,2026-10-27 17:04:01Z,2026-10-27 17:04:01Z
```
:::

:::solution make/autumn.sql
```sql
-- Three months of an invented web app: 1 September to 30 November 2026.
-- All "chance" comes from md5, so everybody who runs this gets exactly the same events.
\set ON_ERROR_STOP on
BEGIN;
SET LOCAL jit = off;

-- A number from 0 to 1 that depends only on the text.
CREATE FUNCTION pg_temp.dice(what text) RETURNS double precision LANGUAGE sql IMMUTABLE AS $$
    SELECT ('x' || substr(md5(what), 1, 8))::bit(32)::bigint / 4294967296.0::double precision
$$;
-- Waiting times: many short ones, a few long ones, with this average.
CREATE FUNCTION pg_temp.wait(what text, average double precision) RETURNS double precision LANGUAGE sql IMMUTABLE AS $$
    SELECT -average * ln(1 - pg_temp.dice(what))
$$;

-- 40,000 people. Each one has a first day, a way in, a device, and a chance to sign up.
CREATE TEMP TABLE person AS
SELECT i, first_at, channel, device, look,
       pg_temp.dice('signs' || i) < CASE device WHEN 'laptop' THEN 0.20 ELSE 0.065 END
           * CASE look WHEN 'new' THEN 1.25 ELSE 1 END
           * CASE channel WHEN 'friend' THEN 1.6 WHEN 'letter' THEN 1.3 WHEN 'ads' THEN 0.6 ELSE 1 END AS signs,
       pg_temp.dice('keen' || i) AS keen
FROM (SELECT i, channel, device, first_at,
             CASE WHEN first_at >= '2026-11-01 00:00+01'
                   AND pg_temp.dice('look' || i) < CASE device WHEN 'phone' THEN 0.8 ELSE 0.2 END
                  THEN 'new' ELSE 'old' END AS look
      FROM (SELECT i,
                   '2026-09-01 00:00+02'::timestamptz + make_interval(days => floor(91 * power(pg_temp.dice('day' || i), 0.8))::int,
                       secs => floor(86400 * (0.30 + 0.68 * pg_temp.dice('time' || i)))) AS first_at,
                   CASE WHEN c < 0.45 THEN 'search' WHEN c < 0.75 THEN 'ads' WHEN c < 0.90 THEN 'friend' ELSE 'letter' END AS channel,
                   CASE WHEN pg_temp.dice('device' || i) < 0.6 THEN 'phone' ELSE 'laptop' END AS device
            FROM (SELECT i, pg_temp.dice('channel' || i) AS c FROM generate_series(1, 40000) AS i) a) b) c;

-- Their visits. Before the sign-up: one to four, a few days apart. The sign-up is in the last of them.
CREATE TEMP TABLE visit AS
SELECT i, n, first_at + make_interval(secs => floor(sum(CASE WHEN n > 1 THEN 3600 * 3 + pg_temp.wait('gap' || i || '/' || n, 160000) ELSE 0 END)
           OVER (PARTITION BY i ORDER BY n))) AS starts,
       signs AND n = visits AS signup, NULL::int AS week, false AS other_device
FROM (SELECT *, 1 + floor(4 * power(pg_temp.dice('visits' || i), 2.5))::int AS visits FROM person) p
CROSS JOIN LATERAL generate_series(1, visits) AS n;

-- After the sign-up: up to three visits in each week in which the account is still used.
-- Since Monday, 12 October, new accounts see a guide, and more of them stay.
INSERT INTO visit
SELECT i, 100 * (week + 1) + n,
       starts + make_interval(secs => 3600 * 5 + floor(86400 * 6.6 * pg_temp.dice('again' || i || '/' || week || '/' || n)) + 604800 * week),
       false, week, pg_temp.dice('second' || i) < 0.25 AND pg_temp.dice('which' || i || '/' || week || '/' || n) < 0.5
FROM (SELECT v.i, v.starts, p.keen, v.starts >= '2026-10-12 00:00+02' AS guide FROM visit v JOIN person p USING (i) WHERE v.signup) s
CROSS JOIN generate_series(0, 12) AS week
CROSS JOIN generate_series(1, 3) AS n
WHERE keen < CASE WHEN guide THEN 0.40 + 0.45 * exp(-week / 2.0) ELSE 0.22 + 0.55 * exp(-week / 2.0) END
  AND pg_temp.dice('week' || i || '/' || week) < 0.9
  AND pg_temp.dice('comes' || i || '/' || week || '/' || n) < 0.55;

-- The events of each visit.
CREATE TEMP TABLE made AS
SELECT v.i, v.n, k, v.signup, v.week, v.other_device,
       v.starts + make_interval(secs => floor(sum(CASE WHEN k > 1 THEN 4 + pg_temp.wait('pause' || v.i || '/' || v.n || '/' || k,
           CASE WHEN pg_temp.dice('long' || v.i || '/' || v.n || '/' || k) < 0.08 THEN 600 ELSE 75 END) ELSE 0 END) OVER (PARTITION BY v.i, v.n ORDER BY k))) AS at,
       CASE
           WHEN v.signup AND k = pages THEN 'signup'
           WHEN v.other_device AND k = 2 THEN 'login'
           WHEN v.week IS NOT NULL AND k > 2 AND pg_temp.dice('up' || v.i || '/' || v.n || '/' || k) < 0.35 THEN 'upload'
           WHEN v.week IS NULL AND k = 3 AND pg_temp.dice('demo' || v.i || '/' || v.n) < 0.25 THEN 'upload'
           ELSE 'page' END AS name
FROM visit v
CROSS JOIN LATERAL (SELECT CASE WHEN v.signup OR v.week IS NOT NULL THEN 3 ELSE 1 END + floor(7 * power(pg_temp.dice('pages' || v.i || '/' || v.n), 2))::int AS pages) p
CROSS JOIN LATERAL generate_series(1, pages) AS k;

-- Whoever is still there after two weeks may pay, and then every 30 days.
INSERT INTO made
SELECT i, 9000 + month, 1, false, 2, false, max(at) FILTER (WHERE week = 0) + make_interval(days => 14 + 30 * month, secs => i % 40000), 'pay'
FROM made JOIN person p USING (i) CROSS JOIN generate_series(0, 2) AS month
WHERE pg_temp.dice('pays' || i) < 0.7
GROUP BY i, month
HAVING max(week) >= 2 + 4 * month AND bool_or(week = 0);

-- And now the way in which it reaches us: late, twice, and with wrong clocks.
CREATE TEMP TABLE incoming (LIKE raw.event);
INSERT INTO incoming
SELECT 'e' || substr(md5(i || '/' || n || '/' || k), 1, 12) AS key,
       'b' || substr(md5('browser' || i || CASE WHEN other_device THEN '+' ELSE '' END), 1, 8) AS visitor,
       CASE WHEN name = 'signup' OR (week IS NOT NULL AND NOT (other_device AND k = 1)) THEN 'a' || lpad(i::text, 5, '0') END AS account,
       name, CASE WHEN week IS NULL THEN channel ELSE CASE WHEN pg_temp.dice('via' || i || '/' || n) < 0.2 THEN 'letter' ELSE channel END END,
       CASE WHEN other_device THEN CASE device WHEN 'phone' THEN 'laptop' ELSE 'phone' END ELSE device END,
       look, CASE WHEN name = 'pay' THEN 9 END,
       at + off, at + off + late, at + late
FROM made JOIN person p USING (i)
CROSS JOIN LATERAL (SELECT
    CASE WHEN pg_temp.dice('clock' || i) < 0.01 THEN interval '-3 hours' - i * interval '1 minute'
         WHEN pg_temp.dice('clock' || i) < 0.02 THEN interval '47 minutes' ELSE interval '0' END AS off,
    CASE WHEN pg_temp.dice('late' || i || '/' || n) < 0.03 THEN interval '5 hours' ELSE interval '1 second' END AS late) c
WHERE at < '2026-12-01 00:00+01'
  -- On 7 October the certificate of the site had run out, and nobody could open it.
  AND NOT (at >= '2026-10-07 00:00+02' AND at < '2026-10-08 00:00+02')
ORDER BY at + late, 1;
INSERT INTO incoming SELECT * FROM incoming WHERE pg_temp.dice('twice' || key) < 0.01;

TRUNCATE raw.event;
SELECT code.take_in();
COMMIT;
VACUUM ANALYZE raw.event;
```
:::

:::solution tables/001_events.sql
```sql
-- What the browsers sent, one row for each event, never changed afterwards.
CREATE SCHEMA raw;

CREATE TABLE raw.event (
    key      text        PRIMARY KEY,      -- made by the browser, so sending twice does no harm
    visitor  text        NOT NULL,         -- the cookie of one browser
    account  text,                         -- only while someone is signed in
    name     text        NOT NULL CHECK (name IN ('page', 'signup', 'login', 'upload', 'pay')),
    channel  text        NOT NULL,         -- how the visit began: search, ads, friend or letter
    device   text        NOT NULL,         -- phone or laptop
    look     text        NOT NULL,         -- which sign-up page this browser gets: old or new
    amount   numeric(8,2),
    at       timestamptz NOT NULL,         -- when it happened, by the clock of the device
    sent     timestamptz NOT NULL,         -- when it was sent, by the same clock
    received timestamptz NOT NULL          -- when it arrived, by our clock
);
```
:::

:::solution tests/test_days.sql
```sql
CREATE TEMP TABLE incoming (LIKE raw.event);
\copy incoming FROM 'data/morning.csv' WITH (FORMAT csv, HEADER match)
SELECT test.same('a line that comes twice counts once', code.take_in(), '10 lines, 9 new');
SELECT test.same('and loading the file again changes nothing', code.take_in(), '10 lines, 0 new');

SET LOCAL timezone = 'America/New_York';
SELECT test.same('the days don''t depend on who asks',
    (SELECT string_agg(concat_ws(' ', day, hours, events, browsers), ', ') FROM report.days),
    '2026-10-24 24 1 1, 2026-10-25 25 6 3, 2026-10-26 24 0 0, 2026-10-27 24 2 1');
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

-- A short way to write a small world: 'time browser account name', with - for "not signed in".
CREATE PROCEDURE test.events(VARIADIC lines text[]) LANGUAGE sql AS $$
    INSERT INTO raw.event (key, visitor, account, name, channel, device, look, amount, at, sent, received)
    SELECT 't' || n || md5(l), w[3], nullif(w[4], '-'), w[5], coalesce(w[6], 'search'), coalesce(w[7], 'phone'), 'old',
           CASE w[5] WHEN 'pay' THEN 9 END, t, t, t
    FROM unnest(lines) WITH ORDINALITY AS x (l, n)
    CROSS JOIN LATERAL (SELECT regexp_split_to_array(l, ' +')) AS y (w)
    CROSS JOIN LATERAL (SELECT (w[1] || ' ' || w[2])::timestamp AT TIME ZONE code.zone()) AS z (t);
$$;
```
:::

:::solution trail
```bash
#!/usr/bin/env bash
# ./trail deploy | load data/morning.csv | make | show days | test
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
    deploy) deploy ;;
    load)   load "${2:?which file?}" ;;
    make)   sql -At -f make/autumn.sql ;;
    show)   show "${2:?which report?}" ;;
    test)   run_tests ;;
    *)      fail "use deploy, load FILE, make, show REPORT or test" ;;
esac
```
:::

If your server needs a name and a password, set `PGHOST`, `PGUSER` and `PGPASSWORD`, as [S0](/tracks/sql-foundations/s00-setup) shows.

## Self-check

> [!CHECK]
> - What does `received - sent` tell you?
> - Why can `at::date` give two people different answers?
> - Why does a day without events disappear from a `GROUP BY`?
> - What would `count(*)` say about 7 October?

## Checkpoint

You have a log you can trust, and days that everybody counts the same way. But an event isn't a person, and neither is a cookie. Next: [F1.2: Visits and the people behind them](/tracks/sql-full-scale/f1-2-visits).
