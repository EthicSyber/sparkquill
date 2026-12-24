---
title: "F3.3: Counting people without remembering them"
group: "Level 3: Engine (emberstat)"
summary: Estimate how many different people there were with six kilobytes of holes, merge any number of days, and measure how wrong it is.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

Monday had 20,000 different people, and Tuesday had 20,000 too. How many came on Monday **or** Tuesday? Between 20,000 and 40,000. To know it, you have to remember who came. With a list of names for each day, the lists soon take more space than everything else.

`stat.crowd` remembers nobody. It's always about six kilobytes, it can be merged like the others, and it's about 2 % off:

```sql
SELECT day, truth, round(stat.people(c)) AS estimate, round((100 * (stat.people(c) / truth - 1))::numeric, 1) AS percent_off
FROM (SELECT at::date AS day, count(DISTINCT person) AS truth FROM raw.request GROUP BY 1) t
JOIN (SELECT day, stat.crowd(hole) AS c FROM (SELECT DISTINCT at::date AS day, stat.hole(person::text) AS hole FROM raw.request) h GROUP BY day) e USING (day)
ORDER BY day;
```

```text
    day     | truth | estimate | percent_off
------------+-------+----------+-------------
 2026-12-07 | 52528 |    51769 |        -1.4
 2026-12-08 | 52498 |    51979 |        -1.0
 2026-12-09 | 52544 |    51047 |        -2.8
 2026-12-10 | 52552 |    51725 |        -1.6
 2026-12-11 | 52478 |    51267 |        -2.3
 2026-12-12 | 52534 |    50983 |        -3.0
 2026-12-13 | 52556 |    50962 |        -3.0
(7 rows)
```

All seven are a bit too low, and that's no accident. Mostly the same people come every day, and they fall into the same holes.

## What you'll learn

- A **hash** as a fair die that always falls the same way
- Counting what's missing in place of what's there
- Many boards, for ten people and for ten billion
- How to test something that's only roughly right

## Break it: add up the days

```sql
SELECT sum(people) AS days_added_up, (SELECT count(DISTINCT person) FROM raw.request) AS truth
FROM (SELECT at::date, count(DISTINCT person) AS people FROM raw.request GROUP BY 1) d;
```

```text
 days_added_up | truth
---------------+-------
        367690 | 60000
(1 row)
```

That's six times as many as there really were. If you store only the number for each day, then the week can't be worked out any more, not even roughly.

## Step 1: a board with holes

Take a board with 2,048 holes. Everybody who comes throws a ball into one of them, and at the end you look at **how many holes are still empty**.

If a hundred people came, about a hundred holes have a ball. If 2,000 came, some holes have two or three, and about 770 have none. The more people, the fewer empty holes, and there's an exact rule for it. With `m` holes and `n` people, a hole stays empty with a chance of about `e^(-n/m)`. Turn that around:

```text
n = m * ln(m / empty)
```

Now the important part. Nobody chooses a hole freely. The hole comes from a **hash** of the person: a number that looks like chance, and is always the same for the same person. So if somebody comes a second time, their ball goes into the same hole, and nothing changes. The board counts **different** people, although it doesn't know a single one.

```sql
SELECT x, hashtextextended(x, 0) AS hash, hashtextextended(x, 0) & 2047 AS hole FROM unnest(ARRAY['anna', 'ben', 'anna', 'anne']) AS x;
```

```text
  x   |         hash         | hole
------+----------------------+------
 anna | -6628495451684980674 |   62
 ben  | -5561074640240199380 |  300
 anna | -6628495451684980674 |   62
 anne | -8177008427690257669 |  763
(4 rows)
```

`& 2047` takes the lowest 11 bits, which is a number from 0 to 2047.

## Step 2: 24 boards

With 20,000 people, a board of 2,048 holes is full. All you know then is that there were many. A larger board would only move the limit.

But you can use the other bits of the hash. Send **half** of all people to board 0, a **quarter** to board 1, an **eighth** to board 2, and so on. Each board sees half as many as the one before. Whatever the number of people is, there's a board that's neither full nor empty.

How do you send a quarter of all people somewhere? Look at the first bits of the hash. Half of all numbers begin with `1`, a quarter with `01`, an eighth with `001`. So the place of the first `1` is the number of the board:

```sql
-- The hole for one value. Its hash decides, so the same value always gets the same hole. The first 1 in the
-- upper 23 bits chooses the board, and the lowest 11 bits choose the hole on it.
CREATE FUNCTION stat.hole(x text) RETURNS integer LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
    SELECT CASE first_one WHEN 0 THEN 23 ELSE first_one - 1 END * 2048 + (h & 2047)::int
    FROM (SELECT h, position(B'1' IN (h >> 41)::bit(23)) AS first_one FROM (SELECT hashtextextended(x, 0) AS h) a) b
$$;
```

24 boards with 2,048 holes are 49,152 bits, and that's 6 KB. The last board is far away: it takes tens of billions of people to fill all of them.

## Step 3: fill it and merge it

```sql
CREATE DOMAIN stat.crowd AS bit varying(49152);
```
```sql
CREATE FUNCTION stat.crowd_add(s bit varying, hole integer) RETURNS bit varying LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT CASE WHEN hole IS NULL THEN s ELSE set_bit(coalesce(s, repeat('0', 49152)::bit varying), hole, 1) END
$$;
CREATE FUNCTION stat.crowd_or(a bit varying, b bit varying) RETURNS bit varying LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT coalesce(a | b, a, b)
$$;

-- Used like this, after a GROUP BY or DISTINCT: stat.crowd(hole).
CREATE AGGREGATE stat.crowd(integer) (SFUNC = stat.crowd_add, STYPE = bit varying, COMBINEFUNC = stat.crowd_or, PARALLEL = SAFE);
```

A `DOMAIN` is a type with a name of its own and rules on top. Here it says how long the bits have to be.

As in the last two lessons, our own function only sees a few rows. `SELECT DISTINCT ... hole` leaves at most a few thousand holes, however many requests there were.

And merging? A hole has a ball if it had one on Monday **or** on Tuesday. That's `a | b`, and for many rows it's `bit_or`, which PostgreSQL already has. There's nothing to write:

```sql
SELECT round(stat.people(bit_or(c))) AS week, (SELECT count(DISTINCT person) FROM raw.request) AS truth
FROM (SELECT day, stat.crowd(hole)::bit varying AS c FROM (SELECT DISTINCT at::date AS day, stat.hole(person::text) AS hole FROM raw.request) h GROUP BY day) d;
```

```text
 week  | truth
-------+-------
 58438 | 60000
(1 row)
```

Seven days, merged without adding anyone twice.

## Step 4: count the empty holes

```sql
-- How many people does it take to leave this many holes empty? Boards that are too full can't tell, so begin
-- with the first one that's at most 80 % full, add up from there on, and double for each board that was left out.
CREATE FUNCTION stat.people(c stat.crowd) RETURNS double precision LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    WITH boards AS (
        SELECT b, 2048 - bit_count(substring(c FROM b * 2048 + 1 FOR 2048)) AS empty FROM generate_series(0, 23) AS b
    ), start AS (
        SELECT coalesce(min(b), 23) AS b FROM boards WHERE empty >= 0.2 * 2048
    )
    SELECT sum(2048 * ln(2048::double precision / greatest(empty, 1))) * 2 ^ (SELECT b FROM start)
    FROM boards WHERE b >= (SELECT b FROM start)
$$;
```

`start` is the first board that's at most 80 % full. The boards before it are too full to be of use. From there on, each board gives an estimate with the formula from step 1, and all of them are added up.

Together, these boards got only a part of all people. From board 1 on it's one half, from board 2 on a quarter. So multiply by two for each board that was left out.

> [!NOTE]
> Why 80 %? If a board is nearly full, one hole more or less changes the estimate a lot. If you start too late, you throw away good boards, and look at fewer people. Try other limits in practice 2.
>
> The best-known way to do this is called **HyperLogLog**. It remembers one small number for each hole in place of 24 bits, so it needs less space. You can find it as a finished extension. It has a formula that you have to believe. This one here you can work out yourself, and it's about as exact with the same number of holes.

## Step 5: how do you test an estimate?

`test.same` is of no use here. A single estimate may be 5 % off, and everything's fine. What you can test are three things that must always be true, and one that must be true on average:

```sql
-- The same people give the same crowd, in any order and however often they come.
CREATE FUNCTION pg_temp.crowd(first integer, last integer) RETURNS stat.crowd LANGUAGE sql AS $$
    SELECT stat.crowd(hole) FROM (SELECT DISTINCT stat.hole('p' || i) AS hole FROM generate_series(first, last) AS i) h
$$;
SELECT test.same('twice is once', bit_or(c)::text, pg_temp.crowd(1, 3000)::text)
FROM (VALUES (pg_temp.crowd(1, 2000)), (pg_temp.crowd(1000, 3000)), (pg_temp.crowd(1000, 2000))) AS v (c);
SELECT test.same('nobody', stat.people(repeat('0', 49152)::bit varying)::text, '0');

-- Half of all people go to board 0, a quarter to board 1.
SELECT test.near('board ' || board, count(*), 40000 / 2 ^ (board + 1), 0.05)
FROM (SELECT stat.hole('p' || i) / 2048 AS board FROM generate_series(1, 40000) AS i) h WHERE board < 4 GROUP BY board;

-- Nobody can promise a single answer, but many answers together have to be right, and close to each other.
SELECT test.same(format('%s people: %s %% off on average, %s %% to both sides', n, round(avg(off), 2), round(stddev(off), 2)),
                 (abs(avg(off)) < 1 AND stddev(off) < 3)::text, 'true')
FROM (SELECT n, (100 * (stat.people(stat.crowd(hole)) / n - 1))::numeric AS off
      FROM unnest(ARRAY[30, 1000, 20000]) AS n CROSS JOIN generate_series(1, 25) AS run
      CROSS JOIN LATERAL (SELECT DISTINCT stat.hole(run || '/' || i) AS hole FROM generate_series(1, n) AS i) h
      GROUP BY n, run) x
GROUP BY n;
```

- Coming twice is the same as coming once. This has nothing to do with estimating, so it has to be **exact**.
- Half of the people go to board 0, a quarter to board 1.
- 25 crowds with different people, for each of three sizes. On average they have to be right, or the formula leans to one side. And they have to be close together, or it isn't good for anything.

The message in the last test contains the numbers. If it fails one day, you see at once whether it's a bit off or completely wrong.

```text
$ ./stat test
ok   tests/test_crowd.sql
ok   tests/test_moments.sql
ok   tests/test_spread.sql
```

And here's a larger experiment, with 30 runs for each size:

```sql
SELECT people, round(avg(off)::numeric, 1) AS leans_by_pct, round(stddev(off)::numeric, 1) AS usually_off_pct, round(max(abs(off))::numeric, 1) AS worst_pct
FROM (SELECT people, 100 * (stat.people(stat.crowd(hole)) / people - 1) AS off
      FROM unnest(ARRAY[10, 100, 1000, 10000, 50000]) AS people CROSS JOIN generate_series(1, 30) AS run
      CROSS JOIN LATERAL (SELECT DISTINCT stat.hole(run || '/' || i) AS hole FROM generate_series(1, people) AS i) h
      GROUP BY people, run) x
GROUP BY people ORDER BY people;
```

```text
 people | leans_by_pct | usually_off_pct | worst_pct
--------+--------------+-----------------+-----------
     10 |          0.1 |             0.0 |       0.1
    100 |          0.0 |             0.8 |       2.2
   1000 |          0.0 |             1.0 |       2.1
  10000 |          0.1 |             1.4 |       3.6
  50000 |         -0.5 |             1.6 |       4.3
(5 rows)
```

Small numbers are nearly exact, and large ones are usually about 2 % off. "Usually" is an important word. In one of twenty cases it's twice as much, and you see that in the last column. Write "about 58,000" in your report, and not "58,437.6".

## Practice

**1.** How many people came on Monday **and** on Tuesday? You can work it out from three estimates. Compare it with the truth.

:::hint
All of Monday, plus all of Tuesday, counts those people twice.
:::

:::solution
```sql
WITH d AS MATERIALIZED (
    SELECT day, stat.crowd(hole)::bit varying AS c FROM (SELECT DISTINCT at::date AS day, stat.hole(person::text) AS hole FROM raw.request) h GROUP BY day
)
SELECT round(stat.people(a.c) + stat.people(b.c) - stat.people(a.c | b.c)) AS both_days,
       (SELECT count(*) FROM (SELECT person FROM raw.request WHERE at::date = '2026-12-07' INTERSECT
                              SELECT person FROM raw.request WHERE at::date = '2026-12-08') x) AS truth
FROM d a, d b WHERE a.day = '2026-12-07' AND b.day = '2026-12-08';
```

```text
 both_days | truth
-----------+-------
     46615 | 46176
(1 row)
```

Be careful with this. Each of the three numbers is off by 2 % **of itself**. If only 300 people came on both days, then an error of 1,000 in each number hides them completely. It works only if the two groups have a lot in common.
:::

**2.** Change the 0.2 in `stat.people` to 0.05 and to 0.8, and run the experiment again. What happens?

:::answer
With 0.05, a board that's 95 % full may be used. Its estimate jumps a lot with every hole, so the result spreads more. With 0.8, only boards that are nearly empty are used. Few people landed there, and few people are a bad sample. I tried it with 20,000 people, 40 times each. The estimates were usually 1.7 % off with 0.05, 1.4 % with 0.2, 1.9 % with 0.5, and 3.2 % with 0.8.
:::

**3.** Can you find out from a stored crowd whether Anna was there?

:::answer
Partly. If her hole is empty, she wasn't there, and that's certain. If it has a ball, it may be hers, or somebody else's. For a day with few people, that's nearly a yes. So a crowd isn't anonymous. Treat it like data about people, and put a secret value into the second argument of `hashtextextended` if others may get to see it.
:::

## The files

:::solution sql/30_crowd.sql
```sql
-- Crowd: about how many different things there were. It has 24 boards with 2048 holes each, one bit for each hole.
-- Everybody is sent to one hole by their hash. Half of all go to board 0, a quarter to board 1, and so on.
CREATE DOMAIN stat.crowd AS bit varying(49152);

-- The hole for one value. Its hash decides, so the same value always gets the same hole. The first 1 in the
-- upper 23 bits chooses the board, and the lowest 11 bits choose the hole on it.
CREATE FUNCTION stat.hole(x text) RETURNS integer LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
    SELECT CASE first_one WHEN 0 THEN 23 ELSE first_one - 1 END * 2048 + (h & 2047)::int
    FROM (SELECT h, position(B'1' IN (h >> 41)::bit(23)) AS first_one FROM (SELECT hashtextextended(x, 0) AS h) a) b
$$;

CREATE FUNCTION stat.crowd_add(s bit varying, hole integer) RETURNS bit varying LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT CASE WHEN hole IS NULL THEN s ELSE set_bit(coalesce(s, repeat('0', 49152)::bit varying), hole, 1) END
$$;
CREATE FUNCTION stat.crowd_or(a bit varying, b bit varying) RETURNS bit varying LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT coalesce(a | b, a, b)
$$;

-- Used like this, after a GROUP BY or DISTINCT: stat.crowd(hole).
CREATE AGGREGATE stat.crowd(integer) (SFUNC = stat.crowd_add, STYPE = bit varying, COMBINEFUNC = stat.crowd_or, PARALLEL = SAFE);

-- How many people does it take to leave this many holes empty? Boards that are too full can't tell, so begin
-- with the first one that's at most 80 % full, add up from there on, and double for each board that was left out.
CREATE FUNCTION stat.people(c stat.crowd) RETURNS double precision LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    WITH boards AS (
        SELECT b, 2048 - bit_count(substring(c FROM b * 2048 + 1 FOR 2048)) AS empty FROM generate_series(0, 23) AS b
    ), start AS (
        SELECT coalesce(min(b), 23) AS b FROM boards WHERE empty >= 0.2 * 2048
    )
    SELECT sum(2048 * ln(2048::double precision / greatest(empty, 1))) * 2 ^ (SELECT b FROM start)
    FROM boards WHERE b >= (SELECT b FROM start)
$$;
```
:::

:::solution tests/test_crowd.sql
```sql
-- The same people give the same crowd, in any order and however often they come.
CREATE FUNCTION pg_temp.crowd(first integer, last integer) RETURNS stat.crowd LANGUAGE sql AS $$
    SELECT stat.crowd(hole) FROM (SELECT DISTINCT stat.hole('p' || i) AS hole FROM generate_series(first, last) AS i) h
$$;
SELECT test.same('twice is once', bit_or(c)::text, pg_temp.crowd(1, 3000)::text)
FROM (VALUES (pg_temp.crowd(1, 2000)), (pg_temp.crowd(1000, 3000)), (pg_temp.crowd(1000, 2000))) AS v (c);
SELECT test.same('nobody', stat.people(repeat('0', 49152)::bit varying)::text, '0');

-- Half of all people go to board 0, a quarter to board 1.
SELECT test.near('board ' || board, count(*), 40000 / 2 ^ (board + 1), 0.05)
FROM (SELECT stat.hole('p' || i) / 2048 AS board FROM generate_series(1, 40000) AS i) h WHERE board < 4 GROUP BY board;

-- Nobody can promise a single answer, but many answers together have to be right, and close to each other.
SELECT test.same(format('%s people: %s %% off on average, %s %% to both sides', n, round(avg(off), 2), round(stddev(off), 2)),
                 (abs(avg(off)) < 1 AND stddev(off) < 3)::text, 'true')
FROM (SELECT n, (100 * (stat.people(stat.crowd(hole)) / n - 1))::numeric AS off
      FROM unnest(ARRAY[30, 1000, 20000]) AS n CROSS JOIN generate_series(1, 25) AS run
      CROSS JOIN LATERAL (SELECT DISTINCT stat.hole(run || '/' || i) AS hole FROM generate_series(1, n) AS i) h
      GROUP BY n, run) x
GROUP BY n;
```
:::

## Self-check

> [!CHECK]
> - Why does somebody who comes ten times count once?
> - What do the empty holes tell you that the full ones don't?
> - Why are there 24 boards?
> - Which part of this can be tested exactly, and which only on average?

## Checkpoint

Three types are done. But you can't build anything on them yet, because the next deploy would tear it all down. Next: [F3.4: An extension that others can install](/tracks/sql-full-scale/f3-4-extension).
