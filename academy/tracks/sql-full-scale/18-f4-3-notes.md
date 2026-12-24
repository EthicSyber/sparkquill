---
title: "F4.3: Notes instead of queues"
group: "Level 4: Expert (coalcount)"
summary: Let writers leave a note instead of waiting for a total, fold the notes in later, and still show the right numbers at every moment.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

```sql
INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 10), (1, 2, 20), (3, 1, 5);
SELECT * FROM total.change ORDER BY product;
SELECT (SELECT money FROM total.product WHERE product = 1) AS stored, (SELECT money FROM report.product WHERE product = 1) AS shown;
SELECT code.fold();
SELECT (SELECT money FROM total.product WHERE product = 1) AS stored, (SELECT money FROM report.product WHERE product = 1) AS shown;
```

```text
 product | sales | qty | money
---------+-------+-----+-------
       1 |     2 |   3 | 30.00
       3 |     1 |   1 |  5.00
(2 rows)

   stored   |   shown
------------+------------
 5885175.48 | 5885205.48
(1 row)

 fold
------
    2
(1 row)

   stored   |   shown
------------+------------
 5885205.48 | 5885205.48
(1 row)
```

A sale doesn't touch the totals any more. It leaves a note. The report adds the notes that are still open, so what it shows is right **before** they've been worked in, and after.

## What you'll learn

- Why one popular row can slow down a whole shop
- Turning updates into inserts, which never wait
- One command in which something disappears here and appears there
- Why "everything after the last number that I've seen" loses data

## Step 1: how bad is it?

In the last lesson, each sale changed the row of its category and held it until `COMMIT`. In real life there's more in such a transaction: a payment, some mails, a slow network. Here each one takes 5 milliseconds longer:

```sql
\set product random(1, 5)
BEGIN;
INSERT INTO shop.sale (product, qty, money) VALUES (:product, 1, 9.50);
\sleep 5 ms
COMMIT;
```

With eight people who sell five products, all in a few categories, the design of the last lesson managed about 400 of those in a second. Try it before you change anything. This is what we'll have at the end of this lesson:

```text
$ pgbench -n -c 8 -j 4 -T 3 -f bench/slow.sql | grep ^tps
tps = 1214.862147 (without initial connection time)
```

And with more people, the difference grows. With the old design, everybody stands in the same line. It doesn't matter how many you are.

## Step 2: leave a note

```sql
-- Changes that aren't in the totals yet. Rows are only added and taken away here, never updated, so writers don't meet.
CREATE TABLE total.change (
    product integer NOT NULL,
    sales   bigint  NOT NULL,
    qty     bigint  NOT NULL,
    money   numeric NOT NULL
);
```
```sql
-- What a sale does to the totals: it leaves a note. Nobody has to wait for anybody here.
CREATE FUNCTION code.add(changes total.product[]) RETURNS void LANGUAGE sql AS $$
    INSERT INTO total.change SELECT * FROM unnest(changes)
$$;
```

An `INSERT` doesn't wait for another `INSERT`. Two sellers write two notes, next to each other. The trigger from F4.1 stays as it is. It still works out what a command has changed, and only `code.add` does something else with it.

The note says "product 1: +2 sales, +30.00". It doesn't say anything about the category. That's on purpose, as you'll see.

## Step 3: show the right number

```sql
-- The totals, plus the notes that aren't in there yet. Both are read in one query, so nothing is missing and nothing counts twice.
-- A row of zeros means that the last sale was taken back. Nobody needs to see it.
CREATE VIEW report.product AS
SELECT product, sum(sales)::bigint AS sales, sum(qty)::bigint AS qty, sum(money) AS money
FROM (SELECT * FROM total.product UNION ALL SELECT * FROM total.change) t
GROUP BY product HAVING sum(sales) > 0;
```
```sql
CREATE VIEW report.category AS
SELECT category, sum(sales)::bigint AS sales, sum(qty)::bigint AS qty, sum(money) AS money
FROM (SELECT * FROM total.category
      UNION ALL
      SELECT p.category, c.sales, c.qty, c.money FROM total.change c JOIN shop.product p ON p.id = c.product) t
GROUP BY category HAVING sum(sales) > 0;
```

One query always sees one moment. That's why this works: a note is either still there, or it's in the total. The query can't see it in both places, and it can't miss it in both.

And the category? It's looked up when somebody **reads** the note. If the product moves in the meantime, the open notes move along, without anybody doing anything. So a seller doesn't have to hold the product any more, and the `FOR SHARE` is gone from the sale.

## Step 4: fold the notes in

Without this step, the notes would pile up, and in the end the report would be as slow as at the beginning. So once in a while somebody takes them all away and adds them to the totals:

```sql
-- Take all notes that are there, and add them to the totals. Gives back how many there were.
-- For everybody else this happens in one moment: either the notes are there, or the totals have them.
CREATE FUNCTION code.fold() RETURNS bigint LANGUAGE plpgsql AS $$
DECLARE
    notes   bigint;
    changes total.product[];
BEGIN
    IF NOT pg_try_advisory_xact_lock(hashtext('code.fold')) THEN RETURN 0; END IF;

    WITH gone AS (DELETE FROM total.change RETURNING *),
         net  AS (SELECT product, count(*) AS n, sum(sales) AS sales, sum(qty) AS qty, sum(money) AS money FROM gone GROUP BY product)
    SELECT coalesce(sum(n), 0), array_agg((product, sales, qty, money)::total.product ORDER BY product) INTO notes, changes FROM net;
    IF notes = 0 THEN RETURN 0; END IF;

    -- From here on, nobody can move these products to another category until we're done.
    PERFORM FROM shop.product WHERE id IN (SELECT product FROM unnest(changes)) ORDER BY id FOR SHARE;

    INSERT INTO total.product AS t
    SELECT * FROM unnest(changes) ORDER BY product
    ON CONFLICT (product) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money);

    PERFORM code.add_to_categories(ARRAY(
        SELECT (p.category, c.sales, c.qty, c.money)::total.category FROM unnest(changes) c JOIN shop.product p ON p.id = c.product));
    RETURN notes;
END $$;
```

Three details make it right:

- **`DELETE ... RETURNING` is one command.** What it deletes is exactly what it hands over. If you'd first read the notes with `SELECT` and then `DELETE` them all, you'd delete a note that came in between, and nobody would ever have counted it.
- **The products are held with `FOR SHARE`**, for the same reason as in the last lesson. Now it's only one who does that, and not every seller.
- **`pg_try_advisory_xact_lock`** lets only one fold at a time. If one is running, the next one has nothing to do and goes home.

If it fails in the middle, everything is undone, and the notes are there again. So each note counts exactly once.

```text
$ ./count fold
3642 notes folded
```

`./count fold 5` does it every five seconds, until you stop it. In a real shop, that would be a job of `pg_cron` or a small service. If it doesn't run for a day, the reports get slower. They don't get wrong.

> [!TIP]
> Many rows are added to `total.change` and deleted again. Autovacuum has to keep up with that. If the table grows although it's nearly empty, run `VACUUM total.change` right after a fold.

## Break it: the bookmark

There's another idea that nearly everybody has at first. Why notes at all? Each sale has a number. Remember the last number that you've counted, and next time take everything after it:

```sql
-- Another way to count later: remember the last number that you've seen, and next time take everything after it.
DROP SCHEMA IF EXISTS mark CASCADE;
CREATE SCHEMA mark;
CREATE TABLE mark.done (last_id bigint NOT NULL, sales bigint NOT NULL);
INSERT INTO mark.done SELECT coalesce(max(id), 0), count(*) FROM shop.sale;

CREATE FUNCTION mark.fold() RETURNS void LANGUAGE sql AS $$
    WITH new AS (SELECT max(id) AS last_id, count(*) AS sales FROM shop.sale WHERE id > (SELECT last_id FROM mark.done))
    UPDATE mark.done d SET last_id = n.last_id, sales = d.sales + n.sales FROM new n WHERE n.sales > 0
$$;
```

One connection folds all the time, while eight people sell:

```text
$ psql -X -q -f bench/bookmark.sql
$ pgbench -n -c 1 -T 4 -f bench/bookmark_fold.sql > /dev/null & pgbench -n -c 8 -j 4 -T 3 -f bench/sell.sql > /dev/null; wait
```
```sql
SELECT mark.fold();
SELECT sales AS counted, (SELECT count(*) FROM shop.sale) AS truth FROM mark.done;
```

```text
 fold
------

(1 row)

 counted | truth
---------+--------
  327764 | 329088
(1 row)
```

Sales are missing, and they'll never be counted. The numbers are given out in order, but the transactions don't **end** in order:

```text
Ada:   gets number 501
Ben:   gets number 502
Ben:   COMMIT
fold:  sees 502, bookmark is 502
Ada:   COMMIT
fold:  looks after 502, and
       never sees 501
```

The same happens with a time: `now()` is the time when a transaction began, and not when others could see it. You'll find this mistake in many programs that copy "everything that's new" from one system to another.

Our fold has no bookmark. It asks "which notes are there?", and a note that comes late is simply there the next time.

## Practice

**1.** Sometimes you can't delete the rows, because several others want to read them. Then you do need a bookmark. PostgreSQL can tell you the oldest transaction that's still running: `pg_snapshot_xmin(pg_current_snapshot())`. How does that help?

:::solution
Store with each row which transaction wrote it, and only read rows from transactions that are older than everything that's still running:

```sql
CREATE TABLE event (
    id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    xact xid8   NOT NULL DEFAULT pg_current_xact_id(),
    what text   NOT NULL
);

SELECT id, what FROM event
WHERE xact >= :last_xact AND xact < pg_snapshot_xmin(pg_current_snapshot())
ORDER BY xact, id;
```

After that, the new bookmark is the `pg_snapshot_xmin` from the same query. No row with a smaller `xact` can turn up any more, because all of those transactions are over. The price: one transaction that stays open for an hour holds everybody up for an hour. But it only makes them late, and never wrong.
:::

**2.** Could the fold take only 10,000 notes at a time?

:::answer
Yes. Any part of the notes can be folded, because plus and minus can be added in any order. After it, the rest is still there and the report still adds it. That would be a problem if the notes said "set the money to 1,240". Then the order would matter. This is the reason why we write down **changes** and not new values.
:::

**3.** How many open notes are too many? Find out what the report costs with 100,000 of them.

:::solution
```sql
\timing on
SELECT count(*) FROM report.category;
\timing off
INSERT INTO total.change SELECT 1 + i % 200, 0, 0, 0 FROM generate_series(1, 100000) AS i;
\timing on
SELECT count(*) FROM report.category;
\timing off
SELECT code.fold();
```

```text
 count
-------
     8
(1 row)

Time: 7.772 ms
 count
-------
     8
(1 row)

Time: 23.236 ms
  fold
--------
 125443
(1 row)
```

These notes don't change anything, so they do no harm. (The fold also took the ones that were still open from before.) The time grows with the number of notes. If you fold every few seconds, you'll never see it.
:::

## The files

:::solution bench/bookmark.sql
```sql
-- Another way to count later: remember the last number that you've seen, and next time take everything after it.
DROP SCHEMA IF EXISTS mark CASCADE;
CREATE SCHEMA mark;
CREATE TABLE mark.done (last_id bigint NOT NULL, sales bigint NOT NULL);
INSERT INTO mark.done SELECT coalesce(max(id), 0), count(*) FROM shop.sale;

CREATE FUNCTION mark.fold() RETURNS void LANGUAGE sql AS $$
    WITH new AS (SELECT max(id) AS last_id, count(*) AS sales FROM shop.sale WHERE id > (SELECT last_id FROM mark.done))
    UPDATE mark.done d SET last_id = n.last_id, sales = d.sales + n.sales FROM new n WHERE n.sales > 0
$$;
```
:::

:::solution bench/bookmark_fold.sql
```sql
SELECT mark.fold();
```
:::

:::solution bench/slow.sql
```sql
\set product random(1, 5)
BEGIN;
INSERT INTO shop.sale (product, qty, money) VALUES (:product, 1, 9.50);
\sleep 5 ms
COMMIT;
```
:::

:::solution code/05_add.sql
```sql
-- What a sale does to the totals: it leaves a note. Nobody has to wait for anybody here.
CREATE FUNCTION code.add(changes total.product[]) RETURNS void LANGUAGE sql AS $$
    INSERT INTO total.change SELECT * FROM unnest(changes)
$$;

CREATE FUNCTION code.add_to_categories(changes total.category[]) RETURNS void LANGUAGE sql AS $$
    INSERT INTO total.category AS t
    SELECT category, sum(sales), sum(qty), sum(money) FROM unnest(changes) GROUP BY category ORDER BY category
    ON CONFLICT (category) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money)
$$;
```
:::

:::solution code/30_fold.sql
```sql
-- Take all notes that are there, and add them to the totals. Gives back how many there were.
-- For everybody else this happens in one moment: either the notes are there, or the totals have them.
CREATE FUNCTION code.fold() RETURNS bigint LANGUAGE plpgsql AS $$
DECLARE
    notes   bigint;
    changes total.product[];
BEGIN
    IF NOT pg_try_advisory_xact_lock(hashtext('code.fold')) THEN RETURN 0; END IF;

    WITH gone AS (DELETE FROM total.change RETURNING *),
         net  AS (SELECT product, count(*) AS n, sum(sales) AS sales, sum(qty) AS qty, sum(money) AS money FROM gone GROUP BY product)
    SELECT coalesce(sum(n), 0), array_agg((product, sales, qty, money)::total.product ORDER BY product) INTO notes, changes FROM net;
    IF notes = 0 THEN RETURN 0; END IF;

    -- From here on, nobody can move these products to another category until we're done.
    PERFORM FROM shop.product WHERE id IN (SELECT product FROM unnest(changes)) ORDER BY id FOR SHARE;

    INSERT INTO total.product AS t
    SELECT * FROM unnest(changes) ORDER BY product
    ON CONFLICT (product) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money);

    PERFORM code.add_to_categories(ARRAY(
        SELECT (p.category, c.sales, c.qty, c.money)::total.category FROM unnest(changes) c JOIN shop.product p ON p.id = c.product));
    RETURN notes;
END $$;
```
:::

:::solution code/50_reports.sql
```sql
-- The totals, plus the notes that aren't in there yet. Both are read in one query, so nothing is missing and nothing counts twice.
-- A row of zeros means that the last sale was taken back. Nobody needs to see it.
CREATE VIEW report.product AS
SELECT product, sum(sales)::bigint AS sales, sum(qty)::bigint AS qty, sum(money) AS money
FROM (SELECT * FROM total.product UNION ALL SELECT * FROM total.change) t
GROUP BY product HAVING sum(sales) > 0;

CREATE VIEW report.category AS
SELECT category, sum(sales)::bigint AS sales, sum(qty)::bigint AS qty, sum(money) AS money
FROM (SELECT * FROM total.category
      UNION ALL
      SELECT p.category, c.sales, c.qty, c.money FROM total.change c JOIN shop.product p ON p.id = c.product) t
GROUP BY category HAVING sum(sales) > 0;

-- Every difference between what's stored and what's true. This has to be empty at any moment.
CREATE VIEW report.drift AS
WITH truth AS (
    SELECT 'product' AS total, product::text AS key, count(*) AS sales, sum(qty) AS qty, sum(money) AS money FROM shop.sale GROUP BY product
    UNION ALL
    SELECT 'category', category, count(*), sum(qty), sum(money) FROM shop.sale s JOIN shop.product p ON p.id = s.product GROUP BY category
), stored AS (
    SELECT 'product' AS total, product::text AS key, sales, qty, money FROM report.product
    UNION ALL
    SELECT 'category', category, sales, qty, money FROM report.category
)
SELECT total, key, s.sales AS stored, t.sales AS truth, s.money AS stored_money, t.money AS true_money
FROM stored s FULL JOIN truth t USING (total, key)
WHERE (s.sales, s.qty, s.money) IS DISTINCT FROM (t.sales, t.qty, t.money);
```
:::

:::solution count
```bash
#!/usr/bin/env bash
# ./count deploy | make | show product | drift | fold [SECONDS] | test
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

# Fold once, or again and again with a pause of some seconds.
fold() {
    if [ -z "${1:-}" ]; then sql -Atc "SELECT code.fold() || ' notes folded'"; return; fi
    while true; do sql -Atc 'SELECT code.fold()' > /dev/null || true; sleep "$1"; done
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
    fold)   fold "${2:-}" ;;
    test)   run_tests ;;
    *)      fail "use deploy, make, show REPORT, drift, fold or test" ;;
esac
```
:::

:::solution tables/003_change.sql
```sql
-- Changes that aren't in the totals yet. Rows are only added and taken away here, never updated, so writers don't meet.
CREATE TABLE total.change (
    product integer NOT NULL,
    sales   bigint  NOT NULL,
    qty     bigint  NOT NULL,
    money   numeric NOT NULL
);
```
:::

:::solution tests/test_category.sql
```sql
INSERT INTO shop.product VALUES (1, 'coal'), (2, 'coal'), (3, 'wood');
CREATE FUNCTION pg_temp.totals() RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(concat_ws(' ', category, sales, qty, money), ', ' ORDER BY category) FROM report.category
$$;

INSERT INTO shop.sale (product, qty, money) VALUES (1, 2, 10), (2, 1, 5), (3, 1, 7.50);
SELECT test.same('three sales', pg_temp.totals(), 'coal 2 3 15.00, wood 1 1 7.50'), test.no_drift('an insert');
UPDATE shop.product SET category = 'lamps' WHERE id = 2;
SELECT test.same('one has moved', pg_temp.totals(), 'coal 1 2 10.00, lamps 1 1 5.00, wood 1 1 7.50'), test.no_drift('a move');
UPDATE shop.product SET category = CASE category WHEN 'coal' THEN 'wood' WHEN 'wood' THEN 'coal' ELSE category END;
SELECT test.same('two have changed places', pg_temp.totals(), 'coal 1 1 7.50, lamps 1 1 5.00, wood 1 2 10.00'), test.no_drift('a swap');
UPDATE shop.sale SET product = 2 WHERE product = 3;
DELETE FROM shop.sale WHERE product = 1;
SELECT test.same('and one more', pg_temp.totals(), 'lamps 2 2 12.50'), test.no_drift('a delete');

-- Sales and moves that look like chance.
INSERT INTO shop.product SELECT i, 'wood' FROM generate_series(4, 12) AS i;
DO $$
DECLARE
    d integer;
BEGIN
    FOR i IN 1..600 LOOP
        d := ('x' || substr(md5('step' || i), 1, 7))::bit(28)::int;
        CASE d % 5
            WHEN 0, 1 THEN INSERT INTO shop.sale (product, qty, money) SELECT 1 + (d / 7 + n) % 12, 1 + d % 4, d % 1000 / 100.0 FROM generate_series(1, 1 + d % 3) AS n;
            WHEN 2 THEN UPDATE shop.sale SET product = 1 + (product + d) % 12, money = money + 1 WHERE id % 11 = d % 11;
            WHEN 3 THEN DELETE FROM shop.sale WHERE id % 13 = d % 13;
            WHEN 4 THEN UPDATE shop.product SET category = (ARRAY['coal', 'wood', 'lamps', 'books'])[1 + (d / 7 + id) % 4] WHERE id % 5 = d / 5 % 5;
        END CASE;
        IF i % 12 = 0 THEN PERFORM code.fold(); END IF;
        IF i % 100 = 0 THEN PERFORM test.no_drift('step ' || i); END IF;
    END LOOP;
    PERFORM test.same('all categories are in use', (SELECT count(*) FROM report.category)::text, '4');
END $$;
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
        IF i % 10 = 0 THEN PERFORM code.fold(); END IF;
        IF i % 100 = 0 THEN PERFORM test.no_drift('step ' || i); END IF;
    END LOOP;
    PERFORM test.same('there are sales left', (SELECT count(*) > 20 FROM shop.sale)::text, 'true');
END $$;
```
:::

:::solution tests/test_fold.sql
```sql
INSERT INTO shop.product VALUES (1, 'coal'), (2, 'wood');
INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 10), (2, 1, 5);
INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 10);
SELECT test.same('the totals are empty', (SELECT count(*) FROM total.product)::text, '0'), test.no_drift('three sales');
UPDATE shop.product SET category = 'lamps' WHERE id = 1;
SELECT test.no_drift('a move with open notes');
SELECT test.same('three notes', code.fold()::text, '3'), test.same('and none', code.fold()::text, '0');
SELECT test.same('nothing is left', (SELECT count(*) FROM total.change)::text, '0'), test.no_drift('folding');
SELECT test.same('by category', (SELECT string_agg(concat_ws(' ', category, sales, money), ', ' ORDER BY category) FROM total.category), 'lamps 2 20.00, wood 1 5.00');
DELETE FROM shop.sale;
UPDATE shop.product SET category = 'coal';
SELECT test.no_drift('minus with open notes'), code.fold(), test.no_drift('folding it');
```
:::

These files aren't needed any more:

```bash
rm bench/move.sql bench/unlocked.sql
```

## Self-check

> [!CHECK]
> - Why does a sale never wait for another sale now?
> - Why is the report right even if nobody folds?
> - What could go wrong with `SELECT` and then `DELETE`, instead of `DELETE ... RETURNING`?
> - Why can a row with a small number appear after a row with a large one?

## Checkpoint

The totals are right **now**. But "now" isn't the only question. Next: [F4.4: What did we know then?](/tracks/sql-full-scale/f4-4-known).
