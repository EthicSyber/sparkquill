---
title: "F2.1: How far can one account get?"
group: "Level 2: Strong (flarepath)"
summary: Store who has power over whom as a graph, and walk through it with a recursive query that ends even when the groups go in circles.
decks: [sql]
labs: [bash-basics, linux-pipes-and-text]
tags: [sql, postgresql, blue-team]
---
## What you'll build

Somebody in sales opens the wrong attachment, and an attacker now has the account `tom`. How bad is it? Tom isn't an admin. But Tom is in a group, and that group is in another group, and that one runs a print server, and somebody is signed in there...

**flarepath** finds these ways. You give it lists of who's in which group and who's an admin where, and it says what an attacker can get to from any account. By the end of this level it knows which accounts in a company of 5,000 people can take over everything, and which two changes stop all of them. In this lesson it answers the first question:

```text
$ ./path load data/small.csv
18 added, 0 gone, 18 in all
$ ./path from mia
 kind  | things |    examples
-------+--------+-----------------
 group |      2 | everyone, sales
(1 row)
$ ./path from tom
  kind   | things |               examples
---------+--------+---------------------------------------
 group   |      6 | backup, crown, everyone, helpers, ...
 machine |      2 | srv-db, srv-print
 user    |      3 | adm-lena, mia, svc-print
(3 rows)
```

Mia and Tom are both in sales. Mia gets nowhere. Tom gets to `crown`, the group that owns the whole company.

> [!NOTE]
> This is what defenders do with their own network, and there are well-known tools for it. Everything here is invented. Collecting such lists from a network that isn't yours, without permission, is a crime in most countries.

## What you'll learn

- A **graph** in two tables, and which way an edge has to point
- Recursive queries, and what really happens in each round
- Two ways to get a query that never ends, and how to end it
- Loading a list again and writing only what's different

You need PostgreSQL 16 or newer, `psql` and `bash`. This level stands on its own, so you don't need the project from level 1. The output comes from PostgreSQL 19, and the project is tested on 16 to 19.

## Step 1: power is an edge

Everything is a **node**: people, groups and machines. And whatever gives one of them power over another one is an **edge**:

```sql
-- Who and what there is, and who has power over whom.
CREATE SCHEMA net;

CREATE TABLE net.node (
    id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind text NOT NULL CHECK (kind IN ('user', 'group', 'machine')),
    name text NOT NULL UNIQUE
);

CREATE TABLE net.edge (
    src integer NOT NULL REFERENCES net.node,
    how text    NOT NULL,
    dst integer NOT NULL REFERENCES net.node,
    PRIMARY KEY (src, how, dst),
    CHECK (src <> dst)
);
CREATE INDEX edge_dst ON net.edge (dst, how, src);

-- What each kind of edge means, and between which kinds of things it can be.
CREATE TABLE net.power (
    how       text PRIMARY KEY,
    from_kind text[] NOT NULL,
    to_kind   text   NOT NULL,
    says      text   NOT NULL
);
INSERT INTO net.power VALUES
    ('member of', '{user,group}', 'group',   'has all the rights of the group'),
    ('admin on',  '{user,group}', 'machine', 'can do anything on the machine'),
    ('signed in', '{machine}',    'user',    'whoever controls the machine can take over the session'),
    ('can reset', '{user,group}', 'user',    'can set a new password and sign in with it'),
    ('can add to', '{user,group}', 'group',  'can make itself a member');
ALTER TABLE net.edge ADD FOREIGN KEY (how) REFERENCES net.power;
```

The hardest part of this table is the direction. An edge goes from A to B if **whoever controls A can get control of B**. For most kinds that's easy. Tom is a member of `helpers`, so Tom has what `helpers` has.

But look at `signed in`. You'd say "lena is signed in on srv-print", with the person first. The power goes the other way. Whoever controls the machine can take over Lena's session. So the edge goes **from the machine to the person**. If you get this wrong, every answer is wrong, and the queries still work perfectly.

The primary key begins with `src`, so PostgreSQL quickly finds all edges that leave a node. The second index is for the opposite direction. You'll need it in F2.3.

```text
$ tail -n +2 data/small.csv | grep -E 'tom|helpers|projects|print|backup' | tr ',' ' '
user tom member of group sales
user tom member of group helpers
group it member of group helpers
group helpers member of group projects
group projects member of group helpers
group projects admin on machine srv-print
group helpers can reset user mia
group crown admin on machine srv-print
machine srv-print signed in user svc-print
user svc-print can add to group backup
group backup can reset user adm-lena
```

You can find Tom's way in these lines with your finger. With 22,000 lines you can't.

## Step 2: walk

"Take where I am. Add everything that's one edge away. Do it again with what's new." That's a recursive query:

```sql
-- Everything that can be reached from one place, the place itself included.
CREATE FUNCTION code.reach(start integer) RETURNS TABLE (id integer) LANGUAGE sql STABLE AS $$
    WITH RECURSIVE walk (id) AS (
        SELECT start
        UNION
        SELECT e.dst FROM walk w JOIN net.edge e ON e.src = w.id
    )
    SELECT id FROM walk
$$;
```

`WITH RECURSIVE` has two halves. The first one runs once and gives the start. The second one runs again and again, and here's the detail that most people get wrong: in each round, `walk` is **only what the last round added**, and not everything found so far. When a round adds nothing, it's over.

Between the halves is `UNION`, and not `UNION ALL`. It throws away rows that are already there. In most queries that's a small difference. Here it decides whether you ever get an answer.

## Break it: a query that never ends

Look at the net again. `helpers` is a member of `projects`, and `projects` is a member of `helpers`. Somebody did this years ago, and nobody noticed. Now take `UNION ALL`:

```sql
SET statement_timeout = '2s';
WITH RECURSIVE walk (id) AS (
    SELECT code.id('tom')
    UNION ALL
    SELECT e.dst FROM walk w JOIN net.edge e ON e.src = w.id
)
SELECT count(*) FROM walk;
```

```text
ERROR:  canceling statement due to statement timeout
```

It goes around in the circle for as long as you let it. With a circle of two groups, each round finds the same rows again, and without `UNION` nobody notices.

So `UNION` it is. But the next wish is always the same: "and how many steps is it?"

```sql
SET statement_timeout = '2s';
WITH RECURSIVE walk (id, steps) AS (
    SELECT code.id('tom'), 0
    UNION
    SELECT e.dst, w.steps + 1 FROM walk w JOIN net.edge e ON e.src = w.id
)
SELECT count(*) FROM walk;
```

```text
ERROR:  canceling statement due to statement timeout
```

Now it hangs **with** `UNION`. The rows aren't the same any more: `helpers` after 1 step, `helpers` after 3 steps, after 5, after 7... `UNION` compares whole rows, so the moment you add something that grows, it can't protect you.

PostgreSQL has a clause for this. `CYCLE` remembers the way of each row, and stops when a node comes up for the second time:

```sql
WITH RECURSIVE walk (id, steps) AS (
    SELECT code.id('tom'), 0
    UNION ALL
    SELECT e.dst, w.steps + 1 FROM walk w JOIN net.edge e ON e.src = w.id
) CYCLE id SET again USING way
SELECT n.name, min(steps) AS steps FROM walk JOIN net.node n USING (id)
WHERE NOT again GROUP BY n.name ORDER BY steps, n.name;
```

```text
   name    | steps
-----------+-------
 tom       |     0
 helpers   |     1
 sales     |     1
 everyone  |     2
 mia       |     2
 projects  |     2
 srv-print |     3
 svc-print |     4
 backup    |     5
 adm-lena  |     6
 crown     |     7
 srv-db    |     8
(12 rows)
```

It ends, and it's right. Is it good? It follows **every** way that has no circle in it, also the hundredth way to the same place. On 15 nodes that's nothing. In the next lesson you'll see what it does on 8,000.

> [!TIP]
> Set a `statement_timeout` whenever you try out a recursive query. The mistake costs two seconds then, and not a full disk.

## Step 3: ask in a safe way

```sql
CREATE FUNCTION report.from_here(who text) RETURNS TABLE (kind text, things bigint, examples text) LANGUAGE sql STABLE AS $$
    SELECT n.kind, count(*), array_to_string((array_agg(n.name ORDER BY n.name))[1:4], ', ') || CASE WHEN count(*) > 4 THEN ', ...' ELSE '' END
    FROM code.reach(code.id(who)) JOIN net.node n USING (id)
    WHERE n.name <> who
    GROUP BY n.kind ORDER BY n.kind
$$;
```

`(array_agg(...))[1:4]` takes the first four names as examples. The script passes the name on as a value:

```bash
# ask QUERY VALUE...: the values arrive as :'v1', :'v2' and so on, so no name can ever become a command
ask() {
    local query=$1 values=() n=0
    shift
    for value in "$@"; do n=$((n + 1)); values+=(-v "v$n=$value"); done
    sql "${values[@]}" <<< "$query"
}
```

`psql -v v1=tom` sets a variable, and `:'v1'` puts it into the query as a quoted text. A user called `x'; DROP TABLE net.edge; --` is then only a strange name:

```text
$ ./path from "x'; DROP TABLE net.edge; --"
ERROR:  there's nothing called x'; DROP TABLE net.edge; --
CONTEXT:  PL/pgSQL function code.id(text) line 6 at RAISE
```

## Step 4: load only what's different

The lists come again every night, and most of them is the same. You could empty the table and fill it. But then you'd never know what has changed, and in F2.5 that's the most important thing. So the loader compares:

```sql
CREATE TEMP TABLE wanted AS
SELECT DISTINCT f.id AS src, i.how, t.id AS dst
FROM incoming i JOIN net.node f ON f.name = from_name JOIN net.node t ON t.name = to_name;

DELETE FROM net.edge e WHERE NOT EXISTS (SELECT FROM wanted w WHERE (w.src, w.how, w.dst) = (e.src, e.how, e.dst));
GET DIAGNOSTICS gone = ROW_COUNT;
INSERT INTO net.edge SELECT * FROM wanted ON CONFLICT DO NOTHING;
GET DIAGNOSTICS added = ROW_COUNT;
DROP TABLE wanted;
RETURN format('%s added, %s gone, %s in all', added, gone, (SELECT count(*) FROM net.edge));
```

`(w.src, w.how, w.dst) = (e.src, e.how, e.dst)` compares three columns at once. `GET DIAGNOSTICS` tells how many rows the last command touched.

Before that, one query looks for nonsense. The table `net.power` says which kinds of edges can exist, and a machine that's an admin on a person is a mistake in the export. It's better to refuse such a file than to believe it.

## Step 5: a company

```text
$ ./path make
22328 added, 0 gone, 22328 in all
$ ./path from u0001
  kind   | things |                 examples
---------+--------+------------------------------------------
 group   |    365 | backup, crown, everyone, helpdesk, ...
 machine |   2477 | srv-001, srv-002, srv-003, srv-004, ...
 user    |   2302 | adm-2, adm-3, svc-backup, svc-print, ...
(3 rows)
```

5,000 people, 60 teams, 300 project groups, 5,400 machines. `make/company.sql` makes them from `md5`, so you get the same company as I do. And `u0001`, an ordinary account in an ordinary team, gets to the crown.

Is `u0001` a bad example? You could ask for each of the 5,000 accounts, one by one. In F2.3 you'll find a much better way.

## Step 6: tests

It would be a pain to write `INSERT` lines for each small net. So a net is a text, where `ab` is an edge from a to b:

```sql
CREATE FUNCTION pg_temp.reach(who text) RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(name, '' ORDER BY name) FROM code.reach(code.id(who)) JOIN net.node USING (id)
$$;
CALL test.net('ab bc cd xa');
SELECT test.same('along the edges, and not against them', pg_temp.reach('a'), 'abcd');
SELECT test.same('the end of the road', pg_temp.reach('d'), 'd');
CALL test.net('ab bc ca cd');
SELECT test.same('a loop ends', pg_temp.reach('b'), 'abcd');
CALL test.net('ab ac bd cd de');
SELECT test.same('two ways to the same place', pg_temp.reach('a'), 'abcde');
```
```text
$ ./path test
ok   tests/test_load.sql
ok   tests/test_walk.sql
```

A straight line, a dead end, a circle, and two ways that meet again. Nearly every mistake in a graph query shows up in one of these four.

## Practice

**1.** `tom` can get to the crown, and `mia` can't. Which single line would you take out of `small.csv` to stop Tom, without taking him out of any group? Try it.

:::hint
Change a copy of the file and load it. The loader takes out what's gone.
:::

:::answer
There's more than one. `group,projects,member of,group,helpers` is **not** one of them: it's the wrong direction. If `group,projects,admin on,machine,srv-print` goes, or `machine,srv-print,signed in,user,svc-print`, or either of the two last lines, Tom can't get further. In F2.4 you'll let the database find the best one.
:::

**2.** Find all groups of the company that are in a circle, which means that you can walk from them back to themselves.

:::hint
`code.reach` always contains its own start. So don't start at the group. Start at its neighbours.
:::

:::solution
```sql
SELECT count(*) AS in_a_circle, (array_agg(g.name ORDER BY g.name))[1:4] AS for_example
FROM net.node g
WHERE g.kind = 'group'
  AND EXISTS (SELECT FROM net.edge e CROSS JOIN LATERAL code.reach(e.dst) r
              WHERE e.src = g.id AND e.how = 'member of' AND r.id = g.id);
```

```text
 in_a_circle |              for_example
-------------+---------------------------------------
          55 | {proj-002,proj-003,proj-005,proj-008}
(1 row)
```

Many of these circles go over machines and people, and nobody could see them in a list of groups.
:::

**3.** Someone suggests a column `parent_id` in the table of groups, in place of `net.edge`. When is that enough?

:::answer
When each thing has at most one parent, such as folders, or parts of an address. Then it's a tree. A group can be a member of many groups, so here you need a table of edges. The recursive query is the same in both cases.
:::

## The files

Make a folder `flarepath` with `tables`, `code`, `tests`, `make` and `data` in it. Run `chmod +x path` once.

:::solution code/00_schemas.sql
```sql
-- Everything in these two schemas is built again by each deploy. Tables never go in here.
DROP SCHEMA IF EXISTS code, report CASCADE;
CREATE SCHEMA code;
CREATE SCHEMA report;
```
:::

:::solution code/10_load.sql
```sql
-- Make the net say what "incoming" says: add what's new, take out what's gone.
CREATE FUNCTION code.take_in() RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    wrong text; added bigint; gone bigint;
BEGIN
    SELECT format('%s %s %s', from_name, i.how, to_name) INTO wrong
    FROM incoming i LEFT JOIN net.power p ON p.how = i.how AND i.from_kind = ANY (p.from_kind) AND i.to_kind = p.to_kind
    WHERE p.how IS NULL LIMIT 1;
    IF FOUND THEN RAISE EXCEPTION 'this can''t be: %', wrong; END IF;

    INSERT INTO net.node (kind, name)
    SELECT kind, name FROM (SELECT from_kind, from_name FROM incoming UNION SELECT to_kind, to_name FROM incoming) AS n (kind, name)
    ORDER BY name COLLATE "C"      -- the same numbers on every computer
    ON CONFLICT (name) DO NOTHING;

    CREATE TEMP TABLE wanted AS
    SELECT DISTINCT f.id AS src, i.how, t.id AS dst
    FROM incoming i JOIN net.node f ON f.name = from_name JOIN net.node t ON t.name = to_name;

    DELETE FROM net.edge e WHERE NOT EXISTS (SELECT FROM wanted w WHERE (w.src, w.how, w.dst) = (e.src, e.how, e.dst));
    GET DIAGNOSTICS gone = ROW_COUNT;
    INSERT INTO net.edge SELECT * FROM wanted ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS added = ROW_COUNT;
    DROP TABLE wanted;
    RETURN format('%s added, %s gone, %s in all', added, gone, (SELECT count(*) FROM net.edge));
END $$;
```
:::

:::solution code/20_walk.sql
```sql
CREATE FUNCTION code.id(what text) RETURNS integer LANGUAGE plpgsql STABLE AS $$
DECLARE
    found integer;
BEGIN
    SELECT id INTO found FROM net.node WHERE name = what;
    IF found IS NULL THEN RAISE EXCEPTION 'there''s nothing called %', what; END IF;
    RETURN found;
END $$;

-- Everything that can be reached from one place, the place itself included.
CREATE FUNCTION code.reach(start integer) RETURNS TABLE (id integer) LANGUAGE sql STABLE AS $$
    WITH RECURSIVE walk (id) AS (
        SELECT start
        UNION
        SELECT e.dst FROM walk w JOIN net.edge e ON e.src = w.id
    )
    SELECT id FROM walk
$$;

CREATE FUNCTION report.from_here(who text) RETURNS TABLE (kind text, things bigint, examples text) LANGUAGE sql STABLE AS $$
    SELECT n.kind, count(*), array_to_string((array_agg(n.name ORDER BY n.name))[1:4], ', ') || CASE WHEN count(*) > 4 THEN ', ...' ELSE '' END
    FROM code.reach(code.id(who)) JOIN net.node n USING (id)
    WHERE n.name <> who
    GROUP BY n.kind ORDER BY n.kind
$$;
```
:::

:::solution data/small.csv
```text
from_kind,from_name,how,to_kind,to_name
user,mia,member of,group,sales
user,tom,member of,group,sales
user,tom,member of,group,helpers
user,lena,member of,group,it
user,adm-lena,member of,group,crown
group,sales,member of,group,everyone
group,it,member of,group,everyone
group,it,member of,group,helpers
group,helpers,member of,group,projects
group,projects,member of,group,helpers
group,projects,admin on,machine,srv-print
group,helpers,can reset,user,mia
group,crown,admin on,machine,srv-db
group,crown,admin on,machine,srv-print
machine,ws-mia,signed in,user,mia
machine,srv-print,signed in,user,svc-print
user,svc-print,can add to,group,backup
group,backup,can reset,user,adm-lena
```
:::

:::solution make/company.sql
```sql
-- An invented company: 5,000 people, their groups and their machines. The same for everybody, because all "chance" is md5.
\set ON_ERROR_STOP on
BEGIN;
TRUNCATE net.node, net.edge RESTART IDENTITY CASCADE;
CREATE FUNCTION pg_temp.pick(what text, n integer) RETURNS integer LANGUAGE sql IMMUTABLE AS $$
    SELECT ('x' || substr(md5(what), 1, 7))::bit(28)::int % n + 1
$$;
CREATE FUNCTION pg_temp.n(prefix text, i integer, width integer) RETURNS text LANGUAGE sql IMMUTABLE AS $$
    SELECT prefix || lpad(i::text, width, '0')
$$;
CREATE TEMP TABLE incoming (from_kind text, from_name text, how text, to_kind text, to_name text);

-- Everybody is in one of 60 teams, in a few of 300 project groups, and has a machine of their own.
INSERT INTO incoming SELECT 'user', pg_temp.n('u', i, 4), 'member of', 'group', pg_temp.n('team-', pg_temp.pick('team' || i, 60), 2) FROM generate_series(1, 5000) AS i;
INSERT INTO incoming SELECT 'user', pg_temp.n('u', i, 4), 'member of', 'group', pg_temp.n('proj-', pg_temp.pick('proj' || i || k, 300), 3)
FROM generate_series(1, 5000) AS i CROSS JOIN generate_series(1, 3) AS k WHERE pg_temp.pick('in' || i || k, 10) <= 6;
INSERT INTO incoming SELECT 'machine', pg_temp.n('ws-', i, 4), 'signed in', 'user', pg_temp.n('u', i, 4) FROM generate_series(1, 5000) AS i;
-- Teams and projects are in other groups. Nobody planned that there are loops, but there are.
INSERT INTO incoming SELECT 'group', pg_temp.n('team-', i, 2), 'member of', 'group', 'everyone' FROM generate_series(1, 60) AS i;
INSERT INTO incoming SELECT 'group', pg_temp.n('proj-', i, 3), 'member of', 'group', pg_temp.n('proj-', pg_temp.pick('up' || i, 300), 3)
FROM generate_series(1, 300) AS i WHERE pg_temp.pick('has' || i, 10) <= 3 AND pg_temp.pick('up' || i, 300) <> i;
-- Projects run servers, and somebody is always signed in there.
INSERT INTO incoming SELECT 'group', pg_temp.n('proj-', pg_temp.pick('runs' || i, 300), 3), 'admin on', 'machine', pg_temp.n('srv-', i, 3) FROM generate_series(1, 400) AS i;
INSERT INTO incoming SELECT 'machine', pg_temp.n('srv-', i, 3), 'signed in', 'user', pg_temp.n('u', pg_temp.pick('at' || i || k, 5000), 4)
FROM generate_series(1, 400) AS i CROSS JOIN generate_series(1, 2) AS k WHERE pg_temp.pick('on' || i || k, 10) <= 5;
-- Twenty people help the others: they're admins on the machines of some teams, and can set new passwords.
INSERT INTO incoming SELECT 'user', pg_temp.n('u', pg_temp.pick('help' || i, 5000), 4), 'member of', 'group', 'helpdesk' FROM generate_series(1, 20) AS i;
INSERT INTO incoming SELECT 'group', 'helpdesk', 'admin on', 'machine', pg_temp.n('ws-', i, 4) FROM generate_series(1, 5000) AS i WHERE pg_temp.pick('team' || i, 60) <= 25;
-- The crown: whoever is in this group owns the company. Three people are, with a second account that's only for this.
INSERT INTO incoming SELECT 'user', 'adm-' || i, 'member of', 'group', 'crown' FROM generate_series(1, 3) AS i;
INSERT INTO incoming SELECT 'group', 'crown', 'admin on', 'machine', pg_temp.n('srv-', i, 3) FROM generate_series(1, 400) AS i;
-- And the things that nobody has thought through.
INSERT INTO incoming VALUES
    ('machine', 'srv-017', 'signed in', 'user', 'svc-backup'),
    ('user', 'svc-backup', 'member of', 'group', 'backup'),
    ('group', 'backup', 'admin on', 'machine', 'srv-vault'),
    ('machine', 'srv-vault', 'signed in', 'user', 'adm-2'),
    ('group', 'helpdesk', 'can reset', 'user', 'svc-print'),
    ('user', 'svc-print', 'member of', 'group', 'print'),
    ('group', 'print', 'can add to', 'group', 'backup'),
    ('group', 'proj-042', 'can add to', 'group', 'helpdesk'),
    ('machine', 'srv-233', 'signed in', 'user', 'adm-3');
SELECT code.take_in();
COMMIT;
VACUUM ANALYZE net.node, net.edge;
```
:::

:::solution path
```bash
#!/usr/bin/env bash
# ./path deploy | load data/small.csv | make | from USER | test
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
    test)   run_tests ;;
    *)      fail "use deploy, load FILE, make, from USER or test" ;;
esac
```
:::

:::solution tables/001_net.sql
```sql
-- Who and what there is, and who has power over whom.
CREATE SCHEMA net;

CREATE TABLE net.node (
    id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind text NOT NULL CHECK (kind IN ('user', 'group', 'machine')),
    name text NOT NULL UNIQUE
);

CREATE TABLE net.edge (
    src integer NOT NULL REFERENCES net.node,
    how text    NOT NULL,
    dst integer NOT NULL REFERENCES net.node,
    PRIMARY KEY (src, how, dst),
    CHECK (src <> dst)
);
CREATE INDEX edge_dst ON net.edge (dst, how, src);

-- What each kind of edge means, and between which kinds of things it can be.
CREATE TABLE net.power (
    how       text PRIMARY KEY,
    from_kind text[] NOT NULL,
    to_kind   text   NOT NULL,
    says      text   NOT NULL
);
INSERT INTO net.power VALUES
    ('member of', '{user,group}', 'group',   'has all the rights of the group'),
    ('admin on',  '{user,group}', 'machine', 'can do anything on the machine'),
    ('signed in', '{machine}',    'user',    'whoever controls the machine can take over the session'),
    ('can reset', '{user,group}', 'user',    'can set a new password and sign in with it'),
    ('can add to', '{user,group}', 'group',  'can make itself a member');
ALTER TABLE net.edge ADD FOREIGN KEY (how) REFERENCES net.power;
```
:::

:::solution tests/test_load.sql
```sql
CREATE TEMP TABLE incoming (from_kind text, from_name text, how text, to_kind text, to_name text);
INSERT INTO incoming VALUES ('user', 'ann', 'member of', 'group', 'staff'), ('group', 'staff', 'admin on', 'machine', 'pc1');
SELECT test.same('the first time', code.take_in(), '2 added, 0 gone, 2 in all');
UPDATE incoming SET to_name = 'pc2' WHERE to_name = 'pc1';
SELECT test.same('only the difference', code.take_in(), '1 added, 1 gone, 2 in all');
INSERT INTO incoming VALUES ('machine', 'pc1', 'admin on', 'user', 'ann');
DO $$ BEGIN
    PERFORM code.take_in();
    RAISE EXCEPTION 'a machine can''t be an admin';
EXCEPTION WHEN raise_exception THEN
    PERFORM test.same('nonsense is refused', SQLERRM, 'this can''t be: pc1 admin on ann');
END $$;
```
:::

:::solution tests/test_walk.sql
```sql
CREATE FUNCTION pg_temp.reach(who text) RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(name, '' ORDER BY name) FROM code.reach(code.id(who)) JOIN net.node USING (id)
$$;
CALL test.net('ab bc cd xa');
SELECT test.same('along the edges, and not against them', pg_temp.reach('a'), 'abcd');
SELECT test.same('the end of the road', pg_temp.reach('d'), 'd');
CALL test.net('ab bc ca cd');
SELECT test.same('a loop ends', pg_temp.reach('b'), 'abcd');
CALL test.net('ab ac bd cd de');
SELECT test.same('two ways to the same place', pg_temp.reach('a'), 'abcde');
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

-- A small net from pairs of letters: 'ab' is an edge from a to b. All of them are groups.
CREATE PROCEDURE test.net(pairs text) LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM net.edge;
    INSERT INTO net.node (kind, name) SELECT DISTINCT 'group', x FROM regexp_split_to_table(replace(pairs, ' ', ''), '') AS x
    ON CONFLICT DO NOTHING;
    INSERT INTO net.edge SELECT code.id(left(p, 1)), 'member of', code.id(right(p, 1)) FROM string_to_table(pairs, ' ') AS p;
END $$;

-- A net of n things with m edges that looks like chance and is the same for everybody.
CREATE PROCEDURE test.random_net(seed text, n integer, m integer) LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM net.edge;
    INSERT INTO net.node (kind, name) SELECT 'group', 'n' || i FROM generate_series(0, n - 1) AS i ON CONFLICT DO NOTHING;
    INSERT INTO net.edge
    SELECT code.id('n' || a), 'member of', code.id('n' || b)
    FROM generate_series(1, m) AS i
    CROSS JOIN LATERAL (SELECT ('x' || substr(md5(seed || i), 1, 7))::bit(28)::int % n AS a, ('x' || substr(md5(seed || i), 9, 7))::bit(28)::int % n AS b) x
    WHERE a <> b
    ON CONFLICT DO NOTHING;
END $$;
```
:::

If your server needs a name and a password, set `PGHOST`, `PGUSER` and `PGPASSWORD`, as [S0](/tracks/sql-foundations/s00-setup) shows.

## Self-check

> [!CHECK]
> - Why does `signed in` go from the machine to the person?
> - What does the name of the recursive query stand for inside its second half?
> - Why does `UNION` stop a circle, and why doesn't it any more once you count the steps?
> - What does `CYCLE` do?

## Checkpoint

You know **what** Tom can reach. To stop it, somebody will want to know **how**. Next: [F2.2: The shortest way to the crown](/tracks/sql-full-scale/f2-2-shortest).
