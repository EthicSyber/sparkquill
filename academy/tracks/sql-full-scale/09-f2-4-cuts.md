---
title: "F2.4: The fewest cuts"
group: "Level 2: Strong (flarepath)"
summary: Find the smallest set of edges that keeps everybody away from the crown, see the obvious method fail, and prove that no smaller set exists.
decks: [sql]
tags: [sql, postgresql, blue-team]
---
## What you'll build

3,783 accounts can take over the company. Which edges do you have to cut so that nobody can?

```text
$ ./path plan
 nr |            cut            | left_exposed
----+---------------------------+--------------
  1 | srv-233 signed in adm-3   |         3783
  2 | srv-vault signed in adm-2 |            0
(2 rows)
```

Two. An administrator is signed in on two servers where they shouldn't be. If both of them sign out, everybody is safe.

Look at the first line, though. After that cut alone, 3,783 accounts are exposed, **just as many as before**. In this lesson you'll see why that matters so much.

## What you'll learn

- "What if?" without changing any data
- Why taking the best step each time doesn't lead to the best plan
- **Maximum flow and minimum cut**, one of the most useful ideas about graphs, in SQL
- A proof that comes with the answer
- Testing against every possible answer

## Step 1: what if this edge were gone?

There are 22,000 edges, and trying each of them would take half an hour. But an edge that nobody uses can't help. So first count the traffic. If everybody takes their shortest way, how many go over each edge?

```sql
-- How many exposed accounts go through each edge, if everybody takes their shortest way?
CREATE FUNCTION code.traffic(without net.edge[] DEFAULT '{}') RETURNS TABLE (edge net.edge, accounts bigint) LANGUAGE sql STABLE AS $$
    WITH RECURSIVE ways AS MATERIALIZED (SELECT * FROM code.toward(code.crown(), without)),
    going AS (
        SELECT e.id AS account, e.id AS here FROM code.exposed(without) e
        UNION ALL
        SELECT g.account, w.next FROM going g JOIN ways w ON w.id = g.here WHERE w.next <> code.crown()
    )
    SELECT (w.id, w.how, w.next)::net.edge, count(*)
    FROM going g JOIN ways w ON w.id = g.here
    GROUP BY w.id, w.how, w.next
$$;
```

`toward` gives the next step for every node. The recursive query lets every account walk to the crown and writes down each place on the way. Then `GROUP BY` counts.

The busiest edges are candidates. For each one, ask again how many accounts are exposed without it:

```sql
-- Edges that can't be taken away: the crown has to have members.
CREATE FUNCTION code.may_cut(e net.edge) RETURNS boolean LANGUAGE sql STABLE AS $$ SELECT e.dst <> code.crown() $$;

-- Which edges would protect the most accounts? The busiest ones are only candidates. Each one is tried.
CREATE FUNCTION code.try_cuts(without net.edge[] DEFAULT '{}', how_many integer DEFAULT 12)
RETURNS TABLE (edge net.edge, accounts bigint, left_exposed bigint) LANGUAGE sql STABLE AS $$
    SELECT c.edge, c.accounts, (SELECT count(*) FROM code.exposed(without || c.edge))
    FROM (SELECT t.edge, t.accounts FROM code.traffic(without) t WHERE code.may_cut(t.edge)
          ORDER BY t.accounts DESC, (t.edge).src, (t.edge).dst LIMIT how_many) c
$$;

CREATE FUNCTION code.say(e net.edge) RETURNS text LANGUAGE sql STABLE AS $$
    SELECT concat_ws(' ', (SELECT name FROM net.node WHERE id = e.src), e.how, (SELECT name FROM net.node WHERE id = e.dst))
$$;

CREATE VIEW report.cuts AS
SELECT code.say(edge) AS cut, accounts AS go_through, left_exposed
FROM code.try_cuts() ORDER BY left_exposed, accounts DESC, 1;
```
```text
$ ./path cuts
             cut              | go_through | left_exposed
------------------------------+------------+--------------
 proj-076 admin on srv-340    |        730 |         3740
 backup admin on srv-vault    |       3747 |         3781
 srv-vault signed in adm-2    |       3747 |         3781
 print can add to backup      |       3453 |         3782
 svc-print member of print    |       3453 |         3782
 u2192 member of proj-042     |        731 |         3782
 helpdesk can reset svc-print |       3452 |         3783
 proj-042 can add to helpdesk |       3432 |         3783
 proj-257 member of proj-042  |       2314 |         3783
 srv-340 signed in u2192      |        730 |         3783
 proj-129 member of proj-257  |        640 |         3783
 u1303 member of proj-257     |        590 |         3783
(12 rows)
```

3,747 accounts go over `srv-vault signed in adm-2`. Cut it, and two accounts are safe. **Two.** All the others take the next way. It's a little longer, and it goes to `adm-3`.

> [!PITFALL]
> This is how such projects fail in real life. Somebody finds the most important way, closes it, and reports "3,747 accounts protected". It feels like progress. If you don't measure again after a fix, you never learn that nothing has changed.

## Break it: the best cut, again and again

An obvious plan: take the cut that protects the most. Look again. Take the best one again, until nobody is left. This is called **greedy**, and it's often good enough:

```sql
CREATE FUNCTION pg_temp.greedy() RETURNS TABLE (nr integer, edge net.edge, left_exposed bigint) LANGUAGE plpgsql STABLE AS $$
#variable_conflict use_column
DECLARE
    cuts net.edge[] := '{}'; best record;
BEGIN
    nr := 0;
    LOOP
        SELECT * INTO best
        FROM code.try_cuts(cuts) t ORDER BY t.left_exposed, t.accounts DESC, (t.edge).src, (t.edge).dst LIMIT 1;
        EXIT WHEN NOT FOUND;
        nr := nr + 1; edge := best.edge; left_exposed := best.left_exposed; cuts := cuts || edge;
        RETURN NEXT;
    END LOOP;
END $$;
```
```text
$ psql -X -q -f bench/greedy.sql
 nr |            cut            | left_exposed
----+---------------------------+--------------
  1 | proj-076 admin on srv-340 |         3740
  2 | proj-119 admin on srv-031 |         3730
  3 | proj-165 admin on srv-286 |         3715
  4 | proj-222 admin on srv-265 |         3687
  5 | backup admin on srv-vault |         3685
  6 | proj-131 admin on srv-233 |            0
(6 rows)
```

It works, and it takes six cuts. The first one is the best single cut there is, and it saves 43 people. It's also completely unnecessary.

Greedy can't see the good plan, because both of its cuts look useless when you try them alone. Only together they do everything. You'd have to try pairs, and there are 250 million pairs of edges. And if you found two, how would you know that one isn't enough?

## Step 2: ways that share nothing

Turn it around once more. Suppose you find two ways to the crown that have **no edge in common**. Then one cut can't stop both. If you find five such ways, you need at least five cuts.

So every set of separate ways says: "with fewer cuts than this it can't be done." And every plan says: "with this many it can." If you find a plan with as many cuts as you have separate ways, then **both are the best possible**, and you've proved it.

There's a famous theorem that says this always works out: the largest number of separate ways is exactly the smallest number of cuts. It's called max-flow min-cut, and its proof is a program:

1. Find a way to the crown. Mark its edges as used.
2. Find another one that needs no used edge. Repeat until there's none.
3. Now look at everything from which you could still get to the crown over unused edges. The used edges that lead **into** this part are the cuts.

There's one catch, and it's in step 2. The first way may have been a bad choice, one that blocks two others. So a new way may also go over a used edge **backwards**. That means: "you take my part from here on, and I take yours." The edge isn't used any more, and there's one more way in all.

```sql
-- The fewest cuts that protect everybody.
-- Find a way to the crown, mark its edges as used, and look for another way that needs none of them.
-- A new way may also take back a used edge, by going over it in the other direction. When there's no
-- way left, the cuts are the edges into the part from which the crown can still be reached.
CREATE FUNCTION code.least_cuts() RETURNS SETOF net.edge LANGUAGE plpgsql STABLE AS $$
DECLARE
    goal  integer[] := ARRAY(SELECT src FROM net.edge WHERE dst = code.crown()) || code.crown();
    start integer[] := ARRAY(SELECT id FROM code.exposed());
    used  net.edge[] := '{}'; tree net.edge[]; ring integer[]; seen integer[]; news net.edge[];
    here  integer; step net.edge;
BEGIN
    LOOP
        ring := goal; seen := goal; tree := '{}';
        LOOP
            SELECT array_agg((src, how, dst)::net.edge) INTO news
            FROM (SELECT DISTINCT ON (a.src) a.src, a.how, a.dst
                  FROM (SELECT e.src, e.how, e.dst FROM net.edge e WHERE e.dst = ANY (ring) AND e <> ALL (used)
                        UNION ALL
                        SELECT u.dst, 'back: ' || u.how, u.src FROM unnest(used) AS u WHERE u.src = ANY (ring)) a
                  WHERE a.src NOT IN (SELECT unnest(seen))
                  ORDER BY a.src, a.dst, a.how) x;
            EXIT WHEN news IS NULL;
            tree := tree || news;
            ring := ARRAY(SELECT src FROM unnest(news));
            seen := seen || ring;
            EXIT WHEN ring && start;
        END LOOP;
        EXIT WHEN news IS NULL;

        SELECT min(r) INTO here FROM unnest(ring) AS r WHERE r = ANY (start);
        WHILE here <> ALL (goal) LOOP
            SELECT * INTO step FROM unnest(tree) AS t WHERE t.src = here;
            IF step.how LIKE 'back: %' THEN
                used := array_remove(used, (step.dst, substr(step.how, 7), step.src)::net.edge);
            ELSE
                used := used || step;
            END IF;
            here := step.dst;
        END LOOP;
    END LOOP;
    RETURN QUERY SELECT e.* FROM net.edge e WHERE e.dst = ANY (seen) AND e.src <> ALL (seen);
END $$;
```

It's the longest function of this level, so take it in parts:

- `goal` isn't only the crown. Its members belong to it, because we can't take those edges away.
- The inner loop is the search in rings from F2.3. Its edges come from two places: the ones that aren't used, and the used ones turned around, with `back: ` in front of the name.
- `ring && start` asks whether two arrays have something in common. If so, a way is found.
- The `WHILE` goes along this way. It adds normal edges to `used`, and takes back the ones that were gone over backwards.
- After the last search has failed, `seen` is the part from which the crown can still be reached. The answer is the edges that lead into it.

It needs three searches here: two that find a way, and one that finds nothing. That's why it's faster than greedy, which tries twelve edges for each cut.

## Step 3: a plan for people

```sql
CREATE VIEW report.plan AS
SELECT row_number() OVER (ORDER BY e.src, e.dst) AS nr, code.say(e) AS cut,
       (SELECT count(*) FROM code.exposed(ARRAY(SELECT c FROM code.least_cuts() c WHERE (c.src, c.dst) <= (e.src, e.dst)))) AS left_exposed
FROM code.least_cuts() AS e;
```

`left_exposed` shows what's left after this cut and the ones before it. Here it's 3,783 and then 0. Without this column, somebody would make the first cut, see no effect, and doubt the second one.

Of all smallest plans, this one is the closest to the crown. That's usually what you want. Two servers are easier to look after than 300 projects, and an administrator shouldn't sign in on a server that others control anyway.

> [!NOTE]
> Every edge counts the same here. In a real company, some can't be cut, and others are cheap. An edge that has to stay can be left out in `code.may_cut` and in `goal`. If each edge has its own price, the same idea works with numbers in place of "used".

## Step 4: test it against everything

How do you test something that claims to be the best? With a net so small that you can try **every** plan:

```sql
CREATE FUNCTION pg_temp.any_plan_with(n integer, chosen net.edge[] DEFAULT '{}') RETURNS boolean LANGUAGE plpgsql STABLE AS $$
BEGIN
    IF n = 0 THEN RETURN pg_temp.enough(chosen); END IF;
    RETURN EXISTS (SELECT FROM net.edge e WHERE code.may_cut(e) AND e > ALL (chosen) AND pg_temp.any_plan_with(n - 1, chosen || e));
END $$;
```

`any_plan_with(2)` tries all pairs of edges. `e > ALL (chosen)` makes sure that each pair is tried only once. The test makes forty nets and asks two things: are the cuts enough, and is there really no plan with one cut less?

The last line asks whether at least one of the nets needed three cuts. A test in which every net is easy would pass and prove nothing.

```text
$ ./path test
ok   tests/test_blast.sql
ok   tests/test_cost.sql
ok   tests/test_cuts.sql
ok   tests/test_exposed.sql
ok   tests/test_load.sql
ok   tests/test_walk.sql
ok   tests/test_ways.sql
```

## Practice

**1.** Make the two cuts in a transaction, look at the result, and roll back.

:::solution
```sql
BEGIN;
DELETE FROM net.edge e USING code.least_cuts() c WHERE e = c;
SELECT count(*) AS exposed FROM code.exposed();
ROLLBACK;
SELECT count(*) AS exposed FROM code.exposed();
```

```text
 exposed
---------
       0
(1 row)

 exposed
---------
    3783
(1 row)
```

`e = c` compares whole rows. This locks only the rows it deletes, and nobody else sees anything of it. For a quick question, `code.exposed(without)` is still better, because it changes nothing at all.
:::

**2.** Draw a net in which the first way you find is a bad choice, so that you need the step backwards. Four nodes between start and goal are enough.

:::hint
Two ways should be possible, one at the top and one at the bottom, and a short edge that connects the top with the bottom.
:::

:::answer
`s→a`, `s→b`, `a→c`, `b→d`, `c→t`, `d→t`, and in the middle `a→d`. If the first way is `s→a→d→t`, then `b→d` leads to a used edge, and it seems to be over. Going back over `a→d`, the second way is `s→b→d`, back to `a`, and then `c→t`. After this, `a→d` isn't used by anyone, and there are two separate ways.
:::

**3.** You show the plan to the head of IT. "And tomorrow?" What's the right answer?

:::answer
That it's true for tonight's lists. Tomorrow someone signs in somewhere, or adds a group to a group, and there may be a new way. A plan like this is only worth something if you check it every night. That's the next lesson.
:::

## The files

:::solution bench/greedy.sql
```sql
-- Take the best cut, look again, and go on until nobody is left.
CREATE FUNCTION pg_temp.greedy() RETURNS TABLE (nr integer, edge net.edge, left_exposed bigint) LANGUAGE plpgsql STABLE AS $$
#variable_conflict use_column
DECLARE
    cuts net.edge[] := '{}'; best record;
BEGIN
    nr := 0;
    LOOP
        SELECT * INTO best
        FROM code.try_cuts(cuts) t ORDER BY t.left_exposed, t.accounts DESC, (t.edge).src, (t.edge).dst LIMIT 1;
        EXIT WHEN NOT FOUND;
        nr := nr + 1; edge := best.edge; left_exposed := best.left_exposed; cuts := cuts || edge;
        RETURN NEXT;
    END LOOP;
END $$;

SELECT nr, code.say(edge) AS cut, left_exposed FROM pg_temp.greedy() ORDER BY nr;
```
:::

:::solution code/60_cuts.sql
```sql
-- How many exposed accounts go through each edge, if everybody takes their shortest way?
CREATE FUNCTION code.traffic(without net.edge[] DEFAULT '{}') RETURNS TABLE (edge net.edge, accounts bigint) LANGUAGE sql STABLE AS $$
    WITH RECURSIVE ways AS MATERIALIZED (SELECT * FROM code.toward(code.crown(), without)),
    going AS (
        SELECT e.id AS account, e.id AS here FROM code.exposed(without) e
        UNION ALL
        SELECT g.account, w.next FROM going g JOIN ways w ON w.id = g.here WHERE w.next <> code.crown()
    )
    SELECT (w.id, w.how, w.next)::net.edge, count(*)
    FROM going g JOIN ways w ON w.id = g.here
    GROUP BY w.id, w.how, w.next
$$;

-- Edges that can't be taken away: the crown has to have members.
CREATE FUNCTION code.may_cut(e net.edge) RETURNS boolean LANGUAGE sql STABLE AS $$ SELECT e.dst <> code.crown() $$;

-- Which edges would protect the most accounts? The busiest ones are only candidates. Each one is tried.
CREATE FUNCTION code.try_cuts(without net.edge[] DEFAULT '{}', how_many integer DEFAULT 12)
RETURNS TABLE (edge net.edge, accounts bigint, left_exposed bigint) LANGUAGE sql STABLE AS $$
    SELECT c.edge, c.accounts, (SELECT count(*) FROM code.exposed(without || c.edge))
    FROM (SELECT t.edge, t.accounts FROM code.traffic(without) t WHERE code.may_cut(t.edge)
          ORDER BY t.accounts DESC, (t.edge).src, (t.edge).dst LIMIT how_many) c
$$;

CREATE FUNCTION code.say(e net.edge) RETURNS text LANGUAGE sql STABLE AS $$
    SELECT concat_ws(' ', (SELECT name FROM net.node WHERE id = e.src), e.how, (SELECT name FROM net.node WHERE id = e.dst))
$$;

CREATE VIEW report.cuts AS
SELECT code.say(edge) AS cut, accounts AS go_through, left_exposed
FROM code.try_cuts() ORDER BY left_exposed, accounts DESC, 1;

-- The fewest cuts that protect everybody.
-- Find a way to the crown, mark its edges as used, and look for another way that needs none of them.
-- A new way may also take back a used edge, by going over it in the other direction. When there's no
-- way left, the cuts are the edges into the part from which the crown can still be reached.
CREATE FUNCTION code.least_cuts() RETURNS SETOF net.edge LANGUAGE plpgsql STABLE AS $$
DECLARE
    goal  integer[] := ARRAY(SELECT src FROM net.edge WHERE dst = code.crown()) || code.crown();
    start integer[] := ARRAY(SELECT id FROM code.exposed());
    used  net.edge[] := '{}'; tree net.edge[]; ring integer[]; seen integer[]; news net.edge[];
    here  integer; step net.edge;
BEGIN
    LOOP
        ring := goal; seen := goal; tree := '{}';
        LOOP
            SELECT array_agg((src, how, dst)::net.edge) INTO news
            FROM (SELECT DISTINCT ON (a.src) a.src, a.how, a.dst
                  FROM (SELECT e.src, e.how, e.dst FROM net.edge e WHERE e.dst = ANY (ring) AND e <> ALL (used)
                        UNION ALL
                        SELECT u.dst, 'back: ' || u.how, u.src FROM unnest(used) AS u WHERE u.src = ANY (ring)) a
                  WHERE a.src NOT IN (SELECT unnest(seen))
                  ORDER BY a.src, a.dst, a.how) x;
            EXIT WHEN news IS NULL;
            tree := tree || news;
            ring := ARRAY(SELECT src FROM unnest(news));
            seen := seen || ring;
            EXIT WHEN ring && start;
        END LOOP;
        EXIT WHEN news IS NULL;

        SELECT min(r) INTO here FROM unnest(ring) AS r WHERE r = ANY (start);
        WHILE here <> ALL (goal) LOOP
            SELECT * INTO step FROM unnest(tree) AS t WHERE t.src = here;
            IF step.how LIKE 'back: %' THEN
                used := array_remove(used, (step.dst, substr(step.how, 7), step.src)::net.edge);
            ELSE
                used := used || step;
            END IF;
            here := step.dst;
        END LOOP;
    END LOOP;
    RETURN QUERY SELECT e.* FROM net.edge e WHERE e.dst = ANY (seen) AND e.src <> ALL (seen);
END $$;

CREATE VIEW report.plan AS
SELECT row_number() OVER (ORDER BY e.src, e.dst) AS nr, code.say(e) AS cut,
       (SELECT count(*) FROM code.exposed(ARRAY(SELECT c FROM code.least_cuts() c WHERE (c.src, c.dst) <= (e.src, e.dst)))) AS left_exposed
FROM code.least_cuts() AS e;
```
:::

:::solution path
```bash
#!/usr/bin/env bash
# ./path deploy | load data/small.csv | make | from USER | way FROM TO | cheap FROM TO | exposed | blast | cuts | plan | test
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
    cuts)    ask "TABLE report.cuts;" ;;
    plan)    ask "TABLE report.plan ORDER BY nr;" ;;
    test)    run_tests ;;
    *)       fail "use deploy, load FILE, make, from USER, way FROM TO, cheap FROM TO, exposed, blast, cuts, plan or test" ;;
esac
```
:::

:::solution tests/test_cuts.sql
```sql
-- Small nets, in which every possible plan can be tried. Half of the things are accounts.
CREATE FUNCTION pg_temp.enough(cuts net.edge[]) RETURNS boolean LANGUAGE sql STABLE AS $$ SELECT NOT EXISTS (SELECT FROM code.exposed(cuts)) $$;

CREATE FUNCTION pg_temp.any_plan_with(n integer, chosen net.edge[] DEFAULT '{}') RETURNS boolean LANGUAGE plpgsql STABLE AS $$
BEGIN
    IF n = 0 THEN RETURN pg_temp.enough(chosen); END IF;
    RETURN EXISTS (SELECT FROM net.edge e WHERE code.may_cut(e) AND e > ALL (chosen) AND pg_temp.any_plan_with(n - 1, chosen || e));
END $$;

DO $$
DECLARE
    cuts net.edge[]; most integer := 0;
BEGIN
    INSERT INTO net.node (kind, name) VALUES ('group', 'crown');
    FOR i IN 1..40 LOOP
        CALL test.random_net('cuts' || i, 9, 16);
        UPDATE net.node SET kind = CASE WHEN name ~ '[5-8]$' THEN 'user' ELSE 'group' END WHERE name ~ '^n\d$';
        INSERT INTO net.edge SELECT id, 'member of', code.crown() FROM net.node WHERE name IN ('n0', 'n1');
        cuts := ARRAY(SELECT c FROM code.least_cuts() c);
        most := greatest(most, cardinality(cuts));
        PERFORM test.same('net ' || i || ': the cuts are enough', pg_temp.enough(cuts)::text, 'true');
        IF cardinality(cuts) BETWEEN 1 AND 3 THEN
            PERFORM test.same('net ' || i || ': and one less is not', pg_temp.any_plan_with(cardinality(cuts) - 1)::text, 'false');
        END IF;
    END LOOP;
    PERFORM test.same('some of the nets were hard', (most >= 3)::text, 'true');
END $$;
```
:::

## Self-check

> [!CHECK]
> - Why does the busiest edge not have to be a good cut?
> - Why does greedy never find the plan with two cuts?
> - What do two ways without a common edge prove?
> - What does it mean to go over a used edge backwards?

## Checkpoint

You have a plan, and a proof that there's no smaller one. Now flarepath has to notice when somebody opens a new way. Next: [F2.5: The morning after](/tracks/sql-full-scale/f2-5-nightly).
