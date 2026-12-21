---
title: Exceptions and error handling
group: Language
summary: try/except/else/finally, raising and re-raising, custom exception classes, exception groups, context managers, and the built-in exceptions you will meet.
---
## The full shape

```python
try:
    value = int(text)
except ValueError as e:            # catch what you can handle
    print(f"not a number: {e}")
    value = 0
except (TypeError, KeyError):      # several types at once
    raise
else:                              # runs only if nothing was raised
    print("parsed", value)
finally:                           # always runs: cleanup
    print("done")
```

> [!PITFALL]
> A bare `except:` (or `except Exception:` with `pass`) hides bugs, including typos and Ctrl+C (bare `except` catches `KeyboardInterrupt`). Catch the narrowest type you expect, and let the rest crash loudly.

## Raising

```python
def withdraw(balance, amount):
    if amount > balance:
        raise ValueError(f"cannot withdraw {amount}, balance is {balance}")
    return balance - amount

try:
    load_config()
except FileNotFoundError as e:
    raise RuntimeError("config missing; run setup first") from e   # keeps the cause
```

`raise` alone inside `except` re-raises the current exception with its traceback.

## Custom exceptions

```python
class AppError(Exception):
    """Base class for this app's errors."""

class NotFound(AppError):
    def __init__(self, kind: str, key: str):
        super().__init__(f"{kind} {key!r} not found")
        self.kind, self.key = kind, key

try:
    raise NotFound("user", "ada")
except AppError as e:          # one except catches the whole family
    print(e)                   # user 'ada' not found
```

One base class per project, with subclasses per failure, is the pattern SparkQuill uses for its own `SparkQuillError`.

## Common built-in exceptions

| Exception | Typical cause |
|---|---|
| `ValueError` | right type, bad value: `int("abc")` |
| `TypeError` | wrong type: `"a" + 1` |
| `KeyError` / `IndexError` | missing dict key / list index out of range |
| `AttributeError` | `None.upper()` and friends |
| `FileNotFoundError` / `PermissionError` | file system (both are `OSError`) |
| `ZeroDivisionError` | `1 / 0` |
| `ImportError` / `ModuleNotFoundError` | missing package or wrong venv |
| `StopIteration` | an iterator is exhausted |
| `KeyboardInterrupt` | Ctrl+C (not an `Exception` subclass) |
| `TimeoutError` / `ConnectionError` | network |

## Context managers: cleanup you can't forget

```python
with open("notes.txt", encoding="utf-8") as f:   # closed even if an error happens
    text = f.read()

from contextlib import contextmanager, suppress

@contextmanager
def step(name):
    print(f"> {name}")
    try:
        yield
    finally:
        print(f"< {name}")

with suppress(FileNotFoundError):
    import os; os.remove("maybe.tmp")            # ignore one specific error
```

## Exception groups (3.11+)

Concurrent code can fail in several ways at once. `ExceptionGroup` bundles them and `except*` handles each kind:

```python
try:
    raise ExceptionGroup("batch failed", [ValueError("bad row"), OSError("disk")])
except* ValueError as eg:
    print("value errors:", eg.exceptions)
except* OSError as eg:
    print("os errors:", eg.exceptions)
```

`asyncio.TaskGroup` raises these; see [asyncio](/python-reference/asyncio).

## Add context with notes

```python
try:
    int("x")
except ValueError as e:
    e.add_note("while reading row 12 of prices.csv")
    raise
```

## EAFP vs LBYL

Python style is usually **EAFP** ("easier to ask forgiveness than permission"): try the operation and handle the failure, instead of checking first. `try: d[k] except KeyError` instead of `if k in d`. It avoids races (the file can vanish between the check and the open).

## Try it

```python
def parse_prices(lines):
    total, errors = 0.0, []
    for n, line in enumerate(lines, start=1):
        try:
            name, price = line.split(",")
            total += float(price)
        except ValueError as e:
            errors.append(f"line {n}: {e}")
    return total, errors

total, errors = parse_prices(["tea,3.50", "bun,abc", "book,9", "broken"])
print(total)
print(*errors, sep="\n")
```
