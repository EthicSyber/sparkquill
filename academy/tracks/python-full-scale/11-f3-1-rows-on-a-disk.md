---
title: "F3.1: Rows on a disk"
group: "Level 3: Engine (coaldb)"
summary: Start an SQL database from nothing - turn rows into bytes, pack them into pages, find damage, and make keys that sort like the values they stand for.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

In levels 1 and 2, `import sqlite3` did the hard part. In this level, you write that part. **coaldb** is a database in a single file. It has its own file format, its own SQL, transactions that survive a power cut, joins and indexes, in about 3,000 lines without a single package. When it's done, you won't have to guess any more what a database does with your query.

It starts at the bottom, with rows in a file:

```text
$ coaldb load people.csv people.coal
100000 rows in 1100 pages, 4400 KB
$ coaldb get people.coal 71234
(71234, 'Dan P.', 'Cairo', 261.31)
783 pages read, 227.8 ms
$ coaldb page people.coal 1
page 1: kind 1, 94 cells, 27 bytes free, link 0
    0  20bff000 00000000 008000  (1, 'Kim E.', 'Paris', 853.19)
    1  20c00000 00000000 008000  (2, 'Ben C.', 'Lima', 479.31)
    2  20c00800 00000000 008000  (3, 'Tom B.', 'Cairo', 49.14)
```

783 pages for one row is a lot. That's the problem of the next lesson. This one makes sure that there's something solid to build on.

## What you'll learn

- Why databases read and write in pages
- Turning values into bytes and back, without `pickle`
- Keys whose bytes sort in the same order as the values
- The slotted page, which most databases use in some form
- Noticing damage before it spreads
- Testing against a **model**: a simple thing that's surely right

## Break it: the whole thing as JSON

This is the database that everybody writes first. All rows are in a dictionary, and to save, you write the dictionary to a file. With 100,000 people:

```text
change one row: 334 ms, 4719 KB written
open: 119 ms
```

To change one balance, it writes 4.7 MB. With ten times the rows, it takes ten times as long. And while it's writing, the old file is gone and the new one isn't there yet. A power cut in that third of a second takes everything.

A database has to change **a small part of a file** and leave the rest alone. For that, the file needs places with an address.

## Step 1: pages

We cut the file into pages of 4096 bytes. Page 7 starts at byte 7 × 4096, and that's all there is to its address. Disks and operating systems work in blocks of this size anyway: reading 10 bytes costs as much as reading 4096.

From here on, everything is a page: rows, the search tree, the list of tables. The rest of the program never thinks about bytes in a file, only about pages with numbers.

## Step 2: a row as bytes

```python
def write_varint(out: bytearray, n: int) -> None:
    """7 bits in each byte. The top bit says that there's more."""
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    out.append(n)


def read_varint(data: bytes, at: int) -> tuple[int, int]:
    """The number, and where the next thing starts."""
    n = shift = 0
    while True:
        byte = data[at]
        at += 1
        n |= (byte & 127) << shift
        if byte < 128:
            return n, at
        shift += 7


def encode_row(row: Sequence[Value]) -> bytes:
    out = bytearray()
    for value in row:
        match value:
            case None:
                out.append(NULL)
            case int():
                if not SMALLEST <= value <= LARGEST:
                    raise DatabaseError(f"{value} doesn't fit into 64 bits")
                out.append(INT)
                write_varint(out, value << 1 if value >= 0 else (-value << 1) - 1)  # small numbers stay short
            case float():
                out.append(REAL)
                out += _double.pack(value)
            case str():
                raw = value.encode()
                out.append(TEXT)
                write_varint(out, len(raw))
                out += raw
            case bytes():
                out.append(BLOB)
                write_varint(out, len(value))
                out += value
    return bytes(out)
```

Each value starts with a **tag**, a byte that says what it is. This is `(1, 'Ada', None, 2.5)`:

```text
01 02           an integer, 1
03 03 41 64 61  a text of 3 bytes, Ada
00              NULL
02 00 00 00 00 00 00 04 40   a float
```

The integer uses a **varint**. Each byte holds 7 bits, and the top bit says whether there's another byte. Most numbers in real data are small, so they take one or two bytes and not eight. Negative numbers would have all their high bits set. So the sign moves to the lowest bit: 0, -1, 1, -2 become 0, 1, 2, 3.

Why not `pickle`? It would work, but opening a pickle can run any code that somebody has put into it. A database file is something that people send each other. This format can hold values, and nothing else.

## Step 3: keys that sort

Soon we'll have to keep rows in order, and compare keys very often. It would be good to compare plain bytes, without decoding anything. But bytes that you get from `struct` sort like this:

```text
numbers as "<q":  [0, 256, 1, 2, 300, -2, 255, -1]
numbers as ">q":  [0, 1, 2, 255, 256, 300, -2, -1]
numbers as text:  ['-1', '10', '9']
encode_key:       [-2, -1, 0, 1, 2, 255, 256, 300]
```

`encode_key` makes bytes with one promise: **if a is smaller than b, then the key of a is smaller than the key of b.**

```python
def encode_key(values: Sequence[Value]) -> bytes:
    """Bytes with one promise: comparing two keys gives the same answer as comparing their values.

    The order is NULL, numbers, text, blobs. 1 and 1.0 are the same key.
    """
    out = bytearray()
    for value in values:
        match value:
            case None:
                out.append(0x10)
            case int() | float():
                out.append(0x20)
                near = float(value) + 0.0  # turns -0.0 into 0.0
                (bits,) = struct.unpack(">Q", struct.pack(">d", near))
                bits ^= 0xFFFF_FFFF_FFFF_FFFF if bits >> 63 else 1 << 63
                # A float has 53 bits for the digits. What a large integer loses goes behind it.
                rest = value - int(near) if isinstance(value, int) else 0
                out += struct.pack(">QH", bits, rest + 0x8000)
            case str():
                out.append(0x30)
                out += value.encode().replace(b"\0", b"\0\xff") + b"\0\0"
            case bytes():
                out.append(0x40)
                out += value.replace(b"\0", b"\0\xff") + b"\0\0"
    return bytes(out)
```

- **Kinds:** the first byte sorts NULL before numbers, numbers before texts, and texts before blobs.
- **Numbers:** a float in big-endian order almost sorts correctly. Two things are wrong. The sign bit is 1 for negative numbers, and negative numbers with larger bits are smaller. So for positive numbers we flip the sign, and for negative ones every bit.
- **Large integers:** a float holds 53 bits exactly, and an integer here can have 64. The part that gets lost goes behind it in two more bytes. So 1 and 1.0 have the same key, while 2⁵³ and 2⁵³ + 1 don't.
- **Texts:** a text has to have an end, or `("ab", "c")` and `("a", "bc")` would be the same key. The end is two zero bytes. If there's a zero inside the text, it becomes `00 ff`, so it can't be mistaken for the end.

The test is as direct as the promise. It takes about 430 values, with all the nasty ones, and compares **each with each**:

```python
def test_keys_sort_like_their_values():
    rng = random.Random(2)
    values = INTERESTING + [random_value(rng) for _ in range(400)]
    for a in values:
        for b in values:
            assert (encode_key([a]) < encode_key([b])) == (order(a) < order(b)), (a, b)
```

> [!TIP]
> When a function makes a promise that you can write in one line, don't test examples. Test the promise, with random values and with the nasty ones that you can think of.

## Step 4: many rows in a page

Rows have different lengths. If you put them one after the other, inserting one in the middle moves everything behind it, and to find the fifth you have to read the first four. The answer is as old as databases: the **slotted page**.

```text
"""One page: 4096 bytes that hold cells, sorted by their key.

    0  checksum     4 bytes
    4  kind         1
    6  count        2   how many cells
    8  start        2   where the lowest cell begins
   10  dead         2   bytes of removed cells
   12  link         4   another page, what for depends on the kind
   16  slots        2 for each cell, in the order of the keys
       ... free ...
       cells        growing from the end towards the slots:  key size, value size, key, value
"""
```

The cells grow from the end of the page towards the front, in any order. The slots grow from the front towards the end, two bytes each, **in the order of the keys**. To insert a row in the middle, you put its bytes at the edge of the free space and move a few slots. To search, you jump through the slots, half and half:

```python
def find(self, key: bytes) -> tuple[int, bool]:
    """Where the key is, or where it would go."""
    low, high = 0, self.count
    while low < high:
        middle = (low + high) // 2
        if self.key(middle) < key:
            low = middle + 1
        else:
            high = middle
    return low, low < self.count and self.key(low) == key
```

```python
def insert(self, i: int, key: bytes, value: bytes) -> bool:
    """Put a cell in front of cell i. False means that it doesn't fit."""
    size = 4 + len(key) + len(value)
    if self.room < size + 2:
        return False
    count, start, dead = self._head()
    if start - HEADER - 2 * count < size + 2:
        self.fill(self.cells())
        count, start, dead = self._head()
    start -= size
    _sizes.pack_into(self.data, start, len(key), len(value))
    self.data[start + 4 : start + size] = key + value
    slot, end = HEADER + 2 * i, HEADER + 2 * count
    self.data[slot + 2 : end + 2] = self.data[slot:end]
    _u16.pack_into(self.data, slot, start)
    struct.pack_into("<HHH", self.data, 6, count + 1, start, dead)
    return True
```

Removing a cell only takes out its slot. The bytes stay as a hole, and `dead` counts them. Only when a new cell needs the room does the page get tidied up. Most of the time, nobody has to.

`insert` says `False` if a cell doesn't fit. That isn't an error. It's news for the caller, who has to find another page.

## Step 5: the pager

```python
def get(self, no: int) -> Page:
    """A page for reading. To change it, take it from edit."""
    page = self._dirty.get(no)
    if page is None:
        page = self._clean.get(no)
        if page is None:
            page = self._clean[no] = self._load(no)
            self._forget()
        else:
            self._clean.move_to_end(no)
    return page
```

The pager is the only part that touches the file. It keeps the 2000 pages that were used last. When it needs room, it forgets the one that nobody has asked for in the longest time. Python's `OrderedDict` does that with `move_to_end`.

There are two ways to get a page, and the difference matters:

- `get` gives you a page for reading.
- `edit` gives you a **copy** for changing, and remembers it as changed.

So the old version is still there. To take back all changes, `rollback` throws the copies away. In F3.3, this small decision will carry the whole transaction system.

### Damage

Disks fail quietly. A bit flips, a cable drops something, and the file comes back a little different. Each page starts with a checksum of the rest. It's written with the page and compared when the page is read:

```text
coaldb: page 1 is damaged
```

An error is annoying. A wrong balance that nobody notices, and that ends up in the next five backups, is far worse.

### Freed pages

When a page isn't needed any more, it goes on a list. Page 0 holds the number of the first free page, that one holds the number of the next, and so on. The list needs no space, since it lives in the pages that are free.

## Step 6: test it against something simple

```python
def test_a_page_does_what_a_sorted_list_does():
    rng = random.Random(4)
    page, model = Page.new(LEAF), dict[bytes, bytes]()
    refused = 0
    for _ in range(20_000):
        key = b"%d" % rng.randrange(200)
        i, found = page.find(key)
        assert found == (key in model)
        if found:
            page.remove(i)
            del model[key]
        if rng.random() < 0.6:
            value = rng.randbytes(rng.randrange(80))
            if page.insert(i, key, value):
                model[key] = value
            else:
                refused += 1
                assert page.room < 4 + len(key) + len(value) + 2
        assert page.count == len(model)
    assert page.cells() == sorted(model.items())
    assert refused > 100  # otherwise the page was never full, and the test has tested little
```

The page does complicated things with bytes to behave like a sorted dictionary. Python has dictionaries, and `sorted`. So the test does the same 20,000 random things to both, and they have to agree at each step. This is called a **model test**, and this level is full of them. The last line matters as well: it makes sure that the page was full often enough, because that's where the difficult code is.

## Practice

**1.** Some lists should come with the largest value first. Write `descending(key)`. It takes a key from `encode_key` and gives back one that sorts the other way round.

:::solution
```python
def descending(key: bytes) -> bytes:
    """A key that sorts the other way round."""
    return bytes(255 - byte for byte in key)
```

This works because no key is the beginning of another one. If there were two such keys, the shorter one would come first in both directions. Check it with the values from the test: `sorted(keys, key=descending) == sorted(keys, reverse=True)`.
:::

**2.** How many bytes does `write_varint` use for 127, for 128 and for the largest number, 2⁶⁴ - 1?

:::answer
1, 2 and 10. Each byte carries 7 bits, and 64 bits need ten of them. So for very large numbers, a varint is longer than the fixed 8 bytes. It's a bet on small numbers, and it nearly always pays.
:::

**3.** The checksum tells you that a page is damaged. Can it also tell you that the page is **old**, because the disk has said "written" and then forgotten the write?

:::answer
No. The old page has a correct checksum, its own. To find this, the checksum has to be stored somewhere else, for example in the page that points to this one. Some file systems, such as ZFS, do that. SQLite and most other databases don't.
:::

## The files

:::solution pyproject.toml
```toml
[project]
name = "coaldb"
version = "0.1.0"
description = "A small SQL database in one file, written to be read"
requires-python = ">=3.12"
dependencies = []

[project.scripts]
coaldb = "coaldb.cli:main"

[dependency-groups]
dev = ["pytest>=9", "mypy>=1.19", "ruff>=0.14"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.mypy]
strict = true
files = ["src"]

[tool.ruff]
line-length = 120

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP", "SIM", "RUF"]
```
:::

:::solution src/coaldb/errors.py
```python
"""Everything that coaldb raises on purpose."""


class DatabaseError(Exception):
    """Something is wrong, and the message says what."""


class CorruptError(DatabaseError):
    """The file isn't what we wrote."""
```
:::

:::solution src/coaldb/records.py
```python
"""Rows as bytes, and keys as bytes that sort like their values."""

import struct
from collections.abc import Sequence

from coaldb.errors import DatabaseError

type Value = int | float | str | bytes | None
type Row = tuple[Value, ...]

NULL, INT, REAL, TEXT, BLOB = range(5)
SMALLEST, LARGEST = -(2**63), 2**63 - 1

_double = struct.Struct("<d")


def write_varint(out: bytearray, n: int) -> None:
    """7 bits in each byte. The top bit says that there's more."""
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    out.append(n)


def read_varint(data: bytes, at: int) -> tuple[int, int]:
    """The number, and where the next thing starts."""
    n = shift = 0
    while True:
        byte = data[at]
        at += 1
        n |= (byte & 127) << shift
        if byte < 128:
            return n, at
        shift += 7


def encode_row(row: Sequence[Value]) -> bytes:
    out = bytearray()
    for value in row:
        match value:
            case None:
                out.append(NULL)
            case int():
                if not SMALLEST <= value <= LARGEST:
                    raise DatabaseError(f"{value} doesn't fit into 64 bits")
                out.append(INT)
                write_varint(out, value << 1 if value >= 0 else (-value << 1) - 1)  # small numbers stay short
            case float():
                out.append(REAL)
                out += _double.pack(value)
            case str():
                raw = value.encode()
                out.append(TEXT)
                write_varint(out, len(raw))
                out += raw
            case bytes():
                out.append(BLOB)
                write_varint(out, len(value))
                out += value
    return bytes(out)


def decode_row(data: bytes) -> Row:
    row: list[Value] = []
    at, end = 0, len(data)
    while at < end:
        tag = data[at]
        at += 1
        if tag == NULL:
            row.append(None)
        elif tag == INT:
            n, at = read_varint(data, at)
            row.append(-((n + 1) >> 1) if n & 1 else n >> 1)
        elif tag == REAL:
            row.append(_double.unpack_from(data, at)[0])
            at += 8
        else:
            size, at = read_varint(data, at)
            raw = data[at : at + size]
            row.append(raw.decode() if tag == TEXT else raw)
            at += size
    return tuple(row)


def encode_key(values: Sequence[Value]) -> bytes:
    """Bytes with one promise: comparing two keys gives the same answer as comparing their values.

    The order is NULL, numbers, text, blobs. 1 and 1.0 are the same key.
    """
    out = bytearray()
    for value in values:
        match value:
            case None:
                out.append(0x10)
            case int() | float():
                out.append(0x20)
                near = float(value) + 0.0  # turns -0.0 into 0.0
                (bits,) = struct.unpack(">Q", struct.pack(">d", near))
                bits ^= 0xFFFF_FFFF_FFFF_FFFF if bits >> 63 else 1 << 63
                # A float has 53 bits for the digits. What a large integer loses goes behind it.
                rest = value - int(near) if isinstance(value, int) else 0
                out += struct.pack(">QH", bits, rest + 0x8000)
            case str():
                out.append(0x30)
                out += value.encode().replace(b"\0", b"\0\xff") + b"\0\0"
            case bytes():
                out.append(0x40)
                out += value.replace(b"\0", b"\0\xff") + b"\0\0"
    return bytes(out)
```
:::

:::solution src/coaldb/page.py
```python
"""One page: 4096 bytes that hold cells, sorted by their key.

    0  checksum     4 bytes
    4  kind         1
    6  count        2   how many cells
    8  start        2   where the lowest cell begins
   10  dead         2   bytes of removed cells
   12  link         4   another page, what for depends on the kind
   16  slots        2 for each cell, in the order of the keys
       ... free ...
       cells        growing from the end towards the slots:  key size, value size, key, value
"""

import struct
import zlib

PAGE_SIZE = 4096
HEADER = 16
LEAF, BRANCH, OVERFLOW, FREE = 1, 2, 3, 4
MAX_CELL = (PAGE_SIZE - HEADER) // 4 - 2  # at least four cells fit into a page

_u16 = struct.Struct("<H")
_u32 = struct.Struct("<I")
_sizes = struct.Struct("<HH")


class Page:
    __slots__ = ("data",)

    def __init__(self, data: bytes | bytearray) -> None:
        self.data = bytearray(data)

    @classmethod
    def new(cls, kind: int, link: int = 0) -> "Page":
        page = cls(bytes(PAGE_SIZE))
        page.data[4] = kind
        _u16.pack_into(page.data, 8, PAGE_SIZE)
        page.link = link
        return page

    @property
    def kind(self) -> int:
        return self.data[4]

    @property
    def count(self) -> int:
        n: int = _u16.unpack_from(self.data, 6)[0]
        return n

    @property
    def link(self) -> int:
        n: int = _u32.unpack_from(self.data, 12)[0]
        return n

    @link.setter
    def link(self, page: int) -> None:
        _u32.pack_into(self.data, 12, page)

    def _head(self) -> tuple[int, int, int]:
        count, start, dead = struct.unpack_from("<HHH", self.data, 6)
        return count, start, dead

    @property
    def room(self) -> int:
        """Bytes for new cells and their slots, after tidying up."""
        count, start, dead = self._head()
        return start - HEADER - 2 * count + dead

    def key(self, i: int) -> bytes:
        at = _u16.unpack_from(self.data, HEADER + 2 * i)[0]
        size = _u16.unpack_from(self.data, at)[0]
        return bytes(self.data[at + 4 : at + 4 + size])

    def cell(self, i: int) -> tuple[bytes, bytes]:
        at = _u16.unpack_from(self.data, HEADER + 2 * i)[0]
        ks, vs = _sizes.unpack_from(self.data, at)
        middle = at + 4 + ks
        return bytes(self.data[at + 4 : middle]), bytes(self.data[middle : middle + vs])

    def cells(self) -> list[tuple[bytes, bytes]]:
        return [self.cell(i) for i in range(self.count)]

    def find(self, key: bytes) -> tuple[int, bool]:
        """Where the key is, or where it would go."""
        low, high = 0, self.count
        while low < high:
            middle = (low + high) // 2
            if self.key(middle) < key:
                low = middle + 1
            else:
                high = middle
        return low, low < self.count and self.key(low) == key

    def insert(self, i: int, key: bytes, value: bytes) -> bool:
        """Put a cell in front of cell i. False means that it doesn't fit."""
        size = 4 + len(key) + len(value)
        if self.room < size + 2:
            return False
        count, start, dead = self._head()
        if start - HEADER - 2 * count < size + 2:
            self.fill(self.cells())
            count, start, dead = self._head()
        start -= size
        _sizes.pack_into(self.data, start, len(key), len(value))
        self.data[start + 4 : start + size] = key + value
        slot, end = HEADER + 2 * i, HEADER + 2 * count
        self.data[slot + 2 : end + 2] = self.data[slot:end]
        _u16.pack_into(self.data, slot, start)
        struct.pack_into("<HHH", self.data, 6, count + 1, start, dead)
        return True

    def remove(self, i: int) -> None:
        """Only the slot goes. The bytes stay until the room is needed."""
        count, start, dead = self._head()
        slot, end = HEADER + 2 * i, HEADER + 2 * count
        ks, vs = _sizes.unpack_from(self.data, _u16.unpack_from(self.data, slot)[0])
        self.data[slot : end - 2] = self.data[slot + 2 : end]
        struct.pack_into("<HHH", self.data, 6, count - 1, start, dead + 4 + ks + vs)

    def fill(self, cells: list[tuple[bytes, bytes]]) -> None:
        """Replace all cells. They have to be in order, and they have to fit."""
        struct.pack_into("<HHH", self.data, 6, 0, PAGE_SIZE, 0)
        for i, (key, value) in enumerate(cells):
            if not self.insert(i, key, value):
                raise AssertionError("these cells don't fit into one page")

    def seal(self) -> bytes:
        """The bytes for the disk, with their checksum."""
        _u32.pack_into(self.data, 0, zlib.crc32(memoryview(self.data)[4:]))
        return bytes(self.data)

    def is_sound(self) -> bool:
        checksum: int = _u32.unpack_from(self.data, 0)[0]
        return checksum == zlib.crc32(memoryview(self.data)[4:])
```
:::

:::solution src/coaldb/pager.py
```python
"""The file as numbered pages. Changes stay in memory until commit."""

import os
import struct
from collections import OrderedDict
from pathlib import Path

from coaldb.errors import CorruptError, DatabaseError
from coaldb.page import FREE, PAGE_SIZE, Page

# Page 0 describes the file. After its checksum: the magic, how many pages there are, the first free one
MAGIC = b"coaldb 1"
_meta = struct.Struct("<8sII")


class Pager:
    def __init__(self, path: Path, cache: int = 2000) -> None:
        self.reads = self.writes = 0
        self._cache = cache
        self._clean: OrderedDict[int, Page] = OrderedDict()
        self._dirty: dict[int, Page] = {}
        self._file = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
        first = os.pread(self._file, PAGE_SIZE, 0)
        if not first:
            self._dirty[0] = Page(bytes(PAGE_SIZE))
            self._set_meta(1, 0)
            self.commit()
        elif first[4:12] != MAGIC:
            os.close(self._file)
            raise DatabaseError(f"{path} isn't a coaldb file")

    @property
    def meta(self) -> tuple[int, int]:
        """How many pages there are, and the first free one."""
        _, pages, free = _meta.unpack_from(self.get(0).data, 4)
        return pages, free

    def _set_meta(self, pages: int, free: int) -> None:
        _meta.pack_into(self.edit(0).data, 4, MAGIC, pages, free)

    def get(self, no: int) -> Page:
        """A page for reading. To change it, take it from edit."""
        page = self._dirty.get(no)
        if page is None:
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
        self.reads += 1
        page = Page(os.pread(self._file, PAGE_SIZE, no * PAGE_SIZE))
        if len(page.data) != PAGE_SIZE or not page.is_sound():
            raise CorruptError(f"page {no} is damaged")
        return page

    def edit(self, no: int) -> Page:
        """A page for changing. The clean one stays as it is, in case this is taken back."""
        page = self._dirty.get(no)
        if page is None:
            page = self._dirty[no] = Page(self.get(no).data)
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
        self._dirty[no] = Page.new(kind)
        return no

    def free(self, no: int) -> None:
        pages, free = self.meta
        self._dirty[no] = Page.new(FREE, link=free)
        self._set_meta(pages, no)

    def commit(self) -> None:
        for no in sorted(self._dirty):
            os.pwrite(self._file, self._dirty[no].seal(), no * PAGE_SIZE)
            self.writes += 1
        if self._dirty:
            os.fsync(self._file)
        self._clean.update(self._dirty)
        self._dirty.clear()
        self._forget()

    def rollback(self) -> None:
        self._dirty.clear()

    def close(self) -> None:
        """What isn't committed is gone."""
        os.close(self._file)
```
:::

:::solution src/coaldb/cli.py
```python
"""coaldb load people.csv people.coal"""

import argparse
import csv
import sys
import time
from collections.abc import Iterator
from pathlib import Path

from coaldb.errors import DatabaseError
from coaldb.page import LEAF, PAGE_SIZE
from coaldb.pager import Pager
from coaldb.records import Row, Value, decode_row, encode_key, encode_row


def typed(text: str) -> Value:
    """What a field of a CSV file probably means."""
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text or None


def load(source: Path, pager: Pager) -> int:
    """Fill page after page. The key is the number in the first column."""
    n = 0
    page = pager.edit(pager.allocate(LEAF))
    with source.open(newline="") as file:
        reader = csv.reader(file)
        next(reader, None)  # the names of the columns
        for n, fields in enumerate(reader, 1):
            row = [typed(f) for f in fields]
            key, value = encode_key(row[:1]), encode_row(row)
            if not page.insert(page.count, key, value):
                page = pager.edit(pager.allocate(LEAF))
                if not page.insert(0, key, value):
                    raise DatabaseError(f"row {n} doesn't fit into a page")
    pager.commit()
    return n


def scan(pager: Pager) -> Iterator[tuple[bytes, Row]]:
    pages, _ = pager.meta
    for no in range(1, pages):
        for key, value in pager.get(no).cells():
            yield key, decode_row(value)


def show_page(pager: Pager, no: int) -> None:
    page = pager.get(no)
    print(f"page {no}: kind {page.kind}, {page.count} cells, {page.room} bytes free, link {page.link}")
    for i, (key, value) in enumerate(page.cells()):
        print(f"  {i:3}  {key.hex(' ', -4)}  {decode_row(value)}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="coaldb")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("load", help="make a new file from a CSV file")
    p.add_argument("csv", type=Path)
    p.add_argument("file", type=Path)
    p = sub.add_parser("get", help="find a row by its number")
    p.add_argument("file", type=Path)
    p.add_argument("id", type=int)
    p = sub.add_parser("page", help="look inside a page")
    p.add_argument("file", type=Path)
    p.add_argument("no", type=int)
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
            n = load(args.csv, pager)
            print(f"{n} rows in {pager.meta[0]} pages, {pager.meta[0] * PAGE_SIZE // 1024} KB")
        elif args.command == "get":
            wanted = encode_key([args.id])
            print(next((row for key, row in scan(pager) if key == wanted), "not found"))
            print(f"{pager.reads} pages read, {(time.perf_counter() - start) * 1000:.1f} ms")
        else:
            show_page(pager, args.no)
        pager.close()
    except (DatabaseError, OSError) as e:
        sys.exit(f"coaldb: {e}")
```
:::

:::solution tests/test_records.py
```python
import math
import random

import pytest

from coaldb.errors import DatabaseError
from coaldb.records import LARGEST, SMALLEST, Value, decode_row, encode_key, encode_row

INTERESTING: list[Value] = [
    None, 0, 1, -1, 127, 128, 2**53, 2**53 + 1, -(2**53) - 1, LARGEST, LARGEST - 1, SMALLEST,
    0.5, -0.5, 1e300, -1e300, 5e-324, math.inf, -math.inf,
    "", "a", "ab", "a\0", "a\0b", "é", "日本", b"", b"\0", b"\0\xff", b"\xff",
]  # fmt: skip


def random_value(rng: random.Random) -> Value:
    match rng.randrange(6):
        case 0:
            return rng.randint(-5, 5)
        case 1:
            return rng.randint(SMALLEST, LARGEST)
        case 2:
            return rng.uniform(-10, 10)
        case 3:
            return "".join(rng.choices("ab\0é", k=rng.randrange(5)))
        case 4:
            return bytes(rng.choices([0, 1, 255], k=rng.randrange(5)))
        case _:
            return rng.choice(INTERESTING)


def test_a_row_comes_back_as_it_was():
    rng = random.Random(1)
    for _ in range(5000):
        row = tuple(random_value(rng) for _ in range(rng.randrange(6)))
        back = decode_row(encode_row(row))
        assert back == row
        assert [type(v) for v in back] == [type(v) for v in row]


def test_a_number_that_is_too_large():
    with pytest.raises(DatabaseError, match="64 bits"):
        encode_row([LARGEST + 1])


def order(value: Value) -> tuple[int, object]:
    """The slow and obvious order that the keys have to follow."""
    match value:
        case None:
            return 0, 0
        case int() | float():
            return 1, value
        case str():
            return 2, value.encode()
        case bytes():
            return 3, value


def test_keys_sort_like_their_values():
    rng = random.Random(2)
    values = INTERESTING + [random_value(rng) for _ in range(400)]
    for a in values:
        for b in values:
            assert (encode_key([a]) < encode_key([b])) == (order(a) < order(b)), (a, b)
            assert (encode_key([a]) == encode_key([b])) == (order(a) == order(b)), (a, b)


def test_keys_of_several_values_sort_by_the_first_and_then_by_the_second():
    rng = random.Random(3)
    rows = [(random_value(rng), random_value(rng)) for _ in range(2000)]
    by_key = sorted(rows, key=encode_key)
    assert [tuple(map(order, r)) for r in by_key] == sorted(tuple(map(order, r)) for r in rows)
```
:::

:::solution tests/test_page.py
```python
import random

import pytest

from coaldb.errors import CorruptError, DatabaseError
from coaldb.page import LEAF, PAGE_SIZE, Page
from coaldb.pager import Pager


def test_a_page_does_what_a_sorted_list_does():
    rng = random.Random(4)
    page, model = Page.new(LEAF), dict[bytes, bytes]()
    refused = 0
    for _ in range(20_000):
        key = b"%d" % rng.randrange(200)
        i, found = page.find(key)
        assert found == (key in model)
        if found:
            page.remove(i)
            del model[key]
        if rng.random() < 0.6:
            value = rng.randbytes(rng.randrange(80))
            if page.insert(i, key, value):
                model[key] = value
            else:
                refused += 1
                assert page.room < 4 + len(key) + len(value) + 2
        assert page.count == len(model)
    assert page.cells() == sorted(model.items())
    assert refused > 100  # otherwise the page was never full, and the test has tested little


def test_pages_come_back_after_a_restart(tmp_path):
    pager = Pager(tmp_path / "x.coal")
    no = pager.allocate(LEAF)
    pager.edit(no).insert(0, b"key", b"value")
    pager.commit()
    pager.edit(no).insert(1, b"later", b"not committed")
    pager.close()

    pager = Pager(tmp_path / "x.coal")
    assert pager.get(no).cells() == [(b"key", b"value")]


def test_rollback_takes_back_new_pages_too(tmp_path):
    pager = Pager(tmp_path / "x.coal")
    pager.allocate(LEAF)
    pager.rollback()
    assert pager.meta == (1, 0)


def test_freed_pages_are_used_again(tmp_path):
    pager = Pager(tmp_path / "x.coal")
    pages = [pager.allocate(LEAF) for _ in range(3)]
    pager.free(pages[0])
    pager.free(pages[2])
    assert [pager.allocate(LEAF) for _ in range(3)] == [pages[2], pages[0], 4]


def test_the_cache_forgets_what_was_not_used(tmp_path):
    pager = Pager(tmp_path / "x.coal", cache=10)
    for _ in range(50):
        pager.allocate(LEAF)
    pager.commit()
    for no in range(1, 51):
        pager.get(no)
    before = pager.reads
    pager.get(50)
    assert pager.reads == before
    pager.get(1)
    assert pager.reads == before + 1


def test_one_flipped_bit_is_noticed(tmp_path):
    path = tmp_path / "x.coal"
    pager = Pager(path)
    no = pager.allocate(LEAF)
    pager.edit(no).insert(0, b"key", b"value")
    pager.commit()
    pager.close()
    data = bytearray(path.read_bytes())
    data[no * PAGE_SIZE + 4000] ^= 1
    path.write_bytes(data)
    with pytest.raises(CorruptError, match="page 1 is damaged"):
        Pager(path).get(no)


def test_other_files_are_refused(tmp_path):
    path = tmp_path / "holiday.jpg"
    path.write_bytes(b"\xff\xd8\xff" * 100)
    with pytest.raises(DatabaseError, match="isn't a coaldb file"):
        Pager(path)
    assert path.read_bytes() == b"\xff\xd8\xff" * 100
```
:::

:::solution To make people.csv
```python
import random

random.seed(7)
names = "Ada Ben Cleo Dan Eva Finn Gia Hugo Ida Jon Kim Leo Mia Noa Oli Pia Rae Sam Tom Uma".split()
cities = "Oslo Lima Rome Cairo Quito Delhi Paris Accra".split()
with open("people.csv", "w") as f:
    f.write("id,name,city,balance\n")
    for i in range(1, 100_001):
        name = f"{random.choice(names)} {random.choice(names)[0]}."
        f.write(f"{i},{name},{random.choice(cities)},{random.randint(0, 90000) / 100}\n")
```
:::

An empty `src/coaldb/__init__.py` completes the package. Run `uv sync`, then `uv run pytest`.

## Self-check

> [!CHECK]
> - Why does a database work in pages, and not in rows or in whole files?
> - What does `encode_key` promise, and what goes wrong with `struct.pack("<q", n)`?
> - Why are the slots sorted, and the cells not?
> - What's the difference between `get` and `edit`?

## Checkpoint

You have a file of numbered pages that notices damage and can take back changes. To find a row, it still reads on average half of the file. Next: [F3.2: The tree](/tracks/python-full-scale/f3-2-the-tree) needs three pages for it.
