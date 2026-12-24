---
title: "F3.1: An aggregate of your own"
group: "Level 3: Engine (emberstat)"
summary: Teach PostgreSQL a new type, a new operator and a new aggregate, so that averages and deviations can be stored and put together later.
decks: [sql]
labs: [bash-basics]
tags: [sql, postgresql]
---
## What you'll build

A service answers a million requests in a week. You want to know how long the answers took, for each hour, each day and the whole week. You also want to throw the requests away after a while, and still know it.

For that you need results that you can **store** and **put together**. "The average was 60" isn't one of those. This is:

```sql
SELECT service, stat.moments(ms) FROM raw.request GROUP BY service ORDER BY service;
SELECT stat.merge(m) AS everything, stat.deviation(stat.merge(m))
FROM (SELECT stat.moments(ms) AS m FROM raw.request GROUP BY service) s;
```

```text
 service |                           moments
---------+--------------------------------------------------------------
 files   | (500000,59.95600744400033,2247210778.333137,0.568,3052.67)
 login   | (300000,17.928683286666647,118867418.57482652,0.187,722.577)
 search  | (200000,143.02100587999976,5370900225.874947,2.029,4354.927)
(3 rows)

                         everything                          |     deviation
-------------------------------------------------------------+-------------------
 (1000000,63.96080988399949,9630787565.98164,0.187,4354.927) | 98.13657608650121
(1 row)
```

Five numbers per group, and out of them you can work out the average and the deviation of any larger group, exactly.

In this level you build **emberstat**, an extension for PostgreSQL. It gets three new kinds of values: moments, percentiles that can be merged, and a way to count different people in a few kilobytes. At the end you install it with `CREATE EXTENSION`, like any other.

## What you'll learn

- How an aggregate works inside: state, step, merge
- `CREATE TYPE`, `CREATE OPERATOR` and `CREATE AGGREGATE`
- A formula that's right on paper and wrong in a computer
- Letting PostgreSQL do the hard work, and your code only the rest

You need PostgreSQL 16 or newer, `psql` and `bash`. This level stands on its own. From F3.4 on, you also need to be allowed to copy files to the machine on which the server runs. Your own computer or a container is fine. The output comes from PostgreSQL 19, and the project is tested on 16 to 19.

## Step 1: what has to be in the box?

Suppose you've stored the average and the deviation of Monday and of Tuesday. What are they for both days together? You can't say. Monday may have had ten requests and Tuesday a million.

So what do you have to keep? For the average, the count and the mean are enough. For the deviation you need one more number, the sum of the squared distances from the mean. It's called `m2`. And the smallest and the largest value are easy to put together, so take them too.

```sql
-- Moments: five numbers that say how many there were, their average, how far they spread, and the two ends.
-- m2 is the sum of the squared distances from the average.
CREATE TYPE stat.moments AS (n bigint, mean double precision, m2 double precision, lo double precision, hi double precision);
```

A **composite type** is a row that fits into one column. `(s).mean` gets one field out of it.

## Break it: the formula from school

There's a well-known shortcut for the deviation. Keep the sum and the sum of the squares, and at the end take `sqrt(sum(x²)/n - mean²)`. It can be merged by adding, and it's correct. Now measure ten values that are close to each other and far away from zero. Times in seconds since 1970 are like that:

```sql
SELECT stddev_pop(x) AS right_answer, sum(x * x) / count(*) - avg(x) ^ 2 AS variance_from_school
FROM (SELECT 1790000000 + i::double precision AS x FROM generate_series(1, 10) AS i) v;
```

```text
    right_answer    | variance_from_school
--------------------+----------------------
 2.8722813232690143 |                    0
(1 row)
```

The variance should be 8.25. The formula from school says something else, and on other data it even gets below zero, and then `sqrt` fails.

`x * x` is about 3,200,000,000,000,000,000 here. A `double precision` has room for about 16 digits. Everything after them is lost, and the answer we wanted was in there. Then we subtract two huge numbers that are nearly the same, and only the mistakes are left.

So never let the numbers get big. Keep the mean, and look at how far each value is **away from it**.

## Step 2: one more value

An aggregate is a small machine with a **state**. For each row, PostgreSQL calls a function with the state and the value, and takes what comes back as the new state:

```sql
-- One more value.
CREATE FUNCTION stat.moments_add(s stat.moments, x double precision) RETURNS stat.moments
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $$
DECLARE
    off double precision;
BEGIN
    IF x IS NULL THEN RETURN s; END IF;
    IF s.n IS NULL THEN RETURN (1::bigint, x, 0::double precision, x, x); END IF;
    off := x - s.mean;
    s.n := s.n + 1;
    s.mean := s.mean + off / s.n;
    s.m2 := s.m2 + off * (x - s.mean);
    s.lo := least(s.lo, x);
    s.hi := greatest(s.hi, x);
    RETURN s;
END $$;
```

The new mean moves a little towards the new value. The more values there have been, the smaller the step. `m2` grows by the distance from the old mean times the distance from the new one. That's Welford's method, from 1962, and its numbers stay as small as the distances are.

## Step 3: two groups become one

```sql
-- Two groups become one. The last part of m2 is there because the two averages are different.
CREATE FUNCTION stat.moments_plus(a stat.moments, b stat.moments) RETURNS stat.moments
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT CASE WHEN a.n IS NULL THEN b WHEN b.n IS NULL THEN a ELSE
        (a.n + b.n,
         a.mean + (b.mean - a.mean) * b.n / (a.n + b.n),
         a.m2 + b.m2 + (b.mean - a.mean) ^ 2 * a.n * b.n / (a.n + b.n),
         least(a.lo, b.lo), greatest(a.hi, b.hi))::stat.moments END
$$;
CREATE OPERATOR stat.+ (LEFTARG = stat.moments, RIGHTARG = stat.moments, FUNCTION = stat.moments_plus, COMMUTATOR = OPERATOR(stat.+));
```

The mean moves from `a` towards `b`, by as much as `b` weighs. For `m2`, add both, plus a part for the distance between the two means. Imagine two groups in which all values are the same, 10 in one and 20 in the other. Neither spreads at all, but together they do.

`CREATE OPERATOR` gives the function a sign, so that you can write `monday + tuesday`. `COMMUTATOR` says that `a + b` is `b + a`.

> [!PITFALL]
> Write the schema into the `COMMUTATOR` too. With `COMMUTATOR = +`, PostgreSQL looks for that operator in the schema `public`, doesn't find it, and creates an empty shell there. Everything seems to work, until somebody uses `+` and gets "operator is only a shell". I made this mistake while I was writing this lesson. F3.4 has a test for it.

## Step 4: the aggregates

```sql
-- From single values, one call for each of them. Easy to write, and slow.
CREATE AGGREGATE stat.moments(double precision) (
    SFUNC = stat.moments_add, STYPE = stat.moments, COMBINEFUNC = stat.moments_plus, PARALLEL = SAFE);
```

`SFUNC` is the function for one more value, and `STYPE` is the type of the state. There's no start value, so the state begins as NULL, and our functions know what to do with that.

`COMBINEFUNC` is what makes it fit for many processors. PostgreSQL lets several processes count a part of the table each, and then puts the states together. It's the same function as the operator. You get this for free because the type can be merged. The second aggregate, `stat.merge`, takes moments that somebody has stored and makes one out of them.

## Step 5: how fast is it?

```sql
SET max_parallel_workers_per_gather = 0;
\timing on
SELECT avg(ms), stddev_pop(ms) FROM raw.request;
SELECT stat.moments(ms) FROM raw.request;
```

```text
        avg        |    stddev_pop
-------------------+-------------------
 63.96080988399965 | 98.13657608649876
(1 row)

Time: 240.421 ms
                           moments
--------------------------------------------------------------
 (1000000,63.96080988400007,9630787565.981157,0.187,4354.927)
(1 row)

Time: 3412.396 ms (00:03.412)
```

Our function is called a million times, and each call costs about a microsecond or more. The aggregates of PostgreSQL are written in C and do the same work many times faster.

You could write yours in C as well. But look again at what we need. PostgreSQL already has a fast way to work out **each** of our five numbers. We only have to put them in the box:

```sql
-- From what PostgreSQL has worked out itself: stat.moments(count(x), avg(x), var_pop(x), min(x), max(x)). Fast.
CREATE FUNCTION stat.moments(n bigint, mean double precision, variance double precision, lo double precision, hi double precision)
RETURNS stat.moments LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT CASE WHEN n > 0 THEN (n, mean, variance * n, lo, hi)::stat.moments END
$$;
```
```sql
SET max_parallel_workers_per_gather = 0;
\timing on
SELECT stat.moments(count(ms), avg(ms), var_pop(ms), min(ms), max(ms)) FROM raw.request;
```

```text
                           moments
--------------------------------------------------------------
 (1000000,63.96080988399965,9630787565.981161,0.187,4354.927)
(1 row)

Time: 214.972 ms
```

Now our code runs once, and not a million times. Remember this idea, because the whole level depends on it: **let `GROUP BY` and the built-in aggregates see the many rows, and your own code only the few that are left.**

> [!NOTE]
> A function and an aggregate can have the same name if they take different arguments. PostgreSQL picks the right one by looking at the types.

## Step 6: tests

What must be true for something that can be merged? However you cut the data into groups, the result has to be the same as for everything at once:

```sql
-- However the numbers are cut into groups, the merged result is the one that PostgreSQL gives for all of them.
DO $$
DECLARE
    m stat.moments; r record;
BEGIN
    FOR parts IN 1..12 LOOP
        m := (SELECT stat.merge(s) FROM (SELECT stat.moments(x) AS s FROM test.numbers('moments' || parts, 500) GROUP BY nr * nr % parts) g);
        SELECT count(x) AS n, avg(x) AS mean, stddev_pop(x) AS deviation, min(x) AS lo, max(x) AS hi INTO r FROM test.numbers('moments' || parts, 500);
        PERFORM test.same('n', m.n::text, r.n::text), test.near('mean', m.mean, r.mean), test.near('deviation', stat.deviation(m), r.deviation),
                test.same('lo', m.lo::text, r.lo::text), test.same('hi', m.hi::text, r.hi::text);
    END LOOP;
END $$;
```

It cuts 500 numbers into groups in twelve ways, and PostgreSQL's own `stddev_pop` is the judge. `test.near` allows a difference in the tenth digit, because adding numbers with a decimal point in another order changes the last ones.

```sql
SELECT test.near('the fast way is the same', stat.deviation(stat.moments(count(x), avg(x), var_pop(x), min(x), max(x))), stddev_pop(x)) FROM test.numbers('fast', 100);
SELECT test.near('big numbers that are close together', stat.deviation(stat.moments(1e9 + x)), stddev_pop(1e9 + x), 1e-6) FROM generate_series(1, 10) AS x;
SELECT test.same('NULLs are left out', stat.moments(x)::text, '(2,2,2,1,3)') FROM (VALUES (1), (NULL), (3)) AS v (x);
SELECT test.same('nothing at all', stat.moments(x)::text, NULL) FROM (SELECT 1 AS x WHERE false) n;
SELECT test.same('nothing plus something', (NULL::stat.moments + stat.moments(1, 5, 0, 5, 5))::text, '(1,5,0,5,5)');
```

The last lines are about the ends: huge numbers, NULLs, no rows at all, and a group that's empty.

```text
$ ./stat test
ok   tests/test_moments.sql
```

## Practice

**1.** You have the moments of the whole week, and the ones of Monday. Can you get the moments of the rest of the week, without the requests? What's missing?

:::answer
Count, mean and `m2` can be taken out again, by turning the formulas around. The smallest and the largest value can't. If the slowest request was on Monday, nobody knows what the second slowest was. Numbers that you can add **and** take away are more useful than ones that you can only merge. In level 4 this difference becomes important.
:::

**2.** Write an aggregate `product(numeric)` that multiplies all values. What should it give if there are no rows?

:::hint
PostgreSQL already has a function for multiplying two numerics. It's called `numeric_mul`.
:::

:::solution
```sql
CREATE AGGREGATE pg_temp.product(numeric) (SFUNC = numeric_mul, STYPE = numeric, COMBINEFUNC = numeric_mul, PARALLEL = SAFE);
SELECT pg_temp.product(x) FROM (VALUES (2), (3), (NULL), (7)) AS v (x);
SELECT pg_temp.product(x) FROM (SELECT 1 AS x WHERE false) v;
```

```text
 product
---------
      42
(1 row)

 product
---------

(1 row)
```

`numeric_mul` is `STRICT`, which means that it's never called with NULL. Then the aggregate leaves NULLs out by itself, and begins with the first value. For no rows it gives NULL, like `sum`. With `INITCOND = '1'` it would give 1.
:::

**3.** Why does `stat.moments` have an `lo` and a `hi`, but no median?

:::answer
Because the median can't be merged. If Monday's median is 40 and Tuesday's is 60, then the median of both can be nearly anything in between. You'd need all the values. The next lesson finds a way out: a median that isn't exact, but always very close.
:::

## The files

Make a folder `emberstat` with `tables`, `sql`, `tests` and `make` in it. Run `chmod +x stat` once.

:::solution make/requests.sql
```sql
-- A week of an invented service: one million requests. All "chance" is md5, so everybody gets the same ones.
\set ON_ERROR_STOP on
SET jit = off;
CREATE FUNCTION pg_temp.dice(h text, i integer) RETURNS double precision LANGUAGE sql IMMUTABLE AS $$
    SELECT (('x' || substr(h, i * 8 + 1, 8))::bit(32)::bigint + 0.5) / 4294967296.0::double precision
$$;

BEGIN;
TRUNCATE raw.request;
INSERT INTO raw.request
SELECT at, service, 1 + floor(60000 * power(who, 1.5))::int,
       -- Most answers are quick, and a few are very slow. On Thursday between 14:00 and 15:00, one search in twenty hangs.
       round((base * exp(0.9 * sqrt(-2 * ln(luck)) * cos(2 * pi() * angle))
           + CASE WHEN service = 'search' AND at >= '2026-12-10 14:00+00' AND at < '2026-12-10 15:00+00' AND luck < 0.05 THEN 2500 ELSE 0 END)::numeric, 3)
FROM (SELECT '2026-12-07 00:00+00'::timestamptz + make_interval(secs => i * 0.6048) AS at,
             CASE WHEN i % 10 < 5 THEN 'files' WHEN i % 10 < 8 THEN 'login' ELSE 'search' END AS service,
             CASE WHEN i % 10 < 5 THEN 40 WHEN i % 10 < 8 THEN 12 ELSE 95 END AS base,
             pg_temp.dice(h, 0) AS who, pg_temp.dice(h, 1) AS luck, pg_temp.dice(h, 2) AS angle
      FROM (SELECT i, md5('request' || i) AS h FROM generate_series(0, 999999) AS i OFFSET 0) a) b;
COMMIT;
VACUUM ANALYZE raw.request;
SELECT count(*) || ' requests' FROM raw.request;
```
:::

:::solution sql/00_schema.sql
```sql
-- Everything in this schema is built again by each deploy.
DROP SCHEMA IF EXISTS stat CASCADE;
CREATE SCHEMA stat;
```
:::

:::solution sql/10_moments.sql
```sql
-- Moments: five numbers that say how many there were, their average, how far they spread, and the two ends.
-- m2 is the sum of the squared distances from the average.
CREATE TYPE stat.moments AS (n bigint, mean double precision, m2 double precision, lo double precision, hi double precision);

-- One more value.
CREATE FUNCTION stat.moments_add(s stat.moments, x double precision) RETURNS stat.moments
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE AS $$
DECLARE
    off double precision;
BEGIN
    IF x IS NULL THEN RETURN s; END IF;
    IF s.n IS NULL THEN RETURN (1::bigint, x, 0::double precision, x, x); END IF;
    off := x - s.mean;
    s.n := s.n + 1;
    s.mean := s.mean + off / s.n;
    s.m2 := s.m2 + off * (x - s.mean);
    s.lo := least(s.lo, x);
    s.hi := greatest(s.hi, x);
    RETURN s;
END $$;

-- Two groups become one. The last part of m2 is there because the two averages are different.
CREATE FUNCTION stat.moments_plus(a stat.moments, b stat.moments) RETURNS stat.moments
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT CASE WHEN a.n IS NULL THEN b WHEN b.n IS NULL THEN a ELSE
        (a.n + b.n,
         a.mean + (b.mean - a.mean) * b.n / (a.n + b.n),
         a.m2 + b.m2 + (b.mean - a.mean) ^ 2 * a.n * b.n / (a.n + b.n),
         least(a.lo, b.lo), greatest(a.hi, b.hi))::stat.moments END
$$;
CREATE OPERATOR stat.+ (LEFTARG = stat.moments, RIGHTARG = stat.moments, FUNCTION = stat.moments_plus, COMMUTATOR = OPERATOR(stat.+));

-- From single values, one call for each of them. Easy to write, and slow.
CREATE AGGREGATE stat.moments(double precision) (
    SFUNC = stat.moments_add, STYPE = stat.moments, COMBINEFUNC = stat.moments_plus, PARALLEL = SAFE);

-- From what PostgreSQL has worked out itself: stat.moments(count(x), avg(x), var_pop(x), min(x), max(x)). Fast.
CREATE FUNCTION stat.moments(n bigint, mean double precision, variance double precision, lo double precision, hi double precision)
RETURNS stat.moments LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT CASE WHEN n > 0 THEN (n, mean, variance * n, lo, hi)::stat.moments END
$$;

-- Many of them become one.
CREATE AGGREGATE stat.merge(stat.moments) (
    SFUNC = stat.moments_plus, STYPE = stat.moments, COMBINEFUNC = stat.moments_plus, PARALLEL = SAFE);

-- The standard deviation of everything that was counted, as stddev_pop gives it.
CREATE FUNCTION stat.deviation(s stat.moments) RETURNS double precision LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT sqrt(s.m2 / s.n)
$$;
```
:::

:::solution stat
```bash
#!/usr/bin/env bash
# ./stat deploy | make | test
set -euo pipefail
cd "$(dirname "$0")"
export PGDATABASE=${PGDATABASE:-emberstat} PGOPTIONS='-c client_min_messages=warning'

sql() { psql -X -q -v ON_ERROR_STOP=1 "$@"; }
fail() { echo "stat: $*" >&2; exit 2; }

# tables/ holds data, so each file runs once. sql/ holds only types and functions, so it's all built again.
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
    for file in sql/*.sql; do steps+=(-f "$file"); done
    sql --single-transaction "${steps[@]}"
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
    make)   sql -At -f make/requests.sql ;;
    test)   run_tests ;;
    *)      fail "use deploy, make or test" ;;
esac
```
:::

:::solution tables/001_requests.sql
```sql
-- One row for each request that the servers have answered.
CREATE SCHEMA raw;

CREATE TABLE raw.request (
    at      timestamptz      NOT NULL,
    service text             NOT NULL,
    person  integer          NOT NULL,
    ms      double precision NOT NULL      -- how long the answer took
);
```
:::

:::solution tests/test_moments.sql
```sql
-- So that + finds our operators, as it would for somebody who works with them.
SET LOCAL search_path = stat, public;

-- However the numbers are cut into groups, the merged result is the one that PostgreSQL gives for all of them.
DO $$
DECLARE
    m stat.moments; r record;
BEGIN
    FOR parts IN 1..12 LOOP
        m := (SELECT stat.merge(s) FROM (SELECT stat.moments(x) AS s FROM test.numbers('moments' || parts, 500) GROUP BY nr * nr % parts) g);
        SELECT count(x) AS n, avg(x) AS mean, stddev_pop(x) AS deviation, min(x) AS lo, max(x) AS hi INTO r FROM test.numbers('moments' || parts, 500);
        PERFORM test.same('n', m.n::text, r.n::text), test.near('mean', m.mean, r.mean), test.near('deviation', stat.deviation(m), r.deviation),
                test.same('lo', m.lo::text, r.lo::text), test.same('hi', m.hi::text, r.hi::text);
    END LOOP;
END $$;

SELECT test.near('the fast way is the same', stat.deviation(stat.moments(count(x), avg(x), var_pop(x), min(x), max(x))), stddev_pop(x)) FROM test.numbers('fast', 100);
SELECT test.near('big numbers that are close together', stat.deviation(stat.moments(1e9 + x)), stddev_pop(1e9 + x), 1e-6) FROM generate_series(1, 10) AS x;
SELECT test.same('NULLs are left out', stat.moments(x)::text, '(2,2,2,1,3)') FROM (VALUES (1), (NULL), (3)) AS v (x);
SELECT test.same('nothing at all', stat.moments(x)::text, NULL) FROM (SELECT 1 AS x WHERE false) n;
SELECT test.same('nothing plus something', (NULL::stat.moments + stat.moments(1, 5, 0, 5, 5))::text, '(1,5,0,5,5)');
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

-- For numbers with a decimal point: equal, apart from a tiny part.
CREATE FUNCTION test.near(what text, got double precision, want double precision, part double precision DEFAULT 1e-9) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    IF got IS NULL OR want IS NULL OR abs(got - want) > part * greatest(abs(want), 1e-9) THEN
        RAISE EXCEPTION '%: got %, want %', what, coalesce(got::text, 'NULL'), coalesce(want::text, 'NULL');
    END IF;
END $$;

-- Numbers that look like chance and are the same for everybody. About half of them are between 14 and 70.
CREATE FUNCTION test.numbers(seed text, how_many integer) RETURNS TABLE (nr integer, x double precision) LANGUAGE sql IMMUTABLE AS $$
    SELECT i, 1000 * power((('x' || substr(md5(seed || i), 1, 8))::bit(32)::bigint + 1) / 4294967297.0::double precision, 5)
    FROM generate_series(1, how_many) AS i
$$;

CREATE FUNCTION test.fails(what text, command text, pattern text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    BEGIN
        EXECUTE command;
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM ~ pattern THEN RETURN; END IF;
        RAISE EXCEPTION '%: got the error "%"', what, SQLERRM;
    END;
    RAISE EXCEPTION '%: nothing went wrong, and it should have', what;
END $$;
```
:::

If your server needs a name and a password, set `PGHOST`, `PGUSER` and `PGPASSWORD`, as [S0](/tracks/sql-foundations/s00-setup) shows.

## Self-check

> [!CHECK]
> - Why isn't an average enough to work out the average of two groups?
> - What goes wrong with `sum(x * x)` for large numbers?
> - What does `COMBINEFUNC` make possible?
> - How can your aggregate be nearly as fast as a built-in one?

## Checkpoint

You can put averages in a box. But the average hides the worst hour of this week. Next: [F3.2: Percentiles you can merge](/tracks/sql-full-scale/f3-2-spread).
