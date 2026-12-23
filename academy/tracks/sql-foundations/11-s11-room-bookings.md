---
title: "S11: Rooms that can't be booked twice"
group: "Part 4: Scale and safety"
summary: "Meeting rooms in PostgreSQL: time ranges, a constraint that makes double bookings impossible, free gaps in one query, weekly meetings that survive the change to summer time, and eight people booking at once."
decks: [sql]
---
## What you'll build

The database for a booking system: meeting rooms, holiday flats, tennis courts, doctors, rental bikes. They all need the same promise: **nobody else gets it while it's yours.**

```text
$ sh check.sh
the examples: as expected
eight at once: 3719 bookings made, 0 overlaps
all checks passed
```

And they need the same answers. Which rooms are free from 12 to 1? Where's the next free hour? How full are we? With ordinary columns, each of those is a puzzle. With a **range type** it's a line or two.

You need PostgreSQL 15 or later, and `pgbench`, which comes with it. SQLite and MySQL don't have range types.

## What you'll learn

- When two periods overlap, and the shortest way to ask
- Range types and their operators
- **Exclusion constraints**: "no two rows may be like this"
- A trap with NULL in `CHECK`
- Free gaps with **multiranges**
- Local time, UTC, and the day with 23 hours
- Booking a series, and saying which dates didn't work

## Step 1: a booking that works

```bash
createdb rooms
```

```sql
-- naive.sql: rooms and bookings, the obvious way
DROP TABLE IF EXISTS booked;
CREATE TABLE booked (id int GENERATED ALWAYS AS IDENTITY, room int, starts timestamp, ends timestamp);
```

To book, first look whether anyone is there at that time, and then write it down. This is a `pgbench` script that does it for a random room at a random time:

```sql
-- naive-book.sql: look whether the room is free, then book it
\set room random(1, 5)
\set slot random(0, 199)
BEGIN;
SELECT count(*) AS taken FROM booked
WHERE room = :room
  AND starts < timestamp '2027-03-01 08:00' + (:slot + 4) * interval '15 minutes'
  AND ends   > timestamp '2027-03-01 08:00' + :slot * interval '15 minutes' \gset
\if :taken = 0
INSERT INTO booked (room, starts, ends)
VALUES (:room, timestamp '2027-03-01 08:00' + :slot * interval '15 minutes',
               timestamp '2027-03-01 08:00' + (:slot + 4) * interval '15 minutes');
\endif
COMMIT;
```

The `WHERE` is worth a moment. Two periods overlap in four ways: one starts inside the other, or ends inside it, or lies in it, or covers it. You don't need four conditions. They overlap if **each one starts before the other ends**. Try to draw two periods where that's true and they don't touch. You can't.

So the question is right. Now let eight people book at the same time:

```bash
psql -d rooms -f naive.sql
pgbench -n -c 8 -t 200 -f naive-book.sql rooms
```

Then count the pairs that overlap:

```sql
SELECT count(*) AS bookings,
       (SELECT count(*) FROM booked AS a
        JOIN booked AS b ON a.room = b.room AND a.id < b.id
                        AND a.starts < b.ends AND b.starts < a.ends) AS overlaps
FROM booked;
```

```text
 bookings | overlaps 
----------+----------
      202 |        6
```

Six times, two groups stand in front of the same door. Both asked, both heard "free", and both booked. A transaction doesn't help: neither can see what the other hasn't committed yet.

A `UNIQUE` constraint doesn't help either. It refuses two rows that are **equal**. 9:00 to 10:00 and 9:30 to 10:30 aren't equal, they only get in each other's way.

## Step 2: one column for a period

A **range** has a start and an end in one value:

```sql
SELECT tstzrange('2027-03-22 09:00+01', '2027-03-22 10:30+01');
```

`[` means that the start belongs to it, and `)` means that the end doesn't. That's exactly right for bookings. A meeting until 10:30 and one from 10:30 don't overlap, and there's no gap of a second between them.

| Operator | Question | Example with numbers |
|---|---|---|
| `&&` | do they overlap? | `int4range(1,5) && int4range(4,9)` is true |
| `@>` | does it contain this? | `int4range(1,5) @> 3` is true |
| `*` | which part do they share? | `int4range(1,5) * int4range(4,9)` is `[4,5)` |
| `-\|-` | does one start where the other ends? | `int4range(1,5) -\|- int4range(5,9)` is true |

`lower(r)` and `upper(r)` give the two ends back.

## Step 3: the rule

```sql
-- schema.sql: rooms that can't be booked twice
CREATE EXTENSION IF NOT EXISTS btree_gist;          -- lets one index hold numbers and ranges together

CREATE TABLE rooms (
    id    int  PRIMARY KEY,
    name  text NOT NULL UNIQUE,
    seats int  NOT NULL CHECK (seats > 0)
);

CREATE TABLE bookings (
    id           int         GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    room_id      int         NOT NULL REFERENCES rooms,
    person       text        NOT NULL CHECK (person ~ '^[a-z]{2,20}$'),
    during       tstzrange   NOT NULL,
    cancelled_at timestamptz,

    CONSTRAINT has_start_and_end CHECK (NOT lower_inf(during) AND NOT upper_inf(during)),
    CONSTRAINT start_is_included CHECK (lower_inc(during) AND NOT upper_inc(during)),
    CONSTRAINT sensible_length CHECK (upper(during) - lower(during) BETWEEN interval '15 minutes' AND interval '10 hours'),

    CONSTRAINT room_is_free EXCLUDE USING gist (room_id WITH =, during WITH &&) WHERE (cancelled_at IS NULL),
    CONSTRAINT person_is_free EXCLUDE USING gist (person WITH =, during WITH &&) WHERE (cancelled_at IS NULL)
);

-- The time from one local clock time to another, on one day in the office.
CREATE FUNCTION office_time(day date, starts time, ends time) RETURNS tstzrange
LANGUAGE sql STABLE AS $$
    SELECT tstzrange((day + starts) AT TIME ZONE 'Europe/Berlin', (day + ends) AT TIME ZONE 'Europe/Berlin')
$$;

INSERT INTO rooms VALUES (1, 'Ember', 4), (2, 'Forge', 8), (3, 'Kiln', 8), (4, 'Lantern', 20);
```

The heart of it is this line:

```sql
CONSTRAINT room_is_free EXCLUDE USING gist (room_id WITH =, during WITH &&) WHERE (cancelled_at IS NULL)
```

Read it as: *there may not be two rows where `room_id` is equal **and** `during` overlaps.* It's called an **exclusion constraint**. `UNIQUE` is the special case where every comparison is `=`.

- The second one, `person_is_free`, says that nobody can be in two rooms at once.
- `WHERE (cancelled_at IS NULL)` leaves cancelled bookings out. They stay in the table, so you can still see who cancelled what, and they don't block anything.
- It needs an index that understands overlaps. That's a **GiST** index. The extension `btree_gist` comes with PostgreSQL and teaches it to compare plain numbers and text as well.

```sql
INSERT INTO bookings (room_id, person, during) VALUES (1, 'alan', office_time('2027-03-22', '10:00', '11:00'));
```

```text
ERROR:  conflicting key value violates exclusion constraint "room_is_free"
```

If two people try at the same moment, the database makes the second one wait until the first has finished, and then refuses.

> [!NOTE]
> PostgreSQL 18 has another way to write it: `UNIQUE (room_id, during WITHOUT OVERLAPS)`. It's part of the SQL standard, and it does the same underneath. It has no `WHERE` for the cancelled ones, though.

### The check that wasn't one

`has_start_and_end` is in there because of a mistake of ours. The first version only had `sensible_length`, from 15 minutes to 10 hours. Then we tried a booking without an end:

```sql
INSERT INTO bookings (room_id, person, during) VALUES (4, 'alan', tstzrange('2027-03-22 10:00+01', NULL));
```

It was **accepted**, and the largest room was taken until the end of time. `upper(during)` is NULL there. NULL minus something is NULL, and "is NULL between 15 minutes and 10 hours?" is NULL as well.

> [!PITFALL]
> A `CHECK` refuses a row when the answer is **false**. NULL isn't false, so it passes. In a `WHERE` it's the other way round: only true gets through. Whenever something in a `CHECK` can be NULL, say what you want in that case.

We only noticed because the examples include the strange cases. Write down what should be **refused**, and try it.

## Step 4: which rooms are free?

```sql
SELECT r.name, r.seats
FROM rooms AS r
WHERE r.seats >= 4
  AND NOT EXISTS (
    SELECT FROM bookings AS b
    WHERE b.room_id = r.id AND b.cancelled_at IS NULL
      AND b.during && office_time('2027-03-22', '12:00', '13:00'))
ORDER BY r.seats, r.name;
```

```text
  name   | seats 
---------+-------
 Ember   |     4
 Forge   |     8
 Lantern |    20
```

"Free" means "there's no booking that overlaps", and that's how it's written. Sorting by size offers a small room first and keeps the large one for those who need it.

The constraint's index helps here too. With 400,000 bookings, looking into one room takes 0.1 ms:

```text
 Bitmap Heap Scan on bookings (actual rows=2 loops=1)
   ->  Bitmap Index Scan on room_is_free (actual rows=2 loops=1)
```

Write the same question with `lower(during) < ...` and `upper(during) > ...`, and it takes 24 ms, because the whole table is read. The index knows `&&`. It doesn't know that your two comparisons mean the same.

## Step 5: the gaps

"When is Forge free today?" is harder, because a gap isn't a row in any table. It's what's left when you take the bookings away from the day. So write that:

```sql
WITH day AS (SELECT office_time('2027-03-22', '08:00', '18:00') AS open),
taken AS (
    SELECT room_id, range_agg(during) AS times
    FROM bookings, day
    WHERE cancelled_at IS NULL AND during && open
    GROUP BY room_id
)
SELECT r.name, to_char(lower(gap), 'HH24:MI') AS free_from, to_char(upper(gap), 'HH24:MI') AS free_until
FROM rooms AS r
CROSS JOIN day
LEFT JOIN taken AS t ON t.room_id = r.id
CROSS JOIN LATERAL unnest(tstzmultirange(day.open) - coalesce(t.times, '{}')) AS gap
ORDER BY r.name, gap;
```

```text
  name   | free_from | free_until 
---------+-----------+------------
 Ember   | 08:00     | 09:00
 Ember   | 11:30     | 18:00
 Forge   | 08:00     | 09:30
 Forge   | 12:00     | 13:00
 Forge   | 14:00     | 18:00
 Kiln    | 17:00     | 18:00
 Lantern | 08:00     | 18:00
```

A **multirange** is a set of periods. `range_agg` collects all of a room's bookings into one and joins those that touch. The opening hours minus that set gives the gaps, and `unnest` makes a row of each.

Lantern has no bookings, so its `times` is NULL, and anything minus NULL is NULL. `coalesce(t.times, '{}')` turns that into the empty set. Without it, the emptiest room would be missing from the list of free rooms.

## Step 6: every Monday at nine

A weekly meeting sounds simple: take the first date and add seven days. Here it is on a server that runs in UTC, as most do:

```sql
SELECT monday::date AS day,
       (timestamptz '2027-03-15 09:00+01' + (monday - timestamp '2027-03-15')) AT TIME ZONE 'Europe/Berlin' AS seven_days_later,
       lower(office_time(monday::date, '09:00', '10:00')) AT TIME ZONE 'Europe/Berlin' AS nine_o_clock
FROM generate_series(timestamp '2027-03-15', '2027-04-05', '7 days') AS monday;
```

```text
    day     |  seven_days_later   |    nine_o_clock     
------------+---------------------+---------------------
 2027-03-15 | 2027-03-15 09:00:00 | 2027-03-15 09:00:00
 2027-03-22 | 2027-03-22 09:00:00 | 2027-03-22 09:00:00
 2027-03-29 | 2027-03-29 10:00:00 | 2027-03-29 09:00:00
 2027-04-05 | 2027-04-05 10:00:00 | 2027-04-05 09:00:00
```

On 28 March, Germany changes to summer time. That day has 23 hours, so "seven times 24 hours later" is ten o'clock. Everybody comes an hour late, and only half the year.

People mean the time **on the wall**. So do the counting with dates and wall time, and turn the result into a moment at the very end:

```sql
CREATE FUNCTION office_time(day date, starts time, ends time) RETURNS tstzrange
LANGUAGE sql STABLE AS $$
    SELECT tstzrange((day + starts) AT TIME ZONE 'Europe/Berlin', (day + ends) AT TIME ZONE 'Europe/Berlin')
$$;
```

`timestamp AT TIME ZONE 'Europe/Berlin'` says "this is what the clock in Berlin shows" and gives the moment. Always use the name of a place. `+01` is only right for half the year.

The bookings themselves are stored as moments, with `timestamptz`. That's right for something that **has** a fixed time. For a rule such as "every Monday at nine, from now on", store the weekday, the time and the time zone, because governments do change their clocks.

## Step 7: book the series

One of the four Mondays may be taken. What should happen then? Usually: book the others and tell the person.

```sql
WITH wanted AS (
    SELECT monday::date AS day, office_time(monday::date, '09:00', '10:00') AS during
    FROM generate_series(timestamp '2027-03-15', '2027-04-05', '7 days') AS monday
), booked AS (
    INSERT INTO bookings (room_id, person, during)
    SELECT 1, 'barbara', during FROM wanted
    ON CONFLICT DO NOTHING
    RETURNING during
)
SELECT w.day, CASE WHEN b.during IS NULL THEN 'taken' ELSE 'booked' END AS result
FROM wanted AS w LEFT JOIN booked AS b USING (during)
ORDER BY w.day;
```

```text
    day     | result 
------------+--------
 2027-03-15 | booked
 2027-03-22 | taken
 2027-03-29 | booked
 2027-04-05 | booked
```

`ON CONFLICT DO NOTHING` works with exclusion constraints too. `RETURNING` lists what was really stored, and the join shows what's missing.

If you'd rather have all or nothing, leave out the `ON CONFLICT` line. Then the first conflict stops the whole statement.

## Step 8: how full are we?

```sql
WITH day AS (SELECT office_time('2027-03-22', '08:00', '18:00') AS open),
taken AS (
    SELECT room_id, range_agg(during) AS times
    FROM bookings, day
    WHERE cancelled_at IS NULL AND during && open
    GROUP BY room_id
)
SELECT r.name, to_char(lower(gap), 'HH24:MI') AS free_from, to_char(upper(gap), 'HH24:MI') AS free_until
FROM rooms AS r
CROSS JOIN day
LEFT JOIN taken AS t ON t.room_id = r.id
CROSS JOIN LATERAL unnest(tstzmultirange(day.open) - coalesce(t.times, '{}')) AS gap
ORDER BY r.name, gap;

-- every Monday at 9, across the change to summer time, on a server that runs in UTC
SET timezone = 'UTC';
SELECT monday::date AS day,
       (timestamptz '2027-03-15 09:00+01' + (monday - timestamp '2027-03-15')) AT TIME ZONE 'Europe/Berlin' AS seven_days_later,
       lower(office_time(monday::date, '09:00', '10:00')) AT TIME ZONE 'Europe/Berlin' AS nine_o_clock
FROM generate_series(timestamp '2027-03-15', '2027-04-05', '7 days') AS monday;
SET timezone = 'Europe/Berlin';
SELECT upper(d) - lower(d) AS length_of_the_day FROM office_time('2027-03-28', '00:00', '24:00') AS d;

-- a series: book what's possible and say what isn't
WITH wanted AS (
    SELECT monday::date AS day, office_time(monday::date, '09:00', '10:00') AS during
    FROM generate_series(timestamp '2027-03-15', '2027-04-05', '7 days') AS monday
), booked AS (
    INSERT INTO bookings (room_id, person, during)
    SELECT 1, 'barbara', during FROM wanted
    ON CONFLICT DO NOTHING
    RETURNING during
)
SELECT w.day, CASE WHEN b.during IS NULL THEN 'taken' ELSE 'booked' END AS result
FROM wanted AS w LEFT JOIN booked AS b USING (during)
ORDER BY w.day;

-- how full are the rooms?
WITH day AS (SELECT office_time('2027-03-22', '08:00', '18:00') AS open)
SELECT r.name,
       coalesce(sum(upper(b.during * open) - lower(b.during * open)), '0') AS booked,
       round(100 * extract(epoch FROM coalesce(sum(upper(b.during * open) - lower(b.during * open)), '0'))
             / extract(epoch FROM upper(open) - lower(open))) AS percent
FROM rooms AS r
CROSS JOIN day
LEFT JOIN bookings AS b ON b.room_id = r.id AND b.cancelled_at IS NULL AND b.during && open
GROUP BY r.name, open
ORDER BY percent DESC, r.name;
```

```text
  name   |  booked  | percent 
---------+----------+---------
 Kiln    | 09:00:00 |      90
 Forge   | 03:30:00 |      35
 Ember   | 02:30:00 |      25
 Lantern | 00:00:00 |       0
```

`during * open` is the part of the booking inside the opening hours. Someone who stays until 8 in the evening doesn't push a room over 100 %.

And how many rooms are in use **at the same time**? That tells you whether you need another one:

```sql
WITH changes AS (
    SELECT lower(during) AS at, 1 AS change FROM bookings WHERE cancelled_at IS NULL
    UNION ALL
    SELECT upper(during), -1 FROM bookings WHERE cancelled_at IS NULL
), counted AS (
    SELECT at, sum(sum(change)) OVER (ORDER BY at) AS in_use FROM changes GROUP BY at
)
SELECT at, in_use FROM counted ORDER BY in_use DESC, at LIMIT 3;
```

```text
           at           | in_use 
------------------------+--------
 2027-03-22 09:30:00+01 |      3
 2027-03-22 10:30:00+01 |      3
 2027-03-22 09:00:00+01 |      2
```

Every start is +1 and every end is −1. Put them in order and keep a running total. The inner `sum` comes first: at 10:30 one meeting ends and another begins, and those have to be added up before the total moves on. The same trick counts callers on a hotline or people in a building.

## Step 9: try to break it

`check.sh`, in the solution, builds everything in a new database. It runs all the examples, including the ones that must fail, and compares every line with `expected.txt`. Then eight clients book and cancel at random for five seconds:

```sql
-- busy.sql: book a random hour, or cancel something
\set room random(1, 4)
\set slot random(0, 1999)
\set who random(0, 25)
INSERT INTO bookings (room_id, person, during)
SELECT :room, 'person' || chr(97 + :who), tstzrange(t, t + interval '1 hour')
FROM (SELECT timestamptz '2027-06-01 08:00+02' + :slot * interval '15 minutes') AS slot(t)
ON CONFLICT DO NOTHING;
\set dice random(1, 5)
\if :dice = 1
UPDATE bookings SET cancelled_at = now() WHERE id = (SELECT max(id) FROM bookings) AND cancelled_at IS NULL;
\endif
```

At the end, `overlaps.sql` looks for pairs that shouldn't exist, with a plain join that doesn't rely on the constraint:

```sql
-- overlaps.sql: how often are two people in one room, or one person in two rooms?
SELECT count(*) AS overlaps
FROM bookings AS a
JOIN bookings AS b ON a.id < b.id AND a.during && b.during AND (a.room_id = b.room_id OR a.person = b.person)
WHERE a.cancelled_at IS NULL AND b.cancelled_at IS NULL;
```

> [!INTERVIEW]
> *"How do you prevent double bookings?"* Many people answer "check first, in a transaction". Say why that fails when two do it at once. Then offer the constraint. If the database has no exclusion constraints, the next best answer is to lock the room's row (`SELECT ... FROM rooms WHERE id = 1 FOR UPDATE`) before you check, so that bookings for one room happen one after the other.

## Practice

**1.** Somebody wants an exclusion constraint so that a room can have at most **three** groups at the same time. Does that work?

:::answer
No. An exclusion constraint compares two rows at a time and refuses the pair. "At most three" depends on more than two rows. A simple way is to number the places: `place` from 1 to 3, and the constraint on `room_id`, `place` and `during`. Three bookings then fit next to each other, and a fourth finds no free place.
:::

**2.** Find the next free hour after 11:00 in a room for 8 to 12 people.

:::hint
Start from the query in step 5. The day can start at 11:00.
:::

:::solution
```sql
WITH day AS (SELECT office_time('2027-03-22', '11:00', '18:00') AS open),
taken AS (
    SELECT room_id, range_agg(during) AS times
    FROM bookings WHERE cancelled_at IS NULL GROUP BY room_id
)
SELECT r.name, lower(gap) AS free_from
FROM rooms AS r
CROSS JOIN day
LEFT JOIN taken AS t ON t.room_id = r.id
CROSS JOIN LATERAL unnest(tstzmultirange(day.open) - coalesce(t.times, '{}')) AS gap
WHERE r.seats BETWEEN 8 AND 12 AND upper(gap) - lower(gap) >= interval '1 hour'
ORDER BY lower(gap), r.seats, r.name
LIMIT 1;
```

```text
 name  |       free_from        
-------+------------------------
 Forge | 2027-03-22 12:00:00+01
```

By the time you've read it, somebody may have booked it. That's fine. Try to book it, and if the constraint says no, ask again.
:::

**3.** The morning in Ember and the morning in Forge should swap rooms. `UPDATE bookings SET room_id = 3 - room_id WHERE room_id IN (1, 2)` fails, although there would be no conflict afterwards. Why, and what can you do?

:::hint
When is the constraint checked: after each row, or at the end? Look for `DEFERRABLE`.
:::

:::solution
It's checked after each row. The first one arrives in Forge while Forge's own booking is still there. A constraint can wait until the end of the transaction if it was made for that:

```sql
ALTER TABLE bookings DROP CONSTRAINT room_is_free,
    ADD CONSTRAINT room_is_free EXCLUDE USING gist (room_id WITH =, during WITH &&)
    WHERE (cancelled_at IS NULL) DEFERRABLE;
BEGIN;
SET CONSTRAINTS room_is_free DEFERRED;
UPDATE bookings SET room_id = 3 - room_id WHERE room_id IN (1, 2) AND cancelled_at IS NULL;
COMMIT;
```

It has a price. After this change, step 7 fails:

```text
ERROR:  ON CONFLICT does not support deferrable unique constraints/exclusion constraints as arbiters
```

If you need both, keep the constraint as it was, and swap in one transaction by cancelling the old bookings and making new ones.
:::

## Project solution

`schema.sql` is in step 3, `busy.sql` and `overlaps.sql` in step 9.

:::solution try.sql
```sql
-- try.sql: everything from the lesson, in order. check.sh compares the output with expected.txt
\set VERBOSITY terse
SET timezone = 'Europe/Berlin';
SET datestyle = 'ISO';

-- bookings, and what the constraints refuse
INSERT INTO bookings (room_id, person, during) VALUES
    (1, 'ada',   office_time('2027-03-22', '09:00', '10:30')),
    (1, 'grace', office_time('2027-03-22', '10:30', '11:00')),
    (2, 'linus', office_time('2027-03-22', '09:30', '12:00')),
    (2, 'grace', office_time('2027-03-22', '13:00', '14:00')),
    (3, 'edsger', office_time('2027-03-22', '08:00', '17:00'));
INSERT INTO bookings (room_id, person, during) VALUES (1, 'alan', office_time('2027-03-22', '10:00', '11:00'));
INSERT INTO bookings (room_id, person, during) VALUES (4, 'ada', office_time('2027-03-22', '10:00', '11:00'));
INSERT INTO bookings (room_id, person, during) VALUES (4, 'alan', office_time('2027-03-22', '10:00', '10:00'));
INSERT INTO bookings (room_id, person, during) VALUES (4, 'alan', office_time('2027-03-22', '11:00', '10:00'));
INSERT INTO bookings (room_id, person, during) VALUES (4, 'alan', tstzrange('2027-03-22 10:00+01', NULL));

-- cancelling makes room
UPDATE bookings SET cancelled_at = '2027-03-20 12:00+01' WHERE room_id = 1 AND person = 'grace';
INSERT INTO bookings (room_id, person, during) VALUES (1, 'alan', office_time('2027-03-22', '10:30', '11:30'));

-- which rooms are free?
SELECT r.name, r.seats
FROM rooms AS r
WHERE r.seats >= 4
  AND NOT EXISTS (
    SELECT FROM bookings AS b
    WHERE b.room_id = r.id AND b.cancelled_at IS NULL
      AND b.during && office_time('2027-03-22', '12:00', '13:00'))
ORDER BY r.seats, r.name;

-- the gaps
WITH day AS (SELECT office_time('2027-03-22', '08:00', '18:00') AS open),
taken AS (
    SELECT room_id, range_agg(during) AS times
    FROM bookings, day
    WHERE cancelled_at IS NULL AND during && open
    GROUP BY room_id
)
SELECT r.name, to_char(lower(gap), 'HH24:MI') AS free_from, to_char(upper(gap), 'HH24:MI') AS free_until
FROM rooms AS r
CROSS JOIN day
LEFT JOIN taken AS t ON t.room_id = r.id
CROSS JOIN LATERAL unnest(tstzmultirange(day.open) - coalesce(t.times, '{}')) AS gap
ORDER BY r.name, gap;

-- every Monday at 9, across the change to summer time, on a server that runs in UTC
SET timezone = 'UTC';
SELECT monday::date AS day,
       (timestamptz '2027-03-15 09:00+01' + (monday - timestamp '2027-03-15')) AT TIME ZONE 'Europe/Berlin' AS seven_days_later,
       lower(office_time(monday::date, '09:00', '10:00')) AT TIME ZONE 'Europe/Berlin' AS nine_o_clock
FROM generate_series(timestamp '2027-03-15', '2027-04-05', '7 days') AS monday;
SET timezone = 'Europe/Berlin';
SELECT upper(d) - lower(d) AS length_of_the_day FROM office_time('2027-03-28', '00:00', '24:00') AS d;

-- a series: book what's possible and say what isn't
WITH wanted AS (
    SELECT monday::date AS day, office_time(monday::date, '09:00', '10:00') AS during
    FROM generate_series(timestamp '2027-03-15', '2027-04-05', '7 days') AS monday
), booked AS (
    INSERT INTO bookings (room_id, person, during)
    SELECT 1, 'barbara', during FROM wanted
    ON CONFLICT DO NOTHING
    RETURNING during
)
SELECT w.day, CASE WHEN b.during IS NULL THEN 'taken' ELSE 'booked' END AS result
FROM wanted AS w LEFT JOIN booked AS b USING (during)
ORDER BY w.day;

-- how full are the rooms?
WITH day AS (SELECT office_time('2027-03-22', '08:00', '18:00') AS open)
SELECT r.name,
       coalesce(sum(upper(b.during * open) - lower(b.during * open)), '0') AS booked,
       round(100 * extract(epoch FROM coalesce(sum(upper(b.during * open) - lower(b.during * open)), '0'))
             / extract(epoch FROM upper(open) - lower(open))) AS percent
FROM rooms AS r
CROSS JOIN day
LEFT JOIN bookings AS b ON b.room_id = r.id AND b.cancelled_at IS NULL AND b.during && open
GROUP BY r.name, open
ORDER BY percent DESC, r.name;

-- how many rooms are in use at the same time?
WITH changes AS (
    SELECT lower(during) AS at, 1 AS change FROM bookings WHERE cancelled_at IS NULL
    UNION ALL
    SELECT upper(during), -1 FROM bookings WHERE cancelled_at IS NULL
), counted AS (
    SELECT at, sum(sum(change)) OVER (ORDER BY at) AS in_use FROM changes GROUP BY at
)
SELECT at, in_use FROM counted ORDER BY in_use DESC, at LIMIT 3;
```
:::

:::solution expected.txt
```text
ERROR:  conflicting key value violates exclusion constraint "room_is_free"
ERROR:  conflicting key value violates exclusion constraint "person_is_free"
ERROR:  new row for relation "bookings" violates check constraint "start_is_included"
ERROR:  range lower bound must be less than or equal to range upper bound
ERROR:  new row for relation "bookings" violates check constraint "has_start_and_end"
  name   | seats 
---------+-------
 Ember   |     4
 Forge   |     8
 Lantern |    20
(3 rows)

  name   | free_from | free_until 
---------+-----------+------------
 Ember   | 08:00     | 09:00
 Ember   | 11:30     | 18:00
 Forge   | 08:00     | 09:30
 Forge   | 12:00     | 13:00
 Forge   | 14:00     | 18:00
 Kiln    | 17:00     | 18:00
 Lantern | 08:00     | 18:00
(7 rows)

    day     |  seven_days_later   |    nine_o_clock     
------------+---------------------+---------------------
 2027-03-15 | 2027-03-15 09:00:00 | 2027-03-15 09:00:00
 2027-03-22 | 2027-03-22 09:00:00 | 2027-03-22 09:00:00
 2027-03-29 | 2027-03-29 10:00:00 | 2027-03-29 09:00:00
 2027-04-05 | 2027-04-05 10:00:00 | 2027-04-05 09:00:00
(4 rows)

 length_of_the_day 
-------------------
 23:00:00
(1 row)

    day     | result 
------------+--------
 2027-03-15 | booked
 2027-03-22 | taken
 2027-03-29 | booked
 2027-04-05 | booked
(4 rows)

  name   |  booked  | percent 
---------+----------+---------
 Kiln    | 09:00:00 |      90
 Forge   | 03:30:00 |      35
 Ember   | 02:30:00 |      25
 Lantern | 00:00:00 |       0
(4 rows)

           at           | in_use 
------------------------+--------
 2027-03-22 09:30:00+01 |      3
 2027-03-22 10:30:00+01 |      3
 2027-03-22 09:00:00+01 |      2
(3 rows)
```
:::

:::solution check.sh
```bash
#!/bin/sh
# check.sh: build it in a scratch database, try everything, then let eight people book at once
set -eu
cd "$(dirname "$0")"
export PGDATABASE=rooms_check PGOPTIONS='-c client_min_messages=warning'
dropdb --if-exists "$PGDATABASE"
createdb "$PGDATABASE"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

psql -Xq -v ON_ERROR_STOP=1 -f schema.sql
psql -Xq -f try.sql 2>&1 | sed 's/^psql:try.sql:[0-9]*: //' > "$work/try.txt"
diff expected.txt "$work/try.txt"
echo "the examples: as expected"

pgbench -n -c 8 -T 5 -f busy.sql > "$work/busy.txt" 2>&1 || { cat "$work/busy.txt"; exit 1; }
made=$(psql -XAt -c 'SELECT count(*) FROM bookings')
found=$(psql -XAt -f overlaps.sql)
echo "eight at once: $made bookings made, $found overlaps"
[ "$found" -eq 0 ] && [ "$made" -gt 1000 ]
echo "all checks passed"
```
:::

> [!CHALLENGE]
> A room needs 15 minutes of cleaning after each booking, and only in Forge. Where do you store that? The constraint must see the longer period, but people should still see the real end of their meeting. If you try a generated column, PostgreSQL refuses, and its message tells you something interesting about adding time to a `timestamptz`.

## Quick reference

| Need | Use |
|---|---|
| A period | `tstzrange(start, end)`, the end isn't included |
| Do they overlap? | `a && b`, or `a.start < b.end AND b.start < a.end` |
| No two may overlap | `EXCLUDE USING gist (room_id WITH =, during WITH &&)` |
| Only for some rows | `... WHERE (cancelled_at IS NULL)` |
| Plain columns in a GiST index | `CREATE EXTENSION btree_gist` |
| Many periods as one value | `range_agg(during)` |
| What's left over | `tstzmultirange(day) - range_agg(during)` |
| Wall time to a moment | `(day + time) AT TIME ZONE 'Europe/Berlin'` |
| Store what's possible | `ON CONFLICT DO NOTHING RETURNING ...` |

## Self-check

**Q1.** Why does the end of a booking not belong to it?

:::answer
So that the next one can start at that very moment. If both ends were included, 9:00 to 10:00 and 10:00 to 11:00 would overlap at 10:00 exactly.
:::

**Q2.** Why doesn't it help to put "look, then book" in a transaction?

:::answer
Two transactions can look at the same time. Neither sees the other's booking, because it hasn't been committed yet. The constraint is checked when the row is written, and the second one has to wait for the first.
:::

**Q3.** `CHECK (upper(during) - lower(during) < interval '10 hours')` accepts a booking without an end. Why?

:::answer
Without an end, `upper` is NULL, so the whole comparison is NULL. A `CHECK` only refuses false.
:::

**Q4.** Why does `office_time` take a date and a time and not a `timestamptz`?

:::answer
People agree on the time on the wall. Turning date and wall time into a moment has to be done for each day, because the distance to UTC isn't the same all year.
:::
