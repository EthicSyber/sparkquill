---
title: "F1.1: Three lists that disagree"
group: "Level 1: Solid (cinderstock)"
summary: Load messy CSV files into PostgreSQL without losing a line, turn text into real types, and list everything you couldn't read.
decks: [sql]
labs: [bash-basics, linux-pipes-and-text]
tags: [sql, postgresql]
---
## What you'll build

"How many computers do we have?" Ask three systems, and you get three answers. The purchase list has twelve lines. The agents that run on the computers report eight. The network scan finds twelve again, but not the same twelve.

**cinderstock** puts them together. By the end of this level it knows every machine, who had which address on which day, and which programs have a known hole. In this lesson it reads the three files, and it's honest about what it couldn't read:

```text
$ ./stock load data/2026-12-01
loaded 2026-12-01
$ ./stock show batches
    day     |  source   | lines | with_problems
------------+-----------+-------+---------------
 2026-12-01 | agents    |     8 |             2
 2026-12-01 | purchases |    12 |             4
 2026-12-01 | scan      |    12 |             1
(3 rows)
$ ./stock show problems
    day     |  source   | line |   field   |          value
------------+-----------+------+-----------+--------------------------
 2026-12-01 | agents    |    8 | serial    | "Default string"
 2026-12-01 | agents    |    9 | serial    | "To Be Filled By O.E.M."
 2026-12-01 | purchases |    5 | serial    | "n/a"
 2026-12-01 | purchases |    7 | bought_on | "04/03/2023"
 2026-12-01 | purchases |   10 | serial    | "Default string"
 2026-12-01 | purchases |   11 | serial    | "Default string"
 2026-12-01 | scan      |   11 | mac       | "(incomplete)"
(7 rows)
```

## What you'll learn

- An **inbox**: tables that take a file exactly as it is
- Turning text into real types, with "I can't read this" as an allowed answer
- Tables that stay, and code that's built again with every deploy
- One command for everything, and tests that need no extra tools

You need PostgreSQL 16 or newer, `psql` and `bash`. [S0](/tracks/sql-foundations/s00-setup) shows how to install them; on Windows, use WSL. All output here comes from PostgreSQL 19.

## The plan

```text
data/2026-12-01/*.csv  ->  inbox          ->  code                  ->  report
what we were told          the same, as text   real types and rules      answers for people
```

Each box is a **schema**, a folder for tables and views inside the database. `inbox` has tables. `code` and `report` have only functions and views. The next lesson adds `stock`, for what we've concluded.

The rule behind it: **what we were told and what we think of it are never in the same place.** If one of your rules turns out to be wrong in March, the inbox still has what the files said, and you can work everything out again.

## Break it: straight into the right types

The obvious way is a table with the right types, and then `\copy`:

```sql
CREATE TEMP TABLE purchase (asset_tag text, serial text, model text, bought_on date, owner text);
\copy purchase FROM 'data/2026-12-01/purchases.csv' WITH (FORMAT csv, HEADER)
SELECT count(*) FROM purchase;
```

```text
 count
-------
    12
(1 row)
```

It worked! Twelve lines, and no error. Now look at line 7 of the file, where the date is `04/03/2023`:

```sql
CREATE TEMP TABLE purchase (asset_tag text, serial text, model text, bought_on date, owner text);
\copy purchase FROM 'data/2026-12-01/purchases.csv' WITH (FORMAT csv, HEADER)
SELECT asset_tag, bought_on FROM purchase WHERE asset_tag = 'A-1006';
SET datestyle = 'ISO, DMY';
TRUNCATE purchase;
\copy purchase FROM 'data/2026-12-01/purchases.csv' WITH (FORMAT csv, HEADER)
SELECT asset_tag, bought_on FROM purchase WHERE asset_tag = 'A-1006';
```

```text
 asset_tag | bought_on
-----------+------------
 A-1006    | 2023-04-03
(1 row)

 asset_tag | bought_on
-----------+------------
 A-1006    | 2023-03-04
(1 row)
```

The third of April, or the fourth of March? PostgreSQL decides by a setting of the server. The same file gives two different answers on two computers, and neither gives you a warning.

And when something can't be read at all, you lose everything. This is the scan:

```sql
CREATE TEMP TABLE scan (ip inet, mac macaddr, name text);
\copy scan FROM 'data/2026-12-01/scan.csv' WITH (FORMAT csv, HEADER)
SELECT count(*) FROM scan;
```

```text
ERROR:  invalid input syntax for type macaddr: "(incomplete)"
CONTEXT:  COPY scan, line 11, column mac: "(incomplete)"
 count
-------
     0
(1 row)
```

One device didn't answer in time, and because of it eleven good lines are gone. So we have both kinds of failure: too strict, and too trusting.

## Step 1: an inbox that refuses nothing

```sql
CREATE SCHEMA inbox;

CREATE TABLE inbox.batch (
    id        integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source    text        NOT NULL CHECK (source IN ('purchases', 'agents', 'scan')),
    day       date        NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (source, day)
);

CREATE TABLE inbox.purchases (
    batch_id  integer NOT NULL REFERENCES inbox.batch ON DELETE CASCADE,
    line      integer NOT NULL,
    asset_tag text, serial text, model text, bought_on text, owner text,
    PRIMARY KEY (batch_id, line)
);
```

Every column of the file is `text`, because any line fits into text. There's one table for each kind of file, and one more table, `batch`, that says which file a line came from and for which day.

- `UNIQUE (source, day)` means the same night can't be loaded twice.
- `line` is the line number in the file. When something's wrong, you can say "line 7 of purchases.csv", and somebody can look.
- `ON DELETE CASCADE` means that a batch and its lines go together.

## Step 2: from text to types

One small function for each kind of value. All of them keep the same promise: **NULL for what they can't read, and never an error.**

```sql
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
```

The serial number has a trap that everybody meets once. Cheap boards leave the factory without one, and then the BIOS says `Default string` or `To be filled by O.E.M.`. If you believe it, three machines in our files are "the same". You'll meet that again in the next lesson.

For a date, we accept only one way to write it:

```sql
CREATE FUNCTION code.day(t text) RETURNS date LANGUAGE plpgsql STABLE AS $$
BEGIN
    IF btrim(t) ~ '^\d{4}-\d\d-\d\d$' AND pg_input_is_valid(t, 'date') THEN RETURN t::date; END IF;
    RETURN NULL;
END $$;
```

`pg_input_is_valid` is new in PostgreSQL 16. It asks "could this be a date?" without raising an error. The pattern in front of it is what refuses `04/03/2023`: PostgreSQL would accept it, but we don't know what it means. **No answer is better than one that's right half of the time.**

### Break it: the CASE that didn't protect

Why is this one in PL/pgSQL, when the others are plain SQL? Here's the function for MAC addresses in plain SQL, as you'd write it first:

```sql
\pset null 'NULL'
CREATE FUNCTION pg_temp.mac(t text) RETURNS macaddr LANGUAGE sql STABLE AS $$
    SELECT CASE WHEN pg_input_is_valid(t, 'macaddr') THEN t::macaddr END
$$;
SELECT line, mac, pg_temp.mac(mac) AS read FROM inbox.scan WHERE line >= 11;
SELECT pg_temp.mac('(incomplete)');
```

```text
 line |        mac        |       read
------+-------------------+-------------------
   11 | (incomplete)      | NULL
   12 | 02:11:32:5e:77:01 | 02:11:32:5e:77:01
   13 | dc:a6:32:5e:77:4d | dc:a6:32:5e:77:4d
(3 rows)

ERROR:  invalid input syntax for type macaddr: "(incomplete)"
CONTEXT:  SQL function "mac" during inlining
```

The first query works. The second fails, although the `CASE` asks first! PostgreSQL copies a simple SQL function into the query that calls it, and works out constant parts **before** the query runs. `'(incomplete)'::macaddr` is a constant now, so it's converted early, whatever the `CASE` says.

With data from a table you'd never have seen this. A test with a fixed value found it. In PL/pgSQL, an `IF` really decides what runs.

## Step 3: views that show the clean side

```sql
CREATE VIEW code.purchases AS
SELECT batch_id, line, code.word(asset_tag) AS asset_tag, code.serial(serial) AS serial,
       code.word(model) AS model, code.day(bought_on) AS bought_on, code.word(owner) AS owner
FROM inbox.purchases;
```

A view stores nothing. It runs the functions each time somebody asks. If you teach `code.serial` a new filler tomorrow, every line of every file that was ever loaded is read the new way.

> [!NOTE]
> That costs some time with every query. For now it's nothing. In F1.5 we'll measure it with 5,000 machines, and find out where it does matter.

## Step 4: nothing disappears quietly

A value that turned into NULL is a loss, and somebody has to be told. `code.unread` puts the text and the clean value next to each other:

```sql
CREATE VIEW code.unread AS
SELECT r.batch_id, r.line, p.field, p.value
FROM inbox.purchases r JOIN code.purchases c USING (batch_id, line)
CROSS JOIN LATERAL (VALUES
    ('serial',    r.serial,    c.serial IS NULL),
    ('bought_on', r.bought_on, c.bought_on IS NULL)) AS p (field, value, lost)
WHERE p.lost
```

`CROSS JOIN LATERAL (VALUES ...)` turns one row into several, one for each field that we check. `lost` says whether we got anything out of it. A field that must be there counts as lost when it's empty, too.

There's a big difference between "12 lines loaded" and "12 lines loaded, and 4 of them have a problem". The first one makes people trust numbers that they shouldn't.

## Step 5: tables stay, code is replaced

`./stock deploy` treats two folders in two ways:

| Folder | What's in it | What a deploy does |
|---|---|---|
| `tables/` | things that hold data | runs each file **once**, and remembers it in `public.deployed` |
| `code/` | functions and views | throws **all** of it away and builds it again |

```sql
-- Everything in these two schemas is built again by each deploy. Tables never go in here.
DROP SCHEMA IF EXISTS code, report CASCADE;
CREATE SCHEMA code;
CREATE SCHEMA report;
```

Data can't be thrown away, so tables change in small numbered steps. But a view holds nothing. You just edit the file, and what's in the database is always exactly what's in the folder. A view that somebody deleted from the folder is gone from the database too.

```bash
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
```

`--single-transaction` puts all the files into one transaction. If the last view has a typing mistake, the old ones come back, and people who are reading reports notice nothing.

> [!PITFALL]
> `DROP SCHEMA ... CASCADE` also drops whatever depends on the things in it. An index on `code.serial(serial)` would vanish with every deploy, without a word. So nothing in `tables/` may use anything from `code/`.

## Step 6: loading a night

```bash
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
```

- `HEADER match` compares the first line of the file with our column names. If somebody swaps two columns in the export, the load stops, and owners don't end up as models.
- The identity column counts the lines. It starts with 2, because line 1 is the header.
- `load` puts all files of a night between one `BEGIN` and one `COMMIT`. You get the whole night or nothing.

```text
$ ./stock load data/2026-12-01
ERROR:  duplicate key value violates unique constraint "batch_source_day_key"
DETAIL:  Key (source, day)=(agents, 2026-12-01) already exists.
```

Loading it again is refused, by the `UNIQUE` from step 1.

## Step 7: tests

A test needs two things: a place where it can't break anything, and a way to say what's expected. The first is a second database, `cinderstock_test`, made new for each run. The second is seven lines:

```sql
CREATE SCHEMA test;

CREATE FUNCTION test.same(what text, got text, want text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    IF got IS DISTINCT FROM want THEN
        RAISE EXCEPTION '%: got %, want %', what, coalesce(got, 'NULL'), coalesce(want, 'NULL');
    END IF;
END $$;
```

A test is then one line, and it reads like a sentence:

```sql
SELECT test.same('a date with two meanings', code.day('04/03/2023')::text, NULL);
```

`IS DISTINCT FROM` matters here. With `<>`, a comparison with NULL gives NULL, the `IF` doesn't run, and a test that expects NULL would pass whatever happens.

Each file runs inside `BEGIN` and `ROLLBACK`, so no test sees what another one left behind.

```text
$ ./stock test
ok   tests/test_clean.sql
ok   tests/test_inbox.sql
```

## Practice

**1.** The agents write `Windows 11`, and one day `windows 11 `. Where do you repair that, and what happens to the lines that are already loaded?

:::answer
In a function in `code/`, used by the view `code.agents`. The inbox keeps what the file said. After `./stock deploy`, the old lines are read the new way too, because the view does its work each time it's asked.
:::

**2.** Write a query that shows which filler values pretend to be serial numbers, and how often. It should also find ones that `code.serial` doesn't know yet.

:::hint
A real serial number belongs to one machine. What does a filler do?
:::

:::solution
```sql
SELECT upper(btrim(serial)) AS serial, count(*), count(DISTINCT hostname) AS machines
FROM inbox.agents a JOIN inbox.batch b ON b.id = a.batch_id
WHERE b.day = '2026-12-01'
GROUP BY 1 HAVING count(DISTINCT hostname) > 1
UNION ALL
SELECT upper(btrim(serial)), count(*), count(DISTINCT asset_tag)
FROM inbox.purchases GROUP BY 1 HAVING count(DISTINCT asset_tag) > 1;
```

```text
     serial     | count | machines
----------------+-------+----------
 5CD4211HJK     |     2 |        2
 DEFAULT STRING |     2 |        2
(2 rows)
```

`Default string` is a filler. `5CD4211HJK` is a real one that got two asset tags, and that's a mistake in the purchase list. No rule can tell those two apart, so the query only finds candidates, and a person decides.
:::

**3.** Someone sends a file in which a field in line 3 contains a line break, inside quotes. What happens to `line`?

:::answer
CSV allows that, and `\copy` reads it correctly as one row. But our counter counts rows, not lines, so from there on it's one too low. For finding the place it's still close enough. If it ever isn't, call the column `row` and be honest about it.
:::

## The files

Make a folder `cinderstock` with `tables`, `code`, `tests` and `data/2026-12-01` in it. Run `chmod +x stock` once.

:::solution code/00_schemas.sql
```sql
-- Everything in these two schemas is built again by each deploy. Tables never go in here.
DROP SCHEMA IF EXISTS code, report CASCADE;
CREATE SCHEMA code;
CREATE SCHEMA report;
```
:::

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
WHERE p.lost;

-- The ones of the last night.
CREATE VIEW report.problems AS
SELECT b.day, b.source, u.line, u.field, coalesce('"' || u.value || '"', '(empty)') AS value
FROM code.unread u JOIN inbox.batch b ON b.id = u.batch_id
WHERE b.day = (SELECT max(day) FROM inbox.batch)
ORDER BY b.day, b.source, u.line, u.field;
```
:::

:::solution code/90_overview.sql
```sql
CREATE VIEW report.batches AS
SELECT b.day, b.source,
       (SELECT count(*) FROM inbox.purchases p WHERE p.batch_id = b.id)
     + (SELECT count(*) FROM inbox.agents a WHERE a.batch_id = b.id)
     + (SELECT count(*) FROM inbox.scan s WHERE s.batch_id = b.id) AS lines,
       (SELECT count(DISTINCT u.line) FROM code.unread u WHERE u.batch_id = b.id) AS with_problems
FROM inbox.batch b
ORDER BY b.day, b.source;
```
:::

:::solution data/2026-12-01/agents.csv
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
```
:::

:::solution data/2026-12-01/purchases.csv
```text
asset_tag,serial,model,bought_on,owner
A-1001,PF3K9Q1A,Laptop 14,2024-03-11,Farah Aziz
A-1002,pf3k9q2b,Laptop 14,2024-03-11,Kai Lindqvist
A-1003, PF4M2C7D,Laptop 13 Slim,2025-02-03,Mira Osei
A-1004,n/a,Desktop Mini,2023-09-18,Reception
A-1005,7XK2M13,Desktop Mini,2023-09-18,Reception
A-1006,7XK2M14,Desktop Mini,04/03/2023,Warehouse
A-1007,5CD4211HJK,Laptop 14,2022-06-30,Hana Novak
A-1008,9JT4M83,Rack Server 1U,2025-06-02,IT
A-1009,Default string,Custom build,2024-11-20,IT
A-1010,Default string,Custom build,2024-11-20,IT
A-1011,5CD4211HJK,Laptop 14,2022-06-30,Hana Novak
A-1012,LR0B7T2X,Laptop 14,2026-08-24,Tom Avery
```
:::

:::solution data/2026-12-01/scan.csv
```text
ip,mac,name
10.20.0.21,a4:bb:6d:10:00:01,ws-01
10.20.0.22,00:50:b6:99:00:0d,ws-02
10.20.0.23,a4:bb:6d:10:00:03,ws-03
10.20.0.25,a4:bb:6d:10:00:05,front-desk
10.20.0.27,a4:bb:6d:10:00:07,ws-07
10.20.0.8,a4:bb:6d:20:00:08,srv-db01
10.20.0.9,a4:bb:6d:20:00:09,srv-build01
10.20.0.10,a4:bb:6d:20:00:0a,srv-lab01
10.20.0.40,a4:bb:6d:30:00:40,printer-1
10.20.0.61,(incomplete),
10.20.0.77,02:11:32:5e:77:01,
10.20.0.78,dc:a6:32:5e:77:4d,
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
    script+=$'\n'$'COMMIT;'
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

:::solution tables/001_inbox.sql
```sql
-- What the files said, word for word. Everything is text, so nothing can be refused here.
CREATE SCHEMA inbox;

CREATE TABLE inbox.batch (
    id        integer     GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source    text        NOT NULL CHECK (source IN ('purchases', 'agents', 'scan')),
    day       date        NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (source, day)
);

CREATE TABLE inbox.purchases (
    batch_id  integer NOT NULL REFERENCES inbox.batch ON DELETE CASCADE,
    line      integer NOT NULL,
    asset_tag text, serial text, model text, bought_on text, owner text,
    PRIMARY KEY (batch_id, line)
);

CREATE TABLE inbox.agents (
    batch_id  integer NOT NULL REFERENCES inbox.batch ON DELETE CASCADE,
    line      integer NOT NULL,
    serial    text, hostname text, os text, os_version text, macs text,
    PRIMARY KEY (batch_id, line)
);

CREATE TABLE inbox.scan (
    batch_id  integer NOT NULL REFERENCES inbox.batch ON DELETE CASCADE,
    line      integer NOT NULL,
    ip        text, mac text, name text,
    PRIMARY KEY (batch_id, line)
);
```
:::

:::solution tests/test_clean.sql
```sql
SELECT test.same('a serial is trimmed and in capitals', code.serial(' pf4m2c7d'), 'PF4M2C7D');
SELECT test.same('a filler is no serial', code.serial('To be filled by O.E.M.'), NULL);
SELECT test.same('a name loses its domain', code.hostname('WS-01.example.net'), 'ws-01');
SELECT test.same('three ways to write a MAC address',
    (SELECT count(DISTINCT code.mac(m)) FROM unnest(ARRAY['A4-BB-6D-10-00-05', 'a4bb.6d10.0005', 'a4:bb:6d:10:00:05']) m)::text, '1');
SELECT test.same('a good date', code.day('2024-02-29')::text, '2024-02-29');
SELECT test.same('a day that never was', code.day('2025-02-29')::text, NULL);
SELECT test.same('a date with two meanings', code.day('04/03/2023')::text, NULL);
SELECT test.same('not an address', code.ip('10.20.0.300')::text, NULL);
SELECT test.same('nothing at all', code.macs(NULL)::text, '{}');
```
:::

:::solution tests/test_inbox.sql
```sql
INSERT INTO inbox.batch (source, day) VALUES ('scan', '2026-12-01');
INSERT INTO inbox.scan (batch_id, line, ip, mac) VALUES
    (currval('inbox.batch_id_seq'), 2, '10.20.0.5', 'a4:bb:6d:10:00:05'),
    (currval('inbox.batch_id_seq'), 3, '10.20.0.300', '(incomplete)'),
    (currval('inbox.batch_id_seq'), 4, '10.20.0.7', NULL);

SELECT test.same('no line disappears', (SELECT count(*) FROM code.scan)::text, '3');
SELECT test.same('every value we lose is reported',
    (SELECT string_agg(line || ' ' || field || ' ' || value, ', ') FROM report.problems),
    '3 ip "10.20.0.300", 3 mac "(incomplete)", 4 mac (empty)');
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
```
:::

If your server needs a name and a password, set `PGHOST`, `PGUSER` and `PGPASSWORD`, as [S0](/tracks/sql-foundations/s00-setup) shows.

## Self-check

> [!CHECK]
> - Why is every column in `inbox` text?
> - What's the difference between how `tables/` and `code/` are deployed, and why?
> - Why is `04/03/2023` refused, although PostgreSQL can read it?
> - When does a `CASE` not protect you from an error?

## Checkpoint

You have three files in the database, word for word, and next to them a clean view of each. But a line isn't a machine. Next: [F1.2: One machine, many names](/tracks/databases-full-scale/f1-2-same-machine).
