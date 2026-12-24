---
title: "F1.3: Where people drop out"
group: "Level 1: Solid (embertrail)"
summary: Follow people from their first page to their first payment in the right order, and leave out the ones whose time isn't over yet.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

Four steps lead from a stranger to a customer: somebody comes, signs up, uploads a file, and pays. At each step some of them leave. A **funnel** shows how many:

```text
$ ./trail show funnel
   step    | people | pct_of_all | pct_of_step_before
-----------+--------+------------+--------------------
 came      |  23511 |      100.0 |
 signed up |   2720 |       11.6 |               11.6
 uploaded  |   1915 |        8.1 |               70.4
 paid      |    736 |        3.1 |               38.4
(4 rows)
$ ./trail show channels
 channel | came  | signed_up_pct | uploaded_pct | paid_pct
---------+-------+---------------+--------------+----------
 friend  |  3521 |          18.5 |         13.0 |      4.9
 letter  |  2335 |          15.2 |          9.8 |      3.8
 search  | 10478 |          11.5 |          8.3 |      3.1
 ads     |  7177 |           7.1 |          5.1 |      2.1
(4 rows)
```

Most people are lost at the first step, which is normal. Friends bring the best visitors, and ads bring the ones who leave.

## What you'll learn

- Why counting each step on its own gives a funnel that can't be true
- Finding "the first time **after** the step before" in one pass over the table
- People who are too young to count
- One number per person that answers many questions

## Break it: count each step

There's an event for each step. So why not just count them?

```sql
SELECT name, count(DISTINCT person) AS people
FROM code.person_event
WHERE name IN ('page', 'signup', 'upload', 'pay')
GROUP BY name ORDER BY people DESC;
```

```text
  name  | people
--------+--------
 page   |  39758
 upload |   9879
 signup |   4694
 pay    |   1043
(4 rows)
```

More people uploaded a file than signed up. In a funnel that's impossible. The site lets you try an upload **before** you have an account, and these numbers know nothing about the order.

The payments are too low, and that's harder to see. A person who signed up last week can't have paid, because the first payment comes after two weeks. They're counted as lost, although their story isn't over.

So a real funnel needs two rules. Each step has to come **after** the one before. And everybody gets the **same time** to reach the end.

## Step 1: the first time after

For each person we want four moments: the first event, the first sign-up, the first upload after that, and the first payment after that upload. The way that comes to mind has one join for each step, and reads the big table four times. It can be done with one sort:

```sql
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
```

Read it from the inside out:

1. The innermost query puts the moment of the sign-up next to **every** event of the person.
2. The next one can now compare: `at > signed_up` keeps only the uploads after it, and the first of those goes next to every event.
3. The outermost one does the same for the payment, and makes one row out of all of them.

Each level may use what the level before has worked out. That's why they're nested: a window function can't see the result of another one in the same `SELECT`. They all use the same `PARTITION BY person`, so PostgreSQL sorts only once.

> [!NOTE]
> Is it right to always take the **first** upload after the sign-up? Yes. If any upload leads to a later payment, the first one does too, because it leaves the most time. This is what makes funnels simple. If you ask for "three uploads within a week", the first one isn't always the right one any more.

`first_value(channel) OVER way` takes the channel with which a person came the very first time. A friend sent her the link, and later she came back through a search. The friend gets the credit. That's a decision, and other people take the last channel. Write down which one you use.

## Step 2: how far did they get?

Four moments are hard to work with. One number is easy:

```sql
-- The same as a number: 1 came, 2 signed up, 3 uploaded, 4 paid, each within the time we allow.
-- "ripe" says whether that time is already over.
CREATE VIEW code.reached AS
SELECT w.*, day, day + code.patience() < last_day AS ripe,
       CASE WHEN paid < ends THEN 4 WHEN uploaded < ends THEN 3 WHEN signed_up < ends THEN 2 ELSE 1 END AS far
FROM code.way w
CROSS JOIN LATERAL (SELECT came + make_interval(days => code.patience()) AS ends, (came AT TIME ZONE code.zone())::date AS day) t
CROSS JOIN (SELECT max(day) AS last_day FROM code.event) l;
```

`far` is between 1 and 4. The `CASE` begins at the far end, and the first condition that's true wins. If `paid` is NULL, `paid < ends` is NULL too, and the `CASE` goes on to the next line. Nobody has to write `IS NOT NULL`.

Now the whole funnel is a single condition. Whoever got to step 3 has also done steps 1 and 2:

```sql
CREATE VIEW report.funnel AS
SELECT step, people, round(100.0 * people / first_value(people) OVER w, 1) AS pct_of_all,
       round(100.0 * people / lag(people) OVER w, 1) AS pct_of_step_before
FROM (SELECT nr, step, count(*) FILTER (WHERE far >= nr) AS people
      FROM code.steps CROSS JOIN code.reached WHERE ripe GROUP BY nr, step) s
WINDOW w AS (ORDER BY nr)
ORDER BY nr;
```

`far >= nr` can never give a step more people than the step before. The impossible funnel from above can't happen any more, whatever the data looks like.

## Step 3: ripe or not?

`ripe` says whether a person's 30 days are over. Here's what happens to the payments if you ignore it:

```sql
SELECT date_trunc('month', day)::date AS came_in, count(*) AS came,
       round(100.0 * count(*) FILTER (WHERE far = 4) / count(*), 1) AS paid_pct,
       count(*) FILTER (WHERE ripe) AS ripe,
       round(100.0 * count(*) FILTER (WHERE far = 4 AND ripe) / nullif(count(*) FILTER (WHERE ripe), 0), 1) AS ripe_paid_pct
FROM code.reached GROUP BY 1 ORDER BY 1;
```

```text
  came_in   | came  | paid_pct | ripe  | ripe_paid_pct
------------+-------+----------+-------+---------------
 2026-09-01 |  9976 |      2.6 |  9976 |           2.6
 2026-10-01 | 14031 |      3.5 | 13535 |           3.5
 2026-11-01 | 15751 |      1.3 |     0 |
(3 rows)
```

`paid_pct` says that November is a disaster. In a meeting, somebody would now stop the ads, or change the page back. But the last people of November have had only hours to pay. With `ripe`, November has no number at all, and that's the honest answer: **we don't know yet.**

This mistake has a direction. The newest numbers always look worst, so people always think that whatever they changed last was bad.

> [!PITFALL]
> It isn't enough to leave out November's people and still count everything that September's people did until today. Then the old ones have had 90 days, and the young ones 30. `far` uses `ends`, so everybody has exactly 30 days.

## Step 4: how long does it take?

30 days: is that enough? Look at the ones who made it:

```text
$ ./trail show waiting
   step    | people |   half_within    | nine_in_ten_within
-----------+--------+------------------+--------------------
 signed up |   2720 | 00:15:00         | 5 days 01:55:00
 uploaded  |   1915 | 4 days 04:43:00  | 12 days 13:04:00
 paid      |    736 | 14 days 09:15:00 | 17 days 22:34:00
(3 rows)
```

`percentile_cont(0.5)` is the median: half of the people were faster. Nine in ten sign up within a week, and pay within 18 days after their first upload. If the last number were close to 30, we'd cut off many who still pay, and the patience would have to be longer.

An average would be useless here. One person who comes back after 29 days pulls it up more than fifty quick ones pull it down.

## Step 5: tests

```sql
CALL test.events(
    '2026-09-01 10:00 b1 - page', '2026-09-01 10:05 b1 anna signup', '2026-09-02 10:00 b1 anna upload', '2026-09-16 10:00 b1 anna pay',
    '2026-09-01 10:00 b2 - page', '2026-09-01 10:02 b2 - upload', '2026-09-01 10:05 b2 ben signup',      -- tried it before signing up
    '2026-09-01 10:00 b3 - page', '2026-09-01 10:02 b3 - upload', '2026-09-01 10:05 b3 cleo signup',
        '2026-09-03 10:00 b3 cleo upload', '2026-10-10 10:00 b3 cleo pay',                               -- too late: 39 days
    '2026-09-01 10:00 b4 - page',
    '2026-11-01 10:00 b5 - page', '2026-11-01 10:05 b5 dora signup',                                     -- 4 days before the end
    '2026-10-05 23:59 b6 - page', '2026-10-06 00:01 b7 - page',                                         -- the 30 days of b6 are over, those of b7 aren't
    '2026-11-05 10:00 b4 - page');

SELECT test.same('how far each one got', (SELECT string_agg(concat_ws(' ', person, far, ripe), ', ' ORDER BY person COLLATE "C") FROM code.reached),
    'anna 4 t, b4 1 t, b6 1 t, b7 1 f, ben 2 t, cleo 3 t, dora 2 f');
SELECT test.same('the funnel', (SELECT string_agg(people::text, ' ' ORDER BY people DESC) FROM report.funnel), '5 3 2 1');
```

Every line in this small world is a question that somebody will ask you:

- Ben uploaded before he signed up. He stops at step 2.
- Cleo paid, but after 39 days. She stops at step 3.
- Dora is doing well, but it's too early to say.
- `b6` and `b7` came two minutes apart, one before midnight and one after. That's the border between ripe and not ripe.

```text
$ ./trail test
ok   tests/test_days.sql
ok   tests/test_funnel.sql
ok   tests/test_visits.sql
ok   tests/test_visits_twice.sql
```

## Practice

**1.** The owner wants to try 14 days of patience in place of 30. What do you expect for the last step, before you try it?

:::answer
Nearly zero. The first payment is taken two weeks after the sign-up at the earliest, so 14 days after the first page nobody can have paid. The other steps change less, but the funnel then also has newer people in it, because more of them are ripe. A limit always has to fit the slowest step.
:::

**2.** Which **pairs** of steps are close together in one visit? Find out how many of the people who signed up did it on their very first visit.

:::hint
You know when each person signed up (`code.way`), and when their first visit was over (`code.visit`).
:::

:::solution
```sql
SELECT count(*) AS signed_up, count(*) FILTER (WHERE w.signed_up <= v.ends) AS on_first_visit,
       round(100.0 * count(*) FILTER (WHERE w.signed_up <= v.ends) / count(*), 1) AS pct
FROM code.way w JOIN code.visit v ON v.person = w.person AND v.nr = 1
WHERE w.signed_up IS NOT NULL;
```

```text
 signed_up | on_first_visit | pct
-----------+----------------+------
      4694 |           2738 | 58.3
(1 row)
```
:::

**3.** 40 % of the visitors from ads leave after one page. Someone says: "So ads are bad." What else do you have to know?

:::answer
What they cost, and what they bring. If a hundred visitors from ads cost 5 euros and 2 of them pay 9 euros every month, that's a very good deal, even if the other 98 leave at once. A percentage tells you how one step works. It doesn't tell you whether it's worth it.
:::

## The files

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
CROSS JOIN (SELECT max(day) AS last_day FROM code.event) l;
```
:::

:::solution code/60_funnel.sql
```sql
CREATE VIEW code.steps AS
SELECT * FROM (VALUES (1, 'came'), (2, 'signed up'), (3, 'uploaded'), (4, 'paid')) AS s (nr, step);

CREATE VIEW report.funnel AS
SELECT step, people, round(100.0 * people / first_value(people) OVER w, 1) AS pct_of_all,
       round(100.0 * people / lag(people) OVER w, 1) AS pct_of_step_before
FROM (SELECT nr, step, count(*) FILTER (WHERE far >= nr) AS people
      FROM code.steps CROSS JOIN code.reached WHERE ripe GROUP BY nr, step) s
WINDOW w AS (ORDER BY nr)
ORDER BY nr;

CREATE VIEW report.channels AS
SELECT channel, count(*) AS came,
       round(100.0 * count(*) FILTER (WHERE far >= 2) / count(*), 1) AS signed_up_pct,
       round(100.0 * count(*) FILTER (WHERE far >= 3) / count(*), 1) AS uploaded_pct,
       round(100.0 * count(*) FILTER (WHERE far >= 4) / count(*), 1) AS paid_pct
FROM code.reached WHERE ripe
GROUP BY channel ORDER BY paid_pct DESC, channel;

-- How long each step took, for those who took it.
CREATE VIEW report.waiting AS
SELECT step, count(*) AS people, date_trunc('minute', percentile_cont(0.5) WITHIN GROUP (ORDER BY took)) AS half_within,
       date_trunc('minute', percentile_cont(0.9) WITHIN GROUP (ORDER BY took)) AS nine_in_ten_within
FROM code.reached
CROSS JOIN LATERAL (VALUES (2, signed_up - came), (3, uploaded - signed_up), (4, paid - uploaded)) AS t (nr, took)
JOIN code.steps USING (nr)
WHERE ripe AND far >= nr
GROUP BY nr, step ORDER BY nr;
```
:::

:::solution tests/test_funnel.sql
```sql
CALL test.events(
    '2026-09-01 10:00 b1 - page', '2026-09-01 10:05 b1 anna signup', '2026-09-02 10:00 b1 anna upload', '2026-09-16 10:00 b1 anna pay',
    '2026-09-01 10:00 b2 - page', '2026-09-01 10:02 b2 - upload', '2026-09-01 10:05 b2 ben signup',      -- tried it before signing up
    '2026-09-01 10:00 b3 - page', '2026-09-01 10:02 b3 - upload', '2026-09-01 10:05 b3 cleo signup',
        '2026-09-03 10:00 b3 cleo upload', '2026-10-10 10:00 b3 cleo pay',                               -- too late: 39 days
    '2026-09-01 10:00 b4 - page',
    '2026-11-01 10:00 b5 - page', '2026-11-01 10:05 b5 dora signup',                                     -- 4 days before the end
    '2026-10-05 23:59 b6 - page', '2026-10-06 00:01 b7 - page',                                         -- the 30 days of b6 are over, those of b7 aren't
    '2026-11-05 10:00 b4 - page');

SELECT test.same('how far each one got', (SELECT string_agg(concat_ws(' ', person, far, ripe), ', ' ORDER BY person COLLATE "C") FROM code.reached),
    'anna 4 t, b4 1 t, b6 1 t, b7 1 f, ben 2 t, cleo 3 t, dora 2 f');
SELECT test.same('the funnel', (SELECT string_agg(people::text, ' ' ORDER BY people DESC) FROM report.funnel), '5 3 2 1');
```
:::

## Self-check

> [!CHECK]
> - How can more people reach step 3 than step 2, when you count each step on its own?
> - Why are the levels of `code.way` nested?
> - What does "ripe" mean, and in which direction is the report wrong without it?
> - Why does `far >= nr` make an impossible funnel impossible?

## Checkpoint

You know who becomes a customer. The next question decides whether the site survives: do they stay? [F1.4: Who's still here?](/tracks/sql-full-scale/f1-4-cohorts)
