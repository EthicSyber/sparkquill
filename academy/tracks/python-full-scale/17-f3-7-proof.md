---
title: "F3.7: Proof and speed"
group: "Level 3: Engine (coaldb)"
summary: Let SQLite check thousands of random statements, plant bugs to see if the tests notice, shrink a failure to three lines, then measure and make it fast.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

A test that writes its own SQL. Here's one of its ideas:

```sql
select x.c, count(distinct y.a) from t x left join u y on x.a = y.id
where not (x.c like 'a%') and x.b between -2 and 9 group by 1 order by 2 desc, 1
```

It asks coaldb and SQLite, and they have to give the same answer. Thousands of times. When that holds, the database gets faster, and the test makes sure that it stays right:

```text
                                         before      after
join 200,000 orders with their people    5642 ms    1519 ms
20,000 inserts in a transaction          2135 ms    1230 ms
```

## What you'll learn

- Writing a program that writes test cases
- Testing the test, with bugs that you plant
- Shrinking a failure until you can see it
- Profiling: finding out where the time goes, before you change anything
- An algorithm that doesn't know the future and still does well
- Knowing when Python isn't the right tool

## Step 1: a program that writes SQL

You can't think of all the ways in which joins, NULLs, groups and indexes meet. So don't. A small class writes random SQL:

```python
def test(self, tables: dict[str, str], depth: int) -> str:
    rng = self.rng
    if depth > 0 and rng.random() < 0.45:
        a, b = self.test(tables, depth - 1), self.test(tables, depth - 1)
        return rng.choice([f"({a} and {b})", f"({a} or {b})", f"({a} and {b})", f"not {a}"])
    kind = rng.choice(["int", "int", "text", "real"])
    a, b = self.expr(kind, tables, depth - 1), self.expr("int" if kind == "real" else kind, tables, depth - 1)
    few = ", ".join(self.value(kind) for _ in range(rng.randrange(1, 4)))
    no = rng.choice(["", "not "])
    return rng.choice([
        f"({a} {rng.choice(['=', '=', '<', '<=', '>', '>=', '!='])} {b})", f"({a} = {b})", f"({a} is {no}null)",
        f"({a} {no}in ({few}))", f"({a} {no}between {self.value(kind)} and {self.value(kind)})",
        f"({self.expr('text', tables, 0)} {no}like {rng.choice(['%a%', 'a%', '_b%', '%', 'A_', '%b'])!r})",
    ])  # fmt: skip
```

It knows the types. `'a' + 1` means different things in different databases, and it isn't interesting. A generator should produce what's **valid and strange**, and not what's nonsense.

The other half is short. Both databases get the same statement. If SQLite refuses it, coaldb has to refuse it too. Otherwise the rows have to be equal, with the same types and in the same order:

```python
class Both:
    def __init__(self, path: object) -> None:
        self.coal = Database(f"{path}/x.coal", cache=20)
        self.lite = sqlite3.connect(":memory:", isolation_level=None)

    def run(self, sql: str) -> int:
        """The number of rows, or -1 if both refuse."""
        try:
            wanted = self.lite.execute(sql + " strict" * sql.startswith("create table")).fetchall()
        except sqlite3.Error as e:
            with pytest.raises(DatabaseError):
                self.coal.execute(sql)
                pytest.fail(f"{sql}\nSQLite says {e}")
            return -1
        got = self.coal.execute(sql).rows
        plan = "\n".join(r[0] for r in self.coal.execute(f"explain {sql}").rows) if sql.startswith("select") else ""
        assert [[(type(v), v) for v in r] for r in got] == [[(type(v), v) for v in r] for r in wanted], f"{sql}\n{plan}"
        return len(got)
```

If they differ, the message includes the plan. Usually, that's enough to know where to look.

Three things make this test good:

- **Indexes come and go.** An index may change how a question is answered, but never the answer.
- **The tables change** all the time, with inserts, updates, deletes and rollbacks. Every 100 steps, `check` compares each index with its table.
- **It watches itself.** The last line demands that enough of the answers have rows in them. Otherwise the test could agree on nothing, thousands of times.

## Step 2: test the test

The test passes. Is that good news? A test that can't fail passes too.

So let's break the database on purpose, one bug at a time, and count how many statements it takes until the test notices. This is the first version of the generator:

```text
unknown or false is false                    28
NULL joins with NULL in the dictionary       86
an index is taken for sorted too often      122
-7 / 2 is -4                                150
where moves into the left join              186
the end of a range is always left out      5131
a range in an index also finds NULL        7975
```

Look at the last two. The eight test runs together have about 6,000 statements. So **the test would have missed the last bug.** The reason: the random conditions were so wild that the planner could hardly ever use an index for a range. The code was there, and it was almost never run.

Five lines in the generator add something simple to half of the queries, such as `x.a < 3`. After that:

```text
the end of a range is always left out       125
a range in an index also finds NULL         196
```

> [!TIP]
> When you've written a test that finds bugs, plant a few and see if it finds **those**. It takes ten minutes, and it's the only way to know what your test is worth.

## Step 3: make the failure small

When a random test fails after 700 statements, you have 700 suspects. But you can let the computer search: leave out half of them, and see if it still fails. If it does, forget them. If not, put them back and try another part:

```python
def shrink(statements: list[str], fails: Callable[[list[str]], bool]) -> list[str]:
    """Leave out as many statements as possible, as long as it still fails."""
    size = len(statements) // 2
    while size:
        start = 0
        while start < len(statements):
            shorter = statements[:start] + statements[start + size :]
            if fails(shorter):
                statements = shorter
            else:
                start += size
        size //= 2
    return statements
```

With one of the bugs from this lesson, 707 statements became 3, in 37 runs and 0.2 seconds:

```text
create table t (id integer primary key, a integer, b integer unique, c text, r real not null)
insert into t values (null, null, 40, 'a', -0.5), (58, null, 2, 'a_', null)
insert into t values (null, 0, 59, '%', -1.5), (39, 10, null, null, 1.25), (null, 5, 11, 'a_', 0.0)
```

The first `insert` fails, since `r` can't be null. It's taken back. And then something is wrong with the second one. That's a bug report that you can work with. We'll meet this bug in a moment.

## Step 4: measure first

Now to the speed. Python has a profiler:

```python
import cProfile

cProfile.run("db.execute(join)", sort="tottime")
```

```text
   ncalls  tottime  cumtime  filename:lineno(function)
  3924713    4.688    6.800  page.py:69(key)
 12049874    3.298    3.298  {method 'unpack_from' of '_struct.Struct' objects}
   400000    2.380    3.981  records.py:63(decode_row)
   600003    2.331   10.035  page.py:83(find)
   977243    1.700    2.238  page.py:74(cell)
```

200,000 orders are joined with their people, by looking up each person. Of 28 seconds under the profiler, 10 go into `find`, which searches in a page, and into `key`, which cuts one key out of a page. `key` was called **3.9 million times**.

Would you have guessed that? Most people would have looked at the join, or at the reading of rows. Never make anything faster before you've measured.

## Step 5: don't do it twice

The upper pages of the tree are searched again and again, and each time, `find` cuts out the same keys. So a page can remember them:

```python
def find(self, key: bytes) -> tuple[int, bool]:
    """Where the key is, or where it would go."""
    keys = self._keys
    if keys is None:
        keys = self._keys = [self.key(i) for i in range(self.count)]
    i = bisect_left(keys, key)
    return i, i < len(keys) and keys[i] == key
```

`bisect_left` does the same search as before, but it's written in C.

Remembering things is easy. The hard part is to **forget them in time**. Each method that changes the page has to keep the list right: `insert` adds a key, `remove` takes one out, `fill` and `become` throw the list away. And there's `copy`, which `edit` uses. This was its first version:

```python
        page._keys = self._keys and self._keys.copy()
```

"If there's a list, copy it, otherwise it's `None`." Can you see the mistake? For a page **without any keys**, the list is empty, and an empty list counts as false. So `and` returns that list itself, and not a copy. Two pages share a list. When one gets a row, the other one believes that it has it too. After a rollback, a page finds keys that don't exist.

All the ordinary tests passed. The model test of the tree and the random SQL found it within seconds.

> [!PITFALL]
> `x and y` and `x or y` ask whether `x` is **empty or zero**, and not whether it's `None`. When you mean `None`, write `is None`.

## Step 6: a join that changes its mind

For a few orders, looking up each person is best. For 200,000 orders and 100,000 people, a dictionary is much better. But the planner doesn't know how many rows will come from the left. How should it choose?

It doesn't have to. Think of skiing. You can rent skis for 10 a day, or buy them for 100. You don't know how often you'll go. The rule: **rent until you've paid 100 in rent, then buy.** If you stop early, you've lost nothing. If you go for years, you've paid 200 and not 100. In no case do you pay more than twice what you'd have paid if you had known the future.

```python
@dataclass
class LookupJoin:
    """For each row on the left, look up the ones that match in a tree or an index.

    Nobody knows how many rows will come from the left. If the lookups have cost about as much as reading the whole
    table, we read it and use a dictionary from then on. So we never do much more than twice the necessary work.
    """

    left: Operator
    access: Access
    columns: list[int]  # the columns that access.equal is about, if there's no range
    test: Function | None
    keep_left: bool

    def rows(self) -> Iterator[Row]:
        access = self.access
        empty: Row = (None,) * len(access.table.columns)
        patience = access.table.tree.size() // SCANNED_PER_LOOKUP if self.columns else -1
        known: dict[Row, list[Row]] | None = None
        for left in self.left.rows():
            found = False
            if patience == 0:
                known = in_dictionary(access.table.scan(), self.columns)
            patience -= 1
            matching: Iterable[Row]
            if known is None:
                matching = (row for _, row in access.cells(left))
            else:
                matching = known.get(tuple([f(left) for f in access.equal]), ())
            for right in matching:
                row = left + right
                if self.test is None or truth(self.test(row)):
                    found = True
                    yield row
            if self.keep_left and not found:
                yield left + empty
```

Looking up is renting. Reading the whole table into a dictionary is buying. The size of the table comes from a quick guess: go down the tree once, and multiply the number of children on the way.

```text
join 200,000 orders with their people
  as in F3.6                      5642 ms
  pages remember their keys       3177 ms
  and the join changes its mind   1519 ms
```

The better algorithm and the better code each brought a factor of about two.

## Step 7: where it ends

This is where we stand, compared with SQLite:

| | coaldb | SQLite |
|---|---|---|
| find a row by its number | 0.05 ms | 0.002 ms |
| look at 200,000 rows | 770 ms | 11 ms |
| join 200,000 orders with their people | 1519 ms | 134 ms |

The last mile isn't about ideas any more. Both do the same things, with the same structures. But SQLite does them in C, and each small step costs a hundredth.

So what's coaldb good for? For real data, use SQLite. But you now know why a query is slow, what an index costs, what `fsync` is for, and what the planner is thinking. You'll use that with every database you'll ever touch. And if you have an engine of your own to build one day, you've seen how: with a small core, a model to compare with, and a simulation of the worst.

> [!NOTE]
> Measured on a busy virtual machine, where the same run can take half as long again. Look at the factors, and not at the milliseconds.

## Practice

**1.** The random test compares with SQLite. Name a mistake that it can never find.

:::answer
One that both make. If you had misunderstood what `left join` means, SQLite would tell you. But if a statement is never generated, nobody compares it: coaldb's `upper('é')` gives `É`, and SQLite's gives `é`. The generator avoids such letters, because the two disagree on purpose. And it says nothing about speed, about power cuts, or about files that are damaged. For each of these, there's another test.
:::

**2.** `Page` remembers its keys. What does that do to the memory, if the cache holds 2000 pages?

:::answer
A page of 4 KB with 90 keys needs about 5 KB more: for each key, a `bytes` object with an overhead of 33 bytes, and a place in the list. So a full cache can take 20 MB and not 8. That's a fair trade here, and it's why the list is only made when somebody searches in the page. A scan never does.
:::

**3.** Would it help to run the join on four threads?

:::answer
Not in the usual build of Python. All of this is Python code, and only one thread at a time can run it. Threads helped in F1.4, because they were waiting for the network. With several **processes**, each one would have to open the file, and coaldb allows only one. Since Python 3.13, there's a build without this lock, but the pager would then need locks of its own.
:::

## The files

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
from bisect import bisect_left

PAGE_SIZE = 4096
HEADER = 16
LEAF, BRANCH, OVERFLOW, FREE = 1, 2, 3, 4
MAX_CELL = (PAGE_SIZE - HEADER) // 4 - 2  # at least four cells fit into a page

_u16 = struct.Struct("<H")
_u32 = struct.Struct("<I")
_sizes = struct.Struct("<HH")


class Page:
    __slots__ = ("_keys", "data")

    def __init__(self, data: bytes | bytearray) -> None:
        self.data = bytearray(data)
        self._keys: list[bytes] | None = None  # made when somebody searches here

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
        keys = self._keys
        if keys is None:
            keys = self._keys = [self.key(i) for i in range(self.count)]
        i = bisect_left(keys, key)
        return i, i < len(keys) and keys[i] == key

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
        if self._keys is not None:
            self._keys.insert(i, key)
        struct.pack_into("<HHH", self.data, 6, count + 1, start, dead)
        return True

    def remove(self, i: int) -> None:
        """Only the slot goes. The bytes stay until the room is needed."""
        count, start, dead = self._head()
        slot, end = HEADER + 2 * i, HEADER + 2 * count
        ks, vs = _sizes.unpack_from(self.data, _u16.unpack_from(self.data, slot)[0])
        if self._keys is not None:
            del self._keys[i]
        self.data[slot : end - 2] = self.data[slot + 2 : end]
        struct.pack_into("<HHH", self.data, 6, count - 1, start, dead + 4 + ks + vs)

    def fill(self, cells: list[tuple[bytes, bytes]]) -> None:
        """Replace all cells. They have to be in order, and they have to fit."""
        self._keys = None
        struct.pack_into("<HHH", self.data, 6, 0, PAGE_SIZE, 0)
        for i, (key, value) in enumerate(cells):
            if not self.insert(i, key, value):
                raise AssertionError("these cells don't fit into one page")

    def copy(self) -> "Page":
        page = Page(self.data)
        page._keys = None if self._keys is None else self._keys.copy()
        return page

    def become(self, other: "Page") -> None:
        self.data[:] = other.data
        self._keys = None

    def seal(self) -> bytes:
        """The bytes for the disk, with their checksum."""
        _u32.pack_into(self.data, 0, zlib.crc32(memoryview(self.data)[4:]))
        return bytes(self.data)

    def is_sound(self) -> bool:
        checksum: int = _u32.unpack_from(self.data, 0)[0]
        return checksum == zlib.crc32(memoryview(self.data)[4:])
```
:::

:::solution src/coaldb/operators.py
```python
"""The steps of a query. Each one takes rows from the step before, does one thing, and hands them on one by one."""

from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from itertools import islice
from typing import Protocol

from coaldb.catalog import Index, Table, row_key_of
from coaldb.compiler import Function
from coaldb.errors import DatabaseError
from coaldb.records import Row, Value, encode_key
from coaldb.values import arithmetic, checked, kind, order, truth


class Operator(Protocol):
    def rows(self) -> Iterator[Row]: ...
    def explain(self) -> str: ...
    def inputs(self) -> Sequence["Operator"]: ...


@dataclass
class OneRow:
    """For a select without a table."""

    def rows(self) -> Iterator[Row]:
        yield ()

    def explain(self) -> str:
        return "one empty row"

    def inputs(self) -> Sequence[Operator]:
        return ()


@dataclass
class Bound:
    """One end of a range."""

    value: Function
    inclusive: bool


@dataclass
class Access:
    """A way to get rows out of a table: all of them, or a part of the tree or of an index.

    The values that we look for may depend on a row that's there already. In a join, that's the row on the left.
    """

    table: Table
    index: Index | None = None
    equal: list[Function] = field(default_factory=list)
    low: Bound | None = None
    high: Bound | None = None
    says: str = ""

    @property
    def is_scan(self) -> bool:
        return not self.equal and self.low is None and self.high is None

    def cells(self, left: Row = ()) -> Iterator[tuple[bytes, Row]]:
        if self.index is None and self.is_scan:
            yield from self.table.scan()
            return
        values = [f(left) for f in self.equal]
        if self.index is None and len(values) == 1:
            if values[0] is not None and (row := self.table.get(key := encode_key(values))):
                yield key, row
            return
        low = self.low.value(left) if self.low else None
        high = self.high.value(left) if self.high else None
        if None in values or (self.low and low is None) or (self.high and high is None):
            return  # nothing is equal to NULL, or smaller, or larger
        prefix = encode_key(values)
        start, end = prefix, prefix + b"\xff"  # no value starts with this byte
        if self.low:
            start = prefix + encode_key([low]) + (b"" if self.low.inclusive else b"\xff")
        elif self.high:
            start = prefix + b"\x11"  # behind the NULLs
        if self.high:
            end = prefix + encode_key([high]) + (b"\xff" if self.high.inclusive else b"")
        if self.index is None:
            yield from self.table.scan(start, end)
            return
        for entry, _ in self.index.tree.scan(start, end):
            key = row_key_of(entry)
            row = self.table.get(key)
            assert row is not None, f"the index {self.index.name} knows a row that isn't there"
            yield key, row

    def explain(self) -> str:
        if self.index is None:
            return f"scan {self.table.name}" if self.is_scan else f"find in {self.table.name} by {self.says}"
        return f"find in {self.table.name} with {self.index.name}" + (f" by {self.says}" if self.says else ", in order")


@dataclass
class Read:
    access: Access

    def rows(self) -> Iterator[Row]:
        return (row for _, row in self.access.cells())

    def explain(self) -> str:
        return self.access.explain()

    def inputs(self) -> Sequence[Operator]:
        return ()


@dataclass
class Filter:
    source: Operator
    test: Function
    says: str

    def rows(self) -> Iterator[Row]:
        test = self.test
        return (row for row in self.source.rows() if truth(test(row)))

    def explain(self) -> str:
        return f"keep if {self.says}"

    def inputs(self) -> Sequence[Operator]:
        return (self.source,)


SCANNED_PER_LOOKUP = 8  # in the time of one lookup, a scan reads about so many rows


def in_dictionary(cells: Iterable[tuple[bytes, Row]], columns: list[int]) -> dict[Row, list[Row]]:
    found: dict[Row, list[Row]] = {}
    for _, row in cells:
        key = tuple([row[c] for c in columns])
        if None not in key:
            found.setdefault(key, []).append(row)
    return found


@dataclass
class LookupJoin:
    """For each row on the left, look up the ones that match in a tree or an index.

    Nobody knows how many rows will come from the left. If the lookups have cost about as much as reading the whole
    table, we read it and use a dictionary from then on. So we never do much more than twice the necessary work.
    """

    left: Operator
    access: Access
    columns: list[int]  # the columns that access.equal is about, if there's no range
    test: Function | None
    keep_left: bool

    def rows(self) -> Iterator[Row]:
        access = self.access
        empty: Row = (None,) * len(access.table.columns)
        patience = access.table.tree.size() // SCANNED_PER_LOOKUP if self.columns else -1
        known: dict[Row, list[Row]] | None = None
        for left in self.left.rows():
            found = False
            if patience == 0:
                known = in_dictionary(access.table.scan(), self.columns)
            patience -= 1
            matching: Iterable[Row]
            if known is None:
                matching = (row for _, row in access.cells(left))
            else:
                matching = known.get(tuple([f(left) for f in access.equal]), ())
            for right in matching:
                row = left + right
                if self.test is None or truth(self.test(row)):
                    found = True
                    yield row
            if self.keep_left and not found:
                yield left + empty

    def explain(self) -> str:
        return f"{'left ' * self.keep_left}join: for each row, {self.access.explain()}"

    def inputs(self) -> Sequence[Operator]:
        return (self.left,)


@dataclass
class HashJoin:
    """Put the right side into a dictionary, then go through the left side once."""

    left: Operator
    right: Operator
    left_key: list[Function]
    right_key: list[Function]
    test: Function | None
    keep_left: bool
    width: int  # columns on the right

    def rows(self) -> Iterator[Row]:
        table: dict[Row, list[Row]] = {}
        for right in self.right.rows():
            key = tuple(f(right) for f in self.right_key)
            if None not in key:
                table.setdefault(key, []).append(right)
        empty: Row = (None,) * self.width
        for left in self.left.rows():
            found = False
            for right in table.get(tuple(f(left) for f in self.left_key), ()):
                row = left + right
                if self.test is None or truth(self.test(row)):
                    found = True
                    yield row
            if self.keep_left and not found:
                yield left + empty

    def explain(self) -> str:
        how = "with a dictionary" if self.left_key else "everything with everything"
        return f"{'left ' * self.keep_left}join {how}"

    def inputs(self) -> Sequence[Operator]:
        return self.left, self.right


class Aggregate(Protocol):
    def add(self, value: Value) -> None: ...
    def result(self) -> Value: ...


class Count:
    def __init__(self) -> None:
        self.n = 0

    def add(self, value: Value) -> None:
        self.n += 1

    def result(self) -> Value:
        return self.n


class Sum:
    def __init__(self) -> None:
        self.total: Value = None
        self.n = 0

    def add(self, value: Value) -> None:
        self.total = arithmetic("+", self.total or 0, value)
        self.n += 1

    def result(self) -> Value:
        return self.total


class Average(Sum):
    def result(self) -> Value:
        return None if not isinstance(self.total, (int, float)) else checked(self.total / self.n)


class Extreme:
    def __init__(self, better: Callable[[object, object], bool]) -> None:
        self.best: Value = None
        self.better = better

    def add(self, value: Value) -> None:
        if self.best is None or self.better(order(value), order(self.best)):
            self.best = value

    def result(self) -> Value:
        return self.best


def aggregate(name: str) -> Aggregate:
    match name:
        case "count":
            return Count()
        case "sum":
            return Sum()
        case "avg":
            return Average()
        case "min":
            return Extreme(lambda a, b: a < b)  # type: ignore[operator]
        case _:
            return Extreme(lambda a, b: a > b)  # type: ignore[operator]


@dataclass
class Collect:
    """One aggregate of a query: which one, of what, and whether equal values count once."""

    name: str
    value: Function | None  # None for count(*)
    distinct: bool


@dataclass
class Group:
    """One row for each group: first the values that make the group, then the aggregates."""

    source: Operator
    keys: list[Function]
    collect: list[Collect]
    says: str

    def rows(self) -> Iterator[Row]:
        groups: dict[Row, list[tuple[Aggregate, set[Value]]]] = {}
        if not self.keys:
            groups[()] = self._start()  # count(*) of nothing is 0, and not nothing
        for row in self.source.rows():
            key = tuple(f(row) for f in self.keys)
            group = groups.get(key)
            if group is None:
                group = groups[key] = self._start()
            for what, (state, seen) in zip(self.collect, group, strict=True):
                value: Value = 1 if what.value is None else what.value(row)
                if value is None or (what.distinct and value in seen):
                    continue
                if what.distinct:
                    seen.add(value)
                state.add(value)
        for key, group in groups.items():
            yield key + tuple(state.result() for state, _ in group)

    def _start(self) -> list[tuple[Aggregate, set[Value]]]:
        return [(aggregate(what.name), set()) for what in self.collect]

    def explain(self) -> str:
        return f"group by {self.says}" if self.keys else "all rows as one group"

    def inputs(self) -> Sequence[Operator]:
        return (self.source,)


@dataclass
class Sort:
    source: Operator
    keys: list[tuple[Function, bool]]  # and whether the largest comes first
    says: str

    def rows(self) -> Iterator[Row]:
        rows = list(self.source.rows())
        # Python's sort keeps equal rows in their order. So the most important key goes last.
        for f, descending in reversed(self.keys):
            rows.sort(key=lambda row, f=f: order(f(row)), reverse=descending)  # type: ignore[misc]
        return iter(rows)

    def explain(self) -> str:
        return f"sort by {self.says}"

    def inputs(self) -> Sequence[Operator]:
        return (self.source,)


@dataclass
class Project:
    source: Operator
    items: list[Function]

    def rows(self) -> Iterator[Row]:
        return (tuple([f(row) for f in self.items]) for row in self.source.rows())

    def explain(self) -> str:
        return ""

    def inputs(self) -> Sequence[Operator]:
        return (self.source,)


@dataclass
class Distinct:
    source: Operator

    def rows(self) -> Iterator[Row]:
        return iter(dict.fromkeys(self.source.rows()))

    def explain(self) -> str:
        return "each row once"

    def inputs(self) -> Sequence[Operator]:
        return (self.source,)


@dataclass
class Limit:
    source: Operator
    limit: Value
    offset: Value

    def rows(self) -> Iterator[Row]:
        for value in (self.limit, self.offset):
            if value is not None and not isinstance(value, int):
                raise DatabaseError(f"limit and offset are integers, not {kind(value)}")
        start = max(0, int(self.offset or 0))
        # A negative limit is no limit, as in SQLite
        stop = None if self.limit is None or int(self.limit) < 0 else start + int(self.limit)
        return islice(self.source.rows(), start, stop)

    def explain(self) -> str:
        return f"limit {self.limit!r}, offset {self.offset or 0!r}"

    def inputs(self) -> Sequence[Operator]:
        return (self.source,)


def picture(step: Operator, depth: int = 0) -> list[str]:
    """The plan as text. The first thing that happens is at the bottom."""
    says = step.explain()
    lines = ["  " * depth + says] if says else []
    for source in step.inputs():
        lines += picture(source, depth + bool(says))
    return lines
```
:::

:::solution tests/test_differential.py
```python
"""The same random statements for coaldb and for SQLite. Both have to say the same."""

import random
import sqlite3

import pytest

from coaldb.database import Database
from coaldb.errors import DatabaseError

TABLES = {
    "t": {"id": "int", "a": "int", "b": "int", "c": "text", "r": "real"},
    "u": {"id": "int", "a": "int", "c": "text"},
}
SCHEMA = [
    "create table t (id integer primary key, a integer, b integer unique, c text, r real not null)",
    "create table u (id integer primary key, a integer, c text)",
]
INDEXES = {"ta": "t (a)", "tca": "t (c, a)", "tr": "t (r)", "uc": "u (c)", "uac": "u (a, c)"}
TEXTS = ["", "a", "ab", "Ab", "abc", "b", "ba", "%", "a_", "日"]  # SQLite can only change the case of a to z


class Writer:
    """Writes random SQL. It knows the types, so that both databases agree on what a statement means."""

    def __init__(self, seed: str) -> None:
        self.rng = random.Random(seed)

    def value(self, kind: str) -> str:
        if self.rng.random() < 0.12:
            return "null"
        match kind:
            case "int":
                return str(self.rng.randrange(-4, 12))
            case "real":
                return str(self.rng.randrange(-8, 24) / 4)
            case _:
                return f"'{self.rng.choice(TEXTS)}'"

    def expr(self, kind: str, tables: dict[str, str], depth: int) -> str:
        """An expression of this kind. `tables` are the names that can be used, and the table behind each."""
        rng = self.rng
        columns = [f"{name}.{c}" for name, table in tables.items() for c, k in TABLES[table].items() if k == kind]
        if depth <= 0 or rng.random() < 0.3:
            return rng.choice(columns) if columns and rng.random() < 0.7 else self.value(kind)

        def sub(k: str) -> str:
            return self.expr(k, tables, depth - 1)

        if rng.random() < 0.15:
            return f"case when {self.test(tables, depth - 1)} then {sub(kind)} else {sub(kind)} end"
        if rng.random() < 0.1:
            return f"coalesce({sub(kind)}, {sub(kind)})"
        match kind:
            case "int":
                return rng.choice([
                    f"({sub('int')} {rng.choice('+-*/%')} {sub('int')})", f"length({sub('text')})",
                    f"abs({sub('int')})", f"-{sub('int')}",
                ]).replace("--", "- -")  # fmt: skip
            case "real":
                return f"({sub('real')} {rng.choice('+-*')} {sub(rng.choice(['int', 'real']))})"
            case _:
                f = rng.choice(["upper", "lower"])
                return rng.choice([f"({sub('text')} || {sub('text')})", f"{f}({sub('text')})"])

    def test(self, tables: dict[str, str], depth: int) -> str:
        rng = self.rng
        if depth > 0 and rng.random() < 0.45:
            a, b = self.test(tables, depth - 1), self.test(tables, depth - 1)
            return rng.choice([f"({a} and {b})", f"({a} or {b})", f"({a} and {b})", f"not {a}"])
        kind = rng.choice(["int", "int", "text", "real"])
        a, b = self.expr(kind, tables, depth - 1), self.expr("int" if kind == "real" else kind, tables, depth - 1)
        few = ", ".join(self.value(kind) for _ in range(rng.randrange(1, 4)))
        no = rng.choice(["", "not "])
        return rng.choice([
            f"({a} {rng.choice(['=', '=', '<', '<=', '>', '>=', '!='])} {b})", f"({a} = {b})", f"({a} is {no}null)",
            f"({a} {no}in ({few}))", f"({a} {no}between {self.value(kind)} and {self.value(kind)})",
            f"({self.expr('text', tables, 0)} {no}like {rng.choice(['%a%', 'a%', '_b%', '%', 'A_', '%b'])!r})",
        ])  # fmt: skip

    def select(self) -> str:
        rng = self.rng
        tables = {"x": rng.choice("tu")}
        source = f"{tables['x']} x"
        for name in ["y", "z"][: rng.choice([0, 0, 1, 1, 2])]:
            tables[name] = rng.choice("tu")
            how = rng.choice(["join", "left join"])
            keys = f"{rng.choice(list(tables)[:-1])}.{rng.choice(['id', 'a'])} = {name}.{rng.choice(['id', 'a'])}"
            on = rng.choice([keys, keys, f"{keys} and {self.test(tables, 1)}", self.test(tables, 1)])
            source += f" {how} {tables[name]} {name} on {on}"
        where = f" where {self.test(tables, 3)}" if rng.random() < 0.6 else ""
        if rng.random() < 0.5:  # something that an index can answer
            c, kind = rng.choice(list(TABLES[tables["x"]].items()))
            op = rng.choice(["=", "<", "<=", ">", ">="])
            where += f"{' and' if where else ' where'} x.{c} {op} {self.value(kind)}"
        kinds = [rng.choice(["int", "text", "real"]) for _ in range(rng.randrange(1, 4))]
        if rng.random() < 0.35:
            keys = [self.expr(k, tables, 1) for k in kinds[1:]]
            totals = []
            for _ in range(rng.randrange(1, 4)):
                f = rng.choice(["count", "sum", "avg", "min", "max", "count(*)"])
                kind = rng.choice(["int", "real"] if f in ("sum", "avg") else ["int", "text", "real"])
                distinct = "distinct " * (rng.random() < 0.3)
                totals.append(f if f == "count(*)" else f"{f}({distinct}{self.expr(kind, tables, 1)})")
            items = keys + totals
            # A plain number in group by would mean a column
            group = f" group by {', '.join(str(i + 1) for i in range(len(keys)))}" if keys else ""
            having = f" having {rng.choice(totals)} is not null and count(*) > 1" if keys and rng.random() < 0.3 else ""
            end = group + having
        else:
            items, end = [self.expr(k, tables, 2) for k in kinds], ""
        order = [f"{i + 1}{rng.choice(['', ' desc'])}" for i in range(len(items))]
        rng.shuffle(order)
        limit = f" limit {rng.randrange(8)} offset {rng.randrange(4)}" if rng.random() < 0.3 else ""
        distinct = "distinct " * (rng.random() < 0.2)
        if len(tables) == 1 and rng.random() < 0.2 and not end:  # where an index can give the order
            c = rng.choice(list(TABLES[tables["x"]]))
            return f"select x.{c} from {source}{where} order by x.{c}{limit}"
        return f"select {distinct}{', '.join(items)} from {source}{where}{end} order by {', '.join(order)}{limit}"

    def change(self) -> str:
        rng = self.rng
        name = rng.choice("tu")
        columns = TABLES[name]
        match rng.randrange(8):
            case 0:
                return f"delete from {name} where id % 4 = {rng.randrange(4)} and {self.test({name: name}, 1)}"
            case 1 | 2:
                c = rng.choice(["a", "c"])
                value = self.expr(columns[c], {name: name}, 2)
                return f"update {name} set {c} = {value} where {self.test({name: name}, 2)}"
            case 3:
                return f"update t set b = {rng.randrange(60)} where id = {rng.randrange(60)}"
            case 4 if rng.random() < 0.3:
                return rng.choice(["begin", "commit", "rollback"])
            case _:
                rows = []
                for _ in range(rng.randrange(1, 6)):
                    row = [self.value(k) for k in columns.values()]
                    row[0] = str(rng.randrange(80)) if rng.random() < 0.5 else "null"
                    if name == "t":
                        row[2] = str(rng.randrange(60)) if rng.random() < 0.7 else "null"
                    rows.append(f"({', '.join(row)})")
                return f"insert into {name} values {', '.join(rows)}"


class Both:
    def __init__(self, path: object) -> None:
        self.coal = Database(f"{path}/x.coal", cache=20)
        self.lite = sqlite3.connect(":memory:", isolation_level=None)

    def run(self, sql: str) -> int:
        """The number of rows, or -1 if both refuse."""
        try:
            wanted = self.lite.execute(sql + " strict" * sql.startswith("create table")).fetchall()
        except sqlite3.Error as e:
            with pytest.raises(DatabaseError):
                self.coal.execute(sql)
                pytest.fail(f"{sql}\nSQLite says {e}")
            return -1
        got = self.coal.execute(sql).rows
        plan = "\n".join(r[0] for r in self.coal.execute(f"explain {sql}").rows) if sql.startswith("select") else ""
        assert [[(type(v), v) for v in r] for r in got] == [[(type(v), v) for v in r] for r in wanted], f"{sql}\n{plan}"
        return len(got)


@pytest.mark.parametrize("seed", range(8))
def test_random_statements(tmp_path, seed):
    writer, both = Writer(f"{seed}"), Both(tmp_path)
    for sql in SCHEMA:
        both.run(sql)
    indexes: set[str] = set()
    answers = []
    for step in range(700):
        if step % 40 == 20:  # an index may change how a question is answered, but never the answer
            name = writer.rng.choice(list(INDEXES))
            both.run(f"drop index {name}" if name in indexes else f"create index {name} on {INDEXES[name]}")
            indexes ^= {name}
        if step % 3 == 0:
            answers.append(both.run(writer.select()))
        else:
            both.run(writer.change())
        if step % 100 == 99:
            for name in TABLES:
                both.run(f"select * from {name} order by id")
            both.coal.check()
    assert sum(n > 0 for n in answers) > len(answers) * 0.3  # empty answers prove little
```
:::

:::solution The measurement: bench.py
```python
"""python bench.py shop.coal, with 100,000 people and 200,000 orders"""

import sys
import time
from collections.abc import Callable

from coaldb.database import Database

COUNT = "select count(*) from orders where price > 100"
JOIN = "select p.city, sum(o.price) from orders o join people p on p.id = o.person group by p.city"
INSERT = "insert into orders (person, item, price, day) values (?, 'pen', 1.5, '2026-01-01')"

db = Database(sys.argv[1])


def measure(name: str, times: int, work: Callable[[], object]) -> None:
    start = time.perf_counter()
    work()
    print(f"{name:42} {(time.perf_counter() - start) / times * 1000:10.3f} ms")


def lookups() -> None:
    for i in range(2000):
        db.execute("select name from people where id = ?", [i * 37 % 100_000 + 1])


def inserts() -> None:
    with db.transaction():
        for i in range(20_000):
            db.execute(INSERT, [i * 7919 % 100_000])


db.execute("select count(*) from people")  # so that the pages are in the cache
measure("find a row by its number", 2000, lookups)
measure("count 200,000 rows with a condition", 1, lambda: db.execute(COUNT))
measure("join 200,000 orders with their people", 1, lambda: db.execute(JOIN))
measure("20,000 inserts in a transaction", 1, inserts)
```
:::

A few small changes belong to it. In `pager.py`, `edit` now uses `copy`:

```python
def edit(self, no: int) -> Page:
    """A page for changing. The version before stays as it is, in case this is taken back."""
    page = self._layers[-1].get(no)
    if page is None:
        page = self._layers[-1][no] = self.get(no).copy()
    return page
```

`btree.py` gets a method that guesses the size. Also replace each `x.data[:] = y.data` by `x.become(y)`, so that the list of keys is forgotten:

```python
def size(self) -> int:
    """About how many cells there are, from one way down and three or four pages."""
    page, n = self.pager.get(self.root), 1
    while page.kind == BRANCH:
        n *= page.count + 1
        page = self.pager.get(child_of(page, (page.count + 1) // 2))
    return n * page.count
```

In `planner.py`, `join` tells the lookup which columns it's about:

```python
if any(slots(m.value) for m in used):  # it depends on the row on the left
    columns = [m.column for m in used] if len(used) == len(access.equal) else []
    return LookupJoin(left, access, columns, compile_expr(together(rest)) if rest else None, source.left)
```

And in `values.py`, two values of the same type are compared without a detour:

```python
def comparison(op: str) -> Operator | None:
    test = _tests.get(op)
    if test is None:
        return None

    def compare(a: Value, b: Value) -> Value:
        if a is None or b is None:
            return None
        if type(a) is type(b):
            return int(test(a, b))
        return int(test(order(a), order(b)))

    return compare
```

## Self-check

> [!CHECK]
> - What makes a random test better than a list of examples, and what can't it do?
> - How do you find out if a test is any good?
> - Why is `x and x.copy()` a trap?
> - Why does the join never do much more than twice the necessary work?

## Checkpoint

You've finished level 3. You've built a database: a file format, a tree, transactions, a language, a planner, and the proof that they work together.

It lives on **one** computer. If that computer burns, everything is gone. Level 4 spreads the truth over five of them, while the network drops messages and machines die.
