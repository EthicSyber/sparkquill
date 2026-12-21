---
title: Lists, tuples and slicing
group: Language
summary: The list and tuple toolkits, slicing rules, sorting with keys, unpacking, copying, and when to pick a tuple over a list.
---
## Lists: ordered and changeable

```python
nums = [3, 1, 4]
nums.append(1)            # [3, 1, 4, 1]
nums.extend([5, 9])       # [3, 1, 4, 1, 5, 9]
nums.insert(0, 2)         # [2, 3, 1, 4, 1, 5, 9]
nums.remove(1)            # removes the first 1
last = nums.pop()         # removes and returns 9
first = nums.pop(0)       # removes and returns 2
nums.index(4)             # position of 4 (ValueError if missing)
nums.count(1)             # how many 1s
nums.reverse()            # in place
nums.clear()              # []
```

| Operation | Cost | Note |
|---|---|---|
| `xs[i]`, `xs[i] = v`, `append`, `pop()` | fast, O(1) | |
| `insert(0, v)`, `pop(0)`, `x in xs`, `remove` | slow, O(n) | use `collections.deque` for queues and a `set` for membership |
| `sort()` | O(n log n) | stable |

## Slicing: `[start:stop:step]`

```python
xs = [0, 1, 2, 3, 4, 5, 6]
xs[2:5]     # [2, 3, 4]
xs[:3]      # [0, 1, 2]
xs[-2:]     # [5, 6]
xs[::2]     # [0, 2, 4, 6]
xs[::-1]    # reversed copy
xs[1:3] = ["a", "b", "c"]   # slice assignment can change the length
del xs[0]
```

Slices never raise `IndexError`: `xs[10:20]` is just `[]`.

## Sorting

```python
words = ["pear", "Fig", "banana"]
sorted(words)                          # new list: ['Fig', 'banana', 'pear']
sorted(words, key=str.lower)           # case-insensitive
sorted(words, key=len, reverse=True)
words.sort(key=lambda w: (len(w), w))  # in place, by length then text

people = [("Ada", 36), ("Linus", 28)]
from operator import itemgetter
sorted(people, key=itemgetter(1))      # by age
```

> [!PITFALL]
> `list.sort()` returns `None`. `xs = xs.sort()` throws your list away. Use `sorted(xs)` when you want a value back.

## Tuples: ordered and fixed

```python
point = (3, 4)
single = (5,)              # the comma makes the tuple, not the brackets
x, y = point               # unpacking
first, *rest = [1, 2, 3]   # first=1, rest=[2, 3]
a, _, c = (1, 2, 3)        # _ for values you ignore
```

Use a tuple for a fixed record (a coordinate, a row, a function returning several values) and as a dict key. Use a list when the contents grow or change. For named fields, use `typing.NamedTuple` or a [dataclass](/python-reference/classes-and-dataclasses).

## Copying

```python
a = [[1, 2], [3]]
b = a                 # same list, two names
c = a.copy()          # shallow copy: new outer list, same inner lists (also a[:] or list(a))
import copy
d = copy.deepcopy(a)  # fully independent
```

> [!PITFALL]
> `grid = [[0] * 3] * 3` makes three references to **one** row. Write `[[0] * 3 for _ in range(3)]`.

## Useful patterns

```python
matrix = [[1, 2, 3], [4, 5, 6]]
list(zip(*matrix))                     # transpose: [(1, 4), (2, 5), (3, 6)]
[x for row in matrix for x in row]     # flatten
list(dict.fromkeys([3, 1, 3, 2]))      # de-duplicate, keep order: [3, 1, 2]
max(range(len(xs)), key=xs.__getitem__) if xs else None   # index of the max
import bisect
scores = [1, 4, 9]
bisect.insort(scores, 5)               # keep a list sorted as you insert: [1, 4, 5, 9]
```

See also: [dicts and sets](/python-reference/dicts-and-sets), [comprehensions and generators](/python-reference/comprehensions-and-generators), [collections and itertools](/python-reference/collections-and-itertools).
