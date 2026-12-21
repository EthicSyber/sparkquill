---
title: Functions and arguments
group: Language
summary: Defining functions, default and keyword arguments, *args and **kwargs, positional-only and keyword-only parameters, lambdas, closures and decorators.
---
## Defining and calling

```python
def greet(name: str, greeting: str = "Hello") -> str:
    """Return a greeting. The first string in a function is its docstring."""
    return f"{greeting}, {name}!"

greet("Ada")                       # positional
greet("Ada", greeting="Hi")        # keyword
greet(greeting="Hey", name="Ada")  # keywords in any order
```

A function without `return` returns `None`. Return several values as a tuple: `return low, high`, then `lo, hi = bounds(xs)`.

## Parameter kinds

```python
def f(pos_only, /, normal, *, kw_only):
    ...

f(1, 2, kw_only=3)          # ok
f(1, normal=2, kw_only=3)   # ok
# f(pos_only=1, ...)        # TypeError: positional-only
# f(1, 2, 3)                # TypeError: kw_only must be named
```

| Syntax | Meaning |
|---|---|
| `x` | positional or keyword |
| `x=default` | optional |
| `/` | everything before it is positional-only |
| `*` | everything after it is keyword-only |
| `*args` | extra positionals collected into a tuple |
| `**kwargs` | extra keywords collected into a dict |

```python
def log(level, *messages, sep=" ", **fields):
    print(level, sep.join(messages), fields)

log("INFO", "user", "logged in", user="ada", ip="10.0.0.5")
# INFO user logged in {'user': 'ada', 'ip': '10.0.0.5'}

args = ["WARN", "disk", "low"]
opts = {"sep": "-"}
log(*args, **opts)          # unpack a list and a dict into a call
```

> [!PITFALL]
> **Mutable defaults are created once**, when the function is defined, so every call shares the same list below. Use `bucket=None` and `if bucket is None: bucket = []`.

```python
def add(item, bucket=[]):      # one shared list for every call!
    bucket.append(item)
    return bucket

add(1), add(2)                 # ([1, 2], [1, 2]): surprise
```

## Scope: LEGB

Names are looked up **L**ocal → **E**nclosing function → **G**lobal (module) → **B**uilt-in. Assigning to a name inside a function makes it local unless you declare `global name` or `nonlocal name`. Prefer returning values over `global`.

## Functions are values

```python
def shout(s): return s.upper()
handlers = {"shout": shout, "quiet": str.lower}
handlers["shout"]("hi")                  # 'HI'
sorted(words, key=len)                   # pass a function
square = lambda x: x * x                 # small anonymous function
```

Use `lambda` only for short expressions passed to something else (`key=`, `map`). Give anything bigger a name with `def`.

## Closures

```python
def make_counter():
    count = 0
    def increment():
        nonlocal count
        count += 1
        return count
    return increment

c = make_counter()
c(), c(), c()      # 1, 2, 3
```

## Decorators

A decorator takes a function and returns a replacement. `@timer` above `def` means `f = timer(f)`.

```python
import functools, time

def timer(func):
    @functools.wraps(func)          # keep the name and docstring
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            print(f"{func.__name__} took {time.perf_counter() - start:.4f}s")
    return wrapper

@timer
def slow_sum(n):
    return sum(range(n))
```

Built-in decorators worth knowing: `@functools.cache` / `@functools.lru_cache(maxsize=128)` (memoize), `@property`, `@staticmethod`, `@classmethod`, `@dataclass`, `@contextlib.contextmanager`.

```python
from functools import cache

@cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

fib(200)   # instant, thanks to the cache
```

## Other handy `functools`

| Tool | Does |
|---|---|
| `partial(f, x=1)` | a new function with some arguments filled in |
| `reduce(f, it, start)` | fold a sequence into one value |
| `singledispatch` | choose an implementation by the first argument's type |
| `cached_property` | compute an attribute once per instance |

## Try it

```python
from functools import partial

def power(base, exp):
    return base ** exp

square = partial(power, exp=2)
cube = partial(power, exp=3)
print([square(n) for n in range(5)], cube(3))

def describe(*items, **options):
    return f"{len(items)} items, options={sorted(options)}"

print(describe("a", "b", color="red", size=2))
```
