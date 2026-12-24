---
title: "F3.2: Files that never change"
group: "Level 3: Engine (peatbed)"
summary: Move the data out of memory into sorted files, find any key with one read from the disk, and switch from old files to new ones in a single step.
decks: [nosql]
labs: [bash-basics, linux-processes]
tags: [nosql, python]
---
## What you'll build

A log has two problems. Everything must fit into memory, and every start reads the whole history. Here are half a million keys, first with the program from F3.1, and then with this lesson's:

```text
$ python -m lab.start
            files      open      memory      one key
only a log      1      0.42 s      192 MB             1 µs
with tables    52      0.02 s       20 MB           429 µs
```

It opens at once, and needs a tenth of the memory. The price is in the last column: one key now takes much longer. Files are slower than a dictionary, and there are many of them. F3.3 takes care of that.

## What you'll learn

- **Sorted tables**: files that are written once and never changed
- To find a key in a file without reading all of it
- To switch between two states in one step
- To clean up after a crash

## Step 1: the plan

A log is easy to write and hard to search. A sorted file is easy to search and hard to write, because a new key would have to go in the middle. So you use both, one after the other:

```text
        write
          |
          v
   log (disk) + memory
          |
          |  memory is full
          v
   table 9   table 6   table 4 ...
   (new)               (old)
```

New changes go to the log, and into memory. When there's one megabyte in memory, it's sorted, written as a **table**, and never touched again. Then the log isn't needed any more, and a new one begins.

This is the first half of an **LSM tree**, a log-structured merge tree. The word "merge" comes in the next lesson.

Reading goes from new to old. The first one who knows the key is right:

```python
def get(self, key: bytes) -> bytes | None:
    """The newest change wins: first memory, then the tables, from new to old."""
    fresh, tables = self.fresh, self.tables
    if key in fresh:
        return fresh[key]
    for table in tables:
        if change := table.find(key):
            return change[1]
    return None
```

A deletion is a change like any other. It has to be written into the table, too. If it were just left out, then you'd find the old value in an older table.

## Step 2: a file for searching

A table has blocks of about four kilobytes, and at the end an index with the first key of each block:

```python
"""A file of keys in order. It's written once and never changed.

    block, block, ... block, index, end

Each block has about 4 KB of changes. The index has the first key of each block, and where it is.
The end says where the index is.
```

```python
def __init__(self, disk: Disk, name: str):
    self.name, self.file = name, disk.open(name)
    at, size, mark = END.unpack(self.file.read(self.file.size - END.size, END.size))
    if mark != MARK:
        raise Damaged(f"{name} isn't a table")
    self.firsts, places = zip(*unpack(self.body(at, size)), strict=True)
    self.places = [PLACE.unpack(place) for place in places]

def body(self, at: int, size: int) -> bytes:
    for body, _ in frames(self.file.read(at, size)):
        return body
    raise Damaged(f"{self.name}, block at {at}")

def find(self, key: bytes) -> Change | None:
    """The change to this key, if there's one in here. Reads one block."""
    n = bisect_right(self.firsts, key) - 1
    if n >= 0:
        for change in unpack(self.body(*self.places[n])):
            if change[0] == key:
                return change
    return None
```

The index is read once and stays in memory. A table of a megabyte has about 250 blocks, so that's 250 keys. To find one, `bisect` finds the only block where it could be, and that's read from the disk. One read, not two hundred and fifty.

Why four kilobytes? That's what a disk reads at least, anyway. With larger blocks, the index gets smaller, and each read gets slower. Real databases let you choose, and use 4 to 64.

The index is at the **end** because you only know it at the end. And the end of the file says where it begins. That's how you can write a table from front to back, in one go.

The checksum from F3.1 is around each block. If something's wrong, `Damaged` says where. A torn log is normal. A damaged table isn't, because it was synced before anybody used it.

## Step 3: one thing that changes

Now there are many files that never change, and that's wonderful. Nobody has to lock anything for reading. But somebody has to know **which files count**. This is the only thing that changes, so it gets a file of its own:

```python
@dataclass
class State:
    log: str = "000001.log"
    tables: list[str] = field(default_factory=list)  # the newest first
    last: int = 1  # the highest number that a file has had
```

```text
$ ls data
000002.table
000004.table
000006.table
000007.log
state
$ tail -c +9 data/state; echo
{"log": "000007.log", "tables": ["000006.table", "000004.table", "000002.table"], "last": 7}
```

## Break it: replace a small file

How do you replace this file? Let's try three ways, with 2,000 power cuts each:

```text
$ python -m lab.replace
in place            420 old one    819 new one    761 ruined
rename            1,402 old one     20 new one    578 ruined
sync and rename   1,812 old one    188 new one      0 ruined
```

**In place**: cut it to zero, write the new content. If the power goes in between, there's neither the old one nor the new one. This file says which files count, so everything is lost, with all tables still on the disk.

**Rename** is better known: write another file, and then give it the name. The operating system does that in one step. But look at the third column. The name was on the disk before the content was. After the power cut, there's a file with the right name and nothing in it, or half of it.

**Sync and rename** is the only one that never ends in ruins. It's always the old one or the new one:

```python
def save(self, disk: Disk) -> None:
    """First the names of the files that it speaks of. Then another file, and only when that's safe, the switch."""
    disk.sync()
    file = disk.append(NAME + ".new")
    file.write(frame(json.dumps(asdict(self)).encode()))
    file.sync()
    file.close()
    disk.rename(NAME + ".new", NAME)
```

The very first line is needed, too. The state speaks of a table that has just been written. Its name has to be on the disk before the state is, or else the state speaks of a file that nobody can find.

> [!TIP]
> You can use these five lines everywhere: for settings, for a saved game, for anything small that must not break. Editors do it like this. Many programs forget the sync.

## Step 4: from memory to a table

```python
def flush(self) -> None:
    """Memory becomes a table, and a new log begins. Until the state is saved, nothing has happened."""
    old, table = self.state.log, self.state.new_name("table")
    write_table(self.disk, table, sorted(self.fresh.items()))
    self.state.log = self.state.new_name("log")
    file = self.disk.append(self.state.log)
    self.state.tables.insert(0, table)
    self.state.save(self.disk)
    self.tables = [Table(self.disk, table), *self.tables]
    self.fresh, self.size = {}, 0
    self.file.close()
    self.file, self.synced = file, self.written
    self.disk.remove(old)
```

Read it with a finger on the line `save`. If the power goes anywhere **before** it, the old state counts, and the old log is still there. The new files are garbage. If it goes **after** it, the new state counts, and the old log is garbage. There's no third case.

And who takes the garbage away? Whoever opens the store next:

```python
def load(disk: Disk) -> State:
    """What was saved last. Files that it doesn't know were left behind by a crash, and go."""
    names, state = disk.names(), State()
    if NAME in names:
        for body, _ in frames(disk.read(NAME)):
            state = State(**json.loads(body))
            break
        else:
            raise Damaged(NAME)
    for name in names:
        if name not in (NAME, state.log, *state.tables):
            disk.remove(name)
    return state
```

Everything that the state doesn't know was left behind. You don't need a list of what was going on during the crash. This is a good way to think about it: don't repair, just begin from a state that's known to be right.

A state that's damaged must stop the program. If it began with an empty one in that case, it would throw away all tables in the next line.

```text
$ python -m unittest 2>&1 | tail -3
Ran 11 tests in 0.912s

OK
```

The test with the power cuts is the same as before, but now memory is full after sixty bytes. So nearly every second accident hits a `flush`.

## Practice

**1.** What happens if the program is killed exactly between `save` and `remove(old)`?

:::answer
The new state counts. It names the new table and the new, empty log. The old log is still in the folder, but the state doesn't know it, so `load` removes it. Nothing is lost, because everything from the old log is in the table. If `load` read all logs that it finds, it would add old changes on top of newer ones.
:::

**2.** Somebody deletes a million keys. How does the size of the folder change?

:::answer
It **grows**. Each deletion is one more change that's written. The old values are still in their tables. The space comes back when tables are merged, and that's the next lesson. Cassandra behaves in the same way, and it surprises everybody once, usually when the disk is already full.
:::

**3.** Two programs open the same folder. What happens, and how do you prevent it?

:::solution
Both have their own memory and their own state. The second one that saves wins, and removes the files that it doesn't know. So don't let it happen. A lock on a file does it, and the operating system gives it back when the program ends, however it ends:

```python
import fcntl

class Disk:
    def __init__(self, folder: str | Path):
        ...
        self.lock = open(self.folder / ".lock", "w")
        fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)  # BlockingIOError if somebody has it
```

`names()` has to leave out `.lock` then, or `load` would remove it.
:::

## The files

The log has another name now, so begin with an empty folder.

:::solution peatbed/disk.py
```python
"""The only file that touches the real disk. Tests put another one in its place, which can lose its power."""

import os
import sys
from pathlib import Path


def settle(fd: int) -> None:
    """Come back when the disk really has it."""
    if sys.platform == "darwin":  # on a Mac, fsync() only hands it to the drive, which has a memory of its own
        import fcntl

        fcntl.fcntl(fd, fcntl.F_FULLFSYNC)
    else:
        os.fsync(fd)


class Writer:
    """A file that only grows."""

    def __init__(self, path: Path):
        self.file = open(path, "ab")

    def write(self, data: bytes) -> None:
        """Give it to the operating system. It survives the end of this program, but not a power cut."""
        self.file.write(data)
        self.file.flush()

    def sync(self) -> None:
        settle(self.file.fileno())

    def close(self) -> None:
        self.file.close()


class Reader:
    """A file that's finished. Can be read by many threads, and goes on working when the name is removed."""

    def __init__(self, path: Path):
        self.fd = os.open(path, os.O_RDONLY)
        self.size = os.fstat(self.fd).st_size

    def read(self, at: int, size: int) -> bytes:
        return os.pread(self.fd, size, at)

    def __del__(self) -> None:
        os.close(self.fd)


class Disk:
    def __init__(self, folder: str | Path):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def names(self) -> list[str]:
        return sorted(path.name for path in self.folder.iterdir())

    def read(self, name: str) -> bytes:
        return (self.folder / name).read_bytes()

    def append(self, name: str) -> Writer:
        return Writer(self.folder / name)

    def open(self, name: str) -> Reader:
        return Reader(self.folder / name)

    def rename(self, old: str, new: str) -> None:
        """If there's a file called `new`, it's replaced in one step."""
        os.replace(self.folder / old, self.folder / new)

    def remove(self, name: str) -> None:
        (self.folder / name).unlink()

    def cut(self, name: str, size: int) -> None:
        """Keep the first `size` bytes."""
        with open(self.folder / name, "r+b") as file:
            file.truncate(size)
            settle(file.fileno())

    def sync(self) -> None:
        """New names are written down in the folder, and the folder has to be settled like a file."""
        fd = os.open(self.folder, os.O_RDONLY)
        try:
            settle(fd)
        finally:
            os.close(fd)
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


class Writer:
    def __init__(self, inode: Inode, disk: "Pretend"):
        self.inode, self.disk = inode, disk

    def write(self, data: bytes) -> None:
        self.disk.burn()
        self.inode.data += data

    def sync(self) -> None:
        self.disk.burn()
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
                raise PowerCut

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
        rest = bytes(inode.data[inode.safe :])
        rest = rest[: dice.randint(0, len(rest))]
        if rest and dice.random() < 0.5:
            good = dice.randint(0, len(rest))
            rest = rest[:good] + bytes(len(rest) - good)
        return bytes(inode.data[: inode.safe]) + rest
```
:::

:::solution peatbed/state.py
```python
"""Which files count. This is the only thing that ever changes, and it changes in one step."""

import json
from dataclasses import asdict, dataclass, field

from .disk import Disk
from .log import frame, frames
from .table import Damaged

NAME = "state"


@dataclass
class State:
    log: str = "000001.log"
    tables: list[str] = field(default_factory=list)  # the newest first
    last: int = 1  # the highest number that a file has had

    def new_name(self, kind: str) -> str:
        self.last += 1
        return f"{self.last:06}.{kind}"

    def save(self, disk: Disk) -> None:
        """First the names of the files that it speaks of. Then another file, and only when that's safe, the switch."""
        disk.sync()
        file = disk.append(NAME + ".new")
        file.write(frame(json.dumps(asdict(self)).encode()))
        file.sync()
        file.close()
        disk.rename(NAME + ".new", NAME)
        disk.sync()


def load(disk: Disk) -> State:
    """What was saved last. Files that it doesn't know were left behind by a crash, and go."""
    names, state = disk.names(), State()
    if NAME in names:
        for body, _ in frames(disk.read(NAME)):
            state = State(**json.loads(body))
            break
        else:
            raise Damaged(NAME)
    for name in names:
        if name not in (NAME, state.log, *state.tables):
            disk.remove(name)
    return state
```
:::

:::solution peatbed/store.py
```python
"""Keys and values that survive a power cut. The newest are in memory, all others in sorted files."""

import threading

from .disk import Disk
from .log import Change, frame, frames, pack, unpack
from .state import load
from .table import Table, write_table

ROOM = 1 << 20  # bytes of changes in memory, before they become a table


class Broken(Exception):
    """The disk has failed. What's in memory may be more than what's on the disk, so nothing goes on from here."""


class Store:
    def __init__(self, disk: Disk, room: int = ROOM):
        self.disk, self.room = disk, room
        self.writing, self.syncing = threading.Lock(), threading.Lock()
        self.written = self.synced = 0  # how many changes are in the file, and how many of them are safe
        self.broken = False
        self.state = load(disk)
        self.tables = [Table(disk, name) for name in self.state.tables]
        self.fresh: dict[bytes, bytes | None] = {}
        self.size = 0
        self.recover()

    def recover(self) -> None:
        """Read the log from the beginning. If the end is torn, cut it off: nobody was told that it's there."""
        name, whole = self.state.log, 0
        if name in self.disk.names():
            data = self.disk.read(name)
            for body, whole in frames(data):
                self.remember(list(unpack(body)))
            if whole < len(data):
                self.disk.cut(name, whole)
        self.file = self.disk.append(name)
        self.file.sync()
        self.disk.sync()

    def remember(self, changes: list[Change]) -> None:
        self.fresh.update(changes)
        self.size += sum(len(key) + len(value or b"") for key, value in changes)

    def get(self, key: bytes) -> bytes | None:
        """The newest change wins: first memory, then the tables, from new to old."""
        fresh, tables = self.fresh, self.tables
        if key in fresh:
            return fresh[key]
        for table in tables:
            if change := table.find(key):
                return change[1]
        return None

    def put(self, key: bytes, value: bytes) -> None:
        self.write([(key, value)])

    def delete(self, key: bytes) -> None:
        self.write([(key, None)])

    def write(self, changes: list[Change]) -> None:
        """All of them or none. When this comes back, they're safe."""
        record = frame(pack(changes))
        with self.writing:
            self.check()
            self.tried(self.file.write, record)
            self.remember(changes)
            self.written += 1
            mine = self.written
            if self.size > self.room:
                with self.syncing:
                    self.tried(self.flush)
        with self.syncing:
            if self.synced < mine:  # else somebody's sync has taken ours along
                self.check()
                upto = self.written
                self.tried(self.file.sync)
                self.synced = upto

    def flush(self) -> None:
        """Memory becomes a table, and a new log begins. Until the state is saved, nothing has happened."""
        old, table = self.state.log, self.state.new_name("table")
        write_table(self.disk, table, sorted(self.fresh.items()))
        self.state.log = self.state.new_name("log")
        file = self.disk.append(self.state.log)
        self.state.tables.insert(0, table)
        self.state.save(self.disk)
        self.tables = [Table(self.disk, table), *self.tables]
        self.fresh, self.size = {}, 0
        self.file.close()
        self.file, self.synced = file, self.written
        self.disk.remove(old)

    def tried(self, action, *args) -> None:
        try:
            action(*args)
        except OSError as error:
            self.broken = True
            raise Broken(str(error)) from error

    def check(self) -> None:
        if self.broken:
            raise Broken("open the store again")

    def everything(self) -> dict[bytes, bytes]:
        """All keys and values, in memory. For small stores and tests."""
        found: dict[bytes, bytes | None] = {}
        for table in reversed(self.tables):
            found.update(table)
        found.update(self.fresh)
        return {key: value for key, value in sorted(found.items()) if value is not None}

    def close(self) -> None:
        self.file.close()
```
:::

:::solution peatbed/table.py
```python
"""A file of keys in order. It's written once and never changed.

    block, block, ... block, index, end

Each block has about 4 KB of changes. The index has the first key of each block, and where it is.
The end says where the index is.
"""

import struct
from bisect import bisect_right
from collections.abc import Iterable, Iterator

from .disk import Disk
from .log import Change, frame, frames, pack, unpack

BLOCK = 4096
PLACE = struct.Struct(">QI")
END = struct.Struct(">QI8s")
MARK = b"peatbed1"


class Damaged(Exception):
    """A file isn't what was written."""


def write_table(disk: Disk, name: str, changes: Iterable[Change]) -> None:
    """The changes have to come in order. When this comes back, they're on the disk."""
    file, at, index, block, size = disk.append(name), 0, [], [], 0

    def end_block() -> None:
        nonlocal at, block, size
        data = frame(pack(block))
        index.append((block[0][0], PLACE.pack(at, len(data))))
        file.write(data)
        at, block, size = at + len(data), [], 0

    for change in changes:
        block.append(change)
        size += len(change[0]) + len(change[1] or b"")
        if size >= BLOCK:
            end_block()
    if block:
        end_block()
    data = frame(pack(index))
    file.write(data + END.pack(at, len(data), MARK))
    file.sync()
    file.close()


class Table:
    def __init__(self, disk: Disk, name: str):
        self.name, self.file = name, disk.open(name)
        at, size, mark = END.unpack(self.file.read(self.file.size - END.size, END.size))
        if mark != MARK:
            raise Damaged(f"{name} isn't a table")
        self.firsts, places = zip(*unpack(self.body(at, size)), strict=True)
        self.places = [PLACE.unpack(place) for place in places]

    def body(self, at: int, size: int) -> bytes:
        for body, _ in frames(self.file.read(at, size)):
            return body
        raise Damaged(f"{self.name}, block at {at}")

    def find(self, key: bytes) -> Change | None:
        """The change to this key, if there's one in here. Reads one block."""
        n = bisect_right(self.firsts, key) - 1
        if n >= 0:
            for change in unpack(self.body(*self.places[n])):
                if change[0] == key:
                    return change
        return None

    def __iter__(self) -> Iterator[Change]:
        for place in self.places:
            yield from unpack(self.body(*place))
```
:::

:::solution tests/test_store.py
```python
import random
import tempfile
import threading
import unittest
from unittest.mock import patch

from peatbed.disk import Disk
from peatbed.log import Change, frame, frames, pack, unpack
from peatbed.pretend import PowerCut, Pretend
from peatbed.store import Broken, Store


class OnARealDisk(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.disk = Disk(folder.name)

    def test_open_again(self):
        store = Store(self.disk, room=500)
        store.put(b"a", b"1")
        store.put(b"b", b"")
        store.put("glut \N{FIRE}".encode(), bytes(range(256)))
        store.delete(b"a")
        store.close()
        store = Store(self.disk, room=500)
        self.addCleanup(store.close)
        self.assertEqual((store.get(b"a"), store.get(b"b"), len(store.everything())), (None, b"", 2))
        self.assertEqual(store.get("glut \N{FIRE}".encode()), bytes(range(256)))

    def test_many_threads(self):
        store = Store(self.disk, room=500)

        def work(who: int) -> None:
            for n in range(50):
                store.put(f"{who}/{n}".encode(), b"x")

        crowd = [threading.Thread(target=work, args=[who]) for who in range(8)]
        [thread.start() for thread in crowd]
        [thread.join() for thread in crowd]
        store.close()
        store = Store(self.disk, room=500)
        self.addCleanup(store.close)
        self.assertEqual(len(store.everything()), 400)


def after(true: dict[bytes, bytes], changes: list[Change]) -> dict[bytes, bytes]:
    return {key: value for key, value in sorted((true | dict(changes)).items()) if value is not None}


class PowerCuts(unittest.TestCase):
    def test_what_was_confirmed_is_there_and_nothing_is_half_there(self):
        """The power goes at any step: while writing, while waiting for the disk, and while opening after a crash."""
        for seed in range(500):
            dice, disk, true = random.Random(seed), Pretend(), {}
            for _ in range(5):
                disk.fuse, changes = dice.randrange(1, 80), []
                try:
                    store = Store(disk, room=60)
                    self.assertEqual(store.everything(), true)
                    while True:
                        changes = [(b"%d" % dice.randrange(9), dice.choice([None, dice.randbytes(9)])) for _ in "123"]
                        store.write(changes)
                        true, changes = after(true, changes), []
                except PowerCut:
                    disk = disk.crash(dice)
                    found = Store(disk, room=60).everything()
                    self.assertIn(found, (true, after(true, changes)), f"seed {seed}")
                    true = found

    def test_every_place_to_tear_a_record(self):
        whole = frame(pack([(b"a", b"1")]))
        for cut in range(len(whole)):
            for rest in (b"", bytes(50), b"\xff" * 50):
                store = Store(Pretend({"000001.log": whole + whole[:cut] + rest}))
                self.assertEqual(store.everything(), {b"a": b"1"})
                store.put(b"b", b"2")
                self.assertEqual(Store(store.disk).everything(), {b"a": b"1", b"b": b"2"})

    def test_a_broken_disk_ends_it(self):
        store = Store(Pretend())
        with patch.object(store.file, "sync", side_effect=OSError(28, "No space left on device")):
            self.assertRaises(Broken, store.put, b"a", b"1")
        self.assertRaises(Broken, store.put, b"b", b"2")


class Records(unittest.TestCase):
    def test_there_and_back(self):
        dice = random.Random(1)
        for _ in range(300):
            changes = [
                (dice.randbytes(dice.randrange(20)), dice.choice([None, b"", dice.randbytes(dice.randrange(300))]))
                for _ in range(dice.randrange(1, 10))
            ]
            ((body, end),) = frames(frame(pack(changes)))
            self.assertEqual((list(unpack(body)), end), (changes, len(body) + 8))

    def test_one_wrong_bit_anywhere(self):
        whole = frame(pack([(b"key", b"value")]))
        for bit in range(len(whole) * 8):
            wrong = bytearray(whole)
            wrong[bit // 8] ^= 1 << bit % 8
            self.assertEqual(list(frames(bytes(wrong))), [])
```
:::

:::solution tests/test_table.py
```python
import random
import unittest

from peatbed.pretend import Pretend
from peatbed.state import NAME, State, load
from peatbed.table import Damaged, Table, write_table


class Tables(unittest.TestCase):
    def test_everything_is_found_and_nothing_else(self):
        dice, disk = random.Random(1), Pretend()
        for count in (1, 2, 50, 3000):
            true = {dice.randbytes(dice.randrange(1, 9)): dice.choice([None, dice.randbytes(30)]) for _ in range(count)}
            name = f"{count}.table"
            write_table(disk, name, sorted(true.items()))
            table = Table(disk, name)
            self.assertEqual(list(table), sorted(true.items()))
            for key, value in true.items():
                self.assertEqual(table.find(key), (key, value))
            for key in (b"", b"\xff" * 9, *(dice.randbytes(9) for _ in range(50))):
                self.assertIsNone(table.find(key))

    def test_a_value_larger_than_a_block(self):
        disk = Pretend()
        write_table(disk, "t", [(b"a", bytes(100_000)), (b"b", b"1")])
        self.assertEqual(Table(disk, "t").find(b"b"), (b"b", b"1"))

    def test_one_wrong_bit_is_seen(self):
        disk, dice = Pretend(), random.Random(2)
        write_table(disk, "t", [(b"%04d" % n, b"x" * 40) for n in range(500)])
        data = disk.read("t")
        for _ in range(200):
            wrong, bit = bytearray(data), dice.randrange(len(data) * 8)
            wrong[bit // 8] ^= 1 << bit % 8
            with self.assertRaises(Damaged):
                list(Table(Pretend({"t": bytes(wrong)}), "t"))


class States(unittest.TestCase):
    def test_a_damaged_state_is_not_an_empty_one(self):
        disk = Pretend()
        State(tables=["000007.table"], last=7).save(disk)
        self.assertEqual(load(disk).last, 7)
        with self.assertRaises(Damaged):
            load(Pretend({NAME: disk.read(NAME)[:-1]}))
```
:::

:::solution lab/replace.py
```python
"""Three ways to replace a small, important file, and 2,000 power cuts for each.  python -m lab.replace"""

import json
import random
from collections.abc import Callable

from peatbed.pretend import PowerCut, Pretend


def in_place(disk: Pretend, data: bytes) -> None:
    if "state" in disk.names():
        disk.cut("state", 0)
    file = disk.append("state")
    file.write(data)
    file.sync()


def rename(disk: Pretend, data: bytes) -> None:
    disk.append("state.new").write(data)
    disk.rename("state.new", "state")
    disk.sync()


def sync_and_rename(disk: Pretend, data: bytes) -> None:
    file = disk.append("state.new")
    file.write(data)
    file.sync()
    disk.rename("state.new", "state")
    disk.sync()


def experiment(how: Callable[[Pretend, bytes], None]) -> None:
    old, new, ruined = 0, 0, 0
    for seed in range(2000):
        dice, first, second = random.Random(seed), b'{"tables": ["a", "b"]}', b'{"tables": ["c"]}'
        disk = Pretend({"state": first})
        disk.fuse = dice.randrange(1, 6)
        try:
            how(disk, second)
        except PowerCut:
            pass
        found = disk.crash(dice).read("state")
        old, new = old + (found == first), new + (found == second)
        try:
            json.loads(found)
        except ValueError:
            ruined += 1
    print(f"{how.__name__.replace('_', ' '):<17}{old:>6,} old one {new:>6,} new one {ruined:>6,} ruined")


for how in (in_place, rename, sync_and_rename):
    experiment(how)
```
:::

:::solution lab/start.py
```python
"""Half a million keys: only a log, or tables as well.  python -m lab.start"""

import random
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from peatbed.disk import Disk
from peatbed.store import ROOM, Store

COUNT = 500_000


def key(n: int) -> bytes:
    return b"user/%08d" % (n * 7919 % COUNT)


def fill(folder: str, room: int) -> None:
    store = Store(Disk(folder), room)
    for first in range(0, COUNT, 1000):
        store.write([(key(n), b"v" * 100) for n in range(first, first + 1000)])


def look(folder: str, room: int) -> None:
    begin = time.perf_counter()
    store = Store(Disk(folder), room)
    opened, begin = time.perf_counter() - begin, time.perf_counter()
    dice = random.Random(1)
    for _ in range(2000):
        assert store.get(key(dice.randrange(COUNT)))
    read = (time.perf_counter() - begin) / 2000
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e6 if sys.platform == "darwin" else 1e3)
    files = len(list(Path(folder).iterdir()))
    print(f"{files:>5}{opened:>10.2f} s{peak:>9,.0f} MB{read * 1e6:>14,.0f} µs", flush=True)


if len(sys.argv) > 1:
    {"fill": fill, "look": look}[sys.argv[1]](sys.argv[2], int(sys.argv[3]))
else:
    print(f"{'':<12}files      open      memory      one key")
    for name, room in (("only a log", 1 << 40), ("with tables", ROOM)):
        with tempfile.TemporaryDirectory(dir=".") as folder:
            for what in ("fill", "look"):
                if what == "look":
                    print(f"{name:<12}", end="", flush=True)
                subprocess.run([sys.executable, "-m", "lab.start", what, folder, str(room)], check=True)
```
:::

Not needed any more: `lab/power.py`, `lab/price.py`.

## Self-check

> [!CHECK]
> - Why is a deletion written into a table?
> - How many reads does it take to find a key in one table?
> - What's the one line in `flush` that everything depends on?
> - Why must a damaged state never count as an empty one?

## Checkpoint

The data is out of memory, and a crash leaves nothing behind but garbage that somebody takes away. But fifty tables may have to be asked for one key. In F3.3 most of them are never touched, and then they get fewer.
