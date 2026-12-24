---
title: "F3.4: One moment for everybody"
group: "Level 3: Engine (peatbed)"
summary: Let people look at the store as it was at one moment while others change it, read ranges in order, and change several keys as if nobody else were there.
decks: [nosql]
labs: [linux-processes]
tags: [nosql, python]
---
## What you'll build

There are 1,000 accounts with 100 each. Four threads move money from one to another, all the time. Meanwhile, somebody counts. It has to be 100,000, always:

```text
$ python -m lab.bank
                                   counted meanwhile   at the end
one by one                         99,976 to 100,047      100,000
in a view                         100,000 to 100,000      100,000
in a view, but moved carelessly   100,002 to 100,008      100,008
```

**One by one** reads account after account. While it's counting, money moves from one that it has seen to one that it hasn't, and is counted twice. The money is all there, but the number is wrong. **In a view** gets it right every time, and nobody has to wait for it.

The third row is another mistake. There the counting is right, and the **moving** is careless. Then the money itself is wrong, for good. Both cures are in this lesson.

## What you'll learn

- **Views**: the whole store as it was at one moment, for free
- Reading ranges in order, from many files at once
- **Optimistic transactions**: read, think, write, and check
- Why "never change anything" pays off again and again

## Step 1: a view costs three references

How do you keep the past? Copying everything would be right, and much too slow. But look at what you have. Tables never change. The list of tables is never changed either, only replaced by a new one. So whoever keeps the old list has the old tables:

```python
class View:
    def __init__(self, number: int, memory: Memory, levels: list[list[Table]]):
        self.number, self.memory, self.levels = number, memory, levels
```

Only the memory is a problem, because it does change. So it no longer throws away old values. Each change gets a number, and a view remembers which number was the last:

```python
def find(self, key: bytes, number: int = NEWEST) -> Change | None:
    """The change to this key that was the newest when `number` was."""
    for at, value in reversed(self.versions.get(key, ())):
        if at <= number:
            return key, value
    return None
```

A view with the number 700 doesn't see change 701, although it's there. When the memory becomes a table, the store takes a new, empty one. The view keeps the old one as long as it needs it.

This has a name: **MVCC**, multi-version concurrency control. It's the snapshot from F1.3, and now you know what it's made of. Those who read never wait for those who write.

> [!PITFALL]
> A view isn't quite free. As long as somebody holds it, the old tables stay on the disk, even if they've been merged and have no name any more. A report that runs for a night can fill a disk like that, and `ls` shows nothing. That's the same in PostgreSQL and MongoDB, where a long transaction keeps old rows alive.

## Step 2: ranges

"All keys that begin with `runs/`" is a question that a dictionary can't answer without looking at everything. Here, everything is sorted. Each source gives its part in order, and `merge` from F3.3 makes one stream out of them:

```python
def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[tuple[bytes, bytes]]:
    """All keys from `start` on and before `end`, in order, with their values."""

    def level_scan(level: list[Table]) -> Iterator[Change]:
        for table in level:
            if table.last >= start and (end is None or table.first < end):
                yield from table.scan(start, end)

    sources = [self.memory.scan(start, end, self.number)]
    sources += [level_scan([table]) for table in self.levels[0]]
    sources += [level_scan(level) for level in self.levels[1:]]
    return ((key, value) for key, value in merge(sources) if value is not None)
```

Nothing is loaded in advance. If you only take the first ten, only a few blocks are read.

```text
$ python -m peatbed data scan runs/
runs/12 x
runs/7 x
runs/9 x
```

Do you see what's wrong here? The keys are bytes, and bytes are compared one by one. `1` comes before `7`, so 12 comes before 7. Whoever wants numbers in the right order has to write them so that their bytes are in order. In F3.6, that's a whole file.

And where does a prefix end? After `runs/` with anything behind it. The first key that doesn't belong to it is `runs0`, since `0` is the byte after `/`:

```python
def after(prefix: bytes) -> bytes | None:
    """The end of everything that begins with this prefix."""
    cut = prefix.rstrip(b"\xff")
    return cut[:-1] + bytes([cut[-1] + 1]) if cut else None
```

## Break it: read, think, write

To move money, you read two accounts, calculate, and write two. In between, somebody else can change one of them. Then you write a number that was calculated from an old one, and their change is gone. This is a **lost update**, and it's the third row above. A few coins are missing or too many. No error, no warning.

A lock around it would help, and then only one could think at a time. There's a better way when people rarely want the same thing. Everybody works as if they were alone, and at the end the store checks whether it was true:

```python
def together[T](self, work: Callable[[Attempt], T]) -> T:
    """Read, think and write as if nobody else were there. `work` may run more than once."""
    while True:
        attempt = Attempt(self.view())
        result = work(attempt)
        if not attempt.changes or self.write(list(attempt.changes.items()), attempt.seen):
            return result
```

An `Attempt` reads from a view and remembers what it has seen. It writes nothing. At the end, all changes go to `write` together, with everything that was seen:

```python
def write(self, changes: list[Change], expected: dict[bytes, bytes | None] | None = None) -> bool:
    """All of them or none. When this comes back, they're safe.

    With `expected`, nothing is written unless these keys still have these values. Then the answer is False."""
    record, full = frame(pack(changes)), False
    with self.writing:
        self.check()
        now = View(self.written, self.memory, self.levels)
        if expected and any(now.get(key) != value for key, value in expected.items()):
            return False
```

If one of the values is different by now, nothing is written, and the work starts again with a new view. That's an **optimistic** transaction. It's what `WATCH` does in Redis, and MongoDB's `with_transaction` works for you in the same way. Now you see why it calls your function a second time.

```python
def move(store: Store, dice: random.Random, safely: bool) -> None:
    source, target = (b"%d" % n for n in dice.sample(range(ACCOUNTS), 2))

    def work(attempt: Attempt) -> None:
        for key, more in ((source, -1), (target, 1)):
            attempt.put(key, b"%d" % (int(attempt.get(key)) + more))

    if safely:
        store.together(work)
```

It's checked under the lock `writing`, but the thinking isn't. The lock is held for microseconds, however long you think.

## Step 3: what's still missing

An attempt remembers the **keys** that it read. If it reads a range, then somebody can add a key to this range, and nobody notices. "There's no open run for this book" can be wrong a moment later. That's **write skew** again, from F1.3. The cure is the same, too: read and write one key that all of them have to touch.

Databases that promise more than that, called *serializable*, remember ranges as well. That's possible, and it costs. Most of them don't do it unless you ask.

```text
$ python -m unittest 2>&1 | tail -3
Ran 18 tests in 2.692s

OK
```

`test_views_stay_as_they_were` holds thirty views from thirty moments, each with a copy in a dictionary. Meanwhile, 6,000 changes go through memory, tables and merges. At any time, each view has to be equal to its copy.

## Practice

**1.** The check compares **values**. Somebody changes an account from 100 to 90 and back to 100 in between. Is that a problem?

:::answer
Not here. The result only depends on the value, and the value is right. It'd be a problem if you had to know that **nothing has happened**, for example for a list of all movements. Then add a counter to the value that goes up with each change. That's the `version` that you had in F1.2.
:::

**2.** A hundred threads all add 1 to the same key with `together`. What happens?

:::answer
It's right, and slow. In each round, one of them gets through, and the others have worked for nothing. Optimistic only pays when people rarely meet. For one hot key, a lock is better, or a command that does everything in one place, like the function in F2.1.
:::

**3.** Write `first(store, prefix, count)`, which returns the first few keys with a prefix. How many blocks does it read?

:::solution
```python
from itertools import islice

def first(store: Store, prefix: bytes, count: int) -> list[bytes]:
    return [key for key, _ in islice(store.scan(prefix, after(prefix)), count)]
```

One block from each source that has something in this range, and more only when `count` needs them. `islice` stops asking, and everything behind it stops as well, because all of it is made of generators.
:::

## The files

:::solution peatbed/__main__.py
```python
"""python -m peatbed FOLDER COMMAND

put KEY VALUE    get KEY    delete KEY    count    scan [PREFIX]
"""

import sys

from .disk import Disk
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
        case ["count"]:
            print(sum(1 for _ in store.scan()))
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution peatbed/memory.py
```python
"""The newest changes, in memory and in order. Older values of a key stay for those who still look at them."""

import threading
from bisect import bisect_left, insort
from collections.abc import Iterator

from .log import Change

NEWEST = 1 << 62


class Memory:
    def __init__(self):
        self.versions: dict[bytes, list[tuple[int, bytes | None]]] = {}  # the newest last
        self.order: list[bytes] = []
        self.size, self.lock = 0, threading.Lock()

    def add(self, number: int, changes: list[Change]) -> None:
        with self.lock:
            for key, value in changes:
                if key not in self.versions:
                    self.versions[key] = []
                    insort(self.order, key)
                self.versions[key].append((number, value))
                self.size += len(key) + len(value or b"")

    def find(self, key: bytes, number: int = NEWEST) -> Change | None:
        """The change to this key that was the newest when `number` was."""
        for at, value in reversed(self.versions.get(key, ())):
            if at <= number:
                return key, value
        return None

    def scan(self, start: bytes = b"", end: bytes | None = None, number: int = NEWEST) -> Iterator[Change]:
        with self.lock:
            stop = len(self.order) if end is None else bisect_left(self.order, end)
            keys = self.order[bisect_left(self.order, start) : stop]
        return (change for key in keys if (change := self.find(key, number)))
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
        self.broken = False
        self.state = load(disk)
        self.levels = [[Table(disk, name) for name in level] for level in self.state.levels]
        self.tidying, self.turn = threading.Lock(), {}
        self.memory = Memory()
        self.recover()

    def recover(self) -> None:
        """Read the log from the beginning. If the end is torn, cut it off: nobody was told that it's there."""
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
        record, full = frame(pack(changes)), False
        with self.writing:
            self.check()
            now = View(self.written, self.memory, self.levels)
            if expected and any(now.get(key) != value for key, value in expected.items()):
                return False
            self.tried(self.file.write, record)
            mine = self.written + 1
            self.memory.add(mine, changes)
            self.written = mine
            full = self.memory.size > self.room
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
        return True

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

    def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[Change]:
        """Begins in the block where `start` has to be."""
        for place in self.places[max(bisect_right(self.firsts, start) - 1, 0) :]:
            for change in unpack(self.body(*place)):
                if end is not None and change[0] >= end:
                    return
                if change[0] >= start:
                    yield change

    def __iter__(self) -> Iterator[Change]:
        return self.scan()
```
:::

:::solution peatbed/view.py
```python
"""The store as it was at one moment.

Tables never change, and memory keeps older values. So a view is three references, and it costs nothing to make.
Old files stay on the disk as long as somebody looks at them, even without a name.
"""

from bisect import bisect_right
from collections.abc import Iterator

from .log import Change
from .memory import Memory
from .merge import merge
from .table import Table


class View:
    def __init__(self, number: int, memory: Memory, levels: list[list[Table]]):
        self.number, self.memory, self.levels = number, memory, levels

    def get(self, key: bytes) -> bytes | None:
        """The newest change wins: first memory, then the levels, from new to old."""
        if change := self.memory.find(key, self.number):
            return change[1]
        for table in self.could_have(key):
            if change := table.find(key):
                return change[1]
        return None

    def could_have(self, key: bytes) -> Iterator[Table]:
        yield from self.levels[0]
        for level in self.levels[1:]:
            n = bisect_right(level, key, key=lambda table: table.first) - 1
            if n >= 0 and key <= level[n].last:
                yield level[n]

    def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[tuple[bytes, bytes]]:
        """All keys from `start` on and before `end`, in order, with their values."""

        def level_scan(level: list[Table]) -> Iterator[Change]:
            for table in level:
                if table.last >= start and (end is None or table.first < end):
                    yield from table.scan(start, end)

        sources = [self.memory.scan(start, end, self.number)]
        sources += [level_scan([table]) for table in self.levels[0]]
        sources += [level_scan(level) for level in self.levels[1:]]
        return ((key, value) for key, value in merge(sources) if value is not None)


def after(prefix: bytes) -> bytes | None:
    """The end of everything that begins with this prefix."""
    cut = prefix.rstrip(b"\xff")
    return cut[:-1] + bytes([cut[-1] + 1]) if cut else None
```
:::

:::solution tests/test_view.py
```python
import random
import threading
import unittest

from peatbed.pretend import Pretend
from peatbed.store import Attempt, Store
from peatbed.view import after


class Views(unittest.TestCase):
    def test_views_stay_as_they_were(self):
        """Views from many moments, each compared with a copy from the same moment, while everything goes on."""
        dice, store, true, held = random.Random(3), Store(Pretend(), room=2000), {}, []
        for n in range(6000):
            key = b"%d" % dice.randrange(800)
            if dice.random() < 0.3:
                store.delete(key)
                true.pop(key, None)
            else:
                store.put(key, value := b"%d" % n)
                true[key] = value
            if n % 200 == 0:
                held.append((store.view(), dict(true)))
            if n % 50 == 0:
                view, then = dice.choice(held)
                start, end = sorted(b"%d" % dice.randrange(800) for _ in range(2))
                expected = {key: value for key, value in sorted(then.items()) if start <= key < end}
                self.assertEqual(dict(view.scan(start, end)), expected)
                self.assertEqual(view.get(start), then.get(start))
        for view, then in held:
            self.assertEqual(list(view.scan()), sorted(then.items()))

    def test_prefixes(self):
        self.assertEqual((after(b"a"), after(b"a\xff"), after(b"\xff"), after(b"")), (b"b", b"b", None, None))
        store = Store(Pretend())
        store.write([(key, b"") for key in (b"a", b"a\xff", b"a\xff\xff", b"b", b"\xff\xff")])
        self.assertEqual([key for key, _ in store.scan(b"a", after(b"a"))], [b"a", b"a\xff", b"a\xff\xff"])
        self.assertEqual([key for key, _ in store.scan(b"\xff", after(b"\xff"))], [b"\xff\xff"])


class Together(unittest.TestCase):
    def test_nothing_is_counted_twice_or_lost(self):
        store = Store(Pretend(), room=500)

        def one_more(attempt: Attempt) -> None:
            attempt.put(b"n", b"%d" % (int(attempt.get(b"n") or 0) + 1))

        crowd = [threading.Thread(target=lambda: [store.together(one_more) for _ in range(100)]) for _ in range(8)]
        [thread.start() for thread in crowd]
        [thread.join() for thread in crowd]
        self.assertEqual(store.get(b"n"), b"800")

    def test_an_attempt_sees_its_own_changes(self):
        store = Store(Pretend())
        store.put(b"a", b"1")

        def work(attempt: Attempt) -> tuple:
            attempt.delete(b"a")
            attempt.put(b"b", b"2")
            return attempt.get(b"a"), attempt.get(b"b"), store.get(b"a"), list(attempt.scan())

        self.assertEqual(store.together(work), (None, b"2", b"1", [(b"b", b"2")]))
```
:::

:::solution lab/bank.py
```python
"""Money moves between 1,000 accounts. How much is there?  python -m lab.bank"""

import random
import threading

from peatbed.pretend import Pretend
from peatbed.store import Attempt, Store

ACCOUNTS = 1000


def move(store: Store, dice: random.Random, safely: bool) -> None:
    source, target = (b"%d" % n for n in dice.sample(range(ACCOUNTS), 2))

    def work(attempt: Attempt) -> None:
        for key, more in ((source, -1), (target, 1)):
            attempt.put(key, b"%d" % (int(attempt.get(key)) + more))

    if safely:
        store.together(work)
    else:
        attempt = Attempt(store.view())
        work(attempt)
        store.write(list(attempt.changes.items()))


def experiment(name: str, safely: bool, count) -> None:
    store, stop = Store(Pretend(), room=50_000), threading.Event()
    store.write([(b"%d" % n, b"100") for n in range(ACCOUNTS)])

    def work(seed: int) -> None:
        dice = random.Random(seed)
        while not stop.is_set():
            move(store, dice, safely)

    crowd = [threading.Thread(target=work, args=[seed]) for seed in range(4)]
    [thread.start() for thread in crowd]
    sums = [count(store) for _ in range(50)]
    stop.set()
    [thread.join() for thread in crowd]
    print(f"{name:<32}{min(sums):>9,} to {max(sums):>7,}{sum(int(value) for _, value in store.scan()):>13,}")


def one_by_one(store: Store) -> int:
    return sum(int(store.get(b"%d" % n)) for n in range(ACCOUNTS))


def in_a_view(store: Store) -> int:
    return sum(int(value) for _, value in store.scan())


print(f"{'':<32}{'counted meanwhile':>20}{'at the end':>13}")
experiment("one by one", True, one_by_one)
experiment("in a view", True, in_a_view)
experiment("in a view, but moved carelessly", False, in_a_view)
```
:::

Not needed any more: `lab/ghosts.py`, `lab/levels.py`.

## Self-check

> [!CHECK]
> - What does a view consist of?
> - What does an old view cost?
> - When does an optimistic transaction begin again?
> - Which kind of mistake does it not see?

## Checkpoint

Everybody sees one moment, and changes don't get lost. But only programs in Python can use it, in one process. In F3.5, peatbed learns a language that hundreds of programs speak already, and gets measured against the original.
