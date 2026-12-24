---
title: "F3.2: The tree"
group: "Level 3: Engine (coaldb)"
summary: Build a B+tree on disk - find any of 100,000 rows with three page reads, split full pages, free empty ones, and let a dictionary check every step.
decks: [python]
labs: [python-data-drills]
tags: [python]
---
## What you'll build

The same file as in F3.1, with the same question:

```text
$ coaldb get people.coal 71234
(71234, 'Dan P.', 'Cairo', 261.31)
3 pages read, 0.2 ms
$ coaldb get people.coal 99999 100003
(99999, 'Jon F.', 'Lima', 707.48)
(100000, 'Ida L.', 'Oslo', 760.85)
3 pages read, 0.1 ms
```

3 pages instead of 783, and a thousandth of the time. The structure behind it is the **B+tree**. It was invented around 1970, and it still sits in the middle of PostgreSQL, MySQL, SQLite and most file systems.

## What you'll learn

- Why a tree on a disk should be wide and flat
- Searching, inserting and splitting, step by step
- Removing without a mess
- Values that are longer than a page
- Writing a checker for the rules of a data structure

## Step 1: wide and flat

You may know the binary tree: each node has two children. For 100,000 rows, it's 17 levels deep. In memory, that's fine. On a disk, each level is a page to read.

A page has room for much more than two children. If a node holds 300 keys, it can choose between 301 ways. Then two levels reach 90,000 pages, and three reach 27 million. So we fill whole pages with keys:

```text
                 [ 13,000 | 26,000 | ... ]                    one root
          /              |               \
   [ 90 | 180 | ... ]  [ ... ]        [ ... ]                 a few branches
    /     |     \
 rows   rows   rows    ...                                    many leaves
```

- **Leaves** hold the rows, sorted by key.
- **Branches** hold only keys and page numbers. They say where to go on.

```text
"""A B+tree: a sorted dictionary of bytes that lives in pages.

A leaf holds keys and values. A branch holds keys and page numbers: the page in cell i has all keys that are
smaller than key i, and the page in the link has the rest. The root keeps its number for ever.
"""
```

## Step 2: find

```python
def _down(self, key: bytes) -> tuple[list[tuple[int, int]], int]:
    """The way to the leaf for a key: the branches with the place we took in each, and the leaf."""
    way: list[tuple[int, int]] = []
    no = self.root
    while (page := self.pager.get(no)).kind == BRANCH:
        i, found = page.find(key)
        i += found  # the page in cell i has only smaller keys, so an equal one is in the next
        way.append((no, i))
        no = child_of(page, i)
    if page.kind != LEAF:
        raise CorruptError(f"page {no} should be a leaf")
    return way, no
```

At each branch, one search in a page tells us which child to take. `_down` also remembers **the way**: which branches we came through, and which turn we took in each. We'll need it when something changes at the bottom, because the news has to travel up.

`scan` goes to the start of a range and walks to the right from there. This is the second great thing about a sorted tree. A dictionary finds a key faster, but it can't tell you what lies **between** two keys.

```python
def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[Cell]:
    """All cells from start up to end, without end. Don't change the tree while you walk."""
    way, no = self._down(start)
    page = self.pager.get(no)
    i, _ = page.find(start)
    while True:
        for at in range(i, page.count):
            key, value = page.cell(at)
            if end is not None and key >= end:
                return
            yield key, self._read(value)
        # Up to the first branch that has a page further right, then down on its left edge
        while way and way[-1][1] == self.pager.get(way[-1][0]).count:
            way.pop()
        if not way:
            return
        no, i = way.pop()
        way.append((no, i + 1))
        page = self.pager.get(child_of(self.pager.get(no), i + 1))
        while page.kind == BRANCH:
            way.append((child_of(self.pager.get(way[-1][0]), way[-1][1]), 0))
            page = self.pager.get(child_of(page, 0))
        i = 0
```

It's a generator. If somebody takes three rows and stops, only the pages for three rows are read.

## Step 3: put, and split

```python
def put(self, key: bytes, value: bytes) -> None:
    """Add a key, or give it a new value."""
    if len(key) > MAX_KEY:
        raise DatabaseError(f"a key of {len(key)} bytes is too long, the limit is {MAX_KEY}")
    way, no = self._down(key)
    page = self.pager.edit(no)
    i, found = page.find(key)
    if found:
        self._drop(page.cell(i)[1])
        page.remove(i)
    stored = self._store(key, value)
    if page.insert(i, key, stored):
        return
    cells = page.cells()
    cells.insert(i, (key, stored))
    at_the_end = i == len(cells) - 1 and all(at == self.pager.get(b).count for b, at in way)
    cut = i if at_the_end else middle(cells)
    right = self.pager.allocate(LEAF)
    page.fill(cells[:cut])
    self.pager.edit(right).fill(cells[cut:])
    self._add_page(way, no, shortest_between(cells[cut - 1][0], cells[cut][0]), right)
```

As long as there's room in the leaf, nothing else happens. When it's full, it becomes two leaves, and each gets a part of the cells. Now the branch above has to know that there's a new page, and which keys went there:

```python
def _add_page(self, way: list[tuple[int, int]], left: int, key: bytes, right: int) -> None:
    """Page `left` was split. Tell the branch above, which may have to split as well."""
    while way:
        no, i = way.pop()
        page = self.pager.edit(no)
        set_child(page, i, right)
        if page.insert(i, key, _child.pack(left)):
            return
        cells = page.cells()
        cells.insert(i, (key, _child.pack(left)))
        cut = middle(cells)
        new = self.pager.allocate(BRANCH)
        other = self.pager.edit(new)
        other.fill(cells[cut + 1 :])
        other.link = page.link
        key, last = cells[cut]  # this key moves up
        page.fill(cells[:cut])
        page.link = _child.unpack(last)[0]
        left, right = no, new
    # The root was split. Its number has to stay, so its content moves out.
    old = self.pager.edit(self.root)
    moved = self.pager.allocate(old.kind)
    self.pager.edit(moved).data[:] = old.data
    root = Page.new(BRANCH, link=right)
    root.insert(0, key, _child.pack(moved))
    old.data[:] = root.data
```

If the branch is full as well, it splits, and its middle key moves up one more level. When the root splits, the tree gets a new root above it, and is one level deeper. So a B-tree **grows at the top**. That's why all leaves are always at the same depth, without any balancing.

The root keeps its page number: its content moves out, and it becomes the new branch on top. Everybody who knows the tree knows it by this number, so nobody has to be told.

Two details that pay off:

- `shortest_between`: the key in a branch only has to separate left from right. If the left page ends with `Hansen` and the right one starts with `Harper`, then `Har` is enough. Short keys mean more children in each branch, and a flatter tree.
- `at_the_end`, which is the next section.

## Break it: half and half

Every textbook says: split in the middle. Here's how full the pages are, after 100,000 rows in order and in random order:

```text
always split in the middle
in order                      2234 pages, 3 levels
shuffled                      1611 pages, 3 levels
```

The rows in order need **more** pages than the shuffled ones. Look at what happens: the last leaf is full and gets split in the middle. The next rows are all larger, so they go to the right half. The left half never gets another row. It stays half empty for ever, and so does each one after it.

And rows in order aren't a special case. Every table with a running number looks like this. So `put` asks whether the new key is the very last one in the tree. If it is, the full page stays full, and the new row starts a new page:

```text
as in put above
in order                      1119 pages, 3 levels
shuffled                      1611 pages, 3 levels
```

Half the file, from one line. You'll find the same trick in the source code of SQLite and PostgreSQL.

## Step 4: delete

```python
def delete(self, key: bytes) -> bool:
    way, no = self._down(key)
    i, found = self.pager.get(no).find(key)
    if not found:
        return False
    page = self.pager.edit(no)
    self._drop(page.cell(i)[1])
    page.remove(i)
    # An empty page goes away, and so does each branch that has lost its last page
    gone = page.count == 0
    while gone and way:
        self.pager.free(no)
        no, i = way.pop()
        page = self.pager.edit(no)
        gone = page.count == 0
        if not gone:
            if i == page.count:
                i -= 1
                page.link = _child.unpack(page.cell(i)[1])[0]
            page.remove(i)
    root = self.pager.edit(self.root)
    if gone:
        root.data[:] = Page.new(LEAF).data
    while root.kind == BRANCH and root.count == 0:  # a root with one page below isn't needed
        only = root.link
        root.data[:] = self.pager.get(only).data
        self.pager.free(only)
    return True
```

A textbook would join half-empty neighbours here. We only act when a page is **completely** empty. It goes back to the list of free pages, and its entry in the branch disappears. If the branch is now empty too, it goes the same way.

The price is that after many deletions, pages can stay nearly empty. The gain is that a deletion touches few pages, and that there's much less code to get wrong. PostgreSQL has made the same choice. For the rare case, there's practice 2 in the next lesson.

## Step 5: values that don't fit

A page has to hold at least four cells. With fewer, a branch would hardly branch. So a cell can have about 1000 bytes. Longer values move out into **overflow pages**, a chain where each page knows the next one. The leaf keeps the size and the number of the first page:

```python
def _store(self, key: bytes, value: bytes) -> bytes:
    if 4 + len(key) + 1 + len(value) <= MAX_CELL:
        return HERE + value
    first = 0
    for at in reversed(range(0, len(value), CHUNK)):
        no = self.pager.allocate(OVERFLOW)
        page = self.pager.edit(no)
        part = value[at : at + CHUNK]
        page.data[HEADER : HEADER + len(part)] = part
        page.link = first
        first = no
    return _far.pack(ELSEWHERE, len(value), first)
```

Whoever replaces or deletes such a value has to free its chain. If you forget it once, nothing breaks. The file grows and grows, and nobody knows why. How do we find that kind of mistake?

## Step 6: a checker

```python
def pages(self) -> list[int]:
    """Every page of the tree. Raises CorruptError if a rule is broken."""
    seen: list[int] = []
    depths: set[int] = set()

    def visit(no: int, low: bytes, high: bytes | None, depth: int) -> None:
        seen.append(no)
        page = self.pager.get(no)
        cells = page.cells()
        keys = [key for key, _ in cells]
        if any(a >= b for a, b in pairwise(keys)):
            raise CorruptError(f"page {no}: the keys are out of order")
        if keys and (keys[0] < low or (high is not None and keys[-1] >= high)):
            raise CorruptError(f"page {no}: a key is in the wrong page")
        if page.kind == BRANCH:
            for i, (a, b) in enumerate(zip([low, *keys], [*keys, high], strict=True)):
                visit(child_of(page, i), a or b"", b, depth + 1)
        elif page.kind == LEAF:
            depths.add(depth)
            for _, stored in cells:
                seen.extend(self._chain(stored))
        else:
            raise CorruptError(f"page {no}: kind {page.kind} in a tree")

    visit(self.root, b"", None, 1)
    if len(depths) != 1:
        raise CorruptError(f"the leaves of tree {self.root} are at different depths")
    if len(set(seen)) != len(seen):
        raise CorruptError(f"tree {self.root} uses a page twice")
    return seen
```

`pages` walks through the whole tree and checks every rule: the keys are in order, each key is in the page where a search would look for it, all leaves have the same depth, and no page is used twice. It returns the numbers of all pages. The test goes one step further:

```python
def every_page_is_used_once(pager: Pager, *trees: BTree) -> None:
    pages, free = pager.meta
    used = [0] + [no for tree in trees for no in tree.pages()]
    while free:
        assert pager.get(free).kind == FREE
        used.append(free)
        free = pager.get(free).link
    assert sorted(used) == list(range(pages))
```

Page 0, the tree and the free list together must be **exactly all pages of the file**. A page that belongs to nobody is a leak. A page that belongs to two is a disaster that hasn't happened yet.

And then, the model test:

```python
@pytest.mark.parametrize("seed", range(6))
def test_the_tree_does_what_a_dictionary_does(tmp_path, seed):
    rng = random.Random(seed)
    pager = Pager(tmp_path / "x.coal", cache=50)
    tree = BTree.create(pager)
    model: dict[bytes, bytes] = {}
    pager.commit()
    committed = dict(model)
    for step in range(12_000):
        growing = step // 3000 % 2 == 0  # grow, shrink, grow, shrink
        key = random_key(rng) if growing or not model or rng.random() < 0.3 else rng.choice(list(model))
        if rng.random() < (0.8 if growing else 0.1):
            model[key] = random_value(rng)
            tree.put(key, model[key])
        else:
            assert tree.delete(key) == (key in model)
            model.pop(key, None)
        if step % 200 == 0:
            if rng.random() < 0.3:
                pager.rollback()
                model = dict(committed)
            else:
                pager.commit()
                committed = dict(model)
            every_page_is_used_once(pager, tree)
            assert list(tree.scan()) == sorted(model.items())
            a, b = sorted([random_key(rng), random_key(rng)])
            assert [k for k, _ in tree.scan(a, b)] == sorted(k for k in model if a <= k < b)
            assert tree.get(a) == model.get(a)
    for key in list(model):
        assert tree.delete(key)
    every_page_is_used_once(pager, tree)
    assert tree.pages() == [tree.root]
```

It does 12,000 random things, six times. The tree grows, shrinks, grows and shrinks. There are short keys, long keys, values of 20 KB, and rollbacks in between. A Python dictionary does the same, and they're compared every 200 steps. The cache is only 50 pages, so pages are really read from the file.

Nobody can think of all the ways in which splits, overflow and freed pages can meet. This test doesn't have to think of them.

> [!TIP]
> If your data structure has rules, write a function that checks them all, and make it part of the program. You'll use it in tests, and one day your users will use it on a broken file.

## Practice

**1.** Write `scan_back(tree)`, which gives all cells, the last one first. Test it against `list(tree.scan())[::-1]`.

:::solution
```python
def scan_back(tree: BTree) -> Iterator[Cell]:
    """All cells, the last one first."""

    def visit(no: int) -> Iterator[Cell]:
        page = tree.pager.get(no)
        for i in reversed(range(page.count + (page.kind == BRANCH))):
            if page.kind == BRANCH:
                yield from visit(child_of(page, i))
            else:
                key, value = page.cell(i)
                yield key, tree._read(value)

    return visit(tree.root)
```

Recursion makes it short: visit the children from right to left. A branch has one child more than it has keys, the one in the link. `page.kind == BRANCH` counts as 1 here.
:::

**2.** A tree with 300 children in each branch has four levels. About how many pages have to be read to find a row, if the cache holds 2000 pages?

:::answer
Usually one or two. The root and the 300 branches below it are used all the time, so they stay in the cache. The next level has 90,000 branches, which don't fit, and then comes the leaf. This is why a good cache matters most for the upper levels, and why databases feel fast even when they're much larger than the memory.
:::

**3.** `put` removes the old cell before it inserts the new one. What would go wrong if a power cut came between the two?

:::answer
In the memory, nothing: `edit` gave us a copy, and the file still has the old page. But `commit` writes many pages, one after the other, into their places. If the power fails in the middle of a split, the left page may be written and the right one not. Then half of the rows are gone. With the program as it is now, that can happen. The next lesson shows how often.
:::

## The files

:::solution src/coaldb/btree.py
```python
"""A B+tree: a sorted dictionary of bytes that lives in pages.

A leaf holds keys and values. A branch holds keys and page numbers: the page in cell i has all keys that are
smaller than key i, and the page in the link has the rest. The root keeps its number for ever.
"""

import struct
from collections.abc import Iterator
from itertools import pairwise

from coaldb.errors import CorruptError, DatabaseError
from coaldb.page import BRANCH, HEADER, LEAF, MAX_CELL, OVERFLOW, PAGE_SIZE, Page
from coaldb.pager import Pager

MAX_KEY = 1000
HERE, ELSEWHERE = b"\0", b"\1"  # the first byte of a value in a leaf
_child = struct.Struct("<I")
_far = struct.Struct("<cII")  # ELSEWHERE, the size, the first overflow page
CHUNK = PAGE_SIZE - HEADER

type Cell = tuple[bytes, bytes]


class BTree:
    def __init__(self, pager: Pager, root: int) -> None:
        self.pager = pager
        self.root = root

    @classmethod
    def create(cls, pager: Pager) -> "BTree":
        return cls(pager, pager.allocate(LEAF))

    # Finding

    def _down(self, key: bytes) -> tuple[list[tuple[int, int]], int]:
        """The way to the leaf for a key: the branches with the place we took in each, and the leaf."""
        way: list[tuple[int, int]] = []
        no = self.root
        while (page := self.pager.get(no)).kind == BRANCH:
            i, found = page.find(key)
            i += found  # the page in cell i has only smaller keys, so an equal one is in the next
            way.append((no, i))
            no = child_of(page, i)
        if page.kind != LEAF:
            raise CorruptError(f"page {no} should be a leaf")
        return way, no

    def get(self, key: bytes) -> bytes | None:
        _, no = self._down(key)
        page = self.pager.get(no)
        i, found = page.find(key)
        return self._read(page.cell(i)[1]) if found else None

    def scan(self, start: bytes = b"", end: bytes | None = None) -> Iterator[Cell]:
        """All cells from start up to end, without end. Don't change the tree while you walk."""
        way, no = self._down(start)
        page = self.pager.get(no)
        i, _ = page.find(start)
        while True:
            for at in range(i, page.count):
                key, value = page.cell(at)
                if end is not None and key >= end:
                    return
                yield key, self._read(value)
            # Up to the first branch that has a page further right, then down on its left edge
            while way and way[-1][1] == self.pager.get(way[-1][0]).count:
                way.pop()
            if not way:
                return
            no, i = way.pop()
            way.append((no, i + 1))
            page = self.pager.get(child_of(self.pager.get(no), i + 1))
            while page.kind == BRANCH:
                way.append((child_of(self.pager.get(way[-1][0]), way[-1][1]), 0))
                page = self.pager.get(child_of(page, 0))
            i = 0

    # Changing

    def put(self, key: bytes, value: bytes) -> None:
        """Add a key, or give it a new value."""
        if len(key) > MAX_KEY:
            raise DatabaseError(f"a key of {len(key)} bytes is too long, the limit is {MAX_KEY}")
        way, no = self._down(key)
        page = self.pager.edit(no)
        i, found = page.find(key)
        if found:
            self._drop(page.cell(i)[1])
            page.remove(i)
        stored = self._store(key, value)
        if page.insert(i, key, stored):
            return
        cells = page.cells()
        cells.insert(i, (key, stored))
        at_the_end = i == len(cells) - 1 and all(at == self.pager.get(b).count for b, at in way)
        cut = i if at_the_end else middle(cells)
        right = self.pager.allocate(LEAF)
        page.fill(cells[:cut])
        self.pager.edit(right).fill(cells[cut:])
        self._add_page(way, no, shortest_between(cells[cut - 1][0], cells[cut][0]), right)

    def _add_page(self, way: list[tuple[int, int]], left: int, key: bytes, right: int) -> None:
        """Page `left` was split. Tell the branch above, which may have to split as well."""
        while way:
            no, i = way.pop()
            page = self.pager.edit(no)
            set_child(page, i, right)
            if page.insert(i, key, _child.pack(left)):
                return
            cells = page.cells()
            cells.insert(i, (key, _child.pack(left)))
            cut = middle(cells)
            new = self.pager.allocate(BRANCH)
            other = self.pager.edit(new)
            other.fill(cells[cut + 1 :])
            other.link = page.link
            key, last = cells[cut]  # this key moves up
            page.fill(cells[:cut])
            page.link = _child.unpack(last)[0]
            left, right = no, new
        # The root was split. Its number has to stay, so its content moves out.
        old = self.pager.edit(self.root)
        moved = self.pager.allocate(old.kind)
        self.pager.edit(moved).data[:] = old.data
        root = Page.new(BRANCH, link=right)
        root.insert(0, key, _child.pack(moved))
        old.data[:] = root.data

    def delete(self, key: bytes) -> bool:
        way, no = self._down(key)
        i, found = self.pager.get(no).find(key)
        if not found:
            return False
        page = self.pager.edit(no)
        self._drop(page.cell(i)[1])
        page.remove(i)
        # An empty page goes away, and so does each branch that has lost its last page
        gone = page.count == 0
        while gone and way:
            self.pager.free(no)
            no, i = way.pop()
            page = self.pager.edit(no)
            gone = page.count == 0
            if not gone:
                if i == page.count:
                    i -= 1
                    page.link = _child.unpack(page.cell(i)[1])[0]
                page.remove(i)
        root = self.pager.edit(self.root)
        if gone:
            root.data[:] = Page.new(LEAF).data
        while root.kind == BRANCH and root.count == 0:  # a root with one page below isn't needed
            only = root.link
            root.data[:] = self.pager.get(only).data
            self.pager.free(only)
        return True

    # Values that are too long for a leaf

    def _store(self, key: bytes, value: bytes) -> bytes:
        if 4 + len(key) + 1 + len(value) <= MAX_CELL:
            return HERE + value
        first = 0
        for at in reversed(range(0, len(value), CHUNK)):
            no = self.pager.allocate(OVERFLOW)
            page = self.pager.edit(no)
            part = value[at : at + CHUNK]
            page.data[HEADER : HEADER + len(part)] = part
            page.link = first
            first = no
        return _far.pack(ELSEWHERE, len(value), first)

    def _read(self, stored: bytes) -> bytes:
        if stored[:1] == HERE:
            return stored[1:]
        _, size, _ = _far.unpack(stored)
        return b"".join(self.pager.get(no).data[HEADER:] for no in self._chain(stored))[:size]

    def _drop(self, stored: bytes) -> None:
        for no in list(self._chain(stored)):
            self.pager.free(no)

    def _chain(self, stored: bytes) -> Iterator[int]:
        if stored[:1] == ELSEWHERE:
            _, size, no = _far.unpack(stored)
            for _ in range(0, size, CHUNK):
                yield no
                no = self.pager.get(no).link

    # Checking

    def pages(self) -> list[int]:
        """Every page of the tree. Raises CorruptError if a rule is broken."""
        seen: list[int] = []
        depths: set[int] = set()

        def visit(no: int, low: bytes, high: bytes | None, depth: int) -> None:
            seen.append(no)
            page = self.pager.get(no)
            cells = page.cells()
            keys = [key for key, _ in cells]
            if any(a >= b for a, b in pairwise(keys)):
                raise CorruptError(f"page {no}: the keys are out of order")
            if keys and (keys[0] < low or (high is not None and keys[-1] >= high)):
                raise CorruptError(f"page {no}: a key is in the wrong page")
            if page.kind == BRANCH:
                for i, (a, b) in enumerate(zip([low, *keys], [*keys, high], strict=True)):
                    visit(child_of(page, i), a or b"", b, depth + 1)
            elif page.kind == LEAF:
                depths.add(depth)
                for _, stored in cells:
                    seen.extend(self._chain(stored))
            else:
                raise CorruptError(f"page {no}: kind {page.kind} in a tree")

        visit(self.root, b"", None, 1)
        if len(depths) != 1:
            raise CorruptError(f"the leaves of tree {self.root} are at different depths")
        if len(set(seen)) != len(seen):
            raise CorruptError(f"tree {self.root} uses a page twice")
        return seen


def child_of(page: Page, i: int) -> int:
    no: int = page.link if i == page.count else _child.unpack(page.cell(i)[1])[0]
    return no


def set_child(page: Page, i: int, no: int) -> None:
    if i == page.count:
        page.link = no
    else:
        key, _ = page.cell(i)
        page.remove(i)
        page.insert(i, key, _child.pack(no))


def middle(cells: list[Cell]) -> int:
    """Where to cut, so that both halves have about the same number of bytes."""
    half = sum(len(k) + len(v) + 6 for k, v in cells) // 2
    for i, (k, v) in enumerate(cells):
        half -= len(k) + len(v) + 6
        if half < 0:
            return min(max(i, 1), len(cells) - 1)
    return len(cells) - 1


def shortest_between(a: bytes, b: bytes) -> bytes:
    """The shortest key that is larger than a and not larger than b."""
    n = next((i for i, (x, y) in enumerate(zip(a, b, strict=False)) if x != y), len(a))
    return b[: n + 1]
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
from coaldb.errors import DatabaseError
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


def load(source: Path, tree: BTree) -> int:
    """One row for each line. The key is the number in the first column."""
    n = 0
    with source.open(newline="") as file:
        reader = csv.reader(file)
        next(reader, None)  # the names of the columns
        for fields in reader:
            row = [typed(f) for f in fields]
            tree.put(encode_key(row[:1]), encode_row(row))
            n += 1
    tree.pager.commit()
    return n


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
    p = sub.add_parser("get", help="find a row by its number")
    p.add_argument("file", type=Path)
    p.add_argument("id", type=int)
    p.add_argument("last", type=int, nargs="?", help="and all the rows up to this one")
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
            n = load(args.csv, BTree.create(pager))
            print(f"{n} rows in {pager.meta[0]} pages, {pager.meta[0] * PAGE_SIZE // 1024} KB")
        elif args.command == "get":
            first, last = encode_key([args.id]), encode_key([(args.last or args.id) + 1])
            for _, value in BTree(pager, ROOT).scan(first, last):
                print(decode_row(value))
            print(f"{pager.reads} pages read, {(time.perf_counter() - start) * 1000:.1f} ms")
        else:
            show_page(pager, args.no)
        pager.close()
    except (DatabaseError, OSError) as e:
        sys.exit(f"coaldb: {e}")
```
:::

:::solution tests/test_btree.py
```python
import random

import pytest

from coaldb.btree import MAX_KEY, BTree
from coaldb.errors import CorruptError, DatabaseError
from coaldb.page import FREE
from coaldb.pager import Pager


def every_page_is_used_once(pager: Pager, *trees: BTree) -> None:
    pages, free = pager.meta
    used = [0] + [no for tree in trees for no in tree.pages()]
    while free:
        assert pager.get(free).kind == FREE
        used.append(free)
        free = pager.get(free).link
    assert sorted(used) == list(range(pages))


def random_key(rng: random.Random) -> bytes:
    if rng.random() < 0.02:
        return rng.randbytes(rng.randrange(MAX_KEY + 1))  # a few long ones, so that branches fill up
    return b"%06d" % rng.randrange(3000)


def random_value(rng: random.Random) -> bytes:
    size = rng.choice([0, 5, 50, 300, 1000, 5000, 20_000]) if rng.random() < 0.1 else rng.randrange(100)
    return rng.randbytes(size)


@pytest.mark.parametrize("seed", range(6))
def test_the_tree_does_what_a_dictionary_does(tmp_path, seed):
    rng = random.Random(seed)
    pager = Pager(tmp_path / "x.coal", cache=50)
    tree = BTree.create(pager)
    model: dict[bytes, bytes] = {}
    pager.commit()
    committed = dict(model)
    for step in range(12_000):
        growing = step // 3000 % 2 == 0  # grow, shrink, grow, shrink
        key = random_key(rng) if growing or not model or rng.random() < 0.3 else rng.choice(list(model))
        if rng.random() < (0.8 if growing else 0.1):
            model[key] = random_value(rng)
            tree.put(key, model[key])
        else:
            assert tree.delete(key) == (key in model)
            model.pop(key, None)
        if step % 200 == 0:
            if rng.random() < 0.3:
                pager.rollback()
                model = dict(committed)
            else:
                pager.commit()
                committed = dict(model)
            every_page_is_used_once(pager, tree)
            assert list(tree.scan()) == sorted(model.items())
            a, b = sorted([random_key(rng), random_key(rng)])
            assert [k for k, _ in tree.scan(a, b)] == sorted(k for k in model if a <= k < b)
            assert tree.get(a) == model.get(a)
    for key in list(model):
        assert tree.delete(key)
    every_page_is_used_once(pager, tree)
    assert tree.pages() == [tree.root]


def test_keys_in_order_fill_the_pages(tmp_path):
    pager = Pager(tmp_path / "x.coal")
    tree = BTree.create(pager)
    for i in range(10_000):
        tree.put(b"%08d" % i, b"x" * 30)
    assert len(tree.pages()) < 10_000 * 45 / 4080 * 1.05


def test_a_key_that_is_too_long(tmp_path):
    tree = BTree.create(Pager(tmp_path / "x.coal"))
    tree.put(b"x" * MAX_KEY, b"y" * 5000)
    with pytest.raises(DatabaseError, match="too long"):
        tree.put(b"x" * (MAX_KEY + 1), b"")


def test_the_check_finds_a_key_in_the_wrong_page(tmp_path):
    pager = Pager(tmp_path / "x.coal")
    tree = BTree.create(pager)
    for i in range(1000):
        tree.put(b"%04d" % i, b"x" * 30)
    _, leaf = tree._down(b"0500")
    pager.edit(leaf).insert(0, b"0000", b"\0")
    with pytest.raises(CorruptError, match="wrong page"):
        tree.pages()
```
:::

:::solution The measurement: shuffled.py
```python
"""How full are the pages?"""

import random
import tempfile
from pathlib import Path

from coaldb.btree import BTree
from coaldb.pager import Pager
from coaldb.records import encode_key, encode_row


def run(name: str, ids: list[int]) -> None:
    with tempfile.TemporaryDirectory() as folder:
        tree = BTree.create(Pager(Path(folder) / "x.coal"))
        for i in ids:
            tree.put(encode_key([i]), encode_row([i, "Ada L.", "Oslo", 1.5]))
        way, _ = tree._down(encode_key([5]))
        print(f"{name:28} {len(tree.pages()):5} pages, {len(way) + 1} levels")


ids = list(range(1, 100_001))
run("in order", ids)
random.Random(1).shuffle(ids)
run("shuffled", ids)
```
:::

## Self-check

> [!CHECK]
> - Why is a B-tree better on a disk than a binary tree?
> - Where does a B-tree grow, and why are all leaves at the same depth?
> - What happens with rows in order if every split is in the middle?
> - What does it mean if a page is in the file, but neither in the tree nor in the free list?

## Checkpoint

You can find, change and remove any row with a handful of page reads. But a crash in the wrong moment still destroys the file. Next: [F3.3: Pull the plug](/tracks/python-full-scale/f3-3-pull-the-plug).
