---
title: "S6: PostgreSQL for an app"
group: "Part 3: SQL in applications"
summary: Move the library to PostgreSQL and use what a server adds - roles with least privilege, JSONB, row-level security, and connection pooling.
---
## What you'll build

SQLite is a file that one program opens. PostgreSQL is a **server** that many programs connect to, each as a **role** with its own permissions. In this module the library moves to PostgreSQL and gets three kinds of user: the front-desk program, a reporting tool that may read but never change anything (and never sees email addresses), and the members' website, where each member sees only their own loans.

The project ends with a script that logs in as each role and proves it can do exactly what it should:

```text
$ sh prove.sh library_pg
== the desk program
library_app> SELECT count(*) FROM loans
11
library_app> DELETE FROM loans WHERE id = 1
refused: permission denied for table loans
...
== the website
library_portal (member 2)> SELECT b.title, l.due_on, l.returned_on FROM loans AS l JOIN books AS b ON b.id = l.book_id ORDER BY l.loaned_on
The Left Hand of Darkness | 2026-01-29 | 2026-02-02
Snow Crash | 2026-03-03 | 2026-03-15
Neuromancer | 2026-03-26 |
```

## What you'll learn

- Porting a SQLite schema: identity columns, `date`, `timestamptz`, and a case-insensitive unique email
- Migrations in PostgreSQL with `psql --single-transaction`
- **Roles**: an owner nobody logs in as, an app role, a read-only role, and `GRANT` down to single columns
- `jsonb` for flexible member preferences, with a `CHECK` and a GIN index
- **Row-level security**: policies that filter rows by who's asking
- **Connection pooling**, and why per-request settings must be transaction-local
- Server settings that keep a mistake from becoming an outage

You need PostgreSQL 15 or newer (from [S0](/tracks/sql-foundations/s00-setup)) and the S5 `libdesk` project for reference. The last part uses Python with the `psycopg` driver; installing it is covered there.

> [!NOTE]
> Every `psql` command here assumes your server lets you log in locally as any role without a password, which is how Homebrew and Postgres.app set it up. On a real server each role gets a password (Step 3 shows how) and connections use `scram-sha-256` authentication.

## Step 1: the schema in PostgreSQL

The tables are the same as S5's after all six migrations, written in PostgreSQL's types:

| SQLite (S5) | PostgreSQL | Why |
|---|---|---|
| `INTEGER PRIMARY KEY` | `integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY` | the server hands out ids; `ALWAYS` refuses ids typed by hand |
| `TEXT` holding `'YYYY-MM-DD'` | `date` | real dates: `due_on - loaned_on` is a number of days |
| (none) | `timestamptz` | a moment in time, stored in UTC and shown in your time zone |
| `email TEXT UNIQUE COLLATE NOCASE` | `email text` + `UNIQUE INDEX ON members (lower(email))` | one account per mailbox, whatever the capitals |
| `STRICT` | (always strict) | PostgreSQL never stores a string in an `integer` column |

```sql
-- 0001: the library's tables (PostgreSQL), with the S5 changes built in

CREATE TABLE authors (
    id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name       text NOT NULL UNIQUE,
    born_year  integer
);

CREATE TABLE books (
    id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title      text NOT NULL,
    author_id  integer NOT NULL REFERENCES authors(id),
    year       integer NOT NULL CHECK (year BETWEEN 1450 AND 2100),
    shelf      text NOT NULL UNIQUE,
    copies     integer NOT NULL DEFAULT 1 CHECK (copies >= 0)
);

CREATE TABLE members (
    id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name    text NOT NULL,
    email   text NOT NULL,
    joined  date NOT NULL DEFAULT current_date
);
-- one account per mailbox, whatever the capitalisation
CREATE UNIQUE INDEX members_email_lower ON members (lower(email));

CREATE TABLE loans (
    id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    book_id      integer NOT NULL REFERENCES books(id),
    member_id    integer NOT NULL REFERENCES members(id),
    loaned_on    date NOT NULL,
    due_on       date NOT NULL,
    returned_on  date,
    renewals     integer NOT NULL DEFAULT 0 CHECK (renewals BETWEEN 0 AND 2),
    created_at   timestamptz NOT NULL DEFAULT now(),
    CHECK (due_on > loaned_on),
    CHECK (returned_on IS NULL OR returned_on >= loaned_on)
);
CREATE INDEX loans_member_open ON loans (member_id) WHERE returned_on IS NULL;
CREATE INDEX loans_book_open ON loans (book_id) WHERE returned_on IS NULL;
```

The identity column refuses a hand-written id, which stops a whole class of "the next id clashes with one someone typed" bugs:

```text
library_pg=# INSERT INTO members (id, name, email) VALUES (99, 'Test', 'test@example.org');
ERROR:  cannot insert a non-DEFAULT value into column "id"
DETAIL:  Column "id" is an identity column defined as GENERATED ALWAYS.
HINT:  Use OVERRIDING SYSTEM VALUE to override.
```

The unique index on `lower(email)` is an **expression index**: it indexes the result of `lower(email)`, so two emails that differ only in case collide:

```text
library_pg=# INSERT INTO members (name, email) VALUES ('Nadia Again', 'NADIA@Example.org');
ERROR:  duplicate key value violates unique constraint "members_email_lower"
DETAIL:  Key (lower(email))=(nadia@example.org) already exists.
```

To use that index for lookups, search with the same expression: `WHERE lower(email) = lower($1)`.

`created_at timestamptz` records when each loan row was written. A `timestamptz` is one instant; what you see depends on the session's time zone:

```text
library_pg=# SET timezone = 'America/Los_Angeles';
library_pg=# SELECT TIMESTAMPTZ '2026-03-15 09:30:00+00' AS at_the_desk;
      at_the_desk
------------------------
 2026-03-15 02:30:00-07
(1 row)

library_pg=# SET timezone = 'Asia/Tokyo';
library_pg=# SELECT TIMESTAMPTZ '2026-03-15 09:30:00+00' AS at_the_desk;
      at_the_desk
------------------------
 2026-03-15 18:30:00+09
(1 row)
```

Use `timestamptz` for "when did this happen", and plain `date` for calendar days like `due_on`, which mean the same thing everywhere.

The second migration is the S1 and S2 data, unchanged except that `born` is now `born_year` (S5's practice).

## Step 2: migrations with psql

PostgreSQL, like SQLite, can roll back `CREATE TABLE` and `ALTER TABLE`, so each migration can still be all or nothing. This time the runner is a short shell script around `psql`, using one flag that does the work:

```bash
psql -1 -v ON_ERROR_STOP=1 -c "SET ROLE library_owner" -f migrations/0001_schema.sql \
     -c "INSERT INTO schema_migrations (version, name, checksum) VALUES (1, 'schema', '...')"
```

- `-1` (`--single-transaction`) wraps **every** `-c` and `-f` on the command line in one transaction (psql 15+), so the migration and its record commit together.
- `ON_ERROR_STOP=1` makes the first error stop psql with a non-zero exit status, which rolls the whole thing back.
- `SET ROLE library_owner` makes the tables belong to the owner role from Step 3, not to whoever ran the migration.

The rest of `migrate.sh` is the same bookkeeping as S5's `migrate.py`: a `schema_migrations` table, a SHA-256 checksum per file, skip what's applied, refuse what was edited. It's in the project solution.

```text
$ createdb -O library_owner library_pg
$ sh migrate.sh library_pg
applied 0001_schema.sql
applied 0002_starting_data.sql
applied 0003_privileges.sql
applied 0004_row_level_security.sql
applied 0005_member_prefs.sql
5 migration(s) applied
$ sh migrate.sh library_pg
database is up to date
```

`createdb -O library_owner` makes the owner role own the database itself. Since PostgreSQL 15, only a database's owner may create tables in its `public` schema, so the migrations (running as `library_owner`) can create them and nobody else can.

> [!TIP]
> Make the roles from Step 3 before the database: `createdb -O library_owner` needs the role to exist.

## Step 3: roles and least privilege

In SQLite, anyone who can open the file can do anything to it. A PostgreSQL server checks every statement against the **role** that's connected. The rule to follow is **least privilege**: each program gets the permissions it needs and nothing else, so a bug or a stolen password in one place can only do limited damage.

Roles belong to the whole server, not to one database, so they're created once, outside the migrations:

```sql
-- roles.sql: the library's roles. Run once per server, as an administrator:
--     psql -d postgres -f roles.sql
-- Roles belong to the whole server, not to one database, so they live outside the migrations.
-- No passwords here: set them with \password in psql, and keep them out of files.

-- Owns the tables. Nobody logs in as it; migrations run with SET ROLE library_owner.
CREATE ROLE library_owner NOLOGIN;
GRANT library_owner TO CURRENT_USER;

-- The desk program: reads the catalogue, lends and returns books. No DDL, no DELETE.
CREATE ROLE library_app LOGIN;
ALTER ROLE library_app SET statement_timeout = '5s';
ALTER ROLE library_app SET idle_in_transaction_session_timeout = '30s';

-- Reports: read-only, and can't see members' email addresses.
CREATE ROLE library_report LOGIN;
ALTER ROLE library_report SET default_transaction_read_only = on;

-- The members' website: each member sees only their own loans (row-level security, 0004).
CREATE ROLE library_portal LOGIN;
```

```text
$ psql -d postgres -f roles.sql
```

- **`library_owner`** owns the tables. `NOLOGIN` means nothing connects as it; migrations switch to it with `SET ROLE`. Only an owner can `ALTER` or `DROP` a table, so the programs below can't change the schema even if they're tricked into trying.
- **`library_app`** is the desk program. `ALTER ROLE ... SET` gives it settings every time it logs in: a statement that runs longer than 5 seconds is cancelled, and a transaction left open and idle for 30 seconds is closed, so one stuck request can't hold locks for ever.
- **`library_report`** is for reports: every transaction starts read-only.
- **`library_portal`** is the members' website.

To give a role a password for a real server, use `\password library_app` in psql, which sends it already hashed. Never put passwords in SQL files or in your shell history.

Permissions are **granted** in a migration, because they belong to this database's tables. Anything not granted is refused:

```sql
-- 0003: who may do what. Everything not granted here is refused.

REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO library_app, library_report, library_portal;

-- the desk program
GRANT SELECT ON authors, books, members TO library_app;
GRANT SELECT, INSERT ON loans TO library_app;
GRANT UPDATE (due_on, returned_on, renewals) ON loans TO library_app;

-- reports: every table, but only the members' columns that aren't personal
GRANT SELECT ON authors, books, loans TO library_report;
GRANT SELECT (id, name, joined) ON members TO library_report;

-- the website: the catalogue, and loans (filtered by row-level security in 0004)
GRANT SELECT ON authors, books, loans TO library_portal;
```

Look at how fine-grained these are:

- The desk can `INSERT` loans and `UPDATE` three columns of them (`due_on`, `returned_on`, `renewals`). It can't change who borrowed a book, and it can't `DELETE` history.
- The report role can `SELECT` from `members`, but only the `id`, `name` and `joined` columns: email addresses are out of its reach.
- `REVOKE ALL ON SCHEMA public FROM PUBLIC` removes the default that lets every role on the server use the schema; then `USAGE` is granted back only to the three roles.

Here's the proof, from `prove.sh`, which logs in **as each role** (a fresh connection every time, like a real program) and runs one statement:

```text
== the desk program
library_app> SELECT count(*) FROM loans
11
library_app> INSERT INTO loans (book_id, member_id, loaned_on, due_on) VALUES (2, 5, '2026-03-15', '2026-04-05')
ok
library_app> UPDATE loans SET returned_on = '2026-03-15' WHERE book_id = 10 AND returned_on IS NULL
ok
library_app> UPDATE loans SET member_id = 1 WHERE id = 1
refused: permission denied for table loans
library_app> DELETE FROM loans WHERE id = 1
refused: permission denied for table loans
library_app> DROP TABLE loans
refused: must be owner of table loans
library_app> UPDATE members SET prefs = prefs || '{"notify": "email"}' WHERE email = 'tom@example.org'
ok
library_app> SELECT pg_sleep(6)
refused: canceling statement due to statement timeout
== reports
library_report> SELECT count(*) FROM loans
12
library_report> SELECT name, joined FROM members ORDER BY id LIMIT 2
Nadia Rahman | 2025-11-02
Leo Park | 2025-12-14
library_report> SELECT email FROM members LIMIT 1
refused: permission denied for table members
library_report> UPDATE books SET copies = 9 WHERE id = 1
refused: cannot execute UPDATE in a read-only transaction
```

(`prove.sh` prints rows with `|` between columns and turns `ERROR:` into `refused:` to keep the output short. The `prefs` column comes in Step 4.)

> [!PITFALL]
> `default_transaction_read_only` is a safety net, not a lock: a role can turn it off with `SET default_transaction_read_only = off`. What actually stops `library_report` from writing is that it was never **granted** `UPDATE`. After turning the setting off, the same update fails with `permission denied for table books`. Privileges are the boundary; settings are defaults.

## Step 4: preferences as JSON

Members want to choose how they're told about due dates, and which genres they like. That could be two more tables, but preferences change shape often (next month someone will want "quiet hours") and the library never joins on them. That's a good fit for a `jsonb` column: a JSON document stored in PostgreSQL's binary format, which can be indexed and queried.

```sql
-- 0005: members' preferences as JSON, e.g. {"notify": "sms", "genres": ["sf", "classics"]}

ALTER TABLE members ADD COLUMN prefs jsonb NOT NULL DEFAULT '{}';
ALTER TABLE members ADD CONSTRAINT prefs_is_object CHECK (jsonb_typeof(prefs) = 'object');
CREATE INDEX members_prefs ON members USING gin (prefs jsonb_path_ops);

UPDATE members SET prefs = '{"notify": "sms", "genres": ["sf"]}'      WHERE email = 'nadia@example.org';
UPDATE members SET prefs = '{"notify": "email", "genres": ["classics"]}' WHERE email = 'leo@example.org';
UPDATE members SET prefs = '{"notify": "sms", "genres": ["sf", "classics"]}' WHERE email = 'sofia@example.org';

GRANT UPDATE (prefs) ON members TO library_app;
```

- `DEFAULT '{}'` gives every existing member an empty object, so `prefs` is never NULL.
- The `CHECK` makes sure it's always an object, not a list or a number:

```text
library_pg=# UPDATE members SET prefs = '[1,2]' WHERE id = 1;
ERROR:  new row for relation "members" violates check constraint "prefs_is_object"
DETAIL:  Failing row contains (1, Nadia Rahman, nadia@example.org, 2025-11-02, [1, 2]).
```

- The **GIN** index (`jsonb_path_ops`) makes "contains" searches fast on a big table.

```text
library_pg=# SELECT name, prefs FROM members ORDER BY id;
     name      |                      prefs
---------------+-------------------------------------------------
 Nadia Rahman  | {"genres": ["sf"], "notify": "sms"}
 Leo Park      | {"genres": ["classics"], "notify": "email"}
 Sofia Alvarez | {"genres": ["sf", "classics"], "notify": "sms"}
 Tom Okafor    | {}
 Mina Sato     | {}
(5 rows)
```

(`jsonb` stores keys sorted by length and then alphabetically, and drops extra spaces, so it prints differently from what you inserted.) The operators you'll use most:

```text
library_pg=# SELECT name FROM members WHERE prefs @> '{"notify": "sms"}' ORDER BY name;
     name
---------------
 Nadia Rahman
 Sofia Alvarez
(2 rows)

library_pg=# SELECT name, prefs->>'notify' AS notify FROM members WHERE prefs->'genres' ? 'classics' ORDER BY name;
     name      | notify
---------------+--------
 Leo Park      | email
 Sofia Alvarez | sms
(2 rows)

library_pg=# SELECT g AS genre, count(*) FROM members, jsonb_array_elements_text(prefs->'genres') AS g GROUP BY g ORDER BY g;
  genre   | count
----------+-------
 classics |     2
 sf       |     2
(2 rows)
```

| Operator | Means |
|---|---|
| `prefs @> '{"notify": "sms"}'` | contains this (uses the GIN index) |
| `prefs->'genres'` | the value as `jsonb` |
| `prefs->>'notify'` | the value as `text` |
| `prefs->'genres' ? 'classics'` | the array (or object) has this element (or key) |
| `prefs || '{"notify": "email"}'` | merge: keys on the right win |
| `jsonb_array_elements_text(...)` | one row per array element |

> [!TIP]
> Use `jsonb` for data that really is a loose document. If you find yourself filtering, joining or enforcing rules on a key all the time, it wants to be a real column. The [JSON page](/sql-reference/json) compares both engines.

## Step 5: row-level security

The members' website connects as `library_portal`. A member must see **their own** loans and nobody else's. You could add `WHERE member_id = ...` to every query in the website, but forget it once and everyone's history leaks. **Row-level security** (RLS) puts the rule in the database, where every query gets it automatically:

```sql
-- 0004: on the website, a member sees only their own loans.
-- The website sets app.member_id in each transaction:
--     SELECT set_config('app.member_id', '3', true);

ALTER TABLE loans ENABLE ROW LEVEL SECURITY;

CREATE POLICY own_loans ON loans
    FOR SELECT
    TO library_portal
    USING (member_id = current_setting('app.member_id', true)::integer);

-- the desk and the reports still see every loan
CREATE POLICY staff_all ON loans
    FOR ALL
    TO library_app, library_report
    USING (true)
    WITH CHECK (true);
```

- `ENABLE ROW LEVEL SECURITY` switches the table to "deny every row unless a policy allows it".
- A **policy** says which rows a role may see (`USING`) and may write (`WITH CHECK`). `own_loans` lets the portal see rows whose `member_id` matches the setting `app.member_id`.
- `current_setting('app.member_id', true)` reads a setting the website puts in each transaction. The `true` means "return NULL if it isn't set" instead of raising an error, and `member_id = NULL` matches nothing.
- `staff_all` keeps the desk and the reports seeing everything, because once RLS is on, it applies to them too.

Without a member, the portal sees nothing; with one, it sees only theirs:

```text
library_portal> SELECT count(*) FROM loans
0
library_portal (member 2)> SELECT b.title, l.due_on, l.returned_on FROM loans AS l JOIN books AS b ON b.id = l.book_id ORDER BY l.loaned_on
The Left Hand of Darkness | 2026-01-29 | 2026-02-02
Snow Crash | 2026-03-03 | 2026-03-15
Neuromancer | 2026-03-26 |
library_portal (member 4)> SELECT count(*) FROM loans
2
library_portal> SELECT name FROM members
refused: permission denied for table members
library_portal> INSERT INTO loans (book_id, member_id, loaned_on, due_on) VALUES (1, 4, '2026-03-15', '2026-04-05')
refused: permission denied for table loans
```

The query never mentions a member; the policy adds the filter. The `(member 2)` lines run this, in one transaction:

```sql
SELECT set_config('app.member_id', '2', true);   -- true: only for this transaction
SELECT ... FROM loans ...;
```

> [!PITFALL]
> The table's **owner** and superusers skip RLS. As the owner, `SELECT count(*) FROM loans` returns all 11 loans even with no member set. That's why the programs must never connect as the owner. (`ALTER TABLE loans FORCE ROW LEVEL SECURITY` applies policies to the owner too, if you need that.)

> [!WARNING]
> `app.member_id` must come from your website's login check, never from something the browser sends. RLS trusts whatever the connection sets; it stops one member's query from reading another member's rows, not a website that sets the wrong id.

## Step 6: connection pooling

Opening a PostgreSQL connection takes a few milliseconds and some memory on the server (each connection is a separate server process). A website that opens one per request wastes both, and a burst of traffic can hit the server's `max_connections` limit (100 by default). The fix is a **pool**: a handful of connections opened once and lent to requests in turn.

In Python, `psycopg` (the PostgreSQL driver) has one:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install "psycopg[binary]" psycopg-pool
```

```python
"""portal.py: the members' website's data access, through a connection pool.

    python3 portal.py 2        print member 2's loans
Needs: pip install "psycopg[binary]" psycopg-pool
"""
import sys

from psycopg_pool import ConnectionPool

# One pool per process, created at start-up. Connections are opened once and reused.
pool = ConnectionPool("dbname=library_pg user=library_portal", min_size=1, max_size=5, open=True)


def my_loans(member_id):
    """Loans for the signed-in member. Row-level security does the filtering."""
    with pool.connection() as conn:          # borrow a connection; it goes back to the pool afterwards
        with conn.transaction():
            # is_local = true: the setting ends with this transaction, so the next
            # request that borrows this connection can't inherit this member.
            conn.execute("SELECT set_config('app.member_id', %s, true)", (str(member_id),))
            return conn.execute(
                """SELECT b.title, l.due_on, l.returned_on
                   FROM loans AS l JOIN books AS b ON b.id = l.book_id
                   ORDER BY l.loaned_on""").fetchall()


if __name__ == "__main__":
    for title, due_on, returned_on in my_loans(int(sys.argv[1])):
        print(f"{title:<28} due {due_on}  {'returned ' + str(returned_on) if returned_on else 'out'}")
    with pool.connection() as conn:
        # outside the transaction the setting is gone: no member, no rows
        print("after the request:", conn.execute("SELECT count(*) FROM loans").fetchone()[0], "loans visible")
    pool.close()
```

```text
$ python3 portal.py 2
The Left Hand of Darkness    due 2026-01-29  returned 2026-02-02
Snow Crash                   due 2026-03-03  out
Neuromancer                  due 2026-03-26  out
after the request: 0 loans visible
```

The important line is `set_config(..., true)`. A pooled connection is **reused** by the next request, and anything set for the whole session stays on it. Here's what happens with `false` (for the session) and a pool of one connection:

```python
with pool.connection() as conn:                       # request from member 2
    conn.execute("SELECT set_config('app.member_id', '2', false)")   # false: for the whole session
with pool.connection() as conn:                       # the next request, nobody signed in
    print(conn.execute("SELECT count(*) FROM loans").fetchone()[0], "loans visible")
```

```text
3 loans visible
```

The next visitor saw member 2's loans. Set per-request values with `set_config(name, value, true)` or `SET LOCAL` inside a transaction, so they disappear at `COMMIT` or `ROLLBACK`.

Big deployments often put **PgBouncer** between the apps and the server: a pooler that many app processes share. In its common **transaction mode**, consecutive transactions from one client may run on different server connections, which makes session settings even less reliable. Transaction-local settings work the same in every mode.

## Step 7: settings for a real server

A few server settings turn mistakes into errors instead of outages. Set them in `postgresql.conf`, or with `ALTER SYSTEM SET ...` followed by `SELECT pg_reload_conf()`:

| Setting | Suggested | What it prevents |
|---|---|---|
| `listen_addresses` | `'localhost'`, or only the private address the apps use | the database answering the whole internet |
| `pg_hba.conf` | `hostssl` lines with `scram-sha-256`, one per app network | passwords sent in clear text, or no password at all |
| `password_encryption` | `scram-sha-256` (the default since 14) | weak MD5 password hashes |
| `ssl` | `on`, with a real certificate | traffic read on the network |
| `statement_timeout` (per role) | a few seconds for apps | one slow query tying up a connection |
| `idle_in_transaction_session_timeout` | 30 s to a few minutes | a forgotten open transaction holding locks |
| `log_min_duration_statement` | e.g. `500ms` | slow queries going unnoticed ([S9](/tracks/sql-foundations/s09-ship-it)) |
| `max_connections` | leave at 100 and pool instead | memory exhausted by thousands of connections |

And a few habits: apps never log in as a superuser or as the owner; every role has its own password; and backups are tested by restoring them, which [S9](/tracks/sql-foundations/s09-ship-it) covers.

## Practice

**1.** Reports need the overdue list for any given day, without email addresses. Write migration `0006` with a function `overdue_on(day date)` that only `library_report` may call.

:::hint
A `LANGUAGE sql` function can `RETURNS TABLE (...)`. Functions can be run by everyone by default, so `REVOKE EXECUTE ... FROM PUBLIC` first.
:::

:::solution
```sql
-- 0006: the overdue list on a given day, for the reports role (no email addresses)

CREATE FUNCTION overdue_on(day date)
RETURNS TABLE (member text, title text, due_on date, days_overdue integer)
LANGUAGE sql STABLE
AS $$
    SELECT m.name, b.title, l.due_on, day - l.due_on
    FROM loans AS l
    JOIN books AS b ON b.id = l.book_id
    JOIN members AS m ON m.id = l.member_id
    WHERE l.returned_on IS NULL AND l.due_on < day
    ORDER BY l.due_on, m.name
$$;

REVOKE EXECUTE ON FUNCTION overdue_on(date) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION overdue_on(date) TO library_report;
```

```text
$ sh migrate.sh library_pg
applied 0006_overdue_on.sql
1 migration(s) applied
$ psql -U library_report -d library_pg -c "SELECT * FROM overdue_on('2026-03-15')"
   member   |              title              |   due_on   | days_overdue
------------+---------------------------------+------------+--------------
 Leo Park   | Snow Crash                      | 2026-03-03 |           12
 Tom Okafor | Stories of Your Life and Others | 2026-03-13 |            2
(2 rows)

$ psql -U library_portal -d library_pg -c "SELECT * FROM overdue_on('2026-03-15')"
ERROR:  permission denied for function overdue_on
```

A function runs with the **caller's** privileges by default (`SECURITY INVOKER`), so it can only read what `library_report` can read: the `name` column, the loans its policy allows. A **view** is different: by default it reads its tables with the view **owner's** privileges. Grant the report role `SELECT` on a view `SELECT name, email FROM members` owned by `library_owner` and it reads every email address, despite the column grant:

```text
$ psql -U library_report -d library_pg -c "SELECT * FROM all_emails ORDER BY name LIMIT 2"
   name    |      email
-----------+------------------
 Leo Park  | leo@example.org
 Mina Sato | mina@example.org
(2 rows)
```

After `ALTER VIEW all_emails SET (security_invoker = true)` (PostgreSQL 15+) the same query fails with `permission denied for table members`. Make views `security_invoker` unless you mean them to hand out access.
:::

**2.** Which members who want SMS reminders have a book due before 25 March 2026 that's still out?

:::solution
```sql
SELECT m.name, b.title, l.due_on
FROM members AS m
JOIN loans AS l ON l.member_id = m.id AND l.returned_on IS NULL
JOIN books AS b ON b.id = l.book_id
WHERE m.prefs @> '{"notify": "sms"}'
  AND l.due_on < DATE '2026-03-25'
ORDER BY l.due_on;
```

```text
     name      |  title  |   due_on
---------------+---------+------------
 Sofia Alvarez | Kindred | 2026-03-22
(1 row)
```

Nadia also wants SMS, but her book (Frankenstein) is due on 31 March.
:::

**3.** An auditor needs to read **everything**, emails included, and must never change anything. Create `library_audit` using the predefined role `pg_read_all_data`, and check what it sees in `loans`. Is that what you expected?

:::hint
`pg_read_all_data` (PostgreSQL 14+) grants `SELECT` on every table. Think about Step 5.
:::

:::solution
```sql
CREATE ROLE library_audit LOGIN;
GRANT pg_read_all_data TO library_audit;
ALTER ROLE library_audit SET default_transaction_read_only = on;
```

```text
$ psql -U library_audit -d library_pg -c "SELECT count(*) AS members_emails FROM members WHERE email LIKE '%@example.org'"
 members_emails
----------------
              5
(1 row)

$ psql -U library_audit -d library_pg -c "SELECT count(*) AS loans FROM loans"
 loans
-------
     0
(1 row)

$ psql -U library_audit -d library_pg -c "DELETE FROM books WHERE id = 1"
ERROR:  cannot execute DELETE in a read-only transaction
```

Zero loans: `pg_read_all_data` grants the privilege to read, but row-level security still filters, and no policy names `library_audit`. Either add it to the `staff_all` policy in a new migration, or give the role `BYPASSRLS` (`ALTER ROLE library_audit BYPASSRLS`), after which it sees all 11. For an auditor, `BYPASSRLS` is the honest choice: the point is to see everything. Writes are refused because the role has no write privileges at all; the read-only setting just makes the error clearer.
:::

## Project solution

> [!PROJECT]
> Build **library-pg**: `roles.sql`, five migrations, `migrate.sh`, and `prove.sh`, which logs in as each role and shows what it can and can't do. `check.sh` rebuilds a scratch database from the migrations and compares `prove.sh`'s output with `expected.txt`.

:::hint
Write `prove.sh` early and keep it running as you add grants: each refused line you expected to work tells you which `GRANT` is missing. A function `try ROLE "SQL"` that runs `psql -U ROLE -c "SQL"` covers most of it.
:::

:::solution Project solution
```text
library-pg/
├── check.sh
├── expected.txt
├── migrate.sh
├── migrations/
│   ├── 0001_schema.sql
│   ├── 0002_starting_data.sql
│   ├── 0003_privileges.sql
│   ├── 0004_row_level_security.sql
│   └── 0005_member_prefs.sql
├── portal.py
├── prove.sh
└── roles.sql
```

`0001`, `0003`, `0004`, `0005`, `roles.sql` and `portal.py` are shown in full above. `0002_starting_data.sql`:

```sql
-- 0002: the catalogue, members and loans from S1 and S2

INSERT INTO authors (name, born_year) VALUES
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

-- the S1 Step 6 changes
UPDATE books SET copies = copies + 2 WHERE shelf = 'SF-GIB-01';
UPDATE authors SET born_year = NULL WHERE name = 'Ted Chiang';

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

`migrate.sh`:

```bash
#!/bin/sh
# migrate.sh DB - apply pending migrations/NNNN_*.sql to a PostgreSQL database, each in one transaction.
# Objects are created as library_owner. Needs psql 15+ (for -1 with several -c/-f).
set -eu
db=$1
cd "$(dirname "$0")"
q() { psql -X -q -t -A -v ON_ERROR_STOP=1 -d "$db" "$@"; }
q -c "SET client_min_messages = warning" -c "CREATE TABLE IF NOT EXISTS schema_migrations (
          version integer PRIMARY KEY, name text NOT NULL, checksum text NOT NULL,
          applied_at timestamptz NOT NULL DEFAULT now())" -c "ALTER TABLE schema_migrations OWNER TO library_owner"
count=0
for file in migrations/[0-9][0-9][0-9][0-9]_*.sql; do
    name=$(basename "$file" .sql)
    version=$(echo "$name" | cut -c1-4 | sed 's/^0*//')
    sum=$(sha256sum "$file" | cut -d' ' -f1)
    recorded=$(q -c "SELECT checksum FROM schema_migrations WHERE version = $version")
    if [ -n "$recorded" ]; then
        [ "$recorded" = "$sum" ] || { echo "migrate: $name.sql was edited after it was applied" >&2; exit 1; }
        continue
    fi
    # -1 runs every -c and -f below in ONE transaction: the change and its record commit together
    if ! q -1 -c "SET ROLE library_owner" -f "$file" \
           -c "INSERT INTO schema_migrations (version, name, checksum) VALUES ($version, '${name#*_}', '$sum')"; then
        echo "migrate: $name.sql failed and was rolled back" >&2
        exit 1
    fi
    echo "applied $name.sql"
    count=$((count + 1))
done
[ "$count" -eq 0 ] && echo "database is up to date" || echo "$count migration(s) applied"
```

`prove.sh`:

```bash
#!/bin/sh
# prove.sh DB - log in as each role and show what it can and can't do.
# Each line runs in its own connection, as that role, exactly as an application would.
db=${1:-library_pg}
try() {
    role=$1; shift
    echo "$role> $*"
    if out=$(psql -X -q -t -A -F ' | ' -U "$role" -d "$db" -c "$*" 2>&1); then
        echo "${out:-ok}"
    else
        echo "$out" | sed -n 's/^\(psql: \)\{0,1\}ERROR:  /refused: /p'
    fi
}

echo "== the desk program"
try library_app "SELECT count(*) FROM loans"
try library_app "INSERT INTO loans (book_id, member_id, loaned_on, due_on) VALUES (2, 5, '2026-03-15', '2026-04-05')"
try library_app "UPDATE loans SET returned_on = '2026-03-15' WHERE book_id = 10 AND returned_on IS NULL"
try library_app "UPDATE loans SET member_id = 1 WHERE id = 1"
try library_app "DELETE FROM loans WHERE id = 1"
try library_app "DROP TABLE loans"
try library_app "UPDATE members SET prefs = prefs || '{\"notify\": \"email\"}' WHERE email = 'tom@example.org'"
try library_app "SELECT pg_sleep(6)"

# as the website does it: one transaction that first says which member is signed in
as_member() {
    member=$1; shift
    echo "library_portal (member $member)> $*"
    out=$(psql -X -q -t -A -F ' | ' -U library_portal -d "$db" -1 \
          -c '\o /dev/null' -c "SELECT set_config('app.member_id', '$member', true)" -c '\o' -c "$*" 2>&1)
    echo "${out:-ok}"
}

echo "== reports"
try library_report "SELECT count(*) FROM loans"
try library_report "SELECT name, joined FROM members ORDER BY id LIMIT 2"
try library_report "SELECT email FROM members LIMIT 1"
try library_report "UPDATE books SET copies = 9 WHERE id = 1"

echo "== the website"
try library_portal "SELECT count(*) FROM loans"
as_member 2 "SELECT b.title, l.due_on, l.returned_on FROM loans AS l JOIN books AS b ON b.id = l.book_id ORDER BY l.loaned_on"
as_member 4 "SELECT count(*) FROM loans"
try library_portal "SELECT name FROM members"
try library_portal "INSERT INTO loans (book_id, member_id, loaned_on, due_on) VALUES (1, 4, '2026-03-15', '2026-04-05')"
```

`expected.txt`:

```text
== the desk program
library_app> SELECT count(*) FROM loans
11
library_app> INSERT INTO loans (book_id, member_id, loaned_on, due_on) VALUES (2, 5, '2026-03-15', '2026-04-05')
ok
library_app> UPDATE loans SET returned_on = '2026-03-15' WHERE book_id = 10 AND returned_on IS NULL
ok
library_app> UPDATE loans SET member_id = 1 WHERE id = 1
refused: permission denied for table loans
library_app> DELETE FROM loans WHERE id = 1
refused: permission denied for table loans
library_app> DROP TABLE loans
refused: must be owner of table loans
library_app> UPDATE members SET prefs = prefs || '{"notify": "email"}' WHERE email = 'tom@example.org'
ok
library_app> SELECT pg_sleep(6)
refused: canceling statement due to statement timeout
== reports
library_report> SELECT count(*) FROM loans
12
library_report> SELECT name, joined FROM members ORDER BY id LIMIT 2
Nadia Rahman | 2025-11-02
Leo Park | 2025-12-14
library_report> SELECT email FROM members LIMIT 1
refused: permission denied for table members
library_report> UPDATE books SET copies = 9 WHERE id = 1
refused: cannot execute UPDATE in a read-only transaction
== the website
library_portal> SELECT count(*) FROM loans
0
library_portal (member 2)> SELECT b.title, l.due_on, l.returned_on FROM loans AS l JOIN books AS b ON b.id = l.book_id ORDER BY l.loaned_on
The Left Hand of Darkness | 2026-01-29 | 2026-02-02
Snow Crash | 2026-03-03 | 2026-03-15
Neuromancer | 2026-03-26 | 
library_portal (member 4)> SELECT count(*) FROM loans
2
library_portal> SELECT name FROM members
refused: permission denied for table members
library_portal> INSERT INTO loans (book_id, member_id, loaned_on, due_on) VALUES (1, 4, '2026-03-15', '2026-04-05')
refused: permission denied for table loans
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - rebuild library_check from the migrations and prove every role's permissions: sh check.sh
# Needs the roles from roles.sql (it creates them if they're missing) and a local server that lets you
# log in as each role (Homebrew and Postgres.app trust local connections by default).
set -eu
cd "$(dirname "$0")"
db=library_check
if [ -z "$(psql -X -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname = 'library_owner'")" ]; then
    psql -X -q -v ON_ERROR_STOP=1 -d postgres -f roles.sql
fi
dropdb --if-exists "$db" 2>/dev/null
createdb -O library_owner "$db"
sh migrate.sh "$db" > /dev/null
sh migrate.sh "$db" | grep -qx "database is up to date"
echo "migrations: all 5 apply, and a second run changes nothing"
sh prove.sh "$db" > actual.txt
dropdb "$db"
if diff -u expected.txt actual.txt; then
    echo "roles: every allowed action works and every other one is refused"
    rm -f actual.txt
else
    echo "roles: output differs (see above)" >&2
    exit 1
fi
```

```text
$ sh check.sh
migrations: all 5 apply, and a second run changes nothing
roles: every allowed action works and every other one is refused
```

To remove everything afterwards: `dropdb library_pg`, then `psql -d postgres -c "DROP ROLE library_app, library_report, library_portal, library_owner"` (a role that still owns objects can't be dropped, so the database goes first).
:::

> [!CHALLENGE]
> Port S5's `libdesk` data layer to PostgreSQL with `psycopg`, connecting as `library_app`: `?` parameters become `%s`, `BEGIN IMMEDIATE` becomes `SELECT ... FOR UPDATE` on the book's row (so two desks can't lend its last copy at once), and the date arithmetic gets simpler. Run S5's tests against both engines.

## Quick reference

| Task | PostgreSQL |
|---|---|
| auto id that refuses manual values | `integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| case-insensitive unique | `CREATE UNIQUE INDEX ... ON members (lower(email))` |
| a moment in time | `timestamptz` |
| migration in one transaction | `psql -1 -v ON_ERROR_STOP=1 -f file.sql` |
| a role nobody logs in as | `CREATE ROLE x NOLOGIN` |
| per-role defaults | `ALTER ROLE x SET statement_timeout = '5s'` |
| set a password safely | `\password x` in psql |
| column-level read | `GRANT SELECT (id, name) ON members TO x` |
| read everything | `GRANT pg_read_all_data TO x` |
| turn on RLS | `ALTER TABLE t ENABLE ROW LEVEL SECURITY` + `CREATE POLICY` |
| per-request setting | `SELECT set_config('app.member_id', '2', true)` in a transaction |
| views that respect the caller | `CREATE VIEW v WITH (security_invoker = true) AS ...` |
| JSON contains | `prefs @> '{"notify": "sms"}'` with a GIN index |
| JSON value as text | `prefs->>'notify'` |

## Self-check

1. Why does `library_owner` have `NOLOGIN`, and how do the migrations still create tables as it?

:::answer
Because only the owner can alter or drop the tables, and nothing should be able to connect with that power by accident. Migrations run as an administrator who is a member of `library_owner` (`GRANT library_owner TO CURRENT_USER`) and switch to it with `SET ROLE library_owner`, so the tables they create belong to the owner.
:::

2. The portal runs `SELECT count(*) FROM loans` without setting `app.member_id`. Why does it get 0 rather than an error?

:::answer
`current_setting('app.member_id', true)` returns NULL when the setting is missing, and `member_id = NULL` is never true, so the policy allows no rows. Failing closed (seeing nothing) is the safe default.
:::

3. Why must a pooled website use `set_config(..., true)` or `SET LOCAL` for the member id?

:::answer
The connection is handed to the next request after this one. A session-level setting would still be there, so the next visitor would see the previous member's rows. A transaction-local setting ends at `COMMIT` or `ROLLBACK`.
:::

4. `library_report` has `default_transaction_read_only = on`. What actually stops it from updating `books`?

:::answer
It has no `UPDATE` privilege on `books`. The read-only default can be switched off with `SET`, after which the update fails with "permission denied". The setting is a helpful default; the grants are the security boundary.
:::
