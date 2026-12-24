---
title: "F4.5: Back to one moment before"
group: "Level 4: Expert (kilnvault)"
summary: Undo a DELETE that all three servers have carried out faithfully - find it in the log, bring up the vault as it was one transaction earlier, and give back only what's missing.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, python, blue-team]
---
## What you'll build

Somebody wants to delete one case and forgets half of the `WHERE`. A few seconds later, everything is back, although people have gone on working all the time:

```text
$ python -m lab.oops
  2.4 s  backup 20261224-161747 is on the shelf
  4.5 s  DELETE 991. On the copy b they were gone 16 ms later
  6.5 s  people have gone on working. 994 promises are broken
  7.4 s  the log says: transaction 3544 deleted 991 entries
  8.4 s  the fourth server shows the vault as it was just before that
  8.6 s  given back: {'entries': 991}
  8.6 s  0 promises are broken
```

## What you'll learn

- Why three copies aren't a backup
- A backup plus the log: any moment you like
- Finding the culprit in the log
- Giving back what's missing without touching what's new

## Step 1: copies are too faithful

Look at the second line. A few milliseconds after the `DELETE`, the rows were gone on b as well. Replication protects you from broken machines. It carries out every mistake, every wrong update, and everything an attacker does, on all servers and at once.

So you need something that **isn't** changed when the database is. Two things together do that:

- a **backup**, a copy of all files at some moment
- the **log** from then on, piece by piece

If you have both, you can get to *every* moment since the backup: start with the files, and let PostgreSQL redo the log up to the moment you want. This is called point-in-time recovery.

The log has been on its way to the shelf since F4.4. Now there's one more line for it:

```text
# If all three burn, we have what's on the shelf. So a piece of the log goes there every minute, full or not.
archive_timeout = 60s
```

A piece is sent off when 16 MB are full. On a quiet night that could take hours, and all that time the last changes would only be on the three servers.

```python
def backup() -> str:
    """A whole copy on the shelf, checked against its own list of files. Returns its name."""
    name = f"{datetime.now(timezone.utc):%Y%m%d-%H%M%S}"
    folder = f"/shelf/backups/{name}"
    box = primary().box
    docker(
        "exec", "-u", "postgres", box, "pg_basebackup", "-h", "localhost", "-U", "postgres", "-D", folder, "-c", "fast"
    )
    verify(box, name)
    return name
```

`pg_basebackup` works while people are writing. `pg_verifybackup` then reads everything once more and compares it with a list of checksums. A backup that nobody has read is a hope.

## Step 2: who did it, and when?

"About half past two" isn't good enough. If you go back too far, you lose what came after. If you don't go back far enough, it's deleted again. But the log has every single change in it:

```python
def deletions() -> list[tuple[str, int]]:
    """Which transactions have deleted entries, and how many? That's in the log, whoever did it. Nobody ever should."""
    to_the_shelf()
    server = primary()
    place = server.ask("""SELECT format('%s/%s/%s', d.dattablespace, d.oid, pg_relation_filenode('entries'))
                          FROM pg_database d WHERE datname = current_database()""")[0][0]
    pieces = docker("exec", server.box, "sh", "-c", "ls /shelf | grep -xE '[0-9A-F]{24}' | sort").split()
    count: dict[str, int] = {}
    for piece in pieces:
        done = subprocess.run(
            f"docker exec -u postgres {server.box} pg_waldump -R {place} -r Heap /shelf/{piece}".split(),
            capture_output=True,
            text=True,
            check=False,
        )  # it ends with an error where the log goes on in the next piece
        for transaction in re.findall(r"tx:\s+(\d+),.*desc: DELETE", done.stdout):
            count[transaction] = count.get(transaction, 0) + 1
    return list(count.items())
```

`pg_waldump` makes the log readable. We look only at our table (`-R`), and only for `DELETE`. In kilnvault that's easy, because entries are *never* deleted. So whatever turns up here is the culprit.

> [!TIP]
> This is forensics too. The log also has what somebody did who has logged in as an administrator and switched off every other record. That's why the shelf belongs on a machine that the database administrators can't get into.

## Step 3: a fourth server

```bash
#!/usr/bin/env bash
# The fourth server: a backup from the shelf, and the log up to a moment that's named in TARGET. There it stands still.
set -euo pipefail  # without this, a copy that failed would give us a new and empty database, and it would look fine
mkdir -p "$(dirname "$PGDATA")"
cp -a "/shelf/backups/$BACKUP" "$PGDATA"
rm -f "$PGDATA/standby.signal"
touch "$PGDATA/recovery.signal"
exec docker-entrypoint.sh postgres -c "$TARGET" -c recovery_target_inclusive=off -c recovery_target_action=pause \
    -c cluster_name=old -c primary_conninfo= -c synchronous_standby_names= -c archive_mode=off
```

The target is a transaction: `recovery_target_xid=...`, and `inclusive=off` means that it stops one step **before** it. Then it stands still. You can look around, and if you've gone too far or not far enough, you just begin again. The real servers don't notice any of this.

## Break it: the restore that looks fine

In my first version, the line with `set -e` was missing, and the folder for the data didn't exist yet. So `cp` failed. And then? The start script found an empty folder and did what it does with empty folders: it made a **new, empty database**. The server started without a single error. "Restore successful", if you only look at whether it's running.

I noticed it only because the program waits for the state `paused`, and that never came.

> **A backup is only as good as the last time somebody got their data back out of it.**

So there's a command for it, and it belongs in the calendar, every week:

```text
$ python -m kilnvault backup
20261224-161801
$ python -m kilnvault drill
20261224-161801: 1,416 entries, the last one from 16:18:01, all seals fit. It took 1 s
```

`drill` brings the newest backup to life, reads the whole log, and works out **every seal** again. That's where the chain from F4.2 pays off. An ordinary table can't tell you whether it's complete. Ours can.

## Step 4: give back only what's missing

Now there are two vaults: the old one with the deleted entries, and the real one with everything that has happened since. The easy way would be to replace the real one, and lose two hours of work of everybody. Better:

```python
def give_back(url: str) -> dict[str, int]:
    """Copy what's missing from the old server into the vault. What's there is never touched."""
    count = {}
    with psycopg.connect(OLD_URL) as old, psycopg.connect(url) as now:
        now.execute("SET session_replication_role = replica")  # these entries have their numbers and seals already
        for table in "customers", "people", "cases", "keepers", "entries":
            columns = ", ".join(column.name for column in old.execute(f"SELECT * FROM {table} LIMIT 0").description)
            now.execute(f"CREATE TEMP TABLE back_{table} (LIKE {table}) ON COMMIT DROP")
            with old.cursor().copy(f"COPY {table} ({columns}) TO STDOUT (FORMAT binary)") as source:
                with now.cursor().copy(f"COPY back_{table} ({columns}) FROM STDIN (FORMAT binary)") as target:
                    for data in source:
                        target.write(data)
            added = now.execute(f"INSERT INTO {table} SELECT * FROM back_{table} ON CONFLICT DO NOTHING").rowcount
            if added:
                count[table] = added
    return count
```

`ON CONFLICT DO NOTHING` means that what's there is never touched. The hole is filled exactly, because each entry has its number and its seal already. That's why the triggers are switched off for this one transaction.

And how do we know that it was right? We don't believe it. The last line of the lab is the checker from F4.2, with the diaries of all people: **0 promises are broken**.

This works so smoothly because entries are only ever added. If rows were changed as well, you'd have to decide for each one which version is right. **Append-only isn't just for evidence. It makes repairs simple.**

```text
$ python -m unittest tests.test_backup 2>&1 | tail -3
Ran 4 tests in 34.332s

OK
```

## Practice

**1.** The shelf is a folder on the same computer. Which accidents does that not survive, and what would you do?

:::answer
Fire, theft, and ransomware that deletes backups first. The old rule is 3-2-1: three copies, on two kinds of storage, one of them somewhere else. Today one more thing belongs to it: one copy that **nobody can delete** for a fixed time, not even the administrator. Cloud storage has that as "object lock". Tools such as pgBackRest or WAL-G do the transport for you.
:::

**2.** How much can you lose, and how long does it take to come back? Those two numbers have names, RPO and RTO. Which ones does kilnvault have if all three servers burn?

:::answer
You can lose up to a minute (`archive_timeout`), plus the time that the last piece needs to get to the shelf. Coming back takes as long as copying the backup and redoing the log since then. Here that's a second, and with 2 TB it's hours. So measure it with your real amount of data, and take backups so often that there's never too much log.
:::

**3.** How would you find a wrong `UPDATE` in `cases`, a table in which updates are normal?

:::hint
What would be unusual about it?
:::

:::answer
The number. Ordinary transactions change one case, and a forgotten `WHERE` changes all of them. So count per transaction, just as in `deletions`, and show the largest ones. In the output of `pg_waldump` they're called `UPDATE` and `HOT_UPDATE`.
:::

## The files

:::solution servers/kiln.conf
```text
# A commit is confirmed when it's safely on the disk of at least one other server: two out of three.
synchronous_standby_names = 'ANY 1 (a, b, c)'
synchronous_commit = on

# Notice quickly when the other side is gone
wal_sender_timeout = 3s
wal_receiver_timeout = 3s
wal_retrieve_retry_interval = 500ms

# Keep this much, so that a server that was away for a while can catch up
wal_keep_size = 512MB

# A shelf that all three can reach. Every finished piece of the log goes there, and the list of timelines too.
archive_mode = on
archive_command = 'test -f /shelf/%f || (cp %p /shelf/%f.$ME && mv /shelf/%f.$ME /shelf/%f)'
restore_command = 'cp /shelf/%f %p'

# If all three burn, we have what's on the shelf. So a piece of the log goes there every minute, full or not.
archive_timeout = 60s
```
:::

:::solution servers/old.sh
```bash
#!/usr/bin/env bash
# The fourth server: a backup from the shelf, and the log up to a moment that's named in TARGET. There it stands still.
set -euo pipefail  # without this, a copy that failed would give us a new and empty database, and it would look fine
mkdir -p "$(dirname "$PGDATA")"
cp -a "/shelf/backups/$BACKUP" "$PGDATA"
rm -f "$PGDATA/standby.signal"
touch "$PGDATA/recovery.signal"
exec docker-entrypoint.sh postgres -c "$TARGET" -c recovery_target_inclusive=off -c recovery_target_action=pause \
    -c cluster_name=old -c primary_conninfo= -c synchronous_standby_names= -c archive_mode=off
```
:::

:::solution kilnvault/__main__.py
```python
"""python -m kilnvault build | demo | show CUSTOMER [CASE] | check [HISTORY.jsonl]
python -m kilnvault servers | warden | backup | drill"""

import sys

from . import backup, cases, check, servers
from .db import Vault, build
from .demo import demo
from .warden import Warden


def main(command: str = "", *args: str) -> None:
    match command, args:
        case "build", []:
            print("\n".join(build()) or "nothing to do")
        case "demo", []:
            demo()
        case "show", [customer, *case]:
            vault = Vault(size=1)
            with vault.customer(int(customer)) as conn:
                if case:
                    for number, at, person, what in cases.entries(conn, int(case[0])):
                        print(f"{number:>3}  {at:%H:%M:%S}  {person:8} {what}")
                else:
                    for number, title, is_open, entries in cases.overview(conn):
                        print(f"case {number}  {'open  ' if is_open else 'closed'}  {entries} entries  {title}")
            vault.close()
        case "check", [] | [_]:
            sys.exit(check.main(*args))
        case "servers", []:
            print(servers.status())
        case "backup", []:
            print(backup.backup())
        case "drill", []:
            print(backup.drill())
        case "warden", []:
            Warden().watch()
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution kilnvault/backup.py
```python
"""Backups, and the way back: a fourth server that shows the vault as it was at some moment."""

import json
import re
import subprocess
import time
from contextlib import suppress
from datetime import datetime, timezone

import psycopg

from .check import chains
from .servers import docker, primary, wait_for

OLD = "kiln-old-1"
OLD_URL = "postgresql://postgres:dev@127.0.0.1:5549/postgres?connect_timeout=2"


def backup() -> str:
    """A whole copy on the shelf, checked against its own list of files. Returns its name."""
    name = f"{datetime.now(timezone.utc):%Y%m%d-%H%M%S}"
    folder = f"/shelf/backups/{name}"
    box = primary().box
    docker(
        "exec", "-u", "postgres", box, "pg_basebackup", "-h", "localhost", "-U", "postgres", "-D", folder, "-c", "fast"
    )
    verify(box, name)
    return name


def verify(box: str, name: str) -> None:
    docker("exec", "-u", "postgres", box, "pg_verifybackup", "-q", f"/shelf/backups/{name}")


def backups() -> list[str]:
    return docker("exec", primary().box, "sh", "-c", "ls /shelf/backups 2>/dev/null || true").split()


def to_the_shelf() -> None:
    """Everything that has happened up to now, also the last piece that isn't full yet."""
    server = primary()
    server.ask(
        "SELECT pg_logical_emit_message(true, 'kiln', 'end of this piece')"
    )  # an empty piece would never be finished
    piece = server.ask("SELECT pg_walfile_name(pg_switch_wal())")[0][0]
    wait_for(lambda: server.ask("SELECT count(*) FROM pg_ls_dir('/shelf') name WHERE name = %s", piece)[0][0])


def deletions() -> list[tuple[str, int]]:
    """Which transactions have deleted entries, and how many? That's in the log, whoever did it. Nobody ever should."""
    to_the_shelf()
    server = primary()
    place = server.ask("""SELECT format('%s/%s/%s', d.dattablespace, d.oid, pg_relation_filenode('entries'))
                          FROM pg_database d WHERE datname = current_database()""")[0][0]
    pieces = docker("exec", server.box, "sh", "-c", "ls /shelf | grep -xE '[0-9A-F]{24}' | sort").split()
    count: dict[str, int] = {}
    for piece in pieces:
        done = subprocess.run(
            f"docker exec -u postgres {server.box} pg_waldump -R {place} -r Heap /shelf/{piece}".split(),
            capture_output=True,
            text=True,
            check=False,
        )  # it ends with an error where the log goes on in the next piece
        for transaction in re.findall(r"tx:\s+(\d+),.*desc: DELETE", done.stdout):
            count[transaction] = count.get(transaction, 0) + 1
    return list(count.items())


def restore(name: str, target: str) -> None:
    """Start the fourth server from a backup, and let it read the log up to the target. Then it stands still."""
    to_the_shelf()
    forget()
    mounts = {
        mount["Destination"]: mount["Source"] for mount in json.loads(docker("inspect", primary().box))[0]["Mounts"]
    }
    docker(
        *("run", "-d", "--name", OLD, "-p", "127.0.0.1:5549:5432"),
        *("-v", f"{mounts['/shelf']}:/shelf:ro", "-v", f"{mounts['/servers']}:/servers:ro"),
        *("-e", "POSTGRES_PASSWORD=dev", "-e", f"BACKUP={name}", "-e", f"TARGET={target}"),
        *("postgres:19", "bash", "/servers/old.sh"),
    )
    end = time.monotonic() + 120
    while True:
        with suppress(psycopg.Error), psycopg.connect(OLD_URL) as conn:
            if conn.execute("SELECT pg_get_wal_replay_pause_state()").fetchone()[0] == "paused":
                return
        state = json.loads(docker("inspect", OLD))[0]["State"]
        if not state["Running"] or time.monotonic() > end:
            raise RuntimeError("the old server doesn't start:\n" + docker("logs", "--tail", "5", OLD))
        time.sleep(0.2)


def drill() -> str:
    """Can we really come back? The newest backup, the whole log, and every seal checked. Do this every week."""
    start, name = time.monotonic(), backups()[-1]
    restore(name, "recovery_target_time=" + primary().ask("SELECT now()::text")[0][0])
    with psycopg.connect(OLD_URL) as conn:
        bad = chains(conn)
        entries, last = conn.execute("SELECT count(*), max(at) FROM entries").fetchone()
    forget()
    if bad:
        raise RuntimeError(f"{name}: " + bad[0])
    return f"{name}: {entries:,} entries, the last one from {last:%H:%M:%S}, all seals fit. It took {time.monotonic() - start:.0f} s"


def forget() -> None:
    with suppress(RuntimeError):
        docker("rm", "-f", "-v", OLD)


def give_back(url: str) -> dict[str, int]:
    """Copy what's missing from the old server into the vault. What's there is never touched."""
    count = {}
    with psycopg.connect(OLD_URL) as old, psycopg.connect(url) as now:
        now.execute("SET session_replication_role = replica")  # these entries have their numbers and seals already
        for table in "customers", "people", "cases", "keepers", "entries":
            columns = ", ".join(column.name for column in old.execute(f"SELECT * FROM {table} LIMIT 0").description)
            now.execute(f"CREATE TEMP TABLE back_{table} (LIKE {table}) ON COMMIT DROP")
            with old.cursor().copy(f"COPY {table} ({columns}) TO STDOUT (FORMAT binary)") as source:
                with now.cursor().copy(f"COPY back_{table} ({columns}) FROM STDIN (FORMAT binary)") as target:
                    for data in source:
                        target.write(data)
            added = now.execute(f"INSERT INTO {table} SELECT * FROM back_{table} ON CONFLICT DO NOTHING").rowcount
            if added:
                count[table] = added
    return count
```
:::

:::solution tests/test_backup.py
```python
import unittest

import psycopg

from kilnvault import backup, servers
from kilnvault.check import chains, promises
from kilnvault.db import ADMIN
from kilnvault.servers import docker
from kilnvault.work import work
from lab.start import fresh


class Backups(unittest.TestCase):
    def setUp(self) -> None:
        servers.new()
        self.vault = fresh()
        self.addCleanup(backup.forget)
        self.addCleanup(self.vault.close)
        self.history = work(self.vault, 1).lines
        self.name = backup.backup()

    def work(self) -> None:
        self.history += work(self.vault, 1).lines

    def broken(self) -> list[str]:
        with psycopg.connect(ADMIN) as conn:
            return chains(conn) + promises(conn, self.history)

    def test_a_deletion_is_found_and_undone_while_people_work_on(self):
        self.work()
        with psycopg.connect(ADMIN) as conn:
            count = conn.execute("DELETE FROM entries WHERE customer = 2").rowcount
        self.work()
        self.assertTrue(self.broken())
        ((transaction, rows),) = backup.deletions()
        self.assertEqual(rows, count)
        backup.restore(self.name, f"recovery_target_xid={transaction}")
        self.assertEqual(backup.give_back(ADMIN), {"entries": count})
        self.assertEqual(self.broken(), [])

    def test_a_whole_customer_comes_back(self):
        self.work()
        with psycopg.connect(ADMIN) as conn:
            for table in "entries", "keepers", "cases", "people", "customers":
                conn.execute(f"DELETE FROM {table} WHERE customer = 3")
        ((transaction, _),) = backup.deletions()
        backup.restore(self.name, f"recovery_target_xid={transaction}")
        self.assertEqual(set(backup.give_back(ADMIN)), {"customers", "people", "cases", "keepers", "entries"})
        self.assertEqual(self.broken(), [])

    def test_a_damaged_backup_is_noticed(self):
        box = servers.primary().box
        file = docker("exec", box, "sh", "-c", f"ls -S /shelf/backups/{self.name}/base/5/* | head -1").strip()
        docker("exec", box, "sh", "-c", f"printf X | dd of={file} bs=1 seek=5000 conv=notrunc")
        with self.assertRaisesRegex(RuntimeError, "checksum mismatch"):
            backup.verify(box, self.name)

    def test_the_backup_still_helps_after_a_change_of_the_primary(self):
        servers.SERVERS["a"].kill()
        servers.promote("b")
        servers.wait_for(lambda: servers.copies() == 1)
        self.work()
        with psycopg.connect(ADMIN) as conn:
            conn.execute("DELETE FROM entries")
        ((transaction, _),) = backup.deletions()
        backup.restore(self.name, f"recovery_target_xid={transaction}")
        backup.give_back(ADMIN)
        self.assertEqual(self.broken(), [])
```
:::

:::solution lab/oops.py
```python
"""Somebody forgets half of a WHERE. python -m lab.oops"""

import time

import psycopg

from kilnvault import backup, servers
from kilnvault.check import chains, promises
from kilnvault.db import ADMIN
from kilnvault.work import work

from .start import fresh


def say(text: str) -> None:
    print(f"{time.monotonic() - start:5.1f} s  {text}")


servers.new()
vault = fresh()
start = time.monotonic()
history = work(vault, 2).lines
name = backup.backup()
say(f"backup {name} is on the shelf")
history += work(vault, 2).lines
with psycopg.connect(ADMIN, autocommit=True) as conn:
    count = conn.execute("DELETE FROM entries WHERE case_no = 1").rowcount
    gone = time.monotonic()
    b = servers.SERVERS["b"]
    while b.ask("SELECT count(*) FROM entries WHERE case_no = 1")[0][0]:
        pass
    say(f"DELETE {count}. On the copy b they were gone {(time.monotonic() - gone) * 1000:.0f} ms later")
history += work(vault, 2).lines
with psycopg.connect(ADMIN) as conn:
    bad = chains(conn) + promises(conn, history)
say(f"people have gone on working. {len(bad):,} promises are broken")
((transaction, rows),) = backup.deletions()
say(f"the log says: transaction {transaction} deleted {rows} entries")
backup.restore(name, f"recovery_target_xid={transaction}")
say("the fourth server shows the vault as it was just before that")
say(f"given back: {backup.give_back(ADMIN)}")
with psycopg.connect(ADMIN) as conn:
    bad = chains(conn) + promises(conn, history)
say(f"{len(bad)} promises are broken")
backup.forget()
vault.close()
```
:::

## Self-check

> [!CHECK]
> - Why don't three copies replace a backup?
> - What do you need besides a backup to get to any moment you like?
> - Why is "the server has started" no proof that the data is back?
> - What makes it possible to give back entries while people go on working?

## Checkpoint

The entries are safe from machines and from people. But evidence is more than text. There are memory images and log files, and they belong in the country of the customer. In F4.6 MongoDB joins in.
