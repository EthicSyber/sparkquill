---
title: "S1: A library catalogue"
group: "Part 1: Your first databases"
summary: Design and build the catalogue for a small library - authors and books - and learn CREATE TABLE, primary and foreign keys, INSERT, SELECT, WHERE, ORDER BY, LIMIT, LIKE, UPDATE and DELETE, in SQLite and PostgreSQL.
labs: [bash-basics]
---
## What you'll build

The catalogue database for a small science-fiction library: who wrote what, when, and how many copies are on the shelf. By the end you'll have a script that builds it from nothing, a set of saved queries that answer the librarian's questions, and a check that the answers stay right:

```text
$ sh check.sh
all answers match
$ sqlite3 -box library.db "SELECT title, year FROM books WHERE year < 1960 ORDER BY year;"
┌──────────────┬──────┐
│    title     │ year │
├──────────────┼──────┤
│ Frankenstein │ 1818 │
│ I, Robot     │ 1950 │
│ Foundation   │ 1951 │
└──────────────┴──────┘
```

S2 adds members and loans to the same database.

## What you'll learn

- How to turn "things and facts" into tables and columns
- `CREATE TABLE` with types, `NOT NULL`, `UNIQUE`, `CHECK`, primary keys and a foreign key
- `INSERT` one row and many
- `SELECT` with `WHERE`, `AND`/`OR`, `IN`, `BETWEEN`, `LIKE`, `ORDER BY` and `LIMIT`
- `UPDATE` and `DELETE`, safely
- Keeping a schema in a `.sql` file you can rebuild from

You'll need the setup from [S0](/tracks/sql-foundations/s00-setup). Every query here runs on both SQLite and PostgreSQL; where they differ, both versions are shown.

## Step 1: what are the things?

Before typing SQL, list the **things** the library tracks and the **facts** about each:

| Thing | Facts |
|---|---|
| author | name, year born |
| book | title, who wrote it, year published, shelf code, copies owned |

Each thing becomes a table and each fact a column. "Who wrote it" is a link between the two: each book points to its author. (Real books can have several authors; that needs a third table, which [schema design](/sql-reference/schema-design) explains. One author per book keeps this module simple.)

## Step 2: create the tables

The authors table comes first, because books refer to it. The only difference between the engines is how the `id` numbers itself:

```sql
CREATE TABLE authors (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    born  INTEGER
) STRICT;

CREATE TABLE books (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    author_id  INTEGER NOT NULL REFERENCES authors(id),
    year       INTEGER NOT NULL CHECK (year BETWEEN 1450 AND 2100),
    shelf      TEXT NOT NULL UNIQUE,
    copies     INTEGER NOT NULL DEFAULT 1 CHECK (copies >= 0)
) STRICT;
```

```sql
CREATE TABLE authors (
    id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name  text NOT NULL UNIQUE,
    born  integer
);

CREATE TABLE books (
    id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title      text NOT NULL,
    author_id  integer NOT NULL REFERENCES authors(id),
    year       integer NOT NULL CHECK (year BETWEEN 1450 AND 2100),
    shelf      text NOT NULL UNIQUE,
    copies     integer NOT NULL DEFAULT 1 CHECK (copies >= 0)
);
```

Read each line as a rule the database will enforce:

- `id ... PRIMARY KEY`: every row gets a number that identifies it, filled in automatically.
- `NOT NULL`: a book must have a title. `born` may be unknown, so it's allowed to be NULL.
- `UNIQUE`: no two authors with the same name, no two books on the same shelf code.
- `REFERENCES authors(id)`: a **foreign key**. A book's `author_id` must be the `id` of a real author.
- `CHECK`: a year must be plausible; copies can't be negative.
- `DEFAULT 1`: if an insert doesn't say how many copies, it's one.

> [!NOTE]
> In SQLite, run `PRAGMA foreign_keys = ON;` after opening the database, or the `REFERENCES` rule isn't enforced. The [S0](/tracks/sql-foundations/s00-setup) setup puts it in your `~/.sqliterc` so the shell does it every time.

## Step 3: add the authors

```sql
INSERT INTO authors (name, born) VALUES
    ('Ursula K. Le Guin', 1929),
    ('Isaac Asimov', 1920),
    ('Octavia E. Butler', 1947),
    ('William Gibson', 1948),
    ('Mary Shelley', 1797),
    ('Neal Stephenson', 1959),
    ('Ted Chiang', 1967);

SELECT * FROM authors;
```

```text
 id |        name       | born
----+-------------------+------
  1 | Ursula K. Le Guin | 1929
  2 | Isaac Asimov      | 1920
  3 | Octavia E. Butler | 1947
  4 | William Gibson    | 1948
  5 | Mary Shelley      | 1797
  6 | Neal Stephenson   | 1959
  7 | Ted Chiang        | 1967
(7 rows)
```

We didn't give the ids; the database numbered the rows 1 to 7 in the order they were inserted.

## Step 4: add the books

Each book names its author by id:

```sql
INSERT INTO books (title, author_id, year, shelf, copies) VALUES
    ('A Wizard of Earthsea', 1, 1968, 'SF-LEG-01', 2),
    ('The Left Hand of Darkness', 1, 1969, 'SF-LEG-02', 1),
    ('The Dispossessed', 1, 1974, 'SF-LEG-03', 1),
    ('Foundation', 2, 1951, 'SF-ASI-01', 3),
    ('I, Robot', 2, 1950, 'SF-ASI-02', 2),
    ('Kindred', 3, 1979, 'SF-BUT-01', 2),
    ('Parable of the Sower', 3, 1993, 'SF-BUT-02', 1),
    ('Neuromancer', 4, 1984, 'SF-GIB-01', 2),
    ('Frankenstein', 5, 1818, 'SF-SHE-01', 1),
    ('Snow Crash', 6, 1992, 'SF-STE-01', 1),
    ('Cryptonomicon', 6, 1999, 'SF-STE-02', 1),
    ('Stories of Your Life and Others', 7, 2002, 'SF-CHI-01', 2);

SELECT COUNT(*) AS books, SUM(copies) AS copies FROM books;
```

```text
 books | copies
-------+--------
    12 |     19
(1 row)
```

Now let the rules work. A book by an author who doesn't exist:

```sql
INSERT INTO books (title, author_id, year, shelf) VALUES ('Dune', 99, 1965, 'SF-HER-01');
```

```text
-- SQLite
Error: FOREIGN KEY constraint failed
-- PostgreSQL
ERROR:  insert or update on table "books" violates foreign key constraint "books_author_id_fkey"
DETAIL:  Key (author_id)=(99) is not present in table "authors".
```

A second book on a shelf code that's taken:

```sql
INSERT INTO books (title, author_id, year, shelf) VALUES ('Exhalation', 7, 2019, 'SF-CHI-01');
```

```text
-- SQLite
Error: UNIQUE constraint failed: books.shelf
-- PostgreSQL
ERROR:  duplicate key value violates unique constraint "books_shelf_key"
DETAIL:  Key (shelf)=(SF-CHI-01) already exists.
```

> [!TIP]
> Every rule in the table definition is a bug your programs can't introduce later. When you catch yourself thinking "the app will make sure of that", consider putting it in the table instead.

## Step 5: ask questions with SELECT

`SELECT` picks columns, `FROM` says which table, `WHERE` filters rows, and `ORDER BY` sorts. Books from the 1960s and 70s, oldest first:

```sql
SELECT title, year
FROM books
WHERE year BETWEEN 1960 AND 1979
ORDER BY year;
```

```text
           title           | year
---------------------------+------
 A Wizard of Earthsea      | 1968
 The Left Hand of Darkness | 1969
 The Dispossessed          | 1974
 Kindred                   | 1979
(4 rows)
```

Books by Le Guin or Butler, with more than one copy:

```sql
SELECT title, author_id, copies
FROM books
WHERE author_id IN (1, 3) AND copies > 1
ORDER BY title;
```

```text
        title         | author_id | copies
----------------------+-----------+--------
 A Wizard of Earthsea |         1 |      2
 Kindred              |         3 |      2
(2 rows)
```

Titles containing a word (`%` matches any run of characters):

```sql
SELECT title FROM books WHERE title LIKE '%the%' ORDER BY title;
```

```text
-- SQLite
              title
---------------------------------
 Parable of the Sower
 Stories of Your Life and Others
 The Dispossessed
 The Left Hand of Darkness
(4 rows)

-- PostgreSQL
              title
---------------------------------
 Parable of the Sower
 Stories of Your Life and Others
(2 rows)
```

> [!PITFALL]
> The two engines gave different answers. SQLite's `LIKE` ignores case, so it also found "**The** Left Hand..." and "**The** Dispossessed"; PostgreSQL's `LIKE` is case-sensitive and only finds the lower-case "the". Use `ILIKE` in PostgreSQL, or `LOWER(title) LIKE '%the%'` to get the same answer everywhere. See [select and where](/sql-reference/select-and-where).

The portable version:

```sql
SELECT title FROM books WHERE LOWER(title) LIKE '%the%' ORDER BY title;
```

```text
              title
---------------------------------
 Parable of the Sower
 Stories of Your Life and Others
 The Dispossessed
 The Left Hand of Darkness
(4 rows)
```

The three newest books (`LIMIT` keeps the first rows after sorting):

```sql
SELECT title, year FROM books ORDER BY year DESC LIMIT 3;
```

```text
              title              | year
---------------------------------+------
 Stories of Your Life and Others | 2002
 Cryptonomicon                   | 1999
 Parable of the Sower            | 1993
(3 rows)
```

Computed columns get a name with `AS`. How old was each book when this library opened in 2026?

```sql
SELECT title, year, 2026 - year AS age
FROM books
WHERE year < 1960
ORDER BY age DESC;
```

```text
    title     | year | age
--------------+------+-----
 Frankenstein | 1818 | 208
 I, Robot     | 1950 |  76
 Foundation   | 1951 |  75
(3 rows)
```

## Step 6: change data with UPDATE and DELETE

The library buys two more copies of *Neuromancer*. Look before you change: run the `WHERE` as a `SELECT` first, then the `UPDATE` with the same condition:

```sql
SELECT id, title, copies FROM books WHERE shelf = 'SF-GIB-01';

UPDATE books SET copies = copies + 2 WHERE shelf = 'SF-GIB-01';

SELECT id, title, copies FROM books WHERE shelf = 'SF-GIB-01';
```

```text
 id |    title    | copies
----+-------------+--------
  8 | Neuromancer |      2
(1 row)

 id |    title    | copies
----+-------------+--------
  8 | Neuromancer |      4
(1 row)
```

Some facts aren't known yet. Suppose the librarian wants Ted Chiang's birth year left blank until it's been checked. `NULL` means "unknown":

```sql
UPDATE authors SET born = NULL WHERE name = 'Ted Chiang';
SELECT name, born FROM authors WHERE born IS NULL;
```

```text
    name    | born
------------+------
 Ted Chiang | NULL
(1 row)
```

Notice `born IS NULL`, not `born = NULL`: nothing equals NULL, not even NULL (see [NULL](/sql-reference/null)).

Deleting an author who still has books is refused, because of the foreign key:

```sql
DELETE FROM authors WHERE name = 'Mary Shelley';
```

```text
-- SQLite
Error: FOREIGN KEY constraint failed
-- PostgreSQL
ERROR:  update or delete on table "authors" violates foreign key constraint "books_author_id_fkey" on table "books"
DETAIL:  Key (id)=(5) is still referenced from table "books".
```

To remove an author, remove (or reassign) their books first. That's the database protecting you from books with no author.

> [!WARNING]
> `UPDATE books SET copies = 0;` with no `WHERE` changes **every** book. Always write the `WHERE` first, and check it with a `SELECT`.

## Step 7: keep it in files

Typing into the shell is fine for exploring, but the database itself should be rebuildable from files in your project:

- `catalogue.sql`: the `CREATE TABLE` statements and the starting data.
- `questions.sql`: the queries the librarian asked for.

Rebuild from scratch any time with:

```bash
rm -f library.db
sqlite3 library.db < catalogue.sql
sqlite3 -box library.db < questions.sql
```

For PostgreSQL: `dropdb --if-exists library && createdb library && psql -d library -f catalogue-pg.sql -f questions.sql`.

## Practice

**1.** List every book published after 1990, newest first, showing title and year.

:::hint
`WHERE year > 1990` and `ORDER BY year DESC`.
:::

:::solution
```sql
SELECT title, year FROM books WHERE year > 1990 ORDER BY year DESC;
```

```text
              title              | year
---------------------------------+------
 Stories of Your Life and Others | 2002
 Cryptonomicon                   | 1999
 Parable of the Sower            | 1993
 Snow Crash                      | 1992
(4 rows)
```
:::

**2.** How many books does each author id have? (You'll meet `GROUP BY` properly in S2; try it now.)

:::hint
`SELECT author_id, COUNT(*) ... GROUP BY author_id`.
:::

:::solution
```sql
SELECT author_id, COUNT(*) AS books
FROM books
GROUP BY author_id
ORDER BY books DESC, author_id;
```

```text
 author_id | books
-----------+-------
         1 |     3
         2 |     2
         3 |     2
         6 |     2
         4 |     1
         5 |     1
         7 |     1
(7 rows)
```
:::

**3.** Which books have exactly one copy, and whose title starts with a letter from A to M?

:::hint
Compare text with `<`: `title < 'N'`.
:::

:::solution
```sql
SELECT title FROM books WHERE copies = 1 AND title < 'N' ORDER BY title;
```

```text
     title
---------------
 Cryptonomicon
 Frankenstein
(2 rows)
```
:::

## Project solution

> [!PROJECT]
> Write `catalogue.sql` (tables and starting data) and `questions.sql` with these five questions, then rebuild the database from scratch and run them:
>
> 1. Every book, with its shelf code, sorted by shelf code
> 2. The books written before 1960
> 3. The total number of copies in the library
> 4. The books with "of" in the title, matched case-insensitively
> 5. Authors whose birth year is unknown

:::hint
Start `catalogue.sql` with `PRAGMA foreign_keys = ON;` so the rules are checked while the data loads. Add a comment above each query in `questions.sql` saying which question it answers.
:::

:::solution Project solution
`catalogue.sql` (SQLite), with the changes from Step 6 at the end:

```sql
-- catalogue.sql: the library's tables and starting data (SQLite)
PRAGMA foreign_keys = ON;

CREATE TABLE authors (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    born  INTEGER
) STRICT;

CREATE TABLE books (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    author_id  INTEGER NOT NULL REFERENCES authors(id),
    year       INTEGER NOT NULL CHECK (year BETWEEN 1450 AND 2100),
    shelf      TEXT NOT NULL UNIQUE,
    copies     INTEGER NOT NULL DEFAULT 1 CHECK (copies >= 0)
) STRICT;

INSERT INTO authors (name, born) VALUES
    ('Ursula K. Le Guin', 1929),
    ('Isaac Asimov', 1920),
    ('Octavia E. Butler', 1947),
    ('William Gibson', 1948),
    ('Mary Shelley', 1797),
    ('Neal Stephenson', 1959),
    ('Ted Chiang', 1967);

INSERT INTO books (title, author_id, year, shelf, copies) VALUES
    ('A Wizard of Earthsea', 1, 1968, 'SF-LEG-01', 2),
    ('The Left Hand of Darkness', 1, 1969, 'SF-LEG-02', 1),
    ('The Dispossessed', 1, 1974, 'SF-LEG-03', 1),
    ('Foundation', 2, 1951, 'SF-ASI-01', 3),
    ('I, Robot', 2, 1950, 'SF-ASI-02', 2),
    ('Kindred', 3, 1979, 'SF-BUT-01', 2),
    ('Parable of the Sower', 3, 1993, 'SF-BUT-02', 1),
    ('Neuromancer', 4, 1984, 'SF-GIB-01', 2),
    ('Frankenstein', 5, 1818, 'SF-SHE-01', 1),
    ('Snow Crash', 6, 1992, 'SF-STE-01', 1),
    ('Cryptonomicon', 6, 1999, 'SF-STE-02', 1),
    ('Stories of Your Life and Others', 7, 2002, 'SF-CHI-01', 2);

-- changes from Step 6
UPDATE books SET copies = copies + 2 WHERE shelf = 'SF-GIB-01';
UPDATE authors SET born = NULL WHERE name = 'Ted Chiang';
```

`questions.sql` (runs on both engines):

```sql
-- questions.sql: the librarian's questions

-- 1. Every book, with its shelf code, sorted by shelf code
SELECT shelf, title FROM books ORDER BY shelf;

-- 2. The books written before 1960
SELECT title, year FROM books WHERE year < 1960 ORDER BY year;

-- 3. The total number of copies in the library
SELECT SUM(copies) AS copies FROM books;

-- 4. The books with "of" in the title, matched case-insensitively
SELECT title FROM books WHERE LOWER(title) LIKE '%of%' ORDER BY title;

-- 5. Authors whose birth year is unknown
SELECT name FROM authors WHERE born IS NULL ORDER BY name;
```

For PostgreSQL, `catalogue-pg.sql` is the same file with the `CREATE TABLE` statements from Step 2's PostgreSQL version and without the `PRAGMA` line.

`check.sh` rebuilds the database and compares the answers with the expected output, so you can change the files and know at once if something broke:

```bash
#!/bin/sh
# check.sh - rebuild the library from scratch and compare the answers: sh check.sh
set -eu
rm -f library.db
sqlite3 library.db < catalogue.sql
sqlite3 -csv library.db < questions.sql > actual.txt
if diff -u expected.txt actual.txt; then
    echo "all answers match"
else
    echo "answers differ (see above)" >&2
    exit 1
fi
```

`expected.txt`:

```text
SF-ASI-01,Foundation
SF-ASI-02,"I, Robot"
SF-BUT-01,Kindred
SF-BUT-02,"Parable of the Sower"
SF-CHI-01,"Stories of Your Life and Others"
SF-GIB-01,Neuromancer
SF-LEG-01,"A Wizard of Earthsea"
SF-LEG-02,"The Left Hand of Darkness"
SF-LEG-03,"The Dispossessed"
SF-SHE-01,Frankenstein
SF-STE-01,"Snow Crash"
SF-STE-02,Cryptonomicon
Frankenstein,1818
"I, Robot",1950
Foundation,1951
21
"A Wizard of Earthsea"
"Parable of the Sower"
"Stories of Your Life and Others"
"The Left Hand of Darkness"
"Ted Chiang"
```
:::

> [!CHALLENGE]
> Add a `genre` column that allows only a few values (`'science fiction'`, `'fantasy'`, `'stories'`), fill it in with `UPDATE`, and add a question: how many copies per genre? Do it by changing `catalogue.sql` and rebuilding, not with `ALTER TABLE`: while a project is young, rebuilding from the script is the simplest migration. [Tables, types and constraints](/sql-reference/tables-types-and-constraints) covers `ALTER TABLE` for when the data can't be thrown away.

## Quick reference

| Task | SQL |
|---|---|
| make a table | `CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT NOT NULL)` |
| link to another table | `author_id INTEGER NOT NULL REFERENCES authors(id)` |
| add rows | `INSERT INTO t (a, b) VALUES (1, 'x'), (2, 'y')` |
| read rows | `SELECT a, b FROM t WHERE ... ORDER BY ... LIMIT n` |
| match a pattern | `WHERE LOWER(title) LIKE '%word%'` |
| a range or a list | `BETWEEN 1960 AND 1979`, `IN (1, 3)` |
| unknown values | `IS NULL`, `IS NOT NULL` |
| change rows | `UPDATE t SET col = ... WHERE ...` |
| remove rows | `DELETE FROM t WHERE ...` |

## Self-check

1. Why does `books` have an `author_id` instead of an `author_name` column?

:::answer
So each author's details are stored once. With a name on every book, a spelling fix would mean changing many rows, and a typo would quietly create a "different" author. The foreign key also guarantees every book points at a real author.
:::

2. What does `WHERE born = NULL` return, and why?

:::answer
No rows. Comparing anything with NULL gives "unknown", not true, so no row passes. Use `born IS NULL`.
:::

3. Why run a `SELECT` with the same `WHERE` before an `UPDATE` or `DELETE`?

:::answer
To see exactly which rows will change. A wrong or missing `WHERE` changes far more rows than intended, and without a transaction or a backup there's no undo.
:::
