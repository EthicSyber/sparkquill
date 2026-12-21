---
title: "S9: Ship it"
group: "Part 4: Scale and safety"
summary: Put a database project into production shape - tests in CI against a real PostgreSQL, migrations on deploy, backups you've restored, and monitoring for slow queries.
---
## What you'll build

Your library now has a schema built from migrations ([S5](/tracks/sql-foundations/s05-migrations-and-a-data-layer)), roles and row-level security in PostgreSQL ([S6](/tracks/sql-foundations/s06-postgresql-for-apps)), and you know how to find a slow query ([S7](/tracks/sql-foundations/s07-performance)). This last module is about everything that keeps a database safe once real people depend on it:

- every change is tested automatically, against the **same database engine** production runs,
- deploying runs the migrations, and a bad one **can't leave the database half-changed**,
- there are **backups**, and you have **proved** they restore,
- you can see which queries are costing the server time.

The project is **library-release**: the two library projects from S5 and S6 in one repository, with scripts to back up, restore and deploy, tests for each of those scripts, and a GitHub Actions workflow that runs everything on every push:

```text
$ sh check.sh
migrations: all 6 apply, and a second run changes nothing
tests: Ran 13 tests in 0.070s, all passed
session: output matches
deploy (sqlite): up to date, good migration applied, bad one rolled back
sqlite: the restored database is identical (12 loans, including today's)
sqlite: it needs no migrations
sqlite: restore refuses to overwrite a database
migrations: all 5 apply, and a second run changes nothing
roles: every allowed action works and every other one is refused
deploy (pg): up to date, good migration applied, bad one rolled back
pg: the restored database is identical, schema, data, grants and policies
pg: it needs no migrations
pg: every role can do exactly what it could before
pg: restore refuses to overwrite a database
all checks passed
```

## What you'll learn

- Running tests in **GitHub Actions** against a real PostgreSQL **service container**, on several versions at once
- A **deploy** that backs up, migrates and smoke-tests, and what "rolling back" really means for a database
- Backups that are consistent while the app runs: SQLite **`.backup`**, PostgreSQL **`pg_dump`** and **`pg_restore`**
- **Testing a restore**, and the things a backup doesn't contain
- Finding expensive queries with **`pg_stat_statements`** and the **slow-query log**
- A checklist for a production database

You need everything from S5 and S6: Python 3.12+, the `sqlite3` shell, and PostgreSQL 15+ with the library roles. For the CI part you need a GitHub account (free) and `git`.

## Step 1: one repository

Start a new folder and copy in your finished projects from S5 and S6, unchanged:

```text
library-release/
├── libdesk/          the S5 project: migrations, migrate.py, the libdesk package, tests, check.sh
├── library-pg/       the S6 project: roles.sql, migrations, migrate.sh, prove.sh, check.sh
├── ops/              new: backup.sh, restore.sh, deploy.sh, slow-queries.sql
├── test-deploy.sh    new
├── test-restore.sh   new
├── check.sh          new: runs everything
└── .github/workflows/ci.yml
```

Each project still has its own `check.sh`, and both still pass. Everything new in this module goes in `ops/` and the files beside it.

Keep databases, backups and test output out of git:

```text
*.db
*.dump
backups/
actual*.txt
__pycache__/
.venv/
```

> [!WARNING]
> Never commit a database file or a backup. Even a "test" copy tends to end up holding real email addresses, and anything pushed to a repository should be treated as public forever, even after you delete it.

## Step 2: backups that are consistent

Copying a database file with `cp` while the program is using it can catch it halfway through a write: half the old page, half the new. The copy might open fine and still be wrong. Both engines have a proper way to copy a live database.

**SQLite: `.backup`.** The `sqlite3` shell's `.backup` command uses SQLite's **online backup API**, which copies the database page by page as one consistent snapshot, even while other connections write. (`VACUUM INTO 'file.db'` does the same and also compacts the copy.)

**PostgreSQL: `pg_dump`.** It reads the whole database inside one transaction, so it sees one snapshot while the application carries on. With **`-Fc`** (custom format) it writes a compressed archive that **`pg_restore`** reads. From the archive you can restore everything, or pick out one table, or just list what's inside.

`ops/backup.sh` does either, names the file with the time in UTC, and checks the backup before reporting success:

```bash
#!/bin/sh
# backup.sh sqlite|pg DB DIR - make a consistent backup of a live database in DIR, check it, print its path.
#   sqlite: DB is the database file; the backup is a database file you can open directly.
#   pg:     DB is the database name; the backup is a pg_dump archive (custom format) for pg_restore.
# Safe while the application is running: neither engine needs the database to be idle.
set -eu
engine=$1 db=$2 dir=$3
mkdir -p "$dir"
stamp=$(date -u +%Y%m%dT%H%M%SZ)
case $engine in
sqlite)
    [ -f "$db" ] || { echo "backup: no such database file: $db" >&2; exit 1; }
    out="$dir/$(basename "$db" .db)-$stamp.db"
    n=1; while [ -e "$out" ]; do n=$((n + 1)); out="$dir/$(basename "$db" .db)-$stamp-$n.db"; done
    # .backup uses SQLite's online backup API: a consistent copy even while others write
    sqlite3 "$db" ".backup '$out'"
    check=$(sqlite3 "$out" "PRAGMA integrity_check")
    [ "$check" = ok ] || { echo "backup: $out failed its integrity check: $check" >&2; exit 1; }
    ;;
pg)
    out="$dir/$db-$stamp.dump"
    n=1; while [ -e "$out" ]; do n=$((n + 1)); out="$dir/$db-$stamp-$n.dump"; done
    # -Fc: compressed archive that pg_restore can restore all of, or pick parts from.
    # pg_dump reads one snapshot, so the dump is consistent while the app keeps working.
    pg_dump -Fc -d "$db" -f "$out"
    pg_restore --list "$out" > /dev/null || { echo "backup: $out can't be read back" >&2; exit 1; }
    ;;
*)
    echo "usage: backup.sh sqlite|pg DB DIR" >&2; exit 2 ;;
esac
echo "$out"
```

```text
$ sh ops/backup.sh sqlite libdesk/library.db backups
backups/library-20261221T093604Z.db
$ sh ops/backup.sh pg library_pg backups
backups/library_pg-20261221T093922Z.dump
$ pg_restore --list backups/library_pg-20261221T093922Z.dump | grep 'TABLE DATA'
3447; 0 26729 TABLE DATA public authors library_owner
3449; 0 26739 TABLE DATA public books library_owner
3453; 0 26767 TABLE DATA public loans library_owner
3451; 0 26757 TABLE DATA public members library_owner
3445; 0 26720 TABLE DATA public schema_migrations library_owner
```

A backup on the same disk as the database isn't much of a backup: the disk is one of the things that fails. The usual rule is **3-2-1**: three copies, on two kinds of storage, one of them somewhere else. Copy the files off the server (to object storage, another machine, or both) and keep several days, not just the latest.

> [!NOTE]
> `pg_dump` takes a snapshot, so you lose whatever happened since the last one. When losing even an hour of changes is too much, PostgreSQL can also keep a copy of its **write-ahead log** (WAL) and replay it to any moment: **point-in-time recovery**. Tools such as pgBackRest and Barman set that up, and managed PostgreSQL services do it for you. For SQLite, Litestream streams changes to object storage in the same way. Start with dumps; add those when you need them.

## Step 3: a backup you haven't restored is a hope

Backups fail silently. The script ran but wrote nothing, the disk filled up, the archive is fine but a role is missing on the new server. The only way to know is to restore one, regularly, and check the result.

`ops/restore.sh` restores into a **new** database and refuses to overwrite an existing one:

```bash
#!/bin/sh
# restore.sh sqlite|pg BACKUP TARGET - restore a backup into a NEW database, and check it.
# It never overwrites an existing database: restore beside the live one, check it, then swap.
#   sqlite: TARGET is a file that must not exist yet.
#   pg:     TARGET is a database name that must not exist yet. The roles must already exist on
#           the server (they aren't in a pg_dump): run roles.sql, or restore `pg_dumpall --roles-only`.
set -eu
engine=$1 backup=$2 target=$3
case $engine in
sqlite)
    [ ! -e "$target" ] || { echo "restore: $target already exists" >&2; exit 1; }
    sqlite3 "$backup" ".backup '$target'"
    check=$(sqlite3 "$target" "PRAGMA integrity_check")
    [ "$check" = ok ] || { echo "restore: integrity check failed: $check" >&2; exit 1; }
    bad=$(sqlite3 "$target" "PRAGMA foreign_key_check")
    [ -z "$bad" ] || { echo "restore: broken foreign keys: $bad" >&2; exit 1; }
    ;;
pg)
    if [ -n "$(psql -X -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname = '$target'")" ]; then
        echo "restore: database $target already exists" >&2; exit 1
    fi
    createdb -O library_owner "$target"
    # one transaction: either everything is restored, or nothing is
    if ! pg_restore --exit-on-error --single-transaction -d "$target" "$backup"; then
        dropdb "$target"
        echo "restore: failed, and $target was removed" >&2; exit 1
    fi
    psql -X -q -d "$target" -c "ANALYZE"     # pg_restore doesn't restore planner statistics
    ;;
*)
    echo "usage: restore.sh sqlite|pg BACKUP TARGET" >&2; exit 2 ;;
esac
echo "restored $backup into $target"
```

Why never restore over the live database? Because the moment you need a restore is the moment you're most likely to make a mistake. Restore beside it, check the copy, then switch the application over (or rename: `ALTER DATABASE library_pg RENAME TO library_pg_broken;` then rename the restored one into place). The old one stays around until you're sure.

Two details in it are worth knowing:

- **Roles aren't in a `pg_dump`.** Roles belong to the whole server, not to one database, so the dump says "owned by `library_owner`, `SELECT` granted to `library_report`" but doesn't create those roles. On a new server, create them first, from `roles.sql` or from `pg_dumpall --roles-only`, which dumps every role on a server (without the data).
- **Statistics aren't restored.** The planner's statistics are rebuilt by `ANALYZE`, so run it after a restore, or the first queries may get poor plans.

`test-restore.sh` is the test. It builds a database from the migrations, uses it a little, backs it up, restores the backup, and then proves the copy is the same and works: the same rows, no migrations pending, and (for PostgreSQL) every role able to do exactly what it could before, using S6's `prove.sh`:

```bash
#!/bin/sh
# test-restore.sh sqlite|pg - a backup you haven't restored is a hope, not a backup.
# Builds a database from the migrations, uses it, backs it up, restores the backup into a new
# database and proves the copy is the same and works.
set -eu
cd "$(dirname "$0")"
engine=$1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
case $engine in
sqlite)
    live=$work/library.db
    python3 libdesk/migrate.py "$live" > /dev/null
    desk() { (cd libdesk && python3 -m libdesk --db "$live" --today 2026-03-15 "$@" > /dev/null); }
    desk return SF-STE-01 leo@example.org
    desk lend SF-STE-01 mina@example.org
    backup=$(sh ops/backup.sh sqlite "$live" "$work/backups")
    sh ops/restore.sh sqlite "$backup" "$work/restored.db" > /dev/null
    sqlite3 "$live" .dump > "$work/live.sql"
    sqlite3 "$work/restored.db" .dump > "$work/restored.sql"
    cmp -s "$work/live.sql" "$work/restored.sql" || { echo "sqlite: the restored database differs" >&2; exit 1; }
    loans=$(sqlite3 "$work/restored.db" "SELECT count(*) FROM loans")
    echo "sqlite: the restored database is identical ($loans loans, including today's)"
    python3 libdesk/migrate.py "$work/restored.db" | grep -qx "database is up to date"
    echo "sqlite: it needs no migrations"
    if sh ops/restore.sh sqlite "$backup" "$work/restored.db" 2> /dev/null; then
        echo "sqlite: restore overwrote an existing database" >&2; exit 1
    fi
    echo "sqlite: restore refuses to overwrite a database"
    ;;
pg)
    live=library_live restored=library_restored
    if [ -z "$(psql -X -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname = 'library_owner'")" ]; then
        psql -X -q -v ON_ERROR_STOP=1 -d postgres -f library-pg/roles.sql
    fi
    dropdb --if-exists "$live" 2>/dev/null; dropdb --if-exists "$restored" 2>/dev/null
    createdb -O library_owner "$live"
    sh library-pg/migrate.sh "$live" > /dev/null
    psql -X -q -U library_app -d "$live" -c "UPDATE loans SET returned_on = '2026-03-15' WHERE book_id = 10 AND returned_on IS NULL"
    backup=$(sh ops/backup.sh pg "$live" "$work/backups")
    sh ops/restore.sh pg "$backup" "$restored" > /dev/null
    # plain-text dumps of both, minus the \restrict lines that hold a random key
    dump() { pg_dump -d "$1" | grep -v '^\\\(un\)\{0,1\}restrict '; }
    dump "$live" > "$work/live.sql"
    dump "$restored" > "$work/restored.sql"
    cmp -s "$work/live.sql" "$work/restored.sql" || { diff "$work/live.sql" "$work/restored.sql" | head; echo "pg: the restored database differs" >&2; exit 1; }
    echo "pg: the restored database is identical, schema, data, grants and policies"
    sh library-pg/migrate.sh "$restored" | grep -qx "database is up to date"
    echo "pg: it needs no migrations"
    # prove.sh changes data, so run it on the restored copy only after the comparison
    psql -X -q -d "$restored" -c "UPDATE loans SET returned_on = NULL WHERE book_id = 10 AND returned_on = '2026-03-15'"
    sh library-pg/prove.sh "$restored" | diff -u library-pg/expected.txt - > "$work/prove.diff" ||
        { cat "$work/prove.diff"; echo "pg: roles behave differently on the restored database" >&2; exit 1; }
    echo "pg: every role can do exactly what it could before"
    if sh ops/restore.sh pg "$backup" "$restored" 2> /dev/null; then
        echo "pg: restore overwrote an existing database" >&2; exit 1
    fi
    echo "pg: restore refuses to overwrite a database"
    dropdb "$live"; dropdb "$restored"
    ;;
*)
    echo "usage: test-restore.sh sqlite|pg" >&2; exit 2 ;;
esac
```

```text
$ sh test-restore.sh pg
pg: the restored database is identical, schema, data, grants and policies
pg: it needs no migrations
pg: every role can do exactly what it could before
pg: restore refuses to overwrite a database
```

Comparing two plain-text `pg_dump`s is a simple and thorough way to check that two databases match: they list every table, row, grant and policy in the same order. The one line that always differs is `\restrict`, which recent versions of `pg_dump` add with a random key (it stops a malicious dump from running `psql` commands), so the script leaves it out.

## Step 4: deploying migrations

A deploy puts new code in place and brings the database up to date for it. `ops/deploy.sh` does the database half in three steps:

1. **Back up**, so there's a copy from just before the change.
2. **Migrate**, with the migration runner from S5 or S6.
3. **Smoke-test**: a quick check that the basics still work. For PostgreSQL it connects as `library_app`, the application's own role, because a migration that forgot a `GRANT` passes every test run as a superuser and fails the moment the real app connects.

```bash
#!/bin/sh
# deploy.sh sqlite|pg DB - deploy this release's migrations: back up, migrate, smoke-test.
#   sqlite: DB is the database file.   pg: DB is the database name.
# Backups go to $BACKUP_DIR (default: backups/ next to this release).
# If a migration fails it rolls back by itself and the database is left as it was; the backup
# is for the failure no transaction can undo: a migration that worked but did the wrong thing.
set -eu
engine=$1 db=$2
case $engine in sqlite) case $db in /*) ;; *) db="$PWD/$db" ;; esac ;; esac
backups=${BACKUP_DIR:-backups}
case $backups in /*) ;; *) backups="$PWD/$backups" ;; esac
cd "$(dirname "$0")/.."

echo "1/3 backup"
backup=$(sh ops/backup.sh "$engine" "$db" "$backups")
echo "    $backup"

echo "2/3 migrate"
case $engine in
sqlite) migrate() { python3 libdesk/migrate.py "$db"; } ;;
pg)     migrate() { sh library-pg/migrate.sh "$db"; } ;;
*)      echo "usage: deploy.sh sqlite|pg DB" >&2; exit 2 ;;
esac
if ! out=$(migrate 2>&1); then
    echo "$out" | sed 's/^/    /'
    echo "deploy stopped: the failed migration was rolled back and the database is unchanged" >&2
    echo "    backup from before this deploy: $backup" >&2
    exit 1
fi
echo "$out" | sed 's/^/    /'

echo "3/3 smoke test"
case $engine in
sqlite)
    [ "$(sqlite3 "$db" 'PRAGMA integrity_check')" = ok ]
    books=$(sqlite3 "$db" "SELECT count(*) FROM books")
    (cd libdesk && python3 -m libdesk --db "$db" overdue > /dev/null)
    echo "    integrity ok, $books books, the desk program runs"
    ;;
pg)
    # as the application's own role, so a missing GRANT shows up here and not in production
    books=$(psql -X -tA -U library_app -d "$db" -c "SELECT count(*) FROM books")
    echo "    library_app can read $books books"
    ;;
esac
echo "deployed"
```

### What if a migration fails?

Both runners apply each migration **inside a transaction**, together with the row that records it. SQLite and PostgreSQL can both roll back schema changes (`CREATE`, `ALTER`, `DROP`), not just data, so a migration that fails halfway leaves *nothing* behind. (Not every database can: MySQL, for one, commits each schema change on its own.)

`test-deploy.sh` proves it. It deploys three times to a copy of the release: once with nothing new, once with a good migration, and once with a bad one: a "phone numbers must be unique" migration that first fills every missing number with `''`, which makes them all the same.

```bash
#!/bin/sh
# test-deploy.sh sqlite|pg - deploy three times on a copy of this release: nothing to do, a good
# migration, then a bad one. The bad one must roll back and leave the database exactly as it was.
set -eu
cd "$(dirname "$0")"
engine=$1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/release"
cp -R libdesk library-pg ops "$work/release/"
export BACKUP_DIR="$work/backups"
# the backup path has a timestamp in it, so show only its file extension
deploy() {
    status=0
    out=$(sh "$work/release/ops/deploy.sh" "$engine" "$db" 2>&1) || status=$?
    printf '%s\n' "$out" | sed -E 's#/[^ ]*/([a-z_]+)-[0-9TZ-]+\.(db|dump)$#backups/\1-<time>.\2#'
    return $status
}
case $engine in
sqlite)
    db=$work/library.db
    python3 libdesk/migrate.py "$db" > /dev/null
    dir=$work/release/libdesk/migrations
    columns() { sqlite3 "$db" "SELECT group_concat(name, ', ') FROM pragma_table_info('members')"; }
    version() { sqlite3 "$db" "SELECT max(version) FROM schema_migrations"; }
    ;;
pg)
    db=library_deploy
    if [ -z "$(psql -X -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname = 'library_owner'")" ]; then
        psql -X -q -v ON_ERROR_STOP=1 -d postgres -f library-pg/roles.sql
    fi
    dropdb --if-exists "$db" 2>/dev/null
    createdb -O library_owner "$db"
    sh library-pg/migrate.sh "$db" > /dev/null
    dir=$work/release/library-pg/migrations
    columns() { psql -X -tA -d "$db" -c "SELECT string_agg(attname, ', ' ORDER BY attnum) FROM pg_attribute
                                         WHERE attrelid = 'members'::regclass AND attnum > 0 AND NOT attisdropped"; }
    version() { psql -X -tA -d "$db" -c "SELECT max(version) FROM schema_migrations"; }
    ;;
*)
    echo "usage: test-deploy.sh sqlite|pg" >&2; exit 2 ;;
esac
next=$(( $(version) + 1 ))

echo "== deploy with nothing new"
deploy

echo "== deploy a good migration"
printf -- '-- members can leave a phone number\nALTER TABLE members ADD COLUMN phone TEXT;\n' \
    > "$dir/$(printf %04d $next)_member_phone.sql"
deploy

echo "== deploy a bad migration"
printf -- '-- phone numbers must be unique (but everyone who has none would get the same empty one)\nUPDATE members SET phone = '"''"' WHERE phone IS NULL;\nCREATE UNIQUE INDEX members_phone ON members (phone);\n' \
    > "$dir/$(printf %04d $((next + 1)))_unique_phone.sql"
before=$(columns)/$(version)
if deploy; then echo "the bad migration was deployed" >&2; exit 1; fi
[ "$(columns)/$(version)" = "$before" ]
echo "== after the failed deploy"
echo "schema version $(version); members columns: $(columns)"
case $engine in
sqlite) blanks=$(sqlite3 "$db" "SELECT count(*) FROM members WHERE phone = ''") ;;
pg)     blanks=$(psql -X -tA -d "$db" -c "SELECT count(*) FROM members WHERE phone = ''") ;;
esac
echo "members with an empty phone: $blanks (the UPDATE rolled back with the index)"
echo "backups taken: $(ls "$BACKUP_DIR" | wc -l | tr -d ' ')"
[ "$engine" = pg ] && dropdb "$db"
exit 0
```

On PostgreSQL:

```text
== deploy with nothing new
1/3 backup
    backups/library_deploy-<time>.dump
2/3 migrate
    database is up to date
3/3 smoke test
    library_app can read 12 books
deployed
== deploy a good migration
1/3 backup
    backups/library_deploy-<time>.dump
2/3 migrate
    applied 0006_member_phone.sql
    1 migration(s) applied
3/3 smoke test
    library_app can read 12 books
deployed
== deploy a bad migration
1/3 backup
    backups/library_deploy-<time>.dump
2/3 migrate
    psql:migrations/0007_unique_phone.sql:3: ERROR:  could not create unique index "members_phone"
    DETAIL:  Key (phone)=() is duplicated.
    migrate: 0007_unique_phone.sql failed and was rolled back
deploy stopped: the failed migration was rolled back and the database is unchanged
    backup from before this deploy: backups/library_deploy-<time>.dump
== after the failed deploy
schema version 6; members columns: id, name, email, joined, prefs, phone
members with an empty phone: 0 (the UPDATE rolled back with the index)
backups taken: 3
```

The `UPDATE` ran, then the `CREATE UNIQUE INDEX` failed, and the transaction took both back: no empty phone numbers, no index, schema version unchanged. SQLite's run goes the same way, with its own error message:

```text
2/3 migrate
    migrate: 0008_unique_phone.sql failed and was rolled back: UNIQUE constraint failed: members.phone
```

### Rolling back after a migration that worked

The harder case is a migration that **succeeded** and turned out to be wrong, and by now real users have written data. You can't undo it by restoring the backup without losing everything written since. Two habits make this rare and recoverable:

- **Roll forward.** Fix it with a *new* migration, the same way you'd fix a bug with a new commit. That's also why the runners refuse a migration file that was edited after it ran: history is fixed.
- **Expand, then contract.** Make changes in steps that old and new code can both live with. To rename a column: add the new column and copy the data (expand), deploy code that uses the new column, and only in a later release drop the old one (contract). At every point, the code that's running works with the schema that's there, so going back to the previous code version is always safe.

Keep the backup for the disaster no migration can fix, and practise using it (Practice 2).

## Step 5: CI with a real PostgreSQL

**Continuous integration** (CI) runs your checks on every push, on a fresh machine, so "works on my laptop" isn't the only evidence. GitHub Actions is free for public repositories and has free minutes for private ones. A **workflow** is a YAML file in `.github/workflows/`:

```yaml
# ci.yml - run every check on each push and pull request: SQLite on two Python versions,
# PostgreSQL on the oldest and newest server versions the project supports.
name: ci

on:
  push:
  pull_request:

jobs:
  sqlite:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false            # let every combination finish, so you see all failures at once
      matrix:
        python: ["3.12", "3.14"]
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: ${{ matrix.python }}
      - name: Install the sqlite3 shell
        run: command -v sqlite3 || (sudo apt-get update && sudo apt-get install -y sqlite3)
      - run: sh check.sh sqlite

  postgres:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        postgres: ["15", "19"]
    # Run the steps inside the same image as the server, so psql, pg_dump and pg_restore
    # are exactly the server's version (pg_dump refuses to dump a newer server).
    container: postgres:${{ matrix.postgres }}
    services:
      db:                         # reachable from the job container as the host "db"
        image: postgres:${{ matrix.postgres }}
        env:
          # A throwaway database that lives for this job only, so no passwords.
          # Never use trust authentication on a server anyone else can reach.
          POSTGRES_HOST_AUTH_METHOD: trust
        options: >-
          --health-cmd pg_isready
          --health-interval 2s
          --health-timeout 5s
          --health-retries 15
    env:
      PGHOST: db
      PGUSER: postgres
    steps:
      - uses: actions/checkout@v7
      - run: sh check.sh pg
```

What each part does:

- **`on: push` and `pull_request`**: when it runs.
- **`jobs`**: `sqlite` and `postgres` run in parallel, on fresh Ubuntu machines (`runs-on`).
- **`strategy.matrix`**: runs the job once per value. Here the SQLite job runs on the oldest and newest Python the project supports, and the PostgreSQL job on PostgreSQL 15 and 19, so a feature that only exists in a newer version fails the build instead of a user's install. That's four jobs from two definitions.
- **`services`**: a container that runs beside the job for as long as it lasts. Here it's a real PostgreSQL server, the same software as production, not a stand-in. The `--health-cmd pg_isready` options make GitHub wait until the server accepts connections before starting the steps.
- **`container`**: runs the steps themselves inside the `postgres` image too. That's an easy way to get `psql`, `pg_dump` and `pg_restore` of exactly the server's version; `pg_dump` refuses to dump a server newer than itself.
- **`env`**: `PGHOST` and `PGUSER` are read by every PostgreSQL tool, so the scripts need no changes to find the server at the host name `db`.
- **`uses: actions/checkout@v7`**: a ready-made step that checks out your repository. The `@v7` pins the major version.

To try it, create a repository on GitHub (an empty one, without a README) and push:

```text
$ git init -b main
$ git add .
$ git commit -m "library-release"
$ git remote add origin https://github.com/YOUR-NAME/library-release.git
$ git push -u origin main
```

Open the repository's **Actions** tab to watch the four jobs run. Each shows the output of `sh check.sh`, and a red cross on a commit means one of them failed. Click it to see which check, and why.

> [!TIP]
> In the repository's **Settings → Branches**, a branch protection rule (or ruleset) can require the CI jobs to pass before a pull request can be merged. Then a broken migration can't reach `main` at all.

> [!PITFALL]
> `POSTGRES_HOST_AUTH_METHOD: trust` lets anyone who can reach the server log in as anyone, with no password. It's fine here because the server exists for one CI job and nobody else can reach it. Never use it on a server that keeps running, and never put real passwords in a workflow file: use the repository's **secrets** for those.

## Step 6: watching what the database does

Once the library is live, two PostgreSQL features tell you which queries need work.

The **slow-query log** writes any statement that takes longer than a limit to the server log:

```sql
ALTER SYSTEM SET log_min_duration_statement = '250ms';
SELECT pg_reload_conf();
```

```text
LOG:  duration: 459.247 ms  statement: SELECT to_char(o.ordered_at, 'YYYY-MM') AS month, sum(oi.qty * oi.unit_cents) AS cents FROM orders AS o JOIN order_items AS oi ON oi.order_id = o.id WHERE o.status <> 'cancelled' AND o.ordered_at >= TIMESTAMP '2025-01-01' GROUP BY month ORDER BY month
```

**`pg_stat_statements`** goes further: it adds up the calls, total time and rows of every statement, with the constants replaced by `$1`, `$2`, so the same query with different values counts as one. It has to be loaded when the server starts:

```sql
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';
-- restart the server (brew services restart postgresql@18, or restart Postgres.app), then in the database:
CREATE EXTENSION pg_stat_statements;
```

(`ALTER SYSTEM` writes to `postgresql.auto.conf` and needs a superuser. A managed service has its own settings page for both of these.)

`ops/slow-queries.sql` lists the statements that cost most in total:

```sql
-- slow-queries.sql: the statements that cost the server most time since the last reset.
-- Needs pg_stat_statements: shared_preload_libraries = 'pg_stat_statements' (restart),
-- then CREATE EXTENSION pg_stat_statements; in the database. Run: psql -d DB -f slow-queries.sql
SELECT calls,
       round(total_exec_time::numeric) AS total_ms,
       round(mean_exec_time::numeric, 1) AS mean_ms,
       rows,
       left(regexp_replace(query, '\s+', ' ', 'g'), 60) AS query
FROM pg_stat_statements
WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
ORDER BY total_exec_time DESC
LIMIT 5;
```

Here it is on S7's big shop, after running the benchmark before and after the fixes:

```text
bigshop=# \i ops/slow-queries.sql
 calls | total_ms | mean_ms | rows  |                            query
-------+----------+---------+-------+--------------------------------------------------------------
     3 |     1419 |   473.1 |    36 | SELECT to_char(o.ordered_at, $1) AS month, sum(oi.qty * oi.u
 23856 |      797 |     0.0 | 23856 | UPDATE orders SET status = $2 WHERE id = $1
     3 |      307 |   102.4 | 24600 | UPDATE orders SET status = $1 WHERE status = $2 AND ordered_
     3 |      254 |    84.5 |    60 | SELECT id, customer_id FROM orders ORDER BY id LIMIT $1 OFFS
     6 |      141 |    23.5 |    30 | SELECT p.id, sum(oi.qty) AS units FROM products AS p JOIN or
(5 rows)
```

The second line is the lesson. Each of those `UPDATE`s took a fraction of a millisecond, far below any slow-query limit, so the log never showed them. But there were 23,856 of them: S7's one-row-at-a-time loop. Sorting by **total** time finds the queries that are cheap one at a time and expensive in bulk. `SELECT pg_stat_statements_reset();` starts the counts again, for example after a release.

## Step 7: the production checklist

Before real people depend on the database, go through this list. Every item comes from a module in this track.

| | Check | Where |
|---|---|---|
| ☐ | The schema is built only by numbered migrations, kept in git | S5 |
| ☐ | Every query from code uses parameters, never string building | S5, [SQL injection](/sql-reference/sql-injection-and-parameters) |
| ☐ | Constraints (`NOT NULL`, `CHECK`, keys) guard the data, not just the code | S1, S2 |
| ☐ | The application logs in with its own role, with only the rights it needs | S6 |
| ☐ | No passwords in code, config files in git, or CI workflows | S6, this module |
| ☐ | Timeouts are set: `statement_timeout`, `idle_in_transaction_session_timeout` | S6 |
| ☐ | Connections are pooled | S6 |
| ☐ | The queries that matter have been checked with `EXPLAIN`, on realistic data | S7 |
| ☐ | CI runs every test on the same engine and versions as production | this module |
| ☐ | Deploys back up first, migrate in transactions, and smoke-test as the app's role | this module |
| ☐ | Backups run on a schedule, are copied off the server, and a restore is tested | this module |
| ☐ | Roles can be recreated on a new server (`roles.sql` or `pg_dumpall --roles-only`) | this module |
| ☐ | Slow queries are visible: `log_min_duration_statement`, `pg_stat_statements` | this module |
| ☐ | Someone gets told when the disk is filling up, backups fail, or CI goes red | your monitoring |

More on each in the reference: [migrations and backups](/sql-reference/migrations-and-backups), [find slow queries](/sql-reference/how-to-find-slow-queries), and [PostgreSQL](/sql-reference/postgresql).

## Practice

**1.** Fix the bad migration so the deploy goes through. The rule "no two members may share a phone number" should still hold, for members who have one.

:::hint
The migration failed, so it was never recorded, and you may change or replace the file. (Once a migration has run anywhere, it's fixed forever.) What do `UNIQUE` indexes do with `NULL`?
:::

:::solution
Leave missing numbers as `NULL`. In both SQLite and PostgreSQL a `UNIQUE` index treats every `NULL` as different from every other, so any number of members can have no phone, while two members can't share one:

```sql
-- no two members may give the same phone number (members without one are fine)
CREATE UNIQUE INDEX members_phone ON members (phone);
```

```text
applied 0007_member_phone.sql
applied 0008_unique_phone.sql
8 migration(s) applied
sqlite> UPDATE members SET phone = '555-0100' WHERE id = 1;
sqlite> UPDATE members SET phone = '555-0100' WHERE id = 2;
Runtime error: UNIQUE constraint failed: members.phone (19)
```

```text
library_pg=# UPDATE members SET phone = '555-0100' WHERE id IN (1, 2);
ERROR:  duplicate key value violates unique constraint "members_phone"
DETAIL:  Key (phone)=(555-0100) already exists.
```

The lesson behind the bug: `''` isn't "no value". Use `NULL` for "unknown", and let constraints work with it.
:::

**2.** Someone runs `DELETE FROM loans WHERE member_id = 2` on the live database by mistake. Other members' loans have changed since last night's backup, so restoring the whole backup would lose their changes. Get back just the three deleted rows.

:::hint
Restore the backup into a scratch database with `ops/restore.sh`, copy the rows you need out of it with `\copy ... TO`, and into the live database with `\copy ... FROM`.
:::

:::solution
```text
$ sh ops/restore.sh pg backups/library_pg-20261221T093922Z.dump library_scratch
restored backups/library_pg-20261221T093922Z.dump into library_scratch
$ psql -d library_scratch -c "\copy (SELECT * FROM loans WHERE member_id = 2) TO 'member2-loans.csv' WITH (FORMAT csv, HEADER)"
COPY 3
$ psql -d library_pg -c "\copy loans FROM 'member2-loans.csv' WITH (FORMAT csv, HEADER)"
COPY 3
$ psql -d library_pg -c "SELECT member_id, count(*) FROM loans GROUP BY 1 ORDER BY 1"
 member_id | count
-----------+-------
         1 |     3
         2 |     3
         3 |     3
         4 |     2
(4 rows)
$ dropdb library_scratch
```

The rows come back with their original `id`s (`COPY` writes the values it's given, even into an identity column), so anything that refers to them still matches. Check first that nobody has changed those rows' books since: `SELECT * FROM loans WHERE book_id IN (...) AND returned_on IS NULL` in the live database. And delete the CSV afterwards: it's member data.
:::

**3.** Look at the `pg_stat_statements` output in Step 6. Which line would you fix first, and how?

:::answer
Either of the top two is a good answer, for different reasons. The first (`to_char` ... `GROUP BY month`) is the single slowest query at 473 ms a call; S7's materialized view `daily_sales` takes it under a millisecond. The second is 23,856 one-row `UPDATE`s that together cost almost 0.8 s; the third line is S7's replacement for that loop, one set-based `UPDATE` per run. Fixing the loop also takes 23,855 round trips off the network. Whichever you choose, measure again after the fix.
:::

## Project solution

> [!PROJECT]
> Build **library-release**: the S5 and S6 projects in one repository, `ops/backup.sh`, `ops/restore.sh` and `ops/deploy.sh` for both engines, `test-restore.sh` and `test-deploy.sh` that prove them, a `check.sh` that runs everything for one engine or both, and a GitHub Actions workflow that runs `check.sh` on two Python versions and two PostgreSQL versions.

:::solution Project solution
The files are all shown above: `backup.sh` and `restore.sh` in Steps 2 and 3, `test-restore.sh` in Step 3, `deploy.sh` and `test-deploy.sh` in Step 4, `ci.yml` in Step 5, `slow-queries.sql` in Step 6, and `.gitignore` in Step 1. `libdesk/` and `library-pg/` are the S5 and S6 projects, unchanged.

`check.sh`:

```bash
#!/bin/sh
# check.sh [sqlite|pg|both] - everything CI runs: each project's own checks, a deploy test and a
# restore test, for one engine or both (default). PostgreSQL needs a server you can reach with
# psql as a superuser, and that lets you log in as each library role (see library-pg/check.sh).
set -eu
cd "$(dirname "$0")"
which=${1:-both}
for engine in sqlite pg; do
    [ "$which" = both ] || [ "$which" = "$engine" ] || continue
    if [ "$engine" = sqlite ]; then
        sh libdesk/check.sh
    else
        sh library-pg/check.sh
    fi
    sh test-deploy.sh "$engine" > "actual-deploy-$engine.txt"
    if diff -u "expected-deploy-$engine.txt" "actual-deploy-$engine.txt"; then
        echo "deploy ($engine): up to date, good migration applied, bad one rolled back"
        rm "actual-deploy-$engine.txt"
    else
        echo "deploy ($engine): output differs (see above)" >&2
        exit 1
    fi
    sh test-restore.sh "$engine"
done
echo "all checks passed"
```

`expected-deploy-sqlite.txt`:

```text
== deploy with nothing new
1/3 backup
    backups/library-<time>.db
2/3 migrate
    database is up to date
3/3 smoke test
    integrity ok, 12 books, the desk program runs
deployed
== deploy a good migration
1/3 backup
    backups/library-<time>.db
2/3 migrate
    applied 0007_member_phone.sql
    1 migration(s) applied
3/3 smoke test
    integrity ok, 12 books, the desk program runs
deployed
== deploy a bad migration
1/3 backup
    backups/library-<time>.db
2/3 migrate
    migrate: 0008_unique_phone.sql failed and was rolled back: UNIQUE constraint failed: members.phone
deploy stopped: the failed migration was rolled back and the database is unchanged
    backup from before this deploy: backups/library-<time>.db
== after the failed deploy
schema version 7; members columns: id, name, email, joined, phone
members with an empty phone: 0 (the UPDATE rolled back with the index)
backups taken: 3
```

`expected-deploy-pg.txt` is shown in Step 4.

Run it locally:

```text
$ sh check.sh sqlite
migrations: all 6 apply, and a second run changes nothing
tests: Ran 13 tests in 0.070s, all passed
session: output matches
deploy (sqlite): up to date, good migration applied, bad one rolled back
sqlite: the restored database is identical (12 loans, including today's)
sqlite: it needs no migrations
sqlite: restore refuses to overwrite a database
all checks passed
```

and `sh check.sh` for both engines (output at the top of this page). The same checks pass in the CI layout: in a `postgres:15` and a `postgres:19` container talking to a server container named `db`, and on Python 3.12 and 3.14.
:::

> [!CHALLENGE]
> Add a scheduled backup. A second workflow with `on: schedule` (cron syntax, in UTC) can't reach a database on your own machine, so do it where the database lives: a `cron` job or a systemd timer that runs `ops/backup.sh`, copies the file off the machine, deletes backups older than 14 days, and once a week runs a restore test against the newest backup. Make it send you a message when any step fails, then break it on purpose (fill the backup folder's disk, or remove a role) and check that you hear about it.

## Quick reference

| Task | SQLite | PostgreSQL |
|---|---|---|
| consistent backup of a live db | `sqlite3 db ".backup 'copy.db'"` or `VACUUM INTO 'copy.db'` | `pg_dump -Fc -d db -f db.dump` |
| check a backup | `PRAGMA integrity_check` | `pg_restore --list db.dump` |
| restore | copy the file (or `.backup` from it) to a new name | `createdb new` + `pg_restore --single-transaction -d new db.dump` |
| restore one table's rows | open the backup file and `ATTACH` it | restore to scratch, `\copy` out and in |
| server-wide objects | (none) | `pg_dumpall --roles-only` |
| after a restore | `PRAGMA foreign_key_check` | `ANALYZE` |
| compare two databases | `.dump` both, `cmp` | `pg_dump` both (plain), drop `\restrict` lines, `cmp` |
| failed migration | rolls back (transaction) | rolls back (transaction) |
| wrong migration that worked | new migration (roll forward) | same |
| slow statements | time them in code | `log_min_duration_statement`, `pg_stat_statements` |
| CI database | the `sqlite3` file in the job | a `services:` container |

## Self-check

1. Why not back up a busy SQLite database with `cp`?

:::answer
`cp` reads the file while other connections may be writing it, so the copy can contain half of a change: some pages from before, some from after. It may even open without errors and still be wrong. `.backup` (or `VACUUM INTO`) copies one consistent snapshot through SQLite itself.
:::

2. You restore last night's `pg_dump` onto a brand-new server and get `role "library_app" does not exist`. Why, and what should the backup routine have included?

:::answer
Roles belong to the server, not to a database, so `pg_dump` records grants and owners but doesn't create the roles. Recreate them first: keep `roles.sql` in the repository, and/or back up `pg_dumpall --roles-only` alongside the dumps.
:::

3. A migration adds a table, inserts rows, and then fails on its third statement. What state is the database in afterwards?

:::answer
Exactly the state it was in before. The runner applies each migration in one transaction, and both SQLite and PostgreSQL roll back schema changes as well as data, so the table and its rows are gone and the migration isn't recorded. Fix the file and deploy again.
:::

4. Why does the CI workflow test on PostgreSQL 15 *and* 19?

:::answer
They're the oldest and newest versions the project says it supports. Testing only the newest would let a feature that doesn't exist in 15 slip through; testing only the oldest would miss changes in behaviour in newer versions. Test the versions you actually run, and the range you promise.
:::

5. In `pg_stat_statements`, a statement has a mean time of 0.03 ms. Can it still be the thing to fix?

:::answer
Yes, if it runs very often. 0.03 ms × 1,000,000 calls is 30 seconds of server time, plus a network round trip for every call. That's usually a loop in the application doing one row at a time, and the fix is one set-based statement. Sort by total time, not mean time.
:::
