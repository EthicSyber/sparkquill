---
title: "F4.3: Three servers, and what 'done' means"
group: "Level 4: Expert (kilnvault)"
summary: Add two copies that follow the primary, lose hundreds of confirmed entries, ask for a second signature, and catch PostgreSQL saying "done" when it isn't.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, python, blue-team]
---
## What you'll build

```text
$ python -m kilnvault servers
a  primary  -> b (quorum, 0 bytes behind)  -> c (quorum, 0 bytes behind)
b  copy
c  copy
```

**a** is the primary, and it's the only one that takes changes. **b** and **c** get its log and do everything again, all the time. If a dies, one of them can go on.

That's what most tutorials say, and there they stop. Here's what they leave out:

```text
$ python -m lab.lost
alone      2,253 entries confirmed,   916 of them lost. The longest wait was 1.0 s
quorum     1,238 entries confirmed,     0 of them lost. The longest wait was 3.1 s
```

## What you'll learn

- Setting up copies that follow a primary
- Asynchronous, synchronous, and a quorum
- When PostgreSQL says "done" and it's not true
- Reading from a copy without getting old answers

## Step 1: three servers and two networks

This lesson needs **PostgreSQL 19**, because of a new command in step 5. Take the old server away first with `docker compose down -v`, and then copy the new files.

```yaml
services:
  a:
    <<: *server
    environment: { ME: a, POSTGRES_PASSWORD: dev, PGPASSWORD: dev }
    ports: ["127.0.0.1:5541:5432"]
    networks: { front: {}, back: { aliases: [a-back] } }
  b:
    <<: *server
    environment: { ME: b, POSTGRES_PASSWORD: dev, PGPASSWORD: dev }
    ports: ["127.0.0.1:5542:5432"]
    networks: { front: {}, back: { aliases: [b-back] } }
```

There are two networks. Programs come in at the front, and the servers talk to each other at the back. So `cut()` in `servers.py` can separate a server from the others while the programs still reach it. That's the nastiest accident of all: **it's alive, it answers, and it's alone.**

The others begin as a copy. `pg_basebackup` fetches everything, and `-R` writes down whom to follow from then on:

```bash
if [ ! -s "$PGDATA/PG_VERSION" ] && [ "$ME" != a ]; then
    install -d -o postgres -g postgres -m 700 "$PGDATA"
    # -R writes down where the copy comes from, so that it goes on following from there
    until gosu postgres pg_basebackup -h a-back -U postgres -D "$PGDATA" -R -c fast; do
        sleep 0.5
    done
fi
```

## Step 2: lose hundreds of entries

By default, replication is **asynchronous**. The primary writes to its own disk, says "done", and sends the log along when there's time. Usually that's a few milliseconds later.

`lab/lost.py` cuts a off from the others. It works on for two seconds and confirms everything. Then it dies, and b takes over. What a confirmed in these two seconds was only on a.

How many are lost depends only on how long nobody notices. In a real company that can be an hour.

## Step 3: a second signature

```text
# A commit is confirmed when it's safely on the disk of at least one other server: two out of three.
synchronous_standby_names = 'ANY 1 (a, b, c)'
synchronous_commit = on
```

Now `COMMIT` waits until **any one** of the others has the log on its disk as well. So each confirmed entry is on two of three servers. Whichever one you lose, it's still on another one.

Why not both of them? Then *one* broken copy would stop everything. Two of three is the majority, and it's the number that keeps coming back in this level:

> **Any two groups of two out of three have at least one server in common.** So whoever asks two servers always meets one who knows about each confirmed entry.

And that's what the second line of `lab.lost` says: fewer entries, because for a while nobody got an answer, but none of them lost. **It gave up on answering, and kept its word.** When a network is cut, you have to choose one of the two. For evidence, the choice is easy.

What does it cost?

```text
$ python -m lab.price
synchronous_commit                                     usually   one in 100
off           nobody has to have it on disk           2.22 ms      4.45 ms
local         on this disk                            2.87 ms      8.90 ms
remote_write  and handed to one more server           3.19 ms      5.83 ms
on            and on the disk of one more server      3.91 ms      6.95 ms
remote_apply  and visible there                       4.01 ms      8.73 ms
```

All three servers are on one computer here, so the way between them costs next to nothing. In real life, add the travel time of a message: about 1 ms within a city, and 80 ms across an ocean, **for each commit**.

## Break it: a "done" that isn't true

The two copies are gone. `COMMIT` waits. Nobody likes to wait forever, so somebody sets a time limit, or presses Ctrl+C:

```text
$ python -m lab.untrue
   WARNING canceling wait for synchronous replication due to user request
after 3.0 s PostgreSQL says: INSERT 0 1
on the new primary: 0 notes
```

Read that again. The limit of one second (`statement_timeout`) did nothing, because it doesn't apply to a `COMMIT`. After three seconds the program cancelled. PostgreSQL then stopped *waiting* and answered `INSERT 0 1`: **done**. The only sign is a warning, and most programs never look at warnings. On the new primary there are 0 notes.

PostgreSQL has a reason. The entry was already on its own disk, and it couldn't take it back any more. But "done" means something else to us. Many libraries send exactly this cancel when their time limit is over.

So kilnvault does two things:

```python
def deadline(conn: psycopg.Connection, seconds: float) -> Iterator[None]:
    """Hang up when it takes too long. `statement_timeout` doesn't work during a COMMIT, and cancelling it gives an untrue "done"."""

    def hang_up() -> None:
        with suppress(psycopg.Error, OSError), socket.socket(fileno=os.dup(conn.fileno())) as wire:
            wire.shutdown(socket.SHUT_RDWR)

    timer = threading.Timer(seconds, hang_up)
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
        timer.join()
```

It **hangs up** in place of cancelling. Then there's no answer, and no answer is `Unknown`, and we know how to deal with that. And if a warning comes with a commit all the same, `customer()` raises `NotConfirmed`, and that's treated like a broken line.

## Step 4: ask a copy

Copies have time, so it makes sense to read from them. But they're a little behind:

```text
$ python -m lab.lag
any copy                             0 of 500 answers were old,   2.10 ms, longest    5.8 ms
a copy that has got far enough       0 of 500 answers were old,   2.62 ms, longest    6.8 ms
the primary                          0 of 500 answers were old,   2.24 ms, longest    9.5 ms

now b takes its time
any copy                           375 of 500 answers were old,   2.10 ms, longest    5.6 ms
a copy that has got far enough       0 of 500 answers were old, 204.83 ms, longest  209.0 ms
```

Here, everything looks fine at first. In another run it was one of 500, and that's easy to miss in a test. For the user it's this: "I've just added an entry, and it's gone." And when one copy falls behind, hundreds of the answers are old.

## Step 5: wait until it's there

Each change has a place in the log, the **LSN**. Whoever writes remembers the place, and whoever reads asks the copy to get that far first. PostgreSQL 19 has a command for that:

```python
def look(self, customer: int, work: Callable, *args, after: str):
    """Read from a copy, but only once it has got as far as `after`. If that takes too long, ask the primary."""
    try:
        with self.copies.connection() as conn:
            conn.autocommit = True
            there = conn.execute(f"WAIT FOR LSN '{after}' WITH (TIMEOUT '200ms', NO_THROW)").fetchone()[0]
            conn.autocommit = False
            if there == "success":
                with conn.transaction():
                    conn.execute("SELECT set_config('kiln.customer', %s, true)", [str(customer)])
                    return work(conn, *args)
    except (psycopg.OperationalError, PoolTimeout):
        pass
    return self.run(customer, work, *args)
```

If it takes too long, we ask the primary. In the table above, that's where the 200 ms come from, when b stood still.

> [!TIP]
> A user who has just saved something gets the place of their change along, for example in a cookie. Then they always see their own changes, and everybody else can be sent to any copy.

```text
$ python -m unittest 2>&1 | tail -3
Ran 25 tests in 39.752s

OK
```

These tests break real servers, so they take a while.

## Practice

**1.** You have two servers and not three. Is that safer than one?

:::answer
It depends on what you choose. If the primary waits for the other one, *either* of them can stop you. So you're out twice as often, but you lose nothing. If it doesn't wait, you go on, and may lose the last changes. And with two, you can't find out who's right when they can't see each other. The third one is there to make a majority. It can be small.
:::

**2.** `synchronous_commit` can be set for each transaction. Where in kilnvault would you switch it off?

:::solution
For everything that may get lost: who looked at which page, statistics, "last seen".

```python
conn.execute("SET LOCAL synchronous_commit = off")
```

`SET LOCAL` is important, for the same reason as in F4.1: the connection goes back to the pool.
:::

**3.** Copies protect you from a broken disk. Name three things that they don't protect you from.

:::answer
`DELETE FROM entries` (the copies do it too, a few milliseconds later), a mistake in the program that writes wrong data, and an attacker with the password. All of these are changes, and changes are what gets copied. F4.5 is about them.
:::

## The files

:::solution compose.yml
```yaml
# Two networks: programs come in at the front, and the servers talk to each other at the back. So we can cut only the back.
name: kiln
x-server: &server
  image: postgres:19
  entrypoint: ["bash", "/servers/start.sh"]
  volumes: ["./servers:/servers:ro"]
  stop_signal: SIGINT
services:
  a:
    <<: *server
    environment: { ME: a, POSTGRES_PASSWORD: dev, PGPASSWORD: dev }
    ports: ["127.0.0.1:5541:5432"]
    networks: { front: {}, back: { aliases: [a-back] } }
  b:
    <<: *server
    environment: { ME: b, POSTGRES_PASSWORD: dev, PGPASSWORD: dev }
    ports: ["127.0.0.1:5542:5432"]
    networks: { front: {}, back: { aliases: [b-back] } }
  c:
    <<: *server
    environment: { ME: c, POSTGRES_PASSWORD: dev, PGPASSWORD: dev }
    ports: ["127.0.0.1:5543:5432"]
    networks: { front: {}, back: { aliases: [c-back] } }
networks:
  front:
  back: { internal: true }
```
:::

:::solution servers/first.sh
```bash
#!/usr/bin/env bash
# Runs once, when the first database is made. The copies take these files over.
echo "host replication postgres all scram-sha-256" >> "$PGDATA/pg_hba.conf"
echo "include '/servers/kiln.conf'" >> "$PGDATA/postgresql.conf"
```
:::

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
```
:::

:::solution servers/start.sh
```bash
#!/usr/bin/env bash
# How a server starts. a makes the first database, and the others begin as a copy of it.
set -euo pipefail
if [ ! -s "$PGDATA/PG_VERSION" ] && [ "$ME" != a ]; then
    install -d -o postgres -g postgres -m 700 "$PGDATA"
    # -R writes down where the copy comes from, so that it goes on following from there
    until gosu postgres pg_basebackup -h a-back -U postgres -D "$PGDATA" -R -c fast; do
        sleep 0.5
    done
fi
mkdir -p /docker-entrypoint-initdb.d && cp /servers/first.sh /docker-entrypoint-initdb.d/
exec docker-entrypoint.sh postgres -c cluster_name="$ME"
```
:::

:::solution kilnvault/__main__.py
```python
"""python -m kilnvault build | demo | show CUSTOMER [CASE] | check [HISTORY.jsonl] | servers"""

import sys

from . import cases, check, servers
from .db import Vault, build
from .demo import demo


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
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution kilnvault/db.py
```python
"""Connections. Nobody gets one without saying for which customer."""

import logging
import os
import random
import socket
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

import psycopg
from psycopg import errors
from psycopg_pool import ConnectionPool, PoolTimeout

# All three, and the client library tries one after the other until it finds the right kind
HOSTS = os.environ.get("KILN_HOSTS", "127.0.0.1:5541,127.0.0.1:5542,127.0.0.1:5543")
QUICK = "connect_timeout=2&tcp_user_timeout=3000&keepalives_idle=1&keepalives_interval=1&keepalives_count=2"
ADMIN = f"postgresql://postgres:dev@{HOSTS}/postgres?target_session_attrs=read-write&{QUICK}"
APP = f"postgresql://kiln_app:dev@{HOSTS}/postgres?target_session_attrs=read-write&{QUICK}"
COPIES = f"postgresql://kiln_app:dev@{HOSTS}/postgres?target_session_attrs=standby&load_balance_hosts=random&{QUICK}"

logging.getLogger("psycopg.pool").setLevel(logging.CRITICAL)  # lost connections are our daily bread here


class Unknown(Exception):
    """No answer in time. It may have happened, and it may not."""


class NotConfirmed(psycopg.OperationalError):
    """The primary has it, and no other server says so. That's as good as no answer."""


@contextmanager
def deadline(conn: psycopg.Connection, seconds: float) -> Iterator[None]:
    """Hang up when it takes too long. `statement_timeout` doesn't work during a COMMIT, and cancelling it gives an untrue "done"."""

    def hang_up() -> None:
        with suppress(psycopg.Error, OSError), socket.socket(fileno=os.dup(conn.fileno())) as wire:
            wire.shutdown(socket.SHUT_RDWR)

    timer = threading.Timer(seconds, hang_up)
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
        timer.join()


class Vault:
    def __init__(self, url: str = APP, size: int = 8) -> None:
        self.pool = ConnectionPool(url, min_size=1, max_size=size, open=True, timeout=3)
        self.copies = ConnectionPool(COPIES, min_size=min(4, size), max_size=size, open=True, timeout=1)

    def run(self, customer: int, work: Callable, *args, strict: bool = False, patience: float = 10):
        """Do it, again and again if necessary. That's only allowed because all the work bears being done twice."""
        end, wait = time.monotonic() + patience, 0.01
        while True:
            try:
                with self.customer(customer, "SERIALIZABLE" if strict else "READ COMMITTED") as conn:
                    return work(conn, *args)
            except (errors.SerializationFailure, errors.DeadlockDetected) as err:
                trouble = err  # PostgreSQL has undone everything and asks us to do it again
            except (psycopg.OperationalError, PoolTimeout) as err:
                trouble = err  # the connection is gone, and so is the answer
            if time.monotonic() > end:
                raise Unknown(str(trouble).strip()) from trouble
            time.sleep(wait * random.random())
            wait = min(wait * 2, 0.5)

    @contextmanager
    def customer(
        self, customer: int, level: str = "READ COMMITTED", pool: ConnectionPool | None = None
    ) -> Iterator[psycopg.Connection]:
        """One transaction for one customer. `true` means that the setting ends with the transaction."""
        warnings: list[str] = []

        def note(notice: psycopg.errors.Diagnostic) -> None:
            if notice.severity_nonlocalized == "WARNING":
                warnings.append(notice.message_primary)

        with (pool or self.pool).connection() as conn:
            conn.add_notice_handler(note)
            try:
                with deadline(conn, 3), conn.transaction():
                    conn.execute(f"SET TRANSACTION ISOLATION LEVEL {level}")
                    conn.execute("SELECT set_config('kiln.customer', %s, true)", [str(customer)])
                    yield conn
            finally:
                conn.remove_notice_handler(note)
        if warnings:  # such as "canceling wait for synchronous replication": it's on one disk only
            raise NotConfirmed(warnings[0])

    def place(self) -> str:
        """How far the primary has written. Whoever remembers this after a change can find the change on every copy."""
        with self.pool.connection() as conn:
            return conn.execute("SELECT pg_current_wal_insert_lsn()").fetchone()[0]

    def look(self, customer: int, work: Callable, *args, after: str):
        """Read from a copy, but only once it has got as far as `after`. If that takes too long, ask the primary."""
        try:
            with self.copies.connection() as conn:
                conn.autocommit = True
                there = conn.execute(f"WAIT FOR LSN '{after}' WITH (TIMEOUT '200ms', NO_THROW)").fetchone()[0]
                conn.autocommit = False
                if there == "success":
                    with conn.transaction():
                        conn.execute("SELECT set_config('kiln.customer', %s, true)", [str(customer)])
                        return work(conn, *args)
        except (psycopg.OperationalError, PoolTimeout):
            pass
        return self.run(customer, work, *args)

    def close(self) -> None:
        self.pool.close()
        self.copies.close()


def build(url: str = ADMIN) -> list[str]:
    """Run the files in changes/ that haven't been run yet, all of them in one transaction."""
    done = []
    with psycopg.connect(url) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(4711)")
        conn.execute("CREATE TABLE IF NOT EXISTS changes (name text PRIMARY KEY, at timestamptz DEFAULT now())")
        have = {name for (name,) in conn.execute("SELECT name FROM changes")}
        for file in sorted(Path("changes").glob("*.sql")):
            if file.stem not in have:
                conn.execute(file.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO changes (name) VALUES (%s)", [file.stem])
                done.append(file.stem)
    return done


def wipe(url: str = ADMIN) -> None:
    with psycopg.connect(url) as conn:
        conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public; GRANT USAGE ON SCHEMA public TO public")
```
:::

:::solution kilnvault/servers.py
```python
"""The three servers, and what can happen to them."""

import os
import subprocess
import time

import psycopg

PORTS = {"a": 5541, "b": 5542, "c": 5543}


def docker(*args: str) -> str:
    done = subprocess.run(["docker", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    if done.returncode:
        raise RuntimeError(done.stdout.strip())
    return done.stdout


class Server:
    def __init__(self, name: str) -> None:
        self.name, self.box = name, f"kiln-{name}-1"

    def ask(self, text: str, *args, patience: float = 1) -> list[tuple]:
        """One question on a connection of its own. Raises psycopg.OperationalError if there's nobody there."""
        url = f"postgresql://postgres:dev@127.0.0.1:{PORTS[self.name]}/postgres?connect_timeout=2"
        with psycopg.connect(url, autocommit=True, options=f"-c statement_timeout={patience * 1000:.0f}") as conn:
            answer = conn.execute(text, args or None)
            return answer.fetchall() if answer.description else []

    def role(self) -> str:
        try:
            return "copy" if self.ask("SELECT pg_is_in_recovery()")[0][0] else "primary"
        except psycopg.Error:
            return "gone"

    # Accidents, and how they end
    def kill(self) -> None:
        docker("kill", self.box)

    def start(self) -> None:
        docker("start", self.box)

    def cut(self) -> None:
        """The other servers can't be reached any more. The programs still can reach this one."""
        docker("network", "disconnect", "kiln_back", self.box)

    def join(self) -> None:
        docker("network", "connect", "--alias", f"{self.name}-back", "kiln_back", self.box)


SERVERS = {name: Server(name) for name in PORTS}


def primary() -> Server:
    return next(server for server in SERVERS.values() if server.role() == "primary")


def wait_for(what, seconds: float = 60) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if what():
                return
        except (psycopg.Error, StopIteration):
            pass
        time.sleep(0.1)
    raise TimeoutError(what)


def copies() -> int:
    return primary().ask("SELECT count(*) FROM pg_stat_replication WHERE state = 'streaming'")[0][0]


def healthy() -> bool:
    try:
        return copies() == 2
    except (psycopg.Error, StopIteration):
        return False


def new() -> None:
    """Throw all three away and begin again. a is the primary."""
    quiet = {"check": True, "capture_output": True, "env": os.environ | {"COMPOSE_PROGRESS": "quiet"}}
    subprocess.run(["docker", "compose", "down", "-v", "-t", "0"], **quiet)
    subprocess.run(["docker", "compose", "up", "-d"], **quiet)
    wait_for(lambda: copies() == 2 and [server.role() for server in SERVERS.values()].count("copy") == 2)


def status() -> str:
    lines = []
    for name, server in SERVERS.items():
        role = server.role()
        line = f"{name}  {role}"
        if role == "primary":
            rows = server.ask("""SELECT application_name, sync_state, pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)
                                 FROM pg_stat_replication ORDER BY 1""")
            line += "".join(f"  -> {who} ({how}, {behind or 0} bytes behind)" for who, how, behind in rows)
        lines.append(line)
    return "\n".join(lines)


def promote(name: str) -> None:
    """This one is the primary now, and the others follow it. Only for when the old one is really gone."""
    new = SERVERS[name]
    new.ask("SELECT pg_promote()", patience=60)
    for other in SERVERS.values():
        if other is not new and other.role() == "copy":
            other.ask(f"ALTER SYSTEM SET primary_conninfo = 'host={name}-back user=postgres'")
            other.ask("SELECT pg_reload_conf()")


def everywhere(name: str, value: str) -> None:
    """Change a setting on all three."""
    for server in SERVERS.values():
        server.ask(f"ALTER SYSTEM SET {name} = '{value}'")
        server.ask("SELECT pg_reload_conf()")
```
:::

:::solution tests/base.py
```python
"""A clean vault for each test, with two customers that have the same names in them."""

import unittest

import psycopg

from kilnvault import servers
from kilnvault.db import ADMIN, Vault, build, wipe


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        """Whatever the experiments have left behind: these tests begin with a primary and two copies."""
        if not servers.healthy():
            servers.new()

    def setUp(self) -> None:
        wipe()
        build()
        self.admin = psycopg.connect(ADMIN, autocommit=True)
        self.addCleanup(self.admin.close)
        self.vault = Vault()
        self.addCleanup(self.vault.close)
        for customer in 1, 2:
            self.admin.execute("INSERT INTO customers VALUES (%s, %s)", [customer, f"customer {customer}"])
            self.admin.execute("INSERT INTO people VALUES (%s, 'ines'), (%s, 'wren')", [customer, customer])
```
:::

:::solution tests/test_servers.py
```python
import threading
import time
import unittest
import uuid

import psycopg

from kilnvault import cases, servers
from kilnvault.check import chains, promises
from kilnvault.db import ADMIN, NotConfirmed, Unknown
from kilnvault.work import last, work
from lab.start import fresh


class Servers(unittest.TestCase):
    """These break real servers, so each one begins with three new ones."""

    def setUp(self) -> None:
        servers.new()
        self.vault = fresh(2, 1)
        self.addCleanup(self.vault.close)

    def add(self, what: str, **more) -> int:
        return self.vault.run(1, cases.add_entry, 1, "ines", what, uuid.uuid4(), **more)

    def test_without_a_second_server_nothing_is_confirmed(self):
        for name in "b", "c":
            servers.SERVERS[name].kill()
        with self.assertRaises(Unknown):
            self.add("a", patience=1)

    def test_a_done_that_is_not_true(self):
        """Somebody cancels the waiting. PostgreSQL says "done" with a warning, and we don't believe it."""
        for name in "b", "c":
            servers.SERVERS[name].kill()
        cancel = (
            "SELECT pg_cancel_backend(pid) FROM pg_stat_activity WHERE wait_event = 'SyncRep' AND usename = 'kiln_app'"
        )
        timer = threading.Timer(1, lambda: servers.SERVERS["a"].ask(cancel))
        timer.start()
        with self.assertRaises(NotConfirmed), self.vault.customer(1) as conn:
            cases.add_entry(conn, 1, "ines", "a", uuid.uuid4())

    def test_one_copy_may_be_missing(self):
        servers.SERVERS["c"].kill()
        self.assertEqual([self.add("a"), self.add("b")], [1, 2])
        servers.SERVERS["c"].start()
        servers.wait_for(lambda: servers.copies() == 2)

    def test_a_copy_answers_only_when_it_is_far_enough(self):
        for name in "b", "c":
            servers.SERVERS[name].ask("SELECT pg_wal_replay_pause()")
        self.add("a")
        self.assertEqual(self.vault.look(1, last, 1, after=self.vault.place()), 1)

    def test_nothing_confirmed_is_lost_with_the_primary(self):
        def accident() -> None:
            time.sleep(1)
            servers.SERVERS["a"].cut()
            time.sleep(1)
            servers.SERVERS["a"].kill()
            servers.promote("b")

        history = work(self.vault, 9, customers=2, each=1, during=accident)
        with psycopg.connect(ADMIN) as conn:
            self.assertEqual(chains(conn) + promises(conn, history.lines), [])
        self.assertGreater(
            max(line["from"] for line in history.lines if line["result"] == "ok"), history.lines[0]["from"] + 3
        )
```
:::

:::solution lab/lag.py
```python
"""Write, and look at once on a copy. Is it there? python -m lab.lag"""

import statistics
import time
import uuid

from kilnvault import cases, servers
from kilnvault.work import last

from .start import fresh

servers.new()
vault = fresh(1, 1)


def on_a_copy() -> int:
    with vault.customer(1, pool=vault.copies) as conn:
        return last(conn, 1)


def measure(name: str, look) -> None:
    old, times = 0, []
    for _ in range(500):
        number = vault.run(1, cases.add_entry, 1, "ines", "x", uuid.uuid4())
        start = time.perf_counter()
        old += look() < number
        times.append((time.perf_counter() - start) * 1000)
    print(
        f"{name:34}{old:>4} of 500 answers were old, {statistics.median(times):6.2f} ms, longest {max(times):6.1f} ms"
    )


on_a_copy()
measure("any copy", on_a_copy)
measure("a copy that has got far enough", lambda: vault.look(1, last, 1, after=vault.place()))
measure("the primary", lambda: vault.run(1, last, 1))
servers.SERVERS["b"].ask("SELECT pg_wal_replay_pause()")
print("\nnow b takes its time")
measure("any copy", on_a_copy)
measure("a copy that has got far enough", lambda: vault.look(1, last, 1, after=vault.place()))
servers.SERVERS["b"].ask("SELECT pg_wal_replay_resume()")
vault.close()
```
:::

:::solution lab/lost.py
```python
"""The primary loses touch with the others, goes on working, and dies. What was confirmed, and is it still there? python -m lab.lost"""

import time

import psycopg

from kilnvault import servers
from kilnvault.check import chains, promises
from kilnvault.db import ADMIN
from kilnvault.work import work

from .start import fresh


def try_it(name: str, wanted: str) -> None:
    servers.new()
    vault = fresh()
    servers.everywhere("synchronous_standby_names", wanted)
    a = servers.SERVERS["a"]

    def accident() -> None:
        time.sleep(1)
        a.cut()
        time.sleep(2)
        a.kill()
        servers.promote("b")

    history = work(vault, 6, during=accident)
    vault.close()
    history.save(f"{name}.jsonl")
    with psycopg.connect(ADMIN) as conn:
        bad = chains(conn) + promises(conn, history.lines)
    lost = [line for line in bad if line.startswith("lost")]
    told = sum(line["result"] == "ok" and line["op"] == "add" for line in history.lines)
    longest = max(line["to"] - line["from"] for line in history.lines)
    print(f"{name:10}{told:>6,} entries confirmed, {len(lost):>5,} of them lost. The longest wait was {longest:.1f} s")


try_it("alone", "")
try_it("quorum", "ANY 1 (a, b, c)")
```
:::

:::solution lab/price.py
```python
"""What does it cost to be sure? python -m lab.price"""

import statistics
import time
import uuid

from kilnvault import cases, servers

from .start import fresh

servers.new()
vault = fresh(1, 1)


def one(customer: int, level: str) -> float:
    start = time.perf_counter()
    with vault.customer(customer) as conn:
        conn.execute(f"SET LOCAL synchronous_commit = {level}")
        cases.add_entry(conn, 1, "ines", "x", uuid.uuid4())
    return (time.perf_counter() - start) * 1000


print("synchronous_commit                                     usually   one in 100")
for level, meaning in (
    ("off", "nobody has to have it on disk"),
    ("local", "on this disk"),
    ("remote_write", "and handed to one more server"),
    ("on", "and on the disk of one more server"),
    ("remote_apply", "and visible there"),
):
    times = statistics.quantiles([one(1, level) for _ in range(500)], n=100)
    print(f"{level:14}{meaning:36}{times[49]:>8.2f} ms  {times[98]:>8.2f} ms")
vault.close()
```
:::

:::solution lab/untrue.py
```python
"""The other servers are gone, and somebody loses patience and cancels. python -m lab.untrue"""

import threading
import time

import psycopg

from kilnvault import servers
from kilnvault.db import ADMIN

servers.new()
with psycopg.connect(ADMIN, autocommit=True) as conn:
    conn.execute("CREATE TABLE notes (text text)")
    for name in "b", "c":
        servers.SERVERS[name].cut()
    conn.add_notice_handler(lambda notice: print("  ", notice.severity, notice.message_primary))
    conn.execute("SET statement_timeout = '1s'")
    start = time.monotonic()
    threading.Timer(3, conn.cancel_safe).start()  # what Ctrl+C does, and the time limit of many libraries
    answer = conn.execute("INSERT INTO notes VALUES ('nobody else knows this')")
    print(f"after {time.monotonic() - start:.1f} s PostgreSQL says: {answer.statusmessage}")
servers.SERVERS["a"].kill()
for name in "b", "c":
    servers.SERVERS[name].join()
servers.promote("b")
print("on the new primary:", servers.SERVERS["b"].ask("SELECT count(*) FROM notes")[0][0], "notes")
```
:::

## Self-check

> [!CHECK]
> - What does "done" mean in asynchronous replication, and what does it mean with a quorum?
> - Why two out of three, and not all three?
> - What happens when a program cancels a `COMMIT` that's waiting?
> - How does a reader make sure that a copy is far enough?

## Checkpoint

Nothing that was confirmed gets lost. But when a dies, somebody still has to get up at night and type `pg_promote()`. In F4.4 a program does that, and you'll see why it's so hard to get right.
