---
title: "F1.2: Visits and the people behind them"
group: "Level 1: Solid (embertrail)"
summary: Turn single clicks into visits with window functions, find out which browsers belong to one person, and prove the result with a second method.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

An event says "somebody opened a page". Nobody wants to know that. The owner wants to know how many **visits** there were, how long people stayed, and how many left after one page:

```text
$ ./trail show visits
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
```

No event says "a visit begins here". You have to find the visits in the pauses between the clicks.

## What you'll learn

- **Gaps and islands**: the pattern behind visits, streaks, outages and working hours
- `lag`, and a running count that numbers groups
- Filling a hole with the next or the last known value
- Choosing a limit with data, and testing a clever query with a simple loop

## Break it: one visit per hour

The first idea is often this one: whatever a browser does within one hour is one visit.

```sql
SELECT count(*) AS visits
FROM (SELECT DISTINCT visitor, date_trunc('hour', at) FROM code.event) x;

SELECT to_char(at AT TIME ZONE code.zone(), 'HH24:MI') AS clock, date_trunc('hour', at) AS bucket
FROM code.event
WHERE visitor = (SELECT visitor FROM code.event WHERE account IS NULL GROUP BY visitor
                 HAVING count(*) = 5 AND max(at) - min(at) < interval '8 minutes'
                    AND count(DISTINCT date_trunc('hour', at)) = 2 ORDER BY visitor LIMIT 1)
ORDER BY at;
```

```text
 visits
--------
  95938
(1 row)

 clock |         bucket
-------+------------------------
 21:58 | 2026-11-13 20:00:00+00
 21:59 | 2026-11-13 20:00:00+00
 21:59 | 2026-11-13 20:00:00+00
 22:00 | 2026-11-13 21:00:00+00
 22:01 | 2026-11-13 21:00:00+00
(5 rows)
```

This person stayed for a few minutes, and the full hour struck in the middle. That makes two visits out of one. The other mistake is there too: a visit at 9:01 and another one at 9:58 count as one.

A bucket has fixed borders, and people don't know about them. So we don't ask "in which hour was it?" We ask "**how long was the pause before it?**"

## Step 1: who is it?

First we need to know whose clicks they are, because a pause is a pause of one person. There are three cases:

- Someone is signed in. Then the event has the account.
- Someone looked around first and signed up ten minutes later. The first events have no account, but they're from the same browser, and we know who it was.
- Someone never signs up. Then the browser is all we know.

The second case needs "the next account that appears in this browser". PostgreSQL 19 can say that directly, with `lead(account) IGNORE NULLS`. Older versions can't, and there's a trick that works everywhere and is good to know:

```sql
SELECT to_char(at, 'HH24:MI') AS clock, account, count(account) OVER w AS to_come
FROM (VALUES ('09:00'::time, NULL), ('09:05', 'anna'), ('09:10', NULL), ('09:20', NULL), ('09:25', 'ben')) AS e (at, account)
WINDOW w AS (ORDER BY at DESC)
ORDER BY at;
```

```text
 clock | account | to_come
-------+---------+---------
 09:00 |         |       2
 09:05 | anna    |       2
 09:10 |         |       1
 09:20 |         |       1
 09:25 | ben     |       1
(5 rows)
```

`count(account)` counts only rows that have an account. Counted from the end, the number goes up exactly where an account appears. So every row without one gets the same number as the **next** row that has one. Now they're a group, and `max(account)` over that group fills the holes.

```sql
-- Who did it? The account, if someone was signed in. If not, the next account that signs in on
-- the same browser. If there's none, the one before. And if nobody ever signs in: the browser.
CREATE VIEW code.person_event AS
SELECT key, visitor, coalesce(account, max(account) OVER later, max(account) OVER earlier, visitor) AS person,
       account, name, channel, device, look, amount, at, day
FROM (SELECT *, count(account) OVER (PARTITION BY visitor ORDER BY at DESC, key DESC) AS to_come,
                count(account) OVER (PARTITION BY visitor ORDER BY at, key) AS so_far
      FROM code.event) e
WINDOW later AS (PARTITION BY visitor, to_come), earlier AS (PARTITION BY visitor, so_far);
```

Read the `coalesce` as a list of preferences: my own account, the next one, the last one, the browser. On a computer in a library, Ben signs in, then Cleo looks around and signs in. Her first clicks belong to her and not to Ben, because the next account comes before the last one.

```sql
SELECT count(DISTINCT visitor) AS browsers, count(DISTINCT person) AS people,
       count(*) FILTER (WHERE account IS NULL AND person <> visitor) AS events_we_could_name
FROM code.person_event;
```

```text
 browsers | people | events_we_could_name
----------+--------+----------------------
    40498 |  39758 |                30963
(1 row)
```

```text
$ sed -n 's/^    \(.2026-10-02 12.*library.*\)/\1/p' tests/test_visits.sql
'2026-10-02 12:00 library ben login',    -- two people, one after the other, at one computer
'2026-10-02 12:10 library - page',
'2026-10-02 12:20 library cleo login',
'2026-10-02 12:30 library - page',
```

> [!NOTE]
> This joins what somebody did before they signed up with their account. In many countries you have to tell people about it, or even ask them first. It's a question for the owner, and not for the person who writes the query.

## Step 2: the pause before each event

```sql
-- Each event with the time since the one before. A payment is made by the bank at night, not by a person.
CREATE VIEW code.step AS
SELECT *, at - lag(at) OVER (PARTITION BY person ORDER BY at, key) AS since
FROM code.person_event
WHERE name <> 'pay';
```

`lag(at)` is the time of the row before, for the same person. It's NULL for the first one. The `key` in the `ORDER BY` decides when two events have the same time. Without it, PostgreSQL may choose a different order each time, and your numbers change by one or two from day to day. Nobody ever finds out why.

And there's a `WHERE`. A payment is an event of the account, but the bank makes it at night. If you leave it in, every paying customer gets a visit of zero seconds each month. **Ask of each kind of event whether a person did it.**

## Step 3: islands

A visit starts where there's no pause before, or a long one. Count these starts from the top down, and every row knows the number of its visit:

```sql
SELECT to_char(at AT TIME ZONE code.zone(), 'Dy HH24:MI:SS') AS at, since, since IS NULL OR since > code.pause() AS starts,
       count(*) FILTER (WHERE since IS NULL OR since > code.pause()) OVER (ORDER BY at, key) AS nr
FROM code.step
WHERE person = (SELECT person FROM code.visit WHERE person LIKE 'b%' GROUP BY person
                HAVING sum(events) = 6 AND count(*) = 3 ORDER BY person LIMIT 1)
ORDER BY code.step.at;
```

```text
      at      |      since      | starts | nr
--------------+-----------------+--------+----
 Wed 20:15:38 |                 | t      |  1
 Wed 20:16:59 | 00:01:21        | f      |  1
 Wed 14:20:43 | 6 days 19:03:44 | t      |  2
 Fri 07:32:52 | 1 day 17:12:09  | t      |  3
 Fri 07:37:52 | 00:05:00        | f      |  3
 Fri 07:56:25 | 00:18:33        | f      |  3
(6 rows)
```

`count(*) FILTER (...) OVER (ORDER BY ...)` is a running count. It goes up by one at each start and stays the same in between. That number is all you need for `GROUP BY`:

```sql
CREATE VIEW code.visit AS
SELECT person, nr, min(at) AS starts, max(at) AS ends, count(*) AS events,
       (array_agg(channel ORDER BY at, key))[1] AS channel,
       (array_agg(device ORDER BY at, key))[1] AS device,
       (min(at) AT TIME ZONE code.zone())::date AS day
FROM (SELECT *, count(*) FILTER (WHERE since IS NULL OR since > code.pause())
                    OVER (PARTITION BY person ORDER BY at, key) AS nr
      FROM code.step) s
GROUP BY person, nr;
```

This pattern is called **gaps and islands**, and you'll need it again and again. Failed logins with less than a minute between them are one attack. Measurements above 90 degrees without a gap are one overheating. Only the condition for a start changes.

`(array_agg(channel ORDER BY at, key))[1]` is the channel of the **first** event. The first page decides how a visit began. And a visit belongs to the day on which it started, so one that goes on past midnight counts once.

## Step 4: why 30 minutes?

Because everybody uses 30 minutes. That's a weak reason, but you can check whether it's a good number for your site. Every limit gives another number of visits, and one pass over the pauses gives all of them:

```text
$ ./trail show pauses
 minutes | visits
---------+--------
       5 | 101645
      10 |  93807
      15 |  91233
      20 |  89780
      30 |  88365
      45 |  87676
      60 |  87467
     120 |  87287
     180 |  87113
(9 rows)
```

Up to 15 minutes, the number falls quickly. Many of the pauses that you'd cut there are people who read. After 30 minutes it hardly changes any more, so it doesn't matter much whether you take 30 or 60. That's what you want: **a limit at a place where the result doesn't depend on it.** If your number changes a lot around your limit, say so in the report.

## Step 5: a second opinion

Windows inside windows are short and easy to get wrong. How do you know that this query is right with data you haven't thought of? Write the same rule a second time, as simply as you can, and compare:

```sql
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
```

It's a loop that goes from event to event, as a person would. It's slow, but there's nothing clever in it that could be wrong. The test gives both of them a thousand random events and asks for rows that only one side has.

```sql
SELECT test.same('there are many visits', (SELECT count(*) > 300 FROM code.visit)::text, 'true');
SELECT test.same('the loop and the query agree',
    (SELECT count(*) FROM (SELECT person, starts, ends, events FROM code.visit) v
     FULL JOIN pg_temp.by_hand() h USING (person, starts, ends, events) WHERE v.person IS NULL OR h.person IS NULL)::text, '0');
```

The first of the two tests looks strange. It's there because two empty results also agree.

```text
$ ./trail test
ok   tests/test_days.sql
ok   tests/test_visits.sql
ok   tests/test_visits_twice.sql
```

> [!TIP]
> You won't always have time for this. Do it when a query has more than one window function, and other numbers are built on it. Everything in the next three lessons is built on this one.

## Practice

**1.** On which days did somebody come on five days in a row or more? Find these **streaks**: person, first day, last day, number of days.

:::hint
Take each person's different days and number them. What do `day` and `row_number()` do from one day to the next, and what stays the same as long as there's no gap?
:::

:::solution
```sql
SELECT person, min(day) AS from_day, max(day) AS to_day, count(*) AS days
FROM (SELECT person, day, day - row_number() OVER (PARTITION BY person ORDER BY day)::int AS island
      FROM (SELECT DISTINCT person, day FROM code.visit) d) x
GROUP BY person, island
HAVING count(*) >= 5
ORDER BY days DESC, from_day, person;
```

```text
 person |  from_day  |   to_day   | days
--------+------------+------------+------
 a11370 | 2026-09-04 | 2026-09-09 |    6
 a01740 | 2026-09-12 | 2026-09-16 |    5
 a12888 | 2026-10-26 | 2026-10-30 |    5
 a03852 | 2026-10-27 | 2026-10-31 |    5
 a19570 | 2026-11-09 | 2026-11-13 |    5
 a12371 | 2026-11-17 | 2026-11-21 |    5
 a09428 | 2026-11-21 | 2026-11-25 |    5
 a03707 | 2026-11-22 | 2026-11-26 |    5
(8 rows)
```

Both go up by one each day, so their difference stays the same until a day is missing. This shortcut works when the steps are all equal, such as days. For pauses of any length you need the running count.
:::

**2.** The report says that about a third of all visits have only one page. Is the median length wrong because of them?

:::answer
It's not wrong, but it means something else than people think. We only see clicks. Someone who reads one page for ten minutes and closes it has a length of zero, because there's no second event. So "median length" is the time from the first to the last click. If you want reading time, the page has to send an event when it's closed.
:::

**3.** Two people use one browser, and neither of them ever signs in. What does embertrail say, and can you repair it?

:::answer
They're one person, and nothing in the data says otherwise. It also goes the other way: one person who deletes the cookies is two. So "people" is always an estimate. It's a good one for comparing this week with last week, because the mistake is about the same each time.
:::

## The files

:::solution code/20_people.sql
```sql
-- Who did it? The account, if someone was signed in. If not, the next account that signs in on
-- the same browser. If there's none, the one before. And if nobody ever signs in: the browser.
CREATE VIEW code.person_event AS
SELECT key, visitor, coalesce(account, max(account) OVER later, max(account) OVER earlier, visitor) AS person,
       account, name, channel, device, look, amount, at, day
FROM (SELECT *, count(account) OVER (PARTITION BY visitor ORDER BY at DESC, key DESC) AS to_come,
                count(account) OVER (PARTITION BY visitor ORDER BY at, key) AS so_far
      FROM code.event) e
WINDOW later AS (PARTITION BY visitor, to_come), earlier AS (PARTITION BY visitor, so_far);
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

CREATE VIEW code.visit AS
SELECT person, nr, min(at) AS starts, max(at) AS ends, count(*) AS events,
       (array_agg(channel ORDER BY at, key))[1] AS channel,
       (array_agg(device ORDER BY at, key))[1] AS device,
       (min(at) AT TIME ZONE code.zone())::date AS day
FROM (SELECT *, count(*) FILTER (WHERE since IS NULL OR since > code.pause())
                    OVER (PARTITION BY person ORDER BY at, key) AS nr
      FROM code.step) s
GROUP BY person, nr;
```
:::

:::solution code/55_visits.sql
```sql
CREATE VIEW report.visits AS
SELECT date_trunc('week', day)::date AS week, count(*) AS visits, count(DISTINCT person) AS people,
       round(avg(events), 1) AS events,
       round(100.0 * count(*) FILTER (WHERE events = 1) / count(*), 1) AS one_page_pct,
       date_trunc('second', percentile_cont(0.5) WITHIN GROUP (ORDER BY ends - starts)) AS median_length
FROM code.visit
GROUP BY 1 ORDER BY 1;

-- How many visits there would be with another limit.
CREATE VIEW report.pauses AS
SELECT minutes, count(*) FILTER (WHERE since IS NULL OR since > make_interval(mins => minutes)) AS visits
FROM code.step CROSS JOIN unnest(ARRAY[5, 10, 15, 20, 30, 45, 60, 120, 180]) AS minutes
GROUP BY minutes ORDER BY minutes;
```
:::

:::solution tests/test_visits.sql
```sql
CALL test.events(
    '2026-10-01 23:50 phone1 - page',
    '2026-10-02 00:10 phone1 - page',        -- 20 minutes later, on the next day: the same visit
    '2026-10-02 00:40 phone1 anna signup',   -- exactly 30 minutes: still the same
    '2026-10-02 01:11 phone1 - page',        -- 31 minutes: a new one
    '2026-10-02 12:00 laptop1 - page',       -- Anna's laptop, before she signs in on it
    '2026-10-02 12:01 laptop1 anna login',
    '2026-10-02 12:05 phone1 anna page',     -- and her phone, at the same time
    '2026-10-16 03:00 phone1 anna pay',      -- nobody was there
    '2026-10-02 12:00 library ben login',    -- two people, one after the other, at one computer
    '2026-10-02 12:10 library - page',
    '2026-10-02 12:20 library cleo login',
    '2026-10-02 12:30 library - page',
    '2026-10-02 12:00 stranger - page');

SELECT test.same('the visits', (SELECT string_agg(concat_ws(' ', person, nr, day, events), ', ' ORDER BY person COLLATE "C", nr) FROM code.visit),
    'anna 1 2026-10-01 3, anna 2 2026-10-02 1, anna 3 2026-10-02 3, ben 1 2026-10-02 1, cleo 1 2026-10-02 3, stranger 1 2026-10-02 1');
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

## Self-check

> [!CHECK]
> - Why does a bucket of one hour count some visits twice and miss others?
> - How does a running count turn into the number of an island?
> - Why is `key` in the `ORDER BY`?
> - How can you see that 30 minutes is a sensible limit?

## Checkpoint

You know who came, and when. Next you'll follow them through the site, and find out where they stop: [F1.3: Where people drop out](/tracks/sql-full-scale/f1-3-funnel).
