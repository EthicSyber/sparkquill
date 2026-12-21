---
title: "S0: Set up your workshop"
group: "Part 1: Your first databases"
summary: Install SQLite and PostgreSQL on macOS, Linux or Windows, make the sqlite3 shell and psql comfortable to use, load the shop sample database, and run your first queries.
labs: [bash-basics]
---
## What you'll learn

- Install **SQLite** (a database in a file) and **PostgreSQL** (a database server)
- Open a database in the `sqlite3` shell and in `psql`, and get readable output
- Load the shop sample database the [SQL reference](/sql-reference/sample-database) uses
- Run, save and re-run SQL from files
- Pick a graphical tool for browsing data

## Checklist

- [ ] `sqlite3 --version` shows 3.40 or newer
- [ ] `psql --version` works, and you can connect to a running PostgreSQL server
- [ ] the `shop` database exists in both, and `SELECT COUNT(*) FROM orders;` returns 12
- [ ] a folder for this track, for example `~/sql-projects`, ideally a git repository

## Why two databases?

The SQL in this track is the same in both, and seeing two engines side by side shows you which parts are standard and which are one engine's habit.

- **SQLite** needs no server: the whole database is one file. It's perfect for learning, for tools and apps, and for the first projects here. Most modules use it.
- **PostgreSQL** is the server database most teams use for web applications. Later modules use its extra features.

If you can only install one today, install SQLite and add PostgreSQL before S5.

> [!TIP]
> Want to try SQL before installing anything? The [SQL console](/sql-console) runs real SQLite in your browser with the shop database loaded, and its exercises check your answers. Start with [every product](/sql-console#every-product). You'll still want both databases installed for the projects.

## Install SQLite

**macOS** ships `sqlite3`. For a newer version (recommended: some features in this track need 3.38+), use Homebrew:

```bash
brew install sqlite
echo 'export PATH="$(brew --prefix sqlite)/bin:$PATH"' >> ~/.zshrc   # Homebrew doesn't replace the system one
exec zsh
sqlite3 --version
```

**Linux (Debian, Ubuntu, Kali):** `sudo apt install sqlite3`. On Fedora, `sudo dnf install sqlite`.

**Windows:** use WSL (`wsl --install`, then the Linux steps), or download the "command-line tools" bundle from sqlite.org and put `sqlite3.exe` on your `PATH`.

## Install PostgreSQL

Pick one:

| System | Easiest route |
|---|---|
| macOS | **Postgres.app** (download, drag to Applications, click Initialize), or `brew install postgresql@19 && brew services start postgresql@19` |
| Linux | `sudo apt install postgresql`, then `sudo -u postgres createuser --superuser "$USER"` so your login can create databases |
| Windows | the installer from postgresql.org, or WSL and the Linux steps |
| any, with Docker | `docker run --name pg -e POSTGRES_PASSWORD=dev -p 5432:5432 -v pgdata:/var/lib/postgresql -d postgres:19` |

(If `postgresql@19` isn't found, `brew search postgresql` shows the versions Homebrew has. Any version from 15 up works for this track.)

Check you can connect:

```bash
psql -d postgres -c 'SELECT version();'
```

With Docker, connect with `psql -h localhost -U postgres` and the password you set, or run `docker exec -it pg psql -U postgres`.

> [!TIP]
> With Docker, put the connection details in environment variables so every command picks them up: `export PGHOST=localhost PGUSER=postgres PGPASSWORD=dev`. Fine for a local throwaway server; never do it with a real password.

## Make the shells comfortable

The `sqlite3` shell reads `~/.sqliterc` when it starts. Create it with:

```text
.headers on
.mode box
PRAGMA foreign_keys = ON;
```

Now results come out as tidy tables, and foreign keys are enforced in every session (SQLite leaves them off by default; see [SQLite](/sql-reference/sqlite)).

For `psql`, `~/.psqlrc` does the same job. Useful lines:

```text
\pset null 'NULL'
\timing on
\x auto
```

`\pset null` shows NULLs as `NULL` instead of blank, so you can tell them apart from empty text. `\x auto` switches to one-column-per-line for wide rows.

## Load the shop database

The [sample database](/sql-reference/sample-database) page has three scripts: `schema-sqlite.sql`, `schema-pg.sql` and `data.sql`. Save them into `~/sql-projects/shop/`, then:

```bash
cd ~/sql-projects/shop
sqlite3 shop.db < schema-sqlite.sql
sqlite3 shop.db < data.sql

createdb shop
psql -d shop -f schema-pg.sql
psql -d shop -f data.sql
```

## Your first queries

Open the SQLite database with `sqlite3 shop.db` and try:

```sql
SELECT COUNT(*) AS orders FROM orders;
```

```text
 orders
--------
     12
(1 row)
```

```sql
SELECT name, category, price
FROM products
WHERE stock = 0;
```

```text
       name       |   category  | price
------------------+-------------+-------
 USB-C hub        | peripherals | 39.99
 Portable speaker | audio       | 49.00
(2 rows)
```

Then the same in `psql -d shop`. The answers are the same; only the look differs. A few shell commands to know:

| Job | sqlite3 | psql |
|---|---|---|
| list tables | `.tables` | `\dt` |
| describe a table | `.schema products` | `\d products` |
| run a file | `.read file.sql` | `\i file.sql` |
| help | `.help` | `\?` |
| quit | `.quit` or Ctrl+D | `\q` or Ctrl+D |

Statements end with `;`. If the prompt changes to `...>` (SQLite) or `shop-#` (psql), the shell is waiting for the rest of a statement: type `;` and Enter.

## Work from files

Typing into a shell is for exploring. Anything you want to keep goes in a `.sql` file that you can run again:

```bash
sqlite3 shop.db < report.sql            # run a file
sqlite3 -box shop.db < report.sql       # with tidy output, from scripts too
psql -d shop -f report.sql
```

Every project in this track ends with files like that, plus a small `check.sh` that rebuilds the database and checks the answers.

## A graphical tool (optional)

Seeing the tables helps at first. Good free choices:

- **DB Browser for SQLite** (sqlitebrowser.org): open a `.db` file, browse, edit and run queries.
- **pgAdmin** (pgadmin.org) for PostgreSQL.
- **DBeaver Community** (dbeaver.io): one tool for both, and most other databases.
- **VS Code**: several extensions add a database explorer and run the SQL file you're editing; search the marketplace for "SQLite" or "PostgreSQL".

Use whichever you like, but get comfortable with the command-line shells too: they're on every server, and scripts use them.

## Self-check

1. Where does a SQLite database live, and where does a PostgreSQL one?

:::answer
A SQLite database is a single file (`shop.db`) that your program or the `sqlite3` shell opens directly. A PostgreSQL database lives inside a server process; clients such as `psql` connect to it over a socket or the network.
:::

2. Why put `PRAGMA foreign_keys = ON;` in `~/.sqliterc`?

:::answer
SQLite doesn't enforce foreign keys unless each connection turns them on. The rc file does it for every interactive session, so your experiments behave like a correctly configured program.
:::

3. The prompt shows `...>` and nothing happens. What's wrong?

:::answer
The statement isn't finished: usually a missing `;`, or an unclosed quote or parenthesis. Type the rest (often just `;`) and press Enter.
:::
