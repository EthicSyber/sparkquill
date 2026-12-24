---
title: "F4.4: What did we know then?"
group: "Level 4: Expert (coalcount)"
summary: Store prices with two times, when they're valid and when you knew it, and correct the past without losing it.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

On October 1, product 7 costs 71.06. Weeks later somebody finds out that this was wrong for some days: from October 12 to 19 there was an offer, and it should have cost 40.00. You put it right:

```sql
SELECT code.set_price(7, 40, '[2026-10-12,2026-10-20)');
SELECT * FROM report.prices() WHERE product = 7 ORDER BY valid;
SELECT * FROM report.prices(known_at => '2026-10-15') WHERE product = 7;
SELECT * FROM report.recharge(known_before => '2026-10-15');
```

```text
 set_price
-----------

(1 row)

 product | price |          valid
---------+-------+-------------------------
       7 | 71.06 | [2026-10-01,2026-10-12)
       7 | 40.00 | [2026-10-12,2026-10-20)
       7 | 71.06 | [2026-10-20,)
(3 rows)

 product | price |     valid
---------+-------+---------------
       7 | 71.06 | [2026-10-01,)
(1 row)

 product |          valid          |  was  |  now  | sales | qty |   money
---------+-------------------------+-------+-------+-------+-----+-----------
       7 | [2026-10-12,2026-10-20) | 71.06 | 40.00 |   471 | 939 | -29165.34
(1 row)
```

There are three answers here. What's the price list? What did we **think** it was on October 15? And what does the difference mean for the 471 sales that were made in those days? 29,165.34 has to go back to the customers.

## What you'll learn

- Two times: when something is true, and when you knew it
- Ranges and multiranges, and taking one out of the other
- A constraint that says "no two of these may overlap"
- The change of a report, worked out from the change of what we know
- Why `now()` can be too early

## Step 1: two times

Most tables that keep a history have one time: "this price is valid from October 1". If you correct it, the old value is gone. Then nobody can explain why the invoice from last month says something else. So we need a second one:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- What a product costs. "valid" is about the shop: on which days is this the price?
-- "known" is about us: from when until when did we believe that?
CREATE TABLE shop.price (
    product integer       NOT NULL REFERENCES shop.product,
    price   numeric(10,2) NOT NULL CHECK (price >= 0),
    valid   daterange     NOT NULL CHECK (NOT isempty(valid)),
    known   tstzrange     NOT NULL CHECK (NOT isempty(known)),
    -- At any time, we believe in one price for each day at most.
    CONSTRAINT one_price EXCLUDE USING gist (product WITH =, valid WITH &&, known WITH &&)
);
```

- `valid` is about the world. On which days does this price count in the shop?
- `known` is about us. From when until when did we believe it?

A row where `known` has no end is what we believe today. Rows are never deleted, and only one thing about them ever changes: `known` gets its end.

A table with both times is called **bitemporal**. The word sounds harder than it is.

> [!NOTE]
> Ranges have a beginning and an end. `[2026-10-12,2026-10-20)` includes the 12th and doesn't include the 20th. That's the best form, because the next range can begin exactly where this one ends.

## Step 2: no overlaps

What does a wrong price list look like? Two prices for the same product, on the same day, both believed at the same time. An `EXCLUDE` constraint says that this can't be: no two rows may have the same product (`=`) **and** overlap in `valid` (`&&`) **and** overlap in `known`.

`UNIQUE` is the same thing with `=` everywhere. For this one, PostgreSQL uses a GiST index, which can work with ranges. `btree_gist` teaches it to work with a normal number as well.

```sql
INSERT INTO shop.price VALUES (7, 99, '[2026-10-15,2026-10-16)', '[2026-12-01,)');
```

```text
ERROR:  conflicting key value violates exclusion constraint "one_price"
DETAIL:  Key (product, valid, known)=(7, [2026-10-15,2026-10-16), ["2026-12-01 00:00:00+00",)) conflicts with existing key (product, valid, known)=(7, [2026-10-01,), ["2026-09-20 09:00:00+00","2026-12-24 19:48:58.945257+00")).
```

> [!TIP]
> PostgreSQL 18 and newer have a shorter way to write this for one range: `PRIMARY KEY (product, valid WITHOUT OVERLAPS)`. For two ranges at once you still need `EXCLUDE`.

## Step 3: correct the past

```sql
-- From now on we believe that the product costs this on these days. Nothing that we believed before is lost.
CREATE FUNCTION code.set_price(which integer, new_price numeric, days daterange) RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    moment timestamptz;
BEGIN
    IF current_setting('transaction_isolation') <> 'read committed' THEN
        RAISE EXCEPTION 'prices can only be changed in a READ COMMITTED transaction';
    END IF;
    PERFORM FROM shop.product WHERE id = which FOR NO KEY UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'there is no product %', which; END IF;
    -- Only look at the clock when it's our turn.
    moment := clock_timestamp();

    -- We don't believe the rows any more that say something about these days ...
    WITH ended AS (
        UPDATE shop.price SET known = tstzrange(lower(known), moment)
        WHERE product = which AND upper_inf(known) AND valid && days
        RETURNING price, valid
    )
    -- ... but what they say about other days is still right.
    INSERT INTO shop.price
    SELECT which, price, rest, tstzrange(moment, NULL)
    FROM ended, unnest(datemultirange(valid) - datemultirange(days)) AS rest;

    INSERT INTO shop.price VALUES (which, new_price, days, tstzrange(moment, NULL));
END $$;
```

We don't believe the old rows any more, so their `known` ends now. But an old row can say something about more days than the correction does. `71.06 from October 1 on` was wrong only for eight days. What it says about the others is still right, and has to be written down again.

`datemultirange(valid) - datemultirange(days)` takes the days out. A **multirange** is a list of ranges, and it's needed here because the rest can have two parts, one before and one after:

```sql
SELECT datemultirange('[2026-10-01,)'::daterange) - datemultirange('[2026-10-12,2026-10-20)'::daterange) AS rest;
```

```text
                  rest
-----------------------------------------
 {[2026-10-01,2026-10-12),[2026-10-20,)}
(1 row)
```

`unnest` makes a row out of each part. If nothing is left, there's no row, and that's right as well.

## Step 4: what does it change?

```sql
-- The price list, the way we knew it at that moment.
CREATE FUNCTION report.prices(known_at timestamptz DEFAULT now()) RETURNS TABLE (product integer, price numeric, valid daterange)
LANGUAGE sql STABLE AS $$
    SELECT product, price, valid FROM shop.price WHERE known @> known_at
$$;
```
```sql
-- Something was wrong in the price list. What does that change for the sales that were made? Only the differences.
CREATE FUNCTION report.recharge(known_before timestamptz, known_after timestamptz DEFAULT now())
RETURNS TABLE (product integer, valid daterange, was numeric, now numeric, sales bigint, qty bigint, money numeric)
LANGUAGE sql STABLE AS $$
    WITH change AS (
        SELECT product, a.valid * b.valid AS valid, a.price AS was, b.price AS now
        FROM report.prices(known_before) a JOIN report.prices(known_after) b USING (product)
        WHERE a.valid && b.valid AND a.price <> b.price
    )
    SELECT c.*, count(*), sum(s.qty), sum(s.qty * (c.now - c.was))
    FROM change c JOIN shop.sale s ON s.product = c.product AND (s.at AT TIME ZONE 'UTC')::date <@ c.valid
    GROUP BY c.product, c.valid, c.was, c.now
$$;
```

You could work out what all customers should have paid, before and after, and subtract. That's 300,000 sales, twice. But you know the idea from F4.2: join only the **change**. `change` has the days on which the two price lists disagree. Usually that's a handful of rows, and only the sales on those days matter.

`a.valid * b.valid` is the part that two ranges have in common.

> [!NOTE]
> `(s.at AT TIME ZONE 'UTC')::date` says in which time zone a day begins and ends. If you leave it out, the answer depends on the settings of whoever asks. Money should never depend on that.

## Break it: the clock

In `code.set_price`, the clock is read **after** the lock. Does that matter? Let's use `now()` instead, as nearly everybody would, and let two people correct the same price:

```text
$ sed -i 's/moment := clock_timestamp()/moment := now()/' code/40_price.sql && ./count deploy
```
```text
Ada: BEGIN
Ben: corrects a price, and is done
Ada: corrects the same price
ERROR:  range lower bound must be less than or equal to range upper bound
```

`now()` is the time when the **transaction** began. Ada's began before Ben's, but she wrote after him. So she'd have to end his row before it started. We're lucky that a range can't end before it begins. With two plain columns, `known_from` and `known_to`, this row would have been stored without any error, and it would never be found again by any query.

The lock on the product makes Ada and Ben take turns. Then `clock_timestamp()` gives the real time, when it's really our turn. So the order of the times is the order in which things have happened.

## Step 5: tests

The best test in `tests/test_price.sql` makes 200 corrections and then goes back to every moment in the past:

```sql
-- Many corrections. At each moment in the past, every day from October 1 has exactly one price.
SELECT code.set_price(1, i, daterange('2026-10-01'::date + i * 37 % 60, '2026-10-01'::date + i * 37 % 60 + 1 + i * 11 % 20)) FROM generate_series(1, 200) AS i;
SELECT test.same('no holes, ever', (
    SELECT count(*)::text FROM (SELECT DISTINCT lower(known) AS at FROM shop.price) m
    WHERE (SELECT range_agg(valid) FROM report.prices(m.at)) <> '{[2026-10-01,)}'), '0');
```

`range_agg` puts ranges together to one multirange. If there's ever a hole or a day too much, it isn't `{[2026-10-01,)}`.

```text
$ ./count test
ok   tests/test_category.sql
ok   tests/test_count.sql
ok   tests/test_fold.sql
ok   tests/test_price.sql
```

## Practice

**1.** Show the whole story of one product: what did we believe, from when until when, and about which days?

:::solution
```sql
SELECT to_char(lower(known), 'YYYY-MM-DD') AS since, upper_inf(known) AS still, valid, price
FROM shop.price WHERE product = 7 ORDER BY known, valid;
```

```text
   since    | still |          valid          | price
------------+-------+-------------------------+-------
 2026-09-20 | f     | [2026-10-01,)           | 71.06
 2026-12-24 | t     | [2026-10-01,2026-10-12) | 71.06
 2026-12-24 | t     | [2026-10-12,2026-10-20) | 40.00
 2026-12-24 | t     | [2026-10-20,)           | 71.06
(4 rows)
```

The first row is what we believed at first. The others all began at the same moment, with the correction.
:::

**2.** On which days does a product have more than one price in its history, no matter when we knew it? Why could that be interesting?

:::answer
Join the table with itself on `product`, `a.valid && b.valid` and `a.price < b.price`. Those are the days about which we've changed our mind. An auditor looks at exactly these: what was changed later, by how much, and does it help anybody? To be useful for that, the table should also store **who** did it.
:::

**3.** A customer wants all of their data deleted. But this design never deletes anything. What now?

:::answer
Then don't put personal data in tables like this one. Store a number for the person here, and keep the name and address in another table where they can be deleted. "We never delete" is a good rule for prices and bookings, and a bad one for people.
:::

## The files

:::solution code/40_price.sql
```sql
-- From now on we believe that the product costs this on these days. Nothing that we believed before is lost.
CREATE FUNCTION code.set_price(which integer, new_price numeric, days daterange) RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    moment timestamptz;
BEGIN
    IF current_setting('transaction_isolation') <> 'read committed' THEN
        RAISE EXCEPTION 'prices can only be changed in a READ COMMITTED transaction';
    END IF;
    PERFORM FROM shop.product WHERE id = which FOR NO KEY UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'there is no product %', which; END IF;
    -- Only look at the clock when it's our turn.
    moment := clock_timestamp();

    -- We don't believe the rows any more that say something about these days ...
    WITH ended AS (
        UPDATE shop.price SET known = tstzrange(lower(known), moment)
        WHERE product = which AND upper_inf(known) AND valid && days
        RETURNING price, valid
    )
    -- ... but what they say about other days is still right.
    INSERT INTO shop.price
    SELECT which, price, rest, tstzrange(moment, NULL)
    FROM ended, unnest(datemultirange(valid) - datemultirange(days)) AS rest;

    INSERT INTO shop.price VALUES (which, new_price, days, tstzrange(moment, NULL));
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

-- The price list, the way we knew it at that moment.
CREATE FUNCTION report.prices(known_at timestamptz DEFAULT now()) RETURNS TABLE (product integer, price numeric, valid daterange)
LANGUAGE sql STABLE AS $$
    SELECT product, price, valid FROM shop.price WHERE known @> known_at
$$;

-- Something was wrong in the price list. What does that change for the sales that were made? Only the differences.
CREATE FUNCTION report.recharge(known_before timestamptz, known_after timestamptz DEFAULT now())
RETURNS TABLE (product integer, valid daterange, was numeric, now numeric, sales bigint, qty bigint, money numeric)
LANGUAGE sql STABLE AS $$
    WITH change AS (
        SELECT product, a.valid * b.valid AS valid, a.price AS was, b.price AS now
        FROM report.prices(known_before) a JOIN report.prices(known_after) b USING (product)
        WHERE a.valid && b.valid AND a.price <> b.price
    )
    SELECT c.*, count(*), sum(s.qty), sum(s.qty * (c.now - c.was))
    FROM change c JOIN shop.sale s ON s.product = c.product AND (s.at AT TIME ZONE 'UTC')::date <@ c.valid
    GROUP BY c.product, c.valid, c.was, c.now
$$;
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
DELETE FROM shop.price;
DELETE FROM shop.product;
ALTER TABLE shop.sale ALTER COLUMN id RESTART;
INSERT INTO shop.product SELECT i, (ARRAY['coal', 'wood', 'stoves', 'lamps', 'tools', 'matches', 'gloves', 'books'])[1 + pg_temp.pick('category' || i, 8)]
FROM generate_series(1, 200) AS i;
INSERT INTO shop.sale (product, qty, money, at)
SELECT p, q, q * (1 + pg_temp.pick('price' || p, 9000) / 100.0), '2026-10-01 00:00+00'::timestamptz + i * interval '26 seconds'
FROM (SELECT i, 1 + (200 * power(pg_temp.pick('product' || i, 100000) / 100000.0, 3))::int % 200 AS p, 1 + pg_temp.pick('qty' || i, 3) AS q
      FROM generate_series(1, 300000) AS i OFFSET 0) s;
INSERT INTO shop.price SELECT id, 1 + pg_temp.pick('price' || id, 9000) / 100.0, '[2026-10-01,)', '[2026-09-20 09:00+00,)' FROM shop.product;
COMMIT;
SELECT code.fold() || ' notes folded';
VACUUM ANALYZE shop.sale, shop.price;
```
:::

:::solution tables/004_price.sql
```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- What a product costs. "valid" is about the shop: on which days is this the price?
-- "known" is about us: from when until when did we believe that?
CREATE TABLE shop.price (
    product integer       NOT NULL REFERENCES shop.product,
    price   numeric(10,2) NOT NULL CHECK (price >= 0),
    valid   daterange     NOT NULL CHECK (NOT isempty(valid)),
    known   tstzrange     NOT NULL CHECK (NOT isempty(known)),
    -- At any time, we believe in one price for each day at most.
    CONSTRAINT one_price EXCLUDE USING gist (product WITH =, valid WITH &&, known WITH &&)
);
```
:::

:::solution tests/test_price.sql
```sql
INSERT INTO shop.product VALUES (1, 'coal');
CREATE FUNCTION pg_temp.list(at timestamptz) RETURNS text LANGUAGE sql AS $$
    SELECT string_agg(price || ' ' || valid, ', ' ORDER BY valid) FROM report.prices(at)
$$;
CREATE TEMP TABLE moment (nr integer, at timestamptz);

SELECT code.set_price(1, 10, '[2026-10-01,)');
INSERT INTO moment VALUES (1, clock_timestamp());
SELECT code.set_price(1, 12, '[2026-11-01,)');
INSERT INTO moment VALUES (2, clock_timestamp());
SELECT code.set_price(1, 9, '[2026-10-10,2026-10-12)');
INSERT INTO moment VALUES (3, clock_timestamp());

SELECT test.same('first', pg_temp.list((SELECT at FROM moment WHERE nr = 1)), '10.00 [2026-10-01,)');
SELECT test.same('a new price', pg_temp.list((SELECT at FROM moment WHERE nr = 2)), '10.00 [2026-10-01,2026-11-01), 12.00 [2026-11-01,)');
SELECT test.same('a hole in the middle', pg_temp.list((SELECT at FROM moment WHERE nr = 3)),
                 '10.00 [2026-10-01,2026-10-10), 9.00 [2026-10-10,2026-10-12), 10.00 [2026-10-12,2026-11-01), 12.00 [2026-11-01,)');

INSERT INTO shop.sale (product, qty, money, at)
VALUES (1, 1, 10, '2026-10-09 12:00+00'), (1, 2, 20, '2026-10-10 12:00+00'), (1, 3, 30, '2026-10-11 23:59+00'), (1, 1, 10, '2026-10-12 00:00+00');
SELECT test.same('two sales were too expensive', (SELECT string_agg(r::text, ' ') FROM report.recharge((SELECT at FROM moment WHERE nr = 2), clock_timestamp()) r),
                 '(1,"[2026-10-10,2026-10-12)",10.00,9.00,2,5,-5.00)');

-- Many corrections. At each moment in the past, every day from October 1 has exactly one price.
SELECT code.set_price(1, i, daterange('2026-10-01'::date + i * 37 % 60, '2026-10-01'::date + i * 37 % 60 + 1 + i * 11 % 20)) FROM generate_series(1, 200) AS i;
SELECT test.same('no holes, ever', (
    SELECT count(*)::text FROM (SELECT DISTINCT lower(known) AS at FROM shop.price) m
    WHERE (SELECT range_agg(valid) FROM report.prices(m.at)) <> '{[2026-10-01,)}'), '0');
```
:::

These files aren't needed any more:

```bash
rm bench/bookmark.sql bench/bookmark_fold.sql bench/sell.sql bench/slow.sql
```

## Self-check

> [!CHECK]
> - What's the difference between `valid` and `known`?
> - Why can one correction make three new rows?
> - What does the `EXCLUDE` constraint make impossible?
> - Why is `now()` the wrong clock here?

## Checkpoint

In three lessons, three mistakes needed two people at the right moment. How many more are there? You can't find that out by thinking harder. Next: [F4.5: Every possible order](/tracks/sql-full-scale/f4-5-orders).
