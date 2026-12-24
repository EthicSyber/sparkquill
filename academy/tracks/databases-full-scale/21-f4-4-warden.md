---
title: "F4.4: The warden"
group: "Level 4: Expert (kilnvault)"
summary: Let a program choose a new primary when the old one dies, understand why it has to ask a majority first, and survive an old primary that isn't dead at all.
decks: [sql]
labs: [linux-pipes-and-text]
tags: [sql, postgresql, python, blue-team]
---
## What you'll build

A program that watches the three servers and puts things in order again. Here's the same accident twice, once with the script that you'd write in a hurry, and once with the **warden**. Then two primaries at the same time:

```text
$ python -m lab.failover
a dies, b is a little behind. The simple script:
    2,173 questions: 553 entries lost, 197 old answers, longest wait 12.1 s

a dies, b is a little behind. The warden:
    c is the new primary: b has (1, 68141360), c has (1, 68523184)
    7,163 questions: 0 entries lost, 0 old answers, longest wait 3.1 s

    b is the new primary: b has (1, 67812496), c has (1, 67812496)
    a still thinks it's the primary
    a still thinks it's the primary
    a still thinks it's the primary
    a still thinks it's the primary
    a: primary, b: primary, c: copy
just read                       10,339 answers, 3,402 of them old, 0 other troubles

    b is the new primary: b has (1, 67813096), c has (1, 67813096)
    a still thinks it's the primary
    a still thinks it's the primary
    a still thinks it's the primary
    a: primary, b: primary, c: copy
read, and ask for a confirmation   620 answers,     0 of them old, 0 other troubles
```

## What you'll learn

- Why "a is dead, so take b" loses data
- What a majority has to promise before anything changes
- Timelines, and how an old primary finds its way back
- Reading in such a way that no old primary can fool you

## Step 1: what the simple script does wrong

> a doesn't answer, so b is the primary now.

There are three mistakes in this one sentence.

**"a doesn't answer" doesn't mean that it's dead.** Perhaps only the network between you and a is broken, or it was frozen for ten seconds. Maybe it's working happily with others.

**"b" is chosen because it's next in the alphabet.** But b was out of touch for a moment, and only c had the last entries. They were confirmed, since one signature is enough. In the lab above, hundreds of confirmed entries were lost that way, **although** we had a quorum. The quorum guarantees that *somebody* has each entry. You still have to ask who.

**"now" is too early.** As long as c still takes the log from a, a can still confirm things that b knows nothing about.

## Step 2: first promise, then choose

```python
def elect(self, old: Server | None) -> bool:
    # 1. A promise from two of three: from now on, we take nothing from the old primary. Then it can't confirm anything any more.
    promised = []
    for server in SERVERS.values():
        if server is not old and server.role() == "copy":
            server.follow("")
            if server.quiet() and not server.parted():
                promised.append(server)
    if len(promised) < 2:
        self.say(f"only {len(promised)} of 3 servers promise to wait, and that isn't enough")
        return False
    # 2. The old one is harmless now. It goes, so that nobody gets old answers from it.
    if old:
        with suppress(RuntimeError):
            old.kill()
    # 3. Every confirmed entry is on at least one of any two servers. So it's on the one that has got furthest.
    best = max(promised, key=Server.position)
    self.say(f"{best.name} is the new primary: " + ", ".join(f"{s.name} has {s.position()}" for s in promised))
    best.ask("SELECT pg_promote()", patience=60)
    # 4. The new timeline has to be on the shelf before anybody follows. Until then, nothing can be confirmed.
    end = time.monotonic() + 30
    while shelf() < best.timeline():
        if time.monotonic() > end:
            raise TimeoutError("the new timeline doesn't arrive on the shelf")
        time.sleep(0.05)
    for server in promised:
        if server is not best:
            server.follow(best.name)
    return True
```

**1. The promise.** b and c stop taking anything from a. From that moment on a can't confirm anything any more, because it needs a second signature and there's nobody left to give one. It doesn't matter whether a is dead, frozen or just cut off. We don't have to know. That's the beauty of it.

Two of three have to promise. With only one, a could go on working with the other one behind our back. Then the warden does **nothing**, and says so.

**2. Switching off.** That isn't for safety, as a is harmless already. It's for the people who are still connected to it.

**3. The choice.** Each confirmed entry is on at least two of three servers. We've got two that promised. So at least one of them has it, and it's the one that got furthest.

**4. The shelf.** That's the next step.

> [!NOTE]
> This order, in which a majority first promises and then something is decided, is the core of Paxos and Raft. If you want to build such a thing yourself, down to the last detail, the [Python](/tracks/python-full-scale) and [Rust tracks](/tracks/rust-full-scale) have a level about it.

## Step 3: timelines

When b becomes the primary, PostgreSQL begins a new **timeline**, number 2. It's written in a small file: "timeline 1 ended here". So the logs of the old and the new primary can't be mixed up, even if both write on from the same place.

That's why `position` doesn't simply compare who has the longer log. It asks for the timeline of the last change, and then how far it goes:

```python
def position(self) -> tuple[int, int]:
    """The last change in this copy: from which timeline, and how far. A newer timeline wins, however far the old one got."""
    return self.ask("SELECT last_replayed_tli, (last_replayed_end_lsn - '0/0')::bigint FROM pg_stat_recovery")[0]
```

`pg_stat_recovery` is new in PostgreSQL 19.

An old primary that went on writing alone may have a very long log. Nothing of it was confirmed. So the newer timeline always wins, and only then the length counts.

And the shelf? If nobody could read the list of timelines, a server that comes back might begin a *second* timeline number 2. So there's a folder that all three can reach. The new timeline is on it **before** the first copy follows, and so before the first confirmation.

## Step 4: nobody wakes up as a primary

The most dangerous moment comes when a is switched on again in the morning. Its last memory: "I'm the primary." So a server decides nothing by itself when it starts:

```bash
if [ -s "$PGDATA/PG_VERSION" ]; then
    if [ -f "$rejoin" ]; then
        # We have something that the new primary doesn't know. Go back to where the two parted.
        from=$(cat "$rejoin")
        rm -f "$PGDATA/standby.signal"
        gosu postgres pg_rewind -D "$PGDATA" -R --source-server="host=$from-back user=postgres dbname=postgres" ||
            { rm -rf "${PGDATA:?}"/* && copy_from "$from"; }
        rm "$rejoin"
    fi
    gosu postgres touch "$PGDATA/standby.signal"
elif [ "$ME" != a ]; then
    copy_from a
fi
```

It always wakes up as a copy. If it has something that the new primary doesn't know, `pg_rewind` takes it back to the place where the two parted. What it throws away was never confirmed.

> [!TIP]
> I found out in a storm of random accidents that this doesn't only concern servers that run. If the last checkpoint of the old primary lies *behind* the fork, PostgreSQL doesn't even start as a copy: "requested timeline 4 is not a child of this server's history". My warden waited politely for a server that could never start. Now it also takes back servers that don't get up.

## The mistake that I made

My first warden passed all its tests. Then a storm of random accidents (that's F4.7) ran into this, after more than a dozen that had passed:

1. c was the primary for a moment and wrote a few more lines that nobody confirmed. Then it was killed, and a took over with timeline 3.
2. c came back as a copy, and PostgreSQL started it without a word, *with* those lines.
3. a died before c had been taken back. b and c promised, c had the longer log, and it became the primary, with timeline 4.

The new timeline said that it came from 3. But c had never been there. After that, neither a nor c would start again: `PANIC: unexpected previous timeline ID 2 (current timeline ID 3)`. Nothing confirmed was lost, but only a person could have repaired it.

There were two mistakes. I'd worked out the timeline from the list of timelines, and so I'd believed what a server *should* have. Now `position` asks what it has really carried out. And a copy that has gone its own way mustn't be chosen at all:

```python
def parted(self) -> bool:
    """Did this copy go on along an old timeline, past the place where it had ended for the others?"""
    timeline, far = self.position()
    for (text,) in self.ask("""SELECT pg_read_file('/shelf/' || name) FROM pg_ls_dir('/shelf') name
                               WHERE name LIKE '%.history' ORDER BY name DESC LIMIT 1"""):
        for line in filter(str.strip, text.splitlines()):  # "1  0/4000110  reason" means: timeline 1 ended there
            old, end = line.split()[:2]
            high, low = (int(part, 16) for part in end.split("/"))
            if int(old) == timeline:
                return far > (high << 32) + low
    return False
```

Such a copy doesn't count among those who promise, and the warden takes it back at once. If only one server is left then, the warden waits, as in step 2.

> [!TIP]
> Write a small test for every mistake like this one. A storm finds it only once in a while, but `test_a_copy_that_went_its_own_way_is_not_chosen` finds it every time.

## Break it: two primaries

In the last part of the lab, a is cut off, and the warden can't switch it off. The status says it plainly: `a: primary, b: primary`. Everybody is afraid of that, and it even has a name: **split brain**.

What can a do? It can't confirm any new entries. So nothing gets lost and nothing is doubled. But it can still **answer questions**. Some people are still connected to it, and they get the state of a few minutes ago, without any sign that it's old. Thousands of old answers.

How is a to know that it isn't the primary any more? It can't know. But it can try something that only the real one can do:

```python
def surely_last(conn, case_no: int) -> int:
    """Read, and then write a word into the log. Another server has to confirm that, and it does so only for the real primary."""
    number = last(conn, case_no)
    conn.execute("SELECT pg_logical_emit_message(true, 'kiln', 'still the primary?')")
    return number
```

`pg_logical_emit_message` writes one word into the log. The commit after that needs a second signature, and a won't get one. If the signature does arrive, a was still the primary when we asked. So **a sure answer costs as much as a change**. Use it where it matters, and use `look` from F4.3 everywhere else.

## Step 5: what the warden isn't

- There may be **only one**. Two wardens could choose at the same moment, each with a different majority. If you want several, they have to agree among themselves first, and that takes a majority again.
- It has no memory. Everything it needs to know, it asks the servers. So you can kill it at any time and start it again.
- It's slow on purpose. It waits for three seconds before it acts. A warden that's too nervous does more harm than an accident.

> [!WARNING]
> Take **Patroni** in real life, or the service of your cloud. They do the same with more care, and they've been used for years: several wardens that agree through etcd, watchdogs in the hardware, and planned changes. You now know what they do and why, and what to look for when one of them says "no majority".

```text
$ python -m unittest 2>&1 | tail -3
Ran 31 tests in 98.203s

OK
```

## Practice

**1.** b and c are both dead, and a is fine. Why does kilnvault stop, although nothing is wrong with a?

:::answer
Seen from a, this looks exactly like being cut off. b and c may be alive, and may have chosen a new primary long ago. a can't tell the difference. So it doesn't confirm anything. A person who *knows* that the two are really gone can decide otherwise, with `synchronous_standby_names = ''`. That's a decision for people, and it belongs into a book where it's written who may take it.
:::

**2.** The longest wait in the lab was a little over three seconds. What is it made of, and could you get it down to 0.1?

:::answer
Almost all of it is the patience of the warden, plus the time limit of the programs. The choice itself takes a few tenths of a second. With 0.1 seconds of patience, every short pause in the network would be an accident, and the change itself costs more than most pauses. For *planned* changes, such as an update, you can do much better: stop taking new work, let the copy catch up, and switch.
:::

**3.** Do that: write `python -m kilnvault handover b`.

:::hint
You have everything already. Which step of `elect` can you leave out, and which one needs a different choice?
:::

:::solution
```python
def handover(self, name: str) -> None:
    old = self.leader()
    old.ask("ALTER SYSTEM SET default_transaction_read_only = on")
    old.ask("SELECT pg_reload_conf()")
    place = old.ask("SELECT pg_current_wal_lsn()")[0][0]
    wait_for(lambda: SERVERS[name].ask("SELECT pg_last_wal_replay_lsn() >= %s::pg_lsn", place)[0][0])
    self.elect(old)
```

Now both copies have everything, so `max` could pick either one. Give `elect` a wish that's used when the positions are equal. And don't forget to switch `default_transaction_read_only` off again on the old one before it comes back.
:::

## The files

:::solution compose.yml
```yaml
# Two networks: programs come in at the front, and the servers talk to each other at the back. So we can cut only the back.
name: kiln
x-server: &server
  image: postgres:19
  entrypoint: ["bash", "/servers/start.sh"]
  volumes: ["./servers:/servers:ro", "shelf:/shelf"]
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
volumes:
  shelf:
networks:
  front:
  back: { internal: true }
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

# A shelf that all three can reach. Every finished piece of the log goes there, and the list of timelines too.
archive_mode = on
archive_command = 'test -f /shelf/%f || (cp %p /shelf/%f.$ME && mv /shelf/%f.$ME /shelf/%f)'
restore_command = 'cp /shelf/%f %p'
```
:::

:::solution servers/start.sh
```bash
#!/usr/bin/env bash
# How a server starts. a makes the first database, and the others begin as a copy of it.
# Whoever wakes up later is a copy, whatever it was before. Only the warden makes a primary.
set -euo pipefail
chown postgres /shelf
rejoin=/var/lib/postgresql/rejoin
copy_from() {
    install -d -o postgres -g postgres -m 700 "$PGDATA"
    # -R writes down where the copy comes from, so that it goes on following from there
    until gosu postgres pg_basebackup -h "$1-back" -U postgres -D "$PGDATA" -R -c fast; do
        sleep 0.5
    done
}
if [ -s "$PGDATA/PG_VERSION" ]; then
    if [ -f "$rejoin" ]; then
        # We have something that the new primary doesn't know. Go back to where the two parted.
        from=$(cat "$rejoin")
        rm -f "$PGDATA/standby.signal"
        gosu postgres pg_rewind -D "$PGDATA" -R --source-server="host=$from-back user=postgres dbname=postgres" ||
            { rm -rf "${PGDATA:?}"/* && copy_from "$from"; }
        rm "$rejoin"
    fi
    gosu postgres touch "$PGDATA/standby.signal"
elif [ "$ME" != a ]; then
    copy_from a
fi
mkdir -p /docker-entrypoint-initdb.d && cp /servers/first.sh /docker-entrypoint-initdb.d/
exec docker-entrypoint.sh postgres -c cluster_name="$ME"
```
:::

:::solution kilnvault/__main__.py
```python
"""python -m kilnvault build | demo | show CUSTOMER [CASE] | check [HISTORY.jsonl]
python -m kilnvault servers | warden"""

import sys

from . import cases, check, servers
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
        case "warden", []:
            Warden().watch()
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution kilnvault/servers.py
```python
"""The three servers, and what can happen to them."""

import os
import subprocess
import tempfile
import time
from pathlib import Path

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

    def running(self) -> bool:
        return docker("inspect", "-f", "{{.State.Running}}", self.box).strip() == "true"

    def follow(self, name: str) -> None:
        """Take the log from this server. With an empty name: from nobody."""
        self.ask(f"ALTER SYSTEM SET primary_conninfo = '{f'host={name}-back user=postgres' if name else ''}'")
        self.ask("SELECT pg_reload_conf()")

    def follows(self, name: str) -> bool:
        return self.ask("SHOW primary_conninfo")[0][0].startswith(f"host={name}-back ")

    def followers(self) -> set[str]:
        """Who takes the log from here, right now?"""
        try:
            return {
                name
                for (name,) in self.ask("SELECT application_name FROM pg_stat_replication WHERE state = 'streaming'")
            }
        except psycopg.Error:
            return set()

    def quiet(self) -> bool:
        """Does nothing come in any more, and is everything carried out that came?"""
        for _ in range(50):
            if self.ask("""SELECT current_setting('primary_conninfo') = '' AND wait_event = 'RecoveryRetrieveRetryInterval'
                                  AND NOT EXISTS (SELECT FROM pg_stat_wal_receiver)
                           FROM pg_stat_activity WHERE backend_type = 'startup'""")[0][0]:
                return True
            time.sleep(0.05)
        return False

    def timeline(self) -> int:
        """Of a primary."""
        return int(self.ask("SELECT pg_walfile_name(pg_current_wal_lsn())")[0][0][:8], 16)

    def reaches(self, name: str) -> bool:
        try:
            docker("exec", self.box, "pg_isready", "-q", "-t", "1", "-h", f"{name}-back")
            return True
        except RuntimeError:
            return False

    def rejoin(self, name: str) -> None:
        """Start again as a copy of this server, and throw away what it doesn't know."""
        with tempfile.TemporaryDirectory() as folder:  # `docker cp` also works while the server is off
            (Path(folder) / "rejoin").write_text(name)
            docker("cp", f"{folder}/rejoin", f"{self.box}:/var/lib/postgresql/rejoin")
        docker("restart", "-t", "5", self.box)

    def position(self) -> tuple[int, int]:
        """The last change in this copy: from which timeline, and how far. A newer timeline wins, however far the old one got."""
        return self.ask("SELECT last_replayed_tli, (last_replayed_end_lsn - '0/0')::bigint FROM pg_stat_recovery")[0]

    def parted(self) -> bool:
        """Did this copy go on along an old timeline, past the place where it had ended for the others?"""
        timeline, far = self.position()
        for (text,) in self.ask("""SELECT pg_read_file('/shelf/' || name) FROM pg_ls_dir('/shelf') name
                                   WHERE name LIKE '%.history' ORDER BY name DESC LIMIT 1"""):
            for line in filter(str.strip, text.splitlines()):  # "1  0/4000110  reason" means: timeline 1 ended there
                old, end = line.split()[:2]
                high, low = (int(part, 16) for part in end.split("/"))
                if int(old) == timeline:
                    return far > (high << 32) + low
        return False

    # Accidents, and how they end
    def kill(self) -> None:
        docker("kill", self.box)

    def start(self) -> None:
        docker("start", self.box)

    def pause(self) -> None:
        """It stands still in the middle of what it's doing, and later goes on as if nothing had happened."""
        docker("pause", self.box)

    def go_on(self) -> None:
        docker("unpause", self.box)

    def cut(self) -> None:
        """The other servers can't be reached any more. The programs still can reach this one."""
        docker("network", "disconnect", "kiln_back", self.box)

    def join(self) -> None:
        docker("network", "connect", "--alias", f"{self.name}-back", "kiln_back", self.box)


SERVERS = {name: Server(name) for name in PORTS}


def shelf() -> int:
    """The newest timeline that anybody has begun. It's written on the shelf before the first copy follows it."""
    for server in SERVERS.values():
        try:
            names = server.ask("SELECT max(name) FROM pg_ls_dir('/shelf') name WHERE name LIKE '%.history'")
            return int(names[0][0][:8], 16) if names[0][0] else 1
        except psycopg.OperationalError:
            pass
    raise LookupError("nobody can read the shelf")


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
    """By hand: this one is the primary now, and the others follow it. The warden is more careful."""
    SERVERS[name].ask("SELECT pg_promote()", patience=60)
    for other in SERVERS.values():
        if other.name != name and other.role() == "copy":
            other.follow(name)


def everywhere(name: str, value: str) -> None:
    """Change a setting on all three."""
    for server in SERVERS.values():
        server.ask(f"ALTER SYSTEM SET {name} = '{value}'")
        server.ask("SELECT pg_reload_conf()")
```
:::

:::solution kilnvault/warden.py
```python
"""The warden watches the three servers, and makes a new primary when the old one is gone. python -m kilnvault warden

There must be only one warden. If it's gone too, nothing breaks: there's just nobody who repairs."""

import threading
import time
from contextlib import suppress

import psycopg

from .servers import SERVERS, Server, shelf

PATIENCE = 3  # so many seconds of silence before the warden acts


class Warden:
    def __init__(self, say=print) -> None:
        self.say = say
        self.well = time.monotonic()  # when the primary was last all right
        self.missing: dict[str, float] = {}  # since when a copy hasn't been following
        self.stop = threading.Event()

    def watch(self) -> None:
        last = ""
        while not self.stop.wait(0.3):
            try:
                self.look()
            except (psycopg.Error, RuntimeError, LookupError, TimeoutError) as err:
                if str(err) != last:
                    self.say(str(err).splitlines()[0])
                last = str(err)

    def look(self) -> None:
        now = time.monotonic()
        leader = self.leader()
        following = leader.followers() if leader else set()
        if following:
            self.well = now
        elif now - self.well > PATIENCE and self.elect(leader):
            self.well, self.missing = time.monotonic(), {}
            return
        if leader:
            self.repair(leader, following)
        else:
            self.wake()

    def leader(self) -> Server | None:
        """A primary on the newest timeline. One on an older timeline has slept through something, and is stopped."""
        found, newest = None, shelf()
        for server in SERVERS.values():
            if server.role() == "primary":
                if server.timeline() >= newest:
                    found = server
                else:
                    self.say(f"{server.name} still thinks it's the primary")
                    server.kill()
        return found

    def elect(self, old: Server | None) -> bool:
        # 1. A promise from two of three: from now on, we take nothing from the old primary. Then it can't confirm anything any more.
        promised = []
        for server in SERVERS.values():
            if server is not old and server.role() == "copy":
                server.follow("")
                if server.quiet() and not server.parted():
                    promised.append(server)
        if len(promised) < 2:
            self.say(f"only {len(promised)} of 3 servers promise to wait, and that isn't enough")
            return False
        # 2. The old one is harmless now. It goes, so that nobody gets old answers from it.
        if old:
            with suppress(RuntimeError):
                old.kill()
        # 3. Every confirmed entry is on at least one of any two servers. So it's on the one that has got furthest.
        best = max(promised, key=Server.position)
        self.say(f"{best.name} is the new primary: " + ", ".join(f"{s.name} has {s.position()}" for s in promised))
        best.ask("SELECT pg_promote()", patience=60)
        # 4. The new timeline has to be on the shelf before anybody follows. Until then, nothing can be confirmed.
        end = time.monotonic() + 30
        while shelf() < best.timeline():
            if time.monotonic() > end:
                raise TimeoutError("the new timeline doesn't arrive on the shelf")
            time.sleep(0.05)
        for server in promised:
            if server is not best:
                server.follow(best.name)
        return True

    def repair(self, leader: Server, following: set[str]) -> None:
        for name, server in SERVERS.items():
            if server is leader or name in following:
                self.missing.pop(name, None)
                continue
            away = time.monotonic() - self.missing.setdefault(name, time.monotonic())
            running, role = server.running(), server.role()
            patience = 0 if role == "copy" and server.parted() else 2 * PATIENCE
            if role == "copy" and not server.follows(leader.name):
                server.follow(leader.name)
            elif away > patience and (not running or role == "copy" and server.reaches(leader.name)):
                # It has something that the leader doesn't know. So it can't follow, or it doesn't even start.
                self.say(f"{name} goes back to where it parted from {leader.name}")
                server.rejoin(leader.name)
                self.missing[name] = time.monotonic() + 2 * PATIENCE
            elif not running:
                server.start()

    def wake(self) -> None:
        for server in SERVERS.values():
            if not server.running():
                server.start()
```
:::

:::solution kilnvault/work.py
```python
"""Many people at once, and a record of everything they were told."""

import json
import random
import threading
import time
import uuid

from . import cases
from .db import Unknown, Vault


class History:
    def __init__(self) -> None:
        self.lines: list[dict] = []

    def note(self, op: str, customer: int, case: int, act, **more) -> None:
        """Do it, and write down when it was asked, when it was answered, and what."""
        line = {"op": op, "customer": customer, "case": case, **more, "from": time.monotonic()}
        try:
            line |= {"number": act(), "result": "ok"}
        except Unknown:
            line["result"] = "unknown"
        self.lines.append(line | {"to": time.monotonic()})

    def save(self, file: str) -> None:
        with open(file, "w", encoding="utf-8") as out:
            out.writelines(json.dumps(line) + "\n" for line in self.lines)


def last(conn, case_no: int) -> int:
    return conn.execute("SELECT last FROM cases WHERE case_no = %s", [case_no]).fetchone()[0]


def surely_last(conn, case_no: int) -> int:
    """Read, and then write a word into the log. Another server has to confirm that, and it does so only for the real primary."""
    number = last(conn, case_no)
    conn.execute("SELECT pg_logical_emit_message(true, 'kiln', 'still the primary?')")
    return number


def person(
    vault: Vault,
    history: History,
    number: int,
    stop: threading.Event,
    customers: int,
    each: int,
    read=surely_last,
    reading: float = 0.3,
) -> None:
    dice, count = random.Random(number), 0
    while not stop.is_set():
        customer, case = dice.randint(1, customers), dice.randint(1, each)
        if dice.random() < reading:
            history.note("read", customer, case, lambda: vault.run(customer, read, case))
            continue
        count += 1
        key = uuid.uuid4()
        what = f"person {number}, entry {count} ({key.hex[:8]})"
        history.note(
            "add",
            customer,
            case,
            lambda: vault.run(customer, cases.add_entry, case, "ines", what, key),
            what=what,
            key=str(key),
        )


def work(
    vault: Vault,
    seconds: float,
    people: int = 8,
    customers: int = 3,
    each: int = 2,
    during=None,
    read=surely_last,
    reading: float = 0.3,
) -> History:
    """`during` runs in the meantime. That's the place for accidents."""
    history, stop = History(), threading.Event()
    threads = [
        threading.Thread(target=person, args=(vault, history, n, stop, customers, each, read, reading), daemon=True)
        for n in range(people)
    ]
    for thread in threads:
        thread.start()
    start = time.monotonic()
    if during:
        during()
    time.sleep(max(0, seconds - (time.monotonic() - start)))
    stop.set()
    for thread in threads:
        thread.join()
    return history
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
from kilnvault.servers import SERVERS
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
            SERVERS[name].kill()
        with self.assertRaises(Unknown):
            self.add("a", patience=1)

    def test_a_done_that_is_not_true(self):
        """Somebody cancels the waiting. PostgreSQL says "done" with a warning, and we don't believe it."""
        for name in "b", "c":
            SERVERS[name].kill()
        cancel = (
            "SELECT pg_cancel_backend(pid) FROM pg_stat_activity WHERE wait_event = 'SyncRep' AND usename = 'kiln_app'"
        )
        timer = threading.Timer(1, lambda: SERVERS["a"].ask(cancel))
        timer.start()
        with self.assertRaises(NotConfirmed), self.vault.customer(1) as conn:
            cases.add_entry(conn, 1, "ines", "a", uuid.uuid4())

    def test_one_copy_may_be_missing(self):
        SERVERS["c"].kill()
        self.assertEqual([self.add("a"), self.add("b")], [1, 2])
        SERVERS["c"].start()
        servers.wait_for(lambda: servers.copies() == 2)

    def test_a_copy_answers_only_when_it_is_far_enough(self):
        for name in "b", "c":
            SERVERS[name].ask("SELECT pg_wal_replay_pause()")
        self.add("a")
        self.assertEqual(self.vault.look(1, last, 1, after=self.vault.place()), 1)

    def test_nothing_confirmed_is_lost_with_the_primary(self):
        def accident() -> None:
            time.sleep(1)
            SERVERS["a"].cut()
            time.sleep(1)
            SERVERS["a"].kill()
            servers.promote("b")

        history = work(self.vault, 9, customers=2, each=1, during=accident)
        with psycopg.connect(ADMIN) as conn:
            self.assertEqual(chains(conn) + promises(conn, history.lines), [])
        self.assertGreater(
            max(line["from"] for line in history.lines if line["result"] == "ok"), history.lines[0]["from"] + 3
        )
```
:::

:::solution tests/test_warden.py
```python
import threading
import time
import unittest

import psycopg

from kilnvault import servers
from kilnvault.check import chains, promises
from kilnvault.db import ADMIN
from kilnvault.servers import SERVERS
from kilnvault.warden import Warden
from kilnvault.work import work
from lab.start import fresh


class Wardens(unittest.TestCase):
    def setUp(self) -> None:
        servers.new()
        self.said: list[str] = []
        self.warden = Warden(self.said.append)

    def begin(self) -> None:
        thread = threading.Thread(target=self.warden.watch)
        thread.start()
        self.addCleanup(lambda: (self.warden.stop.set(), thread.join()))

    def test_people_work_on_when_the_primary_dies_and_when_it_is_cut_off(self):
        vault = fresh(2, 1)
        self.addCleanup(vault.close)
        self.begin()

        def accidents() -> None:
            time.sleep(1)
            SERVERS["a"].kill()
            time.sleep(8)
            old = servers.primary()
            old.cut()
            time.sleep(9)
            old.join()

        history = work(vault, 24, customers=2, each=1, during=accidents)
        servers.wait_for(servers.healthy)  # the old primaries have come back as copies
        with psycopg.connect(ADMIN) as conn:
            self.assertEqual(chains(conn) + promises(conn, history.lines), [])
        self.assertGreaterEqual(sum("is the new primary" in text for text in self.said), 2)

    def test_whoever_has_got_furthest_wins(self):
        with psycopg.connect(ADMIN) as conn:
            conn.execute("CREATE TABLE notes (text text)")
        SERVERS["b"].cut()
        with psycopg.connect(ADMIN) as conn:
            conn.execute("INSERT INTO notes VALUES ('c has this, and b does not')")
        SERVERS["a"].kill()
        SERVERS["b"].join()
        self.assertTrue(self.warden.elect(None))
        self.assertEqual(servers.primary().name, "c")
        servers.wait_for(lambda: servers.copies() == 1)
        self.assertEqual(len(servers.primary().ask("SELECT * FROM notes")), 1)

    def test_one_server_alone_decides_nothing(self):
        for name in "a", "b":
            SERVERS[name].kill()
        self.assertFalse(self.warden.elect(None))
        self.assertEqual(SERVERS["c"].role(), "copy")

    def test_nobody_wakes_up_as_a_primary(self):
        SERVERS["a"].kill()
        SERVERS["a"].start()
        servers.wait_for(lambda: SERVERS["a"].role() == "copy")

    def test_an_old_primary_is_sent_back(self):
        SERVERS["a"].cut()
        SERVERS["a"].kill = lambda: None  # we can't reach its switch
        self.assertTrue(self.warden.elect(SERVERS["a"]))
        del SERVERS["a"].kill
        self.assertNotEqual(self.warden.leader().name, "a")
        self.assertEqual(SERVERS["a"].role(), "gone")

    def test_a_copy_that_went_its_own_way_is_not_chosen(self):
        SERVERS["a"].cut()
        SERVERS["a"].ask(
            "SELECT pg_logical_emit_message(false, 'kiln', 'only a has this', true)"
        )  # it doesn't wait for anybody
        SERVERS["a"].kill()
        self.assertTrue(self.warden.elect(None))
        SERVERS["a"].start()
        servers.wait_for(lambda: SERVERS["a"].role() == "copy" and SERVERS["a"].parted())
        servers.primary().kill()
        self.assertFalse(self.warden.elect(None))  # one server is off, and a has parted. That leaves only one
        SERVERS["a"].join()
        self.begin()
        servers.wait_for(servers.healthy)
```
:::

:::solution lab/failover.py
```python
"""The primary dies while people work. Once with a simple script, and once with the warden. python -m lab.failover"""

import threading
import time

import psycopg

from kilnvault import servers
from kilnvault.check import chains, promises
from kilnvault.db import ADMIN, APP, Vault
from kilnvault.servers import SERVERS
from kilnvault.warden import Warden
from kilnvault.work import last, surely_last, work

from .start import fresh


def with_warden(accident) -> None:
    warden = Warden(lambda text: print("   ", text))
    thread = threading.Thread(target=warden.watch)
    thread.start()
    accident()
    time.sleep(8)
    warden.stop.set()
    thread.join()


def b_is_behind() -> None:
    """b is out of touch for a moment, and just then a dies."""
    time.sleep(1)
    SERVERS["b"].cut()
    time.sleep(1)
    SERVERS["a"].kill()
    SERVERS["b"].join()


def try_it(name: str, during) -> None:
    servers.new()
    vault = fresh()
    print(name)
    SERVERS["a"].start = lambda: None  # this machine doesn't come back
    history = work(vault, 14, during=during)
    vault.close()
    del SERVERS["a"].start
    with psycopg.connect(ADMIN) as conn:
        bad = chains(conn) + promises(conn, history.lines)
    lost, old = (sum(line.startswith(word) for line in bad) for word in ("lost", "old answer"))
    longest = max(line["to"] - line["from"] for line in history.lines)
    print(
        f"    {len(history.lines):,} questions: {lost} entries lost, {old} old answers, longest wait {longest:.1f} s\n"
    )


def two_primaries(name: str, read) -> None:
    """a only loses touch with the others, and nobody can switch it off. Some people still talk to it."""
    servers.new()
    vault = fresh()
    near_a = Vault(APP.replace("127.0.0.1:5542,127.0.0.1:5543", "127.0.0.1:5541"))
    history = []

    def people(vault: Vault, reading: float) -> None:
        history.extend(work(vault, 14, people=4, read=read, reading=reading).lines)

    SERVERS["a"].kill = lambda: None
    thread = threading.Thread(target=people, args=(near_a, 1))
    thread.start()
    with_warden(SERVERS["a"].cut)
    print("   ", ", ".join(f"{server.name}: {server.role()}" for server in SERVERS.values()))
    others = Vault(APP.replace("127.0.0.1:5541,", ""))
    history.extend(work(others, 3, people=4, read=read).lines)
    thread.join()
    del SERVERS["a"].kill
    for one in vault, near_a, others:
        one.close()
    with psycopg.connect(ADMIN.replace("127.0.0.1:5541,", "")) as conn:
        bad = chains(conn) + promises(conn, history)
    reads = [line for line in history if line["op"] == "read" and line["result"] == "ok"]
    old = sum(line.startswith("old answer") for line in bad)
    print(f"{name:32}{len(reads):>6,} answers, {old:>5,} of them old, {len(bad) - old} other troubles\n")


if __name__ == "__main__":
    try_it("a dies, b is a little behind. The simple script:", lambda: (b_is_behind(), servers.promote("b")))
    try_it("a dies, b is a little behind. The warden:", lambda: with_warden(b_is_behind))
    two_primaries("just read", last)
    two_primaries("read, and ask for a confirmation", surely_last)
```
:::

## Self-check

> [!CHECK]
> - Why doesn't the warden have to know whether a is really dead?
> - Why isn't the longest log always the right one?
> - What can an old primary still do wrong, although it can't confirm anything?
> - Why does every server wake up as a copy?

## Checkpoint

Servers may come and go now. But all three do faithfully whatever they're told, and that includes `DELETE`. In F4.5 you go back in time.
