---
title: "F4.1: A total that's always right"
group: "Level 4: Expert (coalcount)"
summary: Keep totals ready for reading with triggers that see whole commands, and find out why "read, add, write" loses sales.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

A shop has 300,000 sales, and its front page shows how much each product has sold. Adding that up takes a moment. Reading it from a table where it's already done takes nothing:

```sql
\timing on
SELECT product, sum(money) FROM shop.sale GROUP BY product ORDER BY sum(money) DESC LIMIT 1;
SELECT product, money FROM report.product ORDER BY money DESC LIMIT 1;
```

```text
 product |    sum
---------+------------
       1 | 5885175.48
(1 row)

Time: 28.121 ms
 product |   money
---------+------------
       1 | 5885175.48
(1 row)

Time: 0.965 ms
```

The hard part is that the second answer has to be the same as the first one. Not since last night, not nearly, but at every moment, while many people buy, correct and take back.

In this level you build **coalcount**, which does that. The more of it you build, the more ways you'll find to be wrong. At the end, a machine tries out every order in which things can happen.

## What you'll learn

- Triggers that see all rows of a command at once
- `INSERT ... ON CONFLICT DO UPDATE` as the safe way to add
- What happens when two people read, add and write at the same time
- A view that proves your totals, or shows you where they're wrong

You need PostgreSQL 16 or newer, `psql`, `pgbench` (it comes with the PostgreSQL server) and `bash`. From F4.5 on, also Python 3.11 or newer. You should know what a transaction is, from [S10](/tracks/sql-foundations/s10-ledger). The output comes from PostgreSQL 19, and the project is tested on 16 to 19.

## Step 1: the tables

```sql
CREATE SCHEMA shop;

CREATE TABLE shop.product (
    id       integer PRIMARY KEY,
    category text    NOT NULL
);
CREATE TABLE shop.sale (
    id      bigint        GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product integer       NOT NULL REFERENCES shop.product,
    qty     integer       NOT NULL CHECK (qty > 0),
    money   numeric(10,2) NOT NULL,
    at      timestamptz   NOT NULL DEFAULT now()
);
CREATE INDEX sale_product ON shop.sale (product);

-- What you'd get by adding up all sales of a product, ready to be read.
CREATE SCHEMA total;
CREATE TABLE total.product (
    product integer PRIMARY KEY,
    sales   bigint  NOT NULL,
    qty     bigint  NOT NULL,
    money   numeric NOT NULL
);
```

`total.product` isn't new information. All of it could be worked out from `shop.sale`. That's what makes it dangerous: now the same fact is stored twice, and the two can disagree.

## Step 2: what has a command changed?

Don't think about totals yet. Think about **changes**. Three sales of coal are "+3 sales, +5 pieces, +40.00". A sale that's taken back is the same with a minus. And a correction is both: the old row doesn't count any more, and the new one does.

```sql
-- Called once for each command, however many rows it has changed. What the command did to each product comes first.
-- An UPDATE does two things at once: the old rows don't count any more, and the new ones do.
CREATE FUNCTION code.count_sales() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    changes total.product[];
BEGIN
    CASE TG_OP
        WHEN 'INSERT' THEN
            changes := ARRAY(SELECT (product, count(*), sum(qty), sum(money))::total.product FROM now GROUP BY product);
        WHEN 'DELETE' THEN
            changes := ARRAY(SELECT (product, -count(*), -sum(qty), -sum(money))::total.product FROM was GROUP BY product);
        WHEN 'UPDATE' THEN
            changes := ARRAY(
                SELECT (product, sum(n), sum(qty), sum(money))::total.product
                FROM (SELECT product, 1 AS n, qty, money FROM now UNION ALL SELECT product, -1, -qty, -money FROM was) c
                GROUP BY product HAVING (sum(n), sum(qty), sum(money)) <> (0, 0, 0));
    END CASE;
    PERFORM code.add(changes);
    RETURN NULL;
END $$;
```

This trigger doesn't run for each row. It runs once for each **command**, and `was` and `now` are tables with all rows that the command has changed. They're called transition tables:

```sql
CREATE TRIGGER came  AFTER INSERT ON shop.sale REFERENCING NEW TABLE AS now FOR EACH STATEMENT EXECUTE FUNCTION code.count_sales();
CREATE TRIGGER went  AFTER DELETE ON shop.sale REFERENCING OLD TABLE AS was FOR EACH STATEMENT EXECUTE FUNCTION code.count_sales();
CREATE TRIGGER fixed AFTER UPDATE ON shop.sale REFERENCING OLD TABLE AS was NEW TABLE AS now FOR EACH STATEMENT EXECUTE FUNCTION code.count_sales();
```

If somebody loads 300,000 sales with one `INSERT`, a trigger for each row would change the totals 300,000 times. This one does it once for each product.

> [!NOTE]
> `HAVING (...) <> (0, 0, 0)` leaves out products where nothing has changed. If you only correct the time of a sale, no total is touched at all.

## Step 3: add it

```sql
-- Add changes to the totals. The rows are always taken in the same order, so two commands never wait for each other in a circle.
CREATE FUNCTION code.add(changes total.product[]) RETURNS void LANGUAGE sql AS $$
    INSERT INTO total.product AS t
    SELECT * FROM unnest(changes) ORDER BY product
    ON CONFLICT (product) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money)
$$;
```

Look at the last line. It doesn't say "set the money to 1,240". It says "add 40 to whatever is there". `ON CONFLICT DO UPDATE` locks the row first, and only then reads what's in it. If somebody else has just changed the same product, we wait until they're done, and then add to **their** result.

`ORDER BY product` looks useless, but it isn't. Suppose one command changes coal and then lamps, and another one changes lamps and then coal. Each has what the other one needs, and both wait forever. That's a **deadlock**. If everybody takes the rows in the same order, it can't happen.

> [!PITFALL]
> It's tempting to put `CHECK (sales >= 0)` on the table of totals. I did, and the first `DELETE` failed. PostgreSQL checks the row that you want to **insert**, with its `-1`, before it finds out that there's a row to update. So there's no `CHECK` here, and the next step does more than it could.

## Step 4: prove it

```sql
-- Every difference between what's stored and what's true. This has to be empty at any moment.
CREATE VIEW report.drift AS
SELECT 'product' AS total, product::text AS key, s.sales AS stored, t.sales AS truth, s.money AS stored_money, t.money AS true_money
FROM report.product s
FULL JOIN (SELECT product, count(*) AS sales, sum(qty) AS qty, sum(money) AS money FROM shop.sale GROUP BY product) t USING (product)
WHERE (s.sales, s.qty, s.money) IS DISTINCT FROM (t.sales, t.qty, t.money);
```

`FULL JOIN` finds both kinds of mistakes: totals for sales that don't exist, and sales without a total. `./count drift` asks this view and ends with an error if there's anything in it. You'll run it hundreds of times in this level.

## Break it: read, add, write

Most people would write `code.add` in another way at first. It's in `bench/naive.sql`:

```sql
-- The way that you'd write first: read the total, add to it, write it back.
CREATE OR REPLACE FUNCTION code.add(changes total.product[]) RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    c   total.product;
    old total.product;
BEGIN
    FOREACH c IN ARRAY changes LOOP
        SELECT * INTO old FROM total.product WHERE product = c.product;
        IF FOUND THEN
            UPDATE total.product SET sales = old.sales + c.sales, qty = old.qty + c.qty, money = old.money + c.money WHERE product = c.product;
        ELSE
            INSERT INTO total.product VALUES (c.*);
        END IF;
    END LOOP;
END $$;
```

It passes all tests of this lesson. Now let eight people buy for three seconds, first with our version and then with this one. `pgbench` runs a small script again and again on several connections:

```sql
\set product random(1, 5)
INSERT INTO shop.sale (product, qty, money) VALUES (:product, 1, 9.50);
```
```text
$ pgbench -n -c 8 -j 4 -T 3 -f bench/sell.sql | grep processed
number of transactions actually processed: 22657
$ ./count drift
no drift
$ psql -X -q -f bench/naive.sql
$ pgbench -n -c 8 -j 4 -T 3 -f bench/sell.sql | grep processed
number of transactions actually processed: 21125
$ ./count drift
  total  | key | stored | truth | stored_money | true_money
---------+-----+--------+-------+--------------+------------
 product | 1   |  48043 | 49804 |   5952416.48 | 5969145.98
 product | 2   |  24981 | 26806 |   1311407.26 | 1328744.76
 product | 3   |  17897 | 19657 |   1403550.47 | 1420270.47
 product | 4   |  15154 | 16873 |    908033.79 |  924364.29
 product | 5   |  14017 | 15770 |    241229.50 |  257883.00
(5 rows)
```

Thousands of sales are missing in the totals, and nobody got an error. Here's how it happens:

```text
Ada:   reads 100
Ben:   reads 100
Ada:   writes 110, COMMIT
Ben:   writes 105, COMMIT
```

Ada's 10 are gone. This is called a **lost update**. The test couldn't find it, because a test is one person who does one thing after the other. So remember: **a correct function and a test that passes don't say anything about two people at the same time.**


`./count deploy` puts the right function back, but the numbers stay wrong until somebody works them out again. In F4.6 you'll build a way to do that while the shop is open. For now, `./count make` begins again.

## Practice

**1.** The shop also wants the **largest** sale of each product in this table. `INSERT` is easy, with `greatest(t.largest, excluded.largest)`. What about `DELETE`?

:::answer
If the largest sale is taken back, the total doesn't know the second largest. You'd have to look at all sales of this product again. Counts and sums can be added and taken away, and a maximum can only be added. That's why there's no maximum in this level's totals.
:::

**2.** Then find another way to get the largest sale of a product quickly.

:::hint
Which index would let PostgreSQL go directly to the right row?
:::

:::solution
```sql
CREATE INDEX sale_largest ON shop.sale (product, money DESC);
\timing on
SELECT p.id, (SELECT money FROM shop.sale s WHERE s.product = p.id ORDER BY money DESC LIMIT 1) AS largest FROM shop.product p WHERE id <= 4 ORDER BY id;
```

```text
 id | largest
----+---------
  1 |  215.07
  2 |  103.77
  3 |  182.73
  4 |  154.41
(4 rows)

Time: 1.473 ms
```

An index is also something that's worked out from the table and always kept right, and PostgreSQL does it for you. Always ask first whether an index is enough, before you build your own totals.
:::

**3.** In [level 1](/tracks/sql-full-scale/f1-5-totals) you made totals with a materialized view. When would you still do that?

:::answer
Whenever it's fine if the numbers are a few minutes old. `REFRESH` works everything out again, so it can't drift away slowly, and there's hardly any code that could be wrong. The totals of this level are for numbers that have to be right **now**: how many are left in stock, how much is on an account, who's over the limit.
:::

## The files

Make a folder `coalcount` with `tables`, `code`, `tests`, `make` and `bench` in it. Run `chmod +x count` once.

:::solution bench/naive.sql
```sql
-- The way that you'd write first: read the total, add to it, write it back.
CREATE OR REPLACE FUNCTION code.add(changes total.product[]) RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    c   total.product;
    old total.product;
BEGIN
    FOREACH c IN ARRAY changes LOOP
        SELECT * INTO old FROM total.product WHERE product = c.product;
        IF FOUND THEN
            UPDATE total.product SET sales = old.sales + c.sales, qty = old.qty + c.qty, money = old.money + c.money WHERE product = c.product;
        ELSE
            INSERT INTO total.product VALUES (c.*);
        END IF;
    END LOOP;
END $$;
```
:::

:::solution bench/sell.sql
```sql
\set product random(1, 5)
INSERT INTO shop.sale (product, qty, money) VALUES (:product, 1, 9.50);
```
:::

:::solution code/00_schemas.sql
```sql
-- Everything in these two schemas is built again by each deploy, the triggers too. Tables never go in here.
DROP SCHEMA IF EXISTS code, report CASCADE;
CREATE SCHEMA code;
CREATE SCHEMA report;
```
:::

:::solution code/05_add.sql
```sql
-- Add changes to the totals. The rows are always taken in the same order, so two commands never wait for each other in a circle.
CREATE FUNCTION code.add(changes total.product[]) RETURNS void LANGUAGE sql AS $$
    INSERT INTO total.product AS t
    SELECT * FROM unnest(changes) ORDER BY product
    ON CONFLICT (product) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money)
$$;
```
:::

:::solution code/10_count.sql
```sql
-- Called once for each command, however many rows it has changed. What the command did to each product comes first.
-- An UPDATE does two things at once: the old rows don't count any more, and the new ones do.
CREATE FUNCTION code.count_sales() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    changes total.product[];
BEGIN
    CASE TG_OP
        WHEN 'INSERT' THEN
            changes := ARRAY(SELECT (product, count(*), sum(qty), sum(money))::total.product FROM now GROUP BY product);
        WHEN 'DELETE' THEN
            changes := ARRAY(SELECT (product, -count(*), -sum(qty), -sum(money))::total.product FROM was GROUP BY product);
        WHEN 'UPDATE' THEN
            changes := ARRAY(
                SELECT (product, sum(n), sum(qty), sum(money))::total.product
                FROM (SELECT product, 1 AS n, qty, money FROM now UNION ALL SELECT product, -1, -qty, -money FROM was) c
                GROUP BY product HAVING (sum(n), sum(qty), sum(money)) <> (0, 0, 0));
    END CASE;
    PERFORM code.add(changes);
    RETURN NULL;
END $$;

CREATE TRIGGER came  AFTER INSERT ON shop.sale REFERENCING NEW TABLE AS now FOR EACH STATEMENT EXECUTE FUNCTION code.count_sales();
CREATE TRIGGER went  AFTER DELETE ON shop.sale REFERENCING OLD TABLE AS was FOR EACH STATEMENT EXECUTE FUNCTION code.count_sales();
CREATE TRIGGER fixed AFTER UPDATE ON shop.sale REFERENCING OLD TABLE AS was NEW TABLE AS now FOR EACH STATEMENT EXECUTE FUNCTION code.count_sales();

-- TRUNCATE has no rows to show, and it doesn't get along with other writers. So it isn't allowed here.
CREATE FUNCTION code.no_truncate() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'use DELETE, so that the totals notice it';
END $$;
CREATE TRIGGER emptied BEFORE TRUNCATE ON shop.sale FOR EACH STATEMENT EXECUTE FUNCTION code.no_truncate();
```
:::

:::solution code/50_reports.sql
```sql
-- A product whose last sale was taken back has a row of zeros. It stays in the table, and nobody needs to see it.
CREATE VIEW report.product AS SELECT * FROM total.product WHERE sales > 0;

-- Every difference between what's stored and what's true. This has to be empty at any moment.
CREATE VIEW report.drift AS
SELECT 'product' AS total, product::text AS key, s.sales AS stored, t.sales AS truth, s.money AS stored_money, t.money AS true_money
FROM report.product s
FULL JOIN (SELECT product, count(*) AS sales, sum(qty) AS qty, sum(money) AS money FROM shop.sale GROUP BY product) t USING (product)
WHERE (s.sales, s.qty, s.money) IS DISTINCT FROM (t.sales, t.qty, t.money);
```
:::

:::solution count
```bash
#!/usr/bin/env bash
# ./count deploy | make | show product | drift | test
set -euo pipefail
cd "$(dirname "$0")"
export PGDATABASE=${PGDATABASE:-coalcount} PGOPTIONS='-c client_min_messages=warning'

sql() { psql -X -q -v ON_ERROR_STOP=1 "$@"; }
fail() { echo "count: $*" >&2; exit 2; }

# tables/ holds data, so each file runs once. code/ holds only functions, views and triggers, so it's all built again.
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

show() {
    [[ $1 =~ ^[a-z_]+$ ]] || fail "that's not a report"
    sql -c "SELECT * FROM report.$1 ORDER BY money DESC LIMIT ${2:-10}"
}

# Compare all totals with the truth. It ends with 1 if there's a difference.
drift() {
    local n
    n=$(sql -Atc 'SELECT count(*) FROM report.drift')
    if [ "$n" = 0 ]; then echo "no drift"; else sql -c 'SELECT * FROM report.drift ORDER BY total, key LIMIT 10'; return 1; fi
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
    make)   sql -At -f make/shop.sql ;;
    show)   show "${2:?which report?}" "${3:-}" ;;
    drift)  drift ;;
    test)   run_tests ;;
    *)      fail "use deploy, make, show REPORT, drift or test" ;;
esac
```
:::

:::solution make/shop.sql
```sql
-- An invented shop: 200 products and 300,000 sales. All "chance" is md5, so everybody gets the same ones.
\set ON_ERROR_STOP on
CREATE FUNCTION pg_temp.pick(what text, n integer) RETURNS integer LANGUAGE sql IMMUTABLE AS $$
    SELECT ('x' || substr(md5(what), 1, 7))::bit(28)::int % n
$$;
BEGIN;
DELETE FROM shop.sale;
DELETE FROM shop.product;
ALTER TABLE shop.sale ALTER COLUMN id RESTART;
INSERT INTO shop.product SELECT i, (ARRAY['coal', 'wood', 'stoves', 'lamps', 'tools', 'matches', 'gloves', 'books'])[1 + pg_temp.pick('category' || i, 8)]
FROM generate_series(1, 200) AS i;
INSERT INTO shop.sale (product, qty, money, at)
SELECT p, q, q * (1 + pg_temp.pick('price' || p, 9000) / 100.0), '2026-10-01 00:00+00'::timestamptz + i * interval '26 seconds'
FROM (SELECT i, 1 + (200 * power(pg_temp.pick('product' || i, 100000) / 100000.0, 3))::int % 200 AS p, 1 + pg_temp.pick('qty' || i, 3) AS q
      FROM generate_series(1, 300000) AS i OFFSET 0) s;
COMMIT;
VACUUM ANALYZE shop.sale;
```
:::

:::solution tables/001_shop.sql
```sql
CREATE SCHEMA shop;

CREATE TABLE shop.product (
    id       integer PRIMARY KEY,
    category text    NOT NULL
);
CREATE TABLE shop.sale (
    id      bigint        GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product integer       NOT NULL REFERENCES shop.product,
    qty     integer       NOT NULL CHECK (qty > 0),
    money   numeric(10,2) NOT NULL,
    at      timestamptz   NOT NULL DEFAULT now()
);
CREATE INDEX sale_product ON shop.sale (product);

-- What you'd get by adding up all sales of a product, ready to be read.
CREATE SCHEMA total;
CREATE TABLE total.product (
    product integer PRIMARY KEY,
    sales   bigint  NOT NULL,
    qty     bigint  NOT NULL,
    money   numeric NOT NULL
);
```
:::

:::solution tests/test_count.sql
```sql
INSERT INTO shop.product VALUES (1, 'coal'), (2, 'coal'), (3, 'wood');
CREATE FUNCTION pg_temp.totals() RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(concat_ws(' ', product, sales, qty, money), ', ' ORDER BY product) FROM report.product
$$;

INSERT INTO shop.sale (product, qty, money) VALUES (1, 2, 10), (1, 1, 5), (2, 1, 7.50);
SELECT test.same('three sales in one command', pg_temp.totals(), '1 2 3 15.00, 2 1 1 7.50'), test.no_drift('an insert');
UPDATE shop.sale SET qty = 3, money = 15 WHERE qty = 2;
SELECT test.same('a correction', pg_temp.totals(), '1 2 4 20.00, 2 1 1 7.50'), test.no_drift('an update');
UPDATE shop.sale SET product = 3 WHERE product = 2;
SELECT test.same('it was another product', pg_temp.totals(), '1 2 4 20.00, 3 1 1 7.50'), test.no_drift('a move');
UPDATE shop.sale SET qty = 9 WHERE false;
DELETE FROM shop.sale WHERE product = 1;
SELECT test.same('taken back', pg_temp.totals(), '3 1 1 7.50'), test.no_drift('a delete');
DELETE FROM shop.sale;
SELECT test.same('all gone', pg_temp.totals(), NULL), test.no_drift('deleting everything');

-- A thousand commands that look like chance, and a check after every hundred.
INSERT INTO shop.product SELECT i, 'wood' FROM generate_series(4, 12) AS i;
DO $$
DECLARE
    d integer;
BEGIN
    FOR i IN 1..1000 LOOP
        d := ('x' || substr(md5('step' || i), 1, 7))::bit(28)::int;
        CASE d % 4
            WHEN 0, 1 THEN INSERT INTO shop.sale (product, qty, money) SELECT 1 + (d / 7 + n) % 12, 1 + d % 5, d % 1000 / 100.0 FROM generate_series(1, 1 + d % 3) AS n;
            WHEN 2 THEN UPDATE shop.sale SET product = 1 + (product + d) % 12, money = money + 1 WHERE id % 11 = d % 11;
            WHEN 3 THEN DELETE FROM shop.sale WHERE id % 13 = d % 13;
        END CASE;
        IF i % 100 = 0 THEN PERFORM test.no_drift('step ' || i); END IF;
    END LOOP;
    PERFORM test.same('there are sales left', (SELECT count(*) > 20 FROM shop.sale)::text, 'true');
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

-- There's nothing in report.drift, whatever we've just done.
CREATE FUNCTION test.no_drift(after text) RETURNS void LANGUAGE sql AS $$
    SELECT test.same('drift after ' || after, (SELECT string_agg(d::text, ' ') FROM report.drift d), NULL)
$$;
```
:::

If your server needs a name and a password, set `PGHOST`, `PGUSER` and `PGPASSWORD`, as [S0](/tracks/sql-foundations/s00-setup) shows. `pgbench` reads them too, and it needs `PGDATABASE=coalcount`.

## Self-check

> [!CHECK]
> - What's in the transition tables `was` and `now` for an `UPDATE`?
> - Why does the total say `t.money + excluded.money`, and not a number that was read before?
> - What does `ORDER BY product` prevent?
> - Which mistakes can a test with one connection never find?

## Checkpoint

One table and one total: that's the easy case. Next, a total that depends on two tables, and either of them can change at any time: [F4.2: When the category moves](/tracks/sql-full-scale/f4-2-moved).
