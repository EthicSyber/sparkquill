---
title: Dicts and sets
group: Language
summary: Key-value lookups and unique collections, with get, setdefault, merging, counting, grouping, and set algebra.
---
## Dicts: key → value

```python
ages = {"ada": 36, "linus": 28}
ages["grace"] = 85              # add or replace
ages["ada"]                     # 36 (KeyError if missing)
ages.get("bob")                 # None
ages.get("bob", 0)              # 0
"ada" in ages                   # True: checks keys
del ages["linus"]
ages.pop("grace", None)         # remove, with a default instead of KeyError
len(ages)
```

Keys must be **hashable** (str, int, tuple of hashables, frozenset). Dicts keep **insertion order**.

## Looping

```python
for key in ages: ...
for value in ages.values(): ...
for key, value in ages.items():
    print(f"{key}: {value}")
for key, value in sorted(ages.items(), key=lambda kv: kv[1], reverse=True): ...
```

> [!PITFALL]
> Don't add or remove keys while looping over a dict (`RuntimeError: dictionary changed size during iteration`). Loop over `list(d)` instead, or build a new dict.

## Merging and updating

```python
defaults = {"theme": "dark", "size": 12}
user = {"size": 14}
settings = defaults | user           # new dict, right side wins: {'theme': 'dark', 'size': 14}
defaults |= user                     # update in place
merged = {**defaults, **user, "debug": True}
```

## Counting and grouping

```python
words = "the cat and the hat".split()

counts = {}
for w in words:
    counts[w] = counts.get(w, 0) + 1

from collections import Counter, defaultdict
Counter(words).most_common(2)        # [('the', 2), ('cat', 1)]

by_len = defaultdict(list)
for w in words:
    by_len[len(w)].append(w)         # {3: ['the', 'cat', 'and', 'the', 'hat']}

groups = {}
for w in words:
    groups.setdefault(w[0], []).append(w)   # same idea without defaultdict
```

## Dict comprehensions and inverting

```python
squares = {n: n * n for n in range(5)}
inverted = {v: k for k, v in ages.items()}
only_adults = {k: v for k, v in ages.items() if v >= 18}
dict(zip(["a", "b"], [1, 2]))        # {'a': 1, 'b': 2}
```

## Sets: unique, unordered

```python
tags = {"python", "cli"}
tags.add("web")
tags.discard("missing")              # no error (remove() raises KeyError)
empty = set()                        # {} is an empty DICT

a, b = {1, 2, 3}, {2, 3, 4}
a | b   # union        {1, 2, 3, 4}
a & b   # intersection {2, 3}
a - b   # difference   {1}
a ^ b   # symmetric    {1, 4}
a <= b  # subset?      False
```

Membership tests (`x in s`) on a set are O(1); on a list they are O(n). Turn a big list into a set before checking many values against it. `frozenset` is the immutable, hashable version.

> [!TIP]
> Python 3.15 adds a built-in `frozendict`, an immutable and hashable dict. Before 3.15, `types.MappingProxyType(d)` gives a read-only view.

## Try it

```python
from collections import Counter
log = ["GET /", "POST /login", "GET /", "GET /about", "POST /login", "GET /"]
paths = Counter(line.split()[1] for line in log)
for path, n in paths.most_common():
    print(f"{path:<8}{n}")
methods = {line.split()[0] for line in log}
print(sorted(methods))
```

See also: [collections and itertools](/python-reference/collections-and-itertools), [comprehensions](/python-reference/comprehensions-and-generators).
