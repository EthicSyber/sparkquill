---
title: "F3.6: Two thousand lives"
group: "Level 3: Engine (peatbed)"
summary: Put documents and indexes on top of keys and values, compare them with MongoDB, and let a simulation look for accidents that nobody would think of.
decks: [nosql]
labs: [bash-basics]
tags: [nosql, mongodb, python]
---
## What you'll build

In level 1 you used documents and indexes. Now you see that they're nothing but keys:

```text
$ python -m peatbed data find runs '{}' state team
$ python -m peatbed data insert runs '{"_id": "R-1", "state": "open", "team": "oslo"}'
$ python -m peatbed data insert runs '{"_id": "R-2", "state": "closed", "team": "oslo"}'
$ python -m peatbed data find runs '{"state": "open"}'
{"_id": "R-1", "state": "open", "team": "oslo"}
$ python -m peatbed data scan | tr '\000-\010' '.'
d.runs...R-1.. {"_id": "R-1", "state": "open", "team": "oslo"}
d.runs...R-2.. {"_id": "R-2", "state": "closed", "team": "oslo"}
i.runs...state...closed...R-2..
i.runs...state...open...R-1..
i.runs...team...oslo...R-1..
i.runs...team...oslo...R-2..
m.runs.. ["state", "team"]
```

(The first line sets up two indexes. The last one shows what's really stored, with a dot for each unprintable byte.) Four lines begin with `i`. Those are the indexes. They have no value. The key says it all.

Then comes the last question of this level: is all of it **right**? A simulation gives the store 2,000 short lives. In each of them, the power goes or the disk fails, four times:

```text
$ python -m lab.simulate
2,000 lives, 8,000 accidents, 316,186 changes, 0 went wrong (12 s)
```

## What you'll learn

- Writing values so that their bytes are in order
- An index that can't be wrong, because it's in the same write
- **Simulation**: thousands of accidents from a number, repeatable
- To find out how good your test is

## Step 1: bytes in order

In F3.4, `runs/12` came before `runs/7`. For an index over numbers, that won't do. `{"n": {"$gt": 7}}` should be one range of keys. So every value is written in such a way that comparing the bytes means comparing the values:

```python
def encode(value: Value) -> bytes:
    match value:
        case None:
            return NOTHING
        case bool():  # before the numbers, because for Python, True is one
            return TRUTH + bytes([value])
        case int() | float():
            if not -(1 << 1023) < value < 1 << 1023 or float(value) != value:
                raise Refused(f"{value} can't be stored exactly")
            bits = int.from_bytes(struct.pack(">d", value + 0.0))
            # The sign is the first bit. Turn it over, and for negative numbers all the others too.
            bits ^= (1 << 64) - 1 if bits >> 63 else 1 << 63
            return NUMBER + bits.to_bytes(8)
        case str():
            return TEXT + value.encode().replace(b"\x00", b"\x00\xff") + b"\x00\x00"
    raise Refused(f"{type(value).__name__} can't be used here")
```

The first byte is the kind: nothing, numbers, text, false and true. That's the order MongoDB has, too. Text is easy, since UTF-8 is in the right order already. It only needs an end that comes before every letter, or else `a` with an `_id` behind it could land between `ab` and `ac`.

A number is stored as a float with eight bytes. They're nearly in order by themselves. Only the sign is the wrong way round, and for negative numbers, everything is. Two flips repair that.

And some things are refused. `2**53 + 1` can't be stored exactly in a float, and NaN isn't in any order, not even in Python's.

## Step 2: a document and its entries

```python
def entries(self, document: Document) -> set[bytes]:
    id = encode(document["_id"])
    return {self.lists + encode(path) + encode(field(document, path)) + id for path in self.indexes}
```
```python
def change(self, id: Value, work: Callable[[Document | None], Document | None]) -> None:
    """Give `work` the document, and store what it returns. The indexes change in the same write."""
    key = self.home + encode(id)

    def step(attempt: Attempt) -> None:
        data = attempt.get(key)
        old = None if data is None else json.loads(data)
        before = set() if old is None else self.entries(old)
        new = work(old)
        if new is not None and encode(new.get("_id")) != encode(id):
            raise Refused("a document can't change its _id")
        now = set() if new is None else self.entries(new)
        for entry in before - now:
            attempt.delete(entry)
        for entry in now - before:
            attempt.put(entry, b"")
        if new is not None:
            attempt.put(key, json.dumps(new, allow_nan=False).encode())
        elif old is not None:
            attempt.delete(key)

    self.store.together(step)
```

When a document changes, old entries go and new ones come. All of that is **one** record in the log. So there's no moment when an index says something else than its documents. That's what the list of changes from F3.1 was for.

`together` takes care of two people who change the same document, as `with_transaction` does in MongoDB.

To find something, the conditions become a range of bytes, and the range is read from an index:

```python
def find(self, filter: dict) -> Iterator[Document]:
    """All conditions have to be true. The whole answer comes from one moment."""
    limits = {path: bounds(condition) for path, condition in filter.items()}
    view, path = self.store.view(), self.plan(filter)
    if path is None:
        found = (data for _, data in view.scan(self.home, after(self.home)))
    else:
        start, (low, high) = self.lists + encode(path), limits[path]
        keys = (key for key, _ in view.scan(start + low, start + high))
        found = (view.get(self.home + id_in(key[len(start) :])) for key in keys)
    for data in found:
        document = json.loads(data)
        if all(low <= place(field(document, path)) < high for path, (low, high) in limits.items()):
            yield document
```

Both come from the same view, the entries and the documents. Otherwise an entry could lead to a document that has changed a moment ago.

And every document is checked against **all** conditions, even if it came from the right index. So an index can only make things faster. It can't make them wrong.

## Step 3: ask MongoDB

You know the trick from F3.5. The same 500 documents, the same 3,000 random questions:

```text
$ python -m lab.mongo
3,000 questions, 61,361 documents found, 0 answers are different
```

At first, 74 were different. `{"x": {"$gt": False}}` should find `True`, and here, false and true had been two kinds of values, like numbers and text. Nobody asks that often. But whoever does would have waited a long time for an explanation.

## Step 4: a life from a number

Now to the accidents. In F3.1, the power went while single keys were written. By now, there's much more going on: tables, merges, levels, views, indexes. Any accident at any moment has to end well.

```python
def life(seed: int) -> tuple[str, int]:
    """One store, four power cuts or broken disks. Returns what's wrong, or nothing, and how often it wrote."""
    dice, disk, count = random.Random(seed), Pretend(), 0
    true: dict[int, dict] = {}  # what has to be there
    for _ in range(4):
        possible = [true]  # after an accident, one of these has to be there: `true`, or a change on its way
        disk.fuse, disk.fails = dice.randrange(1, 300), dice.random() < 0.3
        try:
            base = Store(disk, room=dice.choice([200, 1000, 20_000]))
            runs = Documents(base, "runs", ("state",))
            views: list[tuple] = []
            for _ in range(dice.randrange(200)):
                after = dict(true)
                id = dice.randrange(30)
                if dice.random() < 0.3:
                    after.pop(id, None)
                    possible = [true, after]
                    runs.delete(id)
                else:
                    after[id] = {"_id": id, "state": dice.choice(STATES), "n": count}
                    possible = [true, after]
                    runs.put(after[id])
                true, possible, count = after, [after], count + 1
                if dice.random() < 0.1:
                    views.append((base.view(), dict(base.scan())))
                    view, then = dice.choice(views)
                    if dict(view.scan()) != then:
                        return "a view has changed", count
                if dice.random() < 0.1 and (wrong := look(runs, [true])):
                    return wrong, count
            raise PowerCut
```

A seed decides everything: which documents are written, how large the memory is, at which step the accident comes, whether it's a power cut or a broken disk, and what's left on the disk afterwards. After each accident, the store is opened, and everything is compared with a simple dictionary. The last change may be there or not. Everything before it has to be.

Everything happens in one process with one thread, and no real disk. That's why 8,000 accidents take seconds. And that's why each of them can be repeated: if seed 1207 finds something, then it finds it again, tomorrow and on your colleague's computer. You can add a `print` and run it again. With real servers, as in F2.6, you'd have to wait for luck.

This is called **deterministic simulation testing**. FoundationDB made it famous. They wrote the simulation before the database.

## Break it: the hole

This simulation has found a real mistake in the store that you've built in five lessons. It's a rare one, and it has a history.

When `fsync` fails, what has happened to the data? On some systems, the operating system gives up on it, says so **once**, and forgets that anything was wrong. If you read the file now, you still get the data, from memory. If you sync again, that works, because there's nothing left to do. And the disk doesn't have it. PostgreSQL found out in 2018, after twenty years. It's been known as *fsyncgate* since then.

peatbed does the right thing at first: after an error, it stops. Somebody opens it again. It reads the log, sees whole records with the right checksums, and goes on. Then the power goes, and there are holes in the log where everything looked fine.

As soon as the pretend disk could do that as well, 13 of 2,000 lives ended badly. The cure is not to trust what was read. When opening, everything from the log is written once more, into a new table:

```python
def recover(self) -> None:
    """Read the log from the beginning. If the end is torn, cut it off: nobody was told that it's there.

    Then everything goes into a table. After an error, reading may show what was never written to the disk."""
    name, whole = self.state.log, 0
    if name in self.disk.names():
        data = self.disk.read(name)
        for body, whole in frames(data):
            self.written = self.synced = self.written + 1
            self.memory.add(self.written, list(unpack(body)))
        if whole < len(data):
            self.disk.cut(name, whole)
    self.file = self.disk.append(name)
    self.file.sync()
    self.disk.sync()
    if whole:
        self.flush()
        self.untidy = True
```

All tests from F3.1 to F3.5 had passed. They weren't wrong. The pretend disk was too friendly.

## Step 5: who tests the test?

"0 went wrong" can have two reasons. So here are nine mistakes, planted one after the other. Each is a line that's easy to forget. How many lives does it take until one of them is found?

```text
$ python -m lab.simulate mistakes
the log isn't synced                    1 lives   after an accident, documents are wrong
a table isn't synced                    1 lives   after an accident, Damaged
the folder isn't synced                 1 lives   after an accident, KeyError
checksums aren't checked               50 lives   after an accident, ValueError
deletions go in every merge             2 lives   after an accident, documents are wrong
the index comes in a second write       1 lives   after an accident, an index is wrong
the old log goes too early              2 lives   after an accident, documents are wrong
after an error, it just goes on         7 lives   after an accident, documents are wrong
opening trusts what it reads           43 lives   after an accident, documents are wrong
```

All nine are found, most of them at once. The last one is the hole from above. And look at the checksums: it takes fifty lives, since the end of a file has to be torn in just the right way. A test with ten accidents would have told you that they're not needed.

> [!TIP]
> Keep this list with the project, and add to it. Whenever a mistake gets past the simulation, first make the simulation find it, and only then repair it.

What it doesn't test: threads. All of this runs in one, so mistakes between two threads stay hidden. For those, there are the tests with crowds in F3.3 and F3.4, and they depend on luck. It also believes that a real disk is no meaner than the pretend one. That's exactly where the last surprise came from.

```text
$ python -m unittest 2>&1 | tail -3
Ran 32 tests in 4.067s

OK
```

## Practice

**1.** An index over two fields, `state` and `n`, for "open runs, newest first". What does an entry look like, and which questions can it answer?

:::answer
Name, then the value of `state`, then the value of `n`, then the `_id`. All entries with the same state are together, and among them, `n` is in order. So it answers "open, `n` greater than 7" with one range, and "open" alone, too. For `n` alone, it's useless. That's the rule from F1.4, equality first and range last, and now you can see it in the bytes. For newest first, read the range backwards, or flip all bits of `n`.
:::

**2.** Find `R-1` in this store with `python -m peatbed data serve` running on the same folder. Why is that a bad idea?

:::answer
Two programs would use one folder (practice 3 in F3.2). And the server puts eight bytes with a time in front of each value, and the documents don't. Each would take the other's values for damaged ones. If you want both in one store, give each its own prefix, and let the server hide the keys that aren't its own.
:::

**3.** Fields with lists: `{"tags": ["phishing", "oslo"]}`. Until now, an index over `tags` refuses them. What would have to change?

:::answer
`entries` returns one entry for each element of the list. That's what MongoDB calls a multikey index. Then one document can turn up twice in a range, so `find` must remember which ones it had. And with two conditions, `{"$gte": 5, "$lt": 7}`, each of them may be true for a **different** element. Then only one of the two may be used for the range. You saw that in F1.1 from the other side: that's why `$elemMatch` exists.
:::

## The files

`lab/mongo.py` needs `pip install pymongo`, and MongoDB from `compose.yml`.

:::solution compose.yml
```yaml
services: # the real ones, to compare with
  redis:
    image: redis:8
    command: redis-server --port 6471 --appendonly yes --appendfsync always
    ports: ["127.0.0.1:6471:6471"]
    healthcheck: { test: redis-cli -p 6471 ping, interval: 1s, retries: 30 }
  mongo:
    image: mongo:8
    ports: ["127.0.0.1:27033:27017"]
    healthcheck: { test: "mongosh --quiet --eval 'db.hello().ok'", interval: 2s, retries: 30 }
```
:::

:::solution peatbed/__main__.py
```python
"""python -m peatbed FOLDER COMMAND

put KEY VALUE    get KEY    delete KEY    count    scan [PREFIX]
serve [PORT]     speak the language of Redis

A folder with documents, not to be mixed with the keys above:
insert NAME JSON...    find NAME [FILTER] [INDEX...]
"""

import asyncio
import json
import sys

from .disk import Disk
from .documents import Documents, stored_indexes
from .server import serve
from .store import Store
from .view import after


def main(folder: str = "", command: str = "", *args: str) -> None:
    if not command:
        sys.exit(__doc__)
    store = Store(Disk(folder))
    match command, *(arg.encode() for arg in args):
        case ["put", key, value]:
            store.put(key, value)
        case ["get", key]:
            value = store.get(key)
            print("(nothing)" if value is None else value.decode(errors="replace"))
        case ["delete", key]:
            store.delete(key)
        case ["scan", *prefix]:
            start = prefix[0] if prefix else b""
            for key, value in store.scan(start, after(start)):
                print(key.decode(errors="replace"), value.decode(errors="replace"))
        case ["serve", *port]:
            at = int(port[0]) if port else 6470
            print(f"listening on 127.0.0.1:{at}", flush=True)
            asyncio.run(serve(store, at))
        case ["insert", name, *documents]:
            for document in documents:
                Documents(store, name.decode(), stored_indexes(store, name.decode())).put(json.loads(document))
        case ["find", name, *rest]:
            wanted = tuple(path.decode() for path in rest[1:]) or stored_indexes(store, name.decode())
            for document in Documents(store, name.decode(), wanted).find(json.loads(rest[0]) if rest else {}):
                print(json.dumps(document))
        case ["count"]:
            print(sum(1 for _ in store.scan()))
        case _:
            sys.exit(__doc__)


try:
    main(*sys.argv[1:])
except KeyboardInterrupt:
    pass
```
:::

:::solution peatbed/documents.py
```python
"""Documents with indexes, on top of keys and values.

d NAME ID              ->  the document as JSON
i NAME FIELD VALUE ID  ->  nothing. The key says it all.
"""

import json
from collections.abc import Callable, Iterator

from . import order
from .order import Refused, Value, encode
from .store import Attempt, Store
from .view import after

type Document = dict
END = b"\xff"  # behind a value: after everything that begins with it
OPERATORS = ("$gt", "$gte", "$lt", "$lte")


def field(document: Document, path: str) -> object:
    """owner.team looks into the document in `owner`. What isn't there is None."""
    value: object = document
    for name in path.split("."):
        value = value.get(name) if isinstance(value, dict) else None
    return value


def bounds(condition: Value | dict) -> tuple[bytes, bytes]:
    """Between which two encoded values has a value to be? The first is included, the second isn't."""
    if not isinstance(condition, dict):
        return encode(condition), encode(condition) + END
    if not condition or not set(condition) <= set(OPERATORS):
        raise Refused(f"only {', '.join(OPERATORS)} are possible here")
    kinds = {encode(value)[:1] for value in condition.values()}
    if len(kinds) > 1:
        return b"\xff", b"\xff"  # more than a number and less than a text? There's nothing like that.
    kind = kinds.pop()
    low, high = kind, after(kind)
    for operator, value in condition.items():
        place = encode(value) + (b"" if operator in ("$gte", "$lt") else END)
        low, high = (max(low, place), high) if operator in ("$gt", "$gte") else (low, min(high, place))
    return low, high


def stored_indexes(store: Store, name: str) -> tuple[str, ...]:
    return tuple(json.loads(store.get(b"m" + encode(name)) or b"[]"))


class Documents:
    def __init__(self, store: Store, name: str, indexes: tuple[str, ...] = ()):
        if "\x00" in name + "".join(indexes):
            raise Refused("a name with a zero in it")
        self.store, self.name, self.indexes = store, name, indexes
        self.home, self.lists = b"d" + encode(name), b"i" + encode(name)
        self.build()

    def build(self) -> None:
        """If the indexes aren't those that were there last time, make them again. Nobody else may write meanwhile."""
        about, wanted = b"m" + encode(self.name), json.dumps(sorted(self.indexes)).encode()
        if self.store.get(about) == wanted:
            return
        self.store.write([(about, None), *((key, None) for key, _ in self.store.scan(self.lists, after(self.lists)))])
        for _, data in self.store.scan(self.home, after(self.home)):
            document = json.loads(data)
            self.store.write([(key, b"") for key in self.entries(document)])
        self.store.put(about, wanted)  # last. If the power goes before, everything is done once more.

    def entries(self, document: Document) -> set[bytes]:
        id = encode(document["_id"])
        return {self.lists + encode(path) + encode(field(document, path)) + id for path in self.indexes}

    def get(self, id: Value) -> Document | None:
        data = self.store.get(self.home + encode(id))
        return None if data is None else json.loads(data)

    def change(self, id: Value, work: Callable[[Document | None], Document | None]) -> None:
        """Give `work` the document, and store what it returns. The indexes change in the same write."""
        key = self.home + encode(id)

        def step(attempt: Attempt) -> None:
            data = attempt.get(key)
            old = None if data is None else json.loads(data)
            before = set() if old is None else self.entries(old)
            new = work(old)
            if new is not None and encode(new.get("_id")) != encode(id):
                raise Refused("a document can't change its _id")
            now = set() if new is None else self.entries(new)
            for entry in before - now:
                attempt.delete(entry)
            for entry in now - before:
                attempt.put(entry, b"")
            if new is not None:
                attempt.put(key, json.dumps(new, allow_nan=False).encode())
            elif old is not None:
                attempt.delete(key)

        self.store.together(step)

    def put(self, document: Document) -> None:
        if "_id" not in document:
            raise Refused("a document needs an _id")
        self.change(document["_id"], lambda _: document)

    def delete(self, id: Value) -> None:
        self.change(id, lambda _: None)

    def plan(self, filter: dict) -> str | None:
        """Which index to use: best one with a single value, else one with a range, else none."""
        useful = [path for path in self.indexes if path in filter]
        return min(useful, key=lambda path: isinstance(filter[path], dict), default=None)

    def find(self, filter: dict) -> Iterator[Document]:
        """All conditions have to be true. The whole answer comes from one moment."""
        limits = {path: bounds(condition) for path, condition in filter.items()}
        view, path = self.store.view(), self.plan(filter)
        if path is None:
            found = (data for _, data in view.scan(self.home, after(self.home)))
        else:
            start, (low, high) = self.lists + encode(path), limits[path]
            keys = (key for key, _ in view.scan(start + low, start + high))
            found = (view.get(self.home + id_in(key[len(start) :])) for key in keys)
        for data in found:
            document = json.loads(data)
            if all(low <= place(field(document, path)) < high for path, (low, high) in limits.items()):
                yield document


def place(value: object) -> bytes:
    """Lists and documents aren't equal to any single value, and not less or more either."""
    return b"\xfe" if isinstance(value, (list, dict)) else encode(value)


def id_in(entry: bytes) -> bytes:
    """An entry is a value and an _id. Skip the value."""
    match entry[:1]:
        case order.NUMBER:
            return entry[9:]
        case order.TEXT:
            return entry[entry.index(b"\x00\x00") + 2 :]
        case order.TRUTH:
            return entry[2:]
    return entry[1:]
```
:::

:::solution peatbed/order.py
```python
"""Values as bytes that sort like the values: nothing, numbers, text, then no and yes. MongoDB has the same order."""

import struct

NOTHING, NUMBER, TEXT, TRUTH = b"\x01", b"\x02", b"\x03", b"\x04"

type Value = None | bool | int | float | str


class Refused(Exception):
    """You can't store that, and the text says why."""


def encode(value: Value) -> bytes:
    match value:
        case None:
            return NOTHING
        case bool():  # before the numbers, because for Python, True is one
            return TRUTH + bytes([value])
        case int() | float():
            if not -(1 << 1023) < value < 1 << 1023 or float(value) != value:
                raise Refused(f"{value} can't be stored exactly")
            bits = int.from_bytes(struct.pack(">d", value + 0.0))
            # The sign is the first bit. Turn it over, and for negative numbers all the others too.
            bits ^= (1 << 64) - 1 if bits >> 63 else 1 << 63
            return NUMBER + bits.to_bytes(8)
        case str():
            return TEXT + value.encode().replace(b"\x00", b"\x00\xff") + b"\x00\x00"
    raise Refused(f"{type(value).__name__} can't be used here")
```
:::

:::solution peatbed/pretend.py
```python
"""A disk in memory that can lose its power. For tests: it's as mean as real disks are, but on request."""

import random


class PowerCut(Exception):
    pass


class Inode:
    """What's in a file, and how much of it is safe."""

    def __init__(self):
        self.data, self.safe = bytearray(), 0
        self.holes: list[tuple[int, int]] = []


class Writer:
    def __init__(self, inode: Inode, disk: "Pretend"):
        self.inode, self.disk = inode, disk

    def write(self, data: bytes) -> None:
        self.disk.burn()
        self.inode.data += data

    def sync(self) -> None:
        """If this fails, some systems give up on the data, and say so only once. Reading still shows it, from memory."""
        try:
            self.disk.burn()
        except OSError:
            self.inode.holes.append((self.inode.safe, len(self.inode.data)))
            raise
        self.inode.safe = len(self.inode.data)

    def close(self) -> None:
        pass


class Reader:
    def __init__(self, inode: Inode):
        self.inode, self.size = inode, len(inode.data)

    def read(self, at: int, size: int) -> bytes:
        return bytes(self.inode.data[at : at + size])


class Pretend:
    def __init__(self, files: dict[str, bytes] | None = None):
        self.now: dict[str, Inode] = {}
        for name, data in (files or {}).items():
            self.now[name] = Inode()
            self.now[name].data += data
            self.now[name].safe = len(data)
        self.fuse = 0  # after so many steps, the power goes. 0 is never.
        self.fails = False  # then it's not the power: the disk reports an error, once
        self.safe = dict(self.now)  # the folder as it's on the disk
        self.waiting: list[dict[str, Inode | None]] = []  # changes to the folder that aren't settled

    def names(self) -> list[str]:
        return sorted(self.now)

    def read(self, name: str) -> bytes:
        return bytes(self.now[name].data)

    def append(self, name: str) -> Writer:
        if name not in self.now:
            self.change({name: Inode()})
        return Writer(self.now[name], self)

    def burn(self) -> None:
        if self.fuse:
            self.fuse -= 1
            if not self.fuse:
                raise OSError(5, "Input/output error") if self.fails else PowerCut

    def cut(self, name: str, size: int) -> None:
        self.burn()
        inode = self.now[name]
        del inode.data[size:]
        inode.safe = size

    def open(self, name: str) -> Reader:
        return Reader(self.now[name])

    def rename(self, old: str, new: str) -> None:
        self.change({old: None, new: self.now[old]})

    def remove(self, name: str) -> None:
        self.change({name: None})

    def change(self, what: dict[str, Inode | None]) -> None:
        """One step in the folder. After a crash, it has happened completely or not at all."""
        self.burn()
        self.waiting.append(what)
        self.apply(self.now, what)

    @staticmethod
    def apply(folder: dict[str, Inode], what: dict[str, Inode | None]) -> None:
        for name, inode in what.items():
            if inode is None:
                folder.pop(name, None)
            else:
                folder[name] = inode

    def sync(self) -> None:
        self.burn()
        self.safe, self.waiting = dict(self.now), []

    def crash(self, dice: random.Random) -> "Pretend":
        """The power is gone. Returns the disk as you find it afterwards."""
        folder = dict(self.safe)
        for what in self.waiting:
            if dice.random() < 0.5:  # in any order: nobody promised that the first one is written first
                self.apply(folder, what)
        return Pretend({name: self.left_of(inode, dice) for name, inode in folder.items()})

    @staticmethod
    def left_of(inode: Inode, dice: random.Random) -> bytes:
        """What was synced is there. Of the rest, a part is there, and that part may be full of zeros."""
        data = bytearray(inode.data)
        for start, end in inode.holes:
            data[start:end] = bytes(end - start)
        rest = bytes(data[inode.safe :])
        rest = rest[: dice.randint(0, len(rest))]
        if rest and dice.random() < 0.5:
            good = dice.randint(0, len(rest))
            rest = rest[:good] + bytes(len(rest) - good)
        return bytes(data[: inode.safe]) + rest
```
:::

:::solution peatbed/store.py
```python
"""Keys and values that survive a power cut. The newest are in memory, all others in sorted files.

Level 0 has the tables as they came from memory. They overlap, so all of them may have to be asked. On each level
below, every key can only be in one table, and each level is ten times larger than the one above.
"""

import threading
from collections.abc import Callable, Iterator

from .disk import Disk
from .log import Change, frame, frames, pack, unpack
from .memory import Memory
from .merge import merge, pieces
from .state import load
from .table import Table, write_table
from .view import View

ROOM = 1 << 20  # bytes of changes in memory, before they become a table
CROWD = 4  # tables on level 0, before they're merged into level 1


class Broken(Exception):
    """The disk has failed. What's in memory may be more than what's on the disk, so nothing goes on from here."""


class Attempt:
    """Reads from a view, and remembers what it has seen. Writes nothing yet."""

    def __init__(self, view: View):
        self.view, self.seen, self.changes = view, {}, {}

    def get(self, key: bytes) -> bytes | None:
        if key in self.changes:
            return self.changes[key]
        value = self.seen[key] = self.view.get(key)
        return value

    def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[tuple[bytes, bytes]]:
        """The view, with our own changes. What others add to this range meanwhile isn't noticed."""
        ours = sorted(change for change in self.changes.items() if change[0] >= start and (not end or change[0] < end))
        return ((key, value) for key, value in merge([ours, self.view.scan(start, end)]) if value is not None)

    def put(self, key: bytes, value: bytes) -> None:
        self.changes[key] = value

    def delete(self, key: bytes) -> None:
        self.changes[key] = None


class Store:
    def __init__(self, disk: Disk, room: int = ROOM):
        self.disk, self.room = disk, room
        self.writing, self.syncing = threading.Lock(), threading.Lock()
        self.written = self.synced = 0  # how many changes are in the file, and how many of them are safe
        self.broken = self.untidy = False
        self.state = load(disk)
        self.levels = [[Table(disk, name) for name in level] for level in self.state.levels]
        self.tidying, self.turn = threading.Lock(), {}
        self.memory = Memory()
        self.recover()

    def recover(self) -> None:
        """Read the log from the beginning. If the end is torn, cut it off: nobody was told that it's there.

        Then everything goes into a table. After an error, reading may show what was never written to the disk."""
        name, whole = self.state.log, 0
        if name in self.disk.names():
            data = self.disk.read(name)
            for body, whole in frames(data):
                self.written = self.synced = self.written + 1
                self.memory.add(self.written, list(unpack(body)))
            if whole < len(data):
                self.disk.cut(name, whole)
        self.file = self.disk.append(name)
        self.file.sync()
        self.disk.sync()
        if whole:
            self.flush()
            self.untidy = True

    def view(self) -> View:
        with self.writing:
            return View(self.written, self.memory, self.levels)

    def get(self, key: bytes) -> bytes | None:
        return self.view().get(key)

    def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[tuple[bytes, bytes]]:
        return self.view().scan(start, end)

    def put(self, key: bytes, value: bytes) -> None:
        self.write([(key, value)])

    def delete(self, key: bytes) -> None:
        self.write([(key, None)])

    def write(self, changes: list[Change], expected: dict[bytes, bytes | None] | None = None) -> bool:
        """All of them or none. When this comes back, they're safe.

        With `expected`, nothing is written unless these keys still have these values. Then the answer is False."""
        if not self.add(changes, expected):
            return False
        self.settle()
        while self.untidy and self.tidy():  # whoever fills the memory tidies up. The others go on.
            pass
        return True

    def add(self, changes: list[Change], expected: dict[bytes, bytes | None] | None = None) -> bool:
        """The first half of a write. Everybody can see the changes, but a power cut can still take them back."""
        record = frame(pack(changes))
        with self.writing:
            self.check()
            now = View(self.written, self.memory, self.levels)
            if expected and any(now.get(key) != value for key, value in expected.items()):
                return False
            self.tried(self.file.write, record)
            self.memory.add(self.written + 1, changes)
            self.written += 1
            if self.memory.size > self.room:
                with self.syncing:
                    self.tried(self.flush)
                    self.untidy = True
        return True

    def settle(self) -> None:
        """The second half. When this comes back, everything is safe that was added before."""
        added = self.written
        with self.syncing:
            if self.synced < added:  # else somebody's sync has taken ours along
                self.check()
                upto = self.written
                self.tried(self.file.sync)
                self.synced = upto

    def flush(self) -> None:
        """Memory becomes a table, and a new log begins. Until the state is saved, nothing has happened."""
        old, table = self.state.log, self.state.new_name("table")
        write_table(self.disk, table, self.memory.scan())
        self.state.log = self.state.new_name("log")
        file = self.disk.append(self.state.log)
        self.state.levels[0].insert(0, table)
        self.state.save(self.disk)
        self.levels = [[Table(self.disk, table), *self.levels[0]], *self.levels[1:]]
        self.memory = Memory()
        self.file.close()
        self.file, self.synced = file, self.written
        self.disk.remove(old)

    def job(self) -> tuple[int, list[Table], list[Table]] | None:
        """What to merge next: tables from one level, and those on the next one that have some of the same keys."""
        for n, level in enumerate(self.levels):
            if n == 0:
                chosen = level if len(level) >= CROWD else []
            elif sum(table.file.size for table in level) > CROWD * self.room * 10 ** (n - 1):
                turn = self.turn.get(n, 0) % len(level)  # one after the other, so that every key has its turn
                chosen, self.turn[n] = [level[turn]], turn + 1
            else:
                chosen = []
            if chosen:
                first, last = min(table.first for table in chosen), max(table.last for table in chosen)
                below = self.levels[n + 1] if n + 1 < len(self.levels) else []
                return n, chosen, [table for table in below if table.first <= last and first <= table.last]
        return None

    def tidy(self) -> bool:
        """Do one merge. Reading and writing go on meanwhile. False if there's nothing to do."""
        with self.tidying:
            self.untidy = False
            job = self.job()
            if not job:
                return False
            self.untidy = True
            self.check()
            self.tried(self.merge_into_next, *job)
            return True

    def merge_into_next(self, n: int, chosen: list[Table], below: list[Table]) -> None:
        old = [*chosen, *below]
        deepest = n + 2 >= len(self.levels)  # nothing older is left below, so a deletion has done its work
        made = []
        for piece in pieces(merge(old), 2 * self.room, keep_deleted=not deepest):
            with self.writing:
                name = self.state.new_name("table")
            write_table(self.disk, name, piece)
            made.append(Table(self.disk, name))
        with self.writing:
            levels = [[table for table in level if table not in old] for level in self.levels]
            if n + 1 == len(levels):
                levels.append([])
            levels[n + 1] = sorted([*levels[n + 1], *made], key=lambda table: table.first)
            self.state.levels = [[table.name for table in level] for level in levels]
            self.state.save(self.disk)
            self.levels = levels
        for table in old:
            self.disk.remove(table.name)

    def tried(self, action, *args) -> None:
        try:
            action(*args)
        except OSError as error:
            self.broken = True
            raise Broken(str(error)) from error

    def check(self) -> None:
        if self.broken:
            raise Broken("open the store again")

    def together[T](self, work: Callable[[Attempt], T]) -> T:
        """Read, think and write as if nobody else were there. `work` may run more than once."""
        while True:
            attempt = Attempt(self.view())
            result = work(attempt)
            if not attempt.changes or self.write(list(attempt.changes.items()), attempt.seen):
                return result

    def everything(self) -> dict[bytes, bytes]:
        return dict(self.scan())

    def close(self) -> None:
        self.file.close()
```
:::

:::solution tests/test_documents.py
```python
import random
import threading
import unittest

from peatbed.documents import Documents
from peatbed.order import Refused, encode
from peatbed.pretend import Pretend
from peatbed.store import Store

VALUES = [
    None,
    False,
    True,
    -1e300,
    -7,
    -0.5,
    0,
    0.25,
    3,
    3.5,
    1e300,
    "",
    "\x00",
    "a",
    "a\x00",
    "a\x00b",
    "aa",
    "b",
    "é",
]


class Order(unittest.TestCase):
    def test_bytes_sort_like_values(self):
        dice = random.Random(1)
        numbers = [
            dice.choice([dice.randrange(-9, 9), dice.uniform(-1e9, 1e9), dice.random() ** 90]) for _ in range(900)
        ]
        self.assertEqual(sorted(numbers, key=encode), sorted(numbers))
        texts = ["".join(dice.choices("\x00\x01ab\xffé\N{FIRE}", k=dice.randrange(5))) for _ in range(900)]
        self.assertEqual(sorted(texts, key=encode), sorted(texts))
        self.assertEqual(encode(0.0), encode(-0.0))
        self.assertEqual(encode(2), encode(2.0))

    def test_what_has_no_place(self):
        for value in (float("nan"), float("inf"), 2**53 + 1, 10**400, [], {}, b"a"):
            self.assertRaises(Refused, encode, value)


class Finding(unittest.TestCase):
    def setUp(self):
        self.store = Store(Pretend(), room=3000)

    def test_with_and_without_an_index_it_is_the_same(self):
        dice, indexed = random.Random(2), Documents(self.store, "a", ("x", "in.y"))
        plain = Documents(self.store, "b")
        for _ in range(1500):
            id = dice.randrange(200)
            if dice.random() < 0.2:
                indexed.delete(id)
                plain.delete(id)
            else:
                document = {"_id": id, "x": dice.choice(VALUES), "in": {"y": dice.choice(VALUES)}}
                document.pop(dice.choice(["x", "in", "none"]), None)
                indexed.put(document)
                plain.put(document)
        for _ in range(300):
            filter = {}
            for path in dice.choice([["x"], ["in.y"], ["x", "in.y"]]):
                ways = [dice.choice(VALUES), {dice.choice(["$gt", "$gte"]): dice.choice(VALUES)}]
                ways.append({"$gte": dice.choice(VALUES), "$lt": dice.choice(VALUES)})
                filter[path] = dice.choice(ways)
            found = sorted(indexed.find(filter), key=lambda document: document["_id"])
            self.assertEqual(found, list(plain.find(filter)), filter)
            self.assertIsNotNone(indexed.plan(filter))
        entries = sum(1 for _ in self.store.scan(b"i", b"j"))
        self.assertEqual(entries, 2 * sum(1 for _ in plain.find({})))

    def test_two_people_change_one_document(self):
        runs = Documents(self.store, "runs", ("count",))
        runs.put({"_id": "R-1", "count": 0})

        def work() -> None:
            for _ in range(50):
                runs.change("R-1", lambda run: run | {"count": run["count"] + 1})

        crowd = [threading.Thread(target=work) for _ in range(4)]
        [thread.start() for thread in crowd]
        [thread.join() for thread in crowd]
        self.assertEqual(list(runs.find({"count": {"$gt": 0}})), [{"_id": "R-1", "count": 200}])

    def test_a_new_index_is_filled_and_an_old_one_goes(self):
        Documents(self.store, "a", ("x",)).put({"_id": 1, "x": 5, "y": 6})
        again = Documents(self.store, "a", ("y",))
        self.assertEqual(list(again.find({"y": 6})), [{"_id": 1, "x": 5, "y": 6}])
        self.assertEqual(sum(1 for _ in self.store.scan(b"i", b"j")), 1)

    def test_what_is_refused(self):
        runs = Documents(self.store, "runs", ("tags",))
        for wrong in ({"x": 1}, {"_id": [1]}, {"_id": 1, "tags": ["a"]}):
            self.assertRaises(Refused, runs.put, wrong)
        self.assertRaises(Refused, list, runs.find({"x": {"$regex": "a"}}))
        self.assertEqual(list(runs.find({})), [])
```
:::

:::solution lab/mongo.py
```python
"""The same documents and questions for MongoDB and peatbed.  pip install pymongo; python -m lab.mongo"""

import random

from pymongo import MongoClient

from peatbed.documents import Documents
from peatbed.pretend import Pretend
from peatbed.store import Store

VALUES = [None, False, True, -7, -0.5, 0, 1, 3, 3.5, "", "0", "a", "a\x00", "aa", "b", "é"]

dice, database = random.Random(1), MongoClient("mongodb://127.0.0.1:27033").peatbed
database.runs.drop()
runs = Documents(Store(Pretend(), room=50_000), "runs", ("x",))
for id in range(500):
    document = {"_id": id, "x": dice.choice(VALUES), "y": {"z": dice.choice(VALUES)}}
    document.pop(dice.choice(["x", "y", "none", "none"]), None)
    runs.put(document)
    database.runs.insert_one(document)


def condition():
    if dice.random() < 0.4:
        return dice.choice(VALUES)
    count = dice.choice([1, 2])
    return {operator: dice.choice(VALUES) for operator in dice.sample(["$gt", "$gte", "$lt", "$lte"], count)}


different = found = 0
for _ in range(3000):
    filter = {path: condition() for path in dice.sample(["x", "y.z"], dice.choice([1, 2]))}
    theirs = list(database.runs.find(filter).sort("_id"))
    ours = sorted(runs.find(filter), key=lambda document: document["_id"])
    found += len(ours)
    if ours != theirs:
        different += 1
        if different < 6:
            print(f"{filter}: MongoDB {[one['_id'] for one in theirs][:9]}, peatbed {[one['_id'] for one in ours][:9]}")
print(f"3,000 questions, {found:,} documents found, {different} answers are different")
database.runs.drop()
```
:::

:::solution lab/simulate.py
```python
"""Thousands of short lives, each with its own accidents, from a seed.  python -m lab.simulate [SEEDS | mistakes]"""

import multiprocessing
import random
import sys
import time

from peatbed import log, state, store
from peatbed.documents import Documents
from peatbed.pretend import PowerCut, Pretend, Writer
from peatbed.store import Broken, Store

STATES = ("open", "closed", "waiting", None)


def life(seed: int) -> tuple[str, int]:
    """One store, four power cuts or broken disks. Returns what's wrong, or nothing, and how often it wrote."""
    dice, disk, count = random.Random(seed), Pretend(), 0
    true: dict[int, dict] = {}  # what has to be there
    for _ in range(4):
        possible = [true]  # after an accident, one of these has to be there: `true`, or a change on its way
        disk.fuse, disk.fails = dice.randrange(1, 300), dice.random() < 0.3
        try:
            base = Store(disk, room=dice.choice([200, 1000, 20_000]))
            runs = Documents(base, "runs", ("state",))
            views: list[tuple] = []
            for _ in range(dice.randrange(200)):
                after = dict(true)
                id = dice.randrange(30)
                if dice.random() < 0.3:
                    after.pop(id, None)
                    possible = [true, after]
                    runs.delete(id)
                else:
                    after[id] = {"_id": id, "state": dice.choice(STATES), "n": count}
                    possible = [true, after]
                    runs.put(after[id])
                true, possible, count = after, [after], count + 1
                if dice.random() < 0.1:
                    views.append((base.view(), dict(base.scan())))
                    view, then = dice.choice(views)
                    if dict(view.scan()) != then:
                        return "a view has changed", count
                if dice.random() < 0.1 and (wrong := look(runs, [true])):
                    return wrong, count
            raise PowerCut
        except PowerCut:
            disk = disk.crash(dice)
        except (Broken, OSError):  # the disk is still there, and so is everything that the operating system knows
            disk.fuse = 0
        except Exception as error:
            return f"{type(error).__name__}: {error}", count
        disk.fails = False
        try:
            runs = Documents(Store(disk, room=1000), "runs", ("state",))
            if wrong := look(runs, possible):
                return f"after an accident, {wrong}", count
        except Exception as error:
            return f"after an accident, {type(error).__name__}: {error}", count
        true = {document["_id"]: document for document in runs.find({})}
    return "", count


def look(runs: Documents, possible: list[dict[int, dict]]) -> str:
    found = {document["_id"]: document for document in runs.find({})}
    if found not in possible:
        return "documents are wrong"
    for name in STATES:
        by_index = sorted(document["_id"] for document in runs.find({"state": name}))
        if by_index != sorted(id for id, document in found.items() if document["state"] == name):
            return "an index is wrong"
    return ""


def plant(mistake: str) -> None:
    match mistake:
        case "the log isn't synced":
            Store.settle = lambda self: None
        case "a table isn't synced":
            real = store.write_table

            def careless(disk, name, changes) -> None:
                sync, Writer.sync = Writer.sync, lambda self: None
                try:
                    real(disk, name, changes)
                finally:
                    Writer.sync = sync

            store.write_table = careless
        case "the folder isn't synced":
            Pretend.sync = lambda self: None
        case "checksums aren't checked":
            log.crc32 = store.frames.__globals__["crc32"] = lambda _: 0
        case "deletions go in every merge":
            pieces = store.pieces
            store.pieces = lambda changes, size, keep_deleted: pieces(changes, size, False)
        case "the index comes in a second write":

            def twice(self: Store, work) -> None:
                attempt = store.Attempt(self.view())
                work(attempt)
                for one in sorted(attempt.changes.items()):
                    self.write([one])

            Store.together = twice
        case "the old log goes too early":
            save = state.State.save

            def early(self: state.State, disk) -> None:
                for name in disk.names():
                    if name.endswith(".log") and name != self.log:
                        disk.remove(name)
                save(self, disk)

            state.State.save = early
        case "opening trusts what it reads":
            recover = Store.recover

            def trusting(self: Store) -> None:
                self.flush = lambda: None
                recover(self)
                del self.flush

            Store.recover = trusting
        case "after an error, it just goes on":
            Store.check = lambda self: None

            def go_on(self: Store, action, *args) -> None:
                try:
                    action(*args)
                except OSError:
                    pass

            Store.tried = go_on


MISTAKES = [
    "the log isn't synced",
    "a table isn't synced",
    "the folder isn't synced",
    "checksums aren't checked",
    "deletions go in every merge",
    "the index comes in a second write",
    "the old log goes too early",
    "after an error, it just goes on",
    "opening trusts what it reads",
]


def hunt(mistake: str) -> str:
    plant(mistake)
    for seed in range(3000):
        wrong, _ = life(seed)
        if wrong:
            return f"{mistake:<36}{seed + 1:>5} lives   {wrong.split(':')[0]}"
    return f"{mistake:<36}{'-':>5}         not found"


if __name__ == "__main__":
    with multiprocessing.Pool(maxtasksperchild=1 if sys.argv[1:] == ["mistakes"] else None) as pool:
        if sys.argv[1:] == ["mistakes"]:
            print(*pool.imap(hunt, MISTAKES, chunksize=1), sep="\n")
        else:
            seeds, begin = int(sys.argv[1]) if sys.argv[1:] else 2000, time.perf_counter()
            results = list(pool.imap(life, range(seeds), chunksize=20))
            for seed, (wrong, _) in enumerate(results):
                if wrong:
                    print(f"seed {seed}: {wrong}")
            writes, bad = sum(count for _, count in results), sum(bool(wrong) for wrong, _ in results)
            print(f"{seeds:,} lives, {4 * seeds:,} accidents, {writes:,} changes, {bad} went wrong", end="")
            print(f" ({time.perf_counter() - begin:.0f} s)")
```
:::

Not needed any more: `lab/hello.py`, `lab/race.py`, `lab/twins.py`.

## Self-check

> [!CHECK]
> - Why must a text have an end, before the `_id` comes?
> - Why can an index in peatbed never disagree with its documents?
> - What makes a simulation repeatable?
> - What does it tell you if a planted mistake isn't found?

## Checkpoint

That's level 3. In about 1,300 lines, you have a database: a log, sorted files, levels, views, a server, documents with indexes. And there's a program that has tried to break it eight thousand times.

All of this was one computer. In [level 4](/tracks/nosql-full-scale) there are six, in two regions, and each of them has the same kind of files inside as yours. Now the question is no longer whether a change is on the disk, but **on whose**.
