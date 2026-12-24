---
title: "F3.5: Answers"
group: "Level 3: Engine (coaldb)"
summary: Run SQL - turn expressions into Python functions, get NULL right, chain small steps into a query, and make each statement all or nothing.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

A database with a shell:

```text
$ coaldb shop.coal --load people.csv
5000 rows in people
$ coaldb shop.coal
coaldb> select city, count(*) n, avg(balance) from people group by city order by n desc limit 3;
city     n       avg(balance)
-----  ---  -----------------
Cairo  663  450.5817948717948
Paris  655  450.7086412213736
Delhi  642  441.0463862928351
(17.1 ms, 0 pages read)
coaldb> select nmae from people;
error: there's no column nmae
  select nmae from people;
         ^
```

`create table`, `insert`, `update`, `delete`, joins, groups and transactions all work. They work slowly in one place, and that's the subject of the next lesson.

## What you'll learn

- A list of tables that is a table itself
- **Compiling** expressions into functions
- What NULL really means, and where it bites
- Queries as a chain of generators
- Why `group by` changes what a column name means
- Statements that happen completely or not at all

## Step 1: the catalog

Which tables are there? That has to be stored somewhere. The answer of most databases is charming: in a table. The tree with root 1 holds a row for each table, with its name, its root page, and the text of its `create table`:

```python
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
```

At the start, coaldb reads this text and parses it again. So there's no second format for column types and rules. The parser is there anyway.

Because the catalog is in the same file, in the same kind of tree, it's part of every transaction. `create table`, then `rollback`, and the table is gone. In many large databases, that doesn't work.

## Step 2: expressions become functions

For `where price * 2 > 100`, we could walk through the tree for each row. With 100,000 rows, that's 100,000 walks through the same tree. It's better to walk **once** and build a function:

```python
def compile_expr(e: Expr) -> Function:
    match e:
        case Literal(value):
            return lambda row: value
        case Slot(index):
            return lambda row: row[index]
        case Unary("not", arg):
            f = compile_expr(arg)
            return lambda row: None if (known := truth(f(row))) is None else int(not known)
        case Unary("is null", arg):
            f = compile_expr(arg)
            return lambda row: int(f(row) is None)
        case Unary(_, arg):
            f = compile_expr(arg)
            return lambda row: arithmetic("-", 0, f(row))
        case Binary("and" | "or" as op, left, right):
            return logic(op == "or", compile_expr(left), compile_expr(right))
        case Binary(op, left, right):
            f, g = compile_expr(left), compile_expr(right)
            join = {"like": like, "||": concat}.get(op) or comparison(op) or (lambda a, b: arithmetic(op, a, b))
            return lambda row: join(f(row), g(row))
        case In(arg, items):
            return membership(compile_expr(arg), items)
        case Case(whens, otherwise):
            return choice([(compile_expr(a), compile_expr(b)) for a, b in whens], compile_expr(otherwise))
        case Call(name, args):
            function = FUNCTIONS[name][0]
            fs = [compile_expr(a) for a in args]
            return lambda row: function(*[f(row) for f in fs])
        case Column() | Param():
            raise AssertionError(f"{e} should have been resolved")
```

`compile_expr` turns each part into a function that takes a row and returns a value, and puts them together. All decisions, such as "is it a plus or a minus?" or "which column is it?", are made before the first row comes.

Before that, `resolve` replaces names by places in the row. A name that doesn't exist, or that two tables have, is found here, with its place in the text. That's better than after 50,000 rows.

## Step 3: NULL means "nobody knows"

In SQL, NULL isn't a value like the others. It says that nobody knows. How old is Ada? Nobody knows. Is Ada older than 30? **Nobody knows** either. Is Ada as old as Ben, whose age we don't know? Again, nobody knows. So `null = null` isn't true, and it isn't false. It's NULL.

That gives three answers for each question, and `and` and `or` have to deal with them:

```python
def logic(decides: bool, f: Function, g: Function) -> Function:
    """AND is decided by the first false, OR by the first true. Otherwise, one unknown makes the answer unknown."""

    def both(row: Row) -> Value:
        a = truth(f(row))
        if a is decides:
            return int(decides)
        b = truth(g(row))
        if b is decides:
            return int(decides)
        return None if a is None or b is None else int(not decides)

    return both
```

If one side of an `and` is false, the whole thing is false, whatever the other one is. Otherwise, one "nobody knows" is enough, and nobody knows.

`where` keeps a row only if the answer is **true**. This has a consequence that has cost many people an afternoon:

```text
coaldb> select name from people where city = 'Oslo';
Ada
Cleo
coaldb> select name from people where not city = 'Oslo';
Ben
```

There are four people. Dan's city is NULL, so Dan is in neither of the lists. If you want the unknown ones too, you have to say so: `where not city = 'Oslo' or city is null`.

## Step 4: a chain of steps

A query is a chain. Read the rows, keep some, group them, sort them, cut off the rest:

```text
coaldb> explain select city, count(*) n from people where balance > 500
   ...> group by city having count(*) > 10 order by n desc limit 3;
limit 3, offset 0
  sort by count(*) desc
    keep if (count(*) > 10)
      group by city
        keep if (balance > 500)
          scan people
```

Each step is a small class with one method that matters. `rows()` takes rows from the step before and hands them on:

```python
@dataclass
class Filter:
    source: Operator
    test: Function
    says: str

    def rows(self) -> Iterator[Row]:
        test = self.test
        return (row for row in self.source.rows() if truth(test(row)))
```

They're generators, so **one row at a time** goes through the whole chain. A `limit 3` at the top takes three rows and stops, and then nobody below does any more work. Only steps that need to see everything first hold rows in memory: sorting and grouping.

This design is called the **volcano model**, after a research database from around 1990. It's in the heart of PostgreSQL and many others, and Python's generators seem to be made for it.

```python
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
```

To sort by several keys, each one up or down, this sorts several times, from the least important key to the most important one. That works because Python promises to leave equal rows in their order.

## Step 5: after the group, there are no rows

`select name, count(*) from people group by city`: whose name? A group has many. Some databases pick one, and you'll never know which. coaldb refuses:

```text
error: name has many values in a group. Put it into group by, or into an aggregate
```

After the group step, a row holds only the values of the group and the results of the aggregates. So all later expressions have to be rewritten for this new kind of row:

```python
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

If a part of the expression is something that we group by, it becomes a place in the new row. If it's an aggregate, it's collected and becomes a place as well. If a bare column is left over, it's a mistake.

And a query without `group by` has exactly one group, even without any rows. So `count(*)` of an empty table is 0. But `sum` of nothing is NULL.

## Step 6: all or nothing

`insert into people values (...), (...), (...)`. The third row breaks a rule. What about the first two?

```python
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
```

Each statement that changes something runs inside a savepoint. If anything fails, everything since the savepoint is taken back, and the transaction around it goes on as if the statement had never been there. Without a transaction around it, each statement is one of its own.

`with db.transaction():` is for your Python code. If your code raises an exception, it's rolled back.

> [!PITFALL]
> `update` first collects all rows that it has to change, and then changes them. If it did both at once, `update people set id = id + 10` could move a row to the right in the tree, meet it again there, and move it once more, for ever. This was a famous mistake in an early database at IBM, on Halloween 1976. It's still called the Halloween problem.

## Break it: everything with everything

Let's load 20,000 orders next to the 5,000 people, and ask what the first two have bought:

```text
coaldb> select name, item from people p join orders o on o.person = p.id where p.id < 3;
name    item
------  -----
Ben C.  chair
(52359.0 ms, 260 pages read)
```

The answer is right, and it takes 52 seconds. The join makes every pair of a person and an order, 100 million of them, and throws nearly all of them away. The condition `p.id < 3` comes last, when all the work is done.

And there's a second problem, smaller but of the same kind:

```text
coaldb> select name, city from people where id = 4711;
Ida M.  Quito
(13.8 ms, 57 pages read)
```

It has read the whole table to find a row by its key. We've built a tree that finds it in three pages, and nobody uses it.

SQL says **what** you want, and not how to get it. So the database is free to choose a better way. It only has to know one.

## Practice

**1.** What's the result of `1 in (2, null)`, and why? And what does that mean for `where x not in (select ...)` if the list contains a NULL?

:::answer
NULL. The list has an unknown value in it, and it might be 1. So nobody knows. `not in` with a NULL in the list is never true, for any row: it's either false or unknown. The query returns nothing at all, without an error. This is one of the most common mistakes in SQL.
:::

**2.** `order by balance limit 3` sorts 100,000 rows to throw nearly all of them away. Write a step `Top` that keeps only the best `n` in memory.

:::solution
`heapq` is in the standard library:

```python
@dataclass
class Top:
    """Sort and limit in one step. Only the best rows are kept in memory."""

    source: Operator
    key: Function
    n: int

    def rows(self) -> Iterator[Row]:
        return iter(heapq.nsmallest(self.n, self.source.rows(), key=lambda row: order(self.key(row))))
```

With 200,000 numbers, it takes 60 ms, and sorting takes 260 ms. More important is the memory: 3 rows, and not 200,000. For several keys in different directions, you'd need a key class with its own `__lt__`.
:::

**3.** Why does `Sum` start with NULL and not with 0?

:::answer
The sum of no values at all is NULL in SQL, and the sum of 5 and -5 is 0. If it started with 0, you couldn't tell the two apart. Many people would like a 0 here. They write `coalesce(sum(price), 0)`.
:::

## The files

:::solution src/coaldb/values.py
```python
"""What SQL means by <, and, + and LIKE."""

import math
import operator
import re
from collections.abc import Callable
from functools import lru_cache
from typing import Any

from coaldb.errors import DatabaseError
from coaldb.records import LARGEST, SMALLEST, Value


def order(value: Value) -> tuple[int, int | float | str | bytes]:
    """For sorting: NULL first, then numbers, text and blobs. This is the order of encode_key, too."""
    if value is None:
        return 0, 0
    if isinstance(value, str):
        return 2, value
    if isinstance(value, bytes):
        return 3, value
    return 1, value


def kind(value: Value) -> str:
    return {type(None): "null", int: "integer", float: "real", str: "text", bytes: "blob"}[type(value)]


def truth(value: Value) -> bool | None:
    """None means that nobody knows."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return value != 0
    raise DatabaseError(f"a condition has to be a number, not {kind(value)}")


type Operator = Callable[[Value, Value], Value]

_tests: dict[str, Callable[[Any, Any], bool]] = {
    "=": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
}  # fmt: skip


def comparison(op: str) -> Operator | None:
    test = _tests.get(op)
    if test is None:
        return None

    def compare(a: Value, b: Value) -> Value:
        return None if a is None or b is None else int(test(order(a), order(b)))

    return compare


def arithmetic(op: str, a: Value, b: Value) -> Value:
    if a is None or b is None:
        return None
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        raise DatabaseError(f"can't calculate {kind(a)} {op} {kind(b)}")
    if op in "/%" and b == 0:
        return None
    whole = isinstance(a, int) and isinstance(b, int)
    result: int | float
    match op:
        case "+":
            result = a + b
        case "-":
            result = a - b
        case "*":
            result = a * b
        case "/" if isinstance(a, int) and isinstance(b, int):
            result = abs(a) // abs(b)  # towards zero: -7 / 2 is -3
            if (a < 0) != (b < 0):
                result = -result
        case "/":
            result = a / b
        case _:
            if not whole:
                raise DatabaseError("% needs two integers")
            result = int(math.copysign(1, a)) * (abs(a) % abs(b))
    return checked(result)


def checked(result: int | float) -> Value:
    if isinstance(result, int) and not SMALLEST <= result <= LARGEST:
        raise DatabaseError("the result doesn't fit into 64 bits")
    return None if result != result else result  # inf - inf isn't a number


def concat(a: Value, b: Value) -> Value:
    if a is None or b is None:
        return None
    if isinstance(a, bytes) or isinstance(b, bytes):
        raise DatabaseError("|| can't join blobs")
    return f"{a}{b}"


@lru_cache(maxsize=200)
def like_pattern(pattern: str) -> re.Pattern[str]:
    """% is anything, _ is one character. Each piece takes the first place where it fits and never moves again,
    so there's no text for which the search explodes."""
    first, *middle = ["".join("." if c == "_" else re.escape(c) for c in piece) for piece in pattern.split("%")]
    if middle:
        *middle, last = middle
        first += "".join(f"(?>.*?{piece})" for piece in middle) + f".*{last}"
    return re.compile(first, re.IGNORECASE | re.ASCII | re.DOTALL)


def like(a: Value, b: Value) -> Value:
    if a is None or b is None:
        return None
    if not isinstance(a, str) or not isinstance(b, str):
        raise DatabaseError(f"like needs two texts, not {kind(a)} and {kind(b)}")
    return 1 if like_pattern(b).fullmatch(a) else 0
```
:::

:::solution src/coaldb/compiler.py
```python
"""Expressions as Python functions. The tree is looked at once for each query, and not once for each row."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from coaldb.errors import DatabaseError, SqlError
from coaldb.records import Row, Value
from coaldb.tree import Binary, Call, Case, Column, Expr, In, Literal, Param, Slot, Unary, rebuild
from coaldb.values import arithmetic, comparison, concat, kind, like, truth

type Function = Callable[[Row], Value]


@dataclass(frozen=True)
class Scope:
    """Which column is where in a row: a table and a column for each place."""

    sql: str
    places: tuple[tuple[str, str], ...] = ()

    def find(self, column: Column) -> int:
        found = [i for i, (t, c) in enumerate(self.places) if c == column.name and column.table in (None, t)]
        name = f"{column.table}.{column.name}" if column.table else column.name
        if not found:
            raise SqlError(f"there's no column {name}", self.sql, column.at)
        if len(found) > 1:
            tables = " or ".join(self.places[i][0] for i in found)
            raise SqlError(f"which {name}? It could be the one of {tables}", self.sql, column.at)
        return found[0]


def resolve(e: Expr, scope: Scope, params: Sequence[Value]) -> Expr:
    """Replace names by places, and question marks by their values."""
    match e:
        case Column():
            return Slot(scope.find(e), f"{e.table}.{e.name}" if e.table else e.name)
        case Param(index):
            return Literal(params[index])
        case Call(name, args, _, at):
            check_call(name, len(args), scope.sql, at)
    return rebuild(e, lambda part: resolve(part, scope, params))


def compile_expr(e: Expr) -> Function:
    match e:
        case Literal(value):
            return lambda row: value
        case Slot(index):
            return lambda row: row[index]
        case Unary("not", arg):
            f = compile_expr(arg)
            return lambda row: None if (known := truth(f(row))) is None else int(not known)
        case Unary("is null", arg):
            f = compile_expr(arg)
            return lambda row: int(f(row) is None)
        case Unary(_, arg):
            f = compile_expr(arg)
            return lambda row: arithmetic("-", 0, f(row))
        case Binary("and" | "or" as op, left, right):
            return logic(op == "or", compile_expr(left), compile_expr(right))
        case Binary(op, left, right):
            f, g = compile_expr(left), compile_expr(right)
            join = {"like": like, "||": concat}.get(op) or comparison(op) or (lambda a, b: arithmetic(op, a, b))
            return lambda row: join(f(row), g(row))
        case In(arg, items):
            return membership(compile_expr(arg), items)
        case Case(whens, otherwise):
            return choice([(compile_expr(a), compile_expr(b)) for a, b in whens], compile_expr(otherwise))
        case Call(name, args):
            function = FUNCTIONS[name][0]
            fs = [compile_expr(a) for a in args]
            return lambda row: function(*[f(row) for f in fs])
        case Column() | Param():
            raise AssertionError(f"{e} should have been resolved")


def logic(decides: bool, f: Function, g: Function) -> Function:
    """AND is decided by the first false, OR by the first true. Otherwise, one unknown makes the answer unknown."""

    def both(row: Row) -> Value:
        a = truth(f(row))
        if a is decides:
            return int(decides)
        b = truth(g(row))
        if b is decides:
            return int(decides)
        return None if a is None or b is None else int(not decides)

    return both


def membership(f: Function, items: Sequence[Expr]) -> Function:
    known = {item.value for item in items if isinstance(item, Literal)}
    others = [compile_expr(item) for item in items if not isinstance(item, Literal)]

    def test(row: Row) -> Value:
        value = f(row)
        if value is None:
            return None
        if value in known:
            return 1
        rest = [g(row) for g in others]
        if value in rest:
            return 1
        return None if None in known or None in rest else 0

    return test


def choice(branches: list[tuple[Function, Function]], default: Function) -> Function:
    def choose(row: Row) -> Value:
        for condition, result in branches:
            if truth(condition(row)):
                return result(row)
        return default(row)

    return choose


# Functions


def length(value: Value) -> Value:
    if value is None:
        return None
    return len(value) if isinstance(value, (str, bytes)) else len(str(value))


def on_text(change: Callable[[str], str]) -> Callable[..., Value]:
    def apply(value: Value) -> Value:
        if value is None:
            return None
        if not isinstance(value, str):
            raise DatabaseError(f"expected a text, not {kind(value)}")
        return change(value)

    return apply


def absolute(value: Value) -> Value:
    return arithmetic("-", 0, value) if value is not None and arithmetic("+", value, 0) < 0 else value  # type: ignore[operator]


def coalesce(*values: Value) -> Value:
    return next((v for v in values if v is not None), None)


# The function, and how many arguments it takes at least and at most
FUNCTIONS: dict[str, tuple[Callable[..., Value], int, int]] = {
    "length": (length, 1, 1),
    "lower": (on_text(str.lower), 1, 1),
    "upper": (on_text(str.upper), 1, 1),
    "abs": (absolute, 1, 1),
    "coalesce": (coalesce, 2, 100),
}
AGGREGATES = {"count", "sum", "avg", "min", "max"}


def check_call(name: str, args: int, sql: str, at: int) -> None:
    if name in AGGREGATES:
        least, most = int(name != "count"), 1
    elif name in FUNCTIONS:
        _, least, most = FUNCTIONS[name]
    else:
        raise SqlError(f"there's no function {name}", sql, at)
    if not least <= args <= most:
        raise SqlError(f"{name} can't take {args} arguments", sql, at)
```
:::

:::solution src/coaldb/catalog.py
```python
"""Which tables there are. The list is a table like any other, in the tree with root 1."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from coaldb.btree import BTree
from coaldb.errors import ConstraintError, DatabaseError
from coaldb.pager import Pager
from coaldb.parser import parse
from coaldb.records import Row, Value, decode_row, decode_whole_number, encode_key, encode_row
from coaldb.tree import ColumnDef, CreateTable
from coaldb.values import kind

ROOT = 1


@dataclass
class Table:
    name: str
    columns: tuple[ColumnDef, ...]
    tree: BTree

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
        self.tree.put(key, encode_row(row))

    def update(self, key: bytes, values: Sequence[Value]) -> None:
        row = self.fitting(values)
        new_key = key
        if self.primary is not None:
            if row[self.primary] is None:
                raise ConstraintError(f"{self.name}.{self.columns[self.primary].name} can't be null")
            new_key = encode_key([row[self.primary]])
            if new_key != key and self.tree.get(new_key) is not None:
                raise ConstraintError(f"{self.name} has a row {decode_whole_number(new_key)} already")
        self.tree.delete(key)
        self.tree.put(new_key, encode_row(row))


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
        if any(c.unique for c in made.columns):
            raise DatabaseError("unique needs an index, and there are none yet")
        names = [c.name for c in made.columns]
        if len(set(names)) != len(names):
            raise DatabaseError("two columns have the same name")
        primary = [c for c in made.columns if c.primary]
        if len(primary) > 1 or any(c.type != "integer" for c in primary):
            raise DatabaseError("a primary key is one integer column. For others, use not null and unique")
        root = self._remember(made.name, sql)
        self.tables[made.name] = Table(made.name, made.columns, BTree(self.pager, root))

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
        self._forget(table.tree)
        del self.tables[name]
```
:::

:::solution src/coaldb/operators.py
```python
"""The steps of a query. Each one takes rows from the step before, does one thing, and hands them on one by one."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from itertools import islice
from typing import Protocol

from coaldb.catalog import Table
from coaldb.compiler import Function
from coaldb.errors import DatabaseError
from coaldb.records import Row, Value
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
class Scan:
    table: Table

    def rows(self) -> Iterator[Row]:
        return (row for _, row in self.table.scan())

    def explain(self) -> str:
        return f"scan {self.table.name}"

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
class Join:
    """Each row on the left with each row on the right, and the test says which pairs belong together."""

    left: Operator
    right: Operator
    test: Function
    keep_left: bool
    width: int  # columns on the right

    def rows(self) -> Iterator[Row]:
        rights = list(self.right.rows())
        empty: Row = (None,) * self.width
        for left in self.left.rows():
            found = False
            for right in rights:
                row = left + right
                if truth(self.test(row)):
                    found = True
                    yield row
            if self.keep_left and not found:
                yield left + empty

    def explain(self) -> str:
        return f"{'left ' * self.keep_left}join everything with everything"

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

from coaldb.catalog import Catalog, Table
from coaldb.compiler import AGGREGATES, Scope, compile_expr, resolve
from coaldb.errors import DatabaseError
from coaldb.operators import (
    Collect,
    Distinct,
    Filter,
    Group,
    Join,
    Limit,
    OneRow,
    Operator,
    Project,
    Scan,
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

# Small tools for expressions


def conditions(e: Expr | None) -> list[Expr]:
    """a and (b and c) as three conditions."""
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


def has_aggregate(e: Expr) -> bool:
    return (isinstance(e, Call) and e.name in AGGREGATES) or any(map(has_aggregate, parts(e)))


def filtered(step: Operator, tests: Sequence[Expr]) -> Operator:
    if not tests:
        return step
    test = together(tests)
    return Filter(step, compile_expr(test), show(test))


# The whole query


@dataclass
class Opened:
    table: Table
    on: Expr
    left: bool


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
        step = self.read(sources, where) if sources else filtered(OneRow(), where)
        if grouped:
            grouping = Grouping(group)
            exprs = [grouping.after(e) for e in exprs]
            order = [(grouping.after(e), descending) for e, descending in order]
            having = [grouping.after(e) for e in having]
            step = Group(step, [compile_expr(e) for e in group], grouping.collect, ", ".join(map(show, group)))
            step = filtered(step, having)
        if order:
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
        self.places += [(source.name, c.name) for c in table.columns]
        tests = self.condition(source.on) or [Literal(1)]
        return Opened(table, together(tests), source.left)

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

    def read(self, sources: list[Opened], where: list[Expr]) -> Operator:
        """Join the tables in the order in which they're written, then look at each row."""
        first, *others = sources
        step: Operator = Scan(first.table)
        for source in others:
            step = Join(step, Scan(source.table), compile_expr(source.on), source.left, len(source.table.columns))
        return filtered(step, where)

    def find(self, table: Table, where: Expr | None) -> Iterator[tuple[bytes, Row]]:
        """The rows to change or delete, together with their keys."""
        self.places = [(table.name, c.name) for c in table.columns]
        tests = self.condition(where)
        test = compile_expr(together(tests)) if tests else None
        return (cell for cell in table.scan() if test is None or truth(test(cell[1])))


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

from coaldb.catalog import Catalog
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
                raise DatabaseError("there are no indexes yet")
            case Drop(_, name):
                self.catalog.drop_table(name)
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
                    table.update(key, values)
                return len(cells)
            case Delete(name, where):
                table = self.catalog.table(name)
                cells = list(planner.find(table, where))
                for key, _ in cells:
                    table.tree.delete(key)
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
        """Read everything. Says what was checked, or raises an error."""
        used = [0, *self.catalog.tree.pages()]
        says = []
        for table in self.catalog.tables.values():
            used += table.tree.pages()
            says.append(f"{table.name}: {sum(1 for _ in table.scan())} rows")
        pages, free = self.pager.meta
        while free and len(used) <= pages:
            used.append(free)
            free = self.pager.get(free).link
        if sorted(used) != list(range(pages)):
            raise CorruptError("some pages are lost, or used twice")
        return [*says, f"{pages} pages, no damage"]
```
:::

:::solution src/coaldb/cli.py
```python
"""coaldb shop.coal"""

import argparse
import csv
import sys
import time
from pathlib import Path

from coaldb.database import Database, Result
from coaldb.errors import DatabaseError
from coaldb.records import Value

HELP = "End a statement with a semicolon. .tables shows what there is, .timer shows how long things take, .quit ends."


def typed(text: str) -> Value:
    """What a field of a CSV file probably means."""
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text or None


def quoted(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def load(source: Path, db: Database) -> str:
    """A new table with the name of the CSV file. The types are the ones that fit every row."""
    with source.open(newline="") as file:
        names, *lines = [fields for fields in csv.reader(file) if fields] or [[]]
    if not names or any(len(fields) != len(names) for fields in lines):
        raise DatabaseError(f"{source} needs names in its first line, and as many fields in all the others")
    rows = [[typed(field) for field in fields] for fields in lines]
    kinds = []
    for i, name in enumerate(names):
        seen = {type(row[i]) for row in rows} - {type(None)}
        kind = "integer" if seen == {int} else "real" if seen and seen <= {int, float} else "text"
        if kind == "text":
            for row, fields in zip(rows, lines, strict=True):
                row[i] = fields[i] or None
        kinds.append(f"{quoted(name)} {kind}{' primary key' * (name == 'id' and kind == 'integer')}")
    table = quoted(source.stem)
    insert = f"insert into {table} values ({', '.join('?' * len(names))})"
    with db.transaction():
        db.execute(f"create table {table} ({', '.join(kinds)})")
        for row in rows:
            db.execute(insert, row)
    return f"{len(rows)} rows in {source.stem}"


def cell(value: Value) -> str:
    match value:
        case None:
            return "null"
        case bytes():
            return f"x'{value.hex()}'"
        case _:
            return str(value)


def as_table(result: Result, most: int = 100) -> str:
    """The rows as text, with numbers on the right."""
    if not result.columns:
        return f"{result.changed} rows changed" if result.changed else "ok"
    if result.columns == ["plan"]:
        return "\n".join(str(line) for (line,) in result.rows)
    lines = [result.columns, *([cell(v) for v in row] for row in result.rows[:most])]
    numbers = [any(isinstance(row[i], (int, float)) for row in result.rows[:most]) for i in range(len(result.columns))]
    widths = [max(len(line[i]) for line in lines) for i in range(len(result.columns))]
    lines.insert(1, ["-" * w for w in widths])
    text = "\n".join(
        "  ".join(v.rjust(w) if n else v.ljust(w) for v, w, n in zip(line, widths, numbers, strict=True)).rstrip()
        for line in lines
    )
    return text + (f"\n... and {len(result.rows) - most} more" if len(result.rows) > most else "")


def shell(db: Database) -> None:
    print(HELP)
    sql, timer = "", False
    while True:
        try:
            line = input("   ...> " if sql else "coaldb> ")
        except KeyboardInterrupt:
            print()
            sql = ""
            continue
        except EOFError:
            print()
            return
        if not sql and line.startswith("."):
            match line.split():
                case [".tables"]:
                    for name, t in db.catalog.tables.items():
                        print(f"{name} ({', '.join(f'{c.name} {c.type}' for c in t.columns)})")
                case [".timer"]:
                    timer = not timer
                case [".quit"]:
                    return
                case _:
                    print(HELP)
            continue
        sql += line + "\n"
        if not sql.strip():
            sql = ""
        elif sql.rstrip().endswith(";"):
            start, reads = time.perf_counter(), db.pager.reads
            try:
                print(as_table(db.execute(sql.strip())))
            except DatabaseError as e:
                print(f"error: {e}")
            if timer:
                print(f"({(time.perf_counter() - start) * 1000:.1f} ms, {db.pager.reads - reads} pages read)")
            sql = ""


def main() -> None:
    parser = argparse.ArgumentParser(prog="coaldb")
    parser.add_argument("file", type=Path)
    parser.add_argument("sql", nargs="?", help="run this and stop")
    parser.add_argument("--load", type=Path, metavar="CSV", help="make a table from a CSV file")
    parser.add_argument("--check", action="store_true", help="look for damage")
    args = parser.parse_args()
    try:
        with Database(args.file) as db:
            if args.load:
                print(load(args.load, db))
            elif args.check:
                print("\n".join(db.check()))
            elif args.sql:
                print(as_table(db.execute(args.sql)))
            else:
                import readline  # noqa: F401  (gives input a history and the arrow keys)

                shell(db)
    except (DatabaseError, OSError) as e:
        sys.exit(f"coaldb: {e}")
```
:::

:::solution src/coaldb/tree.py, with Slot, parts and rebuild
```python
"""What a statement says, as a tree of small objects."""

from collections.abc import Callable
from dataclasses import dataclass, field

from coaldb.records import Value

# Expressions


@dataclass(frozen=True)
class Literal:
    value: Value


@dataclass(frozen=True)
class Param:
    """A question mark. Its value comes with the statement, and never becomes part of the text."""

    index: int


@dataclass(frozen=True)
class Column:
    table: str | None
    name: str
    at: int = field(default=0, compare=False, repr=False)


@dataclass(frozen=True)
class Unary:
    op: str  # -  not  is null
    arg: "Expr"


@dataclass(frozen=True)
class Binary:
    op: str  # or  and  =  !=  <  <=  >  >=  is  like  +  -  *  /  %  ||
    left: "Expr"
    right: "Expr"


@dataclass(frozen=True)
class In:
    arg: "Expr"
    items: tuple["Expr", ...]


@dataclass(frozen=True)
class Case:
    whens: tuple[tuple["Expr", "Expr"], ...]
    otherwise: "Expr"


@dataclass(frozen=True)
class Call:
    name: str
    args: tuple["Expr", ...]  # none at all for count(*)
    distinct: bool = False
    at: int = field(default=0, compare=False, repr=False)


@dataclass(frozen=True)
class Slot:
    """A place in the row that a step before has put together. The parser never makes one."""

    index: int
    name: str = field(default="", compare=False)


type Expr = Literal | Param | Column | Unary | Binary | In | Case | Call | Slot


# Statements


@dataclass(frozen=True)
class ColumnDef:
    name: str
    type: str  # integer  real  text  blob
    primary: bool = False
    not_null: bool = False
    unique: bool = False


@dataclass(frozen=True)
class CreateTable:
    name: str
    columns: tuple[ColumnDef, ...]


@dataclass(frozen=True)
class CreateIndex:
    name: str
    table: str
    columns: tuple[str, ...]
    unique: bool


@dataclass(frozen=True)
class Drop:
    kind: str  # table  index
    name: str


@dataclass(frozen=True)
class Insert:
    table: str
    columns: tuple[str, ...]  # none if the statement doesn't name them
    rows: tuple[tuple[Expr, ...], ...]


@dataclass(frozen=True)
class Update:
    table: str
    changes: tuple[tuple[str, Expr], ...]
    where: Expr | None


@dataclass(frozen=True)
class Delete:
    table: str
    where: Expr | None


@dataclass(frozen=True)
class Item:
    expr: Expr
    name: str


@dataclass(frozen=True)
class Star:
    table: str | None


@dataclass(frozen=True)
class Source:
    """A table in FROM. All but the first have a condition that joins them to the ones before."""

    table: str
    name: str
    on: Expr | None = None
    left: bool = False


@dataclass(frozen=True)
class Order:
    expr: Expr
    descending: bool


@dataclass(frozen=True)
class Select:
    items: tuple[Item | Star, ...]
    sources: tuple[Source, ...] = ()
    where: Expr | None = None
    group: tuple[Expr, ...] = ()
    having: Expr | None = None
    order: tuple[Order, ...] = ()
    limit: Expr | None = None
    offset: Expr | None = None
    distinct: bool = False


@dataclass(frozen=True)
class Explain:
    select: Select


@dataclass(frozen=True)
class Transaction:
    word: str  # begin  commit  rollback


type Statement = (
    CreateTable | CreateIndex | Drop | Insert | Update | Delete | Select | Explain | Transaction
)


def show(e: Expr) -> str:
    """An expression as text, with all the parentheses that nobody writes."""
    match e:
        case Literal(None):
            return "null"
        case Literal(str() as text):
            return "'" + text.replace("'", "''") + "'"
        case Literal(bytes() as blob):
            return f"x'{blob.hex()}'"
        case Literal(value):
            return str(value)
        case Param(index):
            return f"?{index + 1}"
        case Column(table, name):
            return f"{table}.{name}" if table else name
        case Slot(_, name):
            return name
        case Unary("is null", arg):
            return f"({show(arg)} is null)"
        case Unary(op, arg):
            return f"({op} {show(arg)})"
        case Binary(op, left, right):
            return f"({show(left)} {op} {show(right)})"
        case In(arg, items):
            return f"({show(arg)} in ({', '.join(map(show, items))}))"
        case Case(whens, otherwise):
            return f"case{''.join(f' when {show(a)} then {show(b)}' for a, b in whens)} else {show(otherwise)} end"
        case Call(name, args, distinct):
            return f"{name}({'distinct ' * distinct}{', '.join(map(show, args)) or '*' * (name == 'count')})"


def parts(e: Expr) -> tuple[Expr, ...]:
    """The expressions directly inside of this one."""
    match e:
        case Unary(_, arg):
            return (arg,)
        case Binary(_, left, right):
            return left, right
        case In(arg, items):
            return arg, *items
        case Case(whens, otherwise):
            return *(part for when in whens for part in when), otherwise
        case Call(_, args):
            return args
        case _:
            return ()


def rebuild(e: Expr, change: Callable[[Expr], Expr]) -> Expr:
    """The same expression, with something done to each of its parts."""
    match e:
        case Unary(op, arg):
            return Unary(op, change(arg))
        case Binary(op, left, right):
            return Binary(op, change(left), change(right))
        case In(arg, items):
            return In(change(arg), tuple(map(change, items)))
        case Case(whens, otherwise):
            return Case(tuple((change(a), change(b)) for a, b in whens), change(otherwise))
        case Call(name, args, distinct, at):
            return Call(name, tuple(map(change, args)), distinct, at)
        case _:
            return e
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
        db.execute("create table t (id integer primary key, a text not null)")
        db.execute("insert into t (a) values ('x')")
        db.execute("begin")
        db.execute("insert into t (a) values ('never committed')")
    with Database(tmp_path / "x.coal") as db:
        assert db.execute("select * from t").rows == [(1, "x")]


def test_drop_gives_the_pages_back(db):
    db.execute("create table big (id integer primary key, t text)")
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


def move_money(disk: SimDisk, done: list[int]) -> None:
    db = Database(Path("bank.coal"), disk=disk)
    if not db.catalog.tables:
        with db.transaction():
            db.execute("create table accounts (id integer primary key, balance integer, note text)")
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

:::solution To make the two CSV files
```python
import random

names = "Ada Ben Cleo Dan Eva Finn Gia Hugo Ida Jon Kim Leo Mia Noa Oli Pia Rae Sam Tom Uma".split()
cities = "Oslo Lima Rome Cairo Quito Delhi Paris Accra".split()
items = "lamp desk chair mug pen book bag clock".split()
PEOPLE, ORDERS = 5_000, 20_000  # for the measurements in F3.7: 100_000 and 200_000

random.seed(7)
with open("people.csv", "w") as f:
    f.write("id,name,city,balance\n")
    for i in range(1, PEOPLE + 1):
        name = f"{random.choice(names)} {random.choice(names)[0]}."
        f.write(f"{i},{name},{random.choice(cities)},{random.randint(0, 90000) / 100}\n")

random.seed(3)
with open("orders.csv", "w") as f:
    f.write("id,person,item,price,day\n")
    for i in range(1, ORDERS + 1):
        person, item, price = random.randint(1, 100_000), random.choice(items), random.randint(100, 20000) / 100
        f.write(f"{i},{person},{item},{price},2026-{random.randint(1, 12):02}-{random.randint(1, 28):02}\n")
```

Most of the orders belong to people who aren't in the small file. The database doesn't mind.
:::

Four files from earlier lessons get a little longer. Add this to `errors.py`:

```python
class ConstraintError(DatabaseError):
    """The data doesn't follow the rules of its table."""
```

This to `records.py`:

```python
KEY_OF_A_NUMBER = 11  # bytes


def decode_whole_number(key: bytes) -> int:
    """Back from the key of an int. Row numbers are the only keys that we ever read."""
    bits, rest = struct.unpack_from(">QH", key, 1)
    bits ^= 1 << 63 if bits >> 63 else 0xFFFF_FFFF_FFFF_FFFF
    (near,) = struct.unpack(">d", struct.pack(">Q", bits))
    return int(near) + int(rest) - 0x8000
```

These two methods to the class in `btree.py`:

```python
def last_key(self) -> bytes | None:
    page = self.pager.get(self.root)
    while page.kind == BRANCH:
        page = self.pager.get(page.link)
    return page.key(page.count - 1) if page.count else None
```

```python
def destroy(self) -> None:
    """Give back every page."""
    for no in self.pages():
        self.pager.free(no)
```

And in `parser.py`, move the body of `parse` into a method, because `database.py` also wants to know how many question marks there were:

```python
def parse(sql: str) -> Statement:
    """Exactly one statement."""
    return Parser(sql).whole()
```

```python
def whole(self) -> Statement:
    statement = self.statement()
    self.accept(";")
    if self.token.kind is not Kind.END:
        self.fail("the statement should end here")
    return statement
```

## Self-check

> [!CHECK]
> - Why does coaldb turn expressions into functions?
> - Who is missing in `where city = 'Oslo'` and in `where not city = 'Oslo'`?
> - Which steps can hand on rows one by one, and which can't?
> - What happens to the first two rows if the third one breaks a rule?

## Checkpoint

You have a real SQL database, and a join that takes 52 seconds. Next: [F3.6: The planner](/tracks/python-full-scale/f3-6-indexes) brings it down to 0.1.
