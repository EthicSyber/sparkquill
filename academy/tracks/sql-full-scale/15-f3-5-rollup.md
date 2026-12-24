---
title: "F3.5: Forget the requests, keep the answers"
group: "Level 3: Engine (emberstat)"
summary: Roll a million requests up into small slots, answer every question from them, and throw the requests away without losing one.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

```text
$ ./stat make
1000000 requests
$ ./stat roll 2026-12-07 2026-12-14
3024 slots
$ ./stat speed week 2026-12-07 2026-12-14
         starts         | service | requests | average | half_within |  p95   |  p99   | slowest | people
------------------------+---------+----------+---------+-------------+--------+--------+---------+--------
 2026-12-07 00:00:00+00 | files   |   500000 |    60.0 |       40.05 | 175.94 | 327.06 |  3052.7 |  58317
 2026-12-07 00:00:00+00 | login   |   300000 |    17.9 |       12.06 |  52.99 |  96.55 |   722.6 |  57742
 2026-12-07 00:00:00+00 | search  |   200000 |   143.0 |       94.64 | 415.78 | 772.92 |  4354.9 |  55291
(3 rows)
$ ./stat forget 2026-12-13
857143 requests thrown away
$ ./stat speed week 2026-12-07 2026-12-14
         starts         | service | requests | average | half_within |  p95   |  p99   | slowest | people
------------------------+---------+----------+---------+-------------+--------+--------+---------+--------
 2026-12-07 00:00:00+00 | files   |   500000 |    60.0 |       40.05 | 175.94 | 327.06 |  3052.7 |  58317
 2026-12-07 00:00:00+00 | login   |   300000 |    17.9 |       12.06 |  52.99 |  96.55 |   722.6 |  57742
 2026-12-07 00:00:00+00 | search  |   200000 |   143.0 |       94.64 | 415.78 | 772.92 |  4354.9 |  55291
(3 rows)
```

Six days of requests are gone, and the report for the week hasn't changed.

## What you'll learn

- A **rollup**: small rows that can be put together for any length of time
- Working out many things at once without reading the table many times
- Running a job again without counting anything twice
- Deleting only when it's proved that nothing gets lost

## Step 1: a slot

```sql
-- One row for every ten minutes of each service: everything we want to know, and none of the requests.
CREATE SCHEMA roll;

CREATE TABLE roll.slot (
    slot     timestamptz  NOT NULL,
    service  text         NOT NULL,
    time     stat.moments NOT NULL,
    spread   stat.spread  NOT NULL,
    people   stat.crowd   NOT NULL,
    PRIMARY KEY (slot, service)
);

-- The raw requests before this moment have been thrown away, so their slots can't be made again.
CREATE TABLE roll.edge (only_one boolean PRIMARY KEY DEFAULT true CHECK (only_one), raw_from timestamptz NOT NULL);
INSERT INTO roll.edge (raw_from) VALUES ('-infinity');

CREATE INDEX request_at ON raw.request (at);
```

One row for every ten minutes of each service. It has the three types from the last lessons. An hour is six of these rows, and a week is 1,008 for each service.

How long should a slot be? You can always put slots together, and you can never cut them. So take the shortest time that anybody will ask for. And the size of this table depends only on time. With ten times as many requests, it's nearly the same:

```sql
SELECT (SELECT count(*) FROM roll.slot) AS slots, pg_size_pretty(pg_total_relation_size('roll.slot')) AS size,
       (SELECT round(avg(pg_column_size(time)))::text || ' + ' || round(avg(pg_column_size(spread))) || ' + ' || round(avg(pg_column_size(people))) FROM roll.slot) AS bytes_for_each;
```

```text
 slots |  size   | bytes_for_each
-------+---------+----------------
  3024 | 5168 kB | 61 + 727 + 729
(1 row)
```

A crowd should have six kilobytes. PostgreSQL compresses large values when it stores them, and a board that's nearly empty can be made very small.

## Step 2: fill it

```sql
-- What the slots between two moments should say, worked out from the requests. The groups are made by
-- PostgreSQL itself, and our own code only sees a few rows for each slot.
CREATE FUNCTION code.slots(first timestamptz, last timestamptz) RETURNS SETOF roll.slot LANGUAGE sql STABLE AS $$
    WITH r AS MATERIALIZED (
        SELECT code.slot(at) AS slot, service, person, ms FROM raw.request WHERE at >= first AND at < last
    )
    SELECT slot, service, t.time, s.spread, p.people
    FROM (SELECT slot, service, stat.moments(count(ms), avg(ms), var_pop(ms), min(ms), max(ms)) AS time FROM r GROUP BY slot, service) t
    JOIN (SELECT slot, service, stat.spread(b, n ORDER BY b) AS spread
          FROM (SELECT slot, service, stat.bucket(ms) AS b, count(*) AS n FROM r GROUP BY slot, service, b) g
          GROUP BY slot, service) s USING (slot, service)
    JOIN (SELECT slot, service, stat.crowd(hole) AS people
          FROM (SELECT DISTINCT slot, service, stat.hole(person::text) AS hole FROM r) h
          GROUP BY slot, service) p USING (slot, service)
$$;
```

Three groups are made from the same requests. `MATERIALIZED` makes PostgreSQL read them once and keep them for all three. In each of the three, the inner query does the hard work with `GROUP BY` or `DISTINCT`, and our own aggregates get what's left.

This isn't a style question. If `stat.crowd` were called for each request, it would copy 6 KB a million times.

> [!NOTE]
> `ORDER BY b` inside of `stat.spread(b, n ORDER BY b)` lets the array grow only at its end. That's a little faster. And two spreads with the same content are then stored in the same way, so the tests can compare them as text.

## Step 3: run it again, any time

Requests come late, a job fails halfway, somebody runs it twice. If a rollup **adds** to what's there, all of these give wrong numbers. So this one replaces whole slots:

```sql
-- Make the slots of this time again, whole slots only. Running it twice changes nothing.
CREATE FUNCTION code.roll(first timestamptz, last timestamptz) RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    edge timestamptz := (SELECT raw_from FROM roll.edge FOR SHARE);
    rows bigint;
BEGIN
    first := code.slot(first);
    IF first < edge THEN RAISE EXCEPTION 'the requests before % are gone, so this can''t be done again', edge; END IF;
    IF last <> code.slot(last) THEN last := code.slot(last) + interval '10 minutes'; END IF;

    DELETE FROM roll.slot WHERE slot >= first AND slot < last;
    INSERT INTO roll.slot SELECT * FROM code.slots(first, last);
    GET DIAGNOSTICS rows = ROW_COUNT;
    RETURN format('%s slots', rows);
END $$;
```

- The start is moved down to the beginning of a slot, and the end up. A slot is always made from **all** of its requests, never from a part.
- `DELETE` and `INSERT` are in one transaction. Nobody sees the hole in between.
- Running it twice gives the same as running it once. This is called **idempotent**, and it's the best thing you can say about a nightly job. When you're not sure whether it ran, just run it.

In real life you'd run it every ten minutes for the last hour, and once each night for the last two days. Then whatever comes late is found without anybody doing anything.

## Break it: throw away the requests

The slots are there, so the requests can go: `DELETE FROM raw.request WHERE at < ...`. What can go wrong?

- A request came late, and its slot hasn't been made again since.
- The job for Wednesday failed, and nobody noticed.
- Someone runs `roll` for last week **after** the requests are gone. It deletes the good slots and makes new ones from nothing.

After the `DELETE`, no one can ever find out. So it isn't a plain `DELETE`:

```sql
-- Throw away the requests before a moment, but only if the slots have all of them.
CREATE FUNCTION code.forget(before timestamptz) RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    kept bigint; gone bigint;
BEGIN
    IF before <> code.slot(before) THEN RAISE EXCEPTION '% is in the middle of a slot', before; END IF;
    LOCK TABLE raw.request IN SHARE ROW EXCLUSIVE MODE;
    SELECT coalesce(sum((time).n), 0) INTO kept FROM roll.slot WHERE slot < before AND slot >= (SELECT raw_from FROM roll.edge);
    DELETE FROM raw.request WHERE at < before;
    GET DIAGNOSTICS gone = ROW_COUNT;
    IF gone <> kept THEN RAISE EXCEPTION 'there are % requests, and the slots know of %. Nothing has been thrown away', gone, kept; END IF;
    UPDATE roll.edge SET raw_from = greatest(raw_from, before);
    RETURN format('%s requests thrown away', gone);
END $$;
```

It counts what the slots know, and what it has deleted. If the two numbers aren't the same, the `EXCEPTION` undoes everything. Here a request comes late:

```sql
INSERT INTO raw.request VALUES ('2026-12-13 08:15+00', 'login', 7, 20);
SELECT code.forget('2026-12-13 12:00+00');
SELECT code.roll('2026-12-13 08:10+00', '2026-12-13 08:20+00');
SELECT code.forget('2026-12-13 12:00+00');
```

```text
ERROR:  there are 71430 requests, and the slots know of 71429. Nothing has been thrown away
CONTEXT:  PL/pgSQL function code.forget(timestamp with time zone) line 10 at RAISE
  roll
---------
 3 slots
(1 row)

           forget
----------------------------
 71430 requests thrown away
(1 row)
```

`roll.edge` remembers up to where the requests are gone, and `roll` refuses to go behind it:

```text
$ ./stat roll 2026-12-07 2026-12-08
ERROR:  the requests before 2026-12-13 12:00:00+00 are gone, so this can't be done again
CONTEXT:  PL/pgSQL function code.roll(timestamp with time zone,timestamp with time zone) line 7 at RAISE
```

The `LOCK TABLE ... SHARE ROW EXCLUSIVE` keeps others from writing requests while this is going on. Reading still works. And `roll` takes a `FOR SHARE` lock on the edge, so it can't run at the same time as somebody moves it.

> [!TIP]
> Deleting millions of rows takes long and leaves a lot of work for `VACUUM`. With one partition for each day, you'd check the counts in the same way, and then drop the partition. [F2.5 of Databases full scale](/tracks/databases-full-scale/f2-5-old-days) shows how.

## Step 4: one report for every length of time

```sql
-- The same report for any length of time: 'hour', 'day' or 'week'. It never looks at a request.
CREATE FUNCTION report.speed(every text, first timestamptz, last timestamptz)
RETURNS TABLE (starts timestamptz, service text, requests bigint, average numeric, half_within numeric, p95 numeric, p99 numeric, slowest numeric, people numeric)
LANGUAGE sql STABLE AS $$
    SELECT starts, service, (t).n, round((t).mean::numeric, 1), round(stat.percentile(s, 0.5)::numeric, 2), round(stat.percentile(s, 0.95)::numeric, 2),
           round(stat.percentile(s, 0.99)::numeric, 2), round((t).hi::numeric, 1), round(stat.people(p)::numeric)
    FROM (SELECT date_trunc(every, slot, 'UTC') AS starts, service, stat.merge(time) AS t, stat.merge(spread) AS s, bit_or(people) AS p
          FROM roll.slot WHERE slot >= first AND slot < last GROUP BY 1, 2) x
    ORDER BY starts, service
$$;
```

Hour, day and week are the same query. Only `date_trunc` cuts in different places. Try to do that with stored percentiles!

```sql
SET timezone = 'UTC';
\timing on
SELECT * FROM report.speed('day', '2026-12-10', '2026-12-11');
```

```text
         starts         | service | requests | average | half_within |  p95   |  p99   | slowest | people
------------------------+---------+----------+---------+-------------+--------+--------+---------+--------
 2026-12-10 00:00:00+00 | files   |    71428 |    59.9 |       40.05 | 175.94 | 327.06 |  2144.5 |  39273
 2026-12-10 00:00:00+00 | login   |    42858 |    18.1 |       12.06 |  52.99 |  98.50 |   641.5 |  29299
 2026-12-10 00:00:00+00 | search  |    28571 |   147.0 |       94.64 | 424.18 | 837.29 |  3885.3 |  22149
(3 rows)

Time: 134.189 ms
```

Do you see Thursday's problem in this report? In the day, the p99 of the search is a bit higher than usual. For the hour, you have to look at the hours:

```text
$ ./stat speed hour '2026-12-10 13:00' '2026-12-10 16:00' | grep -E 'starts|search'
         starts         | service | requests | average | half_within |  p95   |   p99   | slowest | people
 2026-12-10 13:00:00+00 | search  |     1190 |   135.4 |       94.64 | 399.47 |  645.59 |   939.6 |   1159
 2026-12-10 14:00:00+00 | search  |     1190 |   256.0 |       98.50 | 645.59 | 3072.41 |  3885.3 |   1170
 2026-12-10 15:00:00+00 | search  |     1192 |   144.3 |       96.55 | 399.47 |  788.53 |  3002.7 |   1166
```

## Step 5: is it true?

`check.sh` makes the whole week and compares the report with the requests. This is the last chance to do that, because later they're gone:

```bash
SELECT test.same('requests', r.requests::text, t.n::text), test.near('p50', r.half_within, t.p50, 0.0105), test.near('p95', r.p95, t.p95, 0.0105),
       test.near('p99', r.p99, t.p99, 0.0105), test.near('people', r.people, t.people, 0.08)
FROM report.speed('day', '2026-12-07', '2026-12-14') r
JOIN (SELECT date_trunc('day', at) AS starts, service, count(*) AS n, count(DISTINCT person) AS people, percentile_disc(0.5) WITHIN GROUP (ORDER BY ms) AS p50,
             percentile_disc(0.95) WITHIN GROUP (ORDER BY ms) AS p95, percentile_disc(0.99) WITHIN GROUP (ORDER BY ms) AS p99
      FROM raw.request GROUP BY 1, 2) t USING (starts, service);
```

The number of requests has to be exact. The percentiles may be 1 % off, plus a little for rounding. For the people it's 8 %: usually they're about 2 % off, and four times as much is so rare that you'd want to hear about it.

```text
$ ./check.sh 2>/dev/null
ok   tests/test_crowd.sql
ok   tests/test_extension.sql
ok   tests/test_moments.sql
ok   tests/test_roll.sql
ok   tests/test_spread.sql
ok   a whole week
```

## Practice

**1.** The owner wants to know in which **ten minutes** of the week the search was the slowest, by the p95. Which slots are the worst?

:::solution
```sql
SET timezone = 'UTC';
SELECT slot, (time).n AS requests, round(stat.percentile(spread, 0.95)::numeric) AS p95
FROM roll.slot WHERE service = 'search' ORDER BY stat.percentile(spread, 0.95) DESC, slot LIMIT 5;
```

```text
          slot          | requests | p95
------------------------+----------+------
 2026-12-10 14:00:00+00 |      198 | 2515
 2026-12-10 14:10:00+00 |      199 | 2515
 2026-12-10 14:50:00+00 |      198 | 2515
 2026-12-10 14:20:00+00 |      199 |  646
 2026-12-10 14:30:00+00 |      198 |  646
(5 rows)
```

Most of them should be in the bad hour on Thursday. There are only about 200 requests in a slot, so the p95 is the tenth slowest one, and that jumps around by chance. With few values, high percentiles say little.
:::

**2.** A new column is needed: the number of answers with an error. The requests of the last year are gone. What do you do?

:::answer
Add the column with NULL for old slots, and fill it from today on. NULL means "nobody counted that", and 0 would be a lie. That's the price of throwing things away: you can only answer questions that you've thought of before. That's why many teams keep the raw data for some weeks in a cheap place, even if they never look at it.
:::

**3.** Could a materialized view do all of this?

:::answer
It could do the first part. But `REFRESH` always works out everything again, so it needs all the requests forever, and it takes longer every week. A rollup only touches the slots that you name. What a materialized view gives you for free is that you can't forget a rule, because there's no code that could be wrong.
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
    # The files of an extension have to be on the server's machine, so everything runs inside its container.
    env: { PG: 'postgres:${{ matrix.postgres }}' }
    steps:
      - uses: actions/checkout@v7
      - run: shellcheck stat check.sh
      - run: docker run -d --name db -e POSTGRES_PASSWORD=ci -v "$PWD:/work" -w /work "$PG"
      - run: timeout 60 bash -c 'until docker exec db pg_isready -U postgres -h localhost; do sleep 1; done'
      - run: docker exec -e PGUSER=postgres db ./check.sh
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# The tests, and then a whole week: the report from the slots has to be close to the truth, before and after the requests are gone.
set -euo pipefail
cd "$(dirname "$0")"
./stat install > /dev/null
./stat test

export PGDATABASE=emberstat_check
dropdb --if-exists "$PGDATABASE"
./stat deploy
./stat make > /dev/null
./stat roll 2026-12-07 2026-12-14 > /dev/null
psql -X -q -v ON_ERROR_STOP=1 -f tests/tools.sql
psql -X -q -v ON_ERROR_STOP=1 -o /dev/null <<'SQL'
SET timezone = 'UTC';
SELECT test.same('requests', r.requests::text, t.n::text), test.near('p50', r.half_within, t.p50, 0.0105), test.near('p95', r.p95, t.p95, 0.0105),
       test.near('p99', r.p99, t.p99, 0.0105), test.near('people', r.people, t.people, 0.08)
FROM report.speed('day', '2026-12-07', '2026-12-14') r
JOIN (SELECT date_trunc('day', at) AS starts, service, count(*) AS n, count(DISTINCT person) AS people, percentile_disc(0.5) WITHIN GROUP (ORDER BY ms) AS p50,
             percentile_disc(0.95) WITHIN GROUP (ORDER BY ms) AS p95, percentile_disc(0.99) WITHIN GROUP (ORDER BY ms) AS p99
      FROM raw.request GROUP BY 1, 2) t USING (starts, service);
SQL
before=$(./stat speed week 2026-12-07 2026-12-14)
./stat forget 2026-12-13 > /dev/null
[ "$before" = "$(./stat speed week 2026-12-07 2026-12-14)" ] || { echo "FAIL the report has changed"; exit 1; }
echo "ok   a whole week"
dropdb "$PGDATABASE"
```
:::

:::solution code/00_schemas.sql
```sql
-- Everything in these two schemas is built again by each deploy. Tables never go in here.
DROP SCHEMA IF EXISTS code, report CASCADE;
CREATE SCHEMA code;
CREATE SCHEMA report;
```
:::

:::solution code/10_roll.sql
```sql
CREATE FUNCTION code.slot(at timestamptz) RETURNS timestamptz LANGUAGE sql IMMUTABLE AS $$
    SELECT date_bin('10 minutes', at, '2000-01-01 00:00+00')
$$;

-- What the slots between two moments should say, worked out from the requests. The groups are made by
-- PostgreSQL itself, and our own code only sees a few rows for each slot.
CREATE FUNCTION code.slots(first timestamptz, last timestamptz) RETURNS SETOF roll.slot LANGUAGE sql STABLE AS $$
    WITH r AS MATERIALIZED (
        SELECT code.slot(at) AS slot, service, person, ms FROM raw.request WHERE at >= first AND at < last
    )
    SELECT slot, service, t.time, s.spread, p.people
    FROM (SELECT slot, service, stat.moments(count(ms), avg(ms), var_pop(ms), min(ms), max(ms)) AS time FROM r GROUP BY slot, service) t
    JOIN (SELECT slot, service, stat.spread(b, n ORDER BY b) AS spread
          FROM (SELECT slot, service, stat.bucket(ms) AS b, count(*) AS n FROM r GROUP BY slot, service, b) g
          GROUP BY slot, service) s USING (slot, service)
    JOIN (SELECT slot, service, stat.crowd(hole) AS people
          FROM (SELECT DISTINCT slot, service, stat.hole(person::text) AS hole FROM r) h
          GROUP BY slot, service) p USING (slot, service)
$$;

-- Make the slots of this time again, whole slots only. Running it twice changes nothing.
CREATE FUNCTION code.roll(first timestamptz, last timestamptz) RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    edge timestamptz := (SELECT raw_from FROM roll.edge FOR SHARE);
    rows bigint;
BEGIN
    first := code.slot(first);
    IF first < edge THEN RAISE EXCEPTION 'the requests before % are gone, so this can''t be done again', edge; END IF;
    IF last <> code.slot(last) THEN last := code.slot(last) + interval '10 minutes'; END IF;

    DELETE FROM roll.slot WHERE slot >= first AND slot < last;
    INSERT INTO roll.slot SELECT * FROM code.slots(first, last);
    GET DIAGNOSTICS rows = ROW_COUNT;
    RETURN format('%s slots', rows);
END $$;

-- Throw away the requests before a moment, but only if the slots have all of them.
CREATE FUNCTION code.forget(before timestamptz) RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    kept bigint; gone bigint;
BEGIN
    IF before <> code.slot(before) THEN RAISE EXCEPTION '% is in the middle of a slot', before; END IF;
    LOCK TABLE raw.request IN SHARE ROW EXCLUSIVE MODE;
    SELECT coalesce(sum((time).n), 0) INTO kept FROM roll.slot WHERE slot < before AND slot >= (SELECT raw_from FROM roll.edge);
    DELETE FROM raw.request WHERE at < before;
    GET DIAGNOSTICS gone = ROW_COUNT;
    IF gone <> kept THEN RAISE EXCEPTION 'there are % requests, and the slots know of %. Nothing has been thrown away', gone, kept; END IF;
    UPDATE roll.edge SET raw_from = greatest(raw_from, before);
    RETURN format('%s requests thrown away', gone);
END $$;
```
:::

:::solution code/20_reports.sql
```sql
-- The same report for any length of time: 'hour', 'day' or 'week'. It never looks at a request.
CREATE FUNCTION report.speed(every text, first timestamptz, last timestamptz)
RETURNS TABLE (starts timestamptz, service text, requests bigint, average numeric, half_within numeric, p95 numeric, p99 numeric, slowest numeric, people numeric)
LANGUAGE sql STABLE AS $$
    SELECT starts, service, (t).n, round((t).mean::numeric, 1), round(stat.percentile(s, 0.5)::numeric, 2), round(stat.percentile(s, 0.95)::numeric, 2),
           round(stat.percentile(s, 0.99)::numeric, 2), round((t).hi::numeric, 1), round(stat.people(p)::numeric)
    FROM (SELECT date_trunc(every, slot, 'UTC') AS starts, service, stat.merge(time) AS t, stat.merge(spread) AS s, bit_or(people) AS p
          FROM roll.slot WHERE slot >= first AND slot < last GROUP BY 1, 2) x
    ORDER BY starts, service
$$;
```
:::

:::solution stat
```bash
#!/usr/bin/env bash
# ./stat install | deploy | make | roll FROM TO | speed hour|day|week FROM TO | forget BEFORE | test
set -euo pipefail
cd "$(dirname "$0")"
export PGDATABASE=${PGDATABASE:-emberstat} PGOPTIONS='-c client_min_messages=warning'

sql() { psql -X -q -v ON_ERROR_STOP=1 "$@"; }
fail() { echo "stat: $*" >&2; exit 2; }

# Put the files of the extension where the server looks for them. This has to run on the server's machine,
# and by somebody who may write there.
install_files() {
    local folder
    folder=$(sql -d postgres -Atc "SELECT setting || '/extension' FROM pg_config WHERE name = 'SHAREDIR'")
    cp extension/emberstat* "$folder/"
    echo "installed in $folder"
}

# Each file in tables/ runs once. The types and functions come from the extension, in its newest version.
deploy() {
    [ "$(sql -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname = '$PGDATABASE'")" = 1 ] ||
        createdb "$PGDATABASE"
    sql -c 'CREATE TABLE IF NOT EXISTS public.deployed (file text PRIMARY KEY, at timestamptz NOT NULL DEFAULT now())'
    local file steps=(-c 'CREATE EXTENSION IF NOT EXISTS emberstat' -c 'ALTER EXTENSION emberstat UPDATE')
    for file in tables/*.sql; do
        if [ "$(sql -Atc "SELECT count(*) FROM public.deployed WHERE file = '$file'")" = 0 ]; then
            steps+=(-f "$file" -c "INSERT INTO public.deployed (file) VALUES ('$file')")
        fi
    done
    for file in code/*.sql; do steps+=(-f "$file"); done
    sql --single-transaction "${steps[@]}"
}

# ask QUERY VALUE...: the values arrive as :'v1', :'v2' and so on, so nothing in them can become a command
ask() {
    local query=$1 values=() n=0
    shift
    for value in "$@"; do n=$((n + 1)); values+=(-v "v$n=$value"); done
    sql "${values[@]}" <<< "SET timezone = 'UTC'; $query"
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
    install) install_files ;;
    deploy)  deploy ;;
    make)    sql -At -f make/requests.sql ;;
    roll)    ask "SELECT code.roll(:'v1', :'v2') \\g (tuples_only format=unaligned)" "${2:?from when?}" "${3:?to when?}" ;;
    speed)   ask "SELECT * FROM report.speed(:'v1', :'v2', :'v3');" "${2:?hour, day or week?}" "${3:?from when?}" "${4:?to when?}" ;;
    forget)  ask "SELECT code.forget(:'v1') \\g (tuples_only format=unaligned)" "${2:?before when?}" ;;
    test)    run_tests ;;
    *)       fail "use install, deploy, make, roll, speed, forget or test" ;;
esac
```
:::

:::solution tables/002_slots.sql
```sql
-- One row for every ten minutes of each service: everything we want to know, and none of the requests.
CREATE SCHEMA roll;

CREATE TABLE roll.slot (
    slot     timestamptz  NOT NULL,
    service  text         NOT NULL,
    time     stat.moments NOT NULL,
    spread   stat.spread  NOT NULL,
    people   stat.crowd   NOT NULL,
    PRIMARY KEY (slot, service)
);

-- The raw requests before this moment have been thrown away, so their slots can't be made again.
CREATE TABLE roll.edge (only_one boolean PRIMARY KEY DEFAULT true CHECK (only_one), raw_from timestamptz NOT NULL);
INSERT INTO roll.edge (raw_from) VALUES ('-infinity');

CREATE INDEX request_at ON raw.request (at);
```
:::

:::solution tests/test_roll.sql
```sql
INSERT INTO raw.request
SELECT '2026-12-01 00:00+00'::timestamptz + make_interval(secs => nr * 7), CASE WHEN nr % 3 = 0 THEN 'login' ELSE 'files' END, nr * nr % 97, x
FROM test.numbers('roll', 1000);

SELECT code.roll('2026-12-01 00:00+00', '2026-12-01 02:00+00');
CREATE TEMP TABLE once AS SELECT slot, service, s::text AS all_of_it FROM roll.slot s;
SELECT code.roll('2026-12-01 00:05+00', '2026-12-01 01:01+00');
SELECT test.same('rolling again changes nothing', (SELECT count(*) FROM once FULL JOIN roll.slot s USING (slot, service) WHERE all_of_it IS DISTINCT FROM s::text)::text, '0');

-- The report from the slots, next to the truth from the requests.
SELECT test.same('requests', r.requests::text, t.n::text), test.near('average', r.average, t.mean, 0.001), test.same('slowest', r.slowest::text, t.hi::text),
       test.near('half within', r.half_within, t.p50, 0.011), test.near('p95', r.p95, t.p95, 0.011), test.near('people', r.people, t.people, 0.1)
FROM report.speed('day', '2026-12-01 00:00+00', '2026-12-02 00:00+00') r
JOIN (SELECT service, count(*) AS n, avg(ms) AS mean, round(max(ms)::numeric, 1) AS hi, percentile_disc(0.5) WITHIN GROUP (ORDER BY ms) AS p50,
             percentile_disc(0.95) WITHIN GROUP (ORDER BY ms) AS p95, count(DISTINCT person) AS people
      FROM raw.request GROUP BY service) t USING (service);

-- A request that comes late: nothing may be thrown away before its slot has been made again.
INSERT INTO raw.request VALUES ('2026-12-01 00:12+00', 'files', 1, 50);
SELECT test.fails('a slot that doesn''t know everything', $$SELECT code.forget('2026-12-01 01:00+00')$$, 'Nothing has been thrown away');
SELECT code.roll('2026-12-01 00:10+00', '2026-12-01 00:20+00');
SELECT test.same('now it can go', code.forget('2026-12-01 01:00+00'), '515 requests thrown away');
SELECT test.fails('what''s gone can''t be rolled again', $$SELECT code.roll('2026-12-01 00:00+00', '2026-12-01 02:00+00')$$, 'are gone');
SELECT test.same('the report still has them', (SELECT sum(requests) FROM report.speed('day', '2026-12-01 00:00+00', '2026-12-02 00:00+00'))::text, '1001');
```
:::

`check.sh` has to be executable: `chmod +x check.sh`.

## Self-check

> [!CHECK]
> - Why is a slot ten minutes long, and not an hour?
> - What does "idempotent" mean, and which line of `code.roll` makes it so?
> - What does `forget` compare before it lets the requests go?
> - Why is the limit in the test different for percentiles and for people?

## Checkpoint

That's level 3. You've given PostgreSQL three new types, and with them you can answer questions about data that doesn't exist any more. All of it was worked out some minutes later. In level 4 the totals are always right, at every moment, while many people write at once. That's much harder than it sounds.
