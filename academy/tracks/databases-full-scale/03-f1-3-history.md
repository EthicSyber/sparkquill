---
title: "F1.3: What was true that day"
group: "Level 1: Solid (cinderstock)"
summary: Store history as ranges of days, let the database refuse contradictions, and answer who had an IP address on the night of an incident.
decks: [sql]
tags: [sql, postgresql, incident-response]
---
## What you'll build

On Thursday, someone tells you: "On Tuesday night, 10.20.0.23 downloaded our whole customer list." Whose machine is that?

```text
$ ./stock who 10.20.0.23 2026-12-03
     ip     |        mac        | hostname |  serial  |   owner   |    during
------------+-------------------+----------+----------+-----------+---------------
 10.20.0.23 | a4:bb:6d:10:00:12 | ws-12    | LR0B7T2X | Tom Avery | [2026-12-02,)
(1 row)
$ ./stock who 10.20.0.23 2026-12-01
     ip     |        mac        | hostname |  serial  |   owner   |         during
------------+-------------------+----------+----------+-----------+-------------------------
 10.20.0.23 | a4:bb:6d:10:00:03 | ws-03    | PF4M2C7D | Mira Osei | [2026-12-01,2026-12-02)
(1 row)
```

If you only know today's answer, you knock on Tom's door. On the first of December, the address was Mira's.

```text
$ ./stock show changes
   night    | machine  |   field    |    before     |    after
------------+----------+------------+---------------+-------------
 2026-12-03 | A-1006   | bought_on  |               | 2023-03-04
 2026-12-03 | srv-ci01 | hostname   | srv-build01   | srv-ci01
 2026-12-03 | ws-02    | os_version | 24H2          | 25H2
 2026-12-03 | ws-02    | owner      | Kai Lindqvist | Noor Haddad
(4 rows)
```

## What you'll learn

- Ranges of days as a data type, and `@>` for "contains"
- **Exclusion constraints**: rules about two rows at once
- What "no report tonight" means, and why it isn't the same everywhere
- Working everything out again from the raw files

## Break it: UPDATE forgets

The usual table has one row for each machine, and an `UPDATE` when something changes. It's simple, and it destroys the old value each time. Nobody misses it until the day of the incident.

The next idea is to keep a copy of every row, every night. It's correct, and it's easy to ask. So what does it cost? Here's a year with 5,000 machines, where each machine changes about every 60 days:

```text
$ psql -X -q -d cinderstock -f bench/copies.sql
          way          |  rows   |  size
-----------------------+---------+---------
 a copy every night    | 1825000 | 170 MB
 a row for each change |   35332 | 5480 kB
(2 rows)

 days_that_differ
------------------
                0
(1 row)
```

The second way keeps one row for each **change**, with the days on which it was true. It's more than thirty times smaller, and the last query checks that it gives the same answers for 500 machines on every day of the year.

## Step 1: a row that knows its days

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;       -- lets an exclusion constraint compare plain values with =

-- What an agent said, and on which nights it was true. An open end means: still true.
CREATE TABLE stock.state (
    machine_id integer   NOT NULL REFERENCES stock.machine,
    during     daterange NOT NULL CHECK (NOT isempty(during)),
    hostname   text, os text, os_version text,
    EXCLUDE USING gist (machine_id WITH =, during WITH &&)
);

-- The same for what the purchases said.
CREATE TABLE stock.paper (
    machine_id integer   NOT NULL REFERENCES stock.machine,
    during     daterange NOT NULL CHECK (NOT isempty(during)),
    asset_tag  text, model text, bought_on date, owner text,
    EXCLUDE USING gist (machine_id WITH =, during WITH &&)
);

-- Which network card had which address. The machine isn't in here: who owns a card, we may only learn later.
CREATE TABLE stock.address (
    ip     inet      NOT NULL,
    mac    macaddr   NOT NULL,
    during daterange NOT NULL CHECK (NOT isempty(during)),
    EXCLUDE USING gist (ip inet_ops WITH =, during WITH &&)
);
```

`daterange` is one value with a start and an end. `[2026-12-01,2026-12-03)` includes the first and not the third. The round bracket is a gift: the next row can start on the third, with no gap and no overlap. A range without an end, `[2026-12-03,)`, is still true.

The interesting part is `EXCLUDE`. Read it like this: there may never be two rows where the machine is **the same** (`=`) and the days **overlap** (`&&`). A machine can't have two names on one day.

```sql
INSERT INTO stock.state (machine_id, during, hostname)
VALUES (1, '[2026-12-02,2026-12-05)', 'somebody-else');
```

```text
ERROR:  conflicting key value violates exclusion constraint "state_machine_id_during_excl"
DETAIL:  Key (machine_id, during)=(1, [2026-12-02,2026-12-05)) conflicts with existing key (machine_id, during)=(1, [2026-12-01,)).
```

`UNIQUE` compares values. An exclusion constraint can compare with other operators too, and that's what history needs. Whatever your code does, the database can't hold a contradiction.

## Step 2: write what's different

```sql
-- Agents. A machine that didn't report is off, or away. We learn nothing, so nothing changes.
CREATE TEMP TABLE tonight ON COMMIT DROP AS
SELECT DISTINCT ON (machine_id) machine_id, hostname, os, os_version
FROM stock.seen JOIN code.agents USING (batch_id, line) WHERE batch_id = agent_batch ORDER BY machine_id, line;

UPDATE stock.state s SET during = daterange(lower(during), night) FROM tonight t
WHERE t.machine_id = s.machine_id AND upper_inf(during)
  AND (s.hostname, s.os, s.os_version) IS DISTINCT FROM (t.hostname, t.os, t.os_version);
INSERT INTO stock.state (machine_id, during, hostname, os, os_version)
SELECT machine_id, daterange(night, NULL), hostname, os, os_version FROM tonight t
WHERE NOT EXISTS (SELECT FROM stock.state s WHERE s.machine_id = t.machine_id AND upper_inf(during));
```

Two statements do it. The first closes the open rows that aren't true any more. The second opens a new row wherever there's no open one, which covers both a change and a machine that's new. A night without changes writes nothing at all.

`IS DISTINCT FROM` compares the three columns at once and treats NULL as a value. With `<>`, a version that changes from NULL to `25H2` would never be noticed.

## Step 3: what does silence mean?

`ws-07` didn't report on the third night. What do we know now? It depends on who's silent:

| Source | Not in tonight's file | So we... |
|---|---|---|
| agents | it's switched off, or in a bag | leave the row open: it most likely has the same name tomorrow |
| purchases | the list is complete, so it's not ours any more | close the row |
| scan | nobody answered on this address | close the row: tomorrow it may be someone else's |

This table is the real design of this lesson. The SQL follows from it. If you treat the scan like the agents, then a laptop that went home on Friday still "has" its address on Sunday, when a stranger is using it. In an incident, that's the wrong door again.

And when the whole file is missing? Then we learn nothing, and `IF scan_batch IS NOT NULL` leaves everything as it is.

## Step 4: store what you saw, not what you concluded

Look at `stock.address` again: it has a MAC address and no machine. Why not?

On the first night, `10.20.0.78` was a stranger. Today we know it's `sensor-77`. Because the table only says "this card had this address", today's knowledge explains the old night too:

```text
$ ./stock who 10.20.0.78 2026-12-02
     ip     |        mac        | hostname  |      serial      | owner |    during
------------+-------------------+-----------+------------------+-------+---------------
 10.20.0.78 | dc:a6:32:5e:77:4d | sensor-77 | 10000000A1B2C3D4 |       | [2026-12-01,)
(1 row)
```
```sql
SELECT ip, mac, hostname, serial FROM report.who_had('10.20.0.78', '2026-12-01');
```

```text
     ip     |        mac        | hostname |      serial
------------+-------------------+----------+------------------
 10.20.0.78 | dc:a6:32:5e:77:4d |          | 10000000A1B2C3D4
(1 row)
```

On the first night it had no name yet, but the serial number is there. And for a dock you get the card, and no lie about a person:

```text
$ ./stock who 10.20.0.22 2026-12-01
     ip     |        mac        | hostname | serial | owner |    during
------------+-------------------+----------+--------+-------+---------------
 10.20.0.22 | 00:50:b6:99:00:0d |          |        |       | [2026-12-01,)
(1 row)
```

> [!TIP]
> Facts ("I saw this") never get wrong later. Conclusions ("so it's Kai") do. Keep facts in tables, and work out conclusions when somebody asks.

## Step 5: asking for a day

```sql
-- The whole register as it was on one day.
CREATE FUNCTION report.machines_on(day date)
RETURNS TABLE (id integer, serial text, tag text, hostname text, os text, ip inet, owner text)
LANGUAGE sql STABLE AS $$
    SELECT m.id, m.serial, p.asset_tag, s.hostname, s.os || ' ' || s.os_version, a.ip, p.owner
    FROM stock.machine m
    LEFT JOIN stock.paper p ON p.machine_id = m.id AND p.during @> machines_on.day
    LEFT JOIN stock.state s ON s.machine_id = m.id AND s.during @> machines_on.day
    LEFT JOIN LATERAL (SELECT min(x.ip) AS ip FROM stock.mac c JOIN stock.address x USING (mac)
                       WHERE c.machine_id = m.id AND x.during @> machines_on.day) a ON true
    WHERE m.since <= machines_on.day
    ORDER BY m.id
$$;
```

`during @> day` means "the range contains the day". The same function answers for today and for any other day, and `report.machines` is just the function with tonight's date. There's only one definition of what a machine is, so the two can't disagree.

`machines_on.day` is the parameter, written with the name of the function in front. That way it can't be confused with a column that's called `day`.

`report.changes` puts each row next to the one before it, with `lag`. It turns both rows into JSON and compares them key by key, so one query works for every column, and for the ones you add next year.

## Step 6: out of order, and all over again

What if Monday's file is loaded after Tuesday's? The open rows already say what's true since Tuesday, and Monday can't be squeezed in below. So `code.night` refuses:

```text
$ ./stock load data/2026-11-30
ERROR:  the history already goes to 2026-12-03, and 2026-11-30 is before that
HINT:  Load the nights in order.
CONTEXT:  PL/pgSQL function code.night(date) line 5 at RAISE
```

But then how do you ever repair a mistake in the past? This is where the inbox pays off. Everything in `stock` was worked out from it, so it can be thrown away and worked out again:

```sql
-- The inbox is what we were told. Everything in stock is worked out from it, so it can be worked out again.
CREATE PROCEDURE code.rebuild() LANGUAGE plpgsql AS $$
DECLARE night date;
BEGIN
    TRUNCATE stock.machine, stock.mac, stock.seen, stock.state, stock.paper, stock.address RESTART IDENTITY;
    FOR night IN SELECT DISTINCT day FROM inbox.batch ORDER BY day LOOP
        CALL code.match(night);
        CALL code.record(night);
    END LOOP;
END $$;
```

You need this the first time today. Your database from F1.2 has two nights in the inbox, and the new tables are empty. After `./stock deploy`, one command gives those nights a history:

```text
$ ./stock rebuild
```

Later you'll need it after every change of a rule. The new rule then counts from the first night on.

> [!PITFALL]
> The numbers in `machine.id` can be different after a rebuild. They're only for joining tables with each other. Don't put them into a report that somebody keeps, or into another system. For that there's the serial number.

## Step 7: tests

```sql
CALL test.agents('2026-12-01', 'AAA1 one a4:00:00:00:00:01', 'BBB2 two a4:00:00:00:00:02');
CALL test.scan('2026-12-01', '10.20.0.1 a4:00:00:00:00:01', '10.20.0.2 a4:00:00:00:00:02');
CALL code.night('2026-12-01');
CALL test.agents('2026-12-02', 'BBB2 two a4:00:00:00:00:02');                 -- AAA1 is switched off
CALL test.scan('2026-12-02', '10.20.0.1 a4:00:00:00:00:02');                  -- and BBB2 gets its address
CALL code.night('2026-12-02');
CALL test.agents('2026-12-03', 'AAA1 uno a4:00:00:00:00:01', 'BBB2 two a4:00:00:00:00:02');
CALL test.scan('2026-12-03', '10.20.0.1 a4:00:00:00:00:02', '10.20.0.3 a4:00:00:00:00:01');
CALL code.night('2026-12-03');

SELECT test.same('a night without news writes nothing', test.names('BBB2'), 'two [2026-12-01,)');
SELECT test.same('a change closes one row and opens the next', test.names('AAA1'),
    'one [2026-12-01,2026-12-03), uno [2026-12-03,)');
SELECT test.same('an address on the first night', (SELECT serial FROM report.who_had('10.20.0.1', '2026-12-01')), 'AAA1');
SELECT test.same('and on the second', (SELECT serial FROM report.who_had('10.20.0.1', '2026-12-02')), 'BBB2');
SELECT test.same('an address that nobody had', (SELECT count(*) FROM report.who_had('10.20.0.2', '2026-12-02'))::text, '0');
```

Three nights, two machines, and an address that moves: that's the whole story of the incident, in a few lines. `test.fails` checks that something goes wrong, **and** that it's the right error. Without the second part, a typing mistake in the test would count as a success.

The last test builds everything again and compares. It's worth more than all the others together, because it says that no step depends on something that isn't in the inbox.

```text
$ ./stock test
ok   tests/test_clean.sql
ok   tests/test_history.sql
ok   tests/test_inbox.sql
ok   tests/test_match.sql
```

## Practice

**1.** Which machines had a different name or system on 1 December than they have today? Use `report.machines_on` twice.

:::solution
```sql
SELECT n.id, o.hostname AS then, n.hostname AS now, o.os AS os_then, n.os AS os_now
FROM report.machines_on('2026-12-01') o JOIN report.machines n USING (id)
WHERE (o.hostname, o.os) IS DISTINCT FROM (n.hostname, n.os)
ORDER BY n.id;
```

```text
 id |    then     |    now    |     os_then     |     os_now
----+-------------+-----------+-----------------+-----------------
  5 |             | ws-12     |                 | Windows 11 25H2
  7 | ws-02       | ws-02     | Windows 11 24H2 | Windows 11 25H2
  9 | srv-build01 | srv-ci01  | Ubuntu 24.04    | Ubuntu 24.04
 13 |             | sensor-77 |                 | Debian 13
(4 rows)
```

The ones without anything under `then` had no agent on that day.
:::

**2.** An address goes from one laptop to another at two in the afternoon. The scan runs at night. What does `who` say about that day, and what should you tell the person who asks?

:::answer
It says what the scan saw that night, so for the morning it's wrong. The answer is as exact as the source: "at the time of the scan". For minutes you need a source that knows minutes, such as the log of the DHCP server. It fits the same design with `tstzrange` in place of `daterange`.
:::

**3.** Take `EXCLUDE` out of `stock.state` in your head. Which mistake in `code.record` would then go unnoticed?

:::answer
If the first statement forgets to close a row, or closes the wrong one, the second one adds nothing or adds a second open row. The machine would then have two names from that night on, and every report would show it twice. With the constraint, that night fails right away, and you see it the next morning.
:::

## The files

:::solution bench/copies.sql
```sql
-- 5,000 machines for a year: a copy of every machine every night, or a row for every change?
-- Each machine changes about once in 60 nights.
\set ON_ERROR_STOP on
DROP SCHEMA IF EXISTS bench CASCADE;
CREATE SCHEMA bench;
CREATE TABLE bench.copy (night date, machine_id integer, hostname text, os text, os_version text);
INSERT INTO bench.copy
SELECT date '2026-01-01' + n, m, 'ws-' || m, 'Windows 11', '10.0.26200.' || (n + m) / 60
FROM generate_series(0, 364) n, generate_series(1, 5000) m;
ALTER TABLE bench.copy ADD PRIMARY KEY (machine_id, night);

CREATE TABLE bench.version (machine_id integer, during daterange, hostname text, os text, os_version text,
                            EXCLUDE USING gist (machine_id WITH =, during WITH &&));
INSERT INTO bench.version
SELECT machine_id, daterange(min(night), nullif(max(night) + 1, '2027-01-01')), hostname, os, os_version
FROM bench.copy GROUP BY machine_id, hostname, os, os_version;
VACUUM ANALYZE bench.copy; VACUUM ANALYZE bench.version;

SELECT 'a copy every night' AS way, count(*) AS rows, pg_size_pretty(pg_total_relation_size('bench.copy')) AS size FROM bench.copy
UNION ALL
SELECT 'a row for each change', count(*), pg_size_pretty(pg_total_relation_size('bench.version')) FROM bench.version;

-- The same answer from both?
SELECT count(*) AS days_that_differ FROM bench.copy c
LEFT JOIN bench.version v ON v.machine_id = c.machine_id AND v.during @> c.night
WHERE v.os_version IS DISTINCT FROM c.os_version AND c.machine_id <= 500;
DROP SCHEMA bench CASCADE;
```
:::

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
    SELECT EXISTS (SELECT FROM stock.state WHERE machine_id = machine)
$$;

-- Two rows turned out to be the same machine. A table that's forgotten here makes the DELETE fail.
CREATE PROCEDURE code.merge(old integer, new integer) LANGUAGE plpgsql AS $$
BEGIN
    UPDATE stock.mac  SET machine_id = new WHERE machine_id = old;
    UPDATE stock.seen SET machine_id = new WHERE machine_id = old;
    UPDATE stock.state SET machine_id = new WHERE machine_id = old;
    UPDATE stock.paper SET machine_id = new WHERE machine_id = old;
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

:::solution code/35_record.sql
```sql
-- Write down what's different tonight. A night without changes writes nothing.
CREATE PROCEDURE code.record(night date) LANGUAGE plpgsql AS $$
DECLARE
    paper_batch integer := code.batch('purchases', night);
    agent_batch integer := code.batch('agents', night);
    scan_batch  integer := code.batch('scan', night);
BEGIN
    -- Agents. A machine that didn't report is off, or away. We learn nothing, so nothing changes.
    CREATE TEMP TABLE tonight ON COMMIT DROP AS
    SELECT DISTINCT ON (machine_id) machine_id, hostname, os, os_version
    FROM stock.seen JOIN code.agents USING (batch_id, line) WHERE batch_id = agent_batch ORDER BY machine_id, line;

    UPDATE stock.state s SET during = daterange(lower(during), night) FROM tonight t
    WHERE t.machine_id = s.machine_id AND upper_inf(during)
      AND (s.hostname, s.os, s.os_version) IS DISTINCT FROM (t.hostname, t.os, t.os_version);
    INSERT INTO stock.state (machine_id, during, hostname, os, os_version)
    SELECT machine_id, daterange(night, NULL), hostname, os, os_version FROM tonight t
    WHERE NOT EXISTS (SELECT FROM stock.state s WHERE s.machine_id = t.machine_id AND upper_inf(during));
    DROP TABLE tonight;

    -- Purchases. This list is complete, so a machine that's gone from it isn't ours any more.
    IF paper_batch IS NOT NULL THEN
        CREATE TEMP TABLE tonight ON COMMIT DROP AS
        SELECT DISTINCT ON (machine_id) machine_id, asset_tag, model, bought_on, owner
        FROM stock.seen JOIN code.purchases USING (batch_id, line) WHERE batch_id = paper_batch ORDER BY machine_id, line;

        UPDATE stock.paper p SET during = daterange(lower(during), night)
        WHERE upper_inf(during) AND NOT EXISTS (SELECT FROM tonight t WHERE t.machine_id = p.machine_id
            AND (p.asset_tag, p.model, p.bought_on, p.owner) IS NOT DISTINCT FROM (t.asset_tag, t.model, t.bought_on, t.owner));
        INSERT INTO stock.paper (machine_id, during, asset_tag, model, bought_on, owner)
        SELECT machine_id, daterange(night, NULL), asset_tag, model, bought_on, owner FROM tonight t
        WHERE NOT EXISTS (SELECT FROM stock.paper p WHERE p.machine_id = t.machine_id AND upper_inf(during));
        DROP TABLE tonight;
    END IF;

    -- Addresses. One that nobody answered on is free, and tomorrow somebody else may have it.
    IF scan_batch IS NOT NULL THEN
        CREATE TEMP TABLE tonight ON COMMIT DROP AS
        SELECT DISTINCT ON (ip) ip, mac FROM code.scan
        WHERE batch_id = scan_batch AND ip IS NOT NULL AND mac IS NOT NULL ORDER BY ip, line;

        UPDATE stock.address a SET during = daterange(lower(during), night)
        WHERE upper_inf(during) AND NOT EXISTS (SELECT FROM tonight t WHERE t.ip = a.ip AND t.mac = a.mac);
        INSERT INTO stock.address (ip, mac, during)
        SELECT ip, mac, daterange(night, NULL) FROM tonight t
        WHERE NOT EXISTS (SELECT FROM stock.address a WHERE a.ip = t.ip AND upper_inf(during));
        DROP TABLE tonight;
    END IF;
END $$;

-- Everything that happens with the files of one night.
CREATE PROCEDURE code.night(night date) LANGUAGE plpgsql AS $$
DECLARE newest date := (SELECT max(day) FROM inbox.batch);
BEGIN
    IF night < newest THEN
        RAISE EXCEPTION 'the history already goes to %, and % is before that', newest, night
            USING HINT = 'Load the nights in order.';
    END IF;
    CALL code.match(night);
    CALL code.record(night);
END $$;

-- The inbox is what we were told. Everything in stock is worked out from it, so it can be worked out again.
CREATE PROCEDURE code.rebuild() LANGUAGE plpgsql AS $$
DECLARE night date;
BEGIN
    TRUNCATE stock.machine, stock.mac, stock.seen, stock.state, stock.paper, stock.address RESTART IDENTITY;
    FOR night IN SELECT DISTINCT day FROM inbox.batch ORDER BY day LOOP
        CALL code.match(night);
        CALL code.record(night);
    END LOOP;
END $$;
```
:::

:::solution code/40_machines.sql
```sql
CREATE FUNCTION code.tonight() RETURNS date LANGUAGE sql STABLE AS $$ SELECT max(day) FROM inbox.batch $$;

-- The whole register as it was on one day.
CREATE FUNCTION report.machines_on(day date)
RETURNS TABLE (id integer, serial text, tag text, hostname text, os text, ip inet, owner text)
LANGUAGE sql STABLE AS $$
    SELECT m.id, m.serial, p.asset_tag, s.hostname, s.os || ' ' || s.os_version, a.ip, p.owner
    FROM stock.machine m
    LEFT JOIN stock.paper p ON p.machine_id = m.id AND p.during @> machines_on.day
    LEFT JOIN stock.state s ON s.machine_id = m.id AND s.during @> machines_on.day
    LEFT JOIN LATERAL (SELECT min(x.ip) AS ip FROM stock.mac c JOIN stock.address x USING (mac)
                       WHERE c.machine_id = m.id AND x.during @> machines_on.day) a ON true
    WHERE m.since <= machines_on.day
    ORDER BY m.id
$$;

CREATE VIEW report.machines AS SELECT * FROM report.machines_on(code.tonight());

-- Who had this address that day? Of a shared or made-up card, all we can say is its number.
CREATE FUNCTION report.who_had(ip inet, day date)
RETURNS TABLE (ip inet, mac macaddr, hostname text, serial text, owner text, during daterange)
LANGUAGE sql STABLE AS $$
    SELECT a.ip, a.mac, s.hostname, m.serial, p.owner, a.during
    FROM stock.address a
    LEFT JOIN stock.mac c USING (mac)
    LEFT JOIN stock.machine m ON m.id = c.machine_id
    LEFT JOIN stock.state s ON s.machine_id = m.id AND s.during @> who_had.day
    LEFT JOIN stock.paper p ON p.machine_id = m.id AND p.during @> who_had.day
    WHERE a.ip = who_had.ip AND a.during @> who_had.day
$$;

-- Every value that has changed: each row next to the one before it.
CREATE VIEW report.changes AS
WITH version AS (
    SELECT machine_id, during, to_jsonb(s) - 'machine_id' - 'during' AS now FROM stock.state s
    UNION ALL
    SELECT machine_id, during, to_jsonb(p) - 'machine_id' - 'during' FROM stock.paper p
), pair AS (
    SELECT *, lag(now) OVER (PARTITION BY machine_id, now ? 'os' ORDER BY during) AS before FROM version
)
SELECT lower(during) AS night, coalesce(m.hostname, m.tag, m.serial) AS machine, key AS field,
       before ->> key AS before, now ->> key AS after
FROM pair JOIN report.machines m ON m.id = machine_id, jsonb_object_keys(now) AS key
WHERE before IS NOT NULL AND before -> key IS DISTINCT FROM now -> key
ORDER BY night, machine, field;

-- What a person has to look at, because no rule can know the answer.
CREATE VIEW report.questions AS
SELECT 'bought, but never seen' AS question, tag || ' (' || owner || ')' AS about
FROM report.machines m WHERE tag IS NOT NULL
  AND NOT EXISTS (SELECT FROM stock.state s WHERE s.machine_id = m.id)
  AND NOT EXISTS (SELECT FROM stock.mac c WHERE c.machine_id = m.id)
UNION ALL
SELECT 'on the network, but not in the purchases', concat_ws(', ', hostname, host(ip),
    (SELECT min(mac::text) FROM stock.mac WHERE machine_id = m.id))
FROM report.machines m WHERE tag IS NULL AND ip IS NOT NULL
UNION ALL
SELECT 'one serial number, several asset tags', string_agg(p.asset_tag, ', ' ORDER BY p.asset_tag)
FROM code.purchases p WHERE p.serial IS NOT NULL AND p.batch_id = code.batch('purchases', code.tonight())
GROUP BY p.serial HAVING count(DISTINCT p.asset_tag) > 1
UNION ALL
SELECT 'a network card that several machines use', mac::text FROM stock.mac WHERE shared
ORDER BY 1, 2;
```
:::

:::solution data/2026-12-03/agents.csv
```text
serial,hostname,os,os_version,macs
PF3K9Q1A,WS-01.example.net,Windows 11,25H2,A4-BB-6D-10-00-01;00-50-B6-99-00-0D
PF3K9Q2B,WS-02.example.net,Windows 11,25H2,A4-BB-6D-10-00-02;00-50-B6-99-00-0D
PF4M2C7D,ws-03,Windows 11,25H2,A4-BB-6D-10-00-03
7XK2M13,front-desk,Windows 11,25H2,a4bb.6d10.0005
9JT4M83,srv-db01,Ubuntu,26.04,a4:bb:6d:20:00:08
Default string,srv-ci01,Ubuntu,24.04,a4:bb:6d:20:00:09
To Be Filled By O.E.M.,srv-lab01,Ubuntu,26.04,a4:bb:6d:20:00:0a
LR0B7T2X,ws-12,Windows 11,25H2,A4-BB-6D-10-00-12
10000000a1b2c3d4,sensor-77,Debian,13,dc:a6:32:5e:77:4d
```
:::

:::solution data/2026-12-03/purchases.csv
```text
asset_tag,serial,model,bought_on,owner
A-1001,PF3K9Q1A,Laptop 14,2024-03-11,Farah Aziz
A-1002,pf3k9q2b,Laptop 14,2024-03-11,Noor Haddad
A-1003, PF4M2C7D,Laptop 13 Slim,2025-02-03,Mira Osei
A-1004,n/a,Desktop Mini,2023-09-18,Reception
A-1005,7XK2M13,Desktop Mini,2023-09-18,Reception
A-1006,7XK2M14,Desktop Mini,2023-03-04,Warehouse
A-1007,5CD4211HJK,Laptop 14,2022-06-30,Hana Novak
A-1008,9JT4M83,Rack Server 1U,2025-06-02,IT
A-1009,Default string,Custom build,2024-11-20,IT
A-1010,Default string,Custom build,2024-11-20,IT
A-1012,LR0B7T2X,Laptop 14,2026-08-24,Tom Avery
```
:::

:::solution data/2026-12-03/scan.csv
```text
ip,mac,name
10.20.0.21,a4:bb:6d:10:00:01,ws-01
10.20.0.22,00:50:b6:99:00:0d,ws-02
10.20.0.23,a4:bb:6d:10:00:12,ws-12
10.20.0.25,a4:bb:6d:10:00:05,front-desk
10.20.0.31,a4:bb:6d:10:00:03,ws-03
10.20.0.8,a4:bb:6d:20:00:08,srv-db01
10.20.0.9,a4:bb:6d:20:00:09,srv-ci01
10.20.0.10,a4:bb:6d:20:00:0a,srv-lab01
10.20.0.40,a4:bb:6d:30:00:40,printer-1
10.20.0.78,dc:a6:32:5e:77:4d,sensor-77
10.20.0.61,5e:21:0c:9f:44:18,
```
:::

:::solution stock
```bash
#!/usr/bin/env bash
# ./stock deploy | load data/2026-12-01 | show machines | who 10.20.0.23 2026-12-01 | rebuild | test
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
    script+=$'\n'"CALL code.night('$day');"$'\n'$'COMMIT;'
    sql <<< "$script"
    echo "loaded $day"
}

show() {
    [[ $1 =~ ^[a-z_]+$ ]] || fail "that's not a report"
    sql -c "TABLE report.$1"
}

who() { sql -v ip="$1" -v day="$2" <<< "SELECT * FROM report.who_had(:'ip', :'day')"; }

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
    who)    who "${2:?which address?}" "${3:?on which day?}" ;;
    rebuild) sql -c 'CALL code.rebuild()' ;;
    test)   run_tests ;;
    *)      fail "use deploy, load DIR, show REPORT, who IP DAY, rebuild or test" ;;
esac
```
:::

:::solution tables/003_history.sql
```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;       -- lets an exclusion constraint compare plain values with =

-- What an agent said, and on which nights it was true. An open end means: still true.
CREATE TABLE stock.state (
    machine_id integer   NOT NULL REFERENCES stock.machine,
    during     daterange NOT NULL CHECK (NOT isempty(during)),
    hostname   text, os text, os_version text,
    EXCLUDE USING gist (machine_id WITH =, during WITH &&)
);

-- The same for what the purchases said.
CREATE TABLE stock.paper (
    machine_id integer   NOT NULL REFERENCES stock.machine,
    during     daterange NOT NULL CHECK (NOT isempty(during)),
    asset_tag  text, model text, bought_on date, owner text,
    EXCLUDE USING gist (machine_id WITH =, during WITH &&)
);

-- Which network card had which address. The machine isn't in here: who owns a card, we may only learn later.
CREATE TABLE stock.address (
    ip     inet      NOT NULL,
    mac    macaddr   NOT NULL,
    during daterange NOT NULL CHECK (NOT isempty(during)),
    EXCLUDE USING gist (ip inet_ops WITH =, during WITH &&)
);
```
:::

:::solution tests/test_history.sql
```sql
CREATE FUNCTION test.names(machine text) RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(hostname || ' ' || during, ', ' ORDER BY during)
    FROM stock.state JOIN stock.machine m ON m.id = machine_id WHERE serial = machine
$$;

CALL test.agents('2026-12-01', 'AAA1 one a4:00:00:00:00:01', 'BBB2 two a4:00:00:00:00:02');
CALL test.scan('2026-12-01', '10.20.0.1 a4:00:00:00:00:01', '10.20.0.2 a4:00:00:00:00:02');
CALL code.night('2026-12-01');
CALL test.agents('2026-12-02', 'BBB2 two a4:00:00:00:00:02');                 -- AAA1 is switched off
CALL test.scan('2026-12-02', '10.20.0.1 a4:00:00:00:00:02');                  -- and BBB2 gets its address
CALL code.night('2026-12-02');
CALL test.agents('2026-12-03', 'AAA1 uno a4:00:00:00:00:01', 'BBB2 two a4:00:00:00:00:02');
CALL test.scan('2026-12-03', '10.20.0.1 a4:00:00:00:00:02', '10.20.0.3 a4:00:00:00:00:01');
CALL code.night('2026-12-03');

SELECT test.same('a night without news writes nothing', test.names('BBB2'), 'two [2026-12-01,)');
SELECT test.same('a change closes one row and opens the next', test.names('AAA1'),
    'one [2026-12-01,2026-12-03), uno [2026-12-03,)');
SELECT test.same('an address on the first night', (SELECT serial FROM report.who_had('10.20.0.1', '2026-12-01')), 'AAA1');
SELECT test.same('and on the second', (SELECT serial FROM report.who_had('10.20.0.1', '2026-12-02')), 'BBB2');
SELECT test.same('an address that nobody had', (SELECT count(*) FROM report.who_had('10.20.0.2', '2026-12-02'))::text, '0');
SELECT test.same('a report as it was', (SELECT string_agg(hostname, ' ' ORDER BY hostname) FROM report.machines_on('2026-12-02')), 'one two');

SELECT test.fails('two names on one day', $$INSERT INTO stock.state (machine_id, during, hostname)
    SELECT id, daterange('2026-12-02', '2026-12-05'), 'other' FROM stock.machine WHERE serial = 'BBB2'$$, 'exclusion constraint');
SELECT test.fails('a night that comes too late',
    $$INSERT INTO inbox.batch (source, day) VALUES ('scan', '2026-11-30'); CALL code.night('2026-11-30')$$, 'already goes to 2026-12-03');

-- Worked out again from the inbox, it's the same history.
CREATE FUNCTION test.everything() RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(x, '; ' ORDER BY x) FROM (
        SELECT concat_ws(' ', serial, since) AS x FROM stock.machine
        UNION ALL SELECT concat_ws(' ', serial, to_jsonb(s) - 'machine_id') FROM stock.state s JOIN stock.machine m ON m.id = machine_id
        UNION ALL SELECT a::text FROM stock.address a) AS y
$$;
CREATE TEMP TABLE before AS SELECT test.everything() AS it;
CALL code.rebuild();
SELECT test.same('the same again', test.everything(), (SELECT it FROM before));
```
:::

:::solution tests/test_match.sql
```sql
-- A small world of its own: two laptops that share a dock, a server without a serial number, a stranger.
CALL test.agents('2026-12-01', 'AAA1 one a4:00:00:00:00:01;00:50:00:00:00:99', 'BBB2 two a4:00:00:00:00:02;00:50:00:00:00:99',
                               'n/a three a4:00:00:00:00:03');
CALL test.scan('2026-12-01', '10.20.0.1 a4:00:00:00:00:01', '10.20.0.99 00:50:00:00:00:99', '10.20.0.3 a4:00:00:00:00:03',
                             '10.20.0.4 a4:00:00:00:00:04', '10.20.0.5 02:00:00:00:00:05');
CALL code.night('2026-12-01');

SELECT test.same('two laptops, a server and a stranger', (SELECT count(*) FROM stock.machine)::text, '4');
SELECT test.same('the dock is nobody', (SELECT shared::text FROM stock.mac WHERE mac = '00:50:00:00:00:99'), 'true');
SELECT test.same('a made-up address makes no machine', (SELECT count(*) FROM stock.mac WHERE code.made_up(mac))::text, '0');
SELECT test.same('the same card, the same machine',
    (SELECT count(DISTINCT machine_id) FROM stock.seen WHERE line = 4)::text, '1');

-- The next night the stranger has an agent and tells us its serial number.
CALL test.agents('2026-12-02', 'CCC3 four a4:00:00:00:00:04');
CALL test.scan('2026-12-02', '10.20.0.4 a4:00:00:00:00:04');
CALL code.night('2026-12-02');
SELECT test.same('it is still four machines', (SELECT count(*) FROM stock.machine)::text, '4');
SELECT test.same('and the stranger kept its past',
    (SELECT m.since || ' ' || count(*) FROM stock.machine m JOIN stock.seen ON machine_id = m.id WHERE serial = 'CCC3' GROUP BY m.id),
    '2026-12-01 3');

-- A network card moves from one machine with an agent to another: they stay two machines.
CALL test.agents('2026-12-03', 'CCC3 four a4:00:00:00:00:04;a4:00:00:00:00:03');
CALL code.night('2026-12-03');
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
        TRUNCATE inbox.batch, stock.machine, stock.address CASCADE;
        agents := ARRAY(SELECT l FROM unnest(agents) l ORDER BY random());
        scan := ARRAY(SELECT l FROM unnest(scan) l ORDER BY random());
        CALL test.agents('2026-12-01', VARIADIC agents);
        CALL test.scan('2026-12-01', VARIADIC scan);
        CALL code.night('2026-12-01');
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

CREATE FUNCTION test.fails(what text, command text, pattern text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    EXECUTE command;
    RAISE EXCEPTION '%: nothing went wrong, and it should have', what;
EXCEPTION WHEN OTHERS THEN
    IF SQLERRM !~ pattern THEN RAISE EXCEPTION '%: got the error "%"', what, SQLERRM; END IF;
END $$;
```
:::

## Self-check

> [!CHECK]
> - What does the round bracket at the end of `[2026-12-01,2026-12-03)` do for you?
> - Why is a silent agent something else than a silent address?
> - Why is there no machine in `stock.address`?
> - What has to be true so that you can rebuild a table?

## Checkpoint

You can say what was true on any day. Next, [F1.4: Who's vulnerable, and since when](/tracks/databases-full-scale/f1-4-vulnerable) uses that to find the holes in this network.
