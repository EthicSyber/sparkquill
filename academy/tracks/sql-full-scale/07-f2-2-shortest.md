---
title: "F2.2: The shortest way to the crown"
group: "Level 2: Strong (flarepath)"
summary: Find the shortest and the cheapest way through a graph of thousands of nodes, and see why the obvious recursive query can't.
decks: [sql]
tags: [sql, postgresql, blue-team]
---
## What you'll build

"`u0001` can take over the company" is hard to believe. Nobody will act on it until you show the way:

```text
$ ./path way u0001 crown
 nr | from_here |    how     | to_there
----+-----------+------------+-----------
  1 | u0001     | member of  | proj-120
  2 | proj-120  | admin on   | srv-034
  3 | srv-034   | signed in  | u4704
  4 | u4704     | member of  | proj-023
  5 | proj-023  | admin on   | srv-124
  6 | srv-124   | signed in  | u0754
  7 | u0754     | member of  | proj-274
  8 | proj-274  | admin on   | srv-164
  9 | srv-164   | signed in  | u3883
 10 | u3883     | member of  | proj-257
 11 | proj-257  | member of  | proj-042
 12 | proj-042  | can add to | helpdesk
 13 | helpdesk  | can reset  | svc-print
 14 | svc-print | member of  | print
 15 | print     | can add to | backup
 16 | backup    | admin on   | srv-vault
 17 | srv-vault | signed in  | adm-2
 18 | adm-2     | member of  | crown
(18 rows)
```

Eighteen steps, and each one of them looks harmless. No person planned this. No person would ever have found it by reading lists.

## What you'll learn

- Why "find all ways and take the shortest" can't work
- Going out ring by ring, in PL/pgSQL
- Turning "how did I get here?" into a way
- When steps have a price: better answers replace worse ones
- Three programs that check each other

## Break it: all the ways

The last lesson ended with a query that follows every way without circles. Then you only have to take the shortest one. How many ways are there?

```sql
\timing on
WITH RECURSIVE walk (id, steps, way) AS (
    SELECT code.id('u0001'), 0, ARRAY[code.id('u0001')]
    UNION ALL
    SELECT e.dst, steps + 1, way || e.dst FROM walk w JOIN net.edge e ON e.src = w.id
    WHERE e.dst <> ALL (way) AND steps < 26
)
SELECT steps, count(*) AS ways, count(DISTINCT id) AS places FROM walk
WHERE steps IN (10, 14, 18, 22, 26) GROUP BY steps ORDER BY steps;
```

```text
 steps |  ways  | places
-------+--------+--------
    10 |     36 |     34
    14 |   2222 |   2193
    18 |  28100 |   4752
    22 | 187808 |   5136
    26 | 836412 |   5140
(5 rows)

Time: 6930.067 ms (00:06.930)
```

There are about 5,000 places to find. After 26 steps, the query has already followed two and a half million ways to get to them, and with every four steps there are at least four times as many. The longest ways in this net have far more than 26 steps. This query isn't slow. It will never finish.

The mistake is that it doesn't know what it knows. If you've been at `helpdesk` after 12 steps, a second way that gets there after 15 can't be part of a shortest way to anywhere. You can forget it at once. But a recursive query can't look at everything it has found so far. It only sees the last round.

## Step 1: rings

So we write the loop ourselves. Start with one node. Its neighbours are ring 1. The neighbours of ring 1 that we **haven't seen yet** are ring 2. A node belongs to the first ring that touches it, and that's its distance.

```sql
-- One thing we have reached: in how many steps, and the last edge of the way.
CREATE TYPE code.hop AS (id integer, hops integer, src integer, how text);

-- The fewest steps to everything that can be reached. Goes out ring by ring, and never back.
CREATE FUNCTION code.rings(start integer) RETURNS SETOF code.hop LANGUAGE plpgsql STABLE AS $$
DECLARE
    ring code.hop[] := ARRAY[(start, 0, NULL, NULL)::code.hop];
    seen integer[]  := ARRAY[start];
    n    integer    := 0;
BEGIN
    WHILE ring IS NOT NULL LOOP
        RETURN QUERY SELECT * FROM unnest(ring);
        n := n + 1;
        SELECT array_agg((dst, n, src, how)::code.hop) INTO ring
        FROM (SELECT DISTINCT ON (e.dst) e.dst, e.src, e.how
              FROM unnest(ring) AS r JOIN net.edge e ON e.src = r.id
              WHERE e.dst NOT IN (SELECT unnest(seen))
              ORDER BY e.dst, e.src, e.how) x;
        seen := seen || ARRAY(SELECT id FROM unnest(ring));
    END LOOP;
END $$;
```

- `ring` is an array of small rows, and `unnest` makes a table out of it. The function needs no temporary table, so many people can call it at once, and it can be used inside of other queries.
- `DISTINCT ON (e.dst)` keeps one edge for each new node. If two nodes of the last ring lead to the same place, one of them is enough. The `ORDER BY` decides which, so that you always get the same way.
- `NOT IN (SELECT unnest(seen))` is the memory that the recursive query didn't have.

```sql
\timing on
SELECT count(*) AS places, max(hops) AS farthest FROM code.rings(code.id('u0001'));
```

```text
 places | farthest
--------+----------
   5145 |       18
(1 row)

Time: 16.995 ms
```

Every node is visited once, and every edge is looked at once. This is **breadth-first search**. It finds everything in less time than the query above needs for its first million ways.

> [!PITFALL]
> `x NOT IN (SELECT ...)` gives no rows at all if the list has a NULL in it. Here that can't happen, because `id` is a primary key. With other columns, use `NOT EXISTS`.

## Step 2: the way back

Each node remembers the edge that found it. To get the way from `u0001` to `crown`, begin at the **end** and ask each node where it came from:

```sql
-- Walk back from the goal to the start, and turn the steps around.
CREATE FUNCTION report.way(a text, b text) RETURNS TABLE (nr bigint, from_here text, how text, to_there text) LANGUAGE sql STABLE AS $$
    WITH RECURSIVE ways AS MATERIALIZED (SELECT * FROM code.rings(code.id(a))),
    back AS (
        SELECT * FROM ways WHERE id = code.id(b)
        UNION ALL
        SELECT w.* FROM back JOIN ways w ON w.id = back.src
    )
    SELECT back.hops, f.name, back.how, t.name
    FROM back JOIN net.node f ON f.id = back.src JOIN net.node t ON t.id = back.id
    ORDER BY back.hops
$$;
```

Now the recursive query is the right tool, because each node has exactly one edge that found it. There's nothing to branch, and no circle. `MATERIALIZED` makes sure that the search runs once, and not again for every step back.

## Step 3: not every step is the same

Eighteen steps: is that a lot? Being a member of a group isn't a step at all. You have the rights already. Setting a new password for somebody makes noise, because they can't sign in the next morning. An attacker would rather take three quiet steps than a loud one. So each kind of edge gets a price:

```sql
-- What a step costs an attacker. Being a member is free. Taking over a session needs time and makes noise.
CREATE FUNCTION code.cost(how text) RETURNS integer LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE how WHEN 'member of' THEN 0 WHEN 'can add to' THEN 2 WHEN 'admin on' THEN 1 WHEN 'can reset' THEN 5 WHEN 'signed in' THEN 3 END
$$;
```

These prices are an opinion. That's why they're in one place, where you can discuss them.

With prices, rings don't work any more. Whoever arrives first isn't always the cheapest. So we need another idea: **write down the best offer so far, and replace it when a better one comes.**

```sql
-- The cheapest way to everything. Better ways replace worse ones until nothing gets better any more.
CREATE FUNCTION code.cheapest(start integer) RETURNS TABLE (id integer, cost integer, src integer, how text) LANGUAGE plpgsql AS $$
#variable_conflict use_column
DECLARE
    better integer[] := ARRAY[start];
BEGIN
    CREATE TEMP TABLE IF NOT EXISTS best (id integer PRIMARY KEY, cost integer, src integer, how text);
    TRUNCATE best;
    INSERT INTO best VALUES (start, 0);
    WHILE cardinality(better) > 0 LOOP
        WITH offer AS (
            SELECT DISTINCT ON (e.dst) e.dst, b.cost + code.cost(e.how) AS cost, e.src, e.how
            FROM best b JOIN net.edge e ON e.src = b.id
            WHERE b.id = ANY (better)
            ORDER BY e.dst, 2, e.src, e.how
        ), taken AS (
            INSERT INTO best SELECT * FROM offer
            ON CONFLICT (id) DO UPDATE SET (cost, src, how) = (excluded.cost, excluded.src, excluded.how)
            WHERE excluded.cost < best.cost
            RETURNING id
        )
        SELECT array_agg(id) INTO better FROM taken;
    END LOOP;
    RETURN QUERY SELECT * FROM best;
END $$;
```

The heart of it is `ON CONFLICT (id) DO UPDATE ... WHERE excluded.cost < best.cost`. If the node is new, it gets a row. If it's known, the row changes only if the offer is better. `RETURNING` gives back only rows that were really written. So `better` holds exactly the nodes from which it's worth looking again.

It ends because prices are never negative. A circle can't make anything cheaper.

```text
$ ./path cheap u0001 crown
 nr | from_here |    how     | to_there | cost_so_far
----+-----------+------------+----------+-------------
  1 | u0001     | member of  | proj-120 |           0
  2 | proj-120  | admin on   | srv-034  |           1
  3 | srv-034   | signed in  | u4704    |           4
  4 | u4704     | member of  | proj-023 |           4
  5 | proj-023  | admin on   | srv-124  |           5
  6 | srv-124   | signed in  | u0754    |           8
  7 | u0754     | member of  | proj-274 |           8
  8 | proj-274  | admin on   | srv-164  |           9
  9 | srv-164   | signed in  | u3883    |          12
 10 | u3883     | member of  | proj-257 |          12
 11 | proj-257  | member of  | proj-042 |          12
 12 | proj-042  | can add to | helpdesk |          14
 13 | helpdesk  | admin on   | ws-0306  |          15
 14 | ws-0306   | signed in  | u0306    |          18
 15 | u0306     | member of  | proj-131 |          18
 16 | proj-131  | admin on   | srv-233  |          19
 17 | srv-233   | signed in  | adm-3    |          22
 18 | adm-3     | member of  | crown    |          22
(18 rows)
```

It has just as many steps, and the last ones are different. Up to `helpdesk` it's the same. Then the shortest way sets a new password, which costs 5. The cheap one goes over a workstation and finds another administrator. If you'd only fixed the first way, this one would still be open.

> [!NOTE]
> This function uses a temporary table, so it can't be `STABLE`, and you can't call it twice in one query. `code.rings` has no such limits. Take the simpler tool when it's enough.

## Step 4: three programs, one truth

Now there are three programs that walk through the net: `reach` from F2.1, `rings`, and `cheapest`. They work in different ways, and that's a gift for testing. On any net they have to agree:

```sql
-- Three programs, one truth. The rings must reach exactly what the walk reaches, and with a price
-- of 1 for every step, the cheapest way has to be as long as the shortest one.
CREATE OR REPLACE FUNCTION code.cost(how text) RETURNS integer LANGUAGE sql IMMUTABLE AS $$ SELECT 1 $$;
DO $$
DECLARE
    wrong bigint;
BEGIN
    FOR i IN 1..40 LOOP
        CALL test.random_net('net' || i, 30, 20 + i * 2);
        SELECT count(*) INTO wrong FROM code.reach(code.id('n0')) a FULL JOIN code.rings(code.id('n0')) b USING (id)
        FULL JOIN code.cheapest(code.id('n0')) c USING (id)
        WHERE a.id IS NULL OR b.id IS NULL OR b.hops IS DISTINCT FROM c.cost;
        PERFORM test.same('net ' || i, wrong::text, '0');
    END LOOP;
END $$;
```

All three must find the same places. And if every step costs 1, then the cheapest way is as long as the shortest one. `test.random_net` makes forty nets, from nearly empty to very dense. The test puts its own `code.cost` in place of the real one, and the `ROLLBACK` at the end brings the real one back.

```text
$ ./path test
ok   tests/test_cost.sql
ok   tests/test_load.sql
ok   tests/test_walk.sql
ok   tests/test_ways.sql
```

## Practice

**1.** What's the place that's farthest away from `u0001`, and how many places are there in each ring? Which ring do you notice?

:::solution
```sql
SELECT hops, count(*) AS places FROM code.rings(code.id('u0001')) GROUP BY hops HAVING count(*) > 40 ORDER BY hops;
```

```text
 hops | places
------+--------
   12 |     46
   13 |   2142
   14 |   2123
   15 |    270
   16 |    279
   17 |    150
(6 rows)
```

Ring 13 has suddenly more than 2,000 places, after 46 in the ring before. That's `helpdesk`, with admin rights on the machines of 25 teams. In a graph like this, a few nodes with very many edges make the world small.
:::

**2.** Is there a way from `crown` to `u0001`, too? Why does the answer have nothing to do with the first way?

:::solution
```text
$ ./path way crown u0001 | tail -1
```

There's none. An edge has a direction, so the way back is a different question. `crown` runs the servers, and `u0001` is only signed in on their own machine.
:::

**3.** What happens in `code.cheapest` if somebody gives `can reset` the price `-1`?

:::answer
If such an edge is part of a circle, each round around it is cheaper than the one before, and the loop never ends. Even without a circle, "negative effort" has no meaning here. A `CHECK` can't protect a function, but a test can: `SELECT test.same('no step pays you', (min(code.cost(how)) >= 0)::text, 'true') FROM net.power`.
:::

## The files

:::solution code/30_ways.sql
```sql
-- One thing we have reached: in how many steps, and the last edge of the way.
CREATE TYPE code.hop AS (id integer, hops integer, src integer, how text);

-- The fewest steps to everything that can be reached. Goes out ring by ring, and never back.
CREATE FUNCTION code.rings(start integer) RETURNS SETOF code.hop LANGUAGE plpgsql STABLE AS $$
DECLARE
    ring code.hop[] := ARRAY[(start, 0, NULL, NULL)::code.hop];
    seen integer[]  := ARRAY[start];
    n    integer    := 0;
BEGIN
    WHILE ring IS NOT NULL LOOP
        RETURN QUERY SELECT * FROM unnest(ring);
        n := n + 1;
        SELECT array_agg((dst, n, src, how)::code.hop) INTO ring
        FROM (SELECT DISTINCT ON (e.dst) e.dst, e.src, e.how
              FROM unnest(ring) AS r JOIN net.edge e ON e.src = r.id
              WHERE e.dst NOT IN (SELECT unnest(seen))
              ORDER BY e.dst, e.src, e.how) x;
        seen := seen || ARRAY(SELECT id FROM unnest(ring));
    END LOOP;
END $$;

-- What a step costs an attacker. Being a member is free. Taking over a session needs time and makes noise.
CREATE FUNCTION code.cost(how text) RETURNS integer LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE how WHEN 'member of' THEN 0 WHEN 'can add to' THEN 2 WHEN 'admin on' THEN 1 WHEN 'can reset' THEN 5 WHEN 'signed in' THEN 3 END
$$;

-- The cheapest way to everything. Better ways replace worse ones until nothing gets better any more.
CREATE FUNCTION code.cheapest(start integer) RETURNS TABLE (id integer, cost integer, src integer, how text) LANGUAGE plpgsql AS $$
#variable_conflict use_column
DECLARE
    better integer[] := ARRAY[start];
BEGIN
    CREATE TEMP TABLE IF NOT EXISTS best (id integer PRIMARY KEY, cost integer, src integer, how text);
    TRUNCATE best;
    INSERT INTO best VALUES (start, 0);
    WHILE cardinality(better) > 0 LOOP
        WITH offer AS (
            SELECT DISTINCT ON (e.dst) e.dst, b.cost + code.cost(e.how) AS cost, e.src, e.how
            FROM best b JOIN net.edge e ON e.src = b.id
            WHERE b.id = ANY (better)
            ORDER BY e.dst, 2, e.src, e.how
        ), taken AS (
            INSERT INTO best SELECT * FROM offer
            ON CONFLICT (id) DO UPDATE SET (cost, src, how) = (excluded.cost, excluded.src, excluded.how)
            WHERE excluded.cost < best.cost
            RETURNING id
        )
        SELECT array_agg(id) INTO better FROM taken;
    END LOOP;
    RETURN QUERY SELECT * FROM best;
END $$;

-- Walk back from the goal to the start, and turn the steps around.
CREATE FUNCTION report.way(a text, b text) RETURNS TABLE (nr bigint, from_here text, how text, to_there text) LANGUAGE sql STABLE AS $$
    WITH RECURSIVE ways AS MATERIALIZED (SELECT * FROM code.rings(code.id(a))),
    back AS (
        SELECT * FROM ways WHERE id = code.id(b)
        UNION ALL
        SELECT w.* FROM back JOIN ways w ON w.id = back.src
    )
    SELECT back.hops, f.name, back.how, t.name
    FROM back JOIN net.node f ON f.id = back.src JOIN net.node t ON t.id = back.id
    ORDER BY back.hops
$$;

CREATE FUNCTION report.cheap(a text, b text) RETURNS TABLE (nr bigint, from_here text, how text, to_there text, cost_so_far integer) LANGUAGE sql AS $$
    WITH RECURSIVE ways AS MATERIALIZED (SELECT * FROM code.cheapest(code.id(a))),
    back AS (
        SELECT 0 AS n, w.* FROM ways w WHERE id = code.id(b)
        UNION ALL
        SELECT n + 1, w.* FROM back JOIN ways w ON w.id = back.src
    )
    SELECT row_number() OVER (ORDER BY n DESC), f.name, back.how, t.name, back.cost
    FROM back JOIN net.node f ON f.id = back.src JOIN net.node t ON t.id = back.id
    ORDER BY 1
$$;
```
:::

:::solution path
```bash
#!/usr/bin/env bash
# ./path deploy | load data/small.csv | make | from USER | way FROM TO | cheap FROM TO | test
set -euo pipefail
cd "$(dirname "$0")"
export PGDATABASE=${PGDATABASE:-flarepath} PGOPTIONS='-c client_min_messages=warning'

sql() { psql -X -q -v ON_ERROR_STOP=1 "$@"; }
fail() { echo "path: $*" >&2; exit 2; }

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
CREATE TEMP TABLE incoming (from_kind text, from_name text, how text, to_kind text, to_name text);
\\copy incoming FROM '$1' WITH (FORMAT csv, HEADER match)
SELECT code.take_in();
COMMIT;
SQL
}

# ask QUERY VALUE...: the values arrive as :'v1', :'v2' and so on, so no name can ever become a command
ask() {
    local query=$1 values=() n=0
    shift
    for value in "$@"; do n=$((n + 1)); values+=(-v "v$n=$value"); done
    sql "${values[@]}" <<< "$query"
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
    make)   sql -At -f make/company.sql ;;
    from)   ask "SELECT * FROM report.from_here(:'v1');" "${2:?which account?}" ;;
    way)    ask "SELECT * FROM report.way(:'v1', :'v2');" "${2:?from where?}" "${3:?to where?}" ;;
    cheap)  ask "SELECT * FROM report.cheap(:'v1', :'v2');" "${2:?from where?}" "${3:?to where?}" ;;
    test)   run_tests ;;
    *)      fail "use deploy, load FILE, make, from USER, way FROM TO, cheap FROM TO or test" ;;
esac
```
:::

:::solution tests/test_cost.sql
```sql
CALL test.net('ab bc cd ad');
UPDATE net.edge SET how = 'can add to' WHERE src = code.id('a') AND dst = code.id('d');
SELECT test.same('three free steps are cheaper than one that costs 2',
    (SELECT string_agg(from_here, '' ORDER BY nr) || ' ' || max(cost_so_far) FROM report.cheap('a', 'd')), 'abc 0');
```
:::

:::solution tests/test_ways.sql
```sql
CREATE FUNCTION pg_temp.way(a text, b text) RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(from_here, '' ORDER BY nr) || b FROM report.way(a, b)
$$;
CALL test.net('ab bc cd de ae');
SELECT test.same('the short way', pg_temp.way('a', 'e'), 'ae');
SELECT test.same('the other direction is closed', pg_temp.way('e', 'a'), NULL);
CALL test.net('ab ba bc cb cd');
SELECT test.same('loops don''t matter', pg_temp.way('a', 'd'), 'abcd');

-- Three programs, one truth. The rings must reach exactly what the walk reaches, and with a price
-- of 1 for every step, the cheapest way has to be as long as the shortest one.
CREATE OR REPLACE FUNCTION code.cost(how text) RETURNS integer LANGUAGE sql IMMUTABLE AS $$ SELECT 1 $$;
DO $$
DECLARE
    wrong bigint;
BEGIN
    FOR i IN 1..40 LOOP
        CALL test.random_net('net' || i, 30, 20 + i * 2);
        SELECT count(*) INTO wrong FROM code.reach(code.id('n0')) a FULL JOIN code.rings(code.id('n0')) b USING (id)
        FULL JOIN code.cheapest(code.id('n0')) c USING (id)
        WHERE a.id IS NULL OR b.id IS NULL OR b.hops IS DISTINCT FROM c.cost;
        PERFORM test.same('net ' || i, wrong::text, '0');
    END LOOP;
END $$;
```
:::

## Self-check

> [!CHECK]
> - Why can't a recursive query do a breadth-first search on a big net?
> - Why is the way built from the end to the start?
> - What does `RETURNING` give you after `ON CONFLICT DO UPDATE ... WHERE`?
> - Why do rings fail as soon as steps have different prices?

## Checkpoint

You can show anyone their way to the crown. But there are 5,000 accounts, and you don't want to ask 5,000 times. Next: [F2.3: Everyone at once](/tracks/sql-full-scale/f2-3-exposed).
