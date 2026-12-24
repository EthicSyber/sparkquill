---
title: "F4.6: Repair it while it runs"
group: "Level 4: Expert (coalcount)"
summary: Work out all totals again while the shop stays open, deploy without stopping the sales, and follow a mistake that got past the machine.
decks: [sql]
tags: [sql, postgresql, python]
---
## What you'll build

Somebody has changed the totals by hand. It happens in the best companies:

```sql
UPDATE total.category SET money = money + 1000 WHERE category = 'coal';
DELETE FROM total.product WHERE product = 3;
```
```text
$ ./count drift
  total   | key  | stored | truth | stored_money | true_money
----------+------+--------+-------+--------------+------------
 category | coal |  27499 | 27499 |   2413347.59 | 2412347.59
 product  | 3    |        | 10998 |              | 1338009.97
(2 rows)
$ pgbench -n -c 4 -T 4 --max-tries=20 -f tests/storm/sell.sql > /dev/null & sleep 1; ./count rebuild; ./count drift; wait
rebuilt
no drift
```

While four people kept selling, all totals were worked out again. No sale was lost, none was counted twice, and nobody had to wait for it.

## What you'll learn

- Several commands that all see the same moment
- Making a full copy and the changes since then fit together exactly
- Reading after you've locked, and not before
- Deploying without a long line at the door
- What to watch once it's running

## Step 1: one moment

```sql
-- Work out all totals again from the sales, while the shop goes on. All commands in here have to see the same moment,
-- so it only runs in a REPEATABLE READ transaction. Then the notes that we delete belong exactly to the sales that we've added up.
CREATE FUNCTION code.rebuild() RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    IF current_setting('transaction_isolation') <> 'repeatable read' THEN
        RAISE EXCEPTION 'this needs a REPEATABLE READ transaction';
    END IF;
    DELETE FROM total.change;
    DELETE FROM total.product;
    DELETE FROM total.category;
    INSERT INTO total.product
    SELECT product, count(*), sum(qty), sum(money) FROM shop.sale GROUP BY product;
    INSERT INTO total.category
    SELECT category, sum(sales), sum(qty), sum(money) FROM total.product t JOIN shop.product p ON p.id = t.product GROUP BY category;
END $$;
```

It looks too simple. While this is adding up 300,000 sales, new ones come in. Do they get lost?

In a `REPEATABLE READ` transaction, all commands see the database as it was at one moment. A sale and its note were written in one transaction, so we see both of them or neither:

- **The sale was committed before our moment.** We add it up from `shop.sale`, and we delete its note, because now it's in the total.
- **It was committed after.** We don't see the sale, and we don't see the note either. So the note stays, and the next fold adds it.

There's no third case. The notes from F4.3 were made for speed, and now they also give us this for free.

Readers aren't disturbed. Until our `COMMIT`, they see the old totals and all of the old notes.

## Step 2: how to call it

```bash
# All totals new from the sales. If somebody else was faster with a row, nothing has happened, and we try again.
rebuild() {
    local try
    for try in 1 2 3 4 5; do
        if sql -o /dev/null -c 'BEGIN ISOLATION LEVEL REPEATABLE READ' -c 'LOCK TABLE total.product, total.category IN SHARE ROW EXCLUSIVE MODE' \
            -c 'SELECT code.rebuild()' -c 'COMMIT'; then echo "rebuilt"; return; fi
        sleep "0.$try"
    done
    fail "the totals couldn't be rebuilt"
}
```

`LOCK TABLE` keeps away everybody who writes totals: the fold, and people who move products. Sellers only write notes, so they don't notice. And in PostgreSQL, `LOCK TABLE` doesn't fix the moment yet. That's done by the first command that reads something. So we first wait for our turn, and then choose the moment.

It can still happen that the fold was faster with some notes. Then we get an error, nothing has changed, and we try again.

## Break it: many moments

What if we just take a normal transaction? In `READ COMMITTED`, each command sees its own moment. We have a machine for this question:

```text
$ sed -i "s/<> 'repeatable read'/= 'nothing'/" code/60_rebuild.sql
$ sed -i 's/LEVEL REPEATABLE READ/LEVEL READ COMMITTED/' tests/machine.py
$ ./count machine "sell and rebuild ..."
FAIL sell and rebuild ..., after 3 orders
    1  BEGIN; INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 100)   <- stops in the middle
    1  ... goes on
    2        BEGIN; SET TRANSACTION ISOLATION LEVEL READ COMMITTED; LOCK TABLE total.product, total.category IN SHARE ROW EXCLUSIVE MODE; SELECT code.rebuild()   <- stops in the middle
    2        ... goes on   <- stops in the middle
    1  COMMIT
    2        ... goes on   <- stops in the middle
    2        ... goes on   <- stops in the middle
    2        ... goes on   <- stops in the middle
    2        ... goes on
    2        COMMIT
    Not true any more: the totals are right
       product 1 4 3 211.00 111.00
       category coal 4 3 211.00 111.00
```

The rebuild deletes the notes that it can see. Then a sale is committed, with its note. Then the rebuild adds up all sales, with the new one, and the note is still there. It counts twice.

## Step 3: a storm

The machine plays small stories. At the end we also want a big one: many people, everything at once, for some seconds. `check.sh` does both:

```bash
pgbench -n -c 8 -j 2 -T "${SECONDS_OF_STORM:-6}" --max-tries=20 -f tests/storm/sell.sql@50 -f tests/storm/correct.sql@20 \
    -f tests/storm/move.sql@5 -f tests/storm/fold.sql@1 > storm.txt 2>&1 &
storm=$!
looks=0
while kill -0 $storm 2> /dev/null; do
    ./count drift > /dev/null || { ./count drift; exit 1; }
    looks=$((looks + 1))
    if [ $((looks % 5)) = 0 ]; then ./count rebuild > /dev/null 2>&1; fi
done
```

While `pgbench` sells, corrects, takes back, moves and folds, a loop asks for the drift all the time, and rebuilds the totals every fifth time. `--max-tries` tells `pgbench` to try again after a deadlock.

## Step 4: the one that got away

When I ran this for the first time, all stories were "ok", and the storm wasn't:

```text
 category | matches |  37137 |  37134 |   3187146.15 |  3187053.15
 category | stoves  | 108108 | 108110 |  12624975.61 | 12624990.11
```

It only happened with moves and rebuilds together. This was the trigger for moves, without the two lines that are in it now:

```sql
-- First get the right to write, then read. If we read first and then have to wait, we'd write old numbers.
LOCK TABLE total.category IN ROW EXCLUSIVE MODE;
```

It worked out how much a product has sold, called `code.add_to_categories` with that, and **there** it had to wait for the rebuild. When it went on, `total.product` had new numbers, and it had the old ones in its hand. It's the rule from F4.2 again: first the lock, then the reading.

But why hadn't the machine found it? There was a story for exactly that, "move and rebuild". The reason is worth more than the mistake itself. Before each run, the machine emptied the totals with `TRUNCATE`. After a `TRUNCATE`, every session forgets its prepared plans for this table. And making a new plan already takes the lock on the table, **before** the function starts reading. So the first call in a session was always right, and later ones weren't. In the machine, every call was the first one.

With `DELETE` instead of `TRUNCATE`, it's found at the third order:

```text
$ sed -i '/^    LOCK TABLE total.category/d' code/20_move.sql
$ ./count machine "move and rebuild ..."
FAIL move and rebuild ..., after 3 orders
    1  BEGIN; UPDATE shop.product SET category = 'lamps' WHERE id = 1   <- stops in the middle
    2        BEGIN; SET TRANSACTION ISOLATION LEVEL REPEATABLE READ; LOCK TABLE total.product, total.category IN SHARE ROW EXCLUSIVE MODE; SELECT code.rebuild()   <- stops in the middle
    1  ... goes on   <- waits
    2        ... goes on   <- stops in the middle
    2        ... goes on   <- stops in the middle
    2        ... goes on   <- stops in the middle
    2        ... goes on   <- stops in the middle
    2        ... goes on
    2        COMMIT
    1  COMMIT
    Not true any more: the totals are right
       category lamps 1 2 10.00 11.00
       category coal 1 None 1.00 None
```

Now this mistake is in the list of bugs that the machine has to find. Two things to take with you: test in two ways that have nothing to do with each other, because each one has its own blind spot. And when one of them finds something, don't only repair the code. Ask why the other one was silent.

## Step 5: deploy while the shop is open

`./count deploy` drops all functions and triggers and makes them again. To drop a trigger, PostgreSQL needs the table `shop.sale` for itself. That only takes milliseconds, and it's all in one transaction, so no sale can slip through without a trigger.

But suppose that somebody has a transaction open since the lunch break. The deploy waits for it. And all new sales wait **behind the deploy**. The shop stands still, and the deploy hasn't even begun. So there's one more line in the script:

```bash
# A deploy needs the tables for itself for a moment. If it doesn't get them quickly, it gives up, and the shop goes on.
local file steps=(-c "SET lock_timeout = '2s'")
```

After two seconds without luck it gives up, the line dissolves, and you try again later.

## Step 6: everything together

```text
$ ./check.sh
ok   tests/test_category.sql
ok   tests/test_count.sql
ok   tests/test_fold.sql
ok   tests/test_price.sql
ok   tests/test_rebuild.sql
ok   sell, move and fold: 60 orders, 0 with an error, 0.8 s
ok   two sellers and a fold: 210 orders, 0 with an error, 2.9 s
ok   folding twice: 90 orders, 0 with an error, 1.2 s
ok   a refund on the move: 60 orders, 0 with an error, 0.8 s
ok   two moves and a fold: 30 orders, 0 with an error, 0.4 s
ok   moves that cross: 60 orders, 17 with an error, 2.7 s
ok   sell, move and rebuild: 60 orders, 0 with an error, 0.9 s
ok   fold and rebuild ...: 9 orders, 1 with an error, 0.2 s
ok   move and rebuild ...: 10 orders, 0 with an error, 0.2 s
ok   sell and rebuild ...: 120 orders, 0 with an error, 2.4 s
ok   two prices: 7 orders, 0 with an error, 0.1 s
ok   sell and fold ...: 10 orders, 0 with an error, 0.1 s
ok   move and fold ...: 5 orders, 0 with an error, 0.1 s
ok   fold and fold ...: 6 orders, 0 with an error, 0.1 s
ok   price and price ...: 24 orders, 0 with an error, 0.4 s
found: the products aren't held
found: look first, then delete
found: an UPDATE forgets the old rows
found: a move reads before it may write
found: a rebuild leaves the notes
found: the clock is read too early
found: prices don't take turns
no drift
ok   a storm of 20510 transactions, looked at 25 times
```

That's a few hundred orders, seven planted mistakes, and a storm.

## Step 7: what to watch

Three numbers tell you how it's going, once this runs for real:

```sql
SELECT (SELECT count(*) FROM total.change) AS open_notes,
       (SELECT max(now() - xact_start) FROM pg_stat_activity WHERE state <> 'idle' AND datname = current_database()) AS oldest_transaction,
       (SELECT count(*) FROM report.drift) AS mistakes;
```

```text
 open_notes | oldest_transaction | mistakes
------------+--------------------+----------
      29218 | 00:00:00           |        0
(1 row)
```

- Many **open notes** mean that nobody folds.
- An **old transaction** holds up deploys, moves and vacuum.
- **Mistakes** should be zero, forever. Asking costs as much as adding up everything once, so do it at night, and let it call somebody if it isn't zero. Don't let it rebuild on its own. If you repair a drift silently, you'll never find out where it came from.

## Practice

**1.** The boss wants a new total: money per day. How do you add it while the shop is open?

:::hint
In which order do you need these: fill the total, write notes for it, show it?
:::

:::answer
First deploy a trigger that writes notes for days, into a table of its own. Nothing reads them yet. Then fill the total in one `REPEATABLE READ` transaction: delete the notes that you see, and add up the sales that you see. Then deploy the report. It's always this order, also for big systems: **first write the changes down, then make the copy, then use it.** If you begin with the copy, the sales between the copy and the first note are lost.
:::

**2.** Could you use a sequence of `./count fold` calls instead of a rebuild, to repair a drift?

:::answer
No. A fold only adds changes. If a total is wrong by 1,000 today, it will still be wrong by 1,000 after a million correct folds. That's the weak point of everything that's kept up to date with changes, and that's why you need both: a check that compares with the truth, and a way to begin again.
:::

**3.** Look again at the "Break it" parts of this level. What do all of these mistakes have in common?

:::answer
In each of them somebody has read something and acted on it, and in between it stopped being true. The total was read and then written, the category was read and then used, the last number was read and then remembered, the clock was read and then somebody waited. If you see code that reads and then writes, ask: who can change it in between, and what stops them?
:::

## The files

:::solution check.sh
```bash
#!/usr/bin/env bash
# The tests, all orders of the small stories, and then some seconds of a busy shop, with somebody who checks the totals all the time.
set -euo pipefail
cd "$(dirname "$0")"
./count test
./count machine
./count machine bugs | grep -v '^ '

export PGDATABASE=coalcount_check
dropdb --if-exists "$PGDATABASE"
./count deploy
./count make > /dev/null
pgbench -n -c 8 -j 2 -T "${SECONDS_OF_STORM:-6}" --max-tries=20 -f tests/storm/sell.sql@50 -f tests/storm/correct.sql@20 \
    -f tests/storm/move.sql@5 -f tests/storm/fold.sql@1 > storm.txt 2>&1 &
storm=$!
looks=0
while kill -0 $storm 2> /dev/null; do
    ./count drift > /dev/null || { ./count drift; exit 1; }
    looks=$((looks + 1))
    if [ $((looks % 5)) = 0 ]; then ./count rebuild > /dev/null 2>&1; fi
done
wait $storm
grep -q '^number of failed transactions: 0 ' storm.txt || { cat storm.txt; exit 1; }
./count drift
echo "ok   a storm of $(sed -n 's/^number of transactions actually processed: //p' storm.txt) transactions, looked at $looks times"
rm storm.txt
dropdb "$PGDATABASE"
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
    -- First get the right to write, then read. If we read first and then have to wait, we'd write old numbers.
    LOCK TABLE total.category IN ROW EXCLUSIVE MODE;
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

:::solution code/60_rebuild.sql
```sql
-- Work out all totals again from the sales, while the shop goes on. All commands in here have to see the same moment,
-- so it only runs in a REPEATABLE READ transaction. Then the notes that we delete belong exactly to the sales that we've added up.
CREATE FUNCTION code.rebuild() RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    IF current_setting('transaction_isolation') <> 'repeatable read' THEN
        RAISE EXCEPTION 'this needs a REPEATABLE READ transaction';
    END IF;
    DELETE FROM total.change;
    DELETE FROM total.product;
    DELETE FROM total.category;
    INSERT INTO total.product
    SELECT product, count(*), sum(qty), sum(money) FROM shop.sale GROUP BY product;
    INSERT INTO total.category
    SELECT category, sum(sales), sum(qty), sum(money) FROM total.product t JOIN shop.product p ON p.id = t.product GROUP BY category;
END $$;
```
:::

:::solution count
```bash
#!/usr/bin/env bash
# ./count deploy | make | show product | drift | fold [SECONDS] | rebuild | test | machine [bugs | STORY]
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
    # A deploy needs the tables for itself for a moment. If it doesn't get them quickly, it gives up, and the shop goes on.
    local file steps=(-c "SET lock_timeout = '2s'")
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

# All totals new from the sales. If somebody else was faster with a row, nothing has happened, and we try again.
rebuild() {
    local try
    for try in 1 2 3 4 5; do
        if sql -o /dev/null -c 'BEGIN ISOLATION LEVEL REPEATABLE READ' -c 'LOCK TABLE total.product, total.category IN SHARE ROW EXCLUSIVE MODE' \
            -c 'SELECT code.rebuild()' -c 'COMMIT'; then echo "rebuilt"; return; fi
        sleep "0.$try"
    done
    fail "the totals couldn't be rebuilt"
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

# All orders of some small stories. It needs Python with psycopg.
machine() {
    local main=$PGDATABASE
    dropdb --if-exists "${main}_machine"
    PGDATABASE=${main}_machine deploy
    PGDATABASE=$main "${PYTHON:-python3}" tests/machine.py "$@"
}

case "${1:-}" in
    deploy) deploy ;;
    make)   sql -At -f make/shop.sql ;;
    show)   show "${2:?which report?}" "${3:-}" ;;
    drift)  drift ;;
    fold)   fold "${2:-}" ;;
    rebuild) rebuild ;;
    test)   run_tests ;;
    machine) machine "${@:2}" ;;
    *)      fail "use deploy, make, show REPORT, drift, fold, rebuild, test or machine" ;;
esac
```
:::

:::solution tests/machine.py
```python
"""Runs small stories with several writers in every order that's possible, and checks the totals after every step.

python tests/machine.py          all stories
python tests/machine.py NAME     one of them
python tests/machine.py bugs     breaks the code on purpose, and checks that a story notices each time
"""
import os
import re
import sys
import time
from pathlib import Path

import psycopg

HOME = Path(__file__).resolve().parent.parent
DATABASE = os.environ.get("PGDATABASE", "coalcount") + "_machine"

# DELETE and not TRUNCATE: after a TRUNCATE, all sessions forget their plans, and then some mistakes can't be seen here.
START = """
    DELETE FROM shop.sale; DELETE FROM shop.price; DELETE FROM shop.product;
    DELETE FROM total.change; DELETE FROM total.product; DELETE FROM total.category;
    INSERT INTO shop.product VALUES (1, 'coal'), (2, 'wood');
    INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 10), (2, 1, 5);
    SELECT code.fold();
    INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 1);
    SELECT code.set_price(1, 10, '[2026-10-01,)');
"""
# These have to be true at any moment, for anybody who looks from outside. Each one is a query that finds what's wrong.
RULES = {
    "the totals are right": "SELECT total, key, stored, truth, stored_money, true_money FROM report.drift",
    "each day has one price": """
        SELECT m.at, range_agg(p.valid) FROM (SELECT DISTINCT lower(known) AS at FROM shop.price) m
        LEFT JOIN shop.price p ON p.known @> m.at GROUP BY m.at
        HAVING range_agg(p.valid) IS DISTINCT FROM '{[2026-10-01,)}'""",
}

SELL = "INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 100)"
SELL_BOTH = "INSERT INTO shop.sale (product, qty, money) VALUES (2, 1, 100), (1, 1, 100)"
CORRECT = "UPDATE shop.sale SET product = 2, money = money + 1 WHERE product = 1"
REFUND = "DELETE FROM shop.sale WHERE product = 1"
MOVE = "UPDATE shop.product SET category = 'lamps' WHERE id = 1"
MOVE_OTHER = "UPDATE shop.product SET category = 'coal' WHERE id = 2"
FOLD = "SELECT code.fold()"
REBUILD = """SET TRANSACTION ISOLATION LEVEL REPEATABLE READ; LOCK TABLE total.product, total.category IN SHARE ROW EXCLUSIVE MODE;
             SELECT code.rebuild()"""
PRICE = "SELECT code.set_price(1, 12, '[2026-11-01,)')"
OTHER_PRICE = "SELECT code.set_price(1, 9, '[2026-10-10,2026-11-10)')"
# A story is a list of writers. Each of them does its steps in one transaction. If the name ends with "...", they
# also stop between the commands inside of our functions. That makes many more orders, so these stories are short.
STORIES = {
    "sell, move and fold": [[SELL], [MOVE], [FOLD]],
    "two sellers and a fold": [[SELL, SELL_BOTH], [CORRECT], [FOLD]],
    "folding twice": [[SELL], [FOLD], [FOLD]],
    "a refund on the move": [[REFUND], [MOVE], [FOLD]],
    "two moves and a fold": [[MOVE], ["UPDATE shop.product SET category = 'wood'"], [FOLD]],
    "moves that cross": [[MOVE, MOVE_OTHER], [MOVE_OTHER, MOVE], [FOLD]],
    "sell, move and rebuild": [[SELL], [MOVE], [REBUILD]],
    "fold and rebuild ...": [[FOLD], [REBUILD]],
    "move and rebuild ...": [[MOVE], [REBUILD]],
    "sell and rebuild ...": [[SELL], [REBUILD]],
    "two prices": [["SELECT 1", PRICE], [OTHER_PRICE]],
    "sell and fold ...": [[SELL], [FOLD]],
    "move and fold ...": [[MOVE], [FOLD]],
    "fold and fold ...": [[FOLD], [FOLD]],
    "price and price ...": [[PRICE], [OTHER_PRICE]],
}


# Each function stops here for the machine. Two locks, one after the other, so that nobody can run through two stops at once.
PAUSE = """
    CREATE FUNCTION code.pause() RETURNS void LANGUAGE plpgsql AS $$
    BEGIN
        IF current_setting('machine.pauses', true) = 'on' THEN
            PERFORM pg_advisory_lock(1, pg_backend_pid()), pg_advisory_unlock(1, pg_backend_pid());
            PERFORM pg_advisory_lock(2, pg_backend_pid()), pg_advisory_unlock(2, pg_backend_pid());
        END IF;
    END $$;
"""
# These say "try again", and nothing has been changed. Any other error is a mistake of ours.
TRY_AGAIN = {"40001", "40P01"}


class Writer:
    """One connection, and what it still has to do. It never makes us wait: we ask whether it's done."""

    def __init__(self, patience):
        self.db = psycopg.connect(dbname=DATABASE, autocommit=True, options=f"-c deadlock_timeout={patience}ms")
        self.pid = self.db.info.backend_pid

    def begin(self, steps, pauses):
        self.db.execute("SELECT set_config('machine.pauses', %s, false)", ["on" if pauses else "off"])
        self.steps = ["BEGIN; " + steps[0], *steps[1:], "COMMIT"]
        self.busy = False
        self.paused = False
        self.error = None

    def start_step(self):
        step = self.steps.pop(0)
        self.db.pgconn.send_query(step.encode())
        self.busy = True
        return step

    def look(self):
        """Take what the server has answered, if it has. After an error, the transaction is over."""
        pg = self.db.pgconn
        pg.consume_input()
        while not pg.is_busy():
            result = pg.get_result()
            if result is None:
                self.busy = False
                if self.error and self.steps:
                    self.steps = []
                    pg.exec_(b"ROLLBACK")
                return
            if result.status == psycopg.pq.ExecStatus.FATAL_ERROR:
                self.error = result.error_message.decode().split("\n")[0]
                self.try_again = result.error_field(psycopg.pq.DiagnosticField.SQLSTATE).decode() in TRY_AGAIN


class Machine:
    def __init__(self):
        self.outside = psycopg.connect(dbname=DATABASE, autocommit=True)
        self.outside.execute("SET client_min_messages = warning")
        # In a deadlock, the one who asks first is the one who has to give up. This way it's always the same one.
        self.writers = [Writer(patience) for patience in (20, 200, 2000)]
        self.ours = {self.outside.info.backend_pid, *(w.pid for w in self.writers)}
        for w in self.writers:
            self.outside.execute("SELECT pg_advisory_lock(1, %s)", [w.pid])
        self.errors = 0

    def settle(self, writers):
        """Wait until each writer is done with its step, stands at a pause, or waits for another writer."""
        while True:
            for w in writers:
                if w.busy:
                    w.look()
            busy = [w for w in writers if w.busy]
            blockers = [self.outside.execute("SELECT pg_blocking_pids(%s)", [w.pid]).fetchone()[0] for w in busy]
            # If somebody waits for autovacuum or another stranger, that's over soon. It isn't part of the story.
            if all(pids and self.ours.issuperset(pids) for pids in blockers) and not self.deadlock(busy, blockers):
                # Somebody may have finished while we were asking about the others.
                for w in busy:
                    w.look()
                if all(w.busy for w in busy):
                    for w, pids in zip(busy, blockers):
                        w.paused = pids == [self.outside.info.backend_pid]
                    return
            time.sleep(0.0002)

    def deadlock(self, busy, blockers):
        """Is there a circle of writers who wait for each other? PostgreSQL ends it soon, and we have to wait for that."""
        circle = dict(zip((w.pid for w in busy), blockers))
        while leaves := [pid for pid, pids in circle.items() if not set(pids) <= circle.keys()]:
            for pid in leaves:
                del circle[pid]
        return bool(circle)

    def go_on(self, w):
        """Let a writer leave its pause."""
        self.outside.execute("SELECT pg_advisory_lock(2, %s), pg_advisory_unlock(1, %s)", [w.pid, w.pid])
        self.outside.execute("SELECT pg_advisory_lock(1, %s), pg_advisory_unlock(2, %s)", [w.pid, w.pid])
        w.paused = False
        return "... goes on"

    def run(self, story, choices, pauses):
        """Play a story once. "choices" says who's next, each time that more than one writer could go on.
        Gives back what happened, what's wrong, and how many could have been chosen each time."""
        self.outside.execute(START)
        writers = self.writers[:len(story)]
        for w, steps in zip(writers, story):
            w.begin(steps, pauses)
        happened, wrong, open_choices = [], None, []
        while True:
            ready = [w for w in writers if w.paused or w.steps and not w.busy]
            if not ready:
                break
            choice = choices[len(open_choices)] if len(open_choices) < len(choices) else 0
            open_choices.append(len(ready))
            assert choice < len(ready), "the same choices have led to something else"
            w = ready[choice]
            step = self.go_on(w) if w.paused else w.start_step()
            self.settle(writers)
            happened.append((writers.index(w) + 1, step, "stops in the middle" if w.paused else "waits" if w.busy else w.error or ""))
            if mistakes := [(w.error,) for w in writers if w.error and not w.try_again]:
                wrong = ("nobody gets an error", mistakes)
            for rule, query in RULES.items():
                if not wrong and (rows := self.outside.execute(query).fetchall()):
                    wrong = (rule, rows)
            if wrong:
                break
        self.errors += any(w.error for w in writers)
        self.clean_up(writers)
        return happened, wrong, open_choices

    def clean_up(self, writers):
        """Let everybody finish, and take back whatever is still open."""
        for w in writers:
            w.steps = []
        while any(w.busy for w in writers):
            self.settle(writers)
            for w in writers:
                if w.paused:
                    self.go_on(w)
                elif not w.busy:
                    w.db.pgconn.exec_(b"ROLLBACK")
        for w in writers:
            w.db.pgconn.exec_(b"ROLLBACK")

    def every_order(self, story, pauses):
        """Play a story in every order, and stop at the first one that goes wrong. Gives back how many it played, and that one."""
        choices, played = [], 0
        while True:
            happened, wrong, open_choices = self.run(story, choices, pauses)
            played += 1
            if wrong:
                return played, happened, wrong
            # The next order: at the last place where there's another choice left, take it.
            choices += [0] * (len(open_choices) - len(choices))
            while choices and choices[-1] + 1 == open_choices[len(choices) - 1]:
                choices.pop()
            if not choices:
                return played, None, None
            choices[-1] += 1

    def smaller(self, story, pauses):
        """Leave out one step after the other, as long as it still goes wrong."""
        for i, steps in enumerate(story):
            for k in range(len(steps)):
                less = [s for s in story[:i] + [steps[:k] + steps[k + 1:]] + story[i + 1:] if s]
                if less and self.every_order(less, pauses)[1]:
                    return self.smaller(less, pauses)
        return story


# What to break: a file, a text in it, and what to put there.
BUGS = {
    "the products aren't held": ("30_fold.sql", "ORDER BY id FOR SHARE", "ORDER BY id"),
    "look first, then delete": ("30_fold.sql", "(DELETE FROM total.change RETURNING *)", "(SELECT * FROM total.change)",
                                "    IF notes = 0", "    DELETE FROM total.change;\n    IF notes = 0"),
    "an UPDATE forgets the old rows": ("10_count.sql", "UNION ALL SELECT product, -1, -qty, -money FROM was", ""),
    "a move reads before it may write": ("20_move.sql", "    LOCK TABLE total.category IN ROW EXCLUSIVE MODE;\n", ""),
    "a rebuild leaves the notes": ("60_rebuild.sql", "    DELETE FROM total.change;\n", ""),
    "the clock is read too early": ("40_price.sql", "moment := clock_timestamp()", "moment := now()"),
    "prices don't take turns": ("40_price.sql", "WHERE id = which FOR NO KEY UPDATE", "WHERE id = which"),
}


def add_pauses(text):
    """In our functions, a command on its own begins with four spaces, after a line that ended with a semicolon. We stop there."""
    lines, last = [], ""
    for line in text.split("\n"):
        if re.match(r"    (PERFORM|INSERT|UPDATE|DELETE|WITH|moment :=)", line) and last.endswith(";"):
            line = "    PERFORM code.pause();" + line[3:]
        if not line.strip().startswith("--"):
            last = line
        lines.append(line)
    return "\n".join(lines)


def deploy(bug=()):
    """All of the code again, with a bug in it if you like."""
    texts = []
    for file in sorted((HOME / "code").glob("*.sql")):
        text = file.read_text()
        if bug and file.name == bug[0]:
            for old, new in zip(bug[1::2], bug[2::2]):
                assert old in text, f"{old!r} isn't in {file.name}"
                text = text.replace(old, new)
        texts.append(add_pauses(text))
    texts.insert(1, PAUSE)
    with psycopg.connect(dbname=DATABASE, options="-c client_min_messages=warning") as db:
        db.execute("".join(texts))


def show(happened, wrong):
    for who, step, result in happened:
        step = re.sub(r"\s+", " ", step)
        print(f"    {who}  {'      ' * (who - 1)}{step}" + (f"   <- {result}" if result else ""))
    rule, rows = wrong
    print(f"    Not true any more: {rule}")
    for row in rows:
        print("      ", *row)


def play(machine, names):
    bad = 0
    for name in names:
        story = STORIES[name]
        before, start = machine.errors, time.perf_counter()
        played, happened, wrong = machine.every_order(story, name.endswith("..."))
        if wrong:
            bad = 1
            print(f"FAIL {name}, after {played} orders")
            show(happened, wrong)
        else:
            print(f"ok   {name}: {played} orders, {machine.errors - before} with an error, {time.perf_counter() - start:.1f} s")
    return bad


def all_bugs():
    bad = 0
    for name, bug in BUGS.items():
        deploy(bug)
        machine = Machine()
        # The short stories come first here, because they're the quickest to go through.
        for title, story in sorted(STORIES.items(), key=lambda item: len(item[1])):
            pauses = title.endswith("...")
            if machine.every_order(story, pauses)[1]:
                small = machine.smaller(story, pauses)
                print(f"found: {name}")
                show(*machine.every_order(small, pauses)[1:])
                break
        else:
            bad = 1
            print(f"NOT FOUND: {name}")
        for connection in [machine.outside, *(w.db for w in machine.writers)]:
            connection.close()
    deploy()
    return bad


if __name__ == "__main__":
    deploy()
    sys.exit(all_bugs() if sys.argv[1:] == ["bugs"] else play(Machine(), sys.argv[1:] or STORIES))
```
:::

:::solution tests/storm/correct.sql
```sql
\set id random(1, 300000)
BEGIN;
UPDATE shop.sale SET qty = qty + 1, money = money + 1 WHERE id = :id;
DELETE FROM shop.sale WHERE id = :id + 7;
COMMIT;
```
:::

:::solution tests/storm/fold.sql
```sql
SELECT code.fold();
```
:::

:::solution tests/storm/move.sql
```sql
\set product random(1, 200)
\set to random(1, 8)
UPDATE shop.product SET category = (ARRAY['coal', 'wood', 'stoves', 'lamps', 'tools', 'matches', 'gloves', 'books'])[:to] WHERE id IN (:product, 201 - :product);
```
:::

:::solution tests/storm/sell.sql
```sql
\set product random(1, 200)
\set qty random(1, 5)
INSERT INTO shop.sale (product, qty, money) VALUES (:product, :qty, :qty * 9.50), (201 - :product, 1, 3);
```
:::

:::solution tests/test_rebuild.sql
```sql
-- The tests run in one transaction, and it has to begin like this for a rebuild.
ROLLBACK;
BEGIN ISOLATION LEVEL REPEATABLE READ;
INSERT INTO shop.product VALUES (1, 'coal'), (2, 'wood');
INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 10), (2, 1, 5);
SELECT code.fold();
INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 7);
UPDATE total.product SET money = 1000;
INSERT INTO total.category VALUES ('ghosts', 3, 3, 3);
SELECT test.same('it is broken', (SELECT count(*) FROM report.drift)::text, '3');
SELECT code.rebuild(), test.no_drift('a rebuild');
SELECT test.same('all notes are used', (SELECT count(*) FROM total.change)::text, '0');
```
:::

`check.sh` has to be executable: `chmod +x check.sh`.

## Self-check

> [!CHECK]
> - Why does a rebuild need all commands to see the same moment?
> - What happens to a sale that's committed while the rebuild is running?
> - Why did the machine miss a mistake that the storm found?
> - What can happen if a deploy waits for a lock without a time limit?

## Checkpoint

You've done it. Four levels, four programs: questions about a click log, a graph of who may do what, an extension with your own types, and totals that stay right while everybody writes at once.

What you can do now isn't "more SQL". You can say what must be true, let the database keep it true, and prove that it does. If you want to see how a database does all of this inside, go on with [Databases full scale](/tracks/databases-full-scale). And keep the machine. The next time somebody tells you "that can't happen", you can ask it.
