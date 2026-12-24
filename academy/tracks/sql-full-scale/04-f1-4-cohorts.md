---
title: "F1.4: Who's still here?"
group: "Level 1: Solid (embertrail)"
summary: Follow groups of accounts from week to week, keep "nobody came" and "we don't know yet" apart, and tell a real change from luck.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

A site can win a hundred new people each day and still be dying, if all of them leave again. A **cohort** is a group that started together, here the accounts of one week. The report follows each group through its life:

```text
$ ./trail show cohorts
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
```

Read a line from left to right to see one group getting older. Read a column from top to bottom to see whether newer groups are doing better than older ones **at the same age**. Look at `w4`: it's about 25 for a long time, and then it jumps.

## What you'll learn

- Weeks of the calendar and weeks of a life, and which one to use
- Rows for what didn't happen
- The difference between 0 and NULL, and why this triangle has one empty corner
- A pivot with `FILTER`
- How big a difference has to be before you believe it

## Break it: weeks of the calendar

The obvious way takes the week of the sign-up and the week of the visit, and subtracts them:

```sql
WITH a AS (
    SELECT account, min(day) AS signed_day, date_trunc('week', min(day))::date AS cohort
    FROM code.event WHERE name = 'signup' GROUP BY account
)
SELECT to_char(signed_day, 'ID Dy') AS signed_up_on, count(DISTINCT account) AS accounts,
       round(100.0 * count(DISTINCT account) FILTER (WHERE date_trunc('week', e.day)::date = cohort + 7) / count(DISTINCT account), 1)
           AS week_1_pct
FROM a JOIN code.event e USING (account)
WHERE cohort < '2026-11-16' AND e.name <> 'pay'
GROUP BY 1 ORDER BY 1;
```

```text
 signed_up_on | accounts | week_1_pct
--------------+----------+------------
 1 Mon        |      507 |       56.8
 2 Tue        |      475 |       56.0
 3 Wed        |      457 |       60.2
 4 Thu        |      546 |       59.3
 5 Fri        |      572 |       63.6
 6 Sat        |      528 |       65.2
 7 Sun        |      571 |       65.1
(7 rows)
```

The later in the week somebody signs up, the more loyal they seem. Do people who sign up on Sunday love the site so much? No. For them, "next week" begins on Monday morning, a few hours later. For someone from Monday, it begins a whole week later, when many have already left.

So a week has to be a week **of that account's life**: the first seven days after the sign-up are week 0, whichever day that was.

## Step 1: when did it start?

```sql
-- One row for each account: when it signed up, and the Monday of that week. If the sign-up itself
-- never reached us, the first thing we know of the account has to do.
CREATE VIEW code.account AS
SELECT account, signed_at, date_trunc('week', signed_at AT TIME ZONE code.zone())::date AS cohort
FROM (SELECT account, coalesce(min(at) FILTER (WHERE name = 'signup'), min(at)) AS signed_at
      FROM code.event WHERE account IS NOT NULL GROUP BY account) a;
```

The `coalesce` looks harmless, and it's there because of 7 October. On that day the site was down, and some sign-up events never arrived. The accounts exist all the same, and people use them:

```sql
SELECT count(*) AS accounts,
       count(*) FILTER (WHERE NOT EXISTS (SELECT FROM code.event e WHERE e.account = a.account AND e.name = 'signup')) AS without_signup
FROM code.account a;
```

```text
 accounts | without_signup
----------+----------------
     4735 |             41
(1 row)
```

If you begin with the sign-up events, these accounts vanish from the report without a trace. With `coalesce` they start on the first day we know of. That's a little late, and much better than never.

## Step 2: which weeks were they here?

```sql
-- In which of its own weeks was an account used? Week 0 is the first seven days after the sign-up.
CREATE VIEW code.used AS
SELECT DISTINCT a.account, a.cohort, extract(epoch FROM e.at - a.signed_at)::bigint / 604800 AS week
FROM code.account a JOIN code.event e USING (account)
WHERE e.name <> 'pay' AND e.at >= a.signed_at;
```

`extract(epoch FROM ...)` turns the distance into seconds, and a whole number divided by the 604,800 seconds of a week throws away the rest. Someone who comes 6 days and 23 hours later is still in week 0. `DISTINCT` makes one row of each week, however often they came.

Payments are left out again. An account that only gets charged isn't in use. In fact those are the customers who'll be angry first.

## Step 3: rows for what didn't happen

If nobody from a cohort came in week 7, there's no row for it, and the report would have a hole that looks like "not known yet". It has to say 0. The calendar in F1.1 had the same problem, and it's solved in the same way: first make **all** the rows that should exist, then join what happened.

```sql
-- Every cohort with every week that is over for ALL of its accounts, also when nobody came.
CREATE VIEW code.retention AS
SELECT c.cohort, c.size, w AS week, count(u.account) AS active
FROM (SELECT cohort, count(*) AS size FROM code.account GROUP BY cohort) c
CROSS JOIN (SELECT max(day) + 1 AS today FROM code.event) t
CROSS JOIN LATERAL generate_series(0, (t.today - c.cohort - 7) / 7 - 1) AS w
LEFT JOIN code.used u ON u.cohort = c.cohort AND u.week = w
GROUP BY c.cohort, c.size, w;
```

`generate_series` makes the weeks, and its upper limit is the interesting part. A week may only be in the report when it's over for **every** account of the cohort. The last one may have signed up on Sunday night, so we subtract 7 days, and then count only full weeks.

So there are three different answers, and the report keeps them apart:

| In the report | It means |
|---|---|
| 24 | 24 % of them came in this week |
| 0 | the week is over, and nobody came |
| empty | the week isn't over for all of them, so we don't know |

What if you don't care about that? Then the last number of each line is too low, because some accounts haven't had their full week. The bottom edge of the triangle always looks like a crash.

## Step 4: turn rows into columns

`code.retention` has one row for each cohort and week. That's the right shape for the database, and people want a table with the weeks side by side:

```sql
CREATE VIEW report.cohorts AS
SELECT cohort, size,
       max(pct) FILTER (WHERE week = 0) AS w0, max(pct) FILTER (WHERE week = 1) AS w1,
       max(pct) FILTER (WHERE week = 2) AS w2, max(pct) FILTER (WHERE week = 3) AS w3,
       max(pct) FILTER (WHERE week = 4) AS w4, max(pct) FILTER (WHERE week = 5) AS w5,
       max(pct) FILTER (WHERE week = 6) AS w6, max(pct) FILTER (WHERE week = 7) AS w7,
       max(pct) FILTER (WHERE week = 8) AS w8, max(pct) FILTER (WHERE week = 9) AS w9
FROM (SELECT *, round(100.0 * active / size) AS pct FROM code.retention) r
GROUP BY cohort, size ORDER BY cohort;
```

Each cell holds exactly one row, so `max` just means "that one". If there's no row, it's NULL and stays empty. SQL needs to know the columns before it runs, so you have to write them out. That's a good reason to do the pivot at the very end, in the report, and never in a view that other queries use.

## Break it: the bottom line

A manager wants one number for each week, so you add up the cohorts:

```sql
SELECT week, count(*) AS cohorts, round(100.0 * sum(active) / sum(size), 1) AS pct
FROM code.retention GROUP BY week ORDER BY week;
```

```text
 week | cohorts |  pct
------+---------+-------
    0 |      12 | 100.0
    1 |      11 |  51.4
    2 |      10 |  41.5
    3 |       9 |  33.8
    4 |       8 |  28.8
    5 |       7 |  25.2
    6 |       6 |  21.6
    7 |       5 |  20.1
    8 |       4 |  18.5
    9 |       3 |  16.3
   10 |       2 |  18.4
   11 |       1 |  20.7
(12 rows)
```

At the end the line goes **up**: from 16 to 21. Do people come back after ten weeks? No single cohort does that. But each number is made from other groups. Week 9 has three cohorts in it, and week 11 only the very first one, which happened to be good.

If you compare two numbers in this line, you're comparing different people. Only ever compare groups at the same age, or the same groups at different ages.

## Step 5: did the guide help?

On 12 October, the site started to show a short guide to new accounts. Since then the numbers have been higher. Is that the guide, or luck?

```sql
-- Did the guide help? The same weeks of life, for accounts from before and after 12 October.
CREATE VIEW report.guide AS
SELECT week, before, after, after - before AS difference,
       round(1.96 * sqrt(before * (100 - before) / n_before + after * (100 - after) / n_after), 1) AS give_or_take
FROM (SELECT week, sum(size) FILTER (WHERE NOT guide) AS n_before, sum(size) FILTER (WHERE guide) AS n_after,
             round(100.0 * sum(active) FILTER (WHERE NOT guide) / sum(size) FILTER (WHERE NOT guide), 1) AS before,
             round(100.0 * sum(active) FILTER (WHERE guide) / sum(size) FILTER (WHERE guide), 1) AS after
      FROM (SELECT *, cohort >= '2026-10-12' AS guide FROM code.retention) r
      GROUP BY week) w
WHERE n_after IS NOT NULL
ORDER BY week;
```
```text
$ ./trail show guide
 week | before | after | difference | give_or_take
------+--------+-------+------------+--------------
    0 |  100.0 | 100.0 |        0.0 |          0.0
    1 |   45.6 |  55.8 |       10.2 |          3.2
    2 |   37.2 |  45.6 |        8.4 |          3.4
    3 |   29.3 |  39.7 |       10.4 |          3.5
    4 |   24.2 |  37.8 |       13.6 |          4.0
    5 |   22.6 |  35.5 |       12.9 |          5.1
(6 rows)
```

`give_or_take` is the important column. If you ask 1,500 people, the result is never exactly the truth. For a percentage `p` from `n` people, the typical error is `sqrt(p * (100 - p) / n)`. For a difference of two groups, you add what's under the root for both of them. Then 1.96 times that is the range in which the truth lies in 19 of 20 cases.

In week 4 the difference is 13.6, give or take 4. So the truth is somewhere between 10 and 18, and nowhere near 0. This isn't luck.

> [!PITFALL]
> "It isn't luck" doesn't mean "it was the guide". Something else may have changed on the same day. Maybe an ad ended that brought the wrong people. To be sure, you'd have to show the guide to half of the new accounts, chosen by chance, in the same weeks. F1.5 has an example of what can go wrong even then.

## Step 6: tests

```sql
CALL test.events(
    '2026-09-04 12:00 b1 anna signup',       -- a Friday
    '2026-09-11 11:59 b1 anna page',         -- one minute before a week is over: still week 0
    '2026-09-11 12:00 b1 anna page',         -- and now it's week 1
    '2026-09-25 13:00 b1 anna page',         -- week 3; nothing in week 2
    '2026-09-06 12:00 b2 ben signup',
    '2026-09-20 03:00 b2 ben pay',           -- the bank isn't a visit
    '2026-09-08 09:00 b3 cleo login',        -- her sign-up got lost
    '2026-10-04 12:00 b9 - page');           -- the last day

SELECT test.same('the triangle', (SELECT string_agg(concat_ws(' ', cohort, size, week, active), ', ' ORDER BY cohort, week) FROM code.retention),
    '2026-08-31 2 0 2, 2026-08-31 2 1 1, 2026-08-31 2 2 0, 2026-08-31 2 3 1, 2026-09-07 1 0 1, 2026-09-07 1 1 0, 2026-09-07 1 2 0');
SELECT test.same('a week that isn''t over is NULL, not 0', (SELECT concat(w3 IS NULL, w2) FROM report.cohorts WHERE cohort = '2026-09-07'), 't0');
```

One visit is a minute before the week is over, and the next one is exactly on the border. Mistakes live at borders, so that's where the tests should be. And the last test checks the difference between a 0 and an empty cell.

```text
$ ./trail test
ok   tests/test_cohorts.sql
ok   tests/test_days.sql
ok   tests/test_funnel.sql
ok   tests/test_visits.sql
ok   tests/test_visits_twice.sql
```

## Practice

**1.** Some people skip a week and come back. Make a different report, in which an account counts as **still here** in week `n` if it came in week `n` or in any later one. How different is it for the cohort of 7 September?

:::hint
For each account you only need its last week.
:::

:::solution
```sql
SELECT r.week, round(100.0 * r.active / r.size) AS came_that_week,
       round(100.0 * count(*) FILTER (WHERE l.last_week >= r.week) / r.size) AS still_here
FROM code.retention r
JOIN (SELECT account, cohort, max(week) AS last_week FROM code.used GROUP BY account, cohort) l USING (cohort)
WHERE r.cohort = '2026-09-07'
GROUP BY r.week, r.active, r.size ORDER BY r.week;
```

```text
 week | came_that_week | still_here
------+----------------+------------
    0 |            100 |        100
    1 |             41 |         48
    2 |             33 |         39
    3 |             25 |         33
    4 |             25 |         30
    5 |             21 |         28
    6 |             22 |         27
    7 |             21 |         26
    8 |             21 |         26
    9 |             16 |         25
   10 |             17 |         22
(11 rows)
```

The new number is always higher, and it can only fall. But its last weeks are too low, because somebody who's away now may still come back next week. So this report has its own edge, and you shouldn't trust its last few weeks.
:::

**2.** What would `give_or_take` be if each group had only 100 accounts, with the same percentages as in week 4?

:::solution
```sql
SELECT round(1.96 * sqrt(24.2 * (100 - 24.2) / 100 + 37.8 * (100 - 37.8) / 100), 1) AS give_or_take;
```

```text
 give_or_take
--------------
         12.7
(1 row)
```

The difference of 13.6 would still be there, but it could also be nearly nothing. Four times as many people make the error half as big. That's why small sites have to wait longer before they know anything.
:::

**3.** Your colleague makes twenty reports, one for each country, and finds one in which the guide made things clearly worse. What do you tell them?

:::answer
That it's most likely luck. "19 of 20 cases" also means that one of twenty comparisons looks like a real difference when there's none. If you look at twenty, you should expect to find one. Look at this country again with data from the next month. If it was luck, it's gone.
:::

## The files

:::solution code/45_cohorts.sql
```sql
-- One row for each account: when it signed up, and the Monday of that week. If the sign-up itself
-- never reached us, the first thing we know of the account has to do.
CREATE VIEW code.account AS
SELECT account, signed_at, date_trunc('week', signed_at AT TIME ZONE code.zone())::date AS cohort
FROM (SELECT account, coalesce(min(at) FILTER (WHERE name = 'signup'), min(at)) AS signed_at
      FROM code.event WHERE account IS NOT NULL GROUP BY account) a;

-- In which of its own weeks was an account used? Week 0 is the first seven days after the sign-up.
CREATE VIEW code.used AS
SELECT DISTINCT a.account, a.cohort, extract(epoch FROM e.at - a.signed_at)::bigint / 604800 AS week
FROM code.account a JOIN code.event e USING (account)
WHERE e.name <> 'pay' AND e.at >= a.signed_at;

-- Every cohort with every week that is over for ALL of its accounts, also when nobody came.
CREATE VIEW code.retention AS
SELECT c.cohort, c.size, w AS week, count(u.account) AS active
FROM (SELECT cohort, count(*) AS size FROM code.account GROUP BY cohort) c
CROSS JOIN (SELECT max(day) + 1 AS today FROM code.event) t
CROSS JOIN LATERAL generate_series(0, (t.today - c.cohort - 7) / 7 - 1) AS w
LEFT JOIN code.used u ON u.cohort = c.cohort AND u.week = w
GROUP BY c.cohort, c.size, w;
```
:::

:::solution code/65_cohorts.sql
```sql
CREATE VIEW report.cohorts AS
SELECT cohort, size,
       max(pct) FILTER (WHERE week = 0) AS w0, max(pct) FILTER (WHERE week = 1) AS w1,
       max(pct) FILTER (WHERE week = 2) AS w2, max(pct) FILTER (WHERE week = 3) AS w3,
       max(pct) FILTER (WHERE week = 4) AS w4, max(pct) FILTER (WHERE week = 5) AS w5,
       max(pct) FILTER (WHERE week = 6) AS w6, max(pct) FILTER (WHERE week = 7) AS w7,
       max(pct) FILTER (WHERE week = 8) AS w8, max(pct) FILTER (WHERE week = 9) AS w9
FROM (SELECT *, round(100.0 * active / size) AS pct FROM code.retention) r
GROUP BY cohort, size ORDER BY cohort;

-- Did the guide help? The same weeks of life, for accounts from before and after 12 October.
CREATE VIEW report.guide AS
SELECT week, before, after, after - before AS difference,
       round(1.96 * sqrt(before * (100 - before) / n_before + after * (100 - after) / n_after), 1) AS give_or_take
FROM (SELECT week, sum(size) FILTER (WHERE NOT guide) AS n_before, sum(size) FILTER (WHERE guide) AS n_after,
             round(100.0 * sum(active) FILTER (WHERE NOT guide) / sum(size) FILTER (WHERE NOT guide), 1) AS before,
             round(100.0 * sum(active) FILTER (WHERE guide) / sum(size) FILTER (WHERE guide), 1) AS after
      FROM (SELECT *, cohort >= '2026-10-12' AS guide FROM code.retention) r
      GROUP BY week) w
WHERE n_after IS NOT NULL
ORDER BY week;
```
:::

:::solution tests/test_cohorts.sql
```sql
CALL test.events(
    '2026-09-04 12:00 b1 anna signup',       -- a Friday
    '2026-09-11 11:59 b1 anna page',         -- one minute before a week is over: still week 0
    '2026-09-11 12:00 b1 anna page',         -- and now it's week 1
    '2026-09-25 13:00 b1 anna page',         -- week 3; nothing in week 2
    '2026-09-06 12:00 b2 ben signup',
    '2026-09-20 03:00 b2 ben pay',           -- the bank isn't a visit
    '2026-09-08 09:00 b3 cleo login',        -- her sign-up got lost
    '2026-10-04 12:00 b9 - page');           -- the last day

SELECT test.same('the triangle', (SELECT string_agg(concat_ws(' ', cohort, size, week, active), ', ' ORDER BY cohort, week) FROM code.retention),
    '2026-08-31 2 0 2, 2026-08-31 2 1 1, 2026-08-31 2 2 0, 2026-08-31 2 3 1, 2026-09-07 1 0 1, 2026-09-07 1 1 0, 2026-09-07 1 2 0');
SELECT test.same('a week that isn''t over is NULL, not 0', (SELECT concat(w3 IS NULL, w2) FROM report.cohorts WHERE cohort = '2026-09-07'), 't0');
```
:::

## Self-check

> [!CHECK]
> - Why do people who sign up on a Sunday look more loyal with calendar weeks?
> - What's the difference between 0 and an empty cell in this report?
> - Why can the average of all cohorts go up, although no cohort does?
> - What does `give_or_take` say, and what doesn't it say?

## Checkpoint

Four reports, and each one is right on its own. Next they have to fit together, get faster, and run every night: [F1.5: Totals that add up](/tracks/sql-full-scale/f1-5-totals).
