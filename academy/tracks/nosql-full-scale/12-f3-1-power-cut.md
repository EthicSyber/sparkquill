---
title: "F3.1: The power goes out"
group: "Level 3: Engine (peatbed)"
summary: Write the first file of your own database, find out what "saved" means, and cut the power two thousand times without losing one confirmed change.
decks: [nosql]
labs: [linux-processes]
tags: [nosql, python]
---
## What you'll build

Until now, you used databases. In this level you build one: **peatbed**, a store for keys and values with its own files. At the end, it speaks the language of Redis, holds documents with indexes, and survives power cuts. It uses nothing but Python's standard library.

You won't replace Redis with it. But most databases of the last fifteen years work like this inside: RocksDB, Cassandra, ScyllaDB, and the storage engines of several others. When you've built it once, their settings and their problems stop being magic.

The first version is small:

```text
$ python -m peatbed data put team/ada "on call"
$ python -m peatbed data put team/ben asleep
$ python -m peatbed data get team/ada
on call
$ python -m peatbed data count
2
$ od -c data/log | head -5
0000000 200   i 355   Z  \0  \0  \0 027  \0  \0  \0  \b  \0  \0  \0  \a
0000020   t   e   a   m   /   a   d   a   o   n       c   a   l   l   %
0000040   _ 254   n  \0  \0  \0 026  \0  \0  \0  \b  \0  \0  \0 006   t
0000060   e   a   m   /   b   e   n   a   s   l   e   e   p
0000075
```

That file is all there is. Each program run reads it from the beginning, and writes something at the end.

## What you'll learn

- What happens on the way from your program to the disk
- `fsync`, what it costs, and how fifty people share the bill
- Checksums, and a file that ends in the middle
- To test a power cut without pulling the plug

You need Python 3.12 or newer, on Linux or macOS. (On Windows, use WSL.) No Docker until F3.5.

## Step 1: only ever at the end

How do you change a value in a file? You could look for its place and write over it. If the power goes while you're writing, the old value is half gone and the new one is half there. You've lost both.

So nothing is ever changed. Every change goes to the **end** of a file, one after the other. This file is called a **log**. If the last one breaks, all others are still whole. And writing at the end is what disks do fastest.

To know the current value, you read from the beginning, and the last change of a key wins. In memory, that's a dictionary:

```python
def recover(self) -> None:
    """Read the log from the beginning. If the end is torn, cut it off: nobody was told that it's there."""
    whole = 0
    if LOG in self.disk.names():
        data = self.disk.read(LOG)
        for body, whole in frames(data):
            self.data.update(unpack(body))
        if whole < len(data):
            self.disk.cut(LOG, whole)
    self.file = self.disk.append(LOG)
    self.file.sync()
    self.disk.sync()
```

## Step 2: what does "saved" mean?

`file.write()` returns, and your data is... where? First in a buffer of your program. `flush()` gives it to the operating system. There it's in memory as well, and it's written to the disk some time later, often after half a minute. If only your program dies, that's enough, because the operating system lives on. If the power goes, it's gone.

`os.fsync()` waits until the disk really has it:

```python
def settle(fd: int) -> None:
    """Come back when the disk really has it."""
    if sys.platform == "darwin":  # on a Mac, fsync() only hands it to the drive, which has a memory of its own
        import fcntl

        fcntl.fcntl(fd, fcntl.F_FULLFSYNC)
    else:
        os.fsync(fd)
```

And there's a second thing that nobody tells you. A **new file** has a name, and the name is written in the folder. The folder is a file, too. If you only sync the file, then after a power cut the data may be there, and no name leads to it:

```python
"""New names are written down in the folder, and the folder has to be settled like a file."""
fd = os.open(self.folder, os.O_RDONLY)
try:
    settle(fd)
finally:
    os.close(fd)
```

> [!NOTE]
> All of this is in one small file, `disk.py`, and no other file of the project opens anything. That's not tidiness. In a moment you'll put a different disk in its place.

## Step 3: a record that knows whether it's whole

```python
def frame(body: bytes) -> bytes:
    """The checksum covers the length too."""
    size = len(body).to_bytes(4)
    return crc32(size + body).to_bytes(4) + size + body


def frames(data: bytes) -> Iterator[tuple[bytes, int]]:
    """Each body, and where it ends. Stops at the first one that isn't whole."""
    at = 0
    while at + HEAD.size <= len(data):
        check, size = HEAD.unpack_from(data, at)
        body = data[at + HEAD.size : at + HEAD.size + size]
        if len(body) < size or crc32(data[at + 4 : at + 8] + body) != check:
            return
        at += HEAD.size + size
        yield body, at
```

In front of each change there's its length and a **checksum**, a number that's calculated from all its bytes. When reading, you calculate it again. If one bit is different, the number is different too.

Why does the checksum cover the length as well? Many file systems make a file longer first and fill it later. After a power cut, the end is then full of zeros. Eight zeros would mean "length 0, checksum 0", and the checksum of nothing **is** 0. An empty record, perfectly valid. With the length inside, zeros are never right.

A record holds a list of changes, not just one. So a `write` with ten changes is there completely, or not at all. That's a small transaction, for free. You'll need it in F3.6.

## Break it: two thousand power cuts

How do you test this? Pulling the plug two thousand times takes a while. So there's a second disk, `peatbed/pretend.py`. It has the same methods, but it lives in memory, and it remembers exactly what has been synced:

```python
def crash(self, dice: random.Random) -> "Pretend":
    """The power is gone. Returns the disk as you find it afterwards."""
    folder = dict(self.safe)
    for name, inode in self.waiting:
        if dice.random() < 0.5:  # in any order: nobody promised that the first one is written first
            self.apply(folder, name, inode)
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

It's as mean as real disks are. What was synced is there. Of the rest, some part is there, and that part may be full of zeros. New names in the folder are there or not, in any order.

Now write twenty values, begin another one, cut the power, and open the store again. And do that 2,000 times for each of three versions:

```text
$ python -m lab.power
no sync                            1,945 lost something     0 made something up     0 didn't open
sync, no checksum                      0 lost something   714 made something up   407 didn't open
sync and checksum                      0 lost something     0 made something up     0 didn't open
```

**Without sync**, nearly every power cut loses something that `put` had already confirmed. **Without a checksum**, nothing is lost, but the store makes something up: keys that nobody ever wrote, made of zeros and halves. Or it doesn't open at all. That's worse than losing, since you don't notice. The third line is your version.

## Step 4: the price

```text
$ python -m lab.price
one after the other, without sync      384,435 changes/s       0 syncs
one after the other                      5,996 changes/s   2,000 syncs
fifty threads                           21,314 changes/s     640 syncs
a hundred in one write                 289,057 changes/s   1,000 syncs
```

One after the other, each write waits for the disk. This disk is a fast one. On a laptop you may see a few hundred a second, and on a hard disk that turns, about a hundred.

But look at the third line. Fifty threads write 10,000 changes with only a few hundred syncs. A sync takes **everything** along that's in the file by then, and not only your own change. So whoever comes while the disk is busy waits, and then one of them syncs for all:

```python
def write(self, changes: list[Change]) -> None:
    """All of them or none. When this comes back, they're safe."""
    record = frame(pack(changes))
    with self.writing:
        self.check()
        self.tried(self.file.write, record)
        self.data.update(changes)
        self.written += 1
        mine = self.written
    with self.syncing:
        if self.synced < mine:  # else somebody's sync has taken ours along
            self.check()
            upto = self.written
            self.tried(self.file.sync)
            self.synced = upto
```

There are two locks. While one thread waits for the disk, holding `syncing`, others can go on writing to the file with `writing`. This is called **group commit**. All serious databases do it, and it's why they get faster when more people use them.

> [!TIP]
> That's what you turn off when you set `appendfsync everysec` in Redis (F2.4), or `synchronous_commit = off` in PostgreSQL. Now you know what you get for it, and what you pay.

## Step 5: when the disk says no

The disk is full. `write` fails, and nobody knows how much of the record is in the file. What now? Trying again is the obvious answer, and it's wrong. If half a record is in the file, the next one comes behind it, and when you read, everything after the broken place is lost.

```python
def tried(self, action, *args) -> None:
    try:
        action(*args)
    except OSError as error:
        self.broken = True
        raise Broken(str(error)) from error

def check(self) -> None:
    if self.broken:
        raise Broken("open the store again")
```

After the first error, this store does nothing any more. It has to be opened again, and that reads what's really there and cuts off the rest. It feels harsh, but it's the only state that you can say something about.

```text
$ python -m unittest 2>&1 | tail -3
Ran 7 tests in 0.381s

OK
```

The main test lets the power go at **any** step: while writing, while waiting for the disk, and while opening after the last power cut. And it knows one more state that's allowed. A change that wasn't confirmed may be there or not. But it may never be half there.

## Practice

**1.** `put` came back with an error, and after opening the store again, the value is there. Is that a mistake?

:::answer
No. An error means "I can't promise anything", not "it hasn't happened". Maybe the data got there and only the answer didn't. Whoever called has to look, or do it again in a way that doesn't hurt (F1.3, F2.4). This is true for every database over every network.
:::

**2.** The log has 100 MB, and one bit in the middle is wrong, because the disk is getting old. What does peatbed do now, and what would be better?

:::answer
It takes everything before the wrong place and **cuts off the rest**, as if it were a torn end. That's 50 MB of confirmed changes. A torn end is only possible in the last few writes. So if there are whole records after the broken place, it's not a power cut, it's damage. Then the program should stop and say so, because somebody may have a copy. To find out, look for the next place where length and checksum fit.
:::

**3.** Can a reader see a value that's lost afterwards?

:::answer
Yes. `write` puts the change into memory before the sync. Another thread can read it in that moment and tell somebody. If the power goes now, it's gone, although somebody has seen it. The writer wasn't told that it's safe, so no promise is broken to them. In F3.5, the server holds back **all** answers until the disk is ready, and then nobody can see it.
:::

## The files

:::solution .gitignore
```text
__pycache__/
*.log
data/
```
:::

`peatbed/__init__.py` is empty.

:::solution peatbed/__main__.py
```python
"""python -m peatbed FOLDER COMMAND

put KEY VALUE    get KEY    delete KEY    count
"""

import sys

from .disk import Disk
from .store import Store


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
        case ["count"]:
            print(len(store.everything()))
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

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

:::solution peatbed/log.py
```python
"""Changes, one after the other, each with a checksum."""

import struct
from collections.abc import Iterator
from zlib import crc32

HEAD = struct.Struct(">II")  # checksum, length
SIZES = struct.Struct(">Ii")  # length of the key, length of the value. -1 means that the key is deleted.

type Change = tuple[bytes, bytes | None]


def frame(body: bytes) -> bytes:
    """The checksum covers the length too."""
    size = len(body).to_bytes(4)
    return crc32(size + body).to_bytes(4) + size + body


def frames(data: bytes) -> Iterator[tuple[bytes, int]]:
    """Each body, and where it ends. Stops at the first one that isn't whole."""
    at = 0
    while at + HEAD.size <= len(data):
        check, size = HEAD.unpack_from(data, at)
        body = data[at + HEAD.size : at + HEAD.size + size]
        if len(body) < size or crc32(data[at + 4 : at + 8] + body) != check:
            return
        at += HEAD.size + size
        yield body, at


def pack(changes: list[Change]) -> bytes:
    parts = []
    for key, value in changes:
        parts += [SIZES.pack(len(key), -1 if value is None else len(value)), key, value or b""]
    return b"".join(parts)


def unpack(body: bytes) -> Iterator[Change]:
    at = 0
    while at < len(body):
        long, size = SIZES.unpack_from(body, at)
        at += SIZES.size
        key, at = body[at : at + long], at + long
        value, at = (None, at) if size < 0 else (body[at : at + size], at + size)
        yield key, value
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


class Pretend:
    def __init__(self, files: dict[str, bytes] | None = None):
        self.now: dict[str, Inode] = {}
        for name, data in (files or {}).items():
            self.now[name] = Inode()
            self.now[name].data += data
            self.now[name].safe = len(data)
        self.fuse = 0  # after so many steps, the power goes. 0 is never.
        self.safe = dict(self.now)  # the folder as it's on the disk
        self.waiting: list[tuple] = []  # changes to the folder that aren't settled

    def names(self) -> list[str]:
        return sorted(self.now)

    def read(self, name: str) -> bytes:
        return bytes(self.now[name].data)

    def append(self, name: str) -> Writer:
        if name not in self.now:
            self.change(name, Inode())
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

    def change(self, name: str, inode: Inode | None) -> None:
        self.burn()
        self.waiting.append((name, inode))
        self.apply(self.now, name, inode)

    @staticmethod
    def apply(folder: dict[str, Inode], name: str, inode: Inode | None) -> None:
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
        for name, inode in self.waiting:
            if dice.random() < 0.5:  # in any order: nobody promised that the first one is written first
                self.apply(folder, name, inode)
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

:::solution peatbed/store.py
```python
"""Keys and values that survive a power cut."""

import threading

from .disk import Disk
from .log import Change, frame, frames, pack, unpack

LOG = "log"


class Broken(Exception):
    """The disk has failed. What's in memory may be more than what's on the disk, so nothing goes on from here."""


class Store:
    def __init__(self, disk: Disk):
        self.disk, self.data = disk, {}
        self.writing, self.syncing = threading.Lock(), threading.Lock()
        self.written = self.synced = 0  # how many changes are in the file, and how many of them are safe
        self.broken = False
        self.recover()

    def recover(self) -> None:
        """Read the log from the beginning. If the end is torn, cut it off: nobody was told that it's there."""
        whole = 0
        if LOG in self.disk.names():
            data = self.disk.read(LOG)
            for body, whole in frames(data):
                self.data.update(unpack(body))
            if whole < len(data):
                self.disk.cut(LOG, whole)
        self.file = self.disk.append(LOG)
        self.file.sync()
        self.disk.sync()

    def get(self, key: bytes) -> bytes | None:
        return self.data.get(key)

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
            self.data.update(changes)
            self.written += 1
            mine = self.written
        with self.syncing:
            if self.synced < mine:  # else somebody's sync has taken ours along
                self.check()
                upto = self.written
                self.tried(self.file.sync)
                self.synced = upto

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
        return {key: value for key, value in sorted(self.data.items()) if value is not None}

    def close(self) -> None:
        self.file.close()
```
:::

`tests/__init__.py` is empty.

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
from peatbed.store import LOG, Broken, Store


class OnARealDisk(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.disk = Disk(folder.name)

    def test_open_again(self):
        store = Store(self.disk)
        store.put(b"a", b"1")
        store.put(b"b", b"")
        store.put("glut \N{FIRE}".encode(), bytes(range(256)))
        store.delete(b"a")
        store.close()
        store = Store(self.disk)
        self.addCleanup(store.close)
        self.assertEqual((store.get(b"a"), store.get(b"b"), len(store.everything())), (None, b"", 2))
        self.assertEqual(store.get("glut \N{FIRE}".encode()), bytes(range(256)))

    def test_many_threads(self):
        store = Store(self.disk)

        def work(who: int) -> None:
            for n in range(50):
                store.put(f"{who}/{n}".encode(), b"x")

        crowd = [threading.Thread(target=work, args=[who]) for who in range(8)]
        [thread.start() for thread in crowd]
        [thread.join() for thread in crowd]
        store.close()
        store = Store(self.disk)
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
                disk.fuse, changes = dice.randrange(1, 30), []
                try:
                    store = Store(disk)
                    self.assertEqual(store.everything(), true)
                    while True:
                        changes = [(b"%d" % dice.randrange(9), dice.choice([None, dice.randbytes(9)])) for _ in "123"]
                        store.write(changes)
                        true, changes = after(true, changes), []
                except PowerCut:
                    disk = disk.crash(dice)
                    found = Store(disk).everything()
                    self.assertIn(found, (true, after(true, changes)), f"seed {seed}")
                    true = found

    def test_every_place_to_tear_a_record(self):
        whole = frame(pack([(b"a", b"1")]))
        for cut in range(len(whole)):
            for rest in (b"", bytes(50), b"\xff" * 50):
                store = Store(Pretend({LOG: whole + whole[:cut] + rest}))
                self.assertEqual(store.data, {b"a": b"1"})
                store.put(b"b", b"2")
                self.assertEqual(Store(store.disk).data, {b"a": b"1", b"b": b"2"})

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

`lab/__init__.py` is empty.

:::solution lab/power.py
```python
"""Cut the power 2,000 times, for three ways to write a log.  python -m lab.power"""

import random

from peatbed import log, store
from peatbed.pretend import Pretend, Writer
from peatbed.store import Store


def experiment(name: str) -> None:
    lost = invented = failed = 0
    for seed in range(2000):
        dice, disk, true = random.Random(seed), Pretend(), {}
        base = Store(disk)
        for n in range(20):
            key, value = b"%d" % n, dice.randbytes(8).hex().encode()
            base.put(key, value)
            true[key] = value
        base.file.write(log.frame(log.pack([(b"last", b"not confirmed")])))
        try:
            data = Store(disk.crash(dice)).data
        except Exception:
            failed += 1
            continue
        lost += any(data.get(key) != value for key, value in true.items())
        invented += any(key not in true and (key, value) != (b"last", b"not confirmed") for key, value in data.items())
    print(f"{name:<34}{lost:>6,} lost something{invented:>6,} made something up{failed:>6,} didn't open")


def trusting(data: bytes):
    """Without a checksum: believe the length, and take what's there."""
    at = 0
    while at + 8 <= len(data):
        size = int.from_bytes(data[at + 4 : at + 8])
        yield data[at + 8 : at + 8 + size], min(at + 8 + size, len(data))
        at += 8 + size


real_sync, real_frames = Writer.sync, store.frames
Writer.sync = lambda self: None
experiment("no sync")
Writer.sync = real_sync
store.frames = trusting
experiment("sync, no checksum")
store.frames = real_frames
experiment("sync and checksum")
```
:::

:::solution lab/price.py
```python
"""What does "it's safe" cost?  python -m lab.price"""

import tempfile
import threading
import time

from peatbed.disk import Disk
from peatbed.store import Store

VALUE = b"v" * 100


def unsafe(store: Store) -> int:
    store.file.sync = lambda: None
    return one(store, 100_000)


def one(store: Store, count: int = 2_000) -> int:
    for n in range(count):
        store.put(b"%d" % n, VALUE)
    return count


def fifty(store: Store) -> int:
    def work(who: int) -> None:
        for n in range(200):
            store.put(b"%d/%d" % (who, n), VALUE)

    crowd = [threading.Thread(target=work, args=[who]) for who in range(50)]
    [thread.start() for thread in crowd]
    [thread.join() for thread in crowd]
    return 10_000


def batches(store: Store) -> int:
    for first in range(0, 100_000, 100):
        store.write([(b"%d" % n, VALUE) for n in range(first, first + 100)])
    return 100_000


for name, how in (
    ("one after the other, without sync", unsafe),
    ("one after the other", one),
    ("fifty threads", fifty),
    ("a hundred in one write", batches),
):
    with tempfile.TemporaryDirectory(dir=".") as folder:
        store, syncs = Store(Disk(folder)), 0
        real = store.file.sync

        def sync(real=real) -> None:
            global syncs
            syncs += 1
            real()

        store.file.sync = sync
        begin = time.perf_counter()
        count = how(store)
        took = time.perf_counter() - begin
        store.close()
    print(f"{name:<36}{count / took:>10,.0f} changes/s{syncs:>8,} syncs")
```
:::

## Self-check

> [!CHECK]
> - What's the difference between `flush` and `fsync`?
> - Why does the folder have to be synced?
> - What can happen without a checksum that's worse than losing data?
> - Why do fifty threads need so few syncs?

## Checkpoint

Commit. What peatbed confirms is on the disk. But everything has to fit into memory, and with every start, the whole history is read again. In F3.2, the data moves out into files that are sorted.
