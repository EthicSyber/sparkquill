---
title: "S2: Members and loans"
group: "Part 1: Your first databases"
summary: Add members and loans to the library, then answer real questions with joins, LEFT JOIN, GROUP BY and HAVING, date comparisons, and a checkout that can't lend a book that isn't on the shelf.
labs: [bash-basics]
---
## What you'll build

The library starts lending. You'll add **members** and **loans** to the S1 database, then write the reports the front desk needs every day:

```text
$ sqlite3 -box library.db < desk.sql
┌────────────┬─────────────────────────────────┬────────────┬──────────────┐
│   member   │              book               │   due_on   │ days_overdue │
├────────────┼─────────────────────────────────┼────────────┼──────────────┤
│ Leo Park   │ Snow Crash                      │ 2026-03-03 │ 12           │
│ Tom Okafor │ Stories of Your Life and Others │ 2026-03-13 │ 2            │
└────────────┴─────────────────────────────────┴────────────┴──────────────┘
...
```

and a checkout statement that refuses to lend a book when every copy is out.

## What you'll learn

- A table that links two others (`loans` points at a book **and** a member)
- `JOIN` to combine tables, and `LEFT JOIN` to keep rows with no match
- `GROUP BY` with `COUNT`, and `HAVING` to filter groups
- `IS NULL` for "not returned yet"
- Comparing and subtracting dates, in SQLite and PostgreSQL
- A **CTE** (`WITH`) to name a step of a query
- `INSERT ... SELECT` with a condition, so a check and a change happen in one statement

Start from your S1 `catalogue.sql` (with the Step 6 changes).


## Step 1: the new tables

A loan is a fact about a book **and** a member: who borrowed what, when, when it's due, and when (if ever) it came back.

```sql
CREATE TABLE members (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL,
    email   TEXT NOT NULL UNIQUE,
    joined  TEXT NOT NULL                  -- 'YYYY-MM-DD'
) STRICT;

CREATE TABLE loans (
    id           INTEGER PRIMARY KEY,
    book_id      INTEGER NOT NULL REFERENCES books(id),
    member_id    INTEGER NOT NULL REFERENCES members(id),
    loaned_on    TEXT NOT NULL,
    due_on       TEXT NOT NULL,
    returned_on  TEXT,                     -- NULL while the book is out
    CHECK (due_on > loaned_on),
    CHECK (returned_on IS NULL OR returned_on >= loaned_on)
) STRICT;
```

```sql
CREATE TABLE members (
    id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name    text NOT NULL,
    email   text NOT NULL UNIQUE,
    joined  date NOT NULL
);

CREATE TABLE loans (
    id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    book_id      integer NOT NULL REFERENCES books(id),
    member_id    integer NOT NULL REFERENCES members(id),
    loaned_on    date NOT NULL,
    due_on       date NOT NULL,
    returned_on  date,
    CHECK (due_on > loaned_on),
    CHECK (returned_on IS NULL OR returned_on >= loaned_on)
);
```

PostgreSQL has a real `date` type. SQLite stores dates as text in ISO format, `'2026-03-15'`, which sorts and compares correctly as text because the year comes first. The `CHECK`s compare dates the same way in both.

## Step 2: members and their loans

```sql
INSERT INTO members (name, email, joined) VALUES
    ('Nadia Rahman', 'nadia@example.org', '2025-11-02'),
    ('Leo Park', 'leo@example.org', '2025-12-14'),
    ('Sofia Alvarez', 'sofia@example.org', '2026-01-03'),
    ('Tom Okafor', 'tom@example.org', '2026-01-20'),
    ('Mina Sato', 'mina@example.org', '2026-03-01');

INSERT INTO loans (book_id, member_id, loaned_on, due_on, returned_on) VALUES
    (4, 1, '2026-01-05', '2026-01-26', '2026-01-20'),
    (2, 2, '2026-01-08', '2026-01-29', '2026-02-02'),
    (4, 3, '2026-01-15', '2026-02-05', '2026-02-03'),
    (8, 1, '2026-02-02', '2026-02-23', '2026-02-21'),
    (10, 2, '2026-02-10', '2026-03-03', NULL),
    (1, 3, '2026-02-14', '2026-03-07', '2026-03-01'),
    (12, 4, '2026-02-20', '2026-03-13', NULL),
    (6, 3, '2026-03-01', '2026-03-22', NULL),
    (3, 4, '2026-03-02', '2026-03-23', NULL),
    (8, 2, '2026-03-05', '2026-03-26', NULL),
    (9, 1, '2026-03-10', '2026-03-31', NULL);
```

Eleven loans, six of them still out. Mina joined recently and hasn't borrowed anything yet.

## Step 3: JOIN the tables back together

A loan row on its own is just numbers:

```sql
SELECT * FROM loans WHERE returned_on IS NULL ORDER BY id;
```

```text
 id | book_id | member_id | loaned_on  |   due_on   | returned_on
----+---------+-----------+------------+------------+-------------
  5 |      10 |         2 | 2026-02-10 | 2026-03-03 | NULL
  7 |      12 |         4 | 2026-02-20 | 2026-03-13 | NULL
  8 |       6 |         3 | 2026-03-01 | 2026-03-22 | NULL
  9 |       3 |         4 | 2026-03-02 | 2026-03-23 | NULL
 10 |       8 |         2 | 2026-03-05 | 2026-03-26 | NULL
 11 |       9 |         1 | 2026-03-10 | 2026-03-31 | NULL
(6 rows)
```

A **join** looks up the matching row in another table. `JOIN books AS b ON b.id = l.book_id` means "for each loan, find the book whose id is the loan's `book_id`":

```sql
SELECT m.name AS member, b.title AS book, l.due_on
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
JOIN members AS m ON m.id = l.member_id
WHERE l.returned_on IS NULL
ORDER BY l.due_on;
```

```text
     member    |               book              |   due_on
---------------+---------------------------------+------------
 Leo Park      | Snow Crash                      | 2026-03-03
 Tom Okafor    | Stories of Your Life and Others | 2026-03-13
 Sofia Alvarez | Kindred                         | 2026-03-22
 Tom Okafor    | The Dispossessed                | 2026-03-23
 Leo Park      | Neuromancer                     | 2026-03-26
 Nadia Rahman  | Frankenstein                    | 2026-03-31
(6 rows)
```

`l`, `b` and `m` are **aliases**, short names for the tables. Once a table has an alias, use it for every column: `b.title`, not `title`. [Joins](/sql-reference/joins) covers the details.

## Step 4: what's overdue?

"Overdue" means not returned and due before today. The reports use a fixed "today" of `2026-03-15` so your answers match the page; in real use, write `CURRENT_DATE` (both engines) instead.

```sql
SELECT m.name AS member, b.title AS book, l.due_on
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
JOIN members AS m ON m.id = l.member_id
WHERE l.returned_on IS NULL
  AND l.due_on < '2026-03-15'
ORDER BY l.due_on;
```

```text
   member   |               book              |   due_on
------------+---------------------------------+------------
 Leo Park   | Snow Crash                      | 2026-03-03
 Tom Okafor | Stories of Your Life and Others | 2026-03-13
(2 rows)
```

How many days overdue is where the engines differ. PostgreSQL subtracts dates and gives a number of days:

```sql
SELECT m.name AS member, b.title AS book, l.due_on,
       DATE '2026-03-15' - l.due_on AS days_overdue
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
JOIN members AS m ON m.id = l.member_id
WHERE l.returned_on IS NULL AND l.due_on < '2026-03-15'
ORDER BY days_overdue DESC;
```

```text
   member   |               book              |   due_on   | days_overdue
------------+---------------------------------+------------+--------------
 Leo Park   | Snow Crash                      | 2026-03-03 |           12
 Tom Okafor | Stories of Your Life and Others | 2026-03-13 |            2
(2 rows)
```

SQLite turns dates into day numbers with `julianday()` and subtracts those:

```sql
SELECT m.name AS member, b.title AS book, l.due_on,
       CAST(julianday('2026-03-15') - julianday(l.due_on) AS INTEGER) AS days_overdue
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
JOIN members AS m ON m.id = l.member_id
WHERE l.returned_on IS NULL AND l.due_on < '2026-03-15'
ORDER BY days_overdue DESC;
```

```text
   member   |               book              |   due_on   | days_overdue
------------+---------------------------------+------------+--------------
 Leo Park   | Snow Crash                      | 2026-03-03 |           12
 Tom Okafor | Stories of Your Life and Others | 2026-03-13 |            2
(2 rows)
```

> [!NOTE]
> Writing `'2026-03-15'` works in PostgreSQL's comparison because it converts the text to a `date` to match `due_on`. For arithmetic it needs to be told: `DATE '2026-03-15'`. See [functions and expressions](/sql-reference/functions-and-expressions) for more date functions in both engines.

## Step 5: GROUP BY, and members with no loans

How many loans has each member taken out? `GROUP BY` makes one row per member, and `COUNT` counts the loans in each group:

```sql
SELECT m.name, COUNT(*) AS loans
FROM members AS m
JOIN loans AS l ON l.member_id = m.id
GROUP BY m.id, m.name
ORDER BY loans DESC, m.name;
```

```text
      name     | loans
---------------+-------
 Leo Park      |     3
 Nadia Rahman  |     3
 Sofia Alvarez |     3
 Tom Okafor    |     2
(4 rows)
```

Mina is missing. A `JOIN` keeps only members **with** a matching loan. A `LEFT JOIN` keeps every member, with NULLs where there's no loan. Count `l.id` (NULL for Mina, so it counts 0), not `*`:

```sql
SELECT m.name, COUNT(l.id) AS loans
FROM members AS m
LEFT JOIN loans AS l ON l.member_id = m.id
GROUP BY m.id, m.name
ORDER BY loans DESC, m.name;
```

```text
      name     | loans
---------------+-------
 Leo Park      |     3
 Nadia Rahman  |     3
 Sofia Alvarez |     3
 Tom Okafor    |     2
 Mina Sato     |     0
(5 rows)
```

`HAVING` filters groups the way `WHERE` filters rows. Members with two or more books out right now:

```sql
SELECT m.name, COUNT(*) AS books_out
FROM members AS m
JOIN loans AS l ON l.member_id = m.id
WHERE l.returned_on IS NULL
GROUP BY m.id, m.name
HAVING COUNT(*) >= 2
ORDER BY m.name;
```

```text
    name    | books_out
------------+-----------
 Leo Park   |         2
 Tom Okafor |         2
(2 rows)
```

`WHERE` runs first (keep only loans that are out), then the grouping, then `HAVING` (keep only groups of two or more). See [aggregates and GROUP BY](/sql-reference/aggregates-and-group-by).

## Step 6: copies on the shelf

A book is available when it has more copies than loans currently out. That's two steps: count the loans out per book, then compare with `copies`. A **CTE** names the first step so the second can use it like a table:

```sql
WITH out_now AS (
    SELECT book_id, COUNT(*) AS n
    FROM loans
    WHERE returned_on IS NULL
    GROUP BY book_id
)
SELECT b.title, b.copies, COALESCE(o.n, 0) AS out, b.copies - COALESCE(o.n, 0) AS on_shelf
FROM books AS b
LEFT JOIN out_now AS o ON o.book_id = b.id
WHERE o.n IS NOT NULL
ORDER BY on_shelf, b.title;
```

```text
              title              | copies | out | on_shelf
---------------------------------+--------+-----+----------
 Frankenstein                    |      1 |   1 |        0
 Snow Crash                      |      1 |   1 |        0
 The Dispossessed                |      1 |   1 |        0
 Kindred                         |      2 |   1 |        1
 Stories of Your Life and Others |      2 |   1 |        1
 Neuromancer                     |      4 |   1 |        3
(6 rows)
```

`COALESCE(o.n, 0)` turns "no loans out" (NULL from the `LEFT JOIN`) into 0. The `WHERE o.n IS NOT NULL` keeps the list short for the page; remove it to see every book. *Frankenstein*, *Snow Crash* and *The Dispossessed* have no copy left on the shelf.

## Step 7: a checkout that checks

A program might check availability with one query, then insert a loan with another. Between the two, someone else could borrow the last copy. Do the check **inside** the insert: `INSERT ... SELECT` inserts whatever rows the `SELECT` returns, and the `WHERE` returns none if no copy is free.

Tom asks for *Frankenstein* (book 9):

```sql
INSERT INTO loans (book_id, member_id, loaned_on, due_on)
SELECT b.id, 4, '2026-03-15', '2026-04-05'
FROM books AS b
WHERE b.id = 9
  AND b.copies > (SELECT COUNT(*) FROM loans WHERE book_id = b.id AND returned_on IS NULL)
RETURNING id, book_id;
```

```text
 id | book_id
----+---------
(0 rows)
```

No row came back: no loan was made, so the program tells Tom it's out. He takes *Foundation* (book 4, three copies) instead:

```sql
INSERT INTO loans (book_id, member_id, loaned_on, due_on)
SELECT b.id, 4, '2026-03-15', '2026-04-05'
FROM books AS b
WHERE b.id = 4
  AND b.copies > (SELECT COUNT(*) FROM loans WHERE book_id = b.id AND returned_on IS NULL)
RETURNING id, book_id;
```

```text
 id | book_id
----+---------
 12 |       4
(1 row)
```

> [!NOTE]
> One statement is atomic, so this is safe in SQLite, which only lets one writer in at a time. In PostgreSQL, two checkouts at the same instant could still both see one free copy under the default isolation level. [Transactions](/sql-reference/transactions) shows the fixes (a row lock with `FOR UPDATE`, or `SERIALIZABLE`). It's a real problem for a busy shop, and not one a small library's front desk will hit.

Returning a book is an `UPDATE` that only touches loans still out:

```sql
UPDATE loans SET returned_on = '2026-03-15'
WHERE book_id = 10 AND member_id = 2 AND returned_on IS NULL
RETURNING id, returned_on;
```

```text
 id | returned_on
----+-------------
  5 | 2026-03-15
(1 row)
```

## Practice

**1.** List every loan Nadia has ever made: book title, loaned date and returned date, newest first.

:::hint
Join `loans` to `books` and `members`, and filter on `m.name`.
:::

:::solution
```sql
SELECT b.title, l.loaned_on, l.returned_on
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
JOIN members AS m ON m.id = l.member_id
WHERE m.name = 'Nadia Rahman'
ORDER BY l.loaned_on DESC;
```

```text
    title     | loaned_on  | returned_on
--------------+------------+-------------
 Frankenstein | 2026-03-10 | NULL
 Neuromancer  | 2026-02-02 | 2026-02-21
 Foundation   | 2026-01-05 | 2026-01-20
(3 rows)
```
:::

**2.** Which books have never been borrowed?

:::hint
`LEFT JOIN loans` and keep the rows where the loan side is NULL, or use `NOT EXISTS`.
:::

:::solution
```sql
SELECT b.title
FROM books AS b
LEFT JOIN loans AS l ON l.book_id = b.id
WHERE l.id IS NULL
ORDER BY b.title;
```

```text
        title
----------------------
 Cryptonomicon
 I, Robot
 Parable of the Sower
(3 rows)
```
:::

**3.** Which loans came back late (returned after the due date)?

:::hint
Compare two columns of the same row: `l.returned_on > l.due_on`.
:::

:::solution
```sql
SELECT m.name, b.title, l.due_on, l.returned_on
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
JOIN members AS m ON m.id = l.member_id
WHERE l.returned_on > l.due_on;
```

```text
   name   |           title           |   due_on   | returned_on
----------+---------------------------+------------+-------------
 Leo Park | The Left Hand of Darkness | 2026-01-29 | 2026-02-02
 Leo Park | Snow Crash                | 2026-03-03 | 2026-03-15
(2 rows)
```
:::

## Project solution

> [!PROJECT]
> Add `loans.sql` (the new tables and data) to the project, and write `desk.sql` with the front desk's four reports:
>
> 1. Overdue loans with days overdue (on 2026-03-15)
> 2. Every member with the number of books they have out (including 0)
> 3. Books with no copy on the shelf
> 4. The five most borrowed books of all time
>
> Extend `check.sh` to build `catalogue.sql` then `loans.sql`, run `desk.sql`, and compare with `expected-desk.txt`.

:::hint
For report 2, put the `returned_on IS NULL` condition in the `ON` clause of the `LEFT JOIN`, not in `WHERE`. In `WHERE` it would drop the members with nothing out, turning the `LEFT JOIN` back into a `JOIN`.
:::

:::solution Project solution
`loans.sql` (SQLite) holds the two `CREATE TABLE` statements from Step 1 and the inserts from Step 2. `desk.sql`, for SQLite (report 1 uses `julianday`; the PostgreSQL version subtracts dates as in Step 4):

```sql
-- desk.sql: the front desk's reports (SQLite), for 2026-03-15

-- 1. Overdue loans with days overdue
SELECT m.name AS member, b.title AS book, l.due_on,
       CAST(julianday('2026-03-15') - julianday(l.due_on) AS INTEGER) AS days_overdue
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
JOIN members AS m ON m.id = l.member_id
WHERE l.returned_on IS NULL AND l.due_on < '2026-03-15'
ORDER BY days_overdue DESC;

-- 2. Every member with the number of books they have out (including 0)
SELECT m.name, COUNT(l.id) AS books_out
FROM members AS m
LEFT JOIN loans AS l ON l.member_id = m.id AND l.returned_on IS NULL
GROUP BY m.id, m.name
ORDER BY books_out DESC, m.name;

-- 3. Books with no copy on the shelf
SELECT b.title, b.copies
FROM books AS b
WHERE b.copies <= (SELECT COUNT(*) FROM loans AS l WHERE l.book_id = b.id AND l.returned_on IS NULL)
ORDER BY b.title;

-- 4. The five most borrowed books of all time
SELECT b.title, COUNT(*) AS times_borrowed
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
GROUP BY b.id, b.title
ORDER BY times_borrowed DESC, b.title
LIMIT 5;
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - rebuild the library from scratch and compare every report: sh check.sh
set -eu
rm -f library.db
sqlite3 library.db < catalogue.sql
sqlite3 library.db < loans.sql
status=0
for name in questions desk; do
    expected=expected.txt
    [ "$name" = desk ] && expected=expected-desk.txt
    sqlite3 -csv -noheader library.db < "$name.sql" > "actual-$name.txt"
    if diff -u "$expected" "actual-$name.txt"; then
        echo "$name: all answers match"
    else
        echo "$name: answers differ (see above)" >&2
        status=1
    fi
done
rm -f actual-*.txt
exit $status
```

`expected-desk.txt`:

```text
"Leo Park","Snow Crash",2026-03-03,12
"Tom Okafor","Stories of Your Life and Others",2026-03-13,2
"Leo Park",2
"Tom Okafor",2
"Nadia Rahman",1
"Sofia Alvarez",1
"Mina Sato",0
Frankenstein,1
"Snow Crash",1
"The Dispossessed",1
Foundation,2
Neuromancer,2
"A Wizard of Earthsea",1
Frankenstein,1
Kindred,1
```
:::

> [!CHALLENGE]
> Add a **reservations** table: a member can reserve a book that's out, and the earliest reservation gets it when it comes back. Write the query that, for a returned book, finds who should be told it's waiting for them.

## Quick reference

| Task | SQL |
|---|---|
| combine tables | `FROM loans AS l JOIN books AS b ON b.id = l.book_id` |
| keep rows with no match | `LEFT JOIN ... ON ...`, then `COUNT(l.id)` or `COALESCE(x, 0)` |
| one row per group | `GROUP BY m.id, m.name` |
| filter groups | `HAVING COUNT(*) >= 2` |
| not returned yet | `returned_on IS NULL` |
| days between dates | PostgreSQL `d2 - d1`; SQLite `julianday(d2) - julianday(d1)` |
| name a step | `WITH name AS (SELECT ...) SELECT ... FROM name` |
| check and change at once | `INSERT ... SELECT ... WHERE <condition>` |

## Self-check

1. Why does the "loans per member" report need `LEFT JOIN` and `COUNT(l.id)` rather than `JOIN` and `COUNT(*)`?

:::answer
`JOIN` drops members with no loans, so Mina disappears. With `LEFT JOIN` she's kept with NULLs on the loan side; `COUNT(l.id)` counts only non-NULL values, giving 0, while `COUNT(*)` would count her one row as 1.
:::

2. What's the difference between `WHERE` and `HAVING`?

:::answer
`WHERE` filters rows before grouping; `HAVING` filters the groups afterwards, so it can use aggregates like `COUNT(*)`.
:::

3. Why is "check availability, then insert" as two separate statements risky?

:::answer
Another checkout can happen between them, so both see a free copy and both insert a loan. Putting the check in the `INSERT ... SELECT ... WHERE` makes it one atomic statement.
:::
