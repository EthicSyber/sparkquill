---
title: "F1.5: Every night, without you"
group: "Level 1: Solid (cinderstock)"
summary: Refuse files that can't be true, give each job only the rights it needs, measure with 5,000 machines, and ship the register with a nightly report and CI.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, hardening]
---
## What you'll build

One command that runs at night, and one page that you read with your coffee:

```text
$ ./stock nightly data/2026-12-07 report.txt; echo "ended with $?"
loaded 2026-12-07
ended with 1
$ head -31 report.txt
cinderstock, 2026-12-07

== news
 what  |  advisory  | severity | machine
-------+------------+----------+----------
 fixed | ADV-26-036 | medium   | ws-01
 new   | ADV-26-041 | high     | srv-ci01
 new   | ADV-26-041 | high     | srv-db01
(3 rows)


== findings
  advisory  | severity |  machine  |  package   |  version   | fixed_in |    due     |   status
------------+----------+-----------+------------+------------+----------+------------+------------
 ADV-26-031 | critical | srv-db01  | tinderssl  | 3.9.4      | 3.10.0   | 2026-12-01 | overdue
 ADV-26-031 | critical | srv-lab01 | tinderssl  | 3.10.0-rc2 | 3.10.0   | 2026-12-01 | can't tell
 ADV-26-031 | critical | sensor-77 | tinderssl  | 3.8.12     | 3.10.0   | 2026-12-31 | accepted
 ADV-26-034 | high     | srv-ci01  | kilnweb    | 2.4.5      | 2.4.7    | 2026-12-31 | open
 ADV-26-041 | high     | srv-ci01  | kilnweb    | 2.4.5      | 2.4.8    | 2027-01-06 | open
 ADV-26-041 | high     | srv-db01  | kilnweb    | 2.4.7      | 2.4.8    | 2027-01-06 | open
 ADV-26-036 | medium   | ws-02     | lampreader | 24.1       | 24.2     | 2027-03-04 | open
(7 rows)


== silent
 machine |   owner    | last_report
---------+------------+-------------
 ws-07   | Hana Novak | 2026-12-02
(1 row)
```

## What you'll learn

- Guards: refusing a night that can't be true
- Roles: one that loads, one that reads, and neither can do more
- Measuring with 5,000 machines, and three reasons why a query is slow
- Approved output, and CI on four versions of PostgreSQL

## Break it: good news from half a file

It's night, the disk of the server with the agents is full, and `software.csv` stops in the middle. There's no error. The file simply has six lines, and yesterday it had eleven. Here's what happens without a guard:

```text
$ ./stock load cut/2026-12-07 --accept software
loaded 2026-12-07
$ ./stock show findings
  advisory  | severity |  machine  |  package   |  version   | fixed_in |    due     |   status
------------+----------+-----------+------------+------------+----------+------------+------------
 ADV-26-031 | critical | srv-lab01 | tinderssl  | 3.10.0-rc2 | 3.10.0   | 2026-12-01 | can't tell
 ADV-26-031 | critical | sensor-77 | tinderssl  | 3.8.12     | 3.10.0   | 2026-12-31 | accepted
 ADV-26-034 | high     | srv-ci01  | kilnweb    | 2.4.5      | 2.4.7    | 2026-12-31 | open
 ADV-26-041 | high     | srv-ci01  | kilnweb    | 2.4.5      | 2.4.8    | 2027-01-06 | open
 ADV-26-041 | high     | srv-db01  | kilnweb    | 2.4.7      | 2.4.8    | 2027-01-06 | open
 ADV-26-036 | medium   | ws-02     | lampreader | 24.1       | 24.2     | 2027-03-04 | open
(6 rows)
```

Look for `srv-db01` and its critical hole. **It's gone.** The file was cut after the first line about this server. From what the program could see, the server sent its list, and `tinderssl` wasn't on it any more. So it was removed, and the hole is fixed.

Every step did what it should. The answer is wrong, it's good news, and nobody ever checks good news.

## Step 1: what does a normal night look like?

```sql
-- What a normal night looks like. Shrinks: how much shorter a list may be than the one before it.
CREATE VIEW code.normal AS
SELECT * FROM (VALUES
    ('purchases',  false, 0.10),
    ('agents',     true,  0.40),        -- laptops stay in bags over the weekend
    ('scan',       true,  0.40),
    ('software',   true,  0.40),
    ('advisories', true,  0.05),
    ('exceptions', false, 1.00)) AS n (source, every_night, shrinks);
```

The guard compares each file with the one before it. How much shorter may it be? That depends on the source. On a Saturday, a third of the laptops are off. But a list of advisories never gets shorter by a third.

```text
$ ./stock load cut/2026-12-07
ERROR:  software.csv has 6 lines, and last time it had 11
HINT:  Is the file complete? If it is, load it with --accept software
CONTEXT:  PL/pgSQL function code.guard(date) line 17 at RAISE
SQL statement "CALL code.guard(night)"
PL/pgSQL function code.night(date) line 8 at CALL
stock: nothing of cut/2026-12-07 was loaded
```

The whole night is one transaction, so nothing of it stays behind. The report from yesterday is still there, with yesterday's date on it. **Old and true is better than new and wrong.**

Sometimes a list really does shrink, for example when a branch office closes. For this there's `--accept purchases`. A person has looked at it, and has to say which file they mean. It counts for this one load only.

```sql
FOR r IN
    SELECT n.source, n.shrinks, code.lines(b.id) AS before, t.id AS tonight, code.lines(t.id) AS now
    FROM code.normal n
    CROSS JOIN LATERAL (SELECT id FROM inbox.batch WHERE source = n.source AND day < night ORDER BY day DESC LIMIT 1) b
    LEFT JOIN inbox.batch t ON t.source = n.source AND t.day = night
    WHERE n.source <> ALL (accepted) AND (t.id IS NOT NULL OR n.every_night)
    ORDER BY n.source
LOOP
    IF r.tonight IS NULL THEN
        RAISE EXCEPTION '%.csv is missing tonight', r.source;
    ELSIF r.now < r.before * (1 - r.shrinks) THEN
        RAISE EXCEPTION '%.csv has % lines, and last time it had %', r.source, r.now, r.before
            USING HINT = 'Is the file complete? If it is, load it with --accept ' || r.source;
    END IF;
END LOOP;
```

> [!TIP]
> A guard doesn't need to be clever. "Much shorter than yesterday" and "missing" catch most of what goes wrong with files. Start with those two, and add another when something gets through.

## Step 2: only one at a time

You load by hand, and at the same moment the nightly job starts. An **advisory lock** is a lock with a meaning that you choose yourself. Here it means "a load is running":

```sql
CREATE PROCEDURE code.only_me() LANGUAGE plpgsql AS $$
BEGIN
    IF NOT pg_try_advisory_xact_lock(hashtext('cinderstock load')) THEN
        RAISE EXCEPTION 'another load is running';
    END IF;
END $$;
```

`pg_try_...` doesn't wait: it says no right away. And `xact` ties the lock to the transaction, so it's gone when the load ends, even if it crashes. A lock file on the disk would still be there.

## Step 3: as few rights as possible

Until now you've done everything as the owner. The nightly job doesn't need that, and the people who read reports need even less.

```sql
-- Each deploy builds code and report again, so it also has to say again who may use them.
GRANT USAGE ON SCHEMA inbox, stock, code, report TO stock_loader;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA inbox TO stock_loader;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA stock TO stock_loader;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA inbox, stock TO stock_loader;
GRANT SELECT ON ALL TABLES IN SCHEMA code, report TO stock_loader;

-- The views in report call functions in code. The reader may run those, but not look into the views next to them.
GRANT USAGE ON SCHEMA code, report TO stock_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA report TO stock_reader;
```

The grants are in `code/`, because each deploy builds the two schemas again, and the rights on the old ones go with them. A grant that you typed by hand would be gone tomorrow.

Neither role can log in. You make a login for each person or job, and give it the role:

```sql
CREATE ROLE nightly LOGIN PASSWORD 'choose-a-long-one' IN ROLE stock_loader;
CREATE ROLE farah   LOGIN PASSWORD 'choose-another-one' IN ROLE stock_reader;
```

### Break it: the reader who couldn't read

A view runs with the rights of its owner. So with `SELECT` on the reports, the reader should be fine. The first version of this lesson's code said otherwise:

```text
ERROR:  permission denied for schema code
CONTEXT:  SQL function "serial" during inlining
```

It's a fine difference. **Tables** in a view are read with the rights of the owner of the view. But **functions** in a view run with the rights of the person who asks. There are two repairs, for two kinds of functions:

- Functions that only calculate, such as `code.serial`, may be run by the reader. They get `USAGE` on the schema, and still can't read any view in it.
- Functions that read tables, such as `report.who_had`, are marked `SECURITY DEFINER`. They run with the rights of their owner.

```sql
-- Who had this address that day? Of a shared or made-up card, all we can say is its number.
CREATE FUNCTION report.who_had(ip inet, day date)
RETURNS TABLE (ip inet, mac macaddr, hostname text, serial text, owner text, during daterange)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
```

The second part of the last line isn't decoration. `search_path` says where PostgreSQL looks for names without a schema. Without a fixed one, a caller could put their own function in front of a built-in one, and it would run with the owner's rights.

The test doesn't look at the grants. It becomes the reader, and tries:

```sql
SET ROLE stock_reader;
DO $$
DECLARE name text;
BEGIN
    FOR name IN SELECT relname FROM pg_class WHERE relnamespace = 'report'::regnamespace AND relkind = 'v' LOOP
        EXECUTE format('SELECT count(*) FROM report.%I', name);
        EXECUTE format('SELECT * FROM report.%I', name);
    END LOOP;
END $$;
SELECT test.same('a reader can ask who it was', (SELECT hostname FROM report.who_had('10.20.0.1', '2026-12-01')), 'one');
SELECT test.fails('but not read the tables', 'SELECT * FROM stock.machine', 'permission denied');
SELECT test.fails('and not write', $$CALL code.night('2026-12-02')$$, 'permission denied');
```

The loop goes through every view there is. A report that you add next year is tested without anybody thinking of it.

## Step 4: 5,000 machines

`bench/big.sh` writes the files of an invented company: 5,000 machines with 40 programs each, so about 178,000 lines of software every night.

```bash
bench/big.sh 3
export PGDATABASE=cinderstock_big
./stock deploy
time ./stock load big/2026-11-01
```

The numbers here are from a computer with four processor cores. Yours will be different, but the distance between the columns won't be.

| | At first | Now |
|---|---|---|
| `show machines` | 14 s | 0.04 s |
| `show findings` | 15 s | 1.5 s |
| `show news` | 16 s | 3 s |
| loading a night | 7 s, and once it wasn't done after 100 s | 6 s |

There were three reasons, and they're the three you'll meet most often.

**1. A missing index.** For each machine, the query looks for the address of its card. `stock.address` had an index by address and none by card, so for each of 5,000 machines it read the whole table.

```sql
-- Which address does this card have? Found by measuring with 5,000 machines; see F1.5.
CREATE INDEX ON stock.address (mac);
```

**2. The same work, again and again.** `code.older` is a small function. But it ran for every program on every machine and every advisory: "is 4.12.2 older than 4.7.0?", thousands of times with the same two numbers. There are 40,000 different versions out there, and 200,000 installed programs. So judge each version once:

```sql
-- Every version we've met against every advisory, judged once. There are far fewer versions than machines.
CREATE VIEW code.verdict AS
WITH met AS MATERIALIZED (SELECT DISTINCT package, version FROM stock.installed)
SELECT advisory, severity, package, version, fixed_in, published, code.older(version, fixed) AS older
FROM met JOIN code.advisory USING (package)
OFFSET 0;
```

`MATERIALIZED` makes PostgreSQL work out the list of different versions first. `OFFSET 0` keeps the planner from taking the view apart again.

**3. A planner without numbers.** This is the strange one. The same load took 7 seconds on one day, and on another it didn't finish. Before PostgreSQL runs a query, the **planner** chooses how, from statistics: how many rows, how many different values. A background job collects them, and it can't see rows that a transaction hasn't committed yet.

We load 178,000 lines and use them in the same transaction. The planner expects **one** row. For one row, it's fine to go through the other table from start to end. Then it does that 178,000 times.

```sql
-- The planner knows nothing about rows that this transaction has just added, and expects one row where there are
-- 200,000. Only the owner of a table may have it measured, so this runs with the owner's rights.
-- Measure a table after it was filled, never before: "it's empty" is worse than knowing nothing.
CREATE PROCEDURE code.measure(filled text) LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    CASE filled
        WHEN 'inbox'   THEN ANALYZE inbox.batch, inbox.purchases, inbox.agents, inbox.scan, inbox.software, inbox.advisories;
        WHEN 'matches' THEN ANALYZE stock.machine, stock.mac, stock.seen;
        WHEN 'history' THEN ANALYZE stock.state, stock.paper, stock.address, stock.installed;
    END CASE;
END $$;
```

> [!PITFALL]
> The first version of this procedure measured all tables before the first step, the empty ones too. That made it worse: "this table is empty" is a number that the planner believes, and then the table fills up. Measure a table when it's full.

There's one more line of defence. The temporary table for the programs has an index, although the best plan doesn't need it. It makes the **bad** plan fast enough. When you can't be sure that the planner gets it right, see to it that a mistake is cheap.

How do you find things like these? `EXPLAIN (ANALYZE)` shows what the planner expected next to what really came. Where `rows=1` stands beside `rows=178000`, you've found the place.

(The very first night takes about 14 seconds, because every machine and every program is new.)

## Step 5: how much does it keep?

A night of this company takes about 36 MB in the inbox and in `stock.seen`, or 13 GB a year. The files themselves are 0.9 MB, compressed. And what we learned from them, the history, hardly grows.

So the files are what you keep, and the inbox forgets:

```sql
-- Forget what the files said, but not what we learned from them. The newest list of each source stays.
CREATE PROCEDURE code.forget(nights integer) LANGUAGE sql AS $$
    DELETE FROM inbox.batch b
    WHERE day < code.tonight() - nights
      AND EXISTS (SELECT FROM inbox.batch n WHERE n.source = b.source AND n.day > b.day)
$$;
```

`code.rebuild` needs all the nights. After `forget` they aren't there, so it refuses to run, and says what to do instead: make a new database, and load the folders again. That only works if you still have them. **Keep the files, on another disk.**

## Step 6: the nightly job

```bash
# nightly DIR FILE: load, then write the report. It ends with 1 if something is overdue, and with 2 if the night failed.
nightly() {
    load "$1"
    local part
    {
        echo "cinderstock, $(basename "$1")"
        for part in news findings silent problems questions; do
            echo; echo "== $part"; sql -c "TABLE report.$part"
        done
    } > "$2.new"
    mv "$2.new" "$2"
    [ "$(sql -Atc "SELECT count(*) FROM report.findings WHERE status = 'overdue'")" = 0 ] || return 1
}
```

- The report is written under another name first and then moved. Nobody ever opens half a report.
- The end code says how it went: 0 is quiet, 1 is overdue, 2 is broken. The tool that starts the job can send you a message for 1 and wake somebody for 2.
- `silent` is the part that's easy to forget. `ws-07` hasn't reported for days, so what we say about it is old. A report that only shows what it knows hides what it doesn't.

With cron, it's one line. The files should be there by two:

```text
15 2 * * *  cd /srv/cinderstock && ./stock nightly "data/$(date +\%F)" /srv/www/stock.txt
```

## Step 7: a week in one test

The small tests check one rule each. `check.sh` runs the whole thing: a new database, six nights, a file that was cut off and must be refused, the seventh night, and a rebuild. Then it compares the report with `expected.txt`, a report that you've read and found correct.

```text
$ bash check.sh
ok   tests/test_clean.sql
ok   tests/test_findings.sql
ok   tests/test_history.sql
ok   tests/test_inbox.sql
ok   tests/test_match.sql
ok   tests/test_night.sql
ok   tests/test_roles.sql
ok   a whole week
```

This is called **approved output**. When you change a rule, the test fails and shows you the difference. If it's the one you wanted, copy the new report over the old one. In the commit, everybody can see what your change does to a real report.

The same file runs in CI, on four versions of PostgreSQL:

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
      - run: shellcheck stock check.sh
      - run: bash check.sh
```

## Practice

**1.** The scan is 45 percent shorter tonight, because a switch is broken. The guard refuses, and there's no report at all. Is that right?

:::answer
You can argue for both. The scan is wrong, but the software list is fine, and a new critical hole shouldn't wait for a switch. With `--accept scan` you get a report and a wrong picture of the addresses. Taking `scan.csv` out of the folder doesn't help, since it's expected every night. If this happens often, let the guard skip one source instead of the whole night: treat it as missing, and write that on top of the report.
:::

**2.** Write a query for the guard's blind spot: machines that sent a software list tonight that's less than half as long as their last one.

:::hint
`stock.seen` knows which machine each line of `software` was about, and for which batch.
:::

:::solution
```sql
WITH lists AS (
    SELECT s.machine_id, b.day, count(*) AS lines,
           lag(count(*)) OVER (PARTITION BY s.machine_id ORDER BY b.day) AS before
    FROM stock.seen s JOIN inbox.batch b ON b.id = s.batch_id AND b.source = 'software'
    GROUP BY s.machine_id, b.day
)
SELECT m.hostname, l.day, l.before, l.lines
FROM lists l JOIN report.machines m ON m.id = l.machine_id
WHERE l.lines * 2 < l.before
ORDER BY l.day, m.hostname;
```

```text
 hostname | day | before | lines
----------+-----+--------+-------
(0 rows)
```

There's none in our week, and that's good news you can believe. The guard looks at the whole file. This looks at each machine, and finds an agent that has stopped halfway.
:::

**3.** Someone wants to change an owner directly in `stock.paper`, because the purchase list is wrong. What do you tell them?

:::answer
The change would hold until the next night, or until the next rebuild. `stock` is only worked out from the files. The right place is the purchase system, because then it's also right for everyone else. If that takes too long, add a file `corrections.csv` as another source, with a reason and a last day, as for the exceptions.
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
      - run: shellcheck stock check.sh
      - run: bash check.sh
```
:::

:::solution .gitignore
```text
big/
report.txt
```
:::

:::solution bench/big.sh
```bash
#!/usr/bin/env bash
# bench/big.sh NIGHTS: writes the files of a company with 5,000 machines to big/. No real data, and always the same.
set -euo pipefail
cd "$(dirname "$0")/.."

csv() { psql -X -q -d postgres -c "COPY ($2) TO STDOUT WITH (FORMAT csv, HEADER)" > "$dir/$1.csv"; }

for n in $(seq 1 "$1"); do
    dir=big/2026-11-$(printf %02d "$n"); mkdir -p "$dir"
    machines="generate_series(1, 5000) m WHERE hashint4(m * 100 + $n) % 10 <> 0"      # one in ten is switched off
    mac="('a4:bb:00:00:' || to_char(m / 256, 'FM00') || ':' || lpad(to_hex(m % 256), 2, '0'))::macaddr"
    csv purchases "SELECT 'A-' || m AS asset_tag, 'SN' || m AS serial, 'Laptop' AS model, '2025-01-01' AS bought_on,
                   'User ' || m AS owner FROM generate_series(1, 5000) m"
    csv agents    "SELECT 'SN' || m AS serial, 'ws-' || m AS hostname, 'Windows 11' AS os, '25H2' AS os_version,
                   $mac AS macs FROM $machines"
    csv scan      "SELECT host(inet '10.20.0.0' + (m * 7 + $n * 13) % 8000) AS ip, $mac AS mac, '' AS name FROM $machines"
    # 40 programs on each machine. About one in 50 gets a new version each night.
    csv software  "SELECT 'ws-' || m AS hostname, 'package' || p AS package,
                   (v & 7) + 1 || '.' || (v >> 3 & 15) || '.' || (v >> 7 & 7) AS version
                   FROM (SELECT m, p, hashint8(m * 1000000::bigint + p * 1000 + (m * 7 + p + $n) / 50) AS v
                         FROM generate_series(1, 40) p, $machines) x"
    csv advisories "SELECT 'ADV-' || a AS advisory, 'package' || a % 40 + 1 AS package, '4.' || a % 16 || '.0' AS fixed_in,
                   'high' AS severity, '2026-10-' || to_char(a % 28 + 1, 'FM00') AS published FROM generate_series(1, 60) a"
done
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# The tests, and then a whole week from the files: the last report has to be the one we've read and approved.
set -euo pipefail
cd "$(dirname "$0")"
./stock test

export PGDATABASE=cinderstock_check
dropdb --if-exists "$PGDATABASE"
./stock deploy > /dev/null
for night in data/2026-12-0[1-6]; do ./stock load "$night" > /dev/null; done

if ./stock load cut/2026-12-07 2> /dev/null; then echo "FAIL a file that was cut off got in"; exit 1; fi

report=$(mktemp)
code=0; ./stock nightly data/2026-12-07 "$report" > /dev/null || code=$?
[ "$code" = 1 ] || { echo "FAIL nightly ended with $code"; exit 1; }
diff --ignore-blank-lines expected.txt "$report"
./stock deploy > /dev/null
./stock rebuild
[ "$(psql -X -Atc 'SELECT count(*) FROM report.findings')" = 7 ] || { echo "FAIL after a rebuild"; exit 1; }
echo "ok   a whole week"
dropdb "$PGDATABASE"
```
:::

:::solution code/30_match.sql
```sql
-- Which machine is each line about?

-- Phones and laptops make up an address for each network. The second-lowest bit of the first byte says so.
CREATE FUNCTION code.made_up(m macaddr) RETURNS boolean LANGUAGE sql IMMUTABLE AS $$
    SELECT (m & '02:00:00:00:00:00') <> '00:00:00:00:00:00'
$$;

CREATE FUNCTION code.batch(which text, night date) RETURNS integer LANGUAGE sql STABLE SECURITY DEFINER
    SET search_path = pg_catalog, pg_temp AS $$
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

:::solution code/32_guard.sql
```sql
-- What a normal night looks like. Shrinks: how much shorter a list may be than the one before it.
CREATE VIEW code.normal AS
SELECT * FROM (VALUES
    ('purchases',  false, 0.10),
    ('agents',     true,  0.40),        -- laptops stay in bags over the weekend
    ('scan',       true,  0.40),
    ('software',   true,  0.40),
    ('advisories', true,  0.05),
    ('exceptions', false, 1.00)) AS n (source, every_night, shrinks);

CREATE FUNCTION code.lines(batch integer) RETURNS bigint LANGUAGE sql STABLE SECURITY DEFINER
    SET search_path = pg_catalog, pg_temp AS $$
    SELECT (SELECT count(*) FROM inbox.purchases WHERE batch_id = batch) + (SELECT count(*) FROM inbox.agents WHERE batch_id = batch)
         + (SELECT count(*) FROM inbox.scan WHERE batch_id = batch) + (SELECT count(*) FROM inbox.software WHERE batch_id = batch)
         + (SELECT count(*) FROM inbox.advisories WHERE batch_id = batch) + (SELECT count(*) FROM inbox.exceptions WHERE batch_id = batch)
$$;

-- Refuse a night that can't be true. SET cinderstock.accept = 'software' lets one source through.
CREATE PROCEDURE code.guard(night date) LANGUAGE plpgsql AS $$
DECLARE
    accepted text[] := string_to_array(coalesce(current_setting('cinderstock.accept', true), ''), ',');
    r        record;
BEGIN
    FOR r IN
        SELECT n.source, n.shrinks, code.lines(b.id) AS before, t.id AS tonight, code.lines(t.id) AS now
        FROM code.normal n
        CROSS JOIN LATERAL (SELECT id FROM inbox.batch WHERE source = n.source AND day < night ORDER BY day DESC LIMIT 1) b
        LEFT JOIN inbox.batch t ON t.source = n.source AND t.day = night
        WHERE n.source <> ALL (accepted) AND (t.id IS NOT NULL OR n.every_night)
        ORDER BY n.source
    LOOP
        IF r.tonight IS NULL THEN
            RAISE EXCEPTION '%.csv is missing tonight', r.source;
        ELSIF r.now < r.before * (1 - r.shrinks) THEN
            RAISE EXCEPTION '%.csv has % lines, and last time it had %', r.source, r.now, r.before
                USING HINT = 'Is the file complete? If it is, load it with --accept ' || r.source;
        END IF;
    END LOOP;
END $$;
```
:::

:::solution code/35_record.sql
```sql
-- Write down what's different tonight. A night without changes writes nothing.
-- ANALYZE: a new table has no statistics, and then the planner guesses how to join it.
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
    ANALYZE tonight;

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
        ANALYZE tonight;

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
        ANALYZE tonight;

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
    CREATE INDEX ON tonight (machine_id, package, version);     -- so that even a bad plan is fast
    ANALYZE tonight;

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

-- The planner knows nothing about rows that this transaction has just added, and expects one row where there are
-- 200,000. Only the owner of a table may have it measured, so this runs with the owner's rights.
-- Measure a table after it was filled, never before: "it's empty" is worse than knowing nothing.
CREATE PROCEDURE code.measure(filled text) LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    CASE filled
        WHEN 'inbox'   THEN ANALYZE inbox.batch, inbox.purchases, inbox.agents, inbox.scan, inbox.software, inbox.advisories;
        WHEN 'matches' THEN ANALYZE stock.machine, stock.mac, stock.seen;
        WHEN 'history' THEN ANALYZE stock.state, stock.paper, stock.address, stock.installed;
    END CASE;
END $$;

-- Everything that happens with the files of one night.
CREATE PROCEDURE code.night(night date) LANGUAGE plpgsql AS $$
DECLARE newest date := (SELECT max(day) FROM inbox.batch);
BEGIN
    IF night < newest THEN
        RAISE EXCEPTION 'the history already goes to %, and % is before that', newest, night
            USING HINT = 'Load the nights in order.';
    END IF;
    CALL code.guard(night);
    CALL code.measure('inbox');
    CALL code.match(night);
    CALL code.measure('matches');
    CALL code.record(night);
    CALL code.measure('history');
END $$;

-- Only one load at a time. The lock is gone when the transaction ends, however it ends.
CREATE PROCEDURE code.only_me() LANGUAGE plpgsql AS $$
BEGIN
    IF NOT pg_try_advisory_xact_lock(hashtext('cinderstock load')) THEN
        RAISE EXCEPTION 'another load is running';
    END IF;
END $$;

-- The inbox is what we were told. Everything in stock is worked out from it, so it can be worked out again.
CREATE PROCEDURE code.rebuild() LANGUAGE plpgsql AS $$
DECLARE night date;
BEGIN
    IF (SELECT min(day) FROM inbox.batch) > (SELECT min(since) FROM stock.machine) THEN
        RAISE EXCEPTION 'the first nights aren''t in the inbox any more'
            USING HINT = 'Make a new database, and load all the folders again.';
    END IF;
    TRUNCATE stock.machine, stock.mac, stock.seen, stock.state, stock.paper, stock.address,
             stock.installed RESTART IDENTITY;
    FOR night IN SELECT DISTINCT day FROM inbox.batch ORDER BY day LOOP
        CALL code.match(night);
        CALL code.record(night);
    END LOOP;
END $$;
```
:::

:::solution code/40_machines.sql
```sql
CREATE FUNCTION code.tonight() RETURNS date LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$ SELECT max(day) FROM inbox.batch $$;

-- These functions run with the rights of their owner, so a reader of a report needs none on the tables.
-- The whole register as it was on one day.
CREATE FUNCTION report.machines_on(day date)
RETURNS TABLE (id integer, serial text, tag text, hostname text, os text, ip inet, owner text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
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
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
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

:::solution code/45_forget.sql
```sql
-- Forget what the files said, but not what we learned from them. The newest list of each source stays.
CREATE PROCEDURE code.forget(nights integer) LANGUAGE sql AS $$
    DELETE FROM inbox.batch b
    WHERE day < code.tonight() - nights
      AND EXISTS (SELECT FROM inbox.batch n WHERE n.source = b.source AND n.day > b.day)
$$;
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

-- Every version we've met against every advisory, judged once. There are far fewer versions than machines.
CREATE VIEW code.verdict AS
WITH met AS MATERIALIZED (SELECT DISTINCT package, version FROM stock.installed)
SELECT advisory, severity, package, version, fixed_in, published, code.older(version, fixed) AS older
FROM met JOIN code.advisory USING (package)
OFFSET 0;

-- What's wrong tonight, the worst first.
CREATE VIEW report.findings AS
SELECT v.advisory, v.severity, coalesce(m.hostname, m.serial) AS machine, i.package, i.version, v.fixed_in,
       CASE WHEN x.until >= t.night THEN x.until ELSE v.published + d.days END AS due,
       CASE WHEN v.older IS NULL THEN 'can''t tell'
            WHEN x.until >= t.night THEN 'accepted'
            WHEN v.published + d.days < t.night THEN 'overdue'
            ELSE 'open' END AS status
FROM (SELECT code.tonight() AS night OFFSET 0) t
CROSS JOIN stock.installed i
JOIN code.verdict v USING (package, version)
JOIN report.machines m ON m.id = i.machine_id
LEFT JOIN code.deadline d USING (severity)
LEFT JOIN code.accepted x ON x.advisory = v.advisory AND x.machine_id = i.machine_id
WHERE upper_inf(i.during) AND v.older IS NOT false
ORDER BY d.rank NULLS FIRST, due, v.advisory, machine;

-- On which days was a machine open to a known hole? Two bad versions in a row are one stretch.
CREATE VIEW code.exposure AS
SELECT i.machine_id, v.advisory, v.severity, v.published,
       range_agg(i.during * daterange(v.published, t.night + 1)) AS days
FROM (SELECT code.tonight() AS night OFFSET 0) t
CROSS JOIN stock.installed i
JOIN code.verdict v USING (package, version)
WHERE v.older AND i.during && daterange(v.published, t.night + 1)
GROUP BY 1, 2, 3, 4;

CREATE VIEW report.exposure AS
SELECT e.advisory, e.severity, coalesce(m.hostname, m.serial) AS machine, days,
       (SELECT sum(upper(r) - lower(r)) FROM unnest(days) r) AS total,
       CASE WHEN days @> code.tonight() THEN 'still open' ELSE 'fixed' END AS now
FROM code.exposure e JOIN report.machines m ON m.id = machine_id
ORDER BY e.advisory, machine;
```
:::

:::solution code/60_news.sql
```sql
-- What's different since the night before.
CREATE VIEW report.news AS
SELECT CASE WHEN lower(r) = code.tonight() THEN 'new' ELSE 'fixed' END AS what, e.advisory, e.severity,
       coalesce(m.hostname, m.serial) AS machine
FROM code.exposure e JOIN report.machines m ON m.id = e.machine_id, unnest(e.days) r
WHERE code.tonight() IN (lower(r), upper(r))
ORDER BY what, advisory, machine;

-- Machines whose agent has been quiet for four nights or more. A finding on them may be old news.
CREATE VIEW report.silent AS
SELECT coalesce(m.hostname, m.serial) AS machine, m.owner, max(b.day) AS last_report
FROM report.machines m
JOIN stock.state s ON s.machine_id = m.id AND upper_inf(s.during)
LEFT JOIN (stock.seen v JOIN inbox.batch b ON b.id = v.batch_id AND b.source = 'agents') ON v.machine_id = m.id
GROUP BY m.id, m.hostname, m.serial, m.owner
HAVING coalesce(max(b.day), '-infinity') <= code.tonight() - 4
ORDER BY last_report NULLS FIRST, machine;
```
:::

:::solution code/90_overview.sql
```sql
CREATE VIEW report.batches AS
SELECT b.day, b.source,
       code.lines(b.id) AS lines,
       (SELECT count(DISTINCT u.line) FROM code.unread u WHERE u.batch_id = b.id) AS with_problems
FROM inbox.batch b
ORDER BY b.day, b.source;
```
:::

:::solution code/99_grants.sql
```sql
-- Each deploy builds code and report again, so it also has to say again who may use them.
GRANT USAGE ON SCHEMA inbox, stock, code, report TO stock_loader;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA inbox TO stock_loader;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA stock TO stock_loader;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA inbox, stock TO stock_loader;
GRANT SELECT ON ALL TABLES IN SCHEMA code, report TO stock_loader;

-- The views in report call functions in code. The reader may run those, but not look into the views next to them.
GRANT USAGE ON SCHEMA code, report TO stock_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA report TO stock_reader;
```
:::

:::solution data/2026-12-07/advisories.csv
```text
advisory,package,fixed_in,severity,published
ADV-26-031,tinderssl,3.10.0,critical,2026-11-24
ADV-26-034,kilnweb,2.4.7,high,2026-12-01
ADV-26-036,lampreader,24.2,medium,2026-12-04
ADV-26-041,kilnweb,2.4.8,high,2026-12-07
```
:::

:::solution data/2026-12-07/software.csv
```text
hostname,package,version
ws-01,lampreader,24.2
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

:::solution expected.txt
```text
cinderstock, 2026-12-07

== news
 what  |  advisory  | severity | machine  
-------+------------+----------+----------
 fixed | ADV-26-036 | medium   | ws-01
 new   | ADV-26-041 | high     | srv-ci01
 new   | ADV-26-041 | high     | srv-db01
(3 rows)


== findings
  advisory  | severity |  machine  |  package   |  version   | fixed_in |    due     |   status   
------------+----------+-----------+------------+------------+----------+------------+------------
 ADV-26-031 | critical | srv-db01  | tinderssl  | 3.9.4      | 3.10.0   | 2026-12-01 | overdue
 ADV-26-031 | critical | srv-lab01 | tinderssl  | 3.10.0-rc2 | 3.10.0   | 2026-12-01 | can't tell
 ADV-26-031 | critical | sensor-77 | tinderssl  | 3.8.12     | 3.10.0   | 2026-12-31 | accepted
 ADV-26-034 | high     | srv-ci01  | kilnweb    | 2.4.5      | 2.4.7    | 2026-12-31 | open
 ADV-26-041 | high     | srv-ci01  | kilnweb    | 2.4.5      | 2.4.8    | 2027-01-06 | open
 ADV-26-041 | high     | srv-db01  | kilnweb    | 2.4.7      | 2.4.8    | 2027-01-06 | open
 ADV-26-036 | medium   | ws-02     | lampreader | 24.1       | 24.2     | 2027-03-04 | open
(7 rows)


== silent
 machine |   owner    | last_report 
---------+------------+-------------
 ws-07   | Hana Novak | 2026-12-02
(1 row)


== problems
    day     |  source   | line | field  |          value           
------------+-----------+------+--------+--------------------------
 2026-12-07 | agents    |    7 | serial | "Default string"
 2026-12-07 | agents    |    8 | serial | "To Be Filled By O.E.M."
 2026-12-07 | purchases |    5 | serial | "n/a"
 2026-12-07 | purchases |   10 | serial | "Default string"
 2026-12-07 | purchases |   11 | serial | "Default string"
(5 rows)


== questions
                 question                 |                  about                   
------------------------------------------+------------------------------------------
 a network card that several machines use | 00:50:b6:99:00:0d
 bought, but never seen                   | A-1006 (Warehouse)
 on the network, but not in the purchases | 10.20.0.40, a4:bb:6d:30:00:40
 on the network, but not in the purchases | sensor-77, 10.20.0.78, dc:a6:32:5e:77:4d
 on the network, but not in the purchases | srv-ci01, 10.20.0.9, a4:bb:6d:20:00:09
 on the network, but not in the purchases | srv-lab01, 10.20.0.10, a4:bb:6d:20:00:0a
(6 rows)
```
:::

:::solution stock
```bash
#!/usr/bin/env bash
# ./stock deploy | load data/2026-12-01 [--accept software] | nightly data/2026-12-01 report.txt | show machines | who 10.20.0.23 2026-12-01 | rebuild | test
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
    local day file source cols script='BEGIN; CALL code.only_me();'
    day=$(basename "$1")
    [[ $day =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || fail "the folder's name has to be a day, such as 2026-12-01"
    if [ "${2:-}" = --accept ]; then
        [[ ${3:-} =~ ^[a-z,]+$ ]] || fail "--accept needs the name of a source"
        script+=" SET LOCAL cinderstock.accept = '$3';"
    fi
    (
        cd "$1"
        for file in *.csv; do
            source=${file%.csv}
            cols=$(columns "$source") || fail "$1: nobody knows what $file is"
            script+=$'\n'$(copy_in "$source" "$day" "$cols")
        done
        script+=$'\n'"CALL code.night('$day'); COMMIT;"
        sql <<< "$script"
    ) || fail "nothing of $1 was loaded"
    echo "loaded $day"
}

# nightly DIR FILE: load, then write the report. It ends with 1 if something is overdue, and with 2 if the night failed.
nightly() {
    load "$1"
    local part
    {
        echo "cinderstock, $(basename "$1")"
        for part in news findings silent problems questions; do
            echo; echo "== $part"; sql -c "TABLE report.$part"
        done
    } > "$2.new"
    mv "$2.new" "$2"
    [ "$(sql -Atc "SELECT count(*) FROM report.findings WHERE status = 'overdue'")" = 0 ] || return 1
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
    load)   load "${2:?which folder?}" "${@:3}" ;;
    nightly) nightly "${2:?which folder?}" "${3:?which file for the report?}" ;;
    show)   show "${2:?which report?}" ;;
    who)    who "${2:?which address?}" "${3:?on which day?}" ;;
    rebuild) sql -c 'CALL code.rebuild()' ;;
    test)   run_tests ;;
    *)      fail "use deploy, load DIR, nightly DIR FILE, show REPORT, who IP DAY, rebuild or test" ;;
esac
```
:::

:::solution tables/005_roles.sql
```sql
-- One role that brings in the files, and one that reads the reports. Roles belong to the whole server,
-- so another database (the one for the tests, for example) may have made them already.
DO $$
BEGIN
    IF to_regrole('stock_loader') IS NULL THEN CREATE ROLE stock_loader NOLOGIN; END IF;
    IF to_regrole('stock_reader') IS NULL THEN CREATE ROLE stock_reader NOLOGIN; END IF;
END $$;
```
:::

:::solution tables/006_faster.sql
```sql
-- Which address does this card have? Found by measuring with 5,000 machines; see F1.5.
CREATE INDEX ON stock.address (mac);
```
:::

:::solution tests/test_night.sql
```sql
CREATE PROCEDURE test.night(night date, agents integer) LANGUAGE plpgsql AS $$
DECLARE
    lines text[] := ARRAY(SELECT format('SN%s m%s a4:00:00:00:00:%s', n, n, lpad(n::text, 2, '0')) FROM generate_series(1, agents) n);
BEGIN
    CALL test.agents(night, VARIADIC lines);
    CALL code.night(night);
END $$;

SET LOCAL cinderstock.accept = '';
CALL test.night('2026-12-01', 10);
CALL test.night('2026-12-02', 6);
SELECT test.same('40 percent less can happen', (SELECT count(*) FROM inbox.batch)::text, '2');
SELECT test.fails('half of the rest can''t', $$CALL test.night('2026-12-03', 3)$$, 'agents.csv has 3 lines, and last time it had 6');
SELECT test.fails('and a missing file can''t', $$INSERT INTO inbox.batch (source, day) VALUES ('purchases', '2026-12-03');
    CALL code.night('2026-12-03')$$, 'agents.csv is missing tonight');
SET LOCAL cinderstock.accept = 'agents';
CALL test.night('2026-12-03', 3);
SELECT test.same('unless somebody has looked', (SELECT max(day) FROM inbox.batch)::text, '2026-12-03');

CALL code.forget(1);
SELECT test.same('the old files are gone', (SELECT string_agg(day::text, ' ') FROM inbox.batch), '2026-12-02 2026-12-03');
SELECT test.same('and what we know isn''t', (SELECT count(*) FROM stock.state)::text, '10');
SELECT test.fails('so nobody can work it out again', 'CALL code.rebuild()', 'first nights');
```
:::

:::solution tests/test_roles.sql
```sql
GRANT USAGE ON SCHEMA test TO stock_loader, stock_reader;

SET ROLE stock_loader;
CALL test.agents('2026-12-01', 'AAA1 one a4:00:00:00:00:01');
CALL test.scan('2026-12-01', '10.20.0.1 a4:00:00:00:00:01');
CALL code.night('2026-12-01');
SELECT test.fails('the loader can''t change the design', 'DROP TABLE stock.state', 'must be owner');

SET ROLE stock_reader;
DO $$
DECLARE name text;
BEGIN
    FOR name IN SELECT relname FROM pg_class WHERE relnamespace = 'report'::regnamespace AND relkind = 'v' LOOP
        EXECUTE format('SELECT count(*) FROM report.%I', name);
        EXECUTE format('SELECT * FROM report.%I', name);
    END LOOP;
END $$;
SELECT test.same('a reader can ask who it was', (SELECT hostname FROM report.who_had('10.20.0.1', '2026-12-01')), 'one');
SELECT test.fails('but not read the tables', 'SELECT * FROM stock.machine', 'permission denied');
SELECT test.fails('and not write', $$CALL code.night('2026-12-02')$$, 'permission denied');
RESET ROLE;
```
:::

:::solution tests/tools.sql
```sql
CREATE SCHEMA test;

-- The worlds in the tests are so small that one machine more or less is half of them. test_night.sql turns the guard on again.
ALTER DATABASE cinderstock_test SET cinderstock.accept = 'agents,scan,software,advisories';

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

:::solution cut/2026-12-07/software.csv
```text
hostname,package,version
ws-01,lampreader,24.2
ws-02,lampreader,24.1
ws-03,lampreader,24.10
ws-12,lampreader,24.2
front-desk,lampreader,24.2
srv-db01,kilnweb,2.4.7
```
:::

These files are the same as the night before:

```bash
mkdir -p cut/2026-12-07
mkdir -p data/2026-12-07
cp data/2026-12-06/agents.csv data/2026-12-07/agents.csv
cp data/2026-12-06/exceptions.csv data/2026-12-07/exceptions.csv
cp data/2026-12-06/purchases.csv data/2026-12-07/purchases.csv
cp data/2026-12-06/scan.csv data/2026-12-07/scan.csv
cp data/2026-12-07/advisories.csv cut/2026-12-07/advisories.csv
cp data/2026-12-07/agents.csv cut/2026-12-07/agents.csv
cp data/2026-12-07/exceptions.csv cut/2026-12-07/exceptions.csv
cp data/2026-12-07/purchases.csv cut/2026-12-07/purchases.csv
cp data/2026-12-07/scan.csv cut/2026-12-07/scan.csv
```

## Self-check

> [!CHECK]
> - Why is a file that was cut off more dangerous than one that's missing?
> - With whose rights does a view read a table, and with whose does it run a function?
> - Why can a query be slow right after a load, and fast an hour later?
> - What do you have to keep so that you can lose the database?

## Checkpoint

That's level 1. You've built a database with about a thousand lines of SQL in clear parts: raw files, rules, history and reports. It has tests, it refuses what can't be true, and you know why it's fast.

Level 2 is about a database that never gets to rest: hundreds of clients at once, tables that change while they're in use, and a queue that may not lose anything.
