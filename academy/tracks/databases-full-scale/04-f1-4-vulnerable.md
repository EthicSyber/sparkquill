---
title: "F1.4: Who's vulnerable, and since when"
group: "Level 1: Solid (cinderstock)"
summary: Compare version numbers correctly, match installed programs against advisories, handle exceptions that run out, and measure how long a hole was open.
decks: [sql, security-plus]
tags: [sql, postgresql, blue-team]
---
## What you'll build

An advisory comes out: every `tinderssl` before 3.10.0 has a critical hole. Which of your machines have it, and by when must it be repaired?

```text
$ ./stock show findings
  advisory  | severity |  machine  |  package   |  version   | fixed_in |    due     |   status
------------+----------+-----------+------------+------------+----------+------------+------------
 ADV-26-031 | critical | srv-db01  | tinderssl  | 3.9.4      | 3.10.0   | 2026-12-01 | overdue
 ADV-26-031 | critical | srv-lab01 | tinderssl  | 3.10.0-rc2 | 3.10.0   | 2026-12-01 | can't tell
 ADV-26-031 | critical | sensor-77 | tinderssl  | 3.8.12     | 3.10.0   | 2026-12-31 | accepted
 ADV-26-034 | high     | srv-ci01  | kilnweb    | 2.4.5      | 2.4.7    | 2026-12-31 | open
 ADV-26-036 | medium   | ws-01     | lampreader | 24.1       | 24.2     | 2027-03-04 | open
 ADV-26-036 | medium   | ws-02     | lampreader | 24.1       | 24.2     | 2027-03-04 | open
(6 rows)
```

And the question that comes after an attack: how long was it open?

```text
$ ./stock show exposure
  advisory  | severity |  machine  |           days            | total |    now
------------+----------+-----------+---------------------------+-------+------------
 ADV-26-031 | critical | sensor-77 | {[2026-12-04,2026-12-07)} |     3 | still open
 ADV-26-031 | critical | srv-db01  | {[2026-12-04,2026-12-07)} |     3 | still open
 ADV-26-034 | high     | srv-ci01  | {[2026-12-04,2026-12-07)} |     3 | still open
 ADV-26-034 | high     | srv-db01  | {[2026-12-04,2026-12-06)} |     2 | fixed
 ADV-26-036 | medium   | ws-01     | {[2026-12-04,2026-12-07)} |     3 | still open
 ADV-26-036 | medium   | ws-02     | {[2026-12-04,2026-12-07)} |     3 | still open
 ADV-26-036 | medium   | ws-12     | {[2026-12-04,2026-12-06)} |     2 | fixed
(7 rows)
```

The programs and the advisories in this lesson are invented. The way they're compared is the same for real ones.

## What you'll learn

- Comparing version numbers, and why text gets it wrong in both directions
- Three answers: yes, no, and **can't tell**
- Exceptions with a reason and a last day
- `range_agg`: joining stretches of time
- Changing a table that's already in use

## Break it: versions are not text

The version is text in the file, and text can be compared with `<`. Here are four versions, each next to the one with the fix:

```sql
SELECT version, fixed, version < fixed AS text_says_vulnerable
FROM (VALUES ('3.9.4', '3.10.0'), ('24.10', '24.2'), ('3.8.12', '3.10.0'), ('2.4.5', '2.4.7')) AS v (version, fixed);
```

```text
 version | fixed  | text_says_vulnerable
---------+--------+----------------------
 3.9.4   | 3.10.0 | f
 24.10   | 24.2   | t
 3.8.12  | 3.10.0 | f
 2.4.5   | 2.4.7  | t
(4 rows)
```

The first and the third line should be `t`: 3.9.4 and 3.8.12 are both older than 3.10.0. But text is compared letter by letter, and `9` comes after `1`. **Two critical holes aren't reported.**

The second line should be `f`: 24.10 came long after 24.2. That's a false alarm. Only the last line is right, and that's what makes this bug so dangerous: as long as all numbers have one digit, it works.

So split the version into numbers. PostgreSQL compares arrays number by number:

```sql
SELECT string_to_array('3.9.4', '.')::int[] < string_to_array('3.10.0', '.')::int[] AS older,
       string_to_array('3.10', '.')::int[] < string_to_array('3.10.0', '.')::int[] AS older_too;
```

```text
 older | older_too
-------+-----------
 t     | t
(1 row)
```

Better, but look at the second one. `3.10` and `3.10.0` are the same version, and the shorter array counts as less. A server that's up to date would be on the list. So zeros at the end have to go first:

```sql
-- '3.10.0' becomes {3,10}, and those compare like numbers. Anything with letters in it gives NULL.
CREATE FUNCTION code.version(t text) RETURNS bigint[] LANGUAGE plpgsql IMMUTABLE AS $$
BEGIN
    IF btrim(t) ~ '^\d{1,18}(\.\d{1,18})*$' THEN
        RETURN string_to_array(regexp_replace(btrim(t), '(\.0+)+$', ''), '.')::bigint[];
    END IF;
    RETURN NULL;
END $$;
```

## Step 1: can't tell is an answer

`3.10.0-rc2` was built before 3.10.0. Is the fix in it? Maybe. You can write rules for `rc`, `beta`, `p1` and `-1ubuntu2.4`, and each maker has other ones. Linux distributions even repair a hole **without** changing the first part of the version.

`code.version` gives NULL for anything with letters. Then the comparison gives NULL too, and this is where most programs go wrong: `WHERE version < fixed` leaves out every row that isn't true, and NULL isn't true. The machine disappears from the report, and it looks healthy.

```sql
-- What's wrong tonight, the worst first.
CREATE VIEW report.findings AS
SELECT v.advisory, v.severity, coalesce(m.hostname, m.serial) AS machine, i.package, i.version, v.fixed_in,
       CASE WHEN x.until >= code.tonight() THEN x.until ELSE v.published + d.days END AS due,
       CASE WHEN code.older(i.version, v.fixed) IS NULL THEN 'can''t tell'
            WHEN x.until >= code.tonight() THEN 'accepted'
            WHEN v.published + d.days < code.tonight() THEN 'overdue'
            ELSE 'open' END AS status
FROM stock.installed i
JOIN code.advisory v USING (package)
JOIN report.machines m ON m.id = i.machine_id
LEFT JOIN code.deadline d USING (severity)
LEFT JOIN code.accepted x ON x.advisory = v.advisory AND x.machine_id = i.machine_id
WHERE upper_inf(i.during) AND code.older(i.version, v.fixed) IS NOT false
ORDER BY d.rank NULLS FIRST, due, v.advisory, machine;
```

The important part is in the second to last line: `IS NOT false`. It keeps "yes" and "don't know". The `CASE` then says which of the two it is. `srv-lab01` is on the list with `can't tell`, and somebody looks at it for a minute.

> [!NOTE]
> A security report has two ways to be wrong. A false alarm costs somebody ten minutes. A hole that's missing can cost you the company. When the program doesn't know, it has to say so.

## Step 2: change tables that are in use

There are three new files: `software.csv`, `advisories.csv` and `exceptions.csv`. The database from the last lesson has data in it, and `inbox.batch` allows only three sources. So the new file in `tables/` changes it:

```sql
-- Three more files may arrive in the inbox.
ALTER TABLE inbox.batch DROP CONSTRAINT batch_source_check;
ALTER TABLE inbox.batch ADD CONSTRAINT batch_source_check
    CHECK (source IN ('purchases', 'agents', 'scan', 'software', 'advisories', 'exceptions'));
```

Never change `001_inbox.sql` for this. It has already run on your database and won't run again. On a new database, all four run one after the other, and the result is the same.

What was installed gets a history like everything else, with the program and its version in the rule. A machine may well have two versions of the same program at once.

## Step 3: a weak name is enough for one night

The software list has a bad habit: it knows machines only by host name. In F1.2 we said that a name never says who somebody is. Is this data useless, then?

No. Both files come from the same system, on the same night. Within one night, `ws-01` is one machine. So we look the name up in **tonight's** list of agents, and nowhere else:

```sql
-- 6. The software list only has names. Within one night that's enough, if no two agents have the same one.
INSERT INTO stock.seen (batch_id, line, machine_id)
SELECT w.batch_id, w.line, a.id
FROM code.software w
JOIN (SELECT hostname, min(machine_id) AS id FROM stock.seen JOIN code.agents USING (batch_id, line)
      WHERE batch_id = agent_batch GROUP BY hostname HAVING count(DISTINCT machine_id) = 1) a USING (hostname)
WHERE w.batch_id = code.batch('software', night);
```

`HAVING count(DISTINCT machine_id) = 1` handles the exception. If two agents have the same name tonight, we don't pick one. The lines have no machine then, and they show up in `./stock show problems`.

Next month `ws-01` may be someone else's laptop. That's fine: the link in `stock.seen` was made with the right night's names.

## Step 4: what's gone, and what's silent

```sql
-- Programs. What's gone from a machine's list was removed. A machine without a list says nothing.
CREATE TEMP TABLE tonight ON COMMIT DROP AS
SELECT DISTINCT machine_id, package, version FROM stock.seen JOIN code.software USING (batch_id, line)
WHERE batch_id = code.batch('software', night) AND package IS NOT NULL AND version IS NOT NULL;

UPDATE stock.installed i SET during = daterange(lower(during), night)
WHERE upper_inf(during) AND machine_id IN (SELECT machine_id FROM tonight)
  AND NOT EXISTS (SELECT FROM tonight t
                  WHERE (t.machine_id, t.package, t.version) = (i.machine_id, i.package, i.version));
```

A program that isn't in the list any more was removed or updated. But that's only true for machines that sent a list tonight. That's the job of `machine_id IN (SELECT machine_id FROM tonight)`.

Leave it out, and every laptop that's switched off is "repaired" that night. On 5 December, `ws-02` was off. It's still on the list, as it should be.

## Step 5: how long do we have?

```sql
-- How many days we give ourselves, from the day an advisory is published.
CREATE VIEW code.deadline AS
SELECT * FROM (VALUES ('critical', 1, 7), ('high', 2, 30), ('medium', 3, 90), ('low', 4, 180)) AS d (severity, rank, days);
```

These numbers are a decision by people, not a technical fact. They're in one place, where you can find them and change them in a commit that says who wanted it.

The time runs from the day the advisory was **published**, and not from the day we noticed. The attackers read it on the first day too.

`code.tonight()` is the night of the newest files, not `CURRENT_DATE`. With today's date, the tests would fail next week, and a report about last Tuesday would be full of things that weren't overdue on Tuesday.

## Step 6: exceptions that run out

Some holes can't be closed now. The sensor gets no update before January. If it's red in the report every day, people learn to skip red lines. So you can accept a finding, with a reason and a last day:

```text
advisory,machine,until,reason
ADV-26-031,10000000A1B2C3D4,2026-12-31,The maker of the sensor has no update before January
ADV-26-034,a4:bb:6d:20:00:09,2026-12-05,Release week; no updates before Sunday
```

- **There's no "for ever".** On the day after `until`, the finding is back. Someone has to decide again.
- The machine is a serial number or a MAC address. With a host name, the exception would move to whoever gets the name next, and hide a real hole there.
- In the report, `due` is then the last day of the exception.
- It's a file, and it lives in version control. So you know who accepted what, and when.

The second exception was for `srv-ci01`, until 5 December. On the 6th, it's `open` again.

## Step 7: how long was it open?

`srv-db01` went from kilnweb 2.4.5 to 2.4.6, and then to 2.4.7. The history has a row for each:

```sql
SELECT version, during FROM stock.installed JOIN stock.machine m ON m.id = machine_id
WHERE serial = '9JT4M83' AND package = 'kilnweb' ORDER BY during;
```

```text
 version |         during
---------+-------------------------
 2.4.5   | [2026-12-04,2026-12-05)
 2.4.6   | [2026-12-05,2026-12-06)
 2.4.7   | [2026-12-06,)
(3 rows)
```

The hole was still in 2.4.6. For the person who asks, it was open **once**, for two days, and not twice for one. That's what `range_agg` does: it puts ranges together, and joins those that touch.

```sql
-- On which days was a machine open to a known hole? Two bad versions in a row are one stretch.
CREATE VIEW code.exposure AS
SELECT i.machine_id, v.advisory, v.severity, v.published,
       range_agg(i.during * daterange(v.published, code.tonight() + 1)) AS days
FROM stock.installed i JOIN code.advisory v USING (package)
WHERE code.older(i.version, v.fixed) AND i.during && daterange(v.published, code.tonight() + 1)
GROUP BY 1, 2, 3, 4;
```

`i.during * daterange(v.published, ...)` is the part that both ranges share: the days on which the program was there **and** the advisory was known. The result is a **multirange**, a list of stretches. If somebody goes back to the old version in spring, there are two of them, and the gap in between is visible.

> [!PITFALL]
> `srv-db01` shows 3 days for the critical hole. It was open much longer: our software lists only start on 4 December. The first night of a history always looks like the beginning of everything. When you give this number to someone, say since when you've been watching.

## Step 8: tests

```sql
SELECT test.same('10 comes after 9', code.older('3.9.4', code.version('3.10.0'))::text, 'true');
SELECT test.same('zeros at the end mean nothing', code.older('3.10', code.version('3.10.0'))::text, 'false');
SELECT test.same('24.10 comes after 24.2', code.older('24.10', code.version('24.2'))::text, 'false');
SELECT test.same('nobody knows', code.older('3.10.0-rc2', code.version('3.10.0'))::text, NULL);
```

The rest of the file plays three nights with two machines. It has the cases that you'd only notice after months: a machine without a list, the last day of an exception, and the day after it.

```text
$ ./stock test
ok   tests/test_clean.sql
ok   tests/test_findings.sql
ok   tests/test_history.sql
ok   tests/test_inbox.sql
ok   tests/test_match.sql
```

## Practice

**1.** The boss wants one line for each severity: how many findings are there, and how many are overdue?

:::solution
```sql
SELECT severity, count(*) AS findings, count(*) FILTER (WHERE status = 'overdue') AS overdue,
       count(*) FILTER (WHERE status = 'can''t tell') AS cant_tell
FROM report.findings GROUP BY severity ORDER BY min(due);
```

```text
 severity | findings | overdue | cant_tell
----------+----------+---------+-----------
 critical |        3 |       1 |         1
 high     |        1 |       0 |         0
 medium   |        2 |       0 |         0
(3 rows)
```

Keep `can't tell` as its own column. If you leave it out, the sum doesn't add up. If you count it as "fine", you're lying.
:::

**2.** An advisory arrives with `fixed_in` = `see text`. What do the reports say?

:::hint
What does `code.version('see text')` give, and what does `<` make of it?
:::

:::answer
`fixed` is NULL, so for every machine with this program, the finding says `can't tell`. The line is also in `./stock show problems`. That's a lot of noise from one bad line, and it's the right kind: the alternative is an advisory that nobody ever hears about.
:::

**3.** A maker uses versions such as `2026.04b`. You want to support them. Where do you add that, and what do you do first?

:::answer
First, write tests with real versions of this maker, in the order in which they came out. Then change `code.version`, or better: add a second function that's used only for this package, so that no other program is compared by the rules of this one. After a deploy, all reports use it, also for the past, because nothing about "vulnerable" is stored anywhere.
:::

## The files

:::solution code/10_clean.sql
```sql
-- From text to real types. Each function gives NULL for what it can't read, and never an error.

CREATE FUNCTION code.word(t text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE WHEN lower(btrim(t)) NOT IN ('', '-', 'n/a', 'na', 'none', 'unknown') THEN btrim(t) END
$$;

-- Some makers never fill in the serial number, and thousands of machines then share the same "one".
CREATE FUNCTION code.serial(t text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
    SELECT CASE WHEN upper(code.word(t)) NOT IN
        ('DEFAULT STRING', 'TO BE FILLED BY O.E.M.', 'SYSTEM SERIAL NUMBER', '0', '123456789')
        THEN upper(code.word(t)) END
$$;

CREATE FUNCTION code.hostname(t text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
    SELECT split_part(lower(code.word(t)), '.', 1)
$$;

-- These three are in PL/pgSQL, because there an IF really decides what runs (see Break it).

-- Only 2026-12-01. A date such as 04/03/2023 can mean two different days, so it's no date at all.
CREATE FUNCTION code.day(t text) RETURNS date LANGUAGE plpgsql STABLE AS $$
BEGIN
    IF btrim(t) ~ '^\d{4}-\d\d-\d\d$' AND pg_input_is_valid(t, 'date') THEN RETURN t::date; END IF;
    RETURN NULL;
END $$;

CREATE FUNCTION code.mac(t text) RETURNS macaddr LANGUAGE plpgsql STABLE AS $$
BEGIN
    IF pg_input_is_valid(t, 'macaddr') THEN RETURN t::macaddr; END IF;
    RETURN NULL;
END $$;

CREATE FUNCTION code.ip(t text) RETURNS inet LANGUAGE plpgsql STABLE AS $$
BEGIN
    IF pg_input_is_valid(t, 'inet') THEN RETURN t::inet; END IF;
    RETURN NULL;
END $$;

CREATE FUNCTION code.macs(t text) RETURNS macaddr[] LANGUAGE sql STABLE AS $$
    SELECT coalesce(array_agg(DISTINCT code.mac(m)) FILTER (WHERE code.mac(m) IS NOT NULL), '{}')
    FROM string_to_table(t, ';') AS m
$$;

-- '3.10.0' becomes {3,10}, and those compare like numbers. Anything with letters in it gives NULL.
CREATE FUNCTION code.version(t text) RETURNS bigint[] LANGUAGE plpgsql IMMUTABLE AS $$
BEGIN
    IF btrim(t) ~ '^\d{1,18}(\.\d{1,18})*$' THEN
        RETURN string_to_array(regexp_replace(btrim(t), '(\.0+)+$', ''), '.')::bigint[];
    END IF;
    RETURN NULL;
END $$;

CREATE VIEW code.purchases AS
SELECT batch_id, line, code.word(asset_tag) AS asset_tag, code.serial(serial) AS serial,
       code.word(model) AS model, code.day(bought_on) AS bought_on, code.word(owner) AS owner
FROM inbox.purchases;

CREATE VIEW code.agents AS
SELECT batch_id, line, code.serial(serial) AS serial, code.hostname(hostname) AS hostname,
       code.word(os) AS os, code.word(os_version) AS os_version, code.macs(macs) AS macs
FROM inbox.agents;

CREATE VIEW code.scan AS
SELECT batch_id, line, code.ip(ip) AS ip, code.mac(mac) AS mac, code.hostname(name) AS name
FROM inbox.scan;

CREATE VIEW code.software AS
SELECT batch_id, line, code.hostname(hostname) AS hostname, lower(code.word(package)) AS package,
       code.word(version) AS version
FROM inbox.software;

CREATE VIEW code.advisories AS
SELECT batch_id, line, code.word(advisory) AS advisory, lower(code.word(package)) AS package,
       code.word(fixed_in) AS fixed_in, code.version(fixed_in) AS fixed,
       CASE WHEN lower(severity) IN ('critical', 'high', 'medium', 'low') THEN lower(severity) END AS severity,
       code.day(published) AS published
FROM inbox.advisories;

-- The machine is a serial number or a MAC address. A name would do until somebody gives it to another machine.
CREATE VIEW code.exceptions AS
SELECT batch_id, line, code.word(advisory) AS advisory, code.serial(machine) AS serial, code.mac(machine) AS mac,
       code.day(until) AS until, code.word(reason) AS reason
FROM inbox.exceptions;
```
:::

:::solution code/20_problems.sql
```sql
-- Every value that was in a file and that we couldn't use.
CREATE VIEW code.unread AS
SELECT r.batch_id, r.line, p.field, p.value
FROM inbox.purchases r JOIN code.purchases c USING (batch_id, line)
CROSS JOIN LATERAL (VALUES
    ('serial',    r.serial,    c.serial IS NULL),
    ('bought_on', r.bought_on, c.bought_on IS NULL)) AS p (field, value, lost)
WHERE p.lost
UNION ALL
SELECT r.batch_id, r.line, p.field, p.value
FROM inbox.agents r JOIN code.agents c USING (batch_id, line)
CROSS JOIN LATERAL (VALUES
    ('serial', r.serial, c.serial IS NULL),
    ('macs',   r.macs,   cardinality(c.macs) < cardinality(string_to_array(r.macs, ';')) OR r.macs IS NULL)) AS p (field, value, lost)
WHERE p.lost
UNION ALL
SELECT r.batch_id, r.line, p.field, p.value
FROM inbox.scan r JOIN code.scan c USING (batch_id, line)
CROSS JOIN LATERAL (VALUES
    ('ip',  r.ip,  c.ip IS NULL),
    ('mac', r.mac, c.mac IS NULL)) AS p (field, value, lost)
WHERE p.lost
UNION ALL
SELECT r.batch_id, r.line, p.field, p.value
FROM inbox.software r JOIN code.software c USING (batch_id, line)
LEFT JOIN stock.seen s USING (batch_id, line)
CROSS JOIN LATERAL (VALUES
    ('hostname', r.hostname, s.machine_id IS NULL),
    ('package',  r.package,  c.package IS NULL),
    ('version',  r.version,  c.version IS NULL)) AS p (field, value, lost)
WHERE p.lost
UNION ALL
SELECT r.batch_id, r.line, p.field, p.value
FROM inbox.advisories r JOIN code.advisories c USING (batch_id, line)
CROSS JOIN LATERAL (VALUES
    ('package',   r.package,   c.package IS NULL),
    ('fixed_in',  r.fixed_in,  c.fixed IS NULL),
    ('severity',  r.severity,  c.severity IS NULL),
    ('published', r.published, c.published IS NULL)) AS p (field, value, lost)
WHERE p.lost
UNION ALL
SELECT r.batch_id, r.line, p.field, p.value
FROM inbox.exceptions r JOIN code.exceptions c USING (batch_id, line)
CROSS JOIN LATERAL (VALUES
    ('until',  r.until,  c.until IS NULL),
    ('reason', r.reason, c.reason IS NULL)) AS p (field, value, lost)
WHERE p.lost;

-- The ones of the last night.
CREATE VIEW report.problems AS
SELECT b.day, b.source, u.line, u.field, coalesce('"' || u.value || '"', '(empty)') AS value
FROM code.unread u JOIN inbox.batch b ON b.id = u.batch_id
WHERE b.day = (SELECT max(day) FROM inbox.batch)
ORDER BY b.day, b.source, u.line, u.field;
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
    UPDATE stock.installed SET machine_id = new WHERE machine_id = old;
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

    -- 6. The software list only has names. Within one night that's enough, if no two agents have the same one.
    INSERT INTO stock.seen (batch_id, line, machine_id)
    SELECT w.batch_id, w.line, a.id
    FROM code.software w
    JOIN (SELECT hostname, min(machine_id) AS id FROM stock.seen JOIN code.agents USING (batch_id, line)
          WHERE batch_id = agent_batch GROUP BY hostname HAVING count(DISTINCT machine_id) = 1) a USING (hostname)
    WHERE w.batch_id = code.batch('software', night);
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

    -- Programs. What's gone from a machine's list was removed. A machine without a list says nothing.
    CREATE TEMP TABLE tonight ON COMMIT DROP AS
    SELECT DISTINCT machine_id, package, version FROM stock.seen JOIN code.software USING (batch_id, line)
    WHERE batch_id = code.batch('software', night) AND package IS NOT NULL AND version IS NOT NULL;

    UPDATE stock.installed i SET during = daterange(lower(during), night)
    WHERE upper_inf(during) AND machine_id IN (SELECT machine_id FROM tonight)
      AND NOT EXISTS (SELECT FROM tonight t
                      WHERE (t.machine_id, t.package, t.version) = (i.machine_id, i.package, i.version));
    INSERT INTO stock.installed (machine_id, package, version, during)
    SELECT machine_id, package, version, daterange(night, NULL) FROM tonight t
    WHERE NOT EXISTS (SELECT FROM stock.installed i WHERE upper_inf(during)
                      AND (t.machine_id, t.package, t.version) = (i.machine_id, i.package, i.version));
    DROP TABLE tonight;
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
    TRUNCATE stock.machine, stock.mac, stock.seen, stock.state, stock.paper, stock.address,
             stock.installed RESTART IDENTITY;
    FOR night IN SELECT DISTINCT day FROM inbox.batch ORDER BY day LOOP
        CALL code.match(night);
        CALL code.record(night);
    END LOOP;
END $$;
```
:::

:::solution code/50_findings.sql
```sql
-- How many days we give ourselves, from the day an advisory is published.
CREATE VIEW code.deadline AS
SELECT * FROM (VALUES ('critical', 1, 7), ('high', 2, 30), ('medium', 3, 90), ('low', 4, 180)) AS d (severity, rank, days);

-- Is this version older than the one with the fix? NULL means that we can't tell, and that's not a no.
CREATE FUNCTION code.older(version text, fixed bigint[]) RETURNS boolean LANGUAGE sql IMMUTABLE AS $$
    SELECT code.version(version) < fixed
$$;

-- Of these two lists, only the newest counts.
CREATE VIEW code.advisory AS
SELECT * FROM code.advisories
WHERE batch_id = (SELECT id FROM inbox.batch WHERE source = 'advisories' ORDER BY day DESC LIMIT 1);

CREATE VIEW code.accepted AS
SELECT e.advisory, coalesce(m.id, c.machine_id) AS machine_id, max(e.until) AS until,
       (array_agg(e.reason ORDER BY e.until DESC))[1] AS reason
FROM code.exceptions e
LEFT JOIN stock.machine m USING (serial)
LEFT JOIN stock.mac c ON c.mac = e.mac
WHERE e.batch_id = (SELECT id FROM inbox.batch WHERE source = 'exceptions' ORDER BY day DESC LIMIT 1)
  AND e.until IS NOT NULL AND e.reason IS NOT NULL
GROUP BY 1, 2;

-- What's wrong tonight, the worst first.
CREATE VIEW report.findings AS
SELECT v.advisory, v.severity, coalesce(m.hostname, m.serial) AS machine, i.package, i.version, v.fixed_in,
       CASE WHEN x.until >= code.tonight() THEN x.until ELSE v.published + d.days END AS due,
       CASE WHEN code.older(i.version, v.fixed) IS NULL THEN 'can''t tell'
            WHEN x.until >= code.tonight() THEN 'accepted'
            WHEN v.published + d.days < code.tonight() THEN 'overdue'
            ELSE 'open' END AS status
FROM stock.installed i
JOIN code.advisory v USING (package)
JOIN report.machines m ON m.id = i.machine_id
LEFT JOIN code.deadline d USING (severity)
LEFT JOIN code.accepted x ON x.advisory = v.advisory AND x.machine_id = i.machine_id
WHERE upper_inf(i.during) AND code.older(i.version, v.fixed) IS NOT false
ORDER BY d.rank NULLS FIRST, due, v.advisory, machine;

-- On which days was a machine open to a known hole? Two bad versions in a row are one stretch.
CREATE VIEW code.exposure AS
SELECT i.machine_id, v.advisory, v.severity, v.published,
       range_agg(i.during * daterange(v.published, code.tonight() + 1)) AS days
FROM stock.installed i JOIN code.advisory v USING (package)
WHERE code.older(i.version, v.fixed) AND i.during && daterange(v.published, code.tonight() + 1)
GROUP BY 1, 2, 3, 4;

CREATE VIEW report.exposure AS
SELECT e.advisory, e.severity, coalesce(m.hostname, m.serial) AS machine, days,
       (SELECT sum(upper(r) - lower(r)) FROM unnest(days) r) AS total,
       CASE WHEN days @> code.tonight() THEN 'still open' ELSE 'fixed' END AS now
FROM code.exposure e JOIN report.machines m ON m.id = machine_id
ORDER BY e.advisory, machine;
```
:::

:::solution code/90_overview.sql
```sql
CREATE VIEW report.batches AS
SELECT b.day, b.source,
       (SELECT count(*) FROM inbox.purchases p WHERE p.batch_id = b.id)
     + (SELECT count(*) FROM inbox.agents a WHERE a.batch_id = b.id)
     + (SELECT count(*) FROM inbox.scan s WHERE s.batch_id = b.id)
     + (SELECT count(*) FROM inbox.software s WHERE s.batch_id = b.id)
     + (SELECT count(*) FROM inbox.advisories a WHERE a.batch_id = b.id)
     + (SELECT count(*) FROM inbox.exceptions e WHERE e.batch_id = b.id) AS lines,
       (SELECT count(DISTINCT u.line) FROM code.unread u WHERE u.batch_id = b.id) AS with_problems
FROM inbox.batch b
ORDER BY b.day, b.source;
```
:::

:::solution data/2026-12-04/advisories.csv
```text
advisory,package,fixed_in,severity,published
ADV-26-031,tinderssl,3.10.0,critical,2026-11-24
ADV-26-034,kilnweb,2.4.7,high,2026-12-01
ADV-26-036,lampreader,24.2,medium,2026-12-04
```
:::

:::solution data/2026-12-04/exceptions.csv
```text
advisory,machine,until,reason
ADV-26-031,10000000A1B2C3D4,2026-12-31,The maker of the sensor has no update before January
ADV-26-034,a4:bb:6d:20:00:09,2026-12-05,Release week; no updates before Sunday
```
:::

:::solution data/2026-12-04/software.csv
```text
hostname,package,version
ws-01,lampreader,24.1
ws-02,lampreader,24.1
ws-03,lampreader,24.10
ws-12,lampreader,24.1
front-desk,lampreader,24.2
srv-db01,kilnweb,2.4.5
srv-db01,tinderssl,3.9.4
srv-ci01,kilnweb,2.4.5
srv-ci01,tinderssl,3.10
srv-lab01,tinderssl,3.10.0-rc2
sensor-77,tinderssl,3.8.12
```
:::

:::solution data/2026-12-05/agents.csv
```text
serial,hostname,os,os_version,macs
PF3K9Q1A,WS-01.example.net,Windows 11,25H2,A4-BB-6D-10-00-01;00-50-B6-99-00-0D
PF4M2C7D,ws-03,Windows 11,25H2,A4-BB-6D-10-00-03
7XK2M13,front-desk,Windows 11,25H2,a4bb.6d10.0005
9JT4M83,srv-db01,Ubuntu,26.04,a4:bb:6d:20:00:08
Default string,srv-ci01,Ubuntu,24.04,a4:bb:6d:20:00:09
To Be Filled By O.E.M.,srv-lab01,Ubuntu,26.04,a4:bb:6d:20:00:0a
LR0B7T2X,ws-12,Windows 11,25H2,A4-BB-6D-10-00-12
10000000a1b2c3d4,sensor-77,Debian,13,dc:a6:32:5e:77:4d
```
:::

:::solution data/2026-12-05/software.csv
```text
hostname,package,version
ws-01,lampreader,24.1
ws-03,lampreader,24.10
ws-12,lampreader,24.1
front-desk,lampreader,24.2
srv-db01,kilnweb,2.4.6
srv-db01,tinderssl,3.9.4
srv-ci01,kilnweb,2.4.5
srv-ci01,tinderssl,3.10
srv-lab01,tinderssl,3.10.0-rc2
sensor-77,tinderssl,3.8.12
```
:::

:::solution data/2026-12-06/agents.csv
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

:::solution data/2026-12-06/software.csv
```text
hostname,package,version
ws-01,lampreader,24.1
ws-02,lampreader,24.1
ws-03,lampreader,24.10
ws-12,lampreader,24.2
front-desk,lampreader,24.2
srv-db01,kilnweb,2.4.7
srv-db01,tinderssl,3.9.4
srv-ci01,kilnweb,2.4.5
srv-ci01,tinderssl,3.10
srv-lab01,tinderssl,3.10.0-rc2
sensor-77,tinderssl,3.8.12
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
        purchases)  echo asset_tag,serial,model,bought_on,owner ;;
        agents)     echo serial,hostname,os,os_version,macs ;;
        scan)       echo ip,mac,name ;;
        software)   echo hostname,package,version ;;
        advisories) echo advisory,package,fixed_in,severity,published ;;
        exceptions) echo advisory,machine,until,reason ;;
        *)          return 1 ;;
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

:::solution tables/004_vulnerable.sql
```sql
-- Three more files may arrive in the inbox.
ALTER TABLE inbox.batch DROP CONSTRAINT batch_source_check;
ALTER TABLE inbox.batch ADD CONSTRAINT batch_source_check
    CHECK (source IN ('purchases', 'agents', 'scan', 'software', 'advisories', 'exceptions'));

CREATE TABLE inbox.software (
    batch_id  integer NOT NULL REFERENCES inbox.batch ON DELETE CASCADE,
    line      integer NOT NULL,
    hostname  text, package text, version text,
    PRIMARY KEY (batch_id, line)
);

CREATE TABLE inbox.advisories (
    batch_id  integer NOT NULL REFERENCES inbox.batch ON DELETE CASCADE,
    line      integer NOT NULL,
    advisory  text, package text, fixed_in text, severity text, published text,
    PRIMARY KEY (batch_id, line)
);

CREATE TABLE inbox.exceptions (
    batch_id  integer NOT NULL REFERENCES inbox.batch ON DELETE CASCADE,
    line      integer NOT NULL,
    advisory  text, machine text, until text, reason text,
    PRIMARY KEY (batch_id, line)
);

-- Which program was on which machine, in which version, and on which nights.
CREATE TABLE stock.installed (
    machine_id integer   NOT NULL REFERENCES stock.machine,
    package    text      NOT NULL,
    version    text      NOT NULL,
    during     daterange NOT NULL CHECK (NOT isempty(during)),
    EXCLUDE USING gist (machine_id WITH =, package WITH =, version WITH =, during WITH &&)
);
CREATE INDEX ON stock.installed (package);
```
:::

:::solution tests/test_findings.sql
```sql
SELECT test.same('10 comes after 9', code.older('3.9.4', code.version('3.10.0'))::text, 'true');
SELECT test.same('zeros at the end mean nothing', code.older('3.10', code.version('3.10.0'))::text, 'false');
SELECT test.same('24.10 comes after 24.2', code.older('24.10', code.version('24.2'))::text, 'false');
SELECT test.same('nobody knows', code.older('3.10.0-rc2', code.version('3.10.0'))::text, NULL);

CREATE PROCEDURE test.software(night date, VARIADIC lines text[]) LANGUAGE sql AS $$
    INSERT INTO inbox.batch (source, day) VALUES ('software', night);
    INSERT INTO inbox.software (batch_id, line, hostname, package, version)
    SELECT currval('inbox.batch_id_seq'), n + 1, split_part(l, ' ', 1), split_part(l, ' ', 2), split_part(l, ' ', 3)
    FROM unnest(lines) WITH ORDINALITY AS x (l, n);
$$;
CREATE PROCEDURE test.exception(night date, machine text, until text) LANGUAGE sql AS $$
    INSERT INTO inbox.batch (source, day) VALUES ('exceptions', night);
    INSERT INTO inbox.exceptions (batch_id, line, advisory, machine, until, reason)
    VALUES (currval('inbox.batch_id_seq'), 2, 'ADV-1', machine, until, 'a reason');
$$;
CREATE FUNCTION test.findings() RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(concat_ws(' ', machine, version, status), ', ' ORDER BY machine, version) FROM report.findings
$$;

CALL test.agents('2026-12-01', 'AAA1 one a4:00:00:00:00:01', 'BBB2 two a4:00:00:00:00:02', 'CCC3 same a4:00:00:00:00:03',
                               'DDD4 same a4:00:00:00:00:04');
CALL test.software('2026-12-01', 'one kilnweb 2.4.5', 'two kilnweb 2.4.x', 'same kilnweb 1.0');
INSERT INTO inbox.batch (source, day) VALUES ('advisories', '2026-12-01');
INSERT INTO inbox.advisories (batch_id, line, advisory, package, fixed_in, severity, published)
VALUES (currval('inbox.batch_id_seq'), 2, 'ADV-1', 'kilnweb', '2.4.7', 'critical', '2026-11-25');
CALL code.night('2026-12-01');
SELECT test.same('the first night', test.findings(), 'one 2.4.5 open, two 2.4.x can''t tell');
SELECT test.same('a name that two machines have is a problem, not a guess',
    (SELECT source || ' ' || field || ' ' || value FROM report.problems WHERE source = 'software'), 'software hostname "same"');

CALL test.agents('2026-12-02', 'AAA1 one a4:00:00:00:00:01', 'BBB2 two a4:00:00:00:00:02');
CALL test.software('2026-12-02', 'two kilnweb 2.4.7');                        -- one has an agent, but no list
CALL test.exception('2026-12-02', 'a4:00:00:00:00:01', '2026-12-02');
CALL code.night('2026-12-02');
SELECT test.same('the last day of an exception, and no list is no news', test.findings(), 'one 2.4.5 accepted');

CALL test.agents('2026-12-03', 'AAA1 one a4:00:00:00:00:01');
CALL test.software('2026-12-03', 'one kilnweb 2.4.6');
CALL code.night('2026-12-03');
SELECT test.same('the exception is over, and so is the time', test.findings(), 'one 2.4.6 overdue');
SELECT test.same('two bad versions are one stretch', (SELECT days || ' ' || total || ' ' || now FROM report.exposure),
    '{[2026-12-01,2026-12-04)} 3 still open');
```
:::

These files are the same as the night before:

```bash
mkdir -p data/2026-12-04
mkdir -p data/2026-12-05
mkdir -p data/2026-12-06
cp data/2026-12-03/agents.csv data/2026-12-04/agents.csv
cp data/2026-12-03/purchases.csv data/2026-12-04/purchases.csv
cp data/2026-12-03/scan.csv data/2026-12-04/scan.csv
cp data/2026-12-04/advisories.csv data/2026-12-05/advisories.csv
cp data/2026-12-04/exceptions.csv data/2026-12-05/exceptions.csv
cp data/2026-12-04/purchases.csv data/2026-12-05/purchases.csv
cp data/2026-12-04/scan.csv data/2026-12-05/scan.csv
cp data/2026-12-05/advisories.csv data/2026-12-06/advisories.csv
cp data/2026-12-05/exceptions.csv data/2026-12-06/exceptions.csv
cp data/2026-12-05/purchases.csv data/2026-12-06/purchases.csv
cp data/2026-12-05/scan.csv data/2026-12-06/scan.csv
```

## Self-check

> [!CHECK]
> - In which two ways is comparing versions as text wrong?
> - Why does the query say `IS NOT false` and not just `WHERE older`?
> - Why is a host name good enough here, when it wasn't in F1.2?
> - What does an exception need so that it can't be forgotten?

## Checkpoint

The register is complete, as long as you start it by hand and every file is good. Neither will stay that way. Next: [F1.5: Every night, without you](/tracks/databases-full-scale/f1-5-nightly).
