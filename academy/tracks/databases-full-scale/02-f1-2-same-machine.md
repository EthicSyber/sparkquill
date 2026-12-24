---
title: "F1.2: One machine, many names"
group: "Level 1: Solid (cinderstock)"
summary: Decide which lines in different files are about the same machine, survive docks and fake serial numbers, and prove that the order of the lines doesn't matter.
decks: [sql]
tags: [sql, postgresql, network-basics]
---
## What you'll build

A register with one row for each machine there really is:

```text
$ ./stock show machines
 id |   serial   |  tag   |  hostname   |       os        |     ip     |     owner
----+------------+--------+-------------+-----------------+------------+---------------
  1 | 5CD4211HJK | A-1007 | ws-07       | Windows 11 24H2 | 10.20.0.27 | Hana Novak
  2 | 7XK2M13    | A-1005 | front-desk  | Windows 11 25H2 | 10.20.0.25 | Reception
  3 | 7XK2M14    | A-1006 |             |                 |            | Warehouse
  4 | 9JT4M83    | A-1008 | srv-db01    | Ubuntu 26.04    | 10.20.0.8  | IT
  5 | LR0B7T2X   | A-1012 |             |                 |            | Tom Avery
  6 | PF3K9Q1A   | A-1001 | ws-01       | Windows 11 25H2 | 10.20.0.21 | Farah Aziz
  7 | PF3K9Q2B   | A-1002 | ws-02       | Windows 11 24H2 |            | Kai Lindqvist
  8 | PF4M2C7D   | A-1003 | ws-03       | Windows 11 25H2 | 10.20.0.23 | Mira Osei
  9 |            |        | srv-build01 | Ubuntu 24.04    | 10.20.0.9  |
 10 |            |        | srv-lab01   | Ubuntu 26.04    | 10.20.0.10 |
 11 |            |        | printer-1   |                 | 10.20.0.40 |
 12 |            |        |             |                 | 10.20.0.78 |
(12 rows)
```

And a list of what a person has to look at:

```text
$ ./stock show questions
                 question                 |                   about
------------------------------------------+-------------------------------------------
 a network card that several machines use | 00:50:b6:99:00:0d
 bought, but never seen                   | A-1006 (Warehouse)
 bought, but never seen                   | A-1012 (Tom Avery)
 one serial number, several asset tags    | A-1007, A-1011
 on the network, but not in the purchases | 10.20.0.78, dc:a6:32:5e:77:4d
 on the network, but not in the purchases | printer-1, 10.20.0.40, a4:bb:6d:30:00:40
 on the network, but not in the purchases | srv-build01, 10.20.0.9, a4:bb:6d:20:00:09
 on the network, but not in the purchases | srv-lab01, 10.20.0.10, a4:bb:6d:20:00:0a
(8 rows)
```

A board that nobody knows, at 10.20.0.78, is on this network. You'd never have found it by looking at one list alone.

## What you'll learn

- **Entity resolution**: finding out which records mean the same thing
- Strong names, weak names, and names that lie
- Merging two rows safely, with foreign keys as your safety net
- A **property test**: shuffle the input, and expect the same answer

## The plan

Each source knows machines by another name:

| Source | Serial number | MAC address | Host name | IP address |
|---|---|---|---|---|
| purchases | yes | | | |
| agents | yes, mostly | yes | yes | |
| scan | | yes | sometimes | yes |

The agents are the bridge. They know the serial number, which leads to the purchase, and the network cards, which lead to the scan.

## Break it: join on what looks the same

First attempt: two lines are the same machine if they share a serial number.

```sql
SELECT upper(btrim(serial)) AS serial, string_agg(source || ' ' || name, ', ' ORDER BY source, name) AS all_one_machine
FROM (SELECT serial, 'purchase' AS source, asset_tag AS name FROM inbox.purchases
      UNION ALL SELECT serial, 'agent', hostname FROM inbox.agents) AS x
GROUP BY 1 HAVING count(*) > 2;
```

```text
     serial     |                      all_one_machine
----------------+-----------------------------------------------------------
 5CD4211HJK     | agent WS-07.example.net, purchase A-1007, purchase A-1011
 DEFAULT STRING | agent srv-build01, purchase A-1009, purchase A-1010
(2 rows)
```

The first line is right. In the second, a build server and two purchases become one, only because nobody filled in the number. `code.serial` from the last lesson takes care of that.

Second attempt: they're the same if they share a network card.

```sql
SELECT a.hostname, b.hostname AS same_machine_as, card
FROM code.agents a JOIN code.agents b ON a.line < b.line
CROSS JOIN LATERAL (SELECT unnest(a.macs) INTERSECT SELECT unnest(b.macs)) AS shared (card);
```

```text
 hostname | same_machine_as |       card
----------+-----------------+-------------------
 ws-01    | ws-02           | 00:50:b6:99:00:0d
(1 row)
```

Farah and Kai have a laptop each. But both have used the same dock, and the dock has a network card of its own. By this rule, two people have one laptop, and one of the two vanishes from the register.

And the host name? It's the weakest of all. The next person gets a new laptop, and it's called `ws-01` again.

So here's the order we trust them in:

1. The **serial number** belongs to the machine for life.
2. A **network card** belongs to one machine, unless two serial numbers have reported it.
3. A **host name** or an **IP address** never says who somebody is. It's only what they're called at the moment.

## Step 1: the tables

```sql
CREATE SCHEMA stock;

-- One row for each machine there really is.
CREATE TABLE stock.machine (
    id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    serial text UNIQUE,                 -- NULL: we only know it by its network card
    since  date NOT NULL
);

-- Which machine a network card belongs to. A card that several machines use belongs to none.
CREATE TABLE stock.mac (
    mac        macaddr PRIMARY KEY,
    machine_id integer REFERENCES stock.machine,
    shared     boolean NOT NULL DEFAULT false,
    CHECK (shared = (machine_id IS NULL))
);
CREATE INDEX ON stock.mac (machine_id);

-- Which machine a line in a file is about.
CREATE TABLE stock.seen (
    batch_id   integer NOT NULL REFERENCES inbox.batch ON DELETE CASCADE,
    line       integer NOT NULL,
    machine_id integer NOT NULL REFERENCES stock.machine,
    PRIMARY KEY (batch_id, line)
);
CREATE INDEX ON stock.seen (machine_id, batch_id);
```

`CHECK (shared = (machine_id IS NULL))` rules out two states that make no sense: a shared card with an owner, and a card of nobody that isn't shared. If you find yourself writing "this should never happen" next to a column, write a `CHECK` instead.

`stock.seen` is the memory of every decision. It says: line 3 of that file was about machine 7. When someone asks "why do you think this is my laptop?", you can show the lines.

## Step 2: addresses that are made up

```sql
-- Phones and laptops make up an address for each network. The second-lowest bit of the first byte says so.
CREATE FUNCTION code.made_up(m macaddr) RETURNS boolean LANGUAGE sql IMMUTABLE AS $$
    SELECT (m & '02:00:00:00:00:00') <> '00:00:00:00:00:00'
$$;
```

Every network card gets a number from its maker. But phones, and many laptops, invent another one for each network, so nobody can follow them around. They have to mark it, with one bit in the first byte. `&` compares two MAC addresses bit by bit.

```sql
SELECT mac, code.made_up(mac) FROM code.scan WHERE mac IS NOT NULL ORDER BY code.made_up(mac) DESC, line LIMIT 3;
```

```text
        mac        | made_up
-------------------+---------
 02:11:32:5e:77:01 | t
 a4:bb:6d:10:00:01 | f
 00:50:b6:99:00:0d | f
(3 rows)
```

If we made a machine out of each of these, every visitor's phone would be a new "unknown device", and the list would be useless within a week. Virtual machines and containers often have this bit too. If you want those in your register, give them an agent.

## Step 3: matching, one rule after the other

The procedure `code.match` has five parts, and the order is the idea.

**First, the serial numbers**, from both files at once:

```sql
-- 1. A serial number is the best name a machine has.
INSERT INTO stock.machine (serial, since)
SELECT serial, night FROM code.purchases WHERE batch_id = paper_batch AND serial IS NOT NULL
UNION
SELECT serial, night FROM code.agents WHERE batch_id = agent_batch AND serial IS NOT NULL
ORDER BY serial
ON CONFLICT (serial) DO NOTHING;
```

`ON CONFLICT DO NOTHING` means "if it's there already, fine". That makes the step **idempotent**: running it twice does the same as running it once.

**Then the cards that lie.** We do this before any card gets an owner:

```sql
-- 2. A card that two serial numbers report is a dock or an adapter. It says nothing about who's there.
INSERT INTO stock.mac (mac, shared)
SELECT mac, true
FROM (SELECT card AS mac, a.serial FROM code.agents a, unnest(a.macs) card WHERE a.batch_id = agent_batch
      UNION
      SELECT c.mac, m.serial FROM stock.mac c JOIN stock.machine m ON m.id = c.machine_id) AS pairs
GROUP BY mac HAVING count(DISTINCT serial) > 1
ON CONFLICT (mac) DO UPDATE SET machine_id = NULL, shared = true;
```

It collects every pair of card and serial number that we've ever met, tonight's and the ones we already know. A card with two serial numbers is a dock. From now on it belongs to nobody.

**Then the honest cards** go to the machine that reports them. This is also where a stranger gets a name. The board at 10.20.0.78 was only a MAC address on the first night. On the second night somebody has installed an agent on it:

```text
$ ./stock load data/2026-12-02
loaded 2026-12-02
```
```sql
SELECT id, serial, hostname, os, ip FROM report.machines WHERE ip = '10.20.0.78';
SELECT id, serial, since FROM stock.machine WHERE serial = '10000000A1B2C3D4';
```

```text
 id |      serial      | hostname  |    os     |     ip
----+------------------+-----------+-----------+------------
 13 | 10000000A1B2C3D4 | sensor-77 | Debian 13 | 10.20.0.78
(1 row)

 id |      serial      |   since
----+------------------+------------
 13 | 10000000A1B2C3D4 | 2026-12-01
(1 row)
```

The new machine has the date of the old one: we've known it since the first night, only without its name.

**Last**, agents without a serial number are found by their cards, and whatever is left in the scan becomes a new machine without a name. Then each line gets its entry in `stock.seen`.

> [!NOTE]
> Parts 1, 2 and 5 work on all lines at once. Parts 3 and 4 use a loop, because there each decision depends on the one before: the first line may create the machine that the second one belongs to. A loop in SQL isn't a sin. It's slow for a million lines, and these are the few that the fast steps left over.

## Step 4: merging two rows

```sql
-- Two rows turned out to be the same machine. A table that's forgotten here makes the DELETE fail.
CREATE PROCEDURE code.merge(old integer, new integer) LANGUAGE plpgsql AS $$
BEGIN
    UPDATE stock.mac  SET machine_id = new WHERE machine_id = old;
    UPDATE stock.seen SET machine_id = new WHERE machine_id = old;
    UPDATE stock.machine n SET since = least(n.since, o.since) FROM stock.machine o WHERE n.id = new AND o.id = old;
    DELETE FROM stock.machine WHERE id = old;
END $$;
```

Everything that points to the old row has to point to the new one before the old one goes. In a year there'll be more tables, and someone will forget to add one here. What happens then? Let's try it, without the line for `stock.mac`:

```sql
BEGIN;
UPDATE stock.seen SET machine_id = 1 WHERE machine_id = 2;
DELETE FROM stock.machine WHERE id = 2;
ROLLBACK;
```

```text
ERROR:  update or delete on table "machine" violates foreign key constraint "mac_machine_id_fkey" on table "mac"
DETAIL:  Key (id)=(2) is still referenced from table "mac".
```

The foreign key refuses. That's why there's no `ON DELETE CASCADE` on `stock.mac`: it would quietly delete the card together with the machine, and you'd notice months later, or never. **Choose CASCADE only where the rows really are part of each other**, such as a batch and its lines.

When are two rows *not* merged? When both have had an agent. A USB network card can move from one computer to another, and then two real machines have reported it. `code.had_agent` catches that, and the card counts as shared from then on.

## Step 5: questions for a person

Some things can't be decided by a rule. Is A-1006 in a cupboard, or stolen? Is 10.20.0.40 a printer that nobody wrote down, or something worse?

```sql
-- What a person has to look at, because no rule can know the answer.
CREATE VIEW report.questions AS
SELECT 'bought, but never seen' AS question, tag || ' (' || owner || ')' AS about
FROM report.machines WHERE tag IS NOT NULL AND hostname IS NULL AND ip IS NULL
UNION ALL
SELECT 'on the network, but not in the purchases', concat_ws(', ', hostname, host(ip), (SELECT min(mac::text) FROM stock.mac WHERE machine_id = m.id))
```

It's tempting to let the program guess. But a wrong guess looks exactly like a fact. A question looks like a question.

> [!TIP]
> Look at `ws-02` in the first table: it has no IP address. The scan did find one, 10.20.0.22, but with the card of the dock. It could be Farah or Kai. An empty field is the correct answer.

## Step 6: does the order matter?

Files come sorted by name today and by serial number tomorrow. If the answer depends on that, you have a bug that comes and goes. You could write a test with two orders. Or you let the computer try twenty:

```sql
-- Whatever order the lines are in, the answer is the same.
CREATE FUNCTION test.picture() RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(x, '; ' ORDER BY x) FROM (
        SELECT coalesce(m.serial, 'no serial') || ': ' || string_agg(c.mac::text, ', ' ORDER BY c.mac) AS x
        FROM stock.machine m LEFT JOIN stock.mac c ON c.machine_id = m.id GROUP BY m.id) AS y
$$;
DO $$
DECLARE
    agents text[] := ARRAY['AAA1 one a4:00:00:00:00:01;00:50:00:00:00:99', 'BBB2 two 00:50:00:00:00:99;a4:00:00:00:00:02',
                           'n/a three a4:00:00:00:00:03', 'DDD4 five a4:00:00:00:00:06;a4:00:00:00:00:07'];
    scan   text[] := ARRAY['10.20.0.99 00:50:00:00:00:99', '10.20.0.4 a4:00:00:00:00:04', '10.20.0.7 a4:00:00:00:00:07'];
    first_picture text;
BEGIN
    FOR round IN 1..20 LOOP
        TRUNCATE inbox.batch, stock.machine CASCADE;
        agents := ARRAY(SELECT l FROM unnest(agents) l ORDER BY random());
        scan := ARRAY(SELECT l FROM unnest(scan) l ORDER BY random());
        CALL test.agents('2026-12-01', VARIADIC agents);
        CALL test.scan('2026-12-01', VARIADIC scan);
        CALL code.match('2026-12-01');
        first_picture := coalesce(first_picture, test.picture());
        PERFORM test.same('round ' || round, test.picture(), first_picture);
    END LOOP;
END $$;
```

This is called a **property test**. You don't say what the answer is. You say what's always true about it: the same lines in another order give the same picture.

```text
$ ./stock test
ok   tests/test_clean.sql
ok   tests/test_inbox.sql
ok   tests/test_match.sql
```

Does this test notice anything? Try it. Change `> 1` in part 2 to `> 99`, so that no card is ever shared, and run it again:

```text
$ ./stock test
ok   tests/test_clean.sql
ok   tests/test_inbox.sql
ERROR:  duplicate key value violates unique constraint "mac_pkey"
DETAIL:  Key (mac)=(00:50:00:00:00:99) already exists.
CONTEXT:  SQL statement "INSERT INTO stock.mac (mac, machine_id) VALUES (r.card, r.id)"
PL/pgSQL function code.match(date) line 36 at SQL statement
FAIL tests/test_match.sql
```

It fails, and long before the shuffling. Undo the change.

## Practice

**1.** Someone replaces the main board of `srv-db01`. The serial number changes, and the network card with it. What will the register say?

:::answer
A new machine appears that nobody bought, and `srv-db01` with its old number is never seen again. No rule here can know that it's the same server, since nothing strong has stayed the same. It shows up twice in the questions, and a person has to decide. You could give them a tool for it: `CALL code.merge(old, new)` already does the work.
:::

**2.** Two agents report the same serial number, but different cards and different host names. The makers promise that this can't happen, and it does. Write a query that finds it.

:::solution
```sql
SELECT serial, count(DISTINCT hostname) AS names, string_agg(hostname, ', ' ORDER BY hostname) AS which
FROM code.agents JOIN inbox.batch b ON b.id = batch_id
WHERE b.day = (SELECT max(day) FROM inbox.batch) AND serial IS NOT NULL
GROUP BY serial HAVING count(DISTINCT hostname) > 1;
```

```text
 serial | names | which
--------+-------+-------
(0 rows)
```

There's none in our files. It belongs into `report.questions`. Virtual machines that were copied together with their number are the usual cause.
:::

**3.** Why does part 2 look at the cards in `stock.mac` too, and not only at tonight's agents?

:::hint
Farah works from home on Monday, and Kai on Tuesday.
:::

:::answer
Then the dock is reported by only one of them each night, and within one night it looks like an honest card. Only together with what we knew before do you see two serial numbers.
:::

## The files

Copy your folder first, or commit it, so you can go back. These are new or have changed:

:::solution code/30_match.sql
```sql
-- Which machine is each line about?

-- Phones and laptops make up an address for each network. The second-lowest bit of the first byte says so.
CREATE FUNCTION code.made_up(m macaddr) RETURNS boolean LANGUAGE sql IMMUTABLE AS $$
    SELECT (m & '02:00:00:00:00:00') <> '00:00:00:00:00:00'
$$;

CREATE FUNCTION code.batch(which text, night date) RETURNS integer LANGUAGE sql STABLE AS $$
    SELECT id FROM inbox.batch WHERE source = which AND day = night
$$;

-- The machine that owns one of these cards. If there are several, the one we've known the longest.
CREATE FUNCTION code.owner_of(cards macaddr[]) RETURNS integer LANGUAGE sql STABLE AS $$
    SELECT min(machine_id) FROM stock.mac WHERE mac = ANY (cards)
$$;

CREATE FUNCTION code.had_agent(machine integer) RETURNS boolean LANGUAGE sql STABLE AS $$
    SELECT EXISTS (SELECT FROM stock.seen JOIN inbox.batch b ON b.id = batch_id
                   WHERE machine_id = machine AND b.source = 'agents')
$$;

-- Two rows turned out to be the same machine. A table that's forgotten here makes the DELETE fail.
CREATE PROCEDURE code.merge(old integer, new integer) LANGUAGE plpgsql AS $$
BEGIN
    UPDATE stock.mac  SET machine_id = new WHERE machine_id = old;
    UPDATE stock.seen SET machine_id = new WHERE machine_id = old;
    UPDATE stock.machine n SET since = least(n.since, o.since) FROM stock.machine o WHERE n.id = new AND o.id = old;
    DELETE FROM stock.machine WHERE id = old;
END $$;

CREATE PROCEDURE code.match(night date) LANGUAGE plpgsql AS $$
DECLARE
    paper_batch integer := code.batch('purchases', night);
    agent_batch integer := code.batch('agents', night);
    scan_batch  integer := code.batch('scan', night);
    r           record;
    found_id    integer;
BEGIN
    -- 1. A serial number is the best name a machine has.
    INSERT INTO stock.machine (serial, since)
    SELECT serial, night FROM code.purchases WHERE batch_id = paper_batch AND serial IS NOT NULL
    UNION
    SELECT serial, night FROM code.agents WHERE batch_id = agent_batch AND serial IS NOT NULL
    ORDER BY serial
    ON CONFLICT (serial) DO NOTHING;

    -- 2. A card that two serial numbers report is a dock or an adapter. It says nothing about who's there.
    INSERT INTO stock.mac (mac, shared)
    SELECT mac, true
    FROM (SELECT card AS mac, a.serial FROM code.agents a, unnest(a.macs) card WHERE a.batch_id = agent_batch
          UNION
          SELECT c.mac, m.serial FROM stock.mac c JOIN stock.machine m ON m.id = c.machine_id) AS pairs
    GROUP BY mac HAVING count(DISTINCT serial) > 1
    ON CONFLICT (mac) DO UPDATE SET machine_id = NULL, shared = true;

    -- 3. The other cards belong to the machine that reports them. If the card was a stranger until now,
    --    the stranger has just told us its name.
    FOR r IN SELECT m.id, card, c.machine_id AS stranger
             FROM code.agents a JOIN stock.machine m USING (serial), unnest(a.macs) card
             LEFT JOIN stock.mac c ON c.mac = card
             WHERE a.batch_id = agent_batch AND NOT code.made_up(card) AND c.shared IS NOT true
               AND c.machine_id IS DISTINCT FROM m.id
             ORDER BY m.id, card
    LOOP
        IF r.stranger IS NULL THEN
            INSERT INTO stock.mac (mac, machine_id) VALUES (r.card, r.id);
        ELSIF code.had_agent(r.stranger) AND code.had_agent(r.id) THEN
            UPDATE stock.mac SET machine_id = NULL, shared = true WHERE mac = r.card;   -- two machines after all
        ELSIF EXISTS (SELECT FROM stock.machine WHERE id = r.stranger) THEN
            CALL code.merge(r.stranger, r.id);
        END IF;
    END LOOP;

    -- 4. Agents on machines without a serial number, and then everything else on the network.
    FOR r IN SELECT macs FROM code.agents WHERE batch_id = agent_batch AND serial IS NULL
             UNION ALL
             SELECT ARRAY[mac] FROM code.scan WHERE batch_id = scan_batch AND mac IS NOT NULL
    LOOP
        r.macs := ARRAY(SELECT card FROM unnest(r.macs) card LEFT JOIN stock.mac c ON c.mac = card
                        WHERE NOT code.made_up(card) AND c.shared IS NOT true ORDER BY card);
        CONTINUE WHEN r.macs = '{}';
        found_id := code.owner_of(r.macs);
        IF found_id IS NULL THEN
            INSERT INTO stock.machine (since) VALUES (night) RETURNING id INTO found_id;
        END IF;
        INSERT INTO stock.mac (mac, machine_id) SELECT card, found_id FROM unnest(r.macs) card
        ON CONFLICT (mac) DO NOTHING;
    END LOOP;

    -- 5. Now every line can find its machine.
    INSERT INTO stock.seen (batch_id, line, machine_id)
    SELECT batch_id, line, m.id FROM code.purchases JOIN stock.machine m USING (serial) WHERE batch_id = paper_batch
    UNION ALL
    SELECT batch_id, line, id
    FROM (SELECT batch_id, line, coalesce((SELECT m.id FROM stock.machine m WHERE m.serial = a.serial),
                                          code.owner_of(macs)) AS id
          FROM code.agents a WHERE batch_id = agent_batch) AS found
    WHERE id IS NOT NULL
    UNION ALL
    SELECT batch_id, line, c.machine_id FROM code.scan s JOIN stock.mac c USING (mac)
    WHERE batch_id = scan_batch AND NOT c.shared;
END $$;
```
:::

:::solution code/40_machines.sql
```sql
-- What each source said about a machine the last time.
CREATE VIEW report.machines AS
SELECT m.id, m.serial, p.asset_tag AS tag, coalesce(a.hostname, s.name) AS hostname, a.os || ' ' || a.os_version AS os, s.ip, p.owner
FROM stock.machine m
LEFT JOIN LATERAL (SELECT c.* FROM stock.seen JOIN code.purchases c USING (batch_id, line)
                   WHERE machine_id = m.id ORDER BY batch_id DESC, line LIMIT 1) p ON true
LEFT JOIN LATERAL (SELECT c.* FROM stock.seen JOIN code.agents c USING (batch_id, line)
                   WHERE machine_id = m.id ORDER BY batch_id DESC, line LIMIT 1) a ON true
LEFT JOIN LATERAL (SELECT c.* FROM stock.seen JOIN code.scan c USING (batch_id, line)
                   WHERE machine_id = m.id ORDER BY batch_id DESC, line LIMIT 1) s ON true
ORDER BY m.id;

-- What a person has to look at, because no rule can know the answer.
CREATE VIEW report.questions AS
SELECT 'bought, but never seen' AS question, tag || ' (' || owner || ')' AS about
FROM report.machines WHERE tag IS NOT NULL AND hostname IS NULL AND ip IS NULL
UNION ALL
SELECT 'on the network, but not in the purchases', concat_ws(', ', hostname, host(ip), (SELECT min(mac::text) FROM stock.mac WHERE machine_id = m.id))
FROM report.machines m WHERE tag IS NULL
UNION ALL
SELECT 'one serial number, several asset tags', string_agg(DISTINCT p.asset_tag, ', ')
FROM code.purchases p WHERE p.serial IS NOT NULL
GROUP BY p.serial HAVING count(DISTINCT p.asset_tag) > 1
UNION ALL
SELECT 'a network card that several machines use', mac::text FROM stock.mac WHERE shared
ORDER BY 1, 2;
```
:::

:::solution data/2026-12-02/agents.csv
```text
serial,hostname,os,os_version,macs
PF3K9Q1A,WS-01.example.net,Windows 11,25H2,A4-BB-6D-10-00-01;00-50-B6-99-00-0D
PF3K9Q2B,WS-02.example.net,Windows 11,24H2,A4-BB-6D-10-00-02;00-50-B6-99-00-0D
PF4M2C7D,ws-03,Windows 11,25H2,A4-BB-6D-10-00-03
7XK2M13,front-desk,Windows 11,25H2,a4bb.6d10.0005
5CD4211HJK,WS-07.example.net,Windows 11,24H2,A4-BB-6D-10-00-07
9JT4M83,srv-db01,Ubuntu,26.04,a4:bb:6d:20:00:08
Default string,srv-build01,Ubuntu,24.04,a4:bb:6d:20:00:09
To Be Filled By O.E.M.,srv-lab01,Ubuntu,26.04,a4:bb:6d:20:00:0a
LR0B7T2X,ws-12,Windows 11,25H2,A4-BB-6D-10-00-12
10000000a1b2c3d4,sensor-77,Debian,13,dc:a6:32:5e:77:4d
```
:::

:::solution data/2026-12-02/scan.csv
```text
ip,mac,name
10.20.0.21,a4:bb:6d:10:00:01,ws-01
10.20.0.22,00:50:b6:99:00:0d,ws-02
10.20.0.23,a4:bb:6d:10:00:12,ws-12
10.20.0.25,a4:bb:6d:10:00:05,front-desk
10.20.0.27,a4:bb:6d:10:00:07,ws-07
10.20.0.31,a4:bb:6d:10:00:03,ws-03
10.20.0.8,a4:bb:6d:20:00:08,srv-db01
10.20.0.9,a4:bb:6d:20:00:09,srv-build01
10.20.0.10,a4:bb:6d:20:00:0a,srv-lab01
10.20.0.40,a4:bb:6d:30:00:40,printer-1
10.20.0.78,dc:a6:32:5e:77:4d,sensor-77
```
:::

:::solution stock
```bash
#!/usr/bin/env bash
# ./stock deploy | load data/2026-12-01 | show problems | test
set -euo pipefail
cd "$(dirname "$0")"
export PGDATABASE=${PGDATABASE:-cinderstock} PGOPTIONS='-c client_min_messages=warning'

sql() { psql -X -q -v ON_ERROR_STOP=1 "$@"; }
fail() { echo "stock: $*" >&2; exit 2; }

deploy() {
    [ "$(sql -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname = '$PGDATABASE'")" = 1 ] ||
        createdb "$PGDATABASE"
    sql -c 'CREATE TABLE IF NOT EXISTS public.deployed (file text PRIMARY KEY, at timestamptz NOT NULL DEFAULT now())'
    local file steps=()
    for file in tables/*.sql; do
        if [ "$(sql -Atc "SELECT count(*) FROM public.deployed WHERE file = '$file'")" = 0 ]; then
            steps+=(-f "$file" -c "INSERT INTO public.deployed (file) VALUES ('$file')")
            echo "new: $file"
        fi
    done
    for file in code/*.sql; do steps+=(-f "$file"); done
    sql --single-transaction "${steps[@]}"
}

# The columns of each file, in the order in which they come.
columns() {
    case $1 in
        purchases) echo asset_tag,serial,model,bought_on,owner ;;
        agents)    echo serial,hostname,os,os_version,macs ;;
        scan)      echo ip,mac,name ;;
        *)         return 1 ;;
    esac
}

# copy_in SOURCE DAY COLUMNS: the commands that load one file into the inbox
copy_in() {
    cat <<SQL
CREATE TEMP TABLE incoming (line integer GENERATED ALWAYS AS IDENTITY (START WITH 2), ${3//,/ text,} text);
\\copy incoming ($3) FROM '$1.csv' WITH (FORMAT csv, HEADER match)
INSERT INTO inbox.batch (source, day) VALUES ('$1', '$2');
INSERT INTO inbox.$1 (batch_id, line, $3) SELECT currval('inbox.batch_id_seq'), line, $3 FROM incoming;
DROP TABLE incoming;
SQL
}

load() {
    local day file source cols script='BEGIN;'
    day=$(basename "$1")
    [[ $day =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || fail "the folder's name has to be a day, such as 2026-12-01"
    cd "$1"
    for file in *.csv; do
        source=${file%.csv}
        cols=$(columns "$source") || fail "$1: nobody knows what $file is"
        script+=$'\n'$(copy_in "$source" "$day" "$cols")
    done
    script+=$'\n'"CALL code.match('$day');"$'\n'$'COMMIT;'
    sql <<< "$script"
    echo "loaded $day"
}

show() {
    [[ $1 =~ ^[a-z_]+$ ]] || fail "that's not a report"
    sql -c "TABLE report.$1"
}

run_tests() {
    export PGDATABASE=cinderstock_test
    dropdb --if-exists "$PGDATABASE"
    deploy > /dev/null
    sql -f tests/tools.sql
    local file bad=0
    for file in tests/test_*.sql; do
        if sql -o /dev/null -c 'BEGIN' -f "$file" -c 'ROLLBACK'; then echo "ok   $file"; else echo "FAIL $file"; bad=1; fi
    done
    return $bad
}

case "${1:-}" in
    deploy) deploy ;;
    load)   load "${2:?which folder?}" ;;
    show)   show "${2:?which report?}" ;;
    test)   run_tests ;;
    *)      fail "use deploy, load DIR, show REPORT or test" ;;
esac
```
:::

:::solution tables/002_machines.sql
```sql
CREATE SCHEMA stock;

-- One row for each machine there really is.
CREATE TABLE stock.machine (
    id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    serial text UNIQUE,                 -- NULL: we only know it by its network card
    since  date NOT NULL
);

-- Which machine a network card belongs to. A card that several machines use belongs to none.
CREATE TABLE stock.mac (
    mac        macaddr PRIMARY KEY,
    machine_id integer REFERENCES stock.machine,
    shared     boolean NOT NULL DEFAULT false,
    CHECK (shared = (machine_id IS NULL))
);
CREATE INDEX ON stock.mac (machine_id);

-- Which machine a line in a file is about.
CREATE TABLE stock.seen (
    batch_id   integer NOT NULL REFERENCES inbox.batch ON DELETE CASCADE,
    line       integer NOT NULL,
    machine_id integer NOT NULL REFERENCES stock.machine,
    PRIMARY KEY (batch_id, line)
);
CREATE INDEX ON stock.seen (machine_id, batch_id);
```
:::

:::solution tests/test_match.sql
```sql
-- A small world of its own: two laptops that share a dock, a server without a serial number, a stranger.
CALL test.agents('2026-12-01', 'AAA1 one a4:00:00:00:00:01;00:50:00:00:00:99', 'BBB2 two a4:00:00:00:00:02;00:50:00:00:00:99',
                               'n/a three a4:00:00:00:00:03');
CALL test.scan('2026-12-01', '10.20.0.1 a4:00:00:00:00:01', '10.20.0.99 00:50:00:00:00:99', '10.20.0.3 a4:00:00:00:00:03',
                             '10.20.0.4 a4:00:00:00:00:04', '10.20.0.5 02:00:00:00:00:05');
CALL code.match('2026-12-01');

SELECT test.same('two laptops, a server and a stranger', (SELECT count(*) FROM stock.machine)::text, '4');
SELECT test.same('the dock is nobody', (SELECT shared::text FROM stock.mac WHERE mac = '00:50:00:00:00:99'), 'true');
SELECT test.same('a made-up address makes no machine', (SELECT count(*) FROM stock.mac WHERE code.made_up(mac))::text, '0');
SELECT test.same('the same card, the same machine',
    (SELECT count(DISTINCT machine_id) FROM stock.seen WHERE line = 4)::text, '1');

-- The next night the stranger has an agent and tells us its serial number.
CALL test.agents('2026-12-02', 'CCC3 four a4:00:00:00:00:04');
CALL test.scan('2026-12-02', '10.20.0.4 a4:00:00:00:00:04');
CALL code.match('2026-12-02');
SELECT test.same('it is still four machines', (SELECT count(*) FROM stock.machine)::text, '4');
SELECT test.same('and the stranger kept its past',
    (SELECT m.since || ' ' || count(*) FROM stock.machine m JOIN stock.seen ON machine_id = m.id WHERE serial = 'CCC3' GROUP BY m.id),
    '2026-12-01 3');

-- A network card moves from one machine with an agent to another: they stay two machines.
CALL test.agents('2026-12-03', 'CCC3 four a4:00:00:00:00:04;a4:00:00:00:00:03');
CALL code.match('2026-12-03');
SELECT test.same('still four', (SELECT count(*) FROM stock.machine)::text, '4');

-- Whatever order the lines are in, the answer is the same.
CREATE FUNCTION test.picture() RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(x, '; ' ORDER BY x) FROM (
        SELECT coalesce(m.serial, 'no serial') || ': ' || string_agg(c.mac::text, ', ' ORDER BY c.mac) AS x
        FROM stock.machine m LEFT JOIN stock.mac c ON c.machine_id = m.id GROUP BY m.id) AS y
$$;
DO $$
DECLARE
    agents text[] := ARRAY['AAA1 one a4:00:00:00:00:01;00:50:00:00:00:99', 'BBB2 two 00:50:00:00:00:99;a4:00:00:00:00:02',
                           'n/a three a4:00:00:00:00:03', 'DDD4 five a4:00:00:00:00:06;a4:00:00:00:00:07'];
    scan   text[] := ARRAY['10.20.0.99 00:50:00:00:00:99', '10.20.0.4 a4:00:00:00:00:04', '10.20.0.7 a4:00:00:00:00:07'];
    first_picture text;
BEGIN
    FOR round IN 1..20 LOOP
        TRUNCATE inbox.batch, stock.machine CASCADE;
        agents := ARRAY(SELECT l FROM unnest(agents) l ORDER BY random());
        scan := ARRAY(SELECT l FROM unnest(scan) l ORDER BY random());
        CALL test.agents('2026-12-01', VARIADIC agents);
        CALL test.scan('2026-12-01', VARIADIC scan);
        CALL code.match('2026-12-01');
        first_picture := coalesce(first_picture, test.picture());
        PERFORM test.same('round ' || round, test.picture(), first_picture);
    END LOOP;
END $$;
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

-- Short ways to write a file: 'serial hostname macs' for each agent, 'ip mac' for each line of a scan.
CREATE PROCEDURE test.agents(night date, VARIADIC lines text[]) LANGUAGE sql AS $$
    INSERT INTO inbox.batch (source, day) VALUES ('agents', night);
    INSERT INTO inbox.agents (batch_id, line, serial, hostname, macs)
    SELECT currval('inbox.batch_id_seq'), n + 1, split_part(l, ' ', 1), split_part(l, ' ', 2), split_part(l, ' ', 3)
    FROM unnest(lines) WITH ORDINALITY AS x (l, n);
$$;
CREATE PROCEDURE test.scan(night date, VARIADIC lines text[]) LANGUAGE sql AS $$
    INSERT INTO inbox.batch (source, day) VALUES ('scan', night);
    INSERT INTO inbox.scan (batch_id, line, ip, mac)
    SELECT currval('inbox.batch_id_seq'), n + 1, split_part(l, ' ', 1), split_part(l, ' ', 2)
    FROM unnest(lines) WITH ORDINALITY AS x (l, n);
$$;
```
:::

These files are the same as the night before:

```bash
mkdir -p data/2026-12-02
cp data/2026-12-01/purchases.csv data/2026-12-02/purchases.csv
```

## Self-check

> [!CHECK]
> - Why does a serial number count for more than a network card?
> - What's a dock's card doing in `stock.mac`, if it belongs to nobody?
> - What would `ON DELETE CASCADE` on `stock.mac` have hidden from you?
> - What does a property test check, if it doesn't know the right answer?

## Checkpoint

You have a register of machines, and a way to say why each line belongs to one. But it only knows today. Next: [F1.3: What was true that day](/tracks/databases-full-scale/f1-3-history).
