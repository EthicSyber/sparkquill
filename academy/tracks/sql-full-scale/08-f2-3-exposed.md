---
title: "F2.3: Everyone at once"
group: "Level 2: Strong (flarepath)"
summary: Ask one question backwards in place of 5,000 forwards, and pack the answer for everybody into rows of bits.
decks: [sql]
tags: [sql, postgresql, blue-team]
---
## What you'll build

One account that gets to the crown is an accident. How many are there?

```text
$ ./path exposed
 hops | accounts | so_far | for_example
------+----------+--------+-------------
    4 |       37 |     37 | svc-backup
    5 |        1 |     38 | svc-print
    7 |       58 |     96 | u0051
    8 |       38 |    134 | u0011
    9 |       44 |    178 | u0119
   10 |       62 |    240 | u0017
   11 |      119 |    359 | u0027
   12 |      112 |    471 | u0007
   13 |      198 |    669 | u0005
   14 |      293 |    962 | u0013
   15 |      233 |   1195 | u0012
   16 |      488 |   1683 | u0018
   17 |      517 |   2200 | u0009
   18 |      238 |   2438 | u0001
   19 |      382 |   2820 | u0060
   20 |      352 |   3172 | u0010
   21 |      168 |   3340 | u0025
   22 |      162 |   3502 | u0003
   23 |       94 |   3596 | u0022
   24 |       84 |   3680 | u0004
   25 |       10 |   3690 | u0287
   26 |       65 |   3755 | u0135
   27 |       20 |   3775 | u0181
   29 |        8 |   3783 | u0469
(24 rows)
```

3,783 of 5,000. In this company, three out of four people can take over everything, and the nearest one needs four steps.

The second question of this lesson is the opposite one. If an account is lost, how much is lost with it? That's its **blast radius**:

```text
$ ./path blast
 machines | accounts | for_example
----------+----------+-------------
     2477 |     3786 | adm-1
        7 |        2 | u1311
        6 |        2 | u4131
        5 |        8 | u0350
        4 |       44 | u0218
        3 |       64 | u0028
        2 |       89 | u0006
        1 |      311 | u0052
        0 |      699 | u0008
(9 rows)
```

There's hardly anything in between. Either you get a handful of machines, or you get 2,477.

## What you'll learn

- Turning a question around when many ask for the same goal
- Leaving out edges without deleting them
- Working out the answer for every node in one go
- `bit varying`, `bit_or` and `bit_count`: thousands of yes/no answers in one value

## Break it: ask 5,000 times

You have a function that finds everything one account can reach. So call it for each account:

```sql
\timing on
SELECT count(*) AS asked, count(*) FILTER (WHERE EXISTS (SELECT FROM code.reach(n.id) r WHERE r.id = code.crown())) AS exposed
FROM net.node n WHERE kind = 'user' AND name BETWEEN 'u0001' AND 'u0200';
```

```text
 asked | exposed
-------+---------
   200 |     161
(1 row)

Time: 2787.413 ms (00:02.787)
```

That was for 200 accounts. All 5,000 would take 25 times as long. And most of it is the same work, because nearly everybody goes through `helpdesk`, and from there it's always the same 5,000 places.

## Step 1: turn it around

All these accounts want to go to **one** place. So start there and go backwards. Who gets to `crown` in one step? Who gets to one of those in one step? It's the same search in rings, only `src` and `dst` change places:

```sql
-- The same rings, but against the edges: who can get HERE, in how many steps, and what's their first one.
-- Edges in "without" are treated as if they didn't exist.
CREATE FUNCTION code.toward(goal integer, without net.edge[] DEFAULT '{}')
RETURNS TABLE (id integer, hops integer, how text, next integer) LANGUAGE plpgsql STABLE AS $$
#variable_conflict use_column
DECLARE
    ring integer[] := ARRAY[goal];
    seen integer[] := ARRAY[goal];
    n    integer   := 0;
    step code.hop[];
BEGIN
    id := goal; hops := 0;
    RETURN NEXT;
    LOOP
        n := n + 1;
        SELECT array_agg((src, n, dst, how)::code.hop) INTO step
        FROM (SELECT DISTINCT ON (e.src) e.src, e.dst, e.how
              FROM net.edge e
              WHERE e.dst = ANY (ring) AND e.src NOT IN (SELECT unnest(seen))
                AND NOT (cardinality(without) > 0 AND e = ANY (without))
              ORDER BY e.src, e.dst, e.how) x;
        EXIT WHEN step IS NULL;
        RETURN QUERY SELECT s.id, s.hops, s.how, s.src FROM unnest(step) AS s;
        ring := ARRAY(SELECT s.id FROM unnest(step) AS s);
        seen := seen || ring;
    END LOOP;
END $$;
```

```sql
\timing on
SELECT count(*) FROM code.toward(code.crown());
```

```text
 count
-------
  7991
(1 row)

Time: 43.656 ms
```

One search, and we have the answer for every account at once. `next` says for each node where to go from there, so this also knows the shortest way for everybody.

This is where the second index from F2.1 is needed, the one on `(dst, how, src)`. Backwards, each round asks "which edges end here?"

> [!TIP]
> Many starts and one goal: search backwards. One start and many goals: search forwards. Before you make a query faster, ask whether you can turn it around.

`without` is a list of edges that the search ignores. It isn't used yet. In F2.4 it lets you ask "what if this edge didn't exist?" without touching the table.

## Step 2: who counts as exposed?

```sql
-- What nobody may reach, unless they're a member of it.
CREATE FUNCTION code.crown() RETURNS integer LANGUAGE sql STABLE AS $$
    SELECT id FROM net.node WHERE name = 'crown'
$$;

-- The accounts that can get to the crown and shouldn't be able to.
CREATE FUNCTION code.exposed(without net.edge[] DEFAULT '{}')
RETURNS TABLE (id integer, name text, hops integer) LANGUAGE sql STABLE AS $$
    SELECT t.id, n.name, t.hops
    FROM code.toward(code.crown(), without) t JOIN net.node n USING (id)
    WHERE n.kind = 'user'
      AND NOT EXISTS (SELECT FROM net.edge e WHERE (e.src, e.how, e.dst) = (t.id, 'member of', code.crown()))
$$;

CREATE VIEW report.exposed AS
SELECT hops, count(*) AS accounts, sum(count(*)) OVER (ORDER BY hops) AS so_far, min(name) AS for_example
FROM code.exposed() GROUP BY hops ORDER BY hops;
```

Three accounts are members of `crown`, because that's their job. They're not a finding, so `NOT EXISTS` leaves them out. Everybody else in the list is one.

`sum(count(*)) OVER (ORDER BY hops)` is a running total over groups. First `GROUP BY` counts, and then the window adds up the counts.

## Step 3: the answer for everyone, in bits

For the blast radius there's no single goal. We want to know, for each of 10,800 nodes, **which** of 5,400 machines it can reach. As rows, that would be up to 58 million, and most of them would say the same.

But for one node, the answer is a list of yes and no, one for each machine. That's a row of 5,400 bits, and it fits into 700 bytes. PostgreSQL has a type for it, `bit varying`, and it can do in one step what matters here: `a | b` has a 1 wherever `a` or `b` has one.

Each machine gets a place in the row, and then everybody learns from their neighbours:

```sql
-- For everything at once: which machines can be reached from here? One bit for each machine.
-- In each round, everyone takes over what their neighbours have learned in the round before.
CREATE FUNCTION code.blast() RETURNS TABLE (id integer, machines bit varying) LANGUAGE plpgsql AS $$
#variable_conflict use_column
DECLARE
    wide integer := (SELECT count(*) FROM code.machines());
    news bigint;
BEGIN
    CREATE TEMP TABLE IF NOT EXISTS knows (id integer PRIMARY KEY, bits bit varying, fresh boolean);
    TRUNCATE knows;
    INSERT INTO knows SELECT n.id, CASE WHEN place IS NULL THEN repeat('0', wide)::varbit
                                        ELSE set_bit(repeat('0', wide)::varbit, place, 1) END, place IS NOT NULL
    FROM net.node n LEFT JOIN code.machines() m USING (id);
    LOOP
        UPDATE knows k SET bits = k.bits | coalesce(o.bits, k.bits), fresh = o.bits IS NOT NULL AND k.bits | o.bits <> k.bits
        FROM knows old
        LEFT JOIN (SELECT e.src, bit_or(f.bits) AS bits
                   FROM net.edge e JOIN knows f ON f.id = e.dst AND f.fresh GROUP BY e.src) o ON o.src = old.id
        WHERE k.id = old.id AND (old.fresh OR o.bits IS NOT NULL);
        SELECT count(*) INTO news FROM knows WHERE fresh;
        EXIT WHEN news = 0;
    END LOOP;
    RETURN QUERY SELECT k.id, k.bits FROM knows k;
END $$;
```

At the start, each machine knows only itself. In each round, a node takes over the bits of everything it has an edge to. `bit_or` is the aggregate that puts many rows of bits together.

`fresh` makes it fast enough. A node that learned nothing new in the last round has nothing to tell its neighbours, so they don't ask. When nobody is fresh, everybody knows everything they'll ever know. You don't need to think about circles at all: in a circle, the bits go around once, and then nothing changes any more.

```sql
\timing on
SELECT count(*) AS nodes, sum(bit_count(machines)) AS pairs, pg_size_pretty(sum(length(machines) / 8)) AS bytes FROM code.blast();
```

```text
 nodes |  pairs   |  bytes
-------+----------+---------
 10771 | 19799303 | 7100 kB
(1 row)

Time: 4941.735 ms (00:04.942)
```

Twenty million pairs in a few seconds, and 7 MB. `bit_count` counts the ones.

> [!NOTE]
> Rows of bits are good for "is it in there?", "how many?" and "either of them". They're bad if there are millions of places and only a few ones in each row. For that, a table with one row for each pair is smaller.

## Step 4: tests

```sql
-- Backwards from the goal, or forwards from every start: the answer has to be the same.
DO $$
DECLARE
    goal integer; wrong bigint;
BEGIN
    FOR i IN 1..15 LOOP
        CALL test.random_net('back' || i, 25, 20 + i * 3);
        goal := code.id('n0');
        SELECT count(*) INTO wrong
        FROM (SELECT n.id, r.hops FROM net.node n CROSS JOIN LATERAL code.rings(n.id) r WHERE n.name ~ '^n\d+$' AND r.id = goal) a
        FULL JOIN code.toward(goal) b USING (id, hops)
        WHERE a.id IS NULL OR b.id IS NULL;
        PERFORM test.same('net ' || i, wrong::text, '0');
    END LOOP;
END $$;
```

The slow way from "Break it" is a perfect test. On a net of 25 nodes, nobody cares that it's slow. It asks from every start, and `toward` has to say the same, with the same number of steps.

`goal` is worked out once, in its own line. `code.id` stops with an error if a name is missing, and the planner may call such a function **before** the query runs, while it's guessing how many rows there will be. At that moment it doesn't see the nodes that were added a line above.

```text
$ ./path test
ok   tests/test_blast.sql
ok   tests/test_cost.sql
ok   tests/test_exposed.sql
ok   tests/test_load.sql
ok   tests/test_walk.sql
ok   tests/test_ways.sql
```

## Practice

**1.** Which accounts can reach `srv-vault`, the machine with the backups? How many are there, and is it surprising that it's nearly the same number as for the crown?

:::solution
```sql
SELECT count(*) FROM code.toward(code.id('srv-vault')) JOIN net.node USING (id) WHERE kind = 'user';
```

```text
 count
-------
  3786
(1 row)
```

It isn't surprising. `srv-vault` lies on the shortest way to the crown, so most of those who get there also get to it. And the three administrators are in this number, because `crown` can do everything.
:::

**2.** What can the group `team-07` reach that `team-08` can't? Use the bits.

:::hint
`a & ~b` has a 1 where `a` has one and `b` hasn't.
:::

:::solution
```sql
WITH b AS MATERIALIZED (SELECT name, machines FROM code.blast() JOIN net.node USING (id) WHERE name IN ('team-07', 'team-08', 'proj-103', 'proj-120'))
SELECT x.name AS this, y.name AS but_not_this, bit_count(x.machines & ~y.machines) AS machines
FROM b x JOIN b y ON x.name < y.name ORDER BY 1, 2;
```

```text
   this   | but_not_this | machines
----------+--------------+----------
 proj-103 | proj-120     |        0
 proj-103 | team-07      |        4
 proj-103 | team-08      |        4
 proj-120 | team-07      |     2477
 proj-120 | team-08      |     2477
 team-07  | team-08      |        0
(6 rows)
```

The two teams can reach nothing at all by themselves. Teams are only a list of people here, and the power comes from the projects. `proj-120` gets to 2,477 machines, and `proj-103` to four, which `proj-120` can reach too.
:::

**3.** A colleague wants to store all pairs in a table and keep it up to date with triggers. What happens when one edge is added, and what when one is taken away?

:::answer
Adding is manageable: everybody who reaches the start of the edge now also reaches everything behind its end. Taking away is hard. A pair may still be true because of another way, and you can't see that in the pair. You'd have to count the ways, and circles make that wrong. Working it all out again takes a few seconds, so do that. Level 4 is about data for which you can't.
:::

## The files

:::solution code/40_exposed.sql
```sql
-- The same rings, but against the edges: who can get HERE, in how many steps, and what's their first one.
-- Edges in "without" are treated as if they didn't exist.
CREATE FUNCTION code.toward(goal integer, without net.edge[] DEFAULT '{}')
RETURNS TABLE (id integer, hops integer, how text, next integer) LANGUAGE plpgsql STABLE AS $$
#variable_conflict use_column
DECLARE
    ring integer[] := ARRAY[goal];
    seen integer[] := ARRAY[goal];
    n    integer   := 0;
    step code.hop[];
BEGIN
    id := goal; hops := 0;
    RETURN NEXT;
    LOOP
        n := n + 1;
        SELECT array_agg((src, n, dst, how)::code.hop) INTO step
        FROM (SELECT DISTINCT ON (e.src) e.src, e.dst, e.how
              FROM net.edge e
              WHERE e.dst = ANY (ring) AND e.src NOT IN (SELECT unnest(seen))
                AND NOT (cardinality(without) > 0 AND e = ANY (without))
              ORDER BY e.src, e.dst, e.how) x;
        EXIT WHEN step IS NULL;
        RETURN QUERY SELECT s.id, s.hops, s.how, s.src FROM unnest(step) AS s;
        ring := ARRAY(SELECT s.id FROM unnest(step) AS s);
        seen := seen || ring;
    END LOOP;
END $$;

-- What nobody may reach, unless they're a member of it.
CREATE FUNCTION code.crown() RETURNS integer LANGUAGE sql STABLE AS $$
    SELECT id FROM net.node WHERE name = 'crown'
$$;

-- The accounts that can get to the crown and shouldn't be able to.
CREATE FUNCTION code.exposed(without net.edge[] DEFAULT '{}')
RETURNS TABLE (id integer, name text, hops integer) LANGUAGE sql STABLE AS $$
    SELECT t.id, n.name, t.hops
    FROM code.toward(code.crown(), without) t JOIN net.node n USING (id)
    WHERE n.kind = 'user'
      AND NOT EXISTS (SELECT FROM net.edge e WHERE (e.src, e.how, e.dst) = (t.id, 'member of', code.crown()))
$$;

CREATE VIEW report.exposed AS
SELECT hops, count(*) AS accounts, sum(count(*)) OVER (ORDER BY hops) AS so_far, min(name) AS for_example
FROM code.exposed() GROUP BY hops ORDER BY hops;
```
:::

:::solution code/50_blast.sql
```sql
-- Every machine gets a place in a long row of bits.
CREATE FUNCTION code.machines() RETURNS TABLE (id integer, place integer) LANGUAGE sql STABLE AS $$
    SELECT id, (row_number() OVER (ORDER BY id) - 1)::int FROM net.node WHERE kind = 'machine'
$$;

-- For everything at once: which machines can be reached from here? One bit for each machine.
-- In each round, everyone takes over what their neighbours have learned in the round before.
CREATE FUNCTION code.blast() RETURNS TABLE (id integer, machines bit varying) LANGUAGE plpgsql AS $$
#variable_conflict use_column
DECLARE
    wide integer := (SELECT count(*) FROM code.machines());
    news bigint;
BEGIN
    CREATE TEMP TABLE IF NOT EXISTS knows (id integer PRIMARY KEY, bits bit varying, fresh boolean);
    TRUNCATE knows;
    INSERT INTO knows SELECT n.id, CASE WHEN place IS NULL THEN repeat('0', wide)::varbit
                                        ELSE set_bit(repeat('0', wide)::varbit, place, 1) END, place IS NOT NULL
    FROM net.node n LEFT JOIN code.machines() m USING (id);
    LOOP
        UPDATE knows k SET bits = k.bits | coalesce(o.bits, k.bits), fresh = o.bits IS NOT NULL AND k.bits | o.bits <> k.bits
        FROM knows old
        LEFT JOIN (SELECT e.src, bit_or(f.bits) AS bits
                   FROM net.edge e JOIN knows f ON f.id = e.dst AND f.fresh GROUP BY e.src) o ON o.src = old.id
        WHERE k.id = old.id AND (old.fresh OR o.bits IS NOT NULL);
        SELECT count(*) INTO news FROM knows WHERE fresh;
        EXIT WHEN news = 0;
    END LOOP;
    RETURN QUERY SELECT k.id, k.bits FROM knows k;
END $$;

CREATE FUNCTION report.blast() RETURNS TABLE (machines bigint, accounts bigint, for_example text) LANGUAGE sql AS $$
    SELECT bit_count(b.machines), count(*), min(n.name)
    FROM code.blast() b JOIN net.node n USING (id) WHERE n.kind = 'user'
    GROUP BY 1 ORDER BY 1 DESC
$$;
```
:::

:::solution path
```bash
#!/usr/bin/env bash
# ./path deploy | load data/small.csv | make | from USER | way FROM TO | cheap FROM TO | exposed | blast | test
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
    deploy)  deploy ;;
    load)    load "${2:?which file?}" ;;
    make)    sql -At -f make/company.sql ;;
    from)    ask "SELECT * FROM report.from_here(:'v1');" "${2:?which account?}" ;;
    way)     ask "SELECT * FROM report.way(:'v1', :'v2');" "${2:?from where?}" "${3:?to where?}" ;;
    cheap)   ask "SELECT * FROM report.cheap(:'v1', :'v2');" "${2:?from where?}" "${3:?to where?}" ;;
    exposed) ask "TABLE report.exposed;" ;;
    blast)   ask "SELECT * FROM report.blast() LIMIT 12;" ;;
    test)    run_tests ;;
    *)       fail "use deploy, load FILE, make, from USER, way FROM TO, cheap FROM TO, exposed, blast or test" ;;
esac
```
:::

:::solution tests/test_blast.sql
```sql
-- Some of the things become machines. Then the bits of each one have to be what a walk finds.
CALL test.random_net('blast', 60, 110);
UPDATE net.node SET kind = 'machine' WHERE name ~ '^n\d*[05]$';
SELECT test.same('bits and walks', (
    SELECT count(*) FROM code.blast() b
    WHERE bit_count(b.machines) <> (SELECT count(*) FROM code.reach(b.id) r JOIN net.node n USING (id) WHERE n.kind = 'machine')
       OR EXISTS (SELECT FROM code.reach(b.id) r JOIN code.machines() m USING (id) WHERE get_bit(b.machines, m.place) = 0))::text, '0');
```
:::

:::solution tests/test_exposed.sql
```sql
-- Backwards from the goal, or forwards from every start: the answer has to be the same.
DO $$
DECLARE
    goal integer; wrong bigint;
BEGIN
    FOR i IN 1..15 LOOP
        CALL test.random_net('back' || i, 25, 20 + i * 3);
        goal := code.id('n0');
        SELECT count(*) INTO wrong
        FROM (SELECT n.id, r.hops FROM net.node n CROSS JOIN LATERAL code.rings(n.id) r WHERE n.name ~ '^n\d+$' AND r.id = goal) a
        FULL JOIN code.toward(goal) b USING (id, hops)
        WHERE a.id IS NULL OR b.id IS NULL;
        PERFORM test.same('net ' || i, wrong::text, '0');
    END LOOP;
END $$;

CALL test.net('ab bd ac cd');
SELECT test.same('without an edge', (SELECT string_agg(name || hops, ' ' ORDER BY name)
    FROM code.toward(code.id('d'), ARRAY(SELECT e FROM net.edge e WHERE src = code.id('b'))) JOIN net.node USING (id)), 'a2 c1 d0');
```
:::

## Self-check

> [!CHECK]
> - When is it better to search backwards?
> - What does `next` give you for free?
> - Why don't circles cause any trouble in `code.blast`?
> - What does `fresh` save?

## Checkpoint

3,783 accounts are a problem that nobody can solve one by one. But they all go through the same few places. Next: [F2.4: The fewest cuts](/tracks/sql-full-scale/f2-4-cuts).
