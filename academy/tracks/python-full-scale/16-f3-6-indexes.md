---
title: "F3.6: The planner"
group: "Level 3: Engine (coaldb)"
summary: Make a query 400 times faster without changing it - indexes, three kinds of join, conditions in the right place, and a planner that chooses.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

The query that took 52 seconds, with nothing changed in it:

```text
coaldb> select name, item from people p join orders o on o.person = p.id where p.id < 3;
name    item
------  -----
Ben C.  chair
(116.8 ms, 261 pages read)
```

Then an index, and the question how it's done now:

```text
coaldb> create index orders_person on orders (person);
ok
(486.0 ms, 0 pages read)
coaldb> explain select name, item from people p join orders o on o.person = p.id where p.id < 3;
join: for each row, find in orders with orders_person by o.person = p.id
  find in people by p.id < 3
```

## What you'll learn

- What an index is: one more tree
- Which conditions can use an index, and why the order of its columns matters
- Three ways to join, and when each is good
- Moving conditions down, and where that's forbidden
- Plans as text, so that tests can look at them
- When an index makes a query **slower**

## Step 1: an index is a tree

The table is a tree that's sorted by `id`. To find people by city, we'd like one that's sorted by city. So we build a second tree. Its keys are the city **and the row's own key**, and it has no values:

```python
@dataclass
class Index:
    name: str
    columns: tuple[int, ...]
    unique: bool
    tree: BTree

    def key(self, row: Row, row_key: bytes) -> bytes:
        """The row's own key at the end makes every entry different, and says where the row is."""
        return encode_key([row[c] for c in self.columns]) + row_key
```

Why the row's key? Many people live in Oslo, and a tree has each key only once. And when we've found an entry, its last 11 bytes tell us where the row is.

Now `encode_key` from F3.1 pays off. An index on `(city, age)` is simply `encode_key([city, age])`. The bytes sort by city first, and by age within the same city. Nobody has to write a comparison for two columns.

Each `insert`, `update` and `delete` has to change every index too, in the same transaction. That's the price of an index: each one makes writing slower and the file bigger.

A `unique` index comes almost for free. Before an entry is added, look whether there's one with the same beginning.

## Step 2: what an index can answer

An index on `(city, age)` is sorted like a phone book: by last name, and then by first name. It helps with these:

| Condition | What the tree does |
|---|---|
| `city = 'Oslo'` | one range |
| `city = 'Oslo' and age > 30` | one smaller range |
| `city > 'L'` | one range |
| `age > 30` | nothing. The ages are in order only **within** a city |

So the rule is: equal conditions on the first columns, and then at most one range. `way_in` goes through the columns of an index and collects what fits:

```python
def way_in(table: Table, index: Index | None, found: list[Match]) -> tuple[int, Access, list[Match]]:
    """How good this index is for these conditions, how to use it, and which conditions it takes care of."""
    primary = () if table.primary is None else (table.primary,)
    columns = primary if index is None else index.columns
    used: list[Match] = []
    for column in columns:
        equal = next((m for m in found if m.column == column and m.op == "="), None)
        if equal is None:
            break
        used.append(equal)
    n = len(used)
    access = Access(table, index, [compile_expr(m.value) for m in used])
    score = 10 * n
    if n == len(columns) and n and (index is None or index.unique):
        score = 1000 - n  # at most one row
    elif n < len(columns):
        for ops in ("><"):
            bound = next((m for m in found if m.column == columns[n] and m.op[0] == ops), None)
            if bound:
                used.append(bound)
                score += 4
                end = Bound(compile_expr(bound.value), bound.op.endswith("="))
                access.low, access.high = (end, access.high) if ops == ">" else (access.low, end)
    access.says = " and ".join(show(m.test)[1:-1] for m in used)
    return score, access, used
```

The table itself is treated like an index on its primary key. Each way gets points: finding exactly one row is the best, then the more equal columns the better, then a range. `best_way` takes the way with the most points.

An `Access` then turns the conditions into one range of keys:

```python
def cells(self, left: Row = ()) -> Iterator[tuple[bytes, Row]]:
    if self.index is None and self.is_scan:
        yield from self.table.scan()
        return
    values = [f(left) for f in self.equal]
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
```

It has to be exact at the ends. `b"\xff"` is larger than anything that can follow, so it closes a range behind all equal keys. And `age < 30` must not find the people whose age nobody knows. NULLs come first in the tree, so the range starts right behind them.

## Step 3: three ways to join

**For each row on the left, look up the partners.** With an index on the join column, that's a few page reads for each row. It's unbeatable if there are few rows on the left.

**With a dictionary.** Put all rows of the right table into a Python dictionary, by their join column. Then go through the left table once, and look into the dictionary for each row:

```python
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
```

It needs no index, and it reads each table exactly once. 5,000 people and 20,000 orders are 25,000 steps and not 100 million. This is called a **hash join**. The price is that the right table has to fit in memory.

**Everything with everything.** For a condition such as `p.age > o.id`, there's nothing to look up. This is the last resort.

## Step 4: early is better

`where p.id < 3` is about `people` only. So check it before the join, and then the join has 2 rows to deal with, and not 5,000. The planner cuts `where` at each `and`, and puts each piece at the first place where all of its columns are known.

There's one trap, and it has caught many database authors:

```sql
select name from people p left join orders o on o.person = p.id where o.id is null
```

This asks for people without orders. A `left join` keeps a person who has none, and fills the columns of the order with NULL. **After** that, `where` keeps exactly those rows. If the planner moved `o.id is null` into the join, it would look for orders without an id. There are none, so everybody would seem to be without orders. The answer would be wrong, and it would look good.

So for a `left join`, only the conditions in `on` can be a part of it:

```python
for source in others:
    now = ready(source.end)
    if source.left:  # where comes after a left join, on is a part of it
        step = filtered(self.join(step, source, source.on), now)
    else:
        step = self.join(step, source, source.on + now)
```

## Step 5: no sorting needed

If the rows already come in the right order, the sort can go. A table comes sorted by its primary key, and an index by its columns. With a `limit`, that changes everything. Three rows with the lowest balance: take the first three entries of the index, and stop.

```text
coaldb> explain select id, balance from people order by balance limit 3;
limit 3, offset 0
  find in people with by_balance, in order
```

It takes 0.4 ms, and it would take the same for a table with a billion rows.

## Break it: the helpful index

The index on `balance` is there. Let's use it for something else:

```text
coaldb> select count(name) from people where balance > 100;
       4448
(108.5 ms, 0 pages read)
coaldb> drop index by_balance;
ok
coaldb> select count(name) from people where balance > 100;
       4448
(32.7 ms, 0 pages read)
```

**With the index, it's three times slower.** Of 5,000 people, 4,448 have more than 100. So the index finds 4,448 entries, and for each one it goes down the tree of the table to fetch the row. Without the index, it reads the table from front to back, once.

An index is for finding **few** rows. As a rule of thumb: below a tenth of the table, it's good. Above that, reading everything is often faster. And on a spinning disk, where each jump costs 10 ms, the limit is lower still.

Our planner can't know this, because it doesn't know that 89% of the people have more than 100. Large databases collect **statistics** for it: how many different values there are, and how they're spread. That's what `ANALYZE` does. When a database suddenly chooses a terrible plan, old statistics are often the reason.

> [!TIP]
> Don't add an index because it might help. Look at the plan with `explain`, measure, add it, and measure again.

## Step 6: test the plan

A wrong plan gives the right answer, only slowly. No ordinary test would notice. So there's a file that looks at the plans:

```python
("sql", "plan"),
[
    ("select * from people where name = 'Ada'", ["keep if (name = 'Ada')", "  scan people"]),
    ("select * from people where 5 = id and name = 'Ada'",
     ["keep if (name = 'Ada')", "  find in people by 5 = id"]),
    ("select * from people where city = 'Oslo' and age > 30 and age <= 40",
     ["find in people with by_city by city = 'Oslo' and age > 30 and age <= 40"]),
    ("select * from people where age > 30",
     ["keep if (age > 30)", "  scan people"]),  # city comes first in the index
    ("select * from people where city = 'Oslo' order by age, id",
     ["find in people with by_city by city = 'Oslo'"]),
    ("select * from people order by city", ["sort by people.city", "  scan people"]),
    ("select * from people order by city limit 3",
     ["limit 3, offset 0", "  find in people with by_city, in order"]),
    ("select * from people order by id, name", ["scan people"]),
    ("select * from people order by id desc", ["sort by people.id desc", "  scan people"]),
    ("select * from people p join orders o on o.person = p.id where p.id = 1",
     ["join: for each row, find in orders with by_person by o.person = p.id", "  find in people by p.id = 1"]),
```

If someone changes the planner, and one of these changes with it, the test fails. Maybe the new plan is better. Then you change the test, on purpose. This is the same idea as the approved output in F1.5.

## Practice

**1.** There's an index on `name`. Why can't coaldb use it for `name like 'Ada%'`? It looks like a perfect range.

:::answer
`like` ignores upper and lower case, as in SQLite. So `'ADA L.'` and `'ada b.'` match too, and they're in quite different places of the index. A range from `Ada` to `Adb` would lose them. SQLite can only use an index here if you switch the case on, or if the index ignores the case too.
:::

**2.** You have an index on `(city, age)`. Is an index on `(city)` of any use as well? And one on `(age)`?

:::answer
`(city)` isn't needed. The first index is sorted by city already, and answers everything that the second one could. `(age)` is a different matter: for `age > 30` alone, the first index is no help.
:::

**3.** `select count(*) from orders where person = 7` with an index on `person`. What could the database leave out here?

:::answer
The rows. The index has everything that the question needs: the entries with person 7 only have to be counted. This is a **covering index**. coaldb still fetches each row. To change that, the planner has to find out which columns a query uses at all, and `Access` needs a way to make a row from an index entry. It's a good exercise for a weekend.
:::

## The files

:::solution src/coaldb/catalog.py
```python
"""Which tables and indexes there are. The list is a table like any other, in the tree with root 1."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from coaldb.btree import BTree
from coaldb.errors import ConstraintError, DatabaseError
from coaldb.pager import Pager
from coaldb.parser import parse
from coaldb.records import KEY_OF_A_NUMBER, Row, Value, decode_row, decode_whole_number, encode_key, encode_row
from coaldb.tree import ColumnDef, CreateIndex, CreateTable
from coaldb.values import kind

ROOT = 1


@dataclass
class Index:
    name: str
    columns: tuple[int, ...]
    unique: bool
    tree: BTree

    def key(self, row: Row, row_key: bytes) -> bytes:
        """The row's own key at the end makes every entry different, and says where the row is."""
        return encode_key([row[c] for c in self.columns]) + row_key


@dataclass
class Table:
    name: str
    columns: tuple[ColumnDef, ...]
    tree: BTree
    indexes: list[Index] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.primary = next((i for i, c in enumerate(self.columns) if c.primary), None)

    def place(self, column: str) -> int:
        for i, c in enumerate(self.columns):
            if c.name == column:
                return i
        raise DatabaseError(f"the table {self.name} has no column {column}")

    def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[tuple[bytes, Row]]:
        for key, value in self.tree.scan(start, end):
            yield key, decode_row(value)

    def get(self, key: bytes) -> Row | None:
        value = self.tree.get(key)
        return None if value is None else decode_row(value)

    def fitting(self, values: Sequence[Value]) -> Row:
        """The values as this table stores them, or an error if they break a rule."""
        row = list(values)
        for i, column in enumerate(self.columns):
            value = row[i]
            if value is None:
                if column.not_null and not column.primary:
                    raise ConstraintError(f"{self.name}.{column.name} can't be null")
                continue
            if column.type == "real" and isinstance(value, int):
                row[i] = float(value)
            elif column.type == "integer" and isinstance(value, float) and value.is_integer():
                row[i] = int(value)
            elif column.type != kind(value):
                raise ConstraintError(f"{self.name}.{column.name} is {column.type}, and can't hold {kind(value)}")
        return tuple(row)

    def insert(self, values: Sequence[Value]) -> None:
        row = self.fitting(values)
        number = None if self.primary is None else row[self.primary]
        if number is None:
            last = self.tree.last_key()
            number = 1 if last is None else decode_whole_number(last) + 1
            if self.primary is not None:
                row = (*row[: self.primary], number, *row[self.primary + 1 :])
        key = encode_key([number])
        if self.tree.get(key) is not None:
            raise ConstraintError(f"{self.name} has a row {decode_whole_number(key)} already")
        self._write(key, row)

    def update(self, key: bytes, old: Row, values: Sequence[Value]) -> None:
        row = self.fitting(values)
        new_key = key
        if self.primary is not None:
            if row[self.primary] is None:
                raise ConstraintError(f"{self.name}.{self.columns[self.primary].name} can't be null")
            new_key = encode_key([row[self.primary]])
            if new_key != key and self.tree.get(new_key) is not None:
                raise ConstraintError(f"{self.name} has a row {decode_whole_number(new_key)} already")
        self.delete(key, old)
        self._write(new_key, row)

    def delete(self, key: bytes, row: Row) -> None:
        self.tree.delete(key)
        for index in self.indexes:
            index.tree.delete(index.key(row, key))

    def _write(self, key: bytes, row: Row) -> None:
        for index in self.indexes:
            self.add_to_index(index, key, row)
        self.tree.put(key, encode_row(row))

    def add_to_index(self, index: Index, key: bytes, row: Row) -> None:
        values = [row[c] for c in index.columns]
        if index.unique and None not in values:  # two unknown values aren't the same
            start = encode_key(values)
            if next(index.tree.scan(start, start + b"\xff"), None):
                raise ConstraintError(f"{', '.join(self.columns[c].name for c in index.columns)} has to be unique "
                                      f"in {self.name}, and {values} is there already")  # fmt: skip
        index.tree.put(index.key(row, key), b"")


class Catalog:
    def __init__(self, pager: Pager) -> None:
        self.pager = pager
        self.tree = BTree(pager, ROOT)
        self.tables: dict[str, Table] = {}
        for _, value in self.tree.scan():
            _, root, sql = decode_row(value)
            assert isinstance(root, int) and isinstance(sql, str)
            match parse(sql):
                case CreateTable(name, columns):
                    self.tables[name] = Table(name, columns, BTree(pager, root))
                case CreateIndex() as made:
                    self._attach(made, root)

    @staticmethod
    def create(pager: Pager) -> None:
        tree = BTree.create(pager)
        assert tree.root == ROOT

    def table(self, name: str) -> Table:
        if name not in self.tables:
            raise DatabaseError(f"there's no table {name}")
        return self.tables[name]

    def add_table(self, made: CreateTable, sql: str) -> None:
        if made.name in self.tables:
            raise DatabaseError(f"there's a table {made.name} already")
        names = [c.name for c in made.columns]
        if len(set(names)) != len(names):
            raise DatabaseError("two columns have the same name")
        primary = [c for c in made.columns if c.primary]
        if len(primary) > 1 or any(c.type != "integer" for c in primary):
            raise DatabaseError("a primary key is one integer column. For others, use not null and unique")
        root = self._remember(made.name, sql)
        self.tables[made.name] = Table(made.name, made.columns, BTree(self.pager, root))
        for column in made.columns:
            if column.unique:
                name = f"{made.name}_{column.name}_unique"
                self.add_index(CreateIndex(name, made.name, (column.name,), True),
                               f'create unique index "{name}" on "{made.name}" ("{column.name}")')  # fmt: skip

    def add_index(self, made: CreateIndex, sql: str) -> None:
        if any(index.name == made.name for table in self.tables.values() for index in table.indexes):
            raise DatabaseError(f"there's an index {made.name} already")
        table = self.table(made.table)
        for column in made.columns:
            table.place(column)
        index = self._attach(made, self._remember(made.name, sql))
        for key, row in table.scan():
            table.add_to_index(index, key, row)

    def _attach(self, made: CreateIndex, root: int) -> Index:
        table = self.table(made.table)
        columns = tuple(table.place(c) for c in made.columns)
        index = Index(made.name, columns, made.unique, BTree(self.pager, root))
        table.indexes.append(index)
        return index

    def _remember(self, name: str, sql: str) -> int:
        root = BTree.create(self.pager).root
        last = self.tree.last_key()
        number = 1 if last is None else decode_whole_number(last) + 1
        self.tree.put(encode_key([number]), encode_row([name, root, sql]))
        return root

    def _forget(self, tree: BTree) -> None:
        tree.destroy()
        for key, value in list(self.tree.scan()):
            if decode_row(value)[1] == tree.root:
                self.tree.delete(key)

    def drop_table(self, name: str) -> None:
        table = self.table(name)
        for index in table.indexes:
            self._forget(index.tree)
        self._forget(table.tree)
        del self.tables[name]

    def drop_index(self, name: str) -> None:
        for table in self.tables.values():
            for index in table.indexes:
                if index.name == name:
                    self._forget(index.tree)
                    table.indexes.remove(index)
                    return
        raise DatabaseError(f"there's no index {name}")


def row_key_of(index_key: bytes) -> bytes:
    return index_key[-KEY_OF_A_NUMBER:]
```
:::

:::solution src/coaldb/operators.py
```python
"""The steps of a query. Each one takes rows from the step before, does one thing, and hands them on one by one."""

from collections.abc import Callable, Iterator, Sequence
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


@dataclass
class LookupJoin:
    """For each row on the left, look up the ones that match in a tree or an index."""

    left: Operator
    access: Access
    test: Function | None
    keep_left: bool

    def rows(self) -> Iterator[Row]:
        empty: Row = (None,) * len(self.access.table.columns)
        for left in self.left.rows():
            found = False
            for _, right in self.access.cells(left):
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

:::solution src/coaldb/planner.py
```python
"""From what is wanted to how it's done."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from coaldb.catalog import Catalog, Index, Table
from coaldb.compiler import AGGREGATES, Scope, compile_expr, resolve
from coaldb.errors import DatabaseError
from coaldb.operators import (
    Access,
    Bound,
    Collect,
    Distinct,
    Filter,
    Group,
    HashJoin,
    Limit,
    LookupJoin,
    OneRow,
    Operator,
    Project,
    Read,
    Sort,
)  # fmt: skip
from coaldb.records import Row, Value
from coaldb.tree import (
    Binary,
    Call,
    Column,
    Expr,
    Item,
    Literal,
    Order,
    Select,
    Slot,
    Source,
    parts,
    rebuild,
    show,
)  # fmt: skip
from coaldb.values import truth

MIRROR = {"=": "=", "<": ">", "<=": ">=", ">": "<", ">=": "<="}


# Small tools for expressions


def conditions(e: Expr | None) -> list[Expr]:
    """a and (b and c) as three conditions, so that each one can be checked as early as possible."""
    match e:
        case None:
            return []
        case Binary("and", left, right):
            return conditions(left) + conditions(right)
        case _:
            return [e]


def together(tests: Sequence[Expr]) -> Expr:
    all_of_them, *rest = tests
    for test in rest:
        all_of_them = Binary("and", all_of_them, test)
    return all_of_them


def slots(e: Expr) -> set[int]:
    return {e.index} if isinstance(e, Slot) else {index for part in parts(e) for index in slots(part)}


def shift(e: Expr, by: int) -> Expr:
    return Slot(e.index + by, e.name) if isinstance(e, Slot) else rebuild(e, lambda part: shift(part, by))


def has_aggregate(e: Expr) -> bool:
    return (isinstance(e, Call) and e.name in AGGREGATES) or any(map(has_aggregate, parts(e)))


def filtered(step: Operator, tests: Sequence[Expr]) -> Operator:
    if not tests:
        return step
    test = together(tests)
    return Filter(step, compile_expr(test), show(test))


# The best way into a table


@dataclass
class Match:
    """A condition that compares a column with something that's known before we read the table."""

    column: int
    op: str
    value: Expr
    test: Expr  # the whole condition


def matches(tests: Sequence[Expr], start: int, width: int) -> list[Match]:
    found = []
    for test in tests:
        if not isinstance(test, Binary) or test.op not in MIRROR:
            continue
        for column, op, value in (test.left, test.op, test.right), (test.right, MIRROR[test.op], test.left):
            if isinstance(column, Slot) and start <= column.index < start + width:
                if all(slot < start for slot in slots(value)):
                    found.append(Match(column.index - start, op, value, test))
                break
    return found


def way_in(table: Table, index: Index | None, found: list[Match]) -> tuple[int, Access, list[Match]]:
    """How good this index is for these conditions, how to use it, and which conditions it takes care of."""
    primary = () if table.primary is None else (table.primary,)
    columns = primary if index is None else index.columns
    used: list[Match] = []
    for column in columns:
        equal = next((m for m in found if m.column == column and m.op == "="), None)
        if equal is None:
            break
        used.append(equal)
    n = len(used)
    access = Access(table, index, [compile_expr(m.value) for m in used])
    score = 10 * n
    if n == len(columns) and n and (index is None or index.unique):
        score = 1000 - n  # at most one row
    elif n < len(columns):
        for ops in ("><"):
            bound = next((m for m in found if m.column == columns[n] and m.op[0] == ops), None)
            if bound:
                used.append(bound)
                score += 4
                end = Bound(compile_expr(bound.value), bound.op.endswith("="))
                access.low, access.high = (end, access.high) if ops == ">" else (access.low, end)
    access.says = " and ".join(show(m.test)[1:-1] for m in used)
    return score, access, used


def best_way(table: Table, found: list[Match]) -> tuple[Access, list[Match]]:
    ways = [way_in(table, index, found) for index in (None, *table.indexes)]
    score, access, used = max(ways, key=lambda way: way[0])
    return (access, used) if score else (Access(table), [])


def comes_sorted(access: Access, wanted: list[int]) -> bool:
    """Whether the rows arrive in the order of these columns anyway."""
    primary = [] if access.table.primary is None else [access.table.primary]
    columns = [*(access.index.columns if access.index else ()), *primary]
    fixed = columns[: len(access.equal)]  # these are the same in all rows
    left = [c for c in wanted if c not in fixed]
    for has, wants in zip(columns[len(fixed) :], left, strict=False):
        if has != wants:
            return False
        if has in primary:
            return True  # no two rows are equal here, so nothing behind it matters
    return len(left) <= len(columns) - len(fixed)


# The whole query


@dataclass
class Opened:
    table: Table
    start: int  # where its columns begin in the joined row
    on: list[Expr]
    left: bool

    @property
    def end(self) -> int:
        return self.start + len(self.table.columns)


@dataclass
class Plan:
    names: list[str]
    root: Operator


@dataclass
class Planner:
    catalog: Catalog
    sql: str
    params: Sequence[Value] = ()
    places: list[tuple[str, str]] = field(default_factory=list)

    def resolve(self, e: Expr) -> Expr:
        return resolve(e, Scope(self.sql, tuple(self.places)), self.params)

    def condition(self, e: Expr | None) -> list[Expr]:
        tests = [self.resolve(test) for test in conditions(e)]
        if any(map(has_aggregate, tests)):
            raise DatabaseError("where and on look at single rows. For count, sum and the others, use having")
        return tests

    def constant(self, e: Expr | None) -> Value:
        return None if e is None else compile_expr(resolve(e, Scope(self.sql), self.params))(())

    def select(self, select: Select) -> Plan:
        sources = [self.open(source) for source in select.sources]
        items = self.items(select)
        exprs = [self.resolve(item.expr) for item in items]
        order = [(self.order_by(o, items, exprs), o.descending) for o in select.order]
        group = [self.resolve(self.group_by(e, items)) for e in select.group]
        having = [self.resolve(test) for test in conditions(select.having)]
        where = self.condition(select.where)
        grouped = bool(group or having) or any(map(has_aggregate, [*exprs, *(e for e, _ in order)]))
        if not sources:
            step, is_sorted = filtered(OneRow(), where), False
        else:
            step, is_sorted = self.read(sources, where, [] if grouped else order, select.limit is not None)
        if grouped:
            grouping = Grouping(group)
            exprs = [grouping.after(e) for e in exprs]
            order = [(grouping.after(e), descending) for e, descending in order]
            having = [grouping.after(e) for e in having]
            step = Group(step, [compile_expr(e) for e in group], grouping.collect, ", ".join(map(show, group)))
            step = filtered(step, having)
        if order and not is_sorted:
            says = ", ".join(show(e) + " desc" * descending for e, descending in order)
            step = Sort(step, [(compile_expr(e), descending) for e, descending in order], says)
        step = Project(step, [compile_expr(e) for e in exprs])
        if select.distinct:
            step = Distinct(step)
        if select.limit or select.offset:
            step = Limit(step, self.constant(select.limit), self.constant(select.offset))
        return Plan([item.name for item in items], step)

    def open(self, source: Source) -> Opened:
        table = self.catalog.table(source.table)
        if any(name == source.name for name, _ in self.places):
            raise DatabaseError(f"two tables are called {source.name}. Give one of them another name")
        start = len(self.places)
        self.places += [(source.name, c.name) for c in table.columns]
        return Opened(table, start, self.condition(source.on), source.left)

    def items(self, select: Select) -> list[Item]:
        items: list[Item] = []
        for item in select.items:
            if isinstance(item, Item):
                items.append(item)
                continue
            columns = [Item(Column(t, c), c) for t, c in self.places if item.table in (None, t)]
            if not columns:
                raise DatabaseError(f"there's no table {item.table} here" if item.table else "* needs a table")
            items += columns
        return items

    def order_by(self, order: Order, items: list[Item], exprs: list[Expr]) -> Expr:
        """2 is the second item, and a name is first of all the name of an item."""
        match order.expr:
            case Literal(int() as n):
                if not 1 <= n <= len(items):
                    raise DatabaseError(f"order by {n}, but there are {len(items)} columns")
                return exprs[n - 1]
            case Column(None, name):
                for item, e in zip(items, exprs, strict=True):
                    if item.name == name:
                        return e
        return self.resolve(order.expr)

    def group_by(self, e: Expr, items: list[Item]) -> Expr:
        match e:
            case Literal(int() as n) if 1 <= n <= len(items):
                return items[n - 1].expr
            case Column(None, name) if all(column != name for _, column in self.places):
                return next((item.expr for item in items if item.name == name), e)
        return e

    def read(
        self, sources: list[Opened], where: list[Expr], order: list[tuple[Expr, bool]], limited: bool
    ) -> tuple[Operator, bool]:
        """Join the tables in the order in which they're written. Each condition is used as early as possible."""
        first, *others = sources
        waiting = where

        def ready(end: int) -> list[Expr]:
            nonlocal waiting
            now = [test for test in waiting if all(slot < end for slot in slots(test))]
            waiting = [test for test in waiting if test not in now]
            return now

        tests = ready(first.end)
        access, used = best_way(first.table, matches(tests, 0, first.end))
        wanted = [e.index for e, descending in order if isinstance(e, Slot) and e.index < first.end and not descending]
        can_be_sorted = bool(order) and len(wanted) == len(order)
        if can_be_sorted and limited and access.is_scan and not comes_sorted(access, wanted):
            # With a limit, it's worth taking the rows in the order of an index and stopping early
            for index in first.table.indexes:
                if comes_sorted(in_order := Access(first.table, index), wanted):
                    access = in_order
                    break
        step = filtered(Read(access), [t for t in tests if all(t is not m.test for m in used)])
        for source in others:
            now = ready(source.end)
            if source.left:  # where comes after a left join, on is a part of it
                step = filtered(self.join(step, source, source.on), now)
            else:
                step = self.join(step, source, source.on + now)
        return step, can_be_sorted and comes_sorted(access, wanted)

    def join(self, left: Operator, source: Opened, tests: list[Expr]) -> Operator:
        table, start = source.table, source.start
        access, used = best_way(table, matches(tests, start, len(table.columns)))
        rest = [t for t in tests if all(t is not m.test for m in used)]
        if any(slots(m.value) for m in used):  # it depends on the row on the left
            return LookupJoin(left, access, compile_expr(together(rest)) if rest else None, source.left)
        # Everything that is about the right table alone can be checked before the join
        alone = [t for t in rest if slots(t) and min(slots(t)) >= start]
        right = filtered(Read(access), [shift(t, -start) for t in alone])
        rest = [t for t in rest if t not in alone]
        left_key, right_key = [], []
        for test in list(rest):
            if isinstance(test, Binary) and test.op == "=":
                for a, b in (test.left, test.right), (test.right, test.left):
                    if slots(a) and slots(b) and max(slots(a)) < start <= min(slots(b)):
                        left_key.append(compile_expr(a))
                        right_key.append(compile_expr(shift(b, -start)))
                        rest.remove(test)
                        break
        last = compile_expr(together(rest)) if rest else None
        return HashJoin(left, right, left_key, right_key, last, source.left, len(table.columns))

    def find(self, table: Table, where: Expr | None) -> Iterator[tuple[bytes, Row]]:
        """The rows to change or delete, together with their keys."""
        self.places = [(table.name, c.name) for c in table.columns]
        tests = self.condition(where)
        access, _ = best_way(table, matches(tests, 0, len(table.columns)))
        test = compile_expr(together(tests)) if tests else None
        return (cell for cell in access.cells() if test is None or truth(test(cell[1])))


@dataclass
class Grouping:
    """After the group step, a row holds the values of the group and the aggregates, and nothing else."""

    group: list[Expr]
    collect: list[Collect] = field(default_factory=list)
    known: dict[str, Slot] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for i, e in enumerate(self.group):
            if has_aggregate(e):
                raise DatabaseError("group by can't use an aggregate")
            self.known.setdefault(repr(e), Slot(i, show(e)))

    def after(self, e: Expr) -> Expr:
        """The same expression, for the rows that come out of the group step."""
        if repr(e) in self.known:
            return self.known[repr(e)]
        if isinstance(e, Slot):
            raise DatabaseError(f"{e.name} has many values in a group. Put it into group by, or into an aggregate")
        if not isinstance(e, Call) or e.name not in AGGREGATES:
            return rebuild(e, self.after)
        if any(map(has_aggregate, e.args)):
            raise DatabaseError("there can't be an aggregate in an aggregate")
        slot = self.known[repr(e)] = Slot(len(self.group) + len(self.collect), show(e))
        self.collect.append(Collect(e.name, compile_expr(e.args[0]) if e.args else None, e.distinct))
        return slot
```
:::

:::solution src/coaldb/database.py
```python
"""What other programs use: open a file, and send it SQL."""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from coaldb.catalog import Catalog, Table
from coaldb.compiler import compile_expr
from coaldb.disk import Disk
from coaldb.errors import CorruptError, DatabaseError
from coaldb.operators import picture
from coaldb.pager import Pager
from coaldb.parser import Parser
from coaldb.planner import Planner, has_aggregate
from coaldb.records import Row, Value
from coaldb.tree import (
    CreateIndex,
    CreateTable,
    Delete,
    Drop,
    Explain,
    Insert,
    Select,
    Statement,
    Transaction,
    Update,
)  # fmt: skip


@dataclass
class Result:
    columns: list[str] = field(default_factory=list)
    rows: list[Row] = field(default_factory=list)
    changed: int = 0


@lru_cache(maxsize=500)
def understood(sql: str) -> tuple[Statement, int]:
    """The statement, and how many question marks it has. Programs send the same ones over and over."""
    parser = Parser(sql)
    return parser.whole(), parser.params


class Database:
    def __init__(self, path: str | Path, disk: Disk | None = None, cache: int = 2000) -> None:
        self.pager = Pager(Path(path), cache=cache, disk=disk)
        if self.pager.meta[0] == 1:
            Catalog.create(self.pager)
            self.pager.commit()
        self.catalog = Catalog(self.pager)
        self.in_transaction = False

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        """A transaction that is still open is taken back."""
        self.pager.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """All or nothing: commit at the end, or take everything back if there's an error."""
        self.execute("begin")
        try:
            yield
        except BaseException:
            self.execute("rollback")
            raise
        self.execute("commit")

    def execute(self, sql: str, params: Sequence[Value] = ()) -> Result:
        statement, expected = understood(sql)
        if len(params) != expected:
            raise DatabaseError(f"the statement has {expected} question marks, and there are {len(params)} values")
        match statement:
            case Transaction(word):
                self._transaction(word)
                return Result()
            case Select():
                plan = Planner(self.catalog, sql, params).select(statement)
                return Result(plan.names, list(plan.root.rows()))
            case Explain(select):
                plan = Planner(self.catalog, sql, params).select(select)
                return Result(["plan"], [(line,) for line in picture(plan.root)])
        self.pager.savepoint()
        try:
            changed = self._change(statement, sql, params)
        except BaseException:
            self.pager.undo()  # one bad row, and the whole statement hasn't happened
            self.catalog = Catalog(self.pager)
            raise
        self.pager.release()
        if not self.in_transaction:
            self.pager.commit()
        return Result(changed=changed)

    def _transaction(self, word: str) -> None:
        if word == "begin":
            if self.in_transaction:
                raise DatabaseError("there's a transaction already")
            self.in_transaction = True
            return
        if not self.in_transaction:
            raise DatabaseError(f"there's no transaction to {word}")
        self.in_transaction = False
        if word == "commit":
            self.pager.commit()
        else:
            self.pager.rollback()
            self.catalog = Catalog(self.pager)

    def _change(self, statement: Statement, sql: str, params: Sequence[Value]) -> int:
        planner = Planner(self.catalog, sql, params)
        match statement:
            case CreateTable():
                self.catalog.add_table(statement, sql)
            case CreateIndex():
                self.catalog.add_index(statement, sql)
            case Drop("table", name):
                self.catalog.drop_table(name)
            case Drop(_, name):
                self.catalog.drop_index(name)
            case Insert():
                return self._insert(statement, planner)
            case Update(name, changes, where):
                table = self.catalog.table(name)
                cells = list(planner.find(table, where))  # first find them all, then change them
                new = [(table.place(column), planner.resolve(e)) for column, e in changes]
                if any(has_aggregate(e) for _, e in new):
                    raise DatabaseError("update can't use an aggregate")
                functions = [(place, compile_expr(e)) for place, e in new]
                for key, row in cells:
                    values = list(row)
                    for place, f in functions:
                        values[place] = f(row)
                    table.update(key, row, values)
                return len(cells)
            case Delete(name, where):
                table = self.catalog.table(name)
                cells = list(planner.find(table, where))
                for key, row in cells:
                    table.delete(key, row)
                return len(cells)
        return 0

    def _insert(self, insert: Insert, planner: Planner) -> int:
        table = self.catalog.table(insert.table)
        places = [table.place(c) for c in insert.columns] or list(range(len(table.columns)))
        if len(set(places)) != len(places):
            raise DatabaseError("a column is there twice")
        for row in insert.rows:
            if len(row) != len(places):
                raise DatabaseError(f"{len(places)} columns, but {len(row)} values")
            values: list[Value] = [None] * len(table.columns)
            for place, e in zip(places, row, strict=True):
                values[place] = planner.constant(e)
            table.insert(values)
        return len(insert.rows)

    def check(self) -> list[str]:
        """Read everything, and compare the indexes with their tables. Says what was checked, or raises an error."""
        used = [0, *self.catalog.tree.pages()]
        says = []
        for table in self.catalog.tables.values():
            used += table.tree.pages()
            says.append(f"{table.name}: {self._check_table(table, used)} rows, {len(table.indexes)} indexes")
        pages, free = self.pager.meta
        while free and len(used) <= pages:
            used.append(free)
            free = self.pager.get(free).link
        if sorted(used) != list(range(pages)):
            raise CorruptError("some pages are lost, or used twice")
        return [*says, f"{pages} pages, no damage"]

    def _check_table(self, table: Table, used: list[int]) -> int:
        rows = list(table.scan())
        for index in table.indexes:
            used += index.tree.pages()
            if [key for key, _ in index.tree.scan()] != sorted(index.key(row, key) for key, row in rows):
                raise CorruptError(f"the index {index.name} doesn't fit its table")
        return len(rows)
```
:::

:::solution tests/test_plans.py
```python
"""Plans are checked as text. If one of these changes, somebody should have wanted it."""

import pytest

from coaldb.database import Database


@pytest.fixture
def db(tmp_path):
    with Database(tmp_path / "x.coal") as db:
        db.execute("create table people (id integer primary key, name text, city text, age integer)")
        db.execute("create table orders (id integer primary key, person integer, day text)")
        db.execute("create index by_city on people (city, age)")
        db.execute("create index by_person on orders (person)")
        yield db


@pytest.mark.parametrize(
    ("sql", "plan"),
    [
        ("select * from people where name = 'Ada'", ["keep if (name = 'Ada')", "  scan people"]),
        ("select * from people where 5 = id and name = 'Ada'",
         ["keep if (name = 'Ada')", "  find in people by 5 = id"]),
        ("select * from people where city = 'Oslo' and age > 30 and age <= 40",
         ["find in people with by_city by city = 'Oslo' and age > 30 and age <= 40"]),
        ("select * from people where age > 30",
         ["keep if (age > 30)", "  scan people"]),  # city comes first in the index
        ("select * from people where city = 'Oslo' order by age, id",
         ["find in people with by_city by city = 'Oslo'"]),
        ("select * from people order by city", ["sort by people.city", "  scan people"]),
        ("select * from people order by city limit 3",
         ["limit 3, offset 0", "  find in people with by_city, in order"]),
        ("select * from people order by id, name", ["scan people"]),
        ("select * from people order by id desc", ["sort by people.id desc", "  scan people"]),
        ("select * from people p join orders o on o.person = p.id where p.id = 1",
         ["join: for each row, find in orders with by_person by o.person = p.id", "  find in people by p.id = 1"]),
        ("select * from people p left join orders o on o.day = p.city and o.id > 5 where o.id is null",
         ["keep if (o.id is null)", "  left join with a dictionary", "    scan people",
          "    find in orders by o.id > 5"]),
        ("select * from orders o join people p on p.age > o.id where p.name = 'Ada'",
         ["join everything with everything", "  scan orders", "  keep if (p.name = 'Ada')", "    scan people"]),
        ("select city, count(*) from people group by city having count(*) > 1 order by 2 desc",
         ["sort by count(*) desc", "  keep if (count(*) > 1)", "    group by city", "      scan people"]),
    ],
)  # fmt: skip
def test_plan(db, sql, plan):
    assert [line for (line,) in db.execute(f"explain {sql}").rows] == plan
```
:::

:::solution tests/test_sql.py
```python
import random
from pathlib import Path

import pytest
from simdisk import PowerCut, SimDisk

from coaldb.database import Database
from coaldb.errors import ConstraintError, DatabaseError

SHOP = """
create table people (id integer primary key, name text not null, city text);
create table orders (id integer primary key, person integer, item text not null, price real not null);
insert into people values (1, 'Ada', 'Oslo'), (2, 'Ben', 'Lima'), (3, 'Cleo', 'Oslo'), (4, 'Dan', null);
insert into orders (person, item, price) values
  (1, 'lamp', 30), (1, 'desk', 120.5), (2, 'lamp', 30), (3, 'chair', 55), (null, 'gift', 10)
"""


@pytest.fixture
def db(tmp_path):
    with Database(tmp_path / "shop.coal") as db:
        for sql in SHOP.split(";"):
            db.execute(sql)
        yield db


@pytest.mark.parametrize(
    ("sql", "rows"),
    [
        ("select 1 + 1", [(2,)]),
        ("select name from people where city = 'Oslo' order by name desc", [("Cleo",), ("Ada",)]),
        ("select name from people where not city = 'Oslo'", [("Ben",)]),  # nobody knows where Dan lives
        ("select count(*), count(city), count(distinct city) from people", [(4, 3, 2)]),
        ("select count(*), sum(id) from people where id > 100", [(0, None)]),
        ("select city, count(*) n from people group by city order by n desc, city",
         [("Oslo", 2), (None, 1), ("Lima", 1)]),
        ("select name, item from people join orders on person = people.id where price > 50 order by 1",
         [("Ada", "desk"), ("Cleo", "chair")]),
        ("select name, item from people p left join orders o on o.person = p.id and price > 50 order by p.id",
         [("Ada", "desk"), ("Ben", None), ("Cleo", "chair"), ("Dan", None)]),
        ("select name from people p left join orders o on o.person = p.id where o.id is null", [("Dan",)]),
        ("select name, sum(price) total from people p join orders on person = p.id group by name having count(*) > 1",
         [("Ada", 150.5)]),
        ("select distinct item from orders order by item limit 2 offset 1", [("desk",), ("gift",)]),
        ("select -7 / 2, -7 % 2, 7 / 2.0, 1 / 0", [(-3, -1, 3.5, None)]),
        ("select null = null, null or 1, null and 0, null in (1), 1 in (2, null)", [(None, 1, 0, None, None)]),
        ("select 'a%c' like 'A%c', 'abc' like 'a_', 'x' < 1, 'a' || 1", [(1, 0, 0, "a1")]),
    ],
)  # fmt: skip
def test_select(db, sql, rows):
    assert db.execute(sql).rows == rows


@pytest.mark.parametrize(
    ("sql", "message"),
    [
        ("select nmae from people", "there's no column nmae\n  select nmae"),
        ("select id from people join orders on 1", "which id\\? It could be the one of people or orders"),
        ("select * from persons", "there's no table persons"),
        ("select name, count(*) from people", "name has many values in a group"),
        ("select 1 from people where count(*) > 1", "use having"),
        ("select sqrt(2)", "no function sqrt"),
        ("select upper(name, 1) from people", "can't take 2 arguments"),
        ("select name + 1 from people", "can't calculate text \\+ integer"),
        ("select name from people where name", "a condition has to be a number, not text"),
        ("select * from people, orders", "should end here"),
        ("select 9223372036854775807 + 1", "64 bits"),
        ("insert into people values (1, 'x')", "3 columns, but 2 values"),
        ("select ?", "1 question marks, and there are 0 values"),
        ("select * from people join people on 1", "two tables are called people"),
        ("create table people (a int)", "a table people already"),
        ("create table x (a text primary key)", "a primary key is one integer column"),
        ("commit", "no transaction"),
    ],
)
def test_mistakes(db, sql, message):
    with pytest.raises(DatabaseError, match=message):
        db.execute(sql)


@pytest.mark.parametrize(
    ("sql", "message"),
    [
        ("insert into people values (9, 'Eva', 'Rome'), (2, 'Finn', 'Rome')", "people has a row 2 already"),
        ("insert into people (id) values (9)", "people.name can't be null"),
        ("update people set name = case when id < 3 then 'x' end", "people.name can't be null"),
        ("insert into orders (item, price) values ('x', 'cheap')", "orders.price is real, and can't hold text"),
        ("create unique index one_per_city on people (city)", "city has to be unique in people"),
        ("update people set id = 2 where id = 1", "a row 2 already"),
    ],
)
def test_a_statement_that_breaks_a_rule_changes_nothing(db, sql, message):
    before = db.execute("select * from people").rows
    db.execute("begin")
    db.execute("insert into people values (5, 'Eva', 'Rome')")
    with pytest.raises(ConstraintError, match=message):
        db.execute(sql)
    db.execute("commit")  # what came before in the same transaction is still there
    assert db.execute("select * from people").rows == [*before, (5, "Eva", "Rome")]
    db.check()


def test_a_value_is_never_a_part_of_the_statement(db):
    evil = "x' or 1 = 1 --"
    assert db.execute("select * from people where name = ?", [evil]).rows == []
    db.execute("insert into people (name) values (?)", [evil])
    assert db.execute("select id, name from people where name = ?", [evil]).rows == [(5, evil)]


def test_update_and_delete(db):
    assert db.execute("update orders set price = price * 2, item = upper(item) where item = 'lamp'").changed == 2
    assert db.execute("select sum(price) from orders where item = 'LAMP'").rows == [(120.0,)]
    assert db.execute("delete from orders where person is null").changed == 1
    db.execute("update people set id = id + 10 where id > 2")
    assert db.execute("select id from people").rows == [(1,), (2,), (13,), (14,)]


def test_a_transaction_is_all_or_nothing(db):
    with pytest.raises(ZeroDivisionError), db.transaction():
        db.execute("create table extra (a int)")
        db.execute("delete from people")
        raise ZeroDivisionError
    assert len(db.execute("select * from people").rows) == 4
    with pytest.raises(DatabaseError, match="no table extra"):
        db.execute("select * from extra")
    with db.transaction():
        db.execute("delete from people where id = 1")
    assert len(db.execute("select * from people").rows) == 3


def test_everything_is_there_after_a_restart(tmp_path):
    with Database(tmp_path / "x.coal") as db:
        db.execute("create table t (id integer primary key, a text unique)")
        db.execute("insert into t (a) values ('x')")
        db.execute("begin")
        db.execute("insert into t (a) values ('never committed')")
    with Database(tmp_path / "x.coal") as db:
        assert db.execute("select * from t").rows == [(1, "x")]
        with pytest.raises(ConstraintError):
            db.execute("insert into t (a) values ('x')")


def test_drop_gives_the_pages_back(db):
    db.execute("create table big (id integer primary key, t text unique)")
    with db.transaction():
        for i in range(2000):
            db.execute("insert into big (t) values (?)", [f"{i} " + "x" * 50])
    pages, _ = db.pager.meta
    db.execute("drop table big")
    db.check()
    db.execute("create table big (id integer primary key, t text)")
    with db.transaction():
        for i in range(2000):
            db.execute("insert into big (t) values (?)", [f"{i} " + "x" * 50])
    assert db.pager.meta[0] == pages


def test_two_unknown_values_are_not_the_same(db):
    db.execute("create table x (a int unique)")
    db.execute("insert into x values (null), (null), (1)")
    with pytest.raises(ConstraintError):
        db.execute("insert into x values (1)")


def move_money(disk: SimDisk, done: list[int]) -> None:
    db = Database(Path("bank.coal"), disk=disk)
    if not db.catalog.tables:
        with db.transaction():
            db.execute("create table accounts (id integer primary key, balance integer, note text)")
            db.execute("create index by_balance on accounts (balance)")
            for _ in range(20):
                db.execute("insert into accounts (balance) values (100)")
    rng = random.Random(1)
    for i in range(15):
        a, b = rng.sample(range(1, 21), 2)
        note = "x" * rng.randrange(900)
        with db.transaction():
            db.execute("update accounts set balance = balance - 10, note = ? where id = ?", [note, a])
            db.execute("update accounts set balance = balance + 10 where id = ?", [b])
        done.append(i)


def test_no_money_is_lost_in_a_power_cut():
    whole = SimDisk()
    move_money(whole, [])
    for cut in range(1, whole.steps + 1):
        disk = SimDisk(cut_after=cut)
        with pytest.raises(PowerCut):
            move_money(disk, [])
        db = Database(Path("bank.coal"), disk=disk.after_the_cut(random.Random(cut)))
        db.check()
        if db.catalog.tables:
            assert db.execute("select count(*), sum(balance) from accounts").rows == [(20, 2000)]
```
:::

## Self-check

> [!CHECK]
> - What's in the key of an index entry, and why is the row's own key a part of it?
> - Which conditions can an index on `(a, b)` answer?
> - When is a join with a dictionary better than one with lookups?
> - Why must `where` never move into a `left join`?

## Checkpoint

The database chooses its own way now. There are many ways, and each one has its own code, with its own corners. Are they all right? Next: [F3.7: Proof and speed](/tracks/python-full-scale/f3-7-proof).
