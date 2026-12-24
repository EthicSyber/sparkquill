---
title: "F3.2: Percentiles you can merge"
group: "Level 3: Engine (emberstat)"
summary: Build a percentile that's never more than one percent off, fits into a few kilobytes, and can be put together from any number of parts.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

On Thursday between 14:00 and 15:00, the search was broken for some people. Can you see it?

```sql
SELECT to_char(date_trunc('hour', at, 'UTC') AT TIME ZONE 'UTC', 'Dy HH24:MI') AS hour, round(avg(ms)) AS average,
       round(percentile_disc(0.5) WITHIN GROUP (ORDER BY ms)) AS median, round(percentile_disc(0.99) WITHIN GROUP (ORDER BY ms)) AS p99
FROM raw.request
WHERE service = 'search' AND at >= '2026-12-10 12:00+00' AND at < '2026-12-10 17:00+00'
GROUP BY 1 ORDER BY 1;
```

```text
   hour    | average | median | p99
-----------+---------+--------+------
 Thu 12:00 |     146 |     96 |  922
 Thu 13:00 |     135 |     94 |  651
 Thu 14:00 |     256 |     98 | 3084
 Thu 15:00 |     144 |     97 |  788
 Thu 16:00 |     150 |     96 |  864
(5 rows)
```

The median says that all is well. The average has gone up a bit. The **99th percentile** tells the story: one in a hundred people waited for three seconds or longer.

Everybody who runs a service wants this number. And of all the common numbers, it's the worst one to store. In this lesson you build a type that can do it:

```sql
SELECT service, stat.size(s) AS requests, round(stat.percentile(s, 0.5)::numeric, 1) AS median, round(stat.percentile(s, 0.99)::numeric, 1) AS p99, pg_column_size(s) AS bytes
FROM (SELECT service, stat.spread(b, n) AS s
      FROM (SELECT service, stat.bucket(ms) AS b, count(*) AS n FROM raw.request GROUP BY service, b) g GROUP BY service) x
ORDER BY service;
```

```text
 service | requests | median |  p99  | bytes
---------+----------+--------+-------+-------
 files   |   500000 |   40.0 | 327.1 |  3144
 login   |   300000 |   12.1 |  96.6 |  3088
 search  |   200000 |   94.6 | 772.9 |  3016
(3 rows)
```

Half a million values in three kilobytes, and each percentile is at most 1 % off.

## What you'll learn

- Why percentiles can't be averaged, with the damage in numbers
- Giving up a little exactness on purpose, and saying how much
- Buckets that grow with the value
- Arrays that begin where you want

## Break it: the average of percentiles

You store the median and the p99 of each service. Then somebody asks for all of them together, so you take the average of the three numbers. Many dashboards do this:

```sql
WITH services AS (
    SELECT percentile_disc(0.5) WITHIN GROUP (ORDER BY ms) AS median, percentile_disc(0.99) WITHIN GROUP (ORDER BY ms) AS p99
    FROM raw.request GROUP BY service
)
SELECT 'average of three' AS way, round(avg(median)) AS median, round(avg(p99)) AS p99 FROM services
UNION ALL
SELECT 'all requests', round(percentile_disc(0.5) WITHIN GROUP (ORDER BY ms)), round(percentile_disc(0.99) WITHIN GROUP (ORDER BY ms)) FROM raw.request;
```

```text
       way        | median | p99
------------------+--------+-----
 all requests     |     34 | 454
 average of three |     49 | 400
(2 rows)
```

The median is far too high, and the p99 is too low. With hours or days in place of services it can go either way, and sometimes you're lucky and it's nearly right. You can't see from the result which of these happened.

There's no trick with weights that repairs this. The information isn't in the three numbers any more.

## Step 1: how exact does it have to be?

The exact percentile needs all the values, in order. But nobody needs it to be exact. If the p99 is 837 ms, then 830 or 845 would lead to the same decision. So let's say: **the answer may be 1 % off, and never more.**

1 % of the value, that is. For an answer of 10 ms, it's 0.1 ms. For one of 3 seconds, it's 30 ms. That's how people read such numbers.

Now cut the line of all numbers into buckets, so that each bucket ends 2 % above its beginning. If you only remember **which bucket** a value was in, and say the middle of it, you're at most 1 % off:

```sql
CREATE FUNCTION stat.bucket(x double precision) RETURNS integer LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
    SELECT CASE WHEN x > 0 THEN ceil(ln(x) / ln(1.01 / 0.99::double precision))::int
                WHEN x < 0 THEN stat.refuse('a spread takes no numbers below 0, and got ' || x) END
$$;
```
```sql
-- The value that a bucket stands for.
CREATE FUNCTION stat.middle(bucket integer) RETURNS double precision LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
    SELECT 1.01 * power(1.01 / 0.99::double precision, bucket - 1)
$$;
```

If each bucket is `g` times as large as the one before, the number of the bucket is the logarithm of the value to the base `g`. With `g = 1.01 / 0.99`, the middle is exactly 1 % away from both ends.

```sql
SELECT x, stat.bucket(x), round(stat.middle(stat.bucket(x))::numeric, 3) AS middle,
       round((100 * (stat.middle(stat.bucket(x)) / x - 1))::numeric, 2) AS percent_off
FROM unnest(ARRAY[0.05, 1, 40, 41, 837, 3080, 86400000]) AS x;
```

```text
    x     | bucket |    middle    | percent_off
----------+--------+--------------+-------------
     0.05 |   -149 |        0.050 |        0.56
        1 |      0 |        0.990 |       -1.00
       40 |    185 |       40.048 |        0.12
       41 |    186 |       40.857 |       -0.35
      837 |    337 |      837.293 |        0.04
     3080 |    402 |     3072.410 |       -0.25
 86400000 |    914 | 86060322.611 |       -0.39
(7 rows)
```

From a twentieth of a millisecond to a whole day, there are about 1,000 buckets. And we only count, so a bucket with a million values takes as much space as one with three.

## Step 2: an array that begins at bucket -149

```sql
CREATE TYPE stat.spread AS (zeros bigint, counts bigint[]);
```

An array in PostgreSQL doesn't have to begin at 1. If the smallest value is in bucket 36 and the largest in bucket 419, the array goes from 36 to 419, and the place **is** the number of the bucket:

```sql
SELECT stat.spread(b, n ORDER BY b) FROM (VALUES (35, 4::bigint), (36, 9), (40, 1)) AS v (b, n);
```

```text
                spread
--------------------------------------
 (0,"[35:40]={4,9,NULL,NULL,NULL,1}")
(1 row)
```

`[35:40]=` is how PostgreSQL writes it. The NULLs in the middle are buckets in which nothing fell.

`0` has no logarithm, so zeros are counted apart. Numbers below 0 are refused. For the time that something took, a negative number is a mistake, and you want to hear about it:

```sql
SELECT stat.bucket(-3);
```

```text
ERROR:  a spread takes no numbers below 0, and got -3
CONTEXT:  PL/pgSQL function stat.refuse(text) line 3 at RAISE
SQL function "bucket" statement 1
```

```sql
-- Add n values to a bucket. The bucket NULL is for the value 0.
CREATE FUNCTION stat.spread_add(s stat.spread, bucket integer, n bigint) RETURNS stat.spread
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $$
BEGIN
    IF n IS NULL THEN RETURN s; END IF;
    IF s.zeros IS NULL THEN s.zeros := 0; END IF;
    IF bucket IS NULL THEN s.zeros := s.zeros + n; ELSE s.counts[bucket] := coalesce(s.counts[bucket], 0) + n; END IF;
    RETURN s;
END $$;
```

`stat.spread_add` takes a bucket and **how many** there were. That's the lesson from F3.1. First `GROUP BY` counts a million rows in C, and then our function is called once for each bucket. There are a few hundred of them.

## Step 3: put them together

```sql
CREATE FUNCTION stat.spread_plus(a stat.spread, b stat.spread) RETURNS stat.spread
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $$
BEGIN
    IF a.zeros IS NULL THEN RETURN b; END IF;
    IF b.zeros IS NULL THEN RETURN a; END IF;
    a.zeros := a.zeros + b.zeros;
    FOR i IN array_lower(b.counts, 1)..array_upper(b.counts, 1) LOOP
        IF b.counts[i] > 0 THEN a.counts[i] := coalesce(a.counts[i], 0) + b.counts[i]; END IF;
    END LOOP;
    RETURN a;
END $$;
```

Bucket 40 of Monday and bucket 40 of Tuesday are the same bucket, so their counts can be added. Nothing gets lost: the result is exactly what you'd have got if you'd counted both days at once. Hours can become a day, days a week, and three servers one service. **The 1 % stays 1 %, however often you merge.**

That's not normal for estimates. Most of them get a little worse with each step.

## Step 4: read a percentile

```sql
-- The value at a place between 0 (the smallest) and 1 (the largest), like percentile_disc. At most 1 % off.
CREATE FUNCTION stat.percentile(s stat.spread, place double precision) RETURNS double precision
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $$
DECLARE
    want bigint := greatest(1, ceil(place * stat.size(s)));
    seen bigint := s.zeros;
BEGIN
    IF place NOT BETWEEN 0 AND 1 THEN RAISE EXCEPTION 'a place is between 0 and 1, and not %', place; END IF;
    IF want <= seen THEN RETURN 0; END IF;
    FOR i IN array_lower(s.counts, 1)..array_upper(s.counts, 1) LOOP
        seen := seen + coalesce(s.counts[i], 0);
        IF seen >= want THEN RETURN stat.middle(i); END IF;
    END LOOP;
    RETURN NULL;
END $$;
```

The value at place 0.99 of 200,000 is number 198,000 from below. So go through the buckets and add up, until you've seen that many. The middle of that bucket is the answer.

Here are all requests again, this time from the three spreads:

```sql
SELECT round(stat.percentile(stat.merge(s), 0.5)::numeric) AS median, round(stat.percentile(stat.merge(s), 0.99)::numeric) AS p99
FROM (SELECT service, stat.spread(b, n) AS s
      FROM (SELECT service, stat.bucket(ms) AS b, count(*) AS n FROM raw.request GROUP BY service, b) g GROUP BY service) x;
```

```text
 median | p99
--------+-----
     33 | 450
(1 row)
```

## Step 5: test the promise

"At most 1 % off" is a promise about **every** value and **every** place. So the test asks for many of them, and compares with PostgreSQL's exact answer:

```sql
-- At every place, the answer is at most 1 % away from the true one. The tiny rest is for rounding.
SELECT test.near(format('%s, place %s', seed, place), stat.percentile(s, place), truth, 0.010001)
FROM unnest(ARRAY['one', 'two', 'three', 'four', 'five', 'six']) AS seed
CROSS JOIN unnest(ARRAY[0, 0.001, 0.01, 0.25, 0.5, 0.75, 0.9, 0.99, 0.999, 1]) AS place
CROSS JOIN LATERAL (SELECT stat.spread(b, n) AS s FROM (SELECT stat.bucket(x) AS b, count(*) AS n FROM test.numbers(seed, 1000) GROUP BY 1) g) a
CROSS JOIN LATERAL (SELECT percentile_disc(place) WITHIN GROUP (ORDER BY x) AS truth FROM test.numbers(seed, 1000)) t;
```

It compares with `percentile_disc`, which gives a value that's really there. `percentile_cont` may give one between two values. If those two are far apart, no bucket could promise anything about the gap.

The place 0 and the place 1 are in the list on purpose. Most mistakes in such a function are "one too few" or "one too many", and they show up at the ends.

```text
$ ./stat test
ok   tests/test_moments.sql
ok   tests/test_spread.sql
```

## Practice

**1.** Use the spread to answer a different question: what part of all search requests took longer than 500 ms? How exact is that?

:::solution
```sql
WITH s AS (
    SELECT stat.spread(b, n) AS s FROM (SELECT stat.bucket(ms) AS b, count(*) AS n FROM raw.request WHERE service = 'search' GROUP BY b) g
)
SELECT round(100.0 * sum(c) FILTER (WHERE i > stat.bucket(500)) / sum(c), 2) AS percent,
       (SELECT round(100.0 * count(*) FILTER (WHERE ms > 500) / count(*), 2) FROM raw.request WHERE service = 'search') AS truth
FROM s CROSS JOIN LATERAL generate_subscripts((s.s).counts, 1) AS i CROSS JOIN LATERAL (SELECT (s.s).counts[i]) AS x (c);
```

```text
 percent | truth
---------+-------
    3.22 |  3.26
(1 row)
```

The limit of 500 lies in the middle of a bucket, and the values in this one bucket are the only ones that can be on the wrong side. If you know your limits before, for example "faster than 500 ms", count them exactly in a column of their own.
:::

**2.** What changes if you want 0.1 % in place of 1 %?

:::answer
`1.01 / 0.99` becomes `1.001 / 0.999`, and `1.01` in `middle` becomes `1.001`. There are ten times as many buckets, so a spread is about ten times as large, and merging takes ten times as long. And the old spreads can't be merged with the new ones, because bucket 40 now means something else. Decide this once, at the beginning. If you may need both, the type has to know its own exactness.
:::

**3.** One server sends its times in seconds in place of milliseconds, by mistake. Does the spread notice?

:::answer
No. The values land in other buckets, and the median of all servers looks a little better than before. But you can see it: a spread shows two hills, one a thousand times below the other. An average or a p99 would never show you that.
:::

## The files

:::solution sql/20_spread.sql
```sql
-- Spread: how many values fell into each of many narrow buckets. Every bucket reaches from a number to
-- one that's about 2 % larger, so its middle is never more than 1 % away from any value in it.
-- The place in the array is the number of the bucket. PostgreSQL's arrays may begin anywhere, also below 0.
CREATE TYPE stat.spread AS (zeros bigint, counts bigint[]);

CREATE FUNCTION stat.refuse(why text) RETURNS integer LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $$
BEGIN
    RAISE EXCEPTION '%', why;
END $$;

CREATE FUNCTION stat.bucket(x double precision) RETURNS integer LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
    SELECT CASE WHEN x > 0 THEN ceil(ln(x) / ln(1.01 / 0.99::double precision))::int
                WHEN x < 0 THEN stat.refuse('a spread takes no numbers below 0, and got ' || x) END
$$;
-- The value that a bucket stands for.
CREATE FUNCTION stat.middle(bucket integer) RETURNS double precision LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
    SELECT 1.01 * power(1.01 / 0.99::double precision, bucket - 1)
$$;

-- Add n values to a bucket. The bucket NULL is for the value 0.
CREATE FUNCTION stat.spread_add(s stat.spread, bucket integer, n bigint) RETURNS stat.spread
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $$
BEGIN
    IF n IS NULL THEN RETURN s; END IF;
    IF s.zeros IS NULL THEN s.zeros := 0; END IF;
    IF bucket IS NULL THEN s.zeros := s.zeros + n; ELSE s.counts[bucket] := coalesce(s.counts[bucket], 0) + n; END IF;
    RETURN s;
END $$;

CREATE FUNCTION stat.spread_plus(a stat.spread, b stat.spread) RETURNS stat.spread
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $$
BEGIN
    IF a.zeros IS NULL THEN RETURN b; END IF;
    IF b.zeros IS NULL THEN RETURN a; END IF;
    a.zeros := a.zeros + b.zeros;
    FOR i IN array_lower(b.counts, 1)..array_upper(b.counts, 1) LOOP
        IF b.counts[i] > 0 THEN a.counts[i] := coalesce(a.counts[i], 0) + b.counts[i]; END IF;
    END LOOP;
    RETURN a;
END $$;
CREATE OPERATOR stat.+ (LEFTARG = stat.spread, RIGHTARG = stat.spread, FUNCTION = stat.spread_plus, COMMUTATOR = OPERATOR(stat.+));

-- Used like this, after a GROUP BY: stat.spread(bucket, n).
CREATE AGGREGATE stat.spread(integer, bigint) (
    SFUNC = stat.spread_add, STYPE = stat.spread, COMBINEFUNC = stat.spread_plus, PARALLEL = SAFE);
CREATE AGGREGATE stat.merge(stat.spread) (
    SFUNC = stat.spread_plus, STYPE = stat.spread, COMBINEFUNC = stat.spread_plus, PARALLEL = SAFE);

CREATE FUNCTION stat.size(s stat.spread) RETURNS bigint LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT s.zeros + coalesce((SELECT sum(c) FROM unnest(s.counts) AS c), 0)::bigint
$$;

-- The value at a place between 0 (the smallest) and 1 (the largest), like percentile_disc. At most 1 % off.
CREATE FUNCTION stat.percentile(s stat.spread, place double precision) RETURNS double precision
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $$
DECLARE
    want bigint := greatest(1, ceil(place * stat.size(s)));
    seen bigint := s.zeros;
BEGIN
    IF place NOT BETWEEN 0 AND 1 THEN RAISE EXCEPTION 'a place is between 0 and 1, and not %', place; END IF;
    IF want <= seen THEN RETURN 0; END IF;
    FOR i IN array_lower(s.counts, 1)..array_upper(s.counts, 1) LOOP
        seen := seen + coalesce(s.counts[i], 0);
        IF seen >= want THEN RETURN stat.middle(i); END IF;
    END LOOP;
    RETURN NULL;
END $$;
```
:::

:::solution tests/test_spread.sql
```sql
SET LOCAL search_path = stat, public;

-- At every place, the answer is at most 1 % away from the true one. The tiny rest is for rounding.
SELECT test.near(format('%s, place %s', seed, place), stat.percentile(s, place), truth, 0.010001)
FROM unnest(ARRAY['one', 'two', 'three', 'four', 'five', 'six']) AS seed
CROSS JOIN unnest(ARRAY[0, 0.001, 0.01, 0.25, 0.5, 0.75, 0.9, 0.99, 0.999, 1]) AS place
CROSS JOIN LATERAL (SELECT stat.spread(b, n) AS s FROM (SELECT stat.bucket(x) AS b, count(*) AS n FROM test.numbers(seed, 1000) GROUP BY 1) g) a
CROSS JOIN LATERAL (SELECT percentile_disc(place) WITHIN GROUP (ORDER BY x) AS truth FROM test.numbers(seed, 1000)) t;

-- Merging loses nothing: it's the same spread as if all the values had been counted together.
CREATE FUNCTION pg_temp.spread(first integer, last integer) RETURNS stat.spread LANGUAGE sql AS $$
    SELECT stat.spread(b, n) FROM (SELECT stat.bucket(x) AS b, count(*) AS n FROM test.numbers('merge', 1000) WHERE nr BETWEEN first AND last GROUP BY 1 ORDER BY 1) g
$$;
SELECT test.same('two halves', (pg_temp.spread(1, 300) + pg_temp.spread(301, 1000))::text, pg_temp.spread(1, 1000)::text);
SELECT test.same('the other way round', (pg_temp.spread(301, 1000) + pg_temp.spread(1, 300))::text, pg_temp.spread(1, 1000)::text);

SELECT test.same('zeros count', concat_ws(' ', stat.size(s), stat.percentile(s, 0.5), round(stat.percentile(s, 1)::numeric, 1)), '3 0 5.0')
FROM (SELECT stat.spread(stat.bucket(x), 1) AS s FROM (VALUES (0), (0), (5)) AS v (x)) a;
SELECT test.fails('below zero', 'SELECT stat.bucket(-1)', 'no numbers below 0');
```
:::

## Self-check

> [!CHECK]
> - Why can't you get the p99 of all services from three stored p99s?
> - Why do the buckets get wider and wider?
> - Why does merging not make the answer worse?
> - Why does the test use `percentile_disc`?

## Checkpoint

You have percentiles in three kilobytes. One number is still missing, and it's the one that nobody can add up: how many different people were there? Next: [F3.3: Counting people without remembering them](/tracks/sql-full-scale/f3-3-crowd).
