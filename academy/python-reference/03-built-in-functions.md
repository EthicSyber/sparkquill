---
title: Built-in functions
group: Start here
summary: Every built-in function grouped by job, with a one-line meaning and an example, so you can stop reinventing what Python already gives you.
---
Built-ins need no import. `help(name)` in the REPL shows the full docs.

## Input, output and inspection

| Function | Does | Example |
|---|---|---|
| `print(*objs, sep=" ", end="\n", file=...)` | write text | `print("a", "b", sep=", ")` |
| `input(prompt)` | read a line as `str` | `name = input("Name: ")` |
| `open(path, mode, encoding=...)` | open a file | `open("a.txt", encoding="utf-8")` |
| `help(obj)` / `dir(obj)` | docs / attribute names | `dir(str)` |
| `type(obj)` / `isinstance(obj, cls)` | the type / test a type | `isinstance(x, (int, float))` |
| `id(obj)` | identity (used by `is`) | |
| `repr(obj)` / `ascii(obj)` | developer string | `repr("hi")` → `"'hi'"` |
| `vars(obj)` | an object's `__dict__` | `vars(item)` |
| `callable(obj)` | can it be called? | |
| `hasattr` / `getattr` / `setattr` / `delattr` | dynamic attributes | `getattr(cfg, "debug", False)` |

## Numbers

| Function | Does | Example |
|---|---|---|
| `abs(x)` | absolute value | `abs(-3)` → `3` |
| `round(x, n)` | round half to even | `round(2.5)` → `2` |
| `min(...)` / `max(...)` | smallest / largest, with `key=` and `default=` | `max(words, key=len)` |
| `sum(iterable, start=0)` | add up | `sum(p.price for p in cart)` |
| `pow(b, e, mod)` | power, optional modulus | `pow(2, 10)` |
| `divmod(a, b)` | `(a // b, a % b)` | `divmod(125, 60)` → `(2, 5)` |
| `int(x, base)` / `float(x)` / `complex(...)` | convert | `int("ff", 16)` → `255` |
| `bin(n)` / `oct(n)` / `hex(n)` | number → base string | `hex(255)` → `'0xff'` |

## Text and characters

| Function | Does | Example |
|---|---|---|
| `str(obj)` | to text | `str(42)` |
| `format(value, spec)` | format like an f-string | `format(0.25, ".0%")` |
| `len(obj)` | length of anything sized | `len("héllo")` → `5` |
| `chr(n)` / `ord(c)` | code point ↔ character | `ord("A")` → `65` |

## Iterables

| Function | Does | Example |
|---|---|---|
| `range(start, stop, step)` | arithmetic sequence | `range(0, 10, 2)` |
| `enumerate(it, start=0)` | `(index, item)` pairs | `for i, x in enumerate(xs, 1)` |
| `zip(*its, strict=False)` | walk several together | `dict(zip(keys, values))` |
| `sorted(it, key=, reverse=)` | new sorted list | `sorted(users, key=lambda u: u.age)` |
| `reversed(seq)` | reverse iterator | `list(reversed(xs))` |
| `filter(fn, it)` / `map(fn, it)` | lazy filter / transform | `list(map(str.upper, words))` |
| `any(it)` / `all(it)` | is any / every item truthy | `any(n < 0 for n in xs)` |
| `iter(obj)` / `next(it, default)` | get an iterator / the next item | `next(iter(xs), None)` |
| `aiter` / `anext` | the async versions | |

## Building collections

`list()`, `tuple()`, `dict()`, `set()`, `frozenset()`, `bytes()`, `bytearray()`, `memoryview()`, `slice()`, `object()`; plus `frozendict()` in 3.15+.

```python
dict(a=1, b=2)                      # {'a': 1, 'b': 2}
list("abc")                         # ['a', 'b', 'c']
set([1, 1, 2])                      # {1, 2}
```

## Classes and functions

| Function | Does |
|---|---|
| `super()` | call the parent class's method |
| `property`, `staticmethod`, `classmethod` | usually used as decorators |
| `issubclass(cls, base)` | class relationship |
| `hash(obj)` | hash value (dict keys, sets) |

## Rarely needed (and some to avoid)

| Function | Note |
|---|---|
| `eval(src)` / `exec(src)` | run code from a string: never with untrusted input |
| `compile`, `globals`, `locals`, `__import__` | metaprogramming |
| `breakpoint()` | drop into the debugger (`pdb`) right here: very useful |

```python
words = ["pear", "fig", "banana", "kiwi"]
print(sorted(words, key=len))                  # ['fig', 'pear', 'kiwi', 'banana']
print(max(words, key=len), min([], default=None))
print(list(zip(words, range(1, 5))))
print(any(w.startswith("b") for w in words), all(len(w) > 2 for w in words))
print(dict(enumerate(words, start=1)))
```
