---
title: "F4.2: When the category moves"
group: "Level 4: Expert (coalcount)"
summary: Keep a total over a join right, when either of the two tables can change, and close a gap that no error message ever tells you about.
decks: [sql]
tags: [sql, postgresql]
---
## What you'll build

```text
$ ./count show category 4
 category | sales |  qty   |   money
----------+-------+--------+------------
 books    | 72216 | 144493 | 8697448.76
 matches  | 53374 | 106524 | 4133124.96
 wood     | 38156 |  76630 | 3871268.00
 stoves   | 34410 |  68856 | 3560365.87
(4 rows)
```

Totals for each category. The sales don't know their category, only the product does. So there are two ways to change this report: somebody sells something, or somebody puts a product into another category. In the second case, thousands of sales move at once:

```sql
\timing on
UPDATE shop.product SET category = 'lamps' WHERE id = 1;
\timing off
SELECT * FROM report.category WHERE category IN ('books', 'lamps', 'coal', 'wood');
SELECT count(*) AS mistakes FROM report.drift;
```

```text
Time: 5.001 ms
 category | sales |  qty   |   money
----------+-------+--------+------------
 books    | 31251 |  62401 | 2812273.28
 coal     | 27499 |  55209 | 2412347.59
 lamps    | 55649 | 111339 | 7559203.92
 wood     | 38156 |  76630 | 3871268.00
(4 rows)

 mistakes
----------
        0
(1 row)
```

40,965 sales went to another category, and it took a few milliseconds.

## What you'll learn

- The rule for a total over a join
- Making a total out of another total
- A gap between two transactions, where each of them is right and both together are wrong
- `FOR SHARE`: "nobody may change this until I'm done"
- Adding a new total to a table that already has data

## Step 1: the rule

A total over a join has two parents. If sales `S` change a little, by `ΔS`, and the products `P` stay the same, you only have to join the change: `ΔS ⋈ P`. If the products change, it's `S ⋈ ΔP`. And if both change at the same time, there's a third part, `ΔS ⋈ ΔP`. Forget it, and it will be missing in your total.

In one command, only one table changes, so there's always just one of the first two parts. The third one is about **two people at the same time**. We'll meet it below.

## Step 2: sales change

```sql
CREATE FUNCTION code.add(changes total.product[]) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    -- From here on, nobody can move these products to another category until we're done.
    PERFORM FROM shop.product WHERE id IN (SELECT product FROM unnest(changes)) ORDER BY id FOR SHARE;

    INSERT INTO total.product AS t
    SELECT * FROM unnest(changes) ORDER BY product
    ON CONFLICT (product) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money);

    PERFORM code.add_to_categories(ARRAY(
        SELECT (p.category, c.sales, c.qty, c.money)::total.category FROM unnest(changes) c JOIN shop.product p ON p.id = c.product));
END $$;
```

First the product, as before. Then the same changes with the category from the join. Many products can be in one category, so the changes are added up once more. This is the other function:

```sql
CREATE FUNCTION code.add_to_categories(changes total.category[]) RETURNS void LANGUAGE sql AS $$
    INSERT INTO total.category AS t
    SELECT category, sum(sales), sum(qty), sum(money) FROM unnest(changes) GROUP BY category ORDER BY category
    ON CONFLICT (category) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money)
$$;
```

What's the `PERFORM ... FOR SHARE` in the first function for? Leave it for a moment.

## Step 3: products change

`S ⋈ ΔP` says that we have to look at all sales of a product when it moves. For product 1 that's a lot. But we have something better. How much has this product sold? `total.product` knows:

```sql
-- A product gets another category. All that it has ever sold goes along: away from the old one, on top of the new one.
-- How much that is, total.product knows already.
CREATE FUNCTION code.move_products() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF current_setting('transaction_isolation') <> 'read committed' THEN
        RAISE EXCEPTION 'products can only be changed in a READ COMMITTED transaction';
    END IF;
    PERFORM code.add_to_categories(ARRAY(
        SELECT (side.category, side.sign * t.sales, side.sign * t.qty, side.sign * t.money)::total.category
        FROM was JOIN now USING (id) JOIN total.product t ON t.product = id,
             LATERAL (VALUES (was.category, -1), (now.category, 1)) AS side (category, sign)
        WHERE was.category <> now.category));
    RETURN NULL;
END $$;
CREATE TRIGGER moved AFTER UPDATE ON shop.product REFERENCING OLD TABLE AS was NEW TABLE AS now
    FOR EACH STATEMENT EXECUTE FUNCTION code.move_products();
```

`LATERAL (VALUES ...)` makes two rows out of each product that has moved: one with a minus for the old category, and one with a plus for the new one. A total that's built on another total needs one row where it would have needed 40,965.

## Break it: two at once

Now take away that line with `FOR SHARE`. `bench/unlocked.sql` has `code.add` without it. Eight people work for three seconds. Most of them sell, and about every twentieth moves a product:

```sql
\set product random(1, 5)
\set to random(1, 8)
UPDATE shop.product SET category = (ARRAY['coal', 'wood', 'stoves', 'lamps', 'tools', 'matches', 'gloves', 'books'])[:to] WHERE id = :product;
```
```text
$ pgbench -n -c 8 -j 4 -T 3 -f bench/sell.sql@20 -f bench/move.sql@1 | grep '^number of transactions'
number of transactions actually processed: 9907
$ ./count drift
no drift
$ psql -X -q -f bench/unlocked.sql
$ pgbench -n -c 8 -j 4 -T 3 -f bench/sell.sql@20 -f bench/move.sql@1 | grep '^number of transactions'
number of transactions actually processed: 11405
$ ./count drift
  total   |   key   | stored | truth | stored_money | true_money
----------+---------+--------+-------+--------------+------------
 category | books   |  31266 | 31251 |   2812415.78 | 2812273.28
 category | coal    |  42550 | 42554 |   3788861.06 | 3788899.06
 category | gloves  |  29073 | 29079 |   2899878.74 | 2899935.74
 category | lamps   |  14690 | 14684 |   1674085.44 | 1674028.44
 category | matches |  72124 | 72139 |   7969099.39 | 7969241.89
 category | stoves  |  46753 | 46740 |   4441695.16 | 4441571.66
 category | tools   |  34596 | 34598 |   2582491.06 | 2582510.06
 category | wood    |  49253 | 49260 |   3817248.29 | 3817314.79
(8 rows)
```

With the lock, no drift. Without it, some sales are in the wrong category. It isn't many. It's just enough that somebody will ask, months later, why the report is a little bit off.

```text
Ada:   sells product 1, it's in coal
Ada:   adds 10 to coal
Ben:   moves product 1 to lamps
Ben:   moves what it has sold,
       but can't see Ada's sale yet
Ada:   COMMIT
Ben:   COMMIT
```

Ada was right: at that moment, the product was in coal. Ben was right too: he has moved everything that he could see. Nobody has overwritten anything, so it isn't a lost update. It's the third part of the rule, `ΔS ⋈ ΔP`. Each of them thinks that it's the other one's job.

## Step 4: take turns

To close the gap, Ada and Ben must meet somewhere. The row of the product is a good place. `FOR SHARE` means: "I don't change this row, but nobody else may either, until my transaction ends." Many sellers can hold it at once, so they don't disturb each other. Ben's `UPDATE` has to wait for all of them.

And then the order does the rest:

- If Ada comes first, Ben waits until her sale is committed. His trigger runs after that, looks at `total.product` again, and sees it.
- If Ben comes first, Ada waits at `FOR SHARE`. Then she reads the category, and it's already the new one.

Both cases depend on something that's easy to miss. In `READ COMMITTED`, **each command inside a function sees what has been committed up to now.** So first the lock, and then another command that reads. If you do both in one command, you may read what was there before you waited.

> [!PITFALL]
> In `REPEATABLE READ`, all commands see the same moment. Ben would wait nicely for Ada, and then still not see her sale. That's why `code.move_products` refuses to run there. When your code is only right under a certain condition, let it check the condition itself.

> [!NOTE]
> Every sale has a foreign key to its product, and PostgreSQL already locks the product for it. But that lock (`FOR KEY SHARE`) only protects the key. It lets others change the category.

## Step 5: a total for old data

`total.product` was there from the first day. `total.category` comes later, when there are already sales. So its table file fills it:

```sql
-- Nobody may sell anything or move a product while the first numbers are made. Reading goes on.
LOCK TABLE shop.product, shop.sale IN SHARE ROW EXCLUSIVE MODE;

CREATE TABLE total.category (
    category text    PRIMARY KEY,
    sales    bigint  NOT NULL,
    qty      bigint  NOT NULL,
    money    numeric NOT NULL
);
INSERT INTO total.category
SELECT category, sum(sales), sum(qty), sum(money) FROM total.product t JOIN shop.product p ON p.id = t.product GROUP BY category;
```

A deploy is one transaction. `LOCK TABLE` lets readers through, but nobody can sell between "add up what's there" and "from now on, the triggers do it". Without this line you'd lose exactly the sales of that second.

## Step 6: tests

```text
$ ./count test
ok   tests/test_category.sql
ok   tests/test_count.sql
```

The new test does 600 steps that look like chance: sales, corrections, refunds and moves. After every hundred it asks for the drift. It's still only one connection. It checks the rule, but not the gap.

## Practice

**1.** Is there a way to sell something while a product with this category is being moved, so that both have to wait for each other forever?

:::answer
Yes. If Ben moves two products in one transaction, first 2 and then 1, and a sale has 1 and 2 in it, each can hold what the other one needs. PostgreSQL notices the circle after a second and ends one of the two with an error. That's annoying, but it isn't wrong: this transaction has changed nothing, and can be tried again. An error is always better than a wrong total.
:::

**2.** Look at the number of transactions above, and compare it with the last lesson. Why is it so much lower?

:::answer
There are only eight categories, and each sale changes one of them. Two people who sell different products still wait for each other, if both products are in the same category. And they wait until the other one's `COMMIT` is safely on the disk. That's the price of this design. The next lesson is about getting rid of it.
:::

**3.** Write a query that shows, for each category, which product has the largest part of the money and how many percent it is. Use only the totals.

:::solution
```sql
SELECT DISTINCT ON (category) category, t.product, round(100 * t.money / c.money, 1) AS percent
FROM report.category c JOIN shop.product p USING (category) JOIN report.product t ON t.product = p.id
ORDER BY category, t.money DESC;
```

```text
 category | product | percent
----------+---------+---------
 books    |       1 |    67.7
 coal     |       6 |    33.0
 gloves   |      11 |    14.0
 lamps    |      26 |    21.4
 matches  |       2 |    30.1
 stoves   |       7 |    20.5
 tools    |      22 |    13.7
 wood     |       3 |    34.6
(8 rows)
```

It reads about 200 rows instead of 300,000. And both totals come from one query, so they're from the same moment.
:::

## The files

:::solution bench/move.sql
```sql
\set product random(1, 5)
\set to random(1, 8)
UPDATE shop.product SET category = (ARRAY['coal', 'wood', 'stoves', 'lamps', 'tools', 'matches', 'gloves', 'books'])[:to] WHERE id = :product;
```
:::

:::solution bench/unlocked.sql
```sql
-- code.add without the line that keeps the products where they are.
CREATE OR REPLACE FUNCTION code.add(changes total.product[]) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO total.product AS t
    SELECT * FROM unnest(changes) ORDER BY product
    ON CONFLICT (product) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money);

    PERFORM code.add_to_categories(ARRAY(
        SELECT (p.category, c.sales, c.qty, c.money)::total.category FROM unnest(changes) c JOIN shop.product p ON p.id = c.product));
END $$;
```
:::

:::solution code/05_add.sql
```sql
-- Add changes to the totals. The rows are always taken in the same order, so two commands never wait for each other in a circle.
CREATE FUNCTION code.add_to_categories(changes total.category[]) RETURNS void LANGUAGE sql AS $$
    INSERT INTO total.category AS t
    SELECT category, sum(sales), sum(qty), sum(money) FROM unnest(changes) GROUP BY category ORDER BY category
    ON CONFLICT (category) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money)
$$;

CREATE FUNCTION code.add(changes total.product[]) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    -- From here on, nobody can move these products to another category until we're done.
    PERFORM FROM shop.product WHERE id IN (SELECT product FROM unnest(changes)) ORDER BY id FOR SHARE;

    INSERT INTO total.product AS t
    SELECT * FROM unnest(changes) ORDER BY product
    ON CONFLICT (product) DO UPDATE
    SET (sales, qty, money) = (t.sales + excluded.sales, t.qty + excluded.qty, t.money + excluded.money);

    PERFORM code.add_to_categories(ARRAY(
        SELECT (p.category, c.sales, c.qty, c.money)::total.category FROM unnest(changes) c JOIN shop.product p ON p.id = c.product));
END $$;
```
:::

:::solution code/20_move.sql
```sql
-- A product gets another category. All that it has ever sold goes along: away from the old one, on top of the new one.
-- How much that is, total.product knows already.
CREATE FUNCTION code.move_products() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF current_setting('transaction_isolation') <> 'read committed' THEN
        RAISE EXCEPTION 'products can only be changed in a READ COMMITTED transaction';
    END IF;
    PERFORM code.add_to_categories(ARRAY(
        SELECT (side.category, side.sign * t.sales, side.sign * t.qty, side.sign * t.money)::total.category
        FROM was JOIN now USING (id) JOIN total.product t ON t.product = id,
             LATERAL (VALUES (was.category, -1), (now.category, 1)) AS side (category, sign)
        WHERE was.category <> now.category));
    RETURN NULL;
END $$;
CREATE TRIGGER moved AFTER UPDATE ON shop.product REFERENCING OLD TABLE AS was NEW TABLE AS now
    FOR EACH STATEMENT EXECUTE FUNCTION code.move_products();
```
:::

:::solution code/50_reports.sql
```sql
-- A row of zeros means that the last sale was taken back. It stays in the table, and nobody needs to see it.
CREATE VIEW report.product  AS SELECT * FROM total.product  WHERE sales > 0;
CREATE VIEW report.category AS SELECT * FROM total.category WHERE sales > 0;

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

:::solution tables/002_category.sql
```sql
-- Nobody may sell anything or move a product while the first numbers are made. Reading goes on.
LOCK TABLE shop.product, shop.sale IN SHARE ROW EXCLUSIVE MODE;

CREATE TABLE total.category (
    category text    PRIMARY KEY,
    sales    bigint  NOT NULL,
    qty      bigint  NOT NULL,
    money    numeric NOT NULL
);
INSERT INTO total.category
SELECT category, sum(sales), sum(qty), sum(money) FROM total.product t JOIN shop.product p ON p.id = t.product GROUP BY category;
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
        IF i % 100 = 0 THEN PERFORM test.no_drift('step ' || i); END IF;
    END LOOP;
    PERFORM test.same('all categories are in use', (SELECT count(*) FROM report.category)::text, '4');
END $$;
```
:::

These files aren't needed any more:

```bash
rm bench/naive.sql
```

## Self-check

> [!CHECK]
> - What are the three parts of a change to a join?
> - Why did nobody get an error when the numbers went wrong?
> - What does `FOR SHARE` allow, and what does it prevent?
> - Why must the lock and the reading be two commands?

## Checkpoint

The totals are right, but everybody waits in line at eight rows. Next: [F4.3: Notes instead of queues](/tracks/sql-full-scale/f4-3-notes).
