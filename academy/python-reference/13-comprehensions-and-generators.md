---
title: Comprehensions and generators
group: Language
summary: List, dict and set comprehensions, generator expressions, yield, lazy pipelines, and when a plain loop reads better.
---
## Comprehensions

```python
nums = range(10)
[n * n for n in nums]                       # list
[n for n in nums if n % 2 == 0]             # filter
["even" if n % 2 == 0 else "odd" for n in nums]   # transform with if/else (before for)
{n % 3 for n in nums}                       # set
{n: n * n for n in nums}                    # dict
[(x, y) for x in range(3) for y in range(3) if x != y]   # nested: outer loop first
```

Read a comprehension left to right as: *result* **for** *item* **in** *source* **if** *condition*.

> [!TIP]
> If a comprehension needs more than one `for`, an `if`, and a function call, write a loop. Readable beats clever.

## Generator expressions

Swap the brackets for parentheses and you get a **lazy** generator: values are produced one at a time, nothing is stored.

```python
total = sum(n * n for n in range(1_000_000))   # no million-item list in memory
any(line.startswith("ERROR") for line in open("app.log", encoding="utf-8"))
```

A generator can be consumed **once**. Loop over it again and it is empty.

## Generator functions: `yield`

```python
def countdown(n):
    while n > 0:
        yield n          # pause here, hand back n, resume on the next request
        n -= 1

for x in countdown(3):
    print(x)             # 3, 2, 1
list(countdown(2))       # [2, 1]
```

```python
def read_records(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                yield line.split(",")

def only_errors(records):
    return (r for r in records if r[1] == "ERROR")

# A lazy pipeline: one line in memory at a time, even for a 10 GB file
# for rec in only_errors(read_records("big.csv")): ...
```

`yield from other` hands over every value of another iterable.

## Iterators under the hood

A `for` loop calls `iter(obj)` once, then `next(it)` until `StopIteration`. Anything with `__iter__` works in a loop; generators implement it for you.

```python
it = iter([10, 20])
next(it), next(it), next(it, "done")   # (10, 20, 'done')
```

## Handy lazy tools

| Tool | Does |
|---|---|
| `enumerate(it, start=1)` | pairs `(index, item)` |
| `zip(a, b, strict=True)` | pairs items, error if lengths differ |
| `map(fn, it)` / `filter(fn, it)` | lazy transform / filter |
| `itertools.islice(it, 10)` | first 10 items of any iterable |
| `itertools.chain(a, b)` | one iterable after another |
| `itertools.batched(it, 100)` | chunks of 100 (3.12+) |

More in [collections and itertools](/python-reference/collections-and-itertools).

## Try it

```python
from itertools import islice

def fib():
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b

print(list(islice(fib(), 10)))
print(sum(x for x in islice(fib(), 30) if x % 2 == 0))
```
