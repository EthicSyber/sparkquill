---
title: "F3.4: An extension that others can install"
group: "Level 3: Engine (emberstat)"
summary: Pack your types as a PostgreSQL extension with a version, and upgrade it while tables full of data use them.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

One command, and any database has your three types:

```sql
CREATE EXTENSION emberstat;
SELECT extname, extversion, extnamespace::regnamespace AS schema FROM pg_extension WHERE extname = 'emberstat';
SELECT stat.moments(x) FROM generate_series(1, 5) AS x;
```

```text
  extname  | extversion | schema
-----------+------------+--------
 emberstat | 1.1        | stat
(1 row)

   moments
--------------
 (5,3,10,1,5)
(1 row)
```

## What you'll learn

- What an extension is: a control file, a script, and a list of what belongs to it
- Versions, and the way from one to the next
- What a backup does with it
- Tests that look into the catalog of the database

## Break it: deploy with data

Until now, each deploy dropped the schema `stat` and built it again. That was fine, because nothing depended on it. Now somebody has a table with a column of our type:

```sql
CREATE TABLE public.kept (day date, m stat.moments);
INSERT INTO public.kept SELECT at::date, stat.moments(ms) FROM raw.request GROUP BY 1;
```

Then you repair a comment in `sql/10_moments.sql`, run `./stat deploy`, and look at the table:

```sql
SELECT * FROM public.kept ORDER BY day LIMIT 3;
```

```text
    day
------------
 2026-12-07
 2026-12-08
 2026-12-09
(3 rows)
```

The column `m` is gone, with everything in it. `DROP SCHEMA ... CASCADE` takes away all that depends on the types, and a column depends on its type. There was no error. The script had even turned off the messages.

As soon as data is stored in your types, they're no longer code that you can throw away. They need what tables need: **changes in steps, from one version to the next.** PostgreSQL has a system for exactly this.

## Step 1: three files

```text
$ ls extension
emberstat--1.0--1.1.sql
emberstat--1.0.sql
emberstat.control
```
```text
comment = 'statistics that can be stored and merged: moments, percentiles, different people'
default_version = '1.1'
schema = stat
relocatable = false
superuser = false
```

- `default_version` is what you get if you don't ask for a certain version.
- `schema` is where everything goes. PostgreSQL makes the schema if it isn't there.
- `superuser = false` says that anyone who may create things in a database can install it. Everything happens with their own rights. That's fine here, because the script only makes types and functions in SQL and PL/pgSQL.

> [!PITFALL]
> There's also `trusted = true`. It lets normal users install something that needs a superuser, and then the script runs **with the rights of a superuser**. Any name in it that isn't written out in full can then be used against you, by somebody who made a function of the same name before. If you don't need it, leave it out.

`emberstat--1.0.sql` is the first two files from `sql/`, one after the other. The first line stops people who run it by hand:

```text
$ head -1 extension/emberstat--1.0.sql
\echo This is the script of an extension. Use it with: CREATE EXTENSION emberstat \quit
```

`psql` runs `\echo` and leaves with `\quit`. `CREATE EXTENSION` skips lines that begin with `\echo`.

## Step 2: from one version to the next

Version 1.0 has moments and spreads. The crowd came later, so it's in a script that goes from 1.0 to 1.1:

```text
$ head -8 extension/emberstat--1.0--1.1.sql
\echo This is the script of an extension. Use it with: ALTER EXTENSION emberstat UPDATE \quit

-- Crowd: about how many different things there were. It has 24 boards with 2048 holes each, one bit for each hole.
-- Everybody is sent to one hole by their hash. Half of all go to board 0, a quarter to board 1, and so on.
CREATE DOMAIN stat.crowd AS bit varying(49152);

-- The hole for one value. Its hash decides, so the same value always gets the same hole. The first 1 in the
-- upper 23 bits chooses the board, and the lowest 11 bits choose the hole on it.
```

The name is all PostgreSQL needs. If somebody has 1.0, `ALTER EXTENSION emberstat UPDATE` runs this file. If somebody installs 1.1 into a new database, PostgreSQL looks for a way there: first 1.0, and then the step. Later there may be a 1.1 to 1.2, and it finds that way too.

A version that's been published is **frozen**. If you change `emberstat--1.0.sql` now, then people who installed it yesterday have something else than people who install it today, and both think they have 1.0. A mistake in 1.0 is repaired in the step to 1.1.

```sql
SELECT source, target, path FROM pg_extension_update_paths('emberstat');
```

```text
 source | target |   path
--------+--------+----------
 1.0    | 1.1    | 1.0--1.1
 1.1    | 1.0    |
(2 rows)
```

## Step 3: install it

The files have to be where the server looks. The server knows the place:

```bash
# Put the files of the extension where the server looks for them. This has to run on the server's machine,
# and by somebody who may write there.
install_files() {
    local folder
    folder=$(sql -d postgres -Atc "SELECT setting || '/extension' FROM pg_config WHERE name = 'SHAREDIR'")
    cp extension/emberstat* "$folder/"
    echo "installed in $folder"
}
```
```text
$ ./stat install
installed in /usr/share/postgresql/19/extension
```

On your own computer you may need `sudo`. If the server runs in a container, copy the folder into it and run `./stat install` there. Since PostgreSQL 18, a setting called `extension_control_path` lets the server look in other folders too, so you don't have to write into its own one.

A database that you've used in the last three lessons still has a schema `stat` that belongs to nobody. Drop it once, and then deploy:

```text
$ psql -d emberstat -c 'DROP SCHEMA stat CASCADE'
$ ./stat deploy
```

From now on, the deploy says `CREATE EXTENSION IF NOT EXISTS` and `ALTER EXTENSION ... UPDATE`, and never drops anything.

## Step 4: what belongs together

PostgreSQL remembers what the script has made. Nobody can take a single part out:

```sql
DROP FUNCTION stat.bucket(double precision);
```

```text
ERROR:  cannot drop function stat.bucket(double precision) because extension emberstat requires it
HINT:  You can drop extension emberstat instead.
```

And a backup doesn't contain the functions at all:

```text
$ pg_dump --schema-only --no-owner | grep -v '^--' | grep -E 'EXTENSION|kept|moments'
CREATE EXTENSION IF NOT EXISTS emberstat WITH SCHEMA stat;
COMMENT ON EXTENSION emberstat IS 'statistics that can be stored and merged: moments, percentiles, different people';
CREATE TABLE public.kept (
    m stat.moments
```

There's only `CREATE EXTENSION`. That's good, because the new server may have a newer version. But it also means that **the backup can only be restored where the files are installed.** Write that down next to your backup, or you'll find out on the worst day.

## Step 5: test the way, not only the goal

```sql
-- From 1.0 to 1.1 with data in a table: the data is still there, and it's still right.
DROP EXTENSION emberstat CASCADE;
CREATE EXTENSION emberstat VERSION '1.0';
CREATE TEMP TABLE kept AS
SELECT stat.moments(x) AS m, (SELECT stat.spread(b, n) FROM (SELECT stat.bucket(x) AS b, count(*) AS n FROM test.numbers('kept', 200) GROUP BY 1) g) AS s
FROM test.numbers('kept', 200);
CREATE TEMP TABLE before AS SELECT kept::text AS row FROM kept;
SELECT test.same('1.0 has no crowd', to_regtype('stat.crowd')::text, NULL);
ALTER EXTENSION emberstat UPDATE TO '1.1';
SELECT test.same('1.1 has one', to_regtype('stat.crowd')::text, 'stat.crowd');
SELECT test.same('what was stored', (SELECT kept::text FROM kept), (SELECT row FROM before));
SELECT test.same('can still be read', stat.size(s)::text, '200') FROM kept;
```

This test plays what your users do. It installs the old version, stores data, updates, and reads it. The `ROLLBACK` at the end of each test undoes even `CREATE EXTENSION`, because in PostgreSQL nearly every change of the structure can be rolled back.

The other test looks into the catalog, the tables in which PostgreSQL keeps what exists:

```sql
-- Everything that the extension has made is in its own schema.
SELECT test.same('nothing is outside of stat', (
    SELECT string_agg(o.type || ' ' || o.identity, ', ')
    FROM pg_depend d JOIN pg_extension x ON x.oid = d.refobjid AND d.refclassid = 'pg_extension'::regclass
    CROSS JOIN LATERAL pg_identify_object(d.classid, d.objid, d.objsubid) o
    WHERE x.extname = 'emberstat' AND d.deptype = 'e' AND o.type <> 'schema' AND coalesce(o.schema, 'stat') <> 'stat'), NULL);
SELECT test.same('and no half-made operator has been left behind', (
```

The second one is there because of the mistake with `COMMUTATOR` from F3.1. An operator without a function (`oprcode = 0`) is an empty shell. If I'd had this test, I'd have found it on the first day. **When a mistake has cost you time, write the test that would have found it.**

```text
$ ./stat test
ok   tests/test_crowd.sql
ok   tests/test_extension.sql
ok   tests/test_moments.sql
ok   tests/test_spread.sql
```

## Practice

**1.** You find a mistake in `stat.deviation`: for a single value it should be NULL, and not 0. How do you bring the repair to your users? Write the file.

:::solution
A new file `extension/emberstat--1.1--1.2.sql`, and `default_version = '1.2'` in the control file:

```sql
\echo This is the script of an extension. Use it with: ALTER EXTENSION emberstat UPDATE \quit

CREATE OR REPLACE FUNCTION stat.deviation(s stat.moments) RETURNS double precision LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT CASE WHEN s.n > 1 THEN sqrt(s.m2 / s.n) END
$$;
```

`CREATE OR REPLACE` keeps everything that depends on the function. Stored moments don't change, only what's worked out from them.
:::

**2.** What if you want to add a field to `stat.moments`, for the sum of the cubes? What happens to the stored ones?

:::answer
`ALTER TYPE stat.moments ADD ATTRIBUTE m3 double precision CASCADE` works, and all stored values have NULL there. Then your functions have to deal with old values forever: something plus NULL isn't known. Often it's more honest to make a second type, `moments3`, and let the old one be. The shape of a stored type is a promise that you can't take back.
:::

**3.** Somebody sends you an extension. What do you look at before you install it?

:::answer
Whether the control file has `superuser` or `trusted`, whether the script makes functions in C (`LANGUAGE C`, `MODULE_PATHNAME`), and whether there's `SECURITY DEFINER`. C code runs inside of the server and can do whatever the server can. An extension in SQL and PL/pgSQL with `superuser = false` can only do what you yourself can do.
:::

## The files

Delete the folder `sql`. Its content is now in `extension`.

:::solution extension/emberstat--1.0--1.1.sql
```sql
\echo This is the script of an extension. Use it with: ALTER EXTENSION emberstat UPDATE \quit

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

:::solution extension/emberstat--1.0.sql
```sql
\echo This is the script of an extension. Use it with: CREATE EXTENSION emberstat \quit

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

:::solution extension/emberstat.control
```text
comment = 'statistics that can be stored and merged: moments, percentiles, different people'
default_version = '1.1'
schema = stat
relocatable = false
superuser = false
```
:::

:::solution stat
```bash
#!/usr/bin/env bash
# ./stat install | deploy | make | test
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
    install) install_files ;;
    deploy)  deploy ;;
    make)    sql -At -f make/requests.sql ;;
    test)    run_tests ;;
    *)       fail "use install, deploy, make or test" ;;
esac
```
:::

:::solution tests/test_extension.sql
```sql
-- Everything that the extension has made is in its own schema.
SELECT test.same('nothing is outside of stat', (
    SELECT string_agg(o.type || ' ' || o.identity, ', ')
    FROM pg_depend d JOIN pg_extension x ON x.oid = d.refobjid AND d.refclassid = 'pg_extension'::regclass
    CROSS JOIN LATERAL pg_identify_object(d.classid, d.objid, d.objsubid) o
    WHERE x.extname = 'emberstat' AND d.deptype = 'e' AND o.type <> 'schema' AND coalesce(o.schema, 'stat') <> 'stat'), NULL);
SELECT test.same('and no half-made operator has been left behind', (
    SELECT string_agg(oprname || ' in ' || oprnamespace::regnamespace, ', ') FROM pg_operator WHERE oprcode = 0), NULL);

-- From 1.0 to 1.1 with data in a table: the data is still there, and it's still right.
DROP EXTENSION emberstat CASCADE;
CREATE EXTENSION emberstat VERSION '1.0';
CREATE TEMP TABLE kept AS
SELECT stat.moments(x) AS m, (SELECT stat.spread(b, n) FROM (SELECT stat.bucket(x) AS b, count(*) AS n FROM test.numbers('kept', 200) GROUP BY 1) g) AS s
FROM test.numbers('kept', 200);
CREATE TEMP TABLE before AS SELECT kept::text AS row FROM kept;
SELECT test.same('1.0 has no crowd', to_regtype('stat.crowd')::text, NULL);
ALTER EXTENSION emberstat UPDATE TO '1.1';
SELECT test.same('1.1 has one', to_regtype('stat.crowd')::text, 'stat.crowd');
SELECT test.same('what was stored', (SELECT kept::text FROM kept), (SELECT row FROM before));
SELECT test.same('can still be read', stat.size(s)::text, '200') FROM kept;
```
:::

These files aren't needed any more:

```bash
rm sql/00_schema.sql sql/10_moments.sql sql/20_spread.sql sql/30_crowd.sql
```

## Self-check

> [!CHECK]
> - Why did the column disappear when the schema was dropped?
> - Why may you never change a version that's been published?
> - What's in a backup of a database with an extension, and what isn't?
> - How does PostgreSQL get to 1.1 if there's only a script for 1.0 and one step?

## Checkpoint

The types are safe to build on. Now for the reason why we made them: [F3.5: Forget the requests, keep the answers](/tracks/sql-full-scale/f3-5-rollup).
