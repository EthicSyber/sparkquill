---
title: "F3.3: Fewer reads"
group: "Level 3: Engine (peatbed)"
summary: Give each file a filter so that most of them are never read, merge files in levels, and see what happens when a deletion is thrown away too early.
decks: [nosql]
labs: [linux-processes]
tags: [nosql, python]
---
## What you'll build

After 500,000 writes to 100,000 keys, there are more than fifty tables. For one key, the program asks one after the other. This lesson has two cures. The last two columns say how many blocks are read for one key, and how long it takes, for keys that are there and for keys that aren't:

```text
$ python -m lab.levels
                     writing    written     on disk     reads: there     not there
only level 0             5 s      2.1 x       59 MB   10.38   167 µs   53.00   929 µs
and filters              5 s      2.1 x       59 MB    1.01    37 µs    0.44   109 µs
and levels              13 s      5.7 x       15 MB    0.93    17 µs    0.02     6 µs
```

The filters take away nearly all useless reads. The levels make the data small again, and reading fast. But look at the first two numbers: everything now has to be written more than once. That's the bargain of this lesson, and of every database of this kind.

## What you'll learn

- To build a **Bloom filter** yourself
- **Compaction**: merging sorted files, and levels that keep it cheap
- **Write amplification**, and what you get for it
- When a deletion may really go

## Step 1: surely not in here

You know Bloom filters from F2.3. Now you write one:

```python
"""A Bloom filter: "surely not in here", or "maybe". Ten bits for each key, and seven of them are looked at."""

from collections.abc import Iterable, Iterator
from hashlib import blake2b

BITS, LOOKS = 10, 7


def spots(key: bytes, size: int) -> Iterator[int]:
    """Seven places out of two numbers. That's as good as seven independent ones, and much faster."""
    both = int.from_bytes(blake2b(key, digest_size=8).digest())
    first, step = both >> 32, both & 0xFFFFFFFF | 1
    return ((first + n * step) % size for n in range(LOOKS))


def make(keys: Iterable[bytes], count: int) -> bytes:
    bits = bytearray(count * BITS // 8 + 8)
    for key in keys:
        for spot in spots(key, len(bits) * 8):
            bits[spot >> 3] |= 1 << (spot & 7)
    return bytes(bits)


def maybe(bits: bytes, key: bytes) -> bool:
    return all(bits[spot >> 3] >> (spot & 7) & 1 for spot in spots(key, len(bits) * 8))
```

Ten bits for each key and seven looks give about one wrong "maybe" in a hundred. You'd need seven hash functions, but it works just as well to calculate two numbers and add the second one again and again.

Each table gets such a filter when it's written. It's next to the index, and it's loaded with it. So for a megabyte of data, there are about 11 KB more in memory. In `find`, one condition is new:

```python
def find(self, key: bytes) -> Change | None:
    """The change to this key, if there's one in here. Reads one block, or none."""
    n = bisect_right(self.firsts, key) - 1
    if n >= 0 and filter.maybe(self.filter, key):
        for change in unpack(self.body(*self.places[n])):
            if change[0] == key:
                return change
    return None
```

Look at the row "and filters", at the keys that aren't there. Without filters, 53 blocks are read for nothing. With them, it's about one block for every two keys. That's exactly what you'd expect: 53 tables, and a hundredth of them is wrong.

But the time in that column isn't zero. Asking 53 filters takes a while, too. And on the disk, there's four times as much as necessary, since five values of each key are stored. A filter doesn't help with that.

## Step 2: merge

Merging sorted files is easy, because you never need more than one line of each in your hand. Take the smallest key from all of them, and if several have it, the newest file wins:

```python
def merge(tables: Iterable[Iterable[Change]]) -> Iterator[Change]:
    """The newest table comes first. Of each key, only the newest change is left."""

    def with_age(age: int, table: Iterable[Change]) -> Iterator[tuple[bytes, int, bytes | None]]:
        for key, value in table:
            yield key, age, value

    last = None
    for key, _, value in heapq.merge(*(with_age(age, table) for age, table in enumerate(tables))):
        if key != last:
            yield key, value
        last = key
```

`heapq.merge` does the work. The tables are numbered from new to old, so for the same key, the newest one comes first, and all others after it are dropped.

If you merged everything into one large file each time, reading would be perfect, and you'd write all the data again and again. So there are **levels**:

- **Level 0** has the tables as they come from memory. They overlap: each may have any key.
- **Level 1** has tables that **don't** overlap. Each key can only be in one. All of them together have about 4 MB.
- **Level 2** is the same, but ten times larger. And so on.

When there are four tables on level 0, they're merged with those of level 1 that have the same range of keys. When level 1 gets too large, one of its tables moves on to level 2:

```python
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
```

With ten times more on each level, a terabyte needs six or seven. And to find a key, you ask level 0, and then **one** table on each level:

```python
def could_have(levels: list[list[Table]], key: bytes) -> Iterator[Table]:
    yield from levels[0]
    for level in levels[1:]:
        n = bisect_right(level, key, key=lambda table: table.first) - 1
        if n >= 0 and key <= level[n].last:
            yield level[n]
```

## Step 3: while everybody works

A merge of large files takes seconds. Nobody should wait for it:

```python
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
```

The long part runs without the lock `writing`. That's possible because the old tables never change. New ones may come to level 0 meanwhile, but they're newer than everything that's merged here, so the result stays right. Only the switch at the end needs the lock, and it's a matter of a few milliseconds.

And if somebody is just reading from an old table while it's removed? On Linux and macOS, a file that's open stays there until the last one closes it, even without a name. `self.levels` is replaced as a whole and never changed. Whoever has the old list can go on using it. You'll see in F3.4 how far this carries.

## Step 4: what it costs

"written 5.7 x" in the last row means that for each byte that you store, nearly six are written to the disk: once to the log, once to a table, and then again in each merge. This is called **write amplification**. There are two others: how much is read for one key, and how much space is used for one byte.

You can't have all three small. If you merge less, you write less, and read more. That's why databases let you choose. For a log of events that's written all the time and hardly read, other rules are better than for a list of users.

## Break it: ghosts

A deletion says "this key is gone". It's also called a **tombstone**. When tables are merged and the newest change of a key is a deletion, why write it again? Leave out both, the value and the deletion:

```text
$ python -m lab.ghosts
kept until the deepest level           0 of 10,000 deleted keys are back
thrown away in every merge         5,533 of 10,000 deleted keys are back
```

More than half of the deleted keys are back. The merge only saw some of the tables. An older value of the key was on a deeper level, and nothing covers it any more. Somebody has asked you to delete their data. You did, and a week later it's there again.

A deletion may only go when there's nothing left below:

```python
deepest = n + 2 >= len(self.levels)  # nothing older is left below, so a deletion has done its work
made = []
for piece in pieces(merge(old), 2 * self.room, keep_deleted=not deepest):
```

> [!WARNING]
> With one server, that's all. When the data is on several, there's a second question: have all the others heard of the deletion? In level 4, you'll see dead data come back in Cassandra for that very reason.

```text
$ python -m unittest 2>&1 | tail -3
Ran 14 tests in 2.533s

OK
```

## Practice

**1.** Why does the test compare the store with a simple dictionary, over 20,000 random steps, and not with ten clever examples?

:::answer
Because a dictionary is certainly right, and what you'd think of isn't what breaks. The mistakes in a merge need a special order: a key on three levels, deleted on the middle one, with a merge that only touches two. Random steps get there by themselves. The seed makes it repeatable: the same number, the same steps.
:::

**2.** The filters are in memory. With 100 million keys, how much is that, and where can you save?

:::answer
Ten bits for each key are 125 MB. Most of it belongs to the deepest level, because about nine out of ten keys are there. If nearly all questions are for keys that exist, then the filter of the deepest level helps least: when you get there, the key **is** there. Some databases can leave out the filter on the last level for that reason.
:::

**3.** Write a program that shows for each level how many tables and how many megabytes it has.

:::solution
```python
import sys

from peatbed.disk import Disk
from peatbed.store import Store

for n, level in enumerate(Store(Disk(sys.argv[1])).levels):
    size = sum(table.file.size for table in level)
    print(f"level {n}: {len(level):>4} tables {size / 1e6:>8.1f} MB")
```

If you see many tables on level 0, writing is faster than merging, and reading gets slower and slower. That's the first number to look at in every database of this kind.
:::

## The files

Tables have a filter now, and the state has levels. Begin with an empty folder.

:::solution peatbed/filter.py
```python
"""A Bloom filter: "surely not in here", or "maybe". Ten bits for each key, and seven of them are looked at."""

from collections.abc import Iterable, Iterator
from hashlib import blake2b

BITS, LOOKS = 10, 7


def spots(key: bytes, size: int) -> Iterator[int]:
    """Seven places out of two numbers. That's as good as seven independent ones, and much faster."""
    both = int.from_bytes(blake2b(key, digest_size=8).digest())
    first, step = both >> 32, both & 0xFFFFFFFF | 1
    return ((first + n * step) % size for n in range(LOOKS))


def make(keys: Iterable[bytes], count: int) -> bytes:
    bits = bytearray(count * BITS // 8 + 8)
    for key in keys:
        for spot in spots(key, len(bits) * 8):
            bits[spot >> 3] |= 1 << (spot & 7)
    return bytes(bits)


def maybe(bits: bytes, key: bytes) -> bool:
    return all(bits[spot >> 3] >> (spot & 7) & 1 for spot in spots(key, len(bits) * 8))
```
:::

:::solution peatbed/merge.py
```python
"""Many sorted tables become one stream, and the stream becomes new tables."""

import heapq
from collections.abc import Iterable, Iterator

from .log import Change


def merge(tables: Iterable[Iterable[Change]]) -> Iterator[Change]:
    """The newest table comes first. Of each key, only the newest change is left."""

    def with_age(age: int, table: Iterable[Change]) -> Iterator[tuple[bytes, int, bytes | None]]:
        for key, value in table:
            yield key, age, value

    last = None
    for key, _, value in heapq.merge(*(with_age(age, table) for age, table in enumerate(tables))):
        if key != last:
            yield key, value
        last = key


def pieces(changes: Iterable[Change], size: int, keep_deleted: bool) -> Iterator[list[Change]]:
    """Cut the stream into lists of about `size` bytes."""
    piece, held = [], 0
    for key, value in changes:
        if value is None and not keep_deleted:
            continue
        piece.append((key, value))
        held += len(key) + len(value or b"")
        if held >= size:
            yield piece
            piece, held = [], 0
    if piece:
        yield piece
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
    levels: list[list[str]] = field(default_factory=lambda: [[]])  # level 0: the newest first. Others: by their keys.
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
        if name not in (NAME, state.log, *(table for level in state.levels for table in level)):
            disk.remove(name)
    return state
```
:::

:::solution peatbed/store.py
```python
"""Keys and values that survive a power cut. The newest are in memory, all others in sorted files.

Level 0 has the tables as they came from memory. They overlap, so all of them may have to be asked. On each level
below, every key can only be in one table, and each level is ten times larger than the one above.
"""

import threading
from bisect import bisect_right
from collections.abc import Iterator

from .disk import Disk
from .log import Change, frame, frames, pack, unpack
from .merge import merge, pieces
from .state import load
from .table import Table, write_table

ROOM = 1 << 20  # bytes of changes in memory, before they become a table
CROWD = 4  # tables on level 0, before they're merged into level 1


class Broken(Exception):
    """The disk has failed. What's in memory may be more than what's on the disk, so nothing goes on from here."""


class Store:
    def __init__(self, disk: Disk, room: int = ROOM):
        self.disk, self.room = disk, room
        self.writing, self.syncing = threading.Lock(), threading.Lock()
        self.written = self.synced = 0  # how many changes are in the file, and how many of them are safe
        self.broken = False
        self.state = load(disk)
        self.levels = [[Table(disk, name) for name in level] for level in self.state.levels]
        self.tidying, self.turn = threading.Lock(), {}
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
        """The newest change wins: first memory, then the levels, from new to old."""
        fresh, levels = self.fresh, self.levels
        if key in fresh:
            return fresh[key]
        for table in self.could_have(levels, key):
            if change := table.find(key):
                return change[1]
        return None

    @staticmethod
    def could_have(levels: list[list[Table]], key: bytes) -> Iterator[Table]:
        yield from levels[0]
        for level in levels[1:]:
            n = bisect_right(level, key, key=lambda table: table.first) - 1
            if n >= 0 and key <= level[n].last:
                yield level[n]

    def put(self, key: bytes, value: bytes) -> None:
        self.write([(key, value)])

    def delete(self, key: bytes) -> None:
        self.write([(key, None)])

    def write(self, changes: list[Change]) -> None:
        """All of them or none. When this comes back, they're safe."""
        record, full = frame(pack(changes)), False
        with self.writing:
            self.check()
            self.tried(self.file.write, record)
            self.remember(changes)
            self.written += 1
            mine = self.written
            full = self.size > self.room
            if full:
                with self.syncing:
                    self.tried(self.flush)
        with self.syncing:
            if self.synced < mine:  # else somebody's sync has taken ours along
                self.check()
                upto = self.written
                self.tried(self.file.sync)
                self.synced = upto
        while full and self.tidy():  # whoever fills the memory tidies up. The others go on.
            pass

    def flush(self) -> None:
        """Memory becomes a table, and a new log begins. Until the state is saved, nothing has happened."""
        old, table = self.state.log, self.state.new_name("table")
        write_table(self.disk, table, sorted(self.fresh.items()))
        self.state.log = self.state.new_name("log")
        file = self.disk.append(self.state.log)
        self.state.levels[0].insert(0, table)
        self.state.save(self.disk)
        self.levels = [[Table(self.disk, table), *self.levels[0]], *self.levels[1:]]
        self.fresh, self.size = {}, 0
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
            job = self.job()
            if not job:
                return False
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

    def everything(self) -> dict[bytes, bytes]:
        """All keys and values, in memory. For small stores and tests."""
        found: dict[bytes, bytes | None] = {}
        for level in reversed(self.levels):
            for table in reversed(level):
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

    block, block, ... block, index, filter, end

Each block has about 4 KB of changes. The index has the first key of each block, and where it is.
The filter knows which keys are surely not in here. The end says where the index and the filter are.
"""

import struct
from bisect import bisect_right
from collections.abc import Iterable, Iterator

from . import filter
from .disk import Disk
from .log import Change, frame, frames, pack, unpack

BLOCK = 4096
PLACE = struct.Struct(">QI")
END = struct.Struct(">QII8s")
MARK = b"peatbed2"


class Damaged(Exception):
    """A file isn't what was written."""


def write_table(disk: Disk, name: str, changes: Iterable[Change]) -> None:
    """The changes have to come in order. When this comes back, they're on the disk."""
    file, at, index, block, size = disk.append(name), 0, [], [], 0
    keys: list[bytes] = []

    def end_block() -> None:
        nonlocal at, block, size
        data = frame(pack(block))
        index.append((block[0][0], PLACE.pack(at, len(data))))
        file.write(data)
        at, block, size = at + len(data), [], 0

    for change in changes:
        keys.append(change[0])
        block.append(change)
        size += len(change[0]) + len(change[1] or b"")
        if size >= BLOCK:
            end_block()
    if block:
        end_block()
    data, bits = frame(pack(index)), frame(filter.make(keys, len(keys)))
    file.write(data + bits + END.pack(at, len(data), len(bits), MARK))
    file.sync()
    file.close()


class Table:
    def __init__(self, disk: Disk, name: str):
        self.name, self.file = name, disk.open(name)
        at, size, more, mark = END.unpack(self.file.read(self.file.size - END.size, END.size))
        if mark != MARK:
            raise Damaged(f"{name} isn't a table")
        self.firsts, places = zip(*unpack(self.body(at, size)), strict=True)
        self.places = [PLACE.unpack(place) for place in places]
        self.filter = self.body(at + size, more)
        self.first, self.last = self.firsts[0], list(unpack(self.body(*self.places[-1])))[-1][0]

    def body(self, at: int, size: int) -> bytes:
        for body, _ in frames(self.file.read(at, size)):
            return body
        raise Damaged(f"{self.name}, block at {at}")

    def find(self, key: bytes) -> Change | None:
        """The change to this key, if there's one in here. Reads one block, or none."""
        n = bisect_right(self.firsts, key) - 1
        if n >= 0 and filter.maybe(self.filter, key):
            for change in unpack(self.body(*self.places[n])):
                if change[0] == key:
                    return change
        return None

    def __iter__(self) -> Iterator[Change]:
        for place in self.places:
            yield from unpack(self.body(*place))
```
:::

:::solution tests/test_levels.py
```python
import random
import threading
import unittest
from itertools import pairwise

from peatbed.pretend import Pretend
from peatbed.store import Store


class Levels(unittest.TestCase):
    def test_a_store_and_a_dictionary_say_the_same(self):
        dice, store, true = random.Random(1), Store(Pretend(), room=2000), {}
        for n in range(20_000):
            key = b"%d" % dice.randrange(3000)
            if dice.random() < 0.3:
                store.delete(key)
                true.pop(key, None)
            else:
                store.put(key, value := dice.randbytes(12))
                true[key] = value
            asked = b"%d" % dice.randrange(3000)
            self.assertEqual(store.get(asked), true.get(asked), n)
        self.assertEqual(store.everything(), dict(sorted(true.items())))
        self.assertGreater(len(store.levels), 2)
        self.assertEqual(Store(store.disk).everything(), store.everything())
        for level in store.levels[1:]:
            for left, right in pairwise(level):
                self.assertLess(left.last, right.first)

    def test_a_deletion_ends_on_the_deepest_level(self):
        store = Store(Pretend(), room=2000)
        for action in (lambda key: store.put(key, b"x" * 20), store.delete):
            for n in range(3000):
                action(b"%d" % n)
        self.assertEqual(store.everything(), {})
        self.assertTrue(any(value is None for level in store.levels[:-1] for table in level for _, value in table))
        self.assertFalse(any(value is None for table in store.levels[-1] for _, value in table))

    def test_reading_while_others_write_and_tidy(self):
        store, stop, wrong = Store(Pretend(), room=3000), threading.Event(), []
        store.write([(b"%d" % n, b"0") for n in range(100)])

        def read() -> None:
            dice, seen = random.Random(1), {}
            while not stop.is_set():
                key = b"%d" % dice.randrange(100)
                value = int(store.get(key) or -1)
                if value < seen.get(key, 0):
                    wrong.append((key, seen[key], value))
                seen[key] = value

        crowd = [threading.Thread(target=read) for _ in range(3)]
        [thread.start() for thread in crowd]
        for n in range(1, 150):
            store.write([(b"%d" % key, b"%d" % n) for key in range(100)])
        stop.set()
        [thread.join() for thread in crowd]
        self.assertEqual(wrong, [])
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
        State(levels=[["000007.table"]], last=7).save(disk)
        self.assertEqual(load(disk).last, 7)
        with self.assertRaises(Damaged):
            load(Pretend({NAME: disk.read(NAME)[:-1]}))
```
:::

:::solution lab/ghosts.py
```python
"""What if a deletion is thrown away in every merge?  python -m lab.ghosts"""

from peatbed import store
from peatbed.pretend import Pretend
from peatbed.store import Store


def experiment(name: str) -> None:
    base = Store(Pretend(), room=20_000)
    for n in range(20_000):
        base.put(b"%d" % n, b"secret")
    for n in range(0, 20_000, 2):
        base.delete(b"%d" % n)
    back = sum(base.get(b"%d" % n) is not None for n in range(0, 20_000, 2))
    print(f"{name:<34}{back:>6,} of 10,000 deleted keys are back")


pieces = store.pieces
experiment("kept until the deepest level")
store.pieces = lambda changes, size, keep_deleted: pieces(changes, size, False)
experiment("thrown away in every merge")
```
:::

:::solution lab/levels.py
```python
"""What do levels cost, and what do they save?  python -m lab.levels"""

import random
import tempfile
import time

from peatbed import filter, store
from peatbed.disk import Disk, Reader, Writer
from peatbed.store import Store

KEYS, WRITES, VALUE = 100_000, 500_000, 100

written = reads = 0
real_write, real_read = Writer.write, Reader.read


def write(self: Writer, data: bytes) -> None:
    global written
    written += len(data)
    real_write(self, data)


def read(self: Reader, at: int, size: int) -> bytes:
    global reads
    reads += 1
    return real_read(self, at, size)


Writer.write, Reader.read = write, read


def experiment(name: str) -> None:
    global written, reads
    dice, written = random.Random(1), 0
    with tempfile.TemporaryDirectory(dir=".") as folder:
        disk = Disk(folder)
        base = Store(disk)
        begin = time.perf_counter()
        for _ in range(0, WRITES, 100):
            base.write([(b"user/%08d" % dice.randrange(KEYS), dice.randbytes(VALUE)) for _ in range(100)])
        took = time.perf_counter() - begin
        times = written / (WRITES * (VALUE + 13))
        size = sum(disk.open(name).size for name in disk.names()) / 1e6
        row = f"{name:<20}{took:>6.0f} s{times:>9.1f} x{size:>9.0f} MB"
        for ending in (b"", b"?"):  # keys that are there, and keys that aren't
            reads, begin = 0, time.perf_counter()
            for _ in range(5000):
                base.get(b"user/%08d" % dice.randrange(KEYS) + ending)
            row += f"{reads / 5000:>8.2f}{(time.perf_counter() - begin) / 5000 * 1e6:>6.0f} µs"
        print(row, flush=True)


print(f"{'':<20}{'writing':>8}{'written':>11}{'on disk':>12}{'reads: there':>17}{'not there':>14}")
maybe, crowd = filter.maybe, store.CROWD
filter.maybe, store.CROWD = lambda *_: True, 1 << 30
experiment("only level 0")
filter.maybe = maybe
experiment("and filters")
store.CROWD = crowd
experiment("and levels")
```
:::

Not needed any more: `lab/replace.py`, `lab/start.py`.

## Self-check

> [!CHECK]
> - What does a filter save, and what doesn't it save?
> - Why can a key on level 1 only be in one table?
> - What's the price for reading fast?
> - Under what condition may a deletion be thrown away?

## Checkpoint

Reading takes about one block, for a hundred thousand keys or a hundred million. Now several people come at once. One counts all the money, and the others move it around. In F3.4, everybody gets the moment that they came in, for as long as they like.
