---
title: "F2.5: The morning after"
group: "Level 2: Strong (flarepath)"
summary: Load the net every night, keep what has changed, and name the one new edge that opened a way to the crown.
decks: [sql]
tags: [sql, postgresql, blue-team]
---
## What you'll build

On 2 December, the two cuts are made, and nobody is exposed any more. On 3 December, somebody looks after a server for ten minutes, with an account that they shouldn't use there. This is what you read the next morning:

```text
$ ./path news
    day     | edges | added | gone | exposed | newly
------------+-------+-------+------+---------+-------
 2026-12-01 | 22328 | 22328 |    0 |    3783 |  3783
 2026-12-02 | 22326 |    21 |   23 |       0 |     0
 2026-12-03 | 22330 |    35 |   31 |    3835 |  3835
(3 rows)

         new_edge          | exposed_now | because_of_it
---------------------------+-------------+---------------
 srv-118 signed in adm-1   |        3835 |          3835
 proj-204 admin on srv-251 |        3835 |             9
 u4999 member of proj-007  |        3835 |             1
(3 rows)
```

35 edges are new that night. 31 people changed to another team, and two servers got a new project. flarepath points to the one that did it.

## What you'll learn

- Writing a change and its history in **one** command, with `RETURNING`
- Rows that may refer to something that comes later: deferred foreign keys
- Finding the cause by trying what would have happened without it
- A history that proves itself

## Step 1: keep what changes

```sql
-- One row for each night, every change since the night before, and who was exposed.
CREATE TABLE net.night (
    day     date        PRIMARY KEY,
    at      timestamptz NOT NULL DEFAULT now(),
    edges   integer     NOT NULL,
    exposed integer     NOT NULL
);
CREATE TABLE net.change (
    day  date    NOT NULL REFERENCES net.night DEFERRABLE INITIALLY DEFERRED,
    what "char"  NOT NULL CHECK (what IN ('+', '-')),
    src  integer NOT NULL REFERENCES net.node,
    how  text    NOT NULL REFERENCES net.power,
    dst  integer NOT NULL REFERENCES net.node,
    PRIMARY KEY (day, src, how, dst)
);
CREATE TABLE net.exposed (
    day  date    NOT NULL REFERENCES net.night DEFERRABLE INITIALLY DEFERRED,
    id   integer NOT NULL REFERENCES net.node,
    hops integer NOT NULL,
    PRIMARY KEY (day, id)
);
```

You could keep a copy of the whole net for every night. That's 22,000 rows each night, and nearly all of them the same. The changes are about fifty.

`DEFERRABLE INITIALLY DEFERRED` moves the check of the foreign key to the end of the transaction. We write the changes first and the row for the night last, because only then do we know how many are exposed. At the `COMMIT`, everything has to fit.

## Step 2: one command for both

The loader from F2.1 already does only what's different. It just doesn't tell anybody:

```sql
WITH old AS (
    DELETE FROM net.edge e WHERE NOT EXISTS (SELECT FROM wanted w WHERE (w.src, w.how, w.dst) = (e.src, e.how, e.dst)) RETURNING *
) INSERT INTO net.change SELECT night, '-', * FROM old;
GET DIAGNOSTICS gone = ROW_COUNT;
WITH new AS (
    INSERT INTO net.edge SELECT * FROM wanted ON CONFLICT DO NOTHING RETURNING *
) INSERT INTO net.change SELECT night, '+', * FROM new;
```

A `DELETE` or an `INSERT` can stand in a `WITH`, and `RETURNING` hands its rows on to the outer command. So the history gets exactly the rows that were really changed. If you worked out the difference in a separate query, the two could say different things.

## Step 3: a night

```sql
-- A whole night: load, find out who's exposed, and keep the result. Nights come in their order.
CREATE FUNCTION code.night(night date) RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    result text; last date := (SELECT max(day) FROM net.night);
BEGIN
    IF night <= last THEN RAISE EXCEPTION '% comes after %', last, night; END IF;
    result := code.take_in(night);
    IF code.crown() IS NULL THEN RAISE EXCEPTION 'there''s no group called crown, so nobody would ever be exposed'; END IF;
    ANALYZE net.edge;
    INSERT INTO net.exposed SELECT night, id, hops FROM code.exposed();
    INSERT INTO net.night (day, edges, exposed)
    SELECT night, (SELECT count(*) FROM net.edge), (SELECT count(*) FROM net.exposed WHERE day = night);
    RETURN format('%s: %s', night, result);
END $$;
```

- Nights come in their order. If yesterday's file is loaded after today's, every "change" would be wrong, so it's refused.
- `ANALYZE` after a big change tells the planner how many edges there are now.
- The check for `crown` looks silly until somebody renames that group. Then nobody would ever be exposed again, and the report would be green for years. **A tool that looks for problems has to notice when it's blind.**

```text
$ ./path night 2026-12-02 data/small.csv
ERROR:  2026-12-03 comes after 2026-12-02
CONTEXT:  PL/pgSQL function code.night(date) line 5 at RAISE
```

```sql
SELECT day, edges, exposed FROM net.night ORDER BY day;
```

```text
    day     | edges | exposed
------------+-------+---------
 2026-12-01 | 22328 |    3783
 2026-12-02 | 22326 |       0
 2026-12-03 | 22330 |    3835
(3 rows)
```

The whole night is one transaction. The refused file has left nothing behind.

## Step 4: who's to blame?

Each new edge is a suspect. You can't just take the ones on the shortest ways, because the way over `helpdesk` has been there for years. So ask for each of them the question from F2.4: **how many would be exposed without it?**

```sql
-- Which of last night's new edges are to blame? Those without which fewer accounts would be exposed.
CREATE VIEW report.blame AS
SELECT code.say(edge) AS new_edge, exposed_now, exposed_now - without_it AS because_of_it
FROM (SELECT (c.src, c.how, c.dst)::net.edge AS edge, n.exposed AS exposed_now,
             (SELECT count(*) FROM code.exposed(ARRAY[(c.src, c.how, c.dst)::net.edge])) AS without_it
      FROM net.change c JOIN net.night n USING (day)
      WHERE c.what = '+' AND n.day = (SELECT max(day) FROM net.night) AND n.exposed > 0) x
WHERE without_it < exposed_now
ORDER BY because_of_it DESC, 1;
```

Without `srv-118 signed in adm-1`, nobody would be exposed, so all 3,835 are because of this edge. `proj-204 admin on srv-251` has its part too. Nine accounts are only exposed because of **both** edges, so they're counted in both lines. That's right. Each of the two would be enough to save them.

```text
$ ./path way u0001 crown | tail -8
 13 | helpdesk  | admin on   | ws-0271
 14 | ws-0271   | signed in  | u0271
 15 | u0271     | member of  | proj-299
 16 | proj-299  | admin on   | srv-118
 17 | srv-118   | signed in  | adm-1
 18 | adm-1     | member of  | crown
(18 rows)
```

This works because there are few new edges. For the first night, all 22,000 are new, and the view would take half an hour. Don't ask it then.

## Break it: "newly exposed" and an outage

The news compares each account with the night before. Now think of this: the export fails on Tuesday, and there's no night for Tuesday. On Wednesday, what's "the night before"?

```sql
CREATE VIEW report.nights AS
SELECT day, edges, (SELECT count(*) FROM net.change c WHERE c.day = n.day AND what = '+') AS added,
       (SELECT count(*) FROM net.change c WHERE c.day = n.day AND what = '-') AS gone, exposed,
       (SELECT count(*) FROM net.exposed e WHERE e.day = n.day
           AND NOT EXISTS (SELECT FROM net.exposed x WHERE x.id = e.id AND x.day = (SELECT max(day) FROM net.night WHERE day < n.day))) AS newly
FROM net.night n ORDER BY day;
```

If you write `x.day = n.day - 1`, it finds nothing on Tuesday, and on Wednesday **everybody** is new. The alarm goes off for thousands of accounts, and people learn to ignore it. `(SELECT max(day) FROM net.night WHERE day < n.day)` takes the last night that there really was.

## Step 5: a history that proves itself

If you apply all changes one after the other, you must get the net that you have. It's easy to check, and it catches everything that somebody changes in `net.edge` by hand:

```sql
-- All changes, one after the other, have to give the net that we have.
SELECT test.same('the changes add up to the net', (SELECT count(*) FROM net.edge e
    FULL JOIN (SELECT DISTINCT ON (src, how, dst) * FROM net.change ORDER BY src, how, dst, day DESC) c USING (src, how, dst)
    WHERE (e IS NULL) IS DISTINCT FROM (c.what = '-'))::text, '0');
```

`DISTINCT ON (src, how, dst) ... ORDER BY ..., day DESC` keeps the last thing that happened to each edge. If that's a `+`, the edge has to be there, and if it's a `-`, it must not.

## Step 6: every night

```bash
# Load a file as one night. It ends with 1 if accounts are exposed that weren't the night before.
night() {
    [ -f "$2" ] || fail "there's no file $2"
    [[ $1 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || fail "the night has to be a day, such as 2026-12-01"
    sql -At <<SQL
BEGIN;
CREATE TEMP TABLE incoming (from_kind text, from_name text, how text, to_kind text, to_name text);
\\copy incoming FROM '$2' WITH (FORMAT csv, HEADER match)
SELECT code.night('$1');
COMMIT;
SQL
    news
}
```

It ends with 1 if somebody is newly exposed, so `cron` or your CI can call for help. `check.sh` plays all three nights in a new database and compares each answer with `expected.txt`:

```text
$ ./check.sh 2>/dev/null
ok   tests/test_blast.sql
ok   tests/test_cost.sql
ok   tests/test_cuts.sql
ok   tests/test_exposed.sql
ok   tests/test_load.sql
ok   tests/test_nights.sql
ok   tests/test_walk.sql
ok   tests/test_ways.sql
ok   three nights
```

> [!TIP]
> Give the lists the same protection as the crown. A file that says who can take over the company, and how, is just what an attacker wants. The account that runs flarepath should be able to read the lists, and do nothing else.

## Practice

**1.** An incident happened on 1 December. Write a query that gives the net as it was after any night, from the changes alone. How many edges did it have on 1 and on 2 December?

:::solution
```sql
SELECT day, (SELECT count(*) FROM (SELECT DISTINCT ON (src, how, dst) what FROM net.change c WHERE c.day <= n.day
                                   ORDER BY src, how, dst, c.day DESC) x WHERE what = '+') AS edges_from_changes, edges
FROM net.night n ORDER BY day;
```

```text
    day     | edges_from_changes | edges
------------+--------------------+-------
 2026-12-01 |              22328 | 22328
 2026-12-02 |              22326 | 22326
 2026-12-03 |              22330 | 22330
(3 rows)
```
:::

**2.** Which kinds of edges change the most, and which ones change rarely? What would you do with that?

:::solution
```sql
SELECT how, count(*) FILTER (WHERE what = '+') AS added, count(*) FILTER (WHERE what = '-') AS gone
FROM net.change WHERE day > '2026-12-01' GROUP BY how ORDER BY count(*) DESC, how;
```

```text
    how    | added | gone
-----------+-------+------
 member of |    53 |   52
 signed in |     1 |    2
 admin on  |     2 |    0
(3 rows)
```

People change teams every day, and nobody needs to look at that. New admin rights and new sessions of important accounts are rare. You could send them as a message by themselves, even if nobody is exposed by them today.
:::

**3.** The head of IT says: "`adm-1` is allowed on `srv-118`. Turn off the alarm for it." What do you say, and what do you build?

:::answer
The session is allowed, but it still exposes 3,835 accounts, and that doesn't change because someone allows it. What you can build is a table of accepted edges with a name, a reason and a last day. The report shows them in a part of their own, and after the last day the alarm comes back by itself. Don't leave them out silently, or the crown is open again and nobody knows.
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
    services:
      db:
        image: postgres:${{ matrix.postgres }}
        env: { POSTGRES_PASSWORD: ci }
        ports: ['5432:5432']
        options: --health-cmd "pg_isready -U postgres" --health-interval 2s --health-retries 30
    env: { PGHOST: localhost, PGUSER: postgres, PGPASSWORD: ci }
    steps:
      - uses: actions/checkout@v7
      - run: shellcheck path check.sh
      - run: ./check.sh
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# The tests, and then three nights of the invented company: the answers have to be the ones we've read and approved.
set -euo pipefail
cd "$(dirname "$0")"
./path test

export PGDATABASE=flarepath_check
dropdb --if-exists "$PGDATABASE"
./path deploy
out=$(mktemp)
{
    ./path make
    ./path exposed
    ./path way u0001 crown
    ./path plan
    ./path later
    ./path news || echo "newly exposed accounts"
} > "$out"
diff -B expected.txt <(sed 's/ *$//' "$out")
echo "ok   three nights"
dropdb "$PGDATABASE"
```
:::

:::solution code/10_load.sql
```sql
-- Make the net say what "incoming" says: add what's new, take out what's gone, and write down both.
CREATE FUNCTION code.take_in(night date) RETURNS text LANGUAGE plpgsql AS $$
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

    WITH old AS (
        DELETE FROM net.edge e WHERE NOT EXISTS (SELECT FROM wanted w WHERE (w.src, w.how, w.dst) = (e.src, e.how, e.dst)) RETURNING *
    ) INSERT INTO net.change SELECT night, '-', * FROM old;
    GET DIAGNOSTICS gone = ROW_COUNT;
    WITH new AS (
        INSERT INTO net.edge SELECT * FROM wanted ON CONFLICT DO NOTHING RETURNING *
    ) INSERT INTO net.change SELECT night, '+', * FROM new;
    GET DIAGNOSTICS added = ROW_COUNT;
    DROP TABLE wanted;
    RETURN format('%s added, %s gone, %s in all', added, gone, (SELECT count(*) FROM net.edge));
END $$;

-- A whole night: load, find out who's exposed, and keep the result. Nights come in their order.
CREATE FUNCTION code.night(night date) RETURNS text LANGUAGE plpgsql AS $$
DECLARE
    result text; last date := (SELECT max(day) FROM net.night);
BEGIN
    IF night <= last THEN RAISE EXCEPTION '% comes after %', last, night; END IF;
    result := code.take_in(night);
    IF code.crown() IS NULL THEN RAISE EXCEPTION 'there''s no group called crown, so nobody would ever be exposed'; END IF;
    ANALYZE net.edge;
    INSERT INTO net.exposed SELECT night, id, hops FROM code.exposed();
    INSERT INTO net.night (day, edges, exposed)
    SELECT night, (SELECT count(*) FROM net.edge), (SELECT count(*) FROM net.exposed WHERE day = night);
    RETURN format('%s: %s', night, result);
END $$;
```
:::

:::solution code/70_news.sql
```sql
CREATE VIEW report.nights AS
SELECT day, edges, (SELECT count(*) FROM net.change c WHERE c.day = n.day AND what = '+') AS added,
       (SELECT count(*) FROM net.change c WHERE c.day = n.day AND what = '-') AS gone, exposed,
       (SELECT count(*) FROM net.exposed e WHERE e.day = n.day
           AND NOT EXISTS (SELECT FROM net.exposed x WHERE x.id = e.id AND x.day = (SELECT max(day) FROM net.night WHERE day < n.day))) AS newly
FROM net.night n ORDER BY day;

-- Which of last night's new edges are to blame? Those without which fewer accounts would be exposed.
CREATE VIEW report.blame AS
SELECT code.say(edge) AS new_edge, exposed_now, exposed_now - without_it AS because_of_it
FROM (SELECT (c.src, c.how, c.dst)::net.edge AS edge, n.exposed AS exposed_now,
             (SELECT count(*) FROM code.exposed(ARRAY[(c.src, c.how, c.dst)::net.edge])) AS without_it
      FROM net.change c JOIN net.night n USING (day)
      WHERE c.what = '+' AND n.day = (SELECT max(day) FROM net.night) AND n.exposed > 0) x
WHERE without_it < exposed_now
ORDER BY because_of_it DESC, 1;
```
:::

:::solution expected.txt
```text
2026-12-01: 22328 added, 0 gone, 22328 in all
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

 nr |            cut            | left_exposed
----+---------------------------+--------------
  1 | srv-233 signed in adm-3   |         3783
  2 | srv-vault signed in adm-2 |            0
(2 rows)

2026-12-02: 21 added, 23 gone, 22326 in all
2026-12-03: 35 added, 31 gone, 22330 in all
    day     | edges | added | gone | exposed | newly
------------+-------+-------+------+---------+-------
 2026-12-01 | 22328 | 22328 |    0 |    3783 |  3783
 2026-12-02 | 22326 |    21 |   23 |       0 |     0
 2026-12-03 | 22330 |    35 |   31 |    3835 |  3835
(3 rows)

         new_edge          | exposed_now | because_of_it
---------------------------+-------------+---------------
 srv-118 signed in adm-1   |        3835 |          3835
 proj-204 admin on srv-251 |        3835 |             9
 u4999 member of proj-007  |        3835 |             1
(3 rows)

newly exposed accounts
```
:::

:::solution make/company.sql
```sql
-- An invented company: 5,000 people, their groups and their machines. The same for everybody, because all "chance" is md5.
\set ON_ERROR_STOP on
BEGIN;
TRUNCATE net.node, net.edge, net.night RESTART IDENTITY CASCADE;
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
SELECT code.night('2026-12-01');
COMMIT;
VACUUM ANALYZE net.node, net.edge;
```
:::

:::solution make/later.sql
```sql
-- The two nights after. Each one is the net as it was, with a few changes.
\set ON_ERROR_STOP on
BEGIN;
CREATE TEMP TABLE incoming AS
SELECT f.kind AS from_kind, f.name AS from_name, e.how, t.kind AS to_kind, t.name AS to_name
FROM net.edge e JOIN net.node f ON f.id = e.src JOIN net.node t ON t.id = e.dst;

-- 2 December: the two cuts are made. And, as every day, some people change to another team.
DELETE FROM incoming WHERE (from_name, to_name) IN (('srv-233', 'adm-3'), ('srv-vault', 'adm-2'));
UPDATE incoming SET to_name = 'team-07' WHERE from_name BETWEEN 'u0100' AND 'u0120' AND to_name LIKE 'team-%';
SELECT code.night('2026-12-02');

-- 3 December: more people move, two servers get a new project, and somebody has looked after a server.
UPDATE incoming SET to_name = 'team-31' WHERE from_name BETWEEN 'u2000' AND 'u2030' AND to_name LIKE 'team-%';
INSERT INTO incoming VALUES
    ('group', 'proj-101', 'admin on', 'machine', 'srv-250'), ('group', 'proj-204', 'admin on', 'machine', 'srv-251'),
    ('machine', 'srv-118', 'signed in', 'user', 'adm-1'), ('user', 'u4999', 'member of', 'group', 'proj-007');
SELECT code.night('2026-12-03');
COMMIT;
```
:::

:::solution path
```bash
#!/usr/bin/env bash
# ./path deploy | night 2026-12-01 data/small.csv | make | later | news | from USER | way FROM TO | cheap FROM TO | exposed | blast | cuts | plan | test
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

# Load a file as one night. It ends with 1 if accounts are exposed that weren't the night before.
night() {
    [ -f "$2" ] || fail "there's no file $2"
    [[ $1 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || fail "the night has to be a day, such as 2026-12-01"
    sql -At <<SQL
BEGIN;
CREATE TEMP TABLE incoming (from_kind text, from_name text, how text, to_kind text, to_name text);
\\copy incoming FROM '$2' WITH (FORMAT csv, HEADER match)
SELECT code.night('$1');
COMMIT;
SQL
    news
}

news() {
    sql -c 'SELECT * FROM (SELECT * FROM report.nights ORDER BY day DESC LIMIT 7) n ORDER BY day' -c 'TABLE report.blame'
    [ "$(sql -Atc 'SELECT newly FROM report.nights ORDER BY day DESC LIMIT 1')" = 0 ]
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
    night)   night "${2:?which day?}" "${3:?which file?}" ;;
    make)    sql -At -f make/company.sql ;;
    later)   sql -At -f make/later.sql ;;
    news)    news ;;
    from)    ask "SELECT * FROM report.from_here(:'v1');" "${2:?which account?}" ;;
    way)     ask "SELECT * FROM report.way(:'v1', :'v2');" "${2:?from where?}" "${3:?to where?}" ;;
    cheap)   ask "SELECT * FROM report.cheap(:'v1', :'v2');" "${2:?from where?}" "${3:?to where?}" ;;
    exposed) ask "TABLE report.exposed;" ;;
    blast)   ask "SELECT * FROM report.blast() LIMIT 12;" ;;
    cuts)    ask "TABLE report.cuts;" ;;
    plan)    ask "TABLE report.plan ORDER BY nr;" ;;
    test)    run_tests ;;
    *)       fail "use deploy, night DAY FILE, make, later, news, from USER, way FROM TO, cheap FROM TO, exposed, blast, cuts, plan or test" ;;
esac
```
:::

:::solution tables/002_nights.sql
```sql
-- One row for each night, every change since the night before, and who was exposed.
CREATE TABLE net.night (
    day     date        PRIMARY KEY,
    at      timestamptz NOT NULL DEFAULT now(),
    edges   integer     NOT NULL,
    exposed integer     NOT NULL
);
CREATE TABLE net.change (
    day  date    NOT NULL REFERENCES net.night DEFERRABLE INITIALLY DEFERRED,
    what "char"  NOT NULL CHECK (what IN ('+', '-')),
    src  integer NOT NULL REFERENCES net.node,
    how  text    NOT NULL REFERENCES net.power,
    dst  integer NOT NULL REFERENCES net.node,
    PRIMARY KEY (day, src, how, dst)
);
CREATE TABLE net.exposed (
    day  date    NOT NULL REFERENCES net.night DEFERRABLE INITIALLY DEFERRED,
    id   integer NOT NULL REFERENCES net.node,
    hops integer NOT NULL,
    PRIMARY KEY (day, id)
);
```
:::

:::solution tests/test_load.sql
```sql
CREATE TEMP TABLE incoming (from_kind text, from_name text, how text, to_kind text, to_name text);
INSERT INTO incoming VALUES ('user', 'ann', 'member of', 'group', 'staff'), ('group', 'staff', 'admin on', 'machine', 'pc1');
SELECT test.same('the first time', code.take_in('2026-12-01'), '2 added, 0 gone, 2 in all');
UPDATE incoming SET to_name = 'pc2' WHERE to_name = 'pc1';
SELECT test.same('only the difference', code.take_in('2026-12-02'), '1 added, 1 gone, 2 in all');
INSERT INTO incoming VALUES ('machine', 'pc1', 'admin on', 'user', 'ann');
DO $$ BEGIN
    PERFORM code.take_in('2026-12-03');
    RAISE EXCEPTION 'a machine can''t be an admin';
EXCEPTION WHEN raise_exception THEN
    PERFORM test.same('nonsense is refused', SQLERRM, 'this can''t be: pc1 admin on ann');
END $$;
```
:::

:::solution tests/test_nights.sql
```sql
CREATE TEMP TABLE incoming (from_kind text, from_name text, how text, to_kind text, to_name text);
INSERT INTO incoming VALUES ('user', 'boss', 'member of', 'group', 'crown'), ('user', 'ann', 'admin on', 'machine', 'pc'), ('user', 'bob', 'member of', 'group', 'staff');
SELECT code.night('2026-12-01');
INSERT INTO incoming VALUES ('machine', 'pc', 'signed in', 'user', 'boss'), ('machine', 'other', 'signed in', 'user', 'bob');
SELECT code.night('2026-12-02');
SELECT test.same('one night is quiet, and the next one isn''t',
    (SELECT string_agg(concat_ws(' ', day, added, gone, exposed, newly), ', ') FROM report.nights), '2026-12-01 3 0 0 0, 2026-12-02 2 0 1 1');
SELECT test.same('the edge that did it', (SELECT string_agg(new_edge || ' ' || because_of_it, ', ') FROM report.blame), 'pc signed in boss 1');

-- All changes, one after the other, have to give the net that we have.
SELECT test.same('the changes add up to the net', (SELECT count(*) FROM net.edge e
    FULL JOIN (SELECT DISTINCT ON (src, how, dst) * FROM net.change ORDER BY src, how, dst, day DESC) c USING (src, how, dst)
    WHERE (e IS NULL) IS DISTINCT FROM (c.what = '-'))::text, '0');
```
:::

`check.sh` has to be executable: `chmod +x check.sh`.

## Self-check

> [!CHECK]
> - Why should a change and its history be one command?
> - What does `DEFERRABLE INITIALLY DEFERRED` allow?
> - How do you find out which of 35 changes caused the problem?
> - Why does the loader stop when there's no `crown`?

## Checkpoint

That's level 2. You can walk through a graph, find the best way and the smallest cut, and prove both. So far you've used what PostgreSQL gives you. In level 3 you'll give it something new: your own aggregates, packed as an extension.
