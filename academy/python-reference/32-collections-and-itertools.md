---
title: collections and itertools
group: Standard library
summary: Counter, defaultdict, deque, namedtuple and ChainMap, plus the itertools functions for chaining, grouping, slicing, batching and combinations.
---
## collections

```python
from collections import Counter, defaultdict, deque, namedtuple, ChainMap, OrderedDict
```

### Counter: tallies

```python
c = Counter("mississippi")
c.most_common(2)          # [('i', 4), ('s', 4)]
c["z"]                    # 0, never KeyError
c.update("miss")          # add more
c.total()                 # 15
Counter(a=3) - Counter(a=1)   # Counter({'a': 2})
```

### defaultdict: groups without checks

```python
by_ext = defaultdict(list)
for name in ["a.py", "b.txt", "c.py"]:
    by_ext[name.rsplit(".", 1)[-1]].append(name)
# {'py': ['a.py', 'c.py'], 'txt': ['b.txt']}
```

### deque: fast at both ends

```python
q = deque(maxlen=3)        # keeps only the last 3 items
for n in range(5):
    q.append(n)            # deque([2, 3, 4], maxlen=3)
q.appendleft(1); q.popleft(); q.rotate(1)
```

Use a deque for queues (BFS), sliding windows, and "last N lines" (`deque(open(f), maxlen=10)` is `tail`).

### namedtuple: tuples with names

```python
Point = namedtuple("Point", "x y")
p = Point(3, 4)
p.x, p[1], p._asdict()     # 3, 4, {'x': 3, 'y': 4}
```

`typing.NamedTuple` is the class-syntax version with type hints.

### ChainMap: layered lookups

```python
import os
settings = ChainMap(cli_args, os.environ, defaults)   # first match wins
```

## itertools

```python
import itertools as it
```

| Function | Example | Result |
|---|---|---|
| `chain(a, b)` | `chain([1, 2], [3])` | 1 2 3 |
| `chain.from_iterable(xss)` | flatten one level | |
| `islice(it, stop)` / `islice(it, start, stop)` | `islice(count(), 3)` | 0 1 2 |
| `count(start, step)` | endless counter | |
| `cycle(xs)` | `cycle("ab")` | a b a b … |
| `repeat(x, n)` | `repeat(0, 3)` | 0 0 0 |
| `accumulate(xs)` | `accumulate([1, 2, 3])` | 1 3 6 (running total) |
| `groupby(xs, key)` | group **consecutive** equal keys | sort first! |
| `batched(xs, n)` (3.12+) | `batched("abcde", 2)` | ('a','b') ('c','d') ('e',) |
| `pairwise(xs)` | `pairwise([1, 2, 3])` | (1,2) (2,3) |
| `zip_longest(a, b, fillvalue=)` | pad the shorter | |
| `product(a, b)` | `product("ab", [1, 2])` | a1 a2 b1 b2 |
| `permutations(xs, r)` | orderings | |
| `combinations(xs, r)` | choices without order | |
| `takewhile(pred, xs)` / `dropwhile(pred, xs)` | stop / start at a condition | |
| `starmap(f, pairs)` | `starmap(pow, [(2, 3)])` | 8 |
| `tee(it, n)` | split one iterator into n | |

> [!PITFALL]
> `groupby` only groups **adjacent** items. `groupby([1, 2, 1])` gives three groups. Sort by the same key first.

## heapq: top N and priority queues

```python
import heapq
heapq.nlargest(3, scores, key=lambda s: s.points)
heap = []
heapq.heappush(heap, (2, "write docs"))
heapq.heappush(heap, (1, "fix bug"))
heapq.heappop(heap)       # (1, 'fix bug'): smallest first
```

## Try it

```python
import itertools as it
from collections import Counter, deque

sales = [("north", 5), ("south", 3), ("north", 2), ("east", 7), ("south", 1)]
sales.sort(key=lambda s: s[0])
for region, rows in it.groupby(sales, key=lambda s: s[0]):
    print(region, sum(n for _, n in rows))

print(list(it.accumulate([5, 3, 2, 7])))
print(list(it.batched(range(7), 3)))
print(["".join(p) for p in it.combinations("ABC", 2)])
print(Counter(w for w in "to be or not to be".split()).most_common(1))
window = deque(maxlen=3)
for x in [3, 5, 7, 9]:
    window.append(x)
    print(f"moving average of {list(window)}: {sum(window) / len(window):.1f}")
```
