---
title: Type hints
group: Language
summary: Annotating variables and functions, built-in generics, Optional and unions, TypedDict, Protocol, generics with the 3.12 syntax, and running a type checker.
---
## Why bother

Python ignores type hints at run time. They are for **you, your editor and a type checker** (mypy, pyright, or Astral's `ty`). They catch `None` bugs and typos before the code runs, and make autocomplete work.

## The basics

```python
name: str = "Ada"
count: int = 0
ratio: float = 0.5           # an int is accepted where float is expected
flags: list[bool] = []
scores: dict[str, int] = {}
point: tuple[int, int] = (0, 0)
row: tuple[str, ...] = ("a", "b", "c")   # any length

def mean(xs: list[float]) -> float: ...
def log(msg: str) -> None: ...
```

## None and unions

```python
def find(user_id: int) -> str | None:     # may return None (Optional[str] in old code)
    ...

name = find(1)
if name is not None:
    print(name.upper())                    # the checker knows it's str here

def parse(x: int | str) -> int: ...
```

## Common types

| Hint | Use for |
|---|---|
| `Any` | opt out of checking (use sparingly) |
| `object` | "anything", but you must narrow before use |
| `Iterable[T]` / `Sequence[T]` / `Mapping[K, V]` (from `collections.abc`) | accept the widest thing you need |
| `Callable[[int, str], bool]` | a function taking int and str, returning bool |
| `Literal["r", "w"]` | only these exact values |
| `Final` | constant, never reassigned |
| `TypeAlias` / `type X = ...` (3.12+) | name a complex type |
| `Self` | "this class" in method returns |
| `Never` | a function that never returns |

> [!TIP]
> Accept general types, return specific ones: take `Iterable[str]`, return `list[str]`.

## Typed dicts and protocols

```python
from typing import TypedDict, NotRequired, Protocol

class Movie(TypedDict):
    title: str
    year: int
    rating: NotRequired[float]

m: Movie = {"title": "Alien", "year": 1979}

class SupportsClose(Protocol):
    def close(self) -> None: ...
```

For structured data you create yourself, a [dataclass](/python-reference/classes-and-dataclasses) is usually better than a `TypedDict`. `TypedDict` shines for JSON shapes.

## Generics (3.12+ syntax)

```python
def first[T](items: list[T]) -> T | None:
    return items[0] if items else None

class Box[T]:
    def __init__(self, item: T) -> None:
        self.item = item

type Pair[T] = tuple[T, T]
```

Older code writes `T = TypeVar("T")` and `class Box(Generic[T])`; both mean the same.

## Narrowing

Type checkers follow `isinstance`, `is None`, `in`, and `match`:

```python
def size(x: str | list[str]) -> int:
    if isinstance(x, str):
        return len(x)        # x: str
    return sum(map(len, x))  # x: list[str]
```

## Running a checker

```bash
uv add --dev mypy          # or: pip install mypy
mypy src/                  # check
mypy --strict src/         # every function must be annotated
```

Add `# type: ignore[code]` for a line you can't fix, and `reveal_type(x)` to ask the checker what it thinks `x` is.

> [!NOTE]
> Since 3.14, annotations are evaluated lazily, so a class can refer to itself (or a class defined later) without quotes or `from __future__ import annotations`.

## Try it

```python
from collections.abc import Iterable

def top(words: Iterable[str], n: int = 3) -> list[tuple[str, int]]:
    counts: dict[str, int] = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    return sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:n]

print(top("a b a c b a".split()))
print(top.__annotations__)
```
