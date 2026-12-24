---
title: "F4.6: MongoDB, and what the majority knows"
group: "Level 4: Expert (kilnvault)"
summary: Keep the files of the evidence in a MongoDB cluster over two regions, lose thousands of confirmed writes with one wrong setting, and tie two databases together without a common transaction.
decks: [nosql, sql]
labs: [linux-pipes-and-text]
tags: [nosql, mongodb, postgresql, python, blue-team]
---
## What you'll build

An entry can have a file now. The file itself goes to MongoDB, into the region of the customer. The entry only gets its fingerprint:

```text
$ python -m kilnvault show 1 1
  1  16:19:16  ines     Took the computer off the network
  2  16:19:16  tomas    Saved the memory, 32 GB
  3  16:19:16  ines     The ransom note  [2ec8dc3e3cf6]
$ python -m kilnvault check
all promises kept
looked at 4 entries in 2 cases
```

## What you'll learn

- A replica set, and what `w: 1` means when it matters
- Sharding by region, so that data stays in its country
- Files that are named after their own content
- Two databases and no common transaction

## Step 1: eight more servers

```text
            router
           /   |   \
         eu   map   us
       1 2 3      1 2 3
```

- **eu** and **us** are two **replica sets** with three servers each. They choose their primary by themselves. MongoDB has its warden built in.
- **map** knows which data is where. In real life it's a replica set of three as well.
- **router** (`mongos`) looks like one single MongoDB from the outside. It asks the map and passes everything on.

```bash
docker compose up -d
pip install -r requirements.txt
python -c "from kilnvault import evidence; evidence.new()"
```

All together, that takes about 1.5 GB of memory. `evidence.new()` introduces the servers to each other, and that takes about ten seconds.

> [!WARNING]
> There are no passwords in this MongoDB. That's all right only because its ports are open to your own computer alone (`127.0.0.1`). In real life it needs users and keys, and certificates between the servers.

## Break it: confirmed, thousands of times

The primary of eu is cut off from the others, and somebody goes on writing to it, once with `w: 1` and once with `w: "majority"`:

```text
$ python -m lab.rollback
w: 1        4,078 confirmed,  4,078 of them gone. First refusal after 1.9 s: operation was interrupted
majority        0 confirmed,      0 of them gone. First refusal after 1.0 s: waiting for replication timed out
```

It's the same story as in F4.3. With `w: 1`, a write counts as done when **one** server has it. The old primary needs about two seconds to notice that it's alone. All it confirmed until then disappears when it comes back, because the others have chosen a new primary long ago. MongoDB calls this a **rollback**. The driver reports nothing, since it had its answer already.

With `"majority"` there are no confirmations and no losses. It says honestly that it doesn't know.

```python
SAFE = WriteConcern(w="majority", wtimeout=3000)
```

> [!NOTE]
> `"majority"` is the default for a replica set in current versions of MongoDB. But `w: 1` is still in many old programs and connection strings, usually with the comment "faster". Search for it.

Reading has the same switch. `ReadConcern("majority")` only shows what can't be rolled back any more. Otherwise you can read something that never happened.

## Step 2: a file that names itself

```python
def store(self, region: str, customer: int, data: bytes, patience: float = 20) -> str:
    """Returns the fingerprint. The same file twice has the same name, so storing it again changes nothing."""
    mark, end = hashlib.sha256(data).hexdigest(), time.monotonic() + patience
    while True:
        try:
            self.files.update_one(
                {"_id": f"{customer}:{mark}", "region": region},
                {"$setOnInsert": {"customer": customer, "size": len(data), "data": Binary(data)}},
                upsert=True,
            )
            return mark
        except errors.PyMongoError:
            if time.monotonic() > end:
                raise
            time.sleep(0.2)
```

The name of a file is the SHA-256 of its content. That looks like a detail, and it solves four problems at once:

- **Sending twice** is harmless. The same file has the same name, and it's already there. The name is the key from F4.2, for free.
- **Changing it** isn't possible without being noticed. `fetch` works out the hash again and compares.
- The **chain** in PostgreSQL seals the fingerprint too, and so it seals the file, although that's in a different database.
- There's never a question about which version is the right one.

The customer is part of the name. If two customers hand in the same file, it's stored twice. That costs a little space. But if it weren't so, customer 1 could find out from the time it takes whether somebody else has a certain file already.

> [!TIP]
> A document can have at most 16 MB. Cut larger files into pieces and give each piece its hash. The list of the pieces is a document of its own, and the entry has the hash of that list.

## Step 3: each region keeps its own

```python
for region, members in REGIONS.items():
    client.admin.command("addShard", f"{region}/" + ",".join(f"{name}-back:27017" for name in members))
    client.admin.command("addShardToZone", region, zone=region)
    low, high = ({"region": region, "_id": end} for end in (MinKey(), MaxKey()))
    client.admin.command("updateZoneKeyRange", "vault.evidence", min=low, max=high, zone=region)
# The region comes first in the key. So we can say where each region has to be, and the router knows whom to ask
client.admin.command("shardCollection", "vault.evidence", key={"region": 1, "_id": 1})
```

**Sharding** spreads one collection over several groups of servers. The **shard key** decides which document goes where. Ours begins with the region, and there's a **zone** for each region: everything with `region: "eu"` lives on the servers in eu, and nowhere else. The test looks into all six servers one by one.

You can hardly change your mind about the shard key later, so think about these before you begin:

| Shard key | What happens |
|---|---|
| the time, or a number that goes up | all new documents go to the same server, and the others are bored |
| the customer alone | a large customer can't be split, and one server gets too full |
| only the hash | nicely spread, but every question about a customer goes to *all* servers |
| **region, then customer and hash** | law first, then we know whom to ask, and it can still be split |

If the servers in us are out, eu goes on working. It's not only about size, but also about how far an accident reaches.

## Step 4: two databases, one entry

There's no transaction over PostgreSQL and MongoDB. Something can always happen in between. So the only question is **which half you'd rather have alone**:

```python
def hand_in(
    vault: Vault, files: Evidence, customer: int, case_no: int, person: str, what: str, data: bytes, key
) -> int:
    """First the file and then the entry. If we die in between, there's a file that nobody knows, and never an entry without its file."""
    mark = files.store(vault.run(customer, cases.region), customer, data)
    return vault.run(customer, cases.add_entry, case_no, person, what, key, mark)
```

First the file, and then the entry. If the program dies in between, there's a file that nobody refers to. It takes up space and does no harm. The other way round, there'd be an entry in the chain, sealed forever, that points to nothing.

> **First what's pointed to, and then the pointer.** This rule works for databases, for file systems, and for Git.

The checker gets a new promise: for each fingerprint in the chain there's a file, and it fits.

```text
$ python -m unittest tests.test_evidence 2>&1 | tail -3
Ran 6 tests in 43.561s

OK
```

## Practice

**1.** Files that nobody refers to pile up over the years. Write the rule for cleaning up. What could go wrong?

:::hint
Think of somebody who has just stored a file and is about to write the entry.
:::

:::answer
Delete a file if no entry refers to it **and** it's older than, say, a week. Without the week, you'd delete files whose entry is just being written. Even then there's a small hole: a file is old, and somebody hands in the same one again right now. `store` finds it, and the cleaner deletes it a moment later. So `store` should also renew a date in the document each time, and the cleaner has to check that date in the same operation in which it deletes.
:::

**2.** A customer moves from eu to us. What do you do, and in which order?

:::solution
The same rule again, first the thing and then the pointer:

1. Copy all files to `region: "us"`, and check the hashes.
2. Change `region` in `customers`. From now on, everybody reads and writes there.
3. Copy once more what has been added to eu in the meantime.
4. Wait until nobody has the old region in memory any more, and delete the files in eu.

Between 2 and 3, a file can be missing in us for a moment. So during the move, `fetch` should look in the old region if it doesn't find anything in the new one.
:::

**3.** Why doesn't MongoDB need our warden?

:::answer
Each of the three members watches the others, and they vote among themselves. Whoever gets two of three votes is the primary for one **term**, and a term is the same as our timeline. So there's no single warden that could be missing. PostgreSQL leaves this to other programs, such as Patroni.
:::

## The files

:::solution compose.yml
```yaml
# PostgreSQL for the cases, and MongoDB for the evidence. Two networks: programs come in at the front, and the servers talk to each other at the back. So we can cut only the back.
name: kiln
x-server: &server
  image: postgres:19
  entrypoint: ["bash", "/servers/start.sh"]
  volumes: ["./servers:/servers:ro", "shelf:/shelf"]
  stop_signal: SIGINT
x-mongo: &mongo
  image: mongo:8
  entrypoint: ["bash", "-c", "exec mongod --bind_ip_all --wiredTigerCacheSizeGB 0.25 $$MONGO"]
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
  eu1:
    <<: *mongo
    environment: { MONGO: "--shardsvr --replSet eu --port 27017" }
    ports: ["127.0.0.1:27041:27017"]
    networks: { front: {}, back: { aliases: [eu1-back] } }
  eu2:
    <<: *mongo
    environment: { MONGO: "--shardsvr --replSet eu --port 27017" }
    ports: ["127.0.0.1:27042:27017"]
    networks: { front: {}, back: { aliases: [eu2-back] } }
  eu3:
    <<: *mongo
    environment: { MONGO: "--shardsvr --replSet eu --port 27017" }
    ports: ["127.0.0.1:27043:27017"]
    networks: { front: {}, back: { aliases: [eu3-back] } }
  us1:
    <<: *mongo
    environment: { MONGO: "--shardsvr --replSet us --port 27017" }
    ports: ["127.0.0.1:27044:27017"]
    networks: { front: {}, back: { aliases: [us1-back] } }
  us2:
    <<: *mongo
    environment: { MONGO: "--shardsvr --replSet us --port 27017" }
    ports: ["127.0.0.1:27045:27017"]
    networks: { front: {}, back: { aliases: [us2-back] } }
  us3:
    <<: *mongo
    environment: { MONGO: "--shardsvr --replSet us --port 27017" }
    ports: ["127.0.0.1:27046:27017"]
    networks: { front: {}, back: { aliases: [us3-back] } }
  map:
    <<: *mongo
    environment: { MONGO: "--configsvr --replSet map --port 27017" }
    ports: ["127.0.0.1:27047:27017"]
    networks: { front: {}, back: { aliases: [map-back] } }
  router:
    image: mongo:8
    entrypoint: ["mongos", "--bind_ip_all", "--port", "27017", "--configdb", "map/map-back:27017"]
    ports: ["127.0.0.1:27040:27017"]
    networks: { front: {}, back: {} }
    restart: on-failure
volumes:
  shelf:
networks:
  front:
  back: { internal: true }
```
:::

:::solution requirements.txt
```text
psycopg[binary,pool]>=3.2
pymongo>=4.10
```
:::

:::solution changes/003-evidence.sql
```sql
-- The files themselves are in MongoDB, in the region of the customer. Here is only their fingerprint, and it's sealed in.
ALTER TABLE customers ADD region text NOT NULL DEFAULT 'eu' CHECK (region IN ('eu', 'us'));
ALTER TABLE entries ADD evidence text CHECK (evidence ~ '^[0-9a-f]{64}$');
GRANT INSERT (evidence) ON entries TO kiln_app;

-- Old seals stay as they are. With evidence, the text begins with 64 characters, and a customer's number never does.
CREATE OR REPLACE FUNCTION seal(e entries, before bytea) RETURNS bytea LANGUAGE sql IMMUTABLE
    RETURN sha256(before || convert_to(
        coalesce(e.evidence || E'\n', '') ||
        e.customer || E'\n' || e.case_no || E'\n' || e.number || E'\n' ||
        (extract(epoch FROM e.at) * 1000000)::bigint || E'\n' || e.person || E'\n' || e.what, 'UTF8'));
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
                    for number, at, person, what, mark in cases.entries(conn, int(case[0])):
                        print(f"{number:>3}  {at:%H:%M:%S}  {person:8} {what}{f'  [{mark[:12]}]' if mark else ''}")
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

:::solution kilnvault/cases.py
```python
"""What people do with the vault. Each function runs in one transaction, and may run more than once."""

import uuid

import psycopg


class OnlyKeeper(Exception):
    """An open case always has somebody who's responsible for it."""


def open_case(conn: psycopg.Connection, title: str, keepers: list[str]) -> int:
    number = conn.execute(
        """INSERT INTO cases (customer, case_no, title)
           SELECT me(), coalesce(max(case_no), 0) + 1, %s FROM cases RETURNING case_no""",
        [title],
    ).fetchone()[0]
    for person in keepers:
        conn.execute("INSERT INTO keepers VALUES (me(), %s, %s)", [number, person])
    return number


def add_entry(
    conn: psycopg.Connection, case_no: int, person: str, what: str, key: uuid.UUID, evidence: str | None = None
) -> int:
    """The number of the entry. With a key that has been here before, it's the number from back then."""
    new = conn.execute(
        """INSERT INTO entries (customer, case_no, key, person, what, evidence)
           VALUES (me(), %s, %s, %s, %s, %s) RETURNING number""",
        [case_no, key, person, what, evidence],
    ).fetchone()
    return (new or conn.execute("SELECT number FROM entries WHERE key = %s", [key]).fetchone())[0]


def region(conn: psycopg.Connection) -> str:
    return conn.execute("SELECT region FROM customers").fetchone()[0]


def leave_case(conn: psycopg.Connection, case_no: int, person: str) -> None:
    """Needs SERIALIZABLE: two people who leave at the same moment each see the other one still there."""
    others = conn.execute(
        "SELECT count(*) FROM keepers WHERE case_no = %s AND person <> %s", [case_no, person]
    ).fetchone()[0]
    if not others:
        raise OnlyKeeper(f"{person} is the only keeper of case {case_no}")
    conn.execute("DELETE FROM keepers WHERE case_no = %s AND person = %s", [case_no, person])


def overview(conn: psycopg.Connection) -> list[tuple]:
    return conn.execute("SELECT case_no, title, open, entries FROM overview ORDER BY case_no").fetchall()


def entries(conn: psycopg.Connection, case_no: int) -> list[tuple]:
    return conn.execute(
        "SELECT number, at, person, what, evidence FROM entries WHERE case_no = %s ORDER BY number", [case_no]
    ).fetchall()
```
:::

:::solution kilnvault/check.py
```python
"""Did we keep our promises? This reads everything from the database and trusts nothing that's calculated there."""

import hashlib
import json
from contextlib import closing
from datetime import datetime, timedelta, timezone

import psycopg

from .db import ADMIN
from .evidence import Damaged, Evidence

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def seal(
    before: bytes, customer: int, case_no: int, number: int, at: datetime, person: str, what: str, evidence: str | None
) -> bytes:
    """The same as seal() in the database, written a second time."""
    micros = (at - EPOCH) // timedelta(microseconds=1)
    first = f"{evidence}\n" if evidence else ""
    return hashlib.sha256(
        before + f"{first}{customer}\n{case_no}\n{number}\n{micros}\n{person}\n{what}".encode()
    ).digest()


def chains(conn: psycopg.Connection) -> list[str]:
    """Each case: 1, 2, 3 without a gap, and each entry sealed together with the one before."""
    bad = []
    ends = {
        (c, n): (last, head) for c, n, last, head in conn.execute("SELECT customer, case_no, last, head FROM cases")
    }
    now: dict[tuple, tuple] = dict.fromkeys(ends, (0, b""))
    for customer, case_no, number, at, person, what, evidence, stored in conn.execute(
        "SELECT customer, case_no, number, at, person, what, evidence, hash FROM entries ORDER BY customer, case_no, number"
    ):
        place, (last, head) = f"customer {customer}, case {case_no}, entry {number}", now[customer, case_no]
        if number != last + 1:
            bad.append(f"{place}: comes after entry {last}")
        elif stored != seal(head, customer, case_no, number, at, person, what, evidence):
            bad.append(f"{place}: doesn't fit its seal")
        now[customer, case_no] = number, stored
    bad += [
        f"customer {c}, case {n}: ends at entry {now[c, n][0]}, and should end at {ends[c, n][0]}"
        for c, n in ends
        if now[c, n] != ends[c, n]
    ]
    bad += [
        f"customer {c}, case {n}: open, and nobody keeps it"
        for c, n in conn.execute(
            "SELECT customer, case_no FROM cases WHERE open AND NOT EXISTS (SELECT FROM keepers k WHERE (k.customer, k.case_no) = (cases.customer, cases.case_no))"
        )
    ]
    return bad


def promises(conn: psycopg.Connection, history: list[dict]) -> list[str]:
    """What the people were told, against what's there. `from` and `to` are the moments of the question and of the answer."""
    bad = []
    there = {
        (customer, str(key)): (case_no, number)
        for customer, key, case_no, number in conn.execute("SELECT customer, key, case_no, number FROM entries")
    }
    texts: dict[tuple, int] = {}
    for customer, what in conn.execute("SELECT customer, what FROM entries"):
        texts[customer, what] = texts.get((customer, what), 0) + 1
    adds = [op for op in history if op["op"] == "add"]
    for op in adds:
        name, found = f"{op['what']!r} of customer {op['customer']}", there.get((op["customer"], op["key"]))
        if op["result"] == "ok" and found != (op["case"], op["number"]):
            bad.append(f"lost: {name} was confirmed as entry {op['number']} of case {op['case']}, and there is {found}")
        if texts.get((op["customer"], op["what"]), 0) > 1:
            bad.append(f"twice: {name}")
    by_case: dict[tuple, list[dict]] = {}
    for op in history:
        if op["result"] == "ok":
            by_case.setdefault((op["customer"], op["case"]), []).append(op)
    for ops in by_case.values():
        ended, newest = sorted((op for op in ops if op["op"] == "add"), key=lambda op: op["to"]), 0
        for op in sorted(ops, key=lambda op: op["from"]):
            while ended and ended[0]["to"] < op["from"]:  # confirmed before this one was even asked
                newest = max(newest, ended.pop(0)["number"])
            if op["number"] < newest or op["op"] == "add" and op["number"] == newest:
                word = "old answer" if op["op"] == "read" else "wrong order"
                bad.append(
                    f"{word}: customer {op['customer']}, case {op['case']}: {op['number']}, after {newest} was confirmed"
                )
    return bad


def files(conn: psycopg.Connection, evidence: Evidence) -> list[str]:
    """Is every file there that an entry speaks of, and is it still the same?"""
    bad = []
    for region, customer, case_no, number, mark in conn.execute(
        """SELECT region, customer, case_no, number, evidence FROM entries JOIN customers USING (customer)
           WHERE evidence IS NOT NULL"""
    ):
        try:
            evidence.fetch(region, customer, mark)
        except (KeyError, Damaged) as err:
            word = "damaged" if isinstance(err, Damaged) else "missing"
            bad.append(f"customer {customer}, case {case_no}, entry {number}: its file is {word}")
    return bad


def main(file: str = "") -> bool:
    history = [json.loads(line) for line in open(file, encoding="utf-8")] if file else []
    with psycopg.connect(ADMIN) as conn:
        with closing(Evidence()) as evidence:
            bad = chains(conn) + promises(conn, history) + files(conn, evidence)
        entries, cases = conn.execute("SELECT (SELECT count(*) FROM entries), (SELECT count(*) FROM cases)").fetchone()
    print("\n".join(bad[:10] + ([f"... and {len(bad) - 10} more"] if len(bad) > 10 else [])) or "all promises kept")
    results = [op["result"] for op in history]
    told = f", and {results.count('ok'):,} confirmed and {results.count('unknown')} unknown answers" if file else ""
    print(f"looked at {entries:,} entries in {cases:,} cases{told}")
    return bool(bad)
```
:::

:::solution kilnvault/demo.py
```python
"""Two customers, and a case for each."""

import uuid
from contextlib import closing

import psycopg

from . import cases
from .db import ADMIN, Vault
from .evidence import Evidence, hand_in

CUSTOMERS = {1: ("Northwind Clinic", ["ines", "tomas"]), 2: ("Harbor Bank", ["ines", "wren"])}


def demo() -> None:
    with psycopg.connect(ADMIN) as conn:
        for number, (name, people) in CUSTOMERS.items():
            conn.execute(
                "INSERT INTO customers (customer, name) VALUES (%s, %s) ON CONFLICT DO NOTHING", [number, name]
            )
            for person in people:
                conn.execute("INSERT INTO people VALUES (%s, %s) ON CONFLICT DO NOTHING", [number, person])
    vault = Vault()
    for customer, title, entries in (
        (
            1,
            "Ransom note on the x-ray computer",
            [("ines", "Took the computer off the network"), ("tomas", "Saved the memory, 32 GB")],
        ),
        (2, "Payment to an unknown account", [("wren", "Asked the other bank to stop it")]),
    ):
        with vault.customer(customer) as conn:
            case = cases.open_case(conn, title, CUSTOMERS[customer][1])
            for person, what in entries:
                cases.add_entry(conn, case, person, what, uuid.uuid4())
    with closing(Evidence()) as files:
        hand_in(vault, files, 1, 1, "ines", "The ransom note", b"Pay 3 coins, or the x-rays are gone", uuid.uuid4())
    vault.close()
```
:::

:::solution kilnvault/evidence.py
```python
"""The files: memory images, logs, letters. They're in MongoDB, each in the region of its customer."""

import hashlib
import os
import time

import pymongo
from bson import Binary, MaxKey, MinKey
from pymongo import errors
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from . import cases
from .db import Vault
from .servers import Box, compose, wait_for

ROUTER = os.environ.get("KILN_EVIDENCE", "mongodb://127.0.0.1:27040")
REGIONS = {"eu": ["eu1", "eu2", "eu3"], "us": ["us1", "us2", "us3"]}
BOXES = {name: Box(name) for names in REGIONS.values() for name in names}
PORTS = {name: 27041 + n for n, name in enumerate([*BOXES, "map"])}
SAFE = WriteConcern(w="majority", wtimeout=3000)


class Damaged(Exception):
    """What came back isn't what was handed in."""


class Evidence:
    def __init__(self, url: str = ROUTER, safe: WriteConcern = SAFE) -> None:
        self.client = pymongo.MongoClient(url, serverSelectionTimeoutMS=3000, socketTimeoutMS=5000)
        self.files = self.client.vault.get_collection(
            "evidence", write_concern=safe, read_concern=ReadConcern("majority")
        )

    def store(self, region: str, customer: int, data: bytes, patience: float = 20) -> str:
        """Returns the fingerprint. The same file twice has the same name, so storing it again changes nothing."""
        mark, end = hashlib.sha256(data).hexdigest(), time.monotonic() + patience
        while True:
            try:
                self.files.update_one(
                    {"_id": f"{customer}:{mark}", "region": region},
                    {"$setOnInsert": {"customer": customer, "size": len(data), "data": Binary(data)}},
                    upsert=True,
                )
                return mark
            except errors.PyMongoError:
                if time.monotonic() > end:
                    raise
                time.sleep(0.2)

    def fetch(self, region: str, customer: int, mark: str) -> bytes:
        found = self.files.find_one({"_id": f"{customer}:{mark}", "region": region})
        if not found:
            raise KeyError(mark)
        if hashlib.sha256(found["data"]).hexdigest() != mark:
            raise Damaged(mark)
        return bytes(found["data"])

    def close(self) -> None:
        self.client.close()


def hand_in(
    vault: Vault, files: Evidence, customer: int, case_no: int, person: str, what: str, data: bytes, key
) -> int:
    """First the file and then the entry. If we die in between, there's a file that nobody knows, and never an entry without its file."""
    mark = files.store(vault.run(customer, cases.region), customer, data)
    return vault.run(customer, cases.add_entry, case_no, person, what, key, mark)


def direct(name: str) -> pymongo.MongoClient:
    """A connection to one server, past the router."""
    return pymongo.MongoClient(
        f"mongodb://127.0.0.1:{PORTS[name]}", directConnection=True, serverSelectionTimeoutMS=2000
    )


def leader(region: str) -> str:
    """Who's the primary of this region? If two say so, the one with the later term is right."""
    found = {}
    for name in REGIONS[region]:
        try:
            with direct(name) as client:
                hello = client.admin.command("hello")
                if hello["isWritablePrimary"]:
                    found[hello["electionId"]] = name
        except errors.PyMongoError:
            pass
    return found[max(found)] if found else ""


def new() -> None:
    """Two regions with three servers each, a map that says what's where, and a router that reads the map."""
    names = [*BOXES, "map", "router"]
    compose("rm", "-sfv", *names)
    compose("up", "-d", *names)
    settings = {"electionTimeoutMillis": 2000, "heartbeatIntervalMillis": 500}
    for group, members in {"map": ["map"], **REGIONS}.items():
        config = {"_id": group, "members": [{"_id": n, "host": f"{name}-back:27017"} for n, name in enumerate(members)]}
        config["settings"] = settings
        if group == "map":
            config["configsvr"] = True
        begin(members[0], config)
    with pymongo.MongoClient(ROUTER, serverSelectionTimeoutMS=60000) as client:
        for region, members in REGIONS.items():
            client.admin.command("addShard", f"{region}/" + ",".join(f"{name}-back:27017" for name in members))
            client.admin.command("addShardToZone", region, zone=region)
            low, high = ({"region": region, "_id": end} for end in (MinKey(), MaxKey()))
            client.admin.command("updateZoneKeyRange", "vault.evidence", min=low, max=high, zone=region)
        # The region comes first in the key. So we can say where each region has to be, and the router knows whom to ask
        client.admin.command("shardCollection", "vault.evidence", key={"region": 1, "_id": 1})


def begin(name: str, config: dict) -> None:
    """Tell a new server who belongs to its group, and wait until the group has a primary."""

    def ready() -> bool:
        with direct(name) as client:
            try:
                client.admin.command("replSetInitiate", config)
            except errors.OperationFailure as err:
                if err.code != 23:  # it knows already
                    raise
            return bool(client.admin.command("hello").get("primary"))

    wait_for(ready)
```
:::

:::solution kilnvault/servers.py
```python
"""The servers, and what can happen to them."""

import subprocess
import tempfile
import time
from pathlib import Path

import psycopg
from pymongo.errors import PyMongoError

PORTS = {"a": 5541, "b": 5542, "c": 5543}


def docker(*args: str) -> str:
    done = subprocess.run(["docker", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    if done.returncode:
        raise RuntimeError(done.stdout.strip())
    return done.stdout


class Box:
    """A machine, whatever runs on it."""

    def __init__(self, name: str) -> None:
        self.name, self.box = name, f"kiln-{name}-1"

    def running(self) -> bool:
        return docker("inspect", "-f", "{{.State.Running}}", self.box).strip() == "true"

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


class Server(Box):
    """One of the three with PostgreSQL."""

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
        except (psycopg.Error, PyMongoError, StopIteration):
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


def compose(*args: str) -> None:
    done = subprocess.run(
        ["docker", "compose", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False
    )
    if done.returncode:
        raise RuntimeError(done.stdout.strip())


def new() -> None:
    """Throw all three away, and the shelf too, and begin again. a is the primary."""
    compose("rm", "-sfv", *SERVERS)
    docker("volume", "rm", "-f", "kiln_shelf")
    compose("up", "-d", *SERVERS)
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

:::solution kilnvault/work.py
```python
"""Many people at once, and a record of everything they were told."""

import json
import random
import threading
import time
import uuid

from pymongo.errors import PyMongoError

from . import cases
from .db import Unknown, Vault
from .evidence import Evidence, hand_in


class History:
    def __init__(self) -> None:
        self.lines: list[dict] = []

    def note(self, op: str, customer: int, case: int, act, **more) -> None:
        """Do it, and write down when it was asked, when it was answered, and what."""
        line = {"op": op, "customer": customer, "case": case, **more, "from": time.monotonic()}
        try:
            line |= {"number": act(), "result": "ok"}
        except (Unknown, PyMongoError):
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
    files: Evidence | None = None,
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
            (lambda: hand_in(vault, files, customer, case, "ines", what, dice.randbytes(200), key))
            if files
            else lambda: vault.run(customer, cases.add_entry, case, "ines", what, key),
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
    files: Evidence | None = None,
) -> History:
    """`during` runs in the meantime. That's the place for accidents."""
    history, stop = History(), threading.Event()
    threads = [
        threading.Thread(
            target=person, args=(vault, history, n, stop, customers, each, read, reading, files), daemon=True
        )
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

:::solution tests/test_evidence.py
```python
import time
import unittest
import uuid

import psycopg
from pymongo.errors import PyMongoError

from kilnvault import cases, evidence, servers
from kilnvault.check import chains, files, promises
from kilnvault.db import ADMIN
from kilnvault.evidence import BOXES, Damaged, Evidence, direct, hand_in, leader
from kilnvault.work import work
from lab.start import fresh


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not servers.healthy():
            servers.new()
        evidence.new()

    def setUp(self) -> None:
        self.vault, self.files = fresh(), Evidence()  # customers 1 and 3 are in the eu, and 2 is in the us
        self.addCleanup(self.vault.close)
        self.addCleanup(self.files.close)

    def test_the_same_file_twice_is_there_once(self):
        marks = {self.files.store("eu", 1, b"abc") for _ in range(3)}
        self.assertEqual(len(marks), 1)
        self.assertEqual(self.files.fetch("eu", 1, marks.pop()), b"abc")

    def test_a_file_belongs_to_one_customer(self):
        mark = self.files.store("eu", 1, b"only for 1")
        with self.assertRaises(KeyError):
            self.files.fetch("eu", 3, mark)

    def test_each_region_keeps_its_own(self):
        mark = self.files.store("us", 2, b"stays in the us")
        time.sleep(0.5)
        for name in BOXES:
            with self.subTest(name), direct(name) as client:
                there = client.vault.evidence.count_documents({"_id": f"2:{mark}"})
                self.assertEqual(there, 1 if name.startswith("us") else 0)

    def test_a_changed_file_is_noticed(self):
        number = hand_in(self.vault, self.files, 1, 1, "ines", "a letter", b"the letter", uuid.uuid4())
        mark = self.vault.run(1, cases.entries, 1)[number - 1][4]
        self.files.files.update_one({"_id": f"1:{mark}", "region": "eu"}, {"$set": {"data": b"another letter"}})
        with self.assertRaises(Damaged):
            self.files.fetch("eu", 1, mark)
        with psycopg.connect(ADMIN) as conn:
            self.assertEqual(files(conn, self.files), ["customer 1, case 1, entry 1: its file is damaged"])

    def test_a_region_that_is_out_does_not_stop_the_other(self):
        names = ["us1", "us2"]
        for name in names:
            BOXES[name].kill()
        try:
            self.assertTrue(self.files.store("eu", 1, b"still works"))
            with self.assertRaises(PyMongoError):
                self.files.store("us", 2, b"can't be kept safe", patience=1)
        finally:
            for name in names:
                BOXES[name].start()
            servers.wait_for(lambda: leader("us"))
        self.assertTrue(self.files.store("us", 2, b"can't be kept safe"))

    def test_people_work_on_when_the_primary_of_a_region_is_cut_off(self):
        def accident() -> None:
            time.sleep(1)
            first = leader("eu")
            BOXES[first].cut()
            time.sleep(6)
            BOXES[first].join()

        history = work(self.vault, 10, during=accident, files=self.files)
        with psycopg.connect(ADMIN) as conn:
            self.assertEqual(chains(conn) + promises(conn, history.lines) + files(conn, self.files), [])
        late = [
            line for line in history.lines if line["op"] == "add" and line["result"] == "ok" and line["customer"] == 1
        ]
        self.assertGreater(len(late), 10)
```
:::

:::solution lab/rollback.py
```python
"""The primary of a region is cut off, and somebody still writes to it. What was confirmed, and is it there later? python -m lab.rollback"""

import time

from pymongo import errors
from pymongo.write_concern import WriteConcern

from kilnvault import evidence
from kilnvault.servers import wait_for


def try_it(name: str, safe: WriteConcern) -> None:
    evidence.new()
    first = evidence.leader("eu")
    with evidence.direct(first) as client:
        client.lab.notes.insert_one({"_id": 0})
        notes, told, refused = client.lab.get_collection("notes", write_concern=safe), [], ""
        evidence.BOXES[first].cut()
        start = time.monotonic()
        while time.monotonic() - start < 6:
            try:
                notes.insert_one({"_id": len(told) + 1})
                told.append(len(told) + 1)
            except errors.PyMongoError as err:
                refused = refused or f"after {time.monotonic() - start:.1f} s: {str(err).split(',')[0]}"
                time.sleep(0.1)
    wait_for(lambda: evidence.leader("eu") not in ("", first))
    evidence.BOXES[first].join()
    second = evidence.leader("eu")
    time.sleep(5)
    with evidence.direct(second) as client:
        there = client.lab.notes.count_documents({"_id": {"$gt": 0}})
    print(f"{name:10} {len(told):>6,} confirmed, {len(told) - there:>6,} of them gone. First refusal {refused}")


try_it("w: 1", WriteConcern(w=1))
try_it("majority", WriteConcern(w="majority", wtimeout=1000))
```
:::

:::solution lab/start.py
```python
"""A clean vault with a few customers, for the experiments."""

import psycopg

from kilnvault import cases
from kilnvault.db import ADMIN, Vault, build, wipe


def fresh(customers: int = 3, each: int = 2) -> Vault:
    wipe()
    build()
    with psycopg.connect(ADMIN) as conn:
        for customer in range(1, customers + 1):
            conn.execute(
                "INSERT INTO customers VALUES (%s, %s, %s)",
                [customer, f"customer {customer}", "us" if customer == 2 else "eu"],
            )
            conn.execute("INSERT INTO people VALUES (%s, 'ines'), (%s, 'wren')", [customer, customer])
    vault = Vault()
    for customer in range(1, customers + 1):
        for _ in range(each):
            vault.run(customer, cases.open_case, "a case", ["ines", "wren"])
    return vault
```
:::

## Self-check

> [!CHECK]
> - What does `w: 1` promise, and when does it turn out to be too little?
> - Which four problems go away when a file is named after its content?
> - Why does the shard key begin with the region?
> - Why is the file stored before the entry, and not after it?

## Checkpoint

Eleven servers, two databases, five promises. One by one, each part has passed its test. In F4.7 everything breaks at once.
