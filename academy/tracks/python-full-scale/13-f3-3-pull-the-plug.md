---
title: "F3.3: Pull the plug"
group: "Level 3: Engine (coaldb)"
summary: Make transactions that survive a power cut, with a write-ahead log - and build a disk in memory that fails at every possible moment, to prove it.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

You start loading 100,000 rows, and kill the program in the middle:

```text
$ coaldb load people.csv people.coal --every 100
41700 rows are safe
Killed
$ coaldb check people.coal
41700 rows, no damage
```

`kill -9` is the easy case, because the operating system is still alive and finishes the writes. A power cut is harder. You'll test that too, thousands of times, without touching a cable.

## What you'll learn

- What the disk really promises, which is less than you'd think
- The **write-ahead log**, and why it turns many writes into one
- `fsync`, and what it costs
- Simulating a disk that loses power, to try **every** moment
- Savepoints, and what to do when `fsync` itself fails

## Break it: a power cut in the middle

`commit` in F3.2 writes each changed page to its place. To see what a power cut does to it, we need a disk that we can switch off. The disk of your computer promises only this:

- After `write`, the program sees the new data. The disk may not have it yet.
- After `fsync`, the disk has everything that was written before.
- If the power fails in between, **any** of the waiting writes may have arrived, in any order. Even one page can be half new and half old, because disks work in sectors of 512 bytes or 4 KB.

```python
class SimFile:
    def __init__(self, disk: "SimDisk", safe: bytes = b"") -> None:
        self._disk = disk
        self.safe = safe  # what is really on the disk
        self.now = bytearray(safe)  # what the program sees
        self.waiting: list[tuple[int, bytes] | None] = []  # writes since the last sync. None is a truncate

    def size(self) -> int:
        return len(self.now)

    def read(self, at: int, size: int) -> bytes:
        return bytes(self.now[at : at + size])

    def write(self, at: int, data: bytes) -> None:
        for start in range(0, len(data), SECTOR):
            self.waiting.append((at + start, data[start : start + SECTOR]))
        apply(self.now, (at, data))
        self._disk.tick()

    def truncate(self) -> None:
        self.waiting.append(None)
        self.now.clear()
        self._disk.tick()

    def sync(self) -> None:
        self._disk.tick()
        self.safe = bytes(self.now)
        self.waiting.clear()
```

That's a file in memory. It keeps two versions, what the program sees and what's safe, and a list of waiting writes. `tick` counts the steps, and at a chosen step it raises `PowerCut`. Then `after_the_cut` decides by chance which waiting sectors have made it:

```python
def after_the_cut(self, rng: random.Random, cut_after: int | None = None) -> "SimDisk":
    """What a new start finds. Of the writes that nobody waited for, any may have arrived, in any order."""
    left = {}
    for name, file in self.files.items():
        data = bytearray(file.safe)
        chance = rng.choice([0, 0.1, 0.5, 0.9, 1])
        for change in file.waiting:
            if rng.random() < chance:
                apply(data, change)
        left[name] = bytes(data)
    return SimDisk(left, cut_after)
```

Now run some transactions, cut the power at step 1, look at what's left, and start again with step 2, 3 and so on, up to the end. This is how often the database was broken afterwards, or had lost something that was committed:

```text
no log, each page goes to its place at once    340 of 544
```

In more than half of all cases.

## Step 1: write it somewhere else first

The problem is that we destroy the old version before the new one is complete. So we don't touch the old one. New versions of pages go to the end of a second file, the **write-ahead log**, or WAL. The last page of a transaction gets a mark: *complete*.

```python
def commit(self, pages: Mapping[int, bytes]) -> None:
    """When this returns, the transaction is safe. If it doesn't return, it may be there or not, but never half."""
    out = bytearray()
    checksum = self._sum
    where: dict[int, int] = {}
    for i, (no, data) in enumerate(pages.items(), 1):
        head = struct.pack("<II", no, i == len(pages))
        checksum = zlib.crc32(data, zlib.crc32(head, checksum))
        where[no] = self._end + len(out)
        out += head + struct.pack("<I", checksum) + data
    self._file.write(self._end, bytes(out))
    self._file.sync()
    self._end += len(out)
    self._sum = checksum
    self._where.update(where)
```

When the program starts, it reads the log from the front:

```python
def __init__(self, file: File) -> None:
    """Read what the last run has left behind, up to the last complete transaction."""
    self._file = file
    self._where: dict[int, int] = {}  # the newest version of each page
    self._end = self._sum = 0
    waiting: dict[int, int] = {}
    at = checksum = 0
    while len(frame := file.read(at, FRAME_SIZE)) == FRAME_SIZE:
        no, complete, expected = _frame.unpack_from(frame)
        checksum = zlib.crc32(frame[_frame.size :], zlib.crc32(frame[:8], checksum))
        if checksum != expected:
            break
        waiting[no] = at
        at += FRAME_SIZE
        if complete:
            self._where.update(waiting)
            waiting.clear()
            self._end, self._sum = at, checksum
```

It believes a frame only if its checksum is right. Pages wait in `waiting` until the mark comes. If the log ends without one, the transaction never happened. So **all changes of a transaction become valid in the moment in which one frame is on the disk**, no matter how many pages there are.

Each checksum continues the one before. So a frame only counts if everything in front of it is whole. Remember that sectors can arrive in any order: the mark may be there while a page in the middle is missing.

## Step 2: read the newest version

```python
def _load(self, no: int) -> Page:
    self._check_health()
    self.reads += 1
    page = Page(self._wal.read(no) or self._file.read(no * PAGE_SIZE, PAGE_SIZE))
    if len(page.data) != PAGE_SIZE or not page.is_sound():
        raise CorruptError(f"page {no} is damaged")
    return page
```

The log knows where the newest version of each page is. If it has none, the page comes from the database file. The rest of the program doesn't notice anything. The B-tree from F3.2 works without a single change, because it only knows `get`, `edit`, `allocate` and `free`.

## Step 3: bring the pages home

The log can't grow for ever. After 1000 frames, a **checkpoint** copies the newest version of each page to its place in the database file, and empties the log:

```python
def checkpoint(self, target: File) -> None:
    """Bring the newest versions home into the database file, and start again."""
    for no, at in sorted(self._where.items()):
        target.write(no * PAGE_SIZE, self._file.read(at + _frame.size, PAGE_SIZE))
    target.sync()  # first the pages have to be safe at home,
    self._file.truncate()  # and only then may the log go
    self._file.sync()
    self._where.clear()
    self._end = self._sum = 0
```

What if the power fails here? Pages in the database file may be half written, but the log still has them all. At the next start, they're read from the log, and the next checkpoint writes them again. Doing it twice does no harm.

That's only true if the order is right. The two `sync` calls aren't decoration. Let's take out one safety measure at a time:

```text
no log, each page goes to its place at once    340 of 544
commit doesn't wait for the disk               326 of 480
the log goes before the pages are safe         310 of 520
nobody waits until the log is empty              1 of 520
coaldb as it is                                  0 of 536
```

Look at the fourth line. **One case in 520.** Without the last `sync`, the log may still be full on the disk, while the program already writes new frames at its beginning. If the power fails then, some of the new frames may be missing. The next start finds old frames there, with checksums that are right, and brings back an old version of a few pages. Your tests would never find this, and neither would you. A customer would, once a year.

Counting through every moment found it in two seconds.

> [!NOTE]
> This disk found a real mistake while coaldb was being written. The first version looked at the start of the database file to see if it's really a coaldb file. When the power failed during the very first checkpoint, the file was longer, but its first page was still zeros. "This isn't a coaldb file", said the program, although the log next to it had everything.

## Step 4: the test

```python
@pytest.mark.parametrize("seed", range(4))
def test_a_power_cut_at_any_moment(seed):
    whole = SimDisk()
    work(whole, seed, [])
    for cut in range(1, whole.steps + 1):
        rng = random.Random(f"{seed} {cut}")
        disk, history = SimDisk(cut_after=cut), list[State]()
        with pytest.raises(PowerCut):
            work(disk, seed, history)
        after = disk.after_the_cut(rng)
        left = {name: file.safe for name, file in after.files.items()}
        found = check(after, history)
        # And the power goes a second time, while the program works on after the first
        again, more = SimDisk(left, cut_after=rng.randrange(1, 12)), [found] if found is not None else []
        with pytest.raises(PowerCut):
            work(again, seed + 100, more)
```

```python
def check(disk: SimDisk, history: list[State]) -> State | None:
    """The file has to hold the last state that was committed, or the one that was being committed."""
    pager = Pager(PATH, disk=disk)
    if pager.meta[0] == 1:
        assert len(history) <= 1
        return None
    tree = BTree(pager, 1)
    every_page_is_used_once(pager, tree)
    found = dict(tree.scan())
    assert found in history[-2:]
    return found
```

`check` allows exactly two answers: the last state that was committed, or the one that was being committed at that moment. If `commit` has returned, only one is allowed. That's the promise of a transaction, as a line of Python.

The power is cut a second time, soon after the restart. Programs are often most fragile right after a crash.

There's also a test with a real process, a real file and a real `kill`. It's the least nasty of all, but it runs on the real `disk.py`, which the simulation leaves out.

## Step 5: what safety costs

`fsync` waits for a machine. Loading 20,000 rows, with a commit after every N rows:

```text
commit after every row        5.6 s
             every 10 rows    1.1 s
             every 100 rows   0.6 s
             every 10,000     0.4 s
```

This is a virtual machine with a fast disk. On a spinning disk, the first line can be a hundred times slower. This is the most common reason for "the database is slow": thousands of small transactions that should have been one.

On a Mac, `fsync` hands the data to the disk, but the disk may keep it in its own memory for a while. `F_FULLFSYNC` waits until it's really written. `disk.py` takes care of that.

## Step 6: savepoints

A statement can fail in the middle. If a transaction has already changed three things, only the fourth should be taken back. The pager keeps changed pages in **layers**:

```python
def savepoint(self) -> None:
    """From here on, changes can be taken back alone."""
    self._layers.append({})

def release(self) -> None:
    """Keep the changes since the savepoint, as a part of the transaction."""
    self._layers[-2].update(self._layers.pop())

def undo(self) -> None:
    """Take back the changes since the savepoint."""
    self._layers.pop()
```

`edit` copies a page into the top layer, and `get` looks from the top down. To keep the changes, merge the top layer into the one below. To take them back, throw it away. This is so short because `edit` has always made copies.

## Step 7: when the disk says no

```python
def commit(self) -> None:
    self._check_health()
    while len(self._layers) > 1:
        self.release()
    changed = self._layers[0]
    if not changed:
        return
    try:
        self._wal.commit({no: page.seal() for no, page in changed.items()})
        self.writes += len(changed)
        self._clean.update(changed)
        self._layers = [{}]
        self._forget()
        if len(self._wal) >= self._checkpoint:
            self._wal.checkpoint(self._file)
    except OSError:
        self._broken = True  # nobody knows what has reached the disk. Only reading it again can tell
        raise
```

What if the disk is full, or `fsync` reports an error? It's tempting to try again. Don't. On Linux, after a failed `fsync`, the system may mark the data as written although it isn't. The second `fsync` then succeeds, and the data is gone. PostgreSQL trusted a second try for 20 years, until this was noticed in 2018.

After an error, nobody knows what's on the disk. The only way to know is to read it. So the pager refuses to go on, and you have to open the file again. That runs the recovery, which can deal with everything.

> [!PITFALL]
> All changed pages of a transaction stay in memory until the commit. For a very large transaction, that's a lot of memory. Real databases write them to the log early, without the mark.

## Practice

**1.** Two programs open the same file at the same moment. What could go wrong, and what does coaldb do about it?

:::answer
Each would have its own cache and its own idea of where the log ends. They'd write over each other's frames. `RealFile` takes a lock with `flock` when it opens a file, and the second program gets a message: "people.coal is open in another program". The system gives the lock back when a process ends, even if it's killed. A lock file that you create yourself would stay behind.
:::

**2.** After many deletions, the pages are half empty. Write `compact(source, target)`, which makes a copy without holes.

:::solution
```python
def compact(source: Path, target: Path) -> None:
    """A copy without holes. The keys come in order, so the new pages are full."""
    old, new = Pager(source), Pager(target)
    tree = BTree.create(new)
    for n, (key, value) in enumerate(BTree(old, 1).scan()):
        tree.put(key, value)
        if n % 10_000 == 0:
            new.commit()
    new.commit()
    new.close()
    old.close()
```

In a test, 2,465,792 bytes became 1,544,192. The commit after every 10,000 rows keeps the memory small. SQLite calls this `VACUUM INTO`.
:::

**3.** The commit writes all frames and then calls `sync` **once**. Shouldn't the pages be safe before the mark is written?

:::answer
That would be needed if the mark were believed blindly. Here, the checksum of the last frame includes all the frames before it. If one of them didn't arrive, the sum is wrong, and the mark doesn't count. So one `sync` is enough, and each commit takes half the time.
:::

## The files

:::solution src/coaldb/disk.py
```python
"""The five things that coaldb asks of a file. The tests bring a disk of their own, which can lose power."""

import fcntl
import os
import sys
from pathlib import Path
from typing import Protocol

from coaldb.errors import DatabaseError


class File(Protocol):
    def size(self) -> int: ...
    def read(self, at: int, size: int) -> bytes: ...
    def write(self, at: int, data: bytes) -> None: ...
    def truncate(self) -> None: ...
    def sync(self) -> None: ...
    def close(self) -> None: ...


class Disk(Protocol):
    def open(self, path: Path) -> File: ...


class RealFile:
    def __init__(self, path: Path) -> None:
        self._path = path
        is_new = not path.exists()
        self._file = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(self._file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(self._file)
            raise DatabaseError(f"{path} is open in another program") from None
        if is_new:  # the name is stored in the directory, which has to reach the disk as well
            directory = os.open(path.parent, os.O_RDONLY)
            os.fsync(directory)
            os.close(directory)

    def size(self) -> int:
        return os.fstat(self._file).st_size

    def read(self, at: int, size: int) -> bytes:
        return os.pread(self._file, size, at)

    def write(self, at: int, data: bytes) -> None:
        rest = memoryview(data)
        while rest:  # a nearly full disk may take only a part
            n = os.pwrite(self._file, rest, at)
            rest, at = rest[n:], at + n

    def truncate(self) -> None:
        os.ftruncate(self._file, 0)

    def sync(self) -> None:
        """Come back when the data is on the disk, and not only on its way."""
        if sys.platform == "darwin":  # fsync on a Mac doesn't empty the cache of the disk itself
            fcntl.fcntl(self._file, fcntl.F_FULLFSYNC)
        else:
            os.fsync(self._file)

    def close(self) -> None:
        os.close(self._file)


class RealDisk:
    def open(self, path: Path) -> File:
        return RealFile(path)
```
:::

:::solution src/coaldb/wal.py
```python
"""The write-ahead log. New versions of pages go here first, one after the other.

A frame is a page with 12 bytes in front: the number of the page, 1 if a transaction is complete with this frame,
and a checksum. Each checksum continues the one before, so a frame only counts if all frames before it are whole.
"""

import struct
import zlib
from collections.abc import Mapping

from coaldb.disk import File
from coaldb.page import PAGE_SIZE

_frame = struct.Struct("<III")
FRAME_SIZE = _frame.size + PAGE_SIZE


class Wal:
    def __init__(self, file: File) -> None:
        """Read what the last run has left behind, up to the last complete transaction."""
        self._file = file
        self._where: dict[int, int] = {}  # the newest version of each page
        self._end = self._sum = 0
        waiting: dict[int, int] = {}
        at = checksum = 0
        while len(frame := file.read(at, FRAME_SIZE)) == FRAME_SIZE:
            no, complete, expected = _frame.unpack_from(frame)
            checksum = zlib.crc32(frame[_frame.size :], zlib.crc32(frame[:8], checksum))
            if checksum != expected:
                break
            waiting[no] = at
            at += FRAME_SIZE
            if complete:
                self._where.update(waiting)
                waiting.clear()
                self._end, self._sum = at, checksum

    def __len__(self) -> int:
        return self._end // FRAME_SIZE

    def read(self, no: int) -> bytes | None:
        at = self._where.get(no)
        return None if at is None else self._file.read(at + _frame.size, PAGE_SIZE)

    def commit(self, pages: Mapping[int, bytes]) -> None:
        """When this returns, the transaction is safe. If it doesn't return, it may be there or not, but never half."""
        out = bytearray()
        checksum = self._sum
        where: dict[int, int] = {}
        for i, (no, data) in enumerate(pages.items(), 1):
            head = struct.pack("<II", no, i == len(pages))
            checksum = zlib.crc32(data, zlib.crc32(head, checksum))
            where[no] = self._end + len(out)
            out += head + struct.pack("<I", checksum) + data
        self._file.write(self._end, bytes(out))
        self._file.sync()
        self._end += len(out)
        self._sum = checksum
        self._where.update(where)

    def checkpoint(self, target: File) -> None:
        """Bring the newest versions home into the database file, and start again."""
        for no, at in sorted(self._where.items()):
            target.write(no * PAGE_SIZE, self._file.read(at + _frame.size, PAGE_SIZE))
        target.sync()  # first the pages have to be safe at home,
        self._file.truncate()  # and only then may the log go
        self._file.sync()
        self._where.clear()
        self._end = self._sum = 0

    def close(self) -> None:
        self._file.close()
```
:::

:::solution src/coaldb/pager.py
```python
"""The file as numbered pages, with transactions. Changes stay in memory until commit."""

import struct
from collections import OrderedDict
from pathlib import Path

from coaldb.disk import Disk, RealDisk
from coaldb.errors import CorruptError, DatabaseError
from coaldb.page import FREE, PAGE_SIZE, Page
from coaldb.wal import Wal

# Page 0 describes the file. After its checksum: the magic, how many pages there are, the first free one
MAGIC = b"coaldb 1"
_meta = struct.Struct("<8sII")


class Pager:
    def __init__(self, path: Path, cache: int = 2000, disk: Disk | None = None, checkpoint: int = 1000) -> None:
        self.reads = self.writes = 0
        self._cache = cache
        self._checkpoint = checkpoint  # so many frames may gather in the log
        self._clean: OrderedDict[int, Page] = OrderedDict()
        self._layers: list[dict[int, Page]] = [{}]  # changed pages: the transaction, then its savepoints
        self._broken = False
        disk = disk or RealDisk()
        self._file = disk.open(path)
        magic = self._file.read(4, len(MAGIC))
        if magic != MAGIC and any(magic):
            self._file.close()
            raise DatabaseError(f"{path} isn't a coaldb file")
        self._wal = Wal(disk.open(path.with_name(path.name + "-wal")))
        if not self._file.size() and self._wal.read(0) is None:
            self._layers[0][0] = Page(bytes(PAGE_SIZE))
            self._set_meta(1, 0)
            self.commit()

    @property
    def meta(self) -> tuple[int, int]:
        """How many pages there are, and the first free one."""
        _, pages, free = _meta.unpack_from(self.get(0).data, 4)
        return pages, free

    def _set_meta(self, pages: int, free: int) -> None:
        _meta.pack_into(self.edit(0).data, 4, MAGIC, pages, free)

    def get(self, no: int) -> Page:
        """A page for reading. To change it, take it from edit."""
        for layer in reversed(self._layers):
            if no in layer:
                return layer[no]
        page = self._clean.get(no)
        if page is None:
            page = self._clean[no] = self._load(no)
            self._forget()
        else:
            self._clean.move_to_end(no)
        return page

    def _forget(self) -> None:
        while len(self._clean) > self._cache:
            self._clean.popitem(last=False)

    def _load(self, no: int) -> Page:
        self._check_health()
        self.reads += 1
        page = Page(self._wal.read(no) or self._file.read(no * PAGE_SIZE, PAGE_SIZE))
        if len(page.data) != PAGE_SIZE or not page.is_sound():
            raise CorruptError(f"page {no} is damaged")
        return page

    def _check_health(self) -> None:
        if self._broken:
            raise DatabaseError("the disk has failed. Close the database, and open it again")

    def edit(self, no: int) -> Page:
        """A page for changing. The version before stays as it is, in case this is taken back."""
        page = self._layers[-1].get(no)
        if page is None:
            page = self._layers[-1][no] = Page(self.get(no).data)
        return page

    def allocate(self, kind: int) -> int:
        """An empty page: one that was freed before, or a new one at the end."""
        pages, free = self.meta
        if free:
            self._set_meta(pages, self.get(free).link)
            no = free
        else:
            self._set_meta(pages + 1, 0)
            no = pages
        self._layers[-1][no] = Page.new(kind)
        return no

    def free(self, no: int) -> None:
        pages, free = self.meta
        self._layers[-1][no] = Page.new(FREE, link=free)
        self._set_meta(pages, no)

    def savepoint(self) -> None:
        """From here on, changes can be taken back alone."""
        self._layers.append({})

    def release(self) -> None:
        """Keep the changes since the savepoint, as a part of the transaction."""
        self._layers[-2].update(self._layers.pop())

    def undo(self) -> None:
        """Take back the changes since the savepoint."""
        self._layers.pop()

    def commit(self) -> None:
        self._check_health()
        while len(self._layers) > 1:
            self.release()
        changed = self._layers[0]
        if not changed:
            return
        try:
            self._wal.commit({no: page.seal() for no, page in changed.items()})
            self.writes += len(changed)
            self._clean.update(changed)
            self._layers = [{}]
            self._forget()
            if len(self._wal) >= self._checkpoint:
                self._wal.checkpoint(self._file)
        except OSError:
            self._broken = True  # nobody knows what has reached the disk. Only reading it again can tell
            raise

    def rollback(self) -> None:
        self._layers = [{}]

    def close(self) -> None:
        """What isn't committed is gone."""
        try:
            if not self._broken:
                self._wal.checkpoint(self._file)
        finally:
            self._wal.close()
            self._file.close()
```
:::

:::solution src/coaldb/cli.py
```python
"""coaldb load people.csv people.coal"""

import argparse
import csv
import sys
import time
from pathlib import Path

from coaldb.btree import BTree
from coaldb.errors import CorruptError, DatabaseError
from coaldb.page import PAGE_SIZE
from coaldb.pager import Pager
from coaldb.records import Value, decode_row, encode_key, encode_row

ROOT = 1  # the only tree in the file, for now


def typed(text: str) -> Value:
    """What a field of a CSV file probably means."""
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text or None


def load(source: Path, tree: BTree, every: int) -> int:
    """One row for each line. The key is the number in the first column."""
    n = 0
    with source.open(newline="") as file:
        reader = csv.reader(file)
        next(reader, None)  # the names of the columns
        for fields in reader:
            row = [typed(f) for f in fields]
            tree.put(encode_key(row[:1]), encode_row(row))
            n += 1
            if n % every == 0:
                tree.pager.commit()
                print(f"\r{n} rows are safe", end="", flush=True)
    print()
    tree.pager.commit()
    return n


def check(pager: Pager) -> int:
    """Every page has to be used exactly once: page 0, the tree, or the list of free pages."""
    tree = BTree(pager, ROOT)
    used = [0, *tree.pages()]
    pages, free = pager.meta
    while free and len(used) <= pages:
        used.append(free)
        free = pager.get(free).link
    if sorted(used) != list(range(pages)):
        raise CorruptError("some pages are lost, or used twice")
    return sum(1 for _ in tree.scan())


def show_page(pager: Pager, no: int) -> None:
    page = pager.get(no)
    print(f"page {no}: kind {page.kind}, {page.count} cells, {page.room} bytes free, link {page.link}")
    for i, (key, value) in enumerate(page.cells()):
        print(f"  {i:3}  {key.hex(' ', -4)}  {value[:60]!r}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="coaldb")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("load", help="make a new file from a CSV file")
    p.add_argument("csv", type=Path)
    p.add_argument("file", type=Path)
    p.add_argument("--every", type=int, default=10_000, metavar="N", help="commit after so many rows")
    p = sub.add_parser("get", help="find a row by its number")
    p.add_argument("file", type=Path)
    p.add_argument("id", type=int)
    p.add_argument("last", type=int, nargs="?", help="and all the rows up to this one")
    p = sub.add_parser("page", help="look inside a page")
    p.add_argument("file", type=Path)
    p.add_argument("no", type=int)
    p = sub.add_parser("check", help="look for damage")
    p.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "load":
            if args.file.exists():
                raise DatabaseError(f"{args.file} exists already")
        elif not args.file.exists():
            raise DatabaseError(f"there's no file {args.file}")
        pager = Pager(args.file)
        start = time.perf_counter()
        if args.command == "load":
            n = load(args.csv, BTree.create(pager), args.every)
            print(f"{n} rows in {pager.meta[0]} pages, {pager.meta[0] * PAGE_SIZE // 1024} KB")
        elif args.command == "get":
            first, last = encode_key([args.id]), encode_key([(args.last or args.id) + 1])
            for _, value in BTree(pager, ROOT).scan(first, last):
                print(decode_row(value))
            print(f"{pager.reads} pages read, {(time.perf_counter() - start) * 1000:.1f} ms")
        elif args.command == "check":
            print(f"{check(pager)} rows, no damage")
        else:
            show_page(pager, args.no)
        pager.close()
    except (DatabaseError, OSError) as e:
        sys.exit(f"coaldb: {e}")
```
:::

:::solution tests/simdisk.py
```python
"""A disk in memory that can lose its power at any moment, and is as nasty about it as a real one."""

import random
from pathlib import Path

SECTOR = 512


class PowerCut(Exception):
    pass


class SimFile:
    def __init__(self, disk: "SimDisk", safe: bytes = b"") -> None:
        self._disk = disk
        self.safe = safe  # what is really on the disk
        self.now = bytearray(safe)  # what the program sees
        self.waiting: list[tuple[int, bytes] | None] = []  # writes since the last sync. None is a truncate

    def size(self) -> int:
        return len(self.now)

    def read(self, at: int, size: int) -> bytes:
        return bytes(self.now[at : at + size])

    def write(self, at: int, data: bytes) -> None:
        for start in range(0, len(data), SECTOR):
            self.waiting.append((at + start, data[start : start + SECTOR]))
        apply(self.now, (at, data))
        self._disk.tick()

    def truncate(self) -> None:
        self.waiting.append(None)
        self.now.clear()
        self._disk.tick()

    def sync(self) -> None:
        self._disk.tick()
        self.safe = bytes(self.now)
        self.waiting.clear()

    def close(self) -> None:
        pass


def apply(data: bytearray, change: tuple[int, bytes] | None) -> None:
    if change is None:
        data.clear()
        return
    at, new = change
    if len(data) < at:
        data.extend(bytes(at - len(data)))
    data[at : at + len(new)] = new


class SimDisk:
    def __init__(self, files: dict[str, bytes] | None = None, cut_after: int | None = None) -> None:
        self.files = {name: SimFile(self, data) for name, data in (files or {}).items()}
        self.steps = 0
        self.cut_after = cut_after

    def open(self, path: Path) -> SimFile:
        return self.files.setdefault(path.name, SimFile(self))

    def tick(self) -> None:
        self.steps += 1
        if self.steps == self.cut_after:
            raise PowerCut

    def after_the_cut(self, rng: random.Random, cut_after: int | None = None) -> "SimDisk":
        """What a new start finds. Of the writes that nobody waited for, any may have arrived, in any order."""
        left = {}
        for name, file in self.files.items():
            data = bytearray(file.safe)
            chance = rng.choice([0, 0.1, 0.5, 0.9, 1])
            for change in file.waiting:
                if rng.random() < chance:
                    apply(data, change)
            left[name] = bytes(data)
        return SimDisk(left, cut_after)
```
:::

:::solution tests/test_crash.py
```python
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest
from simdisk import PowerCut, SimDisk
from test_btree import every_page_is_used_once

from coaldb.btree import BTree
from coaldb.errors import DatabaseError
from coaldb.page import LEAF
from coaldb.pager import Pager

PATH = Path("x.coal")
type State = dict[bytes, bytes]


def work(disk: SimDisk, seed: int, history: list[State]) -> None:
    """Some transactions on a tree. Each state is noted just before its commit, and `None` right after it."""
    rng = random.Random(seed)
    pager = Pager(PATH, cache=5, disk=disk, checkpoint=30)
    if pager.meta[0] == 1:
        assert pager.allocate(LEAF) == 1
        history.append({})
        pager.commit()
    tree = BTree(pager, 1)
    state = dict(tree.scan())
    for _ in range(12):
        for _ in range(rng.randrange(1, 40)):
            key = b"%03d" % rng.randrange(150)
            if rng.random() < 0.6:
                state[key] = rng.randbytes(rng.choice([10, 200, 5000]))
                tree.put(key, state[key])
            else:
                state.pop(key, None)
                tree.delete(key)
        history.append(dict(state))
        pager.commit()
        history.append(dict(state))
    pager.close()


def check(disk: SimDisk, history: list[State]) -> State | None:
    """The file has to hold the last state that was committed, or the one that was being committed."""
    pager = Pager(PATH, disk=disk)
    if pager.meta[0] == 1:
        assert len(history) <= 1
        return None
    tree = BTree(pager, 1)
    every_page_is_used_once(pager, tree)
    found = dict(tree.scan())
    assert found in history[-2:]
    return found


@pytest.mark.parametrize("seed", range(4))
def test_a_power_cut_at_any_moment(seed):
    whole = SimDisk()
    work(whole, seed, [])
    for cut in range(1, whole.steps + 1):
        rng = random.Random(f"{seed} {cut}")
        disk, history = SimDisk(cut_after=cut), list[State]()
        with pytest.raises(PowerCut):
            work(disk, seed, history)
        after = disk.after_the_cut(rng)
        left = {name: file.safe for name, file in after.files.items()}
        found = check(after, history)
        # And the power goes a second time, while the program works on after the first
        again, more = SimDisk(left, cut_after=rng.randrange(1, 12)), [found] if found is not None else []
        with pytest.raises(PowerCut):
            work(again, seed + 100, more)
        check(again.after_the_cut(rng), more)


class FullDisk(SimDisk):
    full = False

    def tick(self) -> None:
        if self.full:
            raise OSError(28, "No space left on device")


def test_after_a_failed_commit_nothing_is_trusted():
    disk = FullDisk()
    pager = Pager(PATH, disk=disk)
    tree = BTree.create(pager)
    tree.put(b"a", b"1")
    pager.commit()
    tree.put(b"b", b"2")
    disk.full = True
    with pytest.raises(OSError, match="No space"):
        pager.commit()
    disk.full = False
    with pytest.raises(DatabaseError, match="open it again"):
        pager.commit()
    assert dict(BTree(Pager(PATH, disk=SimDisk({n: f.safe for n, f in disk.files.items()})), 1).scan()) == {b"a": b"1"}


def test_savepoints(tmp_path):
    pager = Pager(tmp_path / "x.coal")
    tree = BTree.create(pager)
    tree.put(b"a", b"1")
    pager.savepoint()
    for i in range(500):
        tree.put(b"%d" % i, b"2" * 50)
    pager.undo()
    assert list(tree.scan()) == [(b"a", b"1")]
    pager.savepoint()
    tree.put(b"b", b"3")
    pager.release()
    pager.commit()
    assert list(tree.scan()) == [(b"a", b"1"), (b"b", b"3")]
    every_page_is_used_once(pager, tree)


def test_two_programs_cannot_open_the_same_file(tmp_path):
    pager = Pager(tmp_path / "x.coal")
    with pytest.raises(DatabaseError, match="another program"):
        Pager(tmp_path / "x.coal")
    pager.close()
    Pager(tmp_path / "x.coal").close()


CHILD = """
import sys, pathlib
from coaldb.btree import BTree
from coaldb.pager import Pager
pager = Pager(pathlib.Path(sys.argv[1]), checkpoint=50)
tree = BTree.create(pager)
for i in range(1_000_000):
    tree.put(b"%08d" % i, b"x" * 100)
    pager.commit()
    print(i, flush=True)
"""


def test_kill_a_real_process_on_a_real_disk(tmp_path):
    child = subprocess.Popen([sys.executable, "-c", CHILD, tmp_path / "x.coal"], stdout=subprocess.PIPE, text=True)
    assert child.stdout
    for line in child.stdout:
        if int(line) >= 300:
            child.kill()
            break
    said = [int(line), *map(int, child.stdout.read().split())]
    child.wait()
    assert os.path.getsize(tmp_path / "x.coal-wal") > 0
    pager = Pager(tmp_path / "x.coal")
    n = len(list(BTree(pager, 1).scan()))
    assert n - 1 in (said[-1], said[-1] + 1)
    every_page_is_used_once(pager, BTree(pager, 1))
```
:::

:::solution The measurement: naive.py
```python
"""Leave out one safety measure at a time, and count the power cuts that destroy something."""

import random
import sys
from pathlib import Path

sys.path.insert(0, "tests")
from simdisk import PowerCut, SimDisk
from test_crash import check, work

from coaldb.page import PAGE_SIZE
from coaldb.wal import Wal

home = None  # the database file


def commit_in_place(self, pages):
    for no, data in pages.items():
        home.write(no * PAGE_SIZE, data)
    home.sync()


def commit_without_waiting(self, pages, commit=Wal.commit):
    sync, self._file.sync = self._file.sync, lambda: None
    commit(self, pages)
    self._file.sync = sync


def checkpoint_without(which):
    def checkpoint(self, target):
        for no, at in sorted(self._where.items()):
            target.write(no * PAGE_SIZE, self._file.read(at + 12, PAGE_SIZE))
        if which != "home":
            target.sync()
        self._file.truncate()
        if which != "log":
            self._file.sync()
        self._where.clear()
        self._end = self._sum = 0

    return checkpoint


def run(name, **changes):
    global home
    old = {k: getattr(Wal, k) for k in changes}
    for k, v in changes.items():
        setattr(Wal, k, v)
    whole = SimDisk()
    home = whole.open(Path("x.coal"))
    work(whole, 1, [])
    bad = total = 0
    for cut in range(1, whole.steps + 1):
        for again in range(4):
            rng = random.Random(f"{cut} {again}")
            disk, history = SimDisk(cut_after=cut), []
            home = disk.open(Path("x.coal"))
            try:
                work(disk, 1, history)
            except PowerCut:
                pass
            after = disk.after_the_cut(rng)
            home = after.open(Path("x.coal"))
            total += 1
            try:
                check(after, history)
            except Exception:
                bad += 1
    for k, v in old.items():
        setattr(Wal, k, v)
    print(f"{name:45} {bad:4} of {total}")


run("no log, each page goes to its place at once", commit=commit_in_place, checkpoint=lambda self, target: None)
run("commit doesn't wait for the disk", commit=commit_without_waiting)
run("the log goes before the pages are safe", checkpoint=checkpoint_without("home"))
run("nobody waits until the log is empty", checkpoint=checkpoint_without("log"))
run("coaldb as it is")
```
:::

`fcntl` is only there on Linux and macOS. On Windows, use WSL.

## Self-check

> [!CHECK]
> - What does a disk promise after `write`, and what after `fsync`?
> - Why is a transaction with 500 pages all or nothing?
> - Why must the log be emptied only after the pages are safe in the database file?
> - What should a program do when `fsync` fails?

## Checkpoint

You have storage that you can trust: a sorted tree with transactions that survive a power cut at any moment. Next: [F3.4: Understanding SQL](/tracks/python-full-scale/f3-4-understanding-sql) gives it a language.
