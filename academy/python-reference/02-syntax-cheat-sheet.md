---
title: Python syntax cheat sheet
group: Start here
summary: The shape of every common Python construct on one page, from variables and loops to classes, comprehensions, files, exceptions and async.
---
## Basics

```python
name = "Ada"                      # no declarations; types come from values
age: int = 36                     # optional type hint
PI = 3.14159                      # constants: UPPER_CASE by convention
a, b = 1, 2                       # multiple assignment
a, b = b, a                       # swap
print(f"{name} is {age}")         # f-string
text = input("Your name: ")       # always returns a str
n = int(text)                     # convert explicitly
```

## Numbers and operators

```python
7 / 2    # 3.5   true division
7 // 2   # 3     floor division
7 % 2    # 1     remainder
2 ** 10  # 1024
round(2.675, 2), abs(-3), divmod(7, 2), max(3, 9), sum([1, 2, 3])
x == y, x != y, x is None, x in items, not x, a and b, a or b
1 < x <= 10                       # comparisons chain
```

## Strings

```python
s = "Hello, World"
s.lower(), s.upper(), s.strip(), s.split(", "), ", ".join(["a", "b"])
s.startswith("He"), "World" in s, s.replace("World", "Ada"), s.find("o")
s[0], s[-1], s[0:5], s[::-1]      # index, last, slice, reversed
f"{3.14159:.2f} {1234567:,} {0.25:.0%} {name:>10}"
```

## Collections

```python
nums = [3, 1, 2]                  # list: ordered, mutable
nums.append(4); nums.sort(); nums.pop(); len(nums)
point = (3, 4)                    # tuple: ordered, immutable
ages = {"ada": 36, "bo": 21}      # dict
ages["cy"] = 40; ages.get("zed", 0); ages.items()
tags = {"a", "b"}                 # set: unique items
tags.add("c"); "a" in tags; tags | {"d"}; tags & {"a"}
```

## Control flow

```python
if score >= 90:
    grade = "A"
elif score >= 80:
    grade = "B"
else:
    grade = "C"

label = "pass" if score >= 60 else "fail"

for item in items: ...
for i, item in enumerate(items, start=1): ...
for name, age in ages.items(): ...
for a, b in zip(xs, ys): ...
for i in range(10): ...           # 0..9
while running: ...
# break: leave the loop · continue: next turn · pass: do nothing

match command.split():            # 3.10+
    case ["go", direction]: move(direction)
    case ["quit" | "exit"]: stop()
    case _: print("Unknown command")
```

## Comprehensions

```python
squares = [n * n for n in range(10) if n % 2 == 0]
lengths = {w: len(w) for w in words}
unique = {w.lower() for w in words}
total = sum(n * n for n in range(10))   # generator expression
```

## Functions

```python
def greet(name: str, greeting: str = "Hello", *, shout: bool = False) -> str:
    """Return a greeting."""      # docstring
    text = f"{greeting}, {name}!"
    return text.upper() if shout else text

greet("Ada", shout=True)
def total(*nums, **options): ...  # extra positional / keyword arguments
square = lambda x: x * x
```

## Classes

```python
from dataclasses import dataclass

@dataclass
class Item:
    name: str
    value: int = 0

class Hero:
    def __init__(self, name: str) -> None:
        self.name = name
        self.hp = 10

    def hit(self, dmg: int) -> None:
        self.hp = max(0, self.hp - dmg)

    def __repr__(self) -> str:
        return f"Hero({self.name!r}, hp={self.hp})"
```

## Errors

```python
try:
    n = int(text)
except ValueError as e:
    print(f"Not a number: {e}")
else:
    print("parsed", n)
finally:
    print("done")

raise ValueError("level must be 1-50")
```

## Files

```python
from pathlib import Path

text = Path("notes.txt").read_text(encoding="utf-8")
with open("out.txt", "w", encoding="utf-8") as f:
    f.write("hello\n")
for line in Path("log.txt").open(encoding="utf-8"):
    ...
```

## Modules and running

```python
import json
from collections import Counter

def main() -> None:
    ...

if __name__ == "__main__":        # run only when executed, not when imported
    main()
```

## Async

```python
import asyncio

async def fetch(n: int) -> int:
    await asyncio.sleep(0.1)
    return n * 2

async def main():
    results = await asyncio.gather(*(fetch(i) for i in range(5)))
    print(results)

asyncio.run(main())
```
