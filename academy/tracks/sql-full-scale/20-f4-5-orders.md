---
title: "F4.5: Every possible order"
group: "Level 4: Expert (coalcount)"
summary: Build a machine that runs several transactions in every order that's possible, checks the totals after each step, and shows the shortest way to a mistake.
decks: [sql]
tags: [sql, postgresql, python]
---
## What you'll build

```text
$ ./count machine
ok   sell, move and fold: 60 orders, 0 with an error, 1.2 s
ok   two sellers and a fold: 210 orders, 0 with an error, 4.6 s
ok   folding twice: 90 orders, 0 with an error, 1.5 s
ok   a refund on the move: 60 orders, 0 with an error, 1.1 s
ok   two moves and a fold: 30 orders, 0 with an error, 0.6 s
ok   moves that cross: 60 orders, 17 with an error, 2.9 s
ok   two prices: 7 orders, 0 with an error, 0.1 s
ok   sell and fold ...: 10 orders, 0 with an error, 0.2 s
ok   move and fold ...: 5 orders, 0 with an error, 0.1 s
ok   fold and fold ...: 6 orders, 0 with an error, 0.1 s
ok   price and price ...: 24 orders, 0 with an error, 0.5 s
```

Each line is a small story with two or three people. The machine plays it in **every** order in which it can happen, and looks at the totals after each step. If something's wrong, it tells you how to get there. Here it is with a mistake that we put into the code on purpose:

```text
$ ./count machine bugs | sed -n '/look first/,/^found: an/p' | sed '$d'
found: look first, then delete
    1  BEGIN; INSERT INTO shop.sale (product, qty, money) VALUES (1, 1, 100)   <- stops in the middle
    1  ... goes on
    2        BEGIN; SELECT code.fold()   <- stops in the middle
    1  COMMIT
    2        ... goes on
    2        COMMIT
    Not true any more: the totals are right
       product 1 2 3 11.00 111.00
       category coal 2 3 11.00 111.00
```

The number at the front says who it is, and each person has their own column. This isn't "sometimes the numbers are wrong". It's a recipe.

## What you'll learn

- Why trying it many times isn't the same as trying everything
- Driving several connections from one program, step by step
- Finding out whether somebody waits, and for whom
- Checking that your checker finds mistakes

You need Python 3.11 or newer, with `psycopg`:

```bash
python3 -m venv .venv
.venv/bin/pip install "psycopg[binary]"
export PYTHON=$PWD/.venv/bin/python
```

## Step 1: luck isn't a plan

`pgbench` has shown us some mistakes, because it tried ten thousand times. But some mistakes need a very special moment. It could run for a week and miss it, or find it once and never again. And if it finds something, it can't say what happened.

But look at the stories so far. Two or three people, one or two commands each. How many orders are there, if Ada has two steps and Ben has two? Six. With three people it's 90, and fewer if somebody has to wait. That's nothing for a computer. So let's not guess, and **try them all**.

## Step 2: a writer that doesn't make us wait

If you send a command with `db.execute(...)`, Python waits until it's done. But when Ben waits for Ada, and Ada can only go on when we let her, then everybody waits forever. So each `Writer` only **sends** its command and looks later whether there's an answer:

```python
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
```

`pgconn` is the lower level of `psycopg`. `send_query` sends the text and comes back at once. `BEGIN` is sent along with the first step, because on its own it does nothing that anybody could notice.

## Step 3: who waits for whom?

After each step, the machine waits until nothing moves any more. That means that each writer is done with its step, or is waiting for somebody:

```python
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
```

`pg_blocking_pids(pid)` gives the processes that this one is waiting for. It's a much better question than "has it been quiet for 100 milliseconds?". It's quicker, and it doesn't go wrong on a slow computer.

If two writers wait for each other, that's a deadlock. PostgreSQL ends it after a while by giving an error to one of them. `deadlock` finds such a circle, and then the machine waits for that error.

## Step 4: stop in the middle

There's a problem. `code.fold()` is **one** step for us, but there are several commands in it. The mistake from the last lessons, first `SELECT` and then `DELETE`, sits between two of them. From outside we can't get in there.

So when the machine puts the code into its own database, it changes it a little. Before each command inside our functions, it adds a stop:

```python
PAUSE = """
    CREATE FUNCTION code.pause() RETURNS void LANGUAGE plpgsql AS $$
    BEGIN
        IF current_setting('machine.pauses', true) = 'on' THEN
            PERFORM pg_advisory_lock(1, pg_backend_pid()), pg_advisory_unlock(1, pg_backend_pid());
            PERFORM pg_advisory_lock(2, pg_backend_pid()), pg_advisory_unlock(2, pg_backend_pid());
        END IF;
    END $$;
"""
```

`pg_advisory_lock` takes a lock that has no table, just a number. The machine holds that lock, so the function waits right there. When it's this writer's turn again, the machine lets go. There are two of them, because with only one a fast function could run through the next stop before the machine has closed it again.

For `pg_blocking_pids`, such a writer is waiting for the machine. That's how it knows the difference between "stands at a stop" and "waits for another writer".

Stories with a name that ends in `...` use these stops. They have more orders, so there are only two people in them.

## Step 5: all orders

```python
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
```

Each time that more than one writer could go on, there's a choice. A list like `[0, 2, 1]` says what was chosen each time. After a run, the machine goes back to the last place where another choice was left, and takes that one. It's like walking through a maze with one hand on the wall. In the end you've been everywhere.

This only works if the same choices always lead to the same result. That's why the machine makes everything new before each run, and why `settle` has to be so careful.

## Step 6: what must always be true?

```python
RULES = {
    "the totals are right": "SELECT total, key, stored, truth, stored_money, true_money FROM report.drift",
    "each day has one price": """
        SELECT m.at, range_agg(p.valid) FROM (SELECT DISTINCT lower(known) AS at FROM shop.price) m
        LEFT JOIN shop.price p ON p.known @> m.at GROUP BY m.at
        HAVING range_agg(p.valid) IS DISTINCT FROM '{[2026-10-01,)}'""",
}
```

The first rule is `report.drift`, which you've had since F4.1. The second is about the prices. They're checked after **every** step, from another connection, and not only at the end. A report that's wrong for one second is wrong.

The third rule is in `run`: nobody may get an error, except for one that says "try again". So a deadlock is allowed, and `range lower bound must be less than...` isn't.

## Break it: is the machine any good?

If a checker says "ok" every time, there are two possible reasons. So we break our own code in five ways, and look at whether the machine notices:

```python
BUGS = {
    "the products aren't held": ("30_fold.sql", "ORDER BY id FOR SHARE", "ORDER BY id"),
    "look first, then delete": ("30_fold.sql", "(DELETE FROM total.change RETURNING *)", "(SELECT * FROM total.change)",
                                "    IF notes = 0", "    DELETE FROM total.change;\n    IF notes = 0"),
    "an UPDATE forgets the old rows": ("10_count.sql", "UNION ALL SELECT product, -1, -qty, -money FROM was", ""),
    "the clock is read too early": ("40_price.sql", "moment := clock_timestamp()", "moment := now()"),
    "prices don't take turns": ("40_price.sql", "WHERE id = which FOR NO KEY UPDATE", "WHERE id = which"),
}
```
```text
$ ./count machine bugs | grep -v '^ '
found: the products aren't held
found: look first, then delete
found: an UPDATE forgets the old rows
found: the clock is read too early
found: prices don't take turns
```

My first version found only two of the five. It couldn't stop in the middle of a function, and it didn't care about errors. Without this list, I'd have been happy with it. **A test that has never failed hasn't been tested.**

For each one, `smaller` leaves out steps as long as it still goes wrong. This is what's left for the mistake from F4.4:

```text
$ ./count machine bugs | sed -n '/clock is read/,/^found: prices/p' | sed '$d'
found: the clock is read too early
    1  BEGIN; SELECT 1
    2        BEGIN; SELECT code.set_price(1, 9, '[2026-10-10,2026-11-10)')
    1  SELECT code.set_price(1, 12, '[2026-11-01,)')   <- waits
    2        COMMIT
    Not true any more: nobody gets an error
       ERROR:  range lower bound must be less than or equal to range upper bound
```

Ada has only said `BEGIN` and `SELECT 1`. That's enough to make her clock too old.

> [!NOTE]
> All orders of these stories, not of everything that could ever happen. The machine can't find a mistake that needs four people, or a command that's in none of the stories. When a bug turns up in real life, write a story for it first. Then repair it.

## Practice

**1.** Add a story in which one person sells something and then takes it back with `ROLLBACK`. What do you have to change?

:::hint
The writer adds `COMMIT` at the end of each list of steps.
:::

:::answer
In `begin`, only add `COMMIT` if the last step isn't `ROLLBACK`. Then write `"changed my mind": [[SELL, "ROLLBACK"], [MOVE], [FOLD]]`. It's a good story to have: a note that was never committed mustn't show up in any total.
:::

**2.** Three people with three steps each: how many orders are there? And with four people?

:::answer
9! / (3! · 3! · 3!) = 1,680, and 12! / (3!)⁴ = 369,600. At 20 milliseconds each, that's half a minute, and two hours. The number explodes, so keep the stories small. Nearly all mistakes of this kind need only two people and very few steps.
:::

**3.** Why does the machine have its own database, `coalcount_machine`?

:::answer
It deletes everything before each run, and it puts stops into the code. You never want either of them in a database that somebody uses.
:::

## The files

:::solution count
```bash
#!/usr/bin/env bash
# ./count deploy | make | show product | drift | fold [SECONDS] | test | machine [bugs | STORY]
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
    test)   run_tests ;;
    machine) machine "${@:2}" ;;
    *)      fail "use deploy, make, show REPORT, drift, fold, test or machine" ;;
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

START = """
    DELETE FROM shop.sale; DELETE FROM shop.price; DELETE FROM shop.product;
    TRUNCATE total.change, total.product, total.category;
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

## Self-check

> [!CHECK]
> - Why does the machine send commands without waiting for the answer?
> - What does `pg_blocking_pids` tell us?
> - Why do we need stops inside of the functions?
> - How do you know that a checker finds anything?

## Checkpoint

You've got a machine that knows more about your code than you do. You'll need it right away, because the last job is the hardest one: [F4.6: Repair it while it runs](/tracks/sql-full-scale/f4-6-rebuild).
