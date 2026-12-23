---
title: "S10: A ledger that can't be wrong"
group: "Part 4: Scale and safety"
summary: "Build gift cards in PostgreSQL that can't be overdrawn, charged twice or quietly edited - not even with eight tills at once, a broken connection or a bug in the app - by letting the database keep the rules, and prove it by trying to break it."
decks: [sql]
---
## What you'll build

A shop sells gift cards. Several tills use them at the same time, connections drop, and the app has bugs like every app. The money must still be right. In this module, the **database** keeps the rules, so that no program can break them:

```text
$ sh check.sh
one after the other: no problems in 2 transfers
eight at once: no problems in 9563 transfers
8 connections cut in the middle: no problems in 12793 transfers
all checks passed
```

You know constraints from [S1](/tracks/sql-foundations/s01-library-catalogue), transactions from [S5](/tracks/sql-foundations/s05-migrations-and-a-data-layer) and roles from [S6](/tracks/sql-foundations/s06-postgresql-for-apps). Here they work together. You need PostgreSQL 15 or later, and `pgbench`, which comes with it.

## What you'll learn

- Why a correct program gives wrong results when it runs twice at the same time
- Constraints as the last line of defence
- A history that can't be edited, and balances that can be checked against it
- Requests that can be repeated without paying twice
- Locks, deadlocks, and a trap with foreign keys
- Giving an app one door instead of the whole house
- Testing with **pgbench**: many clients at once, and connections cut in the middle

## Step 1: a till that works

```sql
-- naive.sql: one card, and a list of what was bought with it
DROP TABLE IF EXISTS card, purchases;
CREATE TABLE card (id int PRIMARY KEY, pence int);
CREATE TABLE purchases (id int GENERATED ALWAYS AS IDENTITY, pence int);
INSERT INTO card VALUES (1, 10000);
```

One card with 100.00 on it. Every program that uses it does the obvious thing: read the balance, decide, write the new balance.

```sql
-- naive-buy.sql: read the balance, decide, write the new balance
BEGIN;
SELECT pence FROM card WHERE id = 1 \gset
\if :pence >= 100
UPDATE card SET pence = :pence - 100 WHERE id = 1;
INSERT INTO purchases (pence) VALUES (100);
\endif
COMMIT;
```

(`\gset` and `\if` are `psql` and `pgbench` commands. `\gset` puts the result into the variable `:pence`.) By hand, this works perfectly, and all your tests pass. Now let eight tills buy something for 1.00, fifty times each:

```bash
createdb giftcards
psql -d giftcards -f naive.sql
pgbench -n -c 8 -t 50 -f naive-buy.sql giftcards
```

```text
 left_on_card | purchases | goods_handed_out 
--------------+-----------+------------------
         3700 |       400 |            40000
```

From a card with 100.00, the shop has handed out goods for 400.00, and there's still 37.00 left on it. No error anywhere, and every statement was inside a transaction.

This is what happened, again and again:

| Till A | Till B |
|---|---|
| reads 5000 | |
| | reads 5000 |
| writes 4900 | |
| | writes 4900 |

Two purchases, one payment. It's called a **lost update**, and it's what you get when you **read, decide in the program, and write back**.

> [!PITFALL]
> `BEGIN` and `COMMIT` don't prevent this. A transaction makes your own changes all-or-nothing. It doesn't stop others from changing the row between your `SELECT` and your `UPDATE`.

### Half a repair

Let the database do the arithmetic: `UPDATE card SET pence = pence - 100 WHERE id = 1`. No payment gets lost now, but:

```text
 left_on_card | purchases | goods_handed_out 
--------------+-----------+------------------
         -700 |       107 |            10700
```

The card is 7.00 in the red. Several tills saw the last 1.00, all of them decided "that's enough", and then each took it. The **decision** still happens too early.

## Step 2: rules the database keeps

```sql
CREATE TABLE accounts (
    id    text   PRIMARY KEY CHECK (id ~ '^[a-z0-9-]{3,40}$'),
    kind  text   NOT NULL CHECK (kind IN ('card', 'shop', 'sales')),
    pence bigint NOT NULL DEFAULT 0,
    CONSTRAINT card_not_overdrawn CHECK (kind <> 'card' OR pence >= 0)
);

CREATE TABLE transfers (
    id           uuid        PRIMARY KEY,                       -- made by the caller, before the first try
    from_account text        NOT NULL REFERENCES accounts,
    to_account   text        NOT NULL REFERENCES accounts,
    pence        bigint      NOT NULL CONSTRAINT sensible_amount CHECK (pence BETWEEN 1 AND 50000),
    at           timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT two_accounts CHECK (from_account <> to_account)
);
```

Money doesn't appear or disappear, it **moves**. Selling a card moves money from `sales` to the card, and paying with it moves money from the card to a shop. `sales` goes below zero and shows how much has been sold. Bookkeepers have worked like this for five hundred years, for one reason: all balances together are always zero, and if they aren't, you know at once that something is wrong.

The constraints are short, and no program can get past them:

- `card_not_overdrawn` is the rule that was broken above. The check now happens at the moment of writing, when nobody else can get in between.
- `sensible_amount` refuses zero, negative amounts and anything over 500.00. **A negative payment is a payment to yourself**, and it's a classic way to rob a shop's web form.
- `REFERENCES accounts` refuses cards that don't exist.
- The constraints have **names**, so the app can tell "not enough on the card" from other errors without reading English text.

The amount is a whole number of pence, for the reasons in [types and constraints](/sql-reference/tables-types-and-constraints).

## Step 3: a history nobody edits

```sql
-- History is never changed. A mistake is put right with another transfer.
CREATE FUNCTION refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'transfers are never changed or deleted: make a new one that puts it right';
END $$;
CREATE TRIGGER transfers_are_final BEFORE UPDATE OR DELETE OR TRUNCATE ON transfers
    FOR EACH STATEMENT EXECUTE FUNCTION refuse_change();
```

A wrong transfer isn't deleted. You add another one in the opposite direction, and later everybody can see what happened, when, and how it was put right.

Because the history is complete, the balances can be **checked**: each one must equal the sum of its transfers. Put everything that must never be true into a view:

```sql
-- Everything that must never be true. An empty result is good news.
CREATE VIEW problems AS
SELECT 'the balances do not add up to zero' AS problem, sum(pence)::text AS detail
FROM accounts HAVING sum(pence) <> 0
UNION ALL
SELECT 'the balance of ' || a.id || ' does not match its transfers', a.pence || ' instead of ' || t.pence
FROM accounts AS a
CROSS JOIN LATERAL (
    SELECT coalesce(sum(CASE WHEN to_account = a.id THEN pence ELSE -pence END), 0) AS pence
    FROM transfers WHERE a.id IN (from_account, to_account)
) AS t
WHERE a.pence <> t.pence;
```

Run it every night and send an alert if there's even one row. Constraints prevent the mistakes you thought of. This finds the others.

> [!NOTE]
> A trigger protects against mistakes, not against the database's owner, who can switch it off. If you must be able to prove that nobody has touched the history, send a copy to another system that the owner can't change.

## Step 4: one function moves money

```sql
-- The only way to move money. The same id again does nothing and says so.
CREATE FUNCTION transfer(p_id uuid, p_from text, p_to text, p_pence bigint) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = ledger, pg_temp AS $$
DECLARE
    earlier transfers;
BEGIN
    INSERT INTO transfers (id, from_account, to_account, pence) VALUES (p_id, p_from, p_to, p_pence)
    ON CONFLICT (id) DO NOTHING;
    IF NOT FOUND THEN
        SELECT * INTO STRICT earlier FROM transfers WHERE id = p_id;
        IF (earlier.from_account, earlier.to_account, earlier.pence) IS DISTINCT FROM (p_from, p_to, p_pence) THEN
            RAISE EXCEPTION 'transfer % was made before, with other details', p_id USING ERRCODE = 'unique_violation';
        END IF;
        RETURN 'repeated';
    END IF;

    PERFORM FROM accounts WHERE id IN (p_from, p_to) ORDER BY id FOR NO KEY UPDATE;    -- always in the same order
    UPDATE accounts SET pence = pence - p_pence WHERE id = p_from;
    UPDATE accounts SET pence = pence + p_pence WHERE id = p_to;
    RETURN 'done';
END $$;
```

There's a lot in these lines. From the top:

**The caller makes the id**, before the first attempt. When the connection breaks after "pay" and before "done", the till doesn't know whether it worked. It simply sends the same id again. `ON CONFLICT DO NOTHING` notices, and the answer is `repeated`. An operation you can repeat without harm is called **idempotent**.

**The same id with other details** is an error. It means there's a bug in the app, and hiding it would mean telling someone that a payment went through when a different one did.

**The history comes first, then the balances**, in one function call and so in one transaction. If the card is overdrawn, the constraint fails and the transfer disappears too.

**The locks are taken in a fixed order.** That line needs a closer look.

## Step 5: deadlocks

Someone pays at shop-north with card-1001. At the same moment, shop-north gives a refund to card-1001:

| Payment | Refund |
|---|---|
| locks card-1001 | locks shop-north |
| waits for shop-north… | waits for card-1001… |

Neither can go on. PostgreSQL notices after a second and ends one of them with `deadlock detected`. If everybody locks **in the same order**, it can't happen: the second one waits at the first lock, before it holds anything. That's what `ORDER BY id` is for.

And why `FOR NO KEY UPDATE`, when every tutorial says `FOR UPDATE`? Because of the foreign keys. The `INSERT` into `transfers` checks that both accounts exist, and holds a small lock on them so that nobody can delete them meanwhile. `FOR UPDATE` is the lock for "I may delete this row", and it doesn't get along with that small lock. So two transfers with a common account both hold the small lock and both wait for the big one. `FOR NO KEY UPDATE` says "I'll change this row, but not its key", and the two get along.

It sounds like a detail. Here's what five seconds with eight clients look like:

| Version | Transfers tried | Deadlocks |
|---|---|---|
| as above | 23,749 | 0 |
| without the line that locks | 83 | 4 |
| with `FOR UPDATE` | 11 | 9 |

With `FOR UPDATE`, the shop stands still. And with one client at a time, all three versions work perfectly. You'll never see this on your own machine unless you go looking for it.

> [!TIP]
> However careful you are, a busy database will end a transaction now and then, with SQLSTATE `40P01` (deadlock) or `40001` (serialization failure). The right reaction is to run the whole transaction again. Because our transfers have an id, that's always safe.

## Step 6: one door

The tills don't get the right to change tables. They may look, and they may call the function:

```sql
REVOKE ALL ON FUNCTION transfer FROM PUBLIC;
GRANT USAGE ON SCHEMA ledger TO till;
GRANT SELECT ON accounts, transfers, problems TO till;
GRANT EXECUTE ON FUNCTION transfer TO till;
```

`SECURITY DEFINER` makes the function run with the rights of its **owner**, so it can write where its caller can't. Such a function needs two precautions, and both are in the code: a fixed `search_path`, so nobody can slip in a table of their own with the same name, and `REVOKE ... FROM PUBLIC`, because everybody may call a new function by default.

If someone takes over the app now, they can still move money between accounts, with an amount limit and a trace. They can't set a balance, and they can't clean up behind themselves. For each till, create a login that belongs to this role, and give it limits, so that one that hangs can't block the others:

```sql
CREATE ROLE till_7 LOGIN IN ROLE till;
ALTER ROLE till_7 SET lock_timeout = '2s';
ALTER ROLE till_7 SET statement_timeout = '5s';
ALTER ROLE till_7 SET idle_in_transaction_session_timeout = '10s';
```

The last one matters most. A program that opens a transaction and then waits for something else holds its locks the whole time.

## Step 7: try to break it

First by hand. `try.sql` goes through a day at the till:

```text
-- try.sql: a day at the till, with everything that can go wrong
\set VERBOSITY terse
SET search_path = ledger;
SET
SET ROLE till;
SET
SELECT transfer('00000000-0000-4000-8000-000000000001', 'sales', 'card-1001', 5000);
 transfer 
----------
 done
(1 row)

SELECT transfer('00000000-0000-4000-8000-000000000002', 'card-1001', 'shop-north', 3000);
 transfer 
----------
 done
(1 row)

SELECT transfer('00000000-0000-4000-8000-000000000002', 'card-1001', 'shop-north', 3000);
 transfer 
----------
 repeated
(1 row)

SELECT transfer('00000000-0000-4000-8000-000000000002', 'card-1001', 'shop-north', 9999);
psql:try.sql:9: ERROR:  transfer 00000000-0000-4000-8000-000000000002 was made before, with other details
SELECT transfer('00000000-0000-4000-8000-000000000003', 'card-1001', 'shop-north', 4000);
psql:try.sql:10: ERROR:  new row for relation "accounts" violates check constraint "card_not_overdrawn"
SELECT transfer('00000000-0000-4000-8000-000000000004', 'card-1001', 'shop-north', -4000);
psql:try.sql:11: ERROR:  new row for relation "transfers" violates check constraint "sensible_amount"
SELECT transfer('00000000-0000-4000-8000-000000000005', 'card-1001', 'card-9999', 100);
psql:try.sql:12: ERROR:  insert or update on table "transfers" violates foreign key constraint "transfers_to_account_fkey"
UPDATE accounts SET pence = 1000000 WHERE id = 'card-1001';
psql:try.sql:13: ERROR:  permission denied for table accounts
RESET ROLE;
RESET
DELETE FROM transfers;
psql:try.sql:15: ERROR:  transfers are never changed or deleted: make a new one that puts it right
SELECT id, pence FROM accounts WHERE pence <> 0 ORDER BY id;
     id     | pence 
------------+-------
 card-1001  |  2000
 sales      | -5000
 shop-north |  3000
(3 rows)

SELECT * FROM problems;
 problem | detail 
---------+--------
(0 rows)
```

Every refusal comes from the database, whatever the app believes.

Then with a crowd. In `busy.sql`, every number stands for one particular transfer, so some of them arrive several times, and some at the same moment:

```sql
-- busy.sql: for pgbench. Each number stands for one transfer that never changes, so some come more than once.
\set k random(1, 30000)
DO $$
DECLARE
    accounts text[] := ARRAY['sales', 'card-1001', 'card-1002', 'card-1003', 'shop-north', 'shop-south'];
BEGIN
    PERFORM ledger.transfer(md5(:k::text)::uuid, accounts[:k % 6 + 1], accounts[(:k + :k / 6 % 5 + 1) % 6 + 1], :k % 3000 + 1);
EXCEPTION WHEN check_violation THEN
    NULL;                                   -- not enough on the card: the right answer
END $$;
```

```bash
pgbench -n -c 8 -T 5 -f busy.sql giftcards
psql -d giftcards -c 'SELECT * FROM ledger.problems'
```

And at last, the bad day: while it runs, cut all the connections.

```sql
SELECT count(pg_terminate_backend(pid)) FROM pg_stat_activity WHERE application_name = 'pgbench';
```

Eight transfers are broken off somewhere in the middle. `problems` stays empty, because a transaction that didn't reach `COMMIT` never happened. We also killed the whole server in the middle of the crowd (`docker kill`) and started it again: 5,927 transfers, no problems.

> [!INTERVIEW]
> *"How do you stop two people from spending the same money?"* Weak answer: "I check the balance first." Good answer: the check and the change have to be **one step** in the database: an `UPDATE` with the condition in its `WHERE`, a `CHECK` constraint, or a row lock taken before reading. Then add how you'd test it: with many clients at once.

## Practice

**1.** Repair `naive-buy.sql` with a single `UPDATE` and no constraint. How does the program find out whether it may hand over the goods?

:::solution
```sql
UPDATE card SET pence = pence - 100 WHERE id = 1 AND pence >= 100 RETURNING pence;
```

If a row comes back, the payment is made. If none does, there wasn't enough. When two tills try at once, the second waits for the first, and PostgreSQL then checks `pence >= 100` **again** with the new value. This is the shortest correct solution, and enough for many apps.
:::

**2.** Someone bought a card for 50.00 by mistake and wants the money back. `DELETE` isn't allowed. What do you do, and what if they've already spent 30.00?

:::answer
Make a transfer from the card to `sales` with a new id. For the whole 50.00 it fails, because `card_not_overdrawn` allows at most the 20.00 that are left. And that's right: the database has just answered the question before anyone at the counter had to.
:::

**3.** Every payment at shop-north changes the same row in `accounts`. What does that mean on a busy day? What could you change?

:::answer
All payments at shop-north wait for each other, since only one transaction at a time can hold the row. With short transactions, that's still thousands per second. If it isn't enough, leave out the stored balance for shops and compute it from `transfers` when somebody asks. Cards keep theirs, because only cards have a limit to check, and one card is hardly ever used twice at the same moment.
:::

**4.** Would SQLite have the problem from step 1?

:::answer
Not in that form. SQLite lets only one connection write at a time, and a transaction that has read old data gets an error (`database is locked`) when it then tries to write. Use `BEGIN IMMEDIATE`, so that you wait **before** reading. The constraints, the id and the history are just as useful there.
:::

## Project solution

:::solution schema.sql
```sql
-- schema.sql: gift cards that can't lose or invent money. PostgreSQL 15 or later.
\set ON_ERROR_STOP on
BEGIN;

CREATE SCHEMA ledger;
SET search_path = ledger;

CREATE TABLE accounts (
    id    text   PRIMARY KEY CHECK (id ~ '^[a-z0-9-]{3,40}$'),
    kind  text   NOT NULL CHECK (kind IN ('card', 'shop', 'sales')),
    pence bigint NOT NULL DEFAULT 0,
    CONSTRAINT card_not_overdrawn CHECK (kind <> 'card' OR pence >= 0)
);

CREATE TABLE transfers (
    id           uuid        PRIMARY KEY,                       -- made by the caller, before the first try
    from_account text        NOT NULL REFERENCES accounts,
    to_account   text        NOT NULL REFERENCES accounts,
    pence        bigint      NOT NULL CONSTRAINT sensible_amount CHECK (pence BETWEEN 1 AND 50000),
    at           timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT two_accounts CHECK (from_account <> to_account)
);
CREATE INDEX ON transfers (from_account, at);
CREATE INDEX ON transfers (to_account, at);

-- History is never changed. A mistake is put right with another transfer.
CREATE FUNCTION refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'transfers are never changed or deleted: make a new one that puts it right';
END $$;
CREATE TRIGGER transfers_are_final BEFORE UPDATE OR DELETE OR TRUNCATE ON transfers
    FOR EACH STATEMENT EXECUTE FUNCTION refuse_change();

-- The only way to move money. The same id again does nothing and says so.
CREATE FUNCTION transfer(p_id uuid, p_from text, p_to text, p_pence bigint) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = ledger, pg_temp AS $$
DECLARE
    earlier transfers;
BEGIN
    INSERT INTO transfers (id, from_account, to_account, pence) VALUES (p_id, p_from, p_to, p_pence)
    ON CONFLICT (id) DO NOTHING;
    IF NOT FOUND THEN
        SELECT * INTO STRICT earlier FROM transfers WHERE id = p_id;
        IF (earlier.from_account, earlier.to_account, earlier.pence) IS DISTINCT FROM (p_from, p_to, p_pence) THEN
            RAISE EXCEPTION 'transfer % was made before, with other details', p_id USING ERRCODE = 'unique_violation';
        END IF;
        RETURN 'repeated';
    END IF;

    PERFORM FROM accounts WHERE id IN (p_from, p_to) ORDER BY id FOR NO KEY UPDATE;    -- always in the same order
    UPDATE accounts SET pence = pence - p_pence WHERE id = p_from;
    UPDATE accounts SET pence = pence + p_pence WHERE id = p_to;
    RETURN 'done';
END $$;

-- Everything that must never be true. An empty result is good news.
CREATE VIEW problems AS
SELECT 'the balances do not add up to zero' AS problem, sum(pence)::text AS detail
FROM accounts HAVING sum(pence) <> 0
UNION ALL
SELECT 'the balance of ' || a.id || ' does not match its transfers', a.pence || ' instead of ' || t.pence
FROM accounts AS a
CROSS JOIN LATERAL (
    SELECT coalesce(sum(CASE WHEN to_account = a.id THEN pence ELSE -pence END), 0) AS pence
    FROM transfers WHERE a.id IN (from_account, to_account)
) AS t
WHERE a.pence <> t.pence;

-- The till may look, and may call transfer. Nothing else.
DO $$ BEGIN
    CREATE ROLE till NOLOGIN;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;
REVOKE ALL ON FUNCTION transfer FROM PUBLIC;
GRANT USAGE ON SCHEMA ledger TO till;
GRANT SELECT ON accounts, transfers, problems TO till;
GRANT EXECUTE ON FUNCTION transfer TO till;

INSERT INTO accounts (id, kind) VALUES
    ('sales', 'sales'), ('shop-north', 'shop'), ('shop-south', 'shop'),
    ('card-1001', 'card'), ('card-1002', 'card'), ('card-1003', 'card');

COMMIT;
```
:::

:::solution try.sql
```sql
-- try.sql: a day at the till, with everything that can go wrong
\set VERBOSITY terse
SET search_path = ledger;
SET ROLE till;

SELECT transfer('00000000-0000-4000-8000-000000000001', 'sales', 'card-1001', 5000);
SELECT transfer('00000000-0000-4000-8000-000000000002', 'card-1001', 'shop-north', 3000);
SELECT transfer('00000000-0000-4000-8000-000000000002', 'card-1001', 'shop-north', 3000);
SELECT transfer('00000000-0000-4000-8000-000000000002', 'card-1001', 'shop-north', 9999);
SELECT transfer('00000000-0000-4000-8000-000000000003', 'card-1001', 'shop-north', 4000);
SELECT transfer('00000000-0000-4000-8000-000000000004', 'card-1001', 'shop-north', -4000);
SELECT transfer('00000000-0000-4000-8000-000000000005', 'card-1001', 'card-9999', 100);
UPDATE accounts SET pence = 1000000 WHERE id = 'card-1001';
RESET ROLE;
DELETE FROM transfers;

SELECT id, pence FROM accounts WHERE pence <> 0 ORDER BY id;
SELECT * FROM problems;
```

`expected.txt` is its output, as shown in step 7.
:::

:::solution check.sh
```bash
#!/bin/sh
# check.sh: build the ledger in a scratch database, try to break it, and count the damage
set -eu
cd "$(dirname "$0")"
export PGDATABASE=giftcards_check PGOPTIONS='-c client_min_messages=warning'
dropdb --if-exists "$PGDATABASE"
createdb "$PGDATABASE"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

no_problems() {
    found=$(psql -XAt -c 'SELECT count(*) FROM ledger.problems')
    [ "$found" -eq 0 ] || { echo "$1: $found problems"; psql -X -c 'SELECT * FROM ledger.problems'; exit 1; }
    echo "$1: no problems in $(psql -XAt -c 'SELECT count(*) FROM ledger.transfers') transfers"
}

psql -Xq -f schema.sql
psql -Xa -f try.sql > "$work/try.txt" 2>&1
diff expected.txt "$work/try.txt"
no_problems "one after the other"

pgbench -n -c 8 -T 3 -f busy.sql > "$work/busy.txt" 2>&1
grep -q '^number of failed transactions: 0 ' "$work/busy.txt" || { cat "$work/busy.txt"; exit 1; }
no_problems "eight at once"

pgbench -n -c 8 -T 3 -f busy.sql > "$work/cut.txt" 2>&1 &
sleep 1
cut=$(psql -XAt -c "SELECT count(pg_terminate_backend(pid)) FROM pg_stat_activity WHERE application_name = 'pgbench'")
wait || true
no_problems "$cut connections cut in the middle"
echo "all checks passed"
```

It passes on PostgreSQL 16 and 19. The numbers of transfers differ from run to run.
:::

> [!CHALLENGE]
> Take the library from [S6](/tracks/sql-foundations/s06-postgresql-for-apps). Two members click "borrow" on the last copy at the same moment. Write a `pgbench` script that makes eight of them try, and a query that finds copies lent to two people. If it finds any, repair it in the database and not in the app. A partial unique index, `CREATE UNIQUE INDEX ... WHERE returned IS NULL`, may be all you need.

## Quick reference

| Need | Use |
|---|---|
| Take only if there's enough | `UPDATE ... SET n = n - 1 WHERE id = ... AND n >= 1 RETURNING n` |
| A rule for every program | `CONSTRAINT name CHECK (...)` |
| Harmless repeats | an id from the caller and `ON CONFLICT (id) DO NOTHING` |
| Lock before deciding | `SELECT ... ORDER BY id FOR NO KEY UPDATE` |
| History that stays | a trigger `BEFORE UPDATE OR DELETE OR TRUNCATE` that raises |
| One way in | `SECURITY DEFINER`, a fixed `search_path`, `REVOKE ... FROM PUBLIC` |
| Not wait for ever | `lock_timeout`, `statement_timeout`, `idle_in_transaction_session_timeout` |
| Many clients at once | `pgbench -n -c 8 -T 5 -f script.sql db` |
| What must never be true | a view that should be empty |

## Self-check

**Q1.** Why did `BEGIN ... COMMIT` not protect the first till?

:::answer
It made the update and the purchase belong together, and nothing more. By default, each statement sees what's committed at that moment, and nothing stops another transaction from changing the row after you've read it.
:::

**Q2.** The app checks the balance before it calls `transfer`. Is that pointless?

:::answer
No, it lets the app say "only 20.00 left" before anyone presses Pay. But it's a courtesy, and the answer may be out of date a moment later. The constraint decides.
:::

**Q3.** The till gets no answer after a payment. What should it do?

:::answer
Send the same transfer again, with the same id. `done` or `repeated`, either way it's paid once. A new id would be a second payment.
:::

**Q4.** `problems` is empty. What does that prove?

:::answer
That the balances fit the history, and that no money appeared or disappeared. It doesn't prove that every transfer was a real sale. If the app books the wrong amount, the ledger faithfully keeps the wrong amount.
:::
