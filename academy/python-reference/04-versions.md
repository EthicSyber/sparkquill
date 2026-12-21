---
title: Python versions
group: Start here
summary: Which Python to install, the yearly release cycle, and the features each version from 3.10 to 3.15 added, with how to check and pin your version.
---
## The release cycle

A new Python ships every **October** and gets about five years of support. Use the newest one that your libraries support; as of December 2026 that's usually **3.14 or 3.15**.

```bash
python3 --version            # or: py --version on Windows
uv python install 3.15       # install a specific version with uv
uv python pin 3.14           # write .python-version for this project
```

In `pyproject.toml`, `requires-python = ">=3.12"` says what your project supports.

## 3.15 (October 2026)

- **Lazy imports** (PEP 810): `lazy import json` delays loading a module until first use, for faster start-up.
- **`frozendict`** built in (PEP 814): an immutable, hashable dict.
- **`sentinel`** built in (PEP 661) for unique marker values.
- **Unpacking in comprehensions** (PEP 798): `[*row for row in rows]` flattens.
- **UTF-8 by default** (PEP 686): `open()` uses UTF-8 unless you say otherwise.
- A new statistical **profiler** package, and a faster experimental JIT.

## 3.14 (October 2025)

- **Template strings** (PEP 750): `t"Hello {name}"` gives a `Template` object that libraries can process safely (for HTML or SQL).
- **Deferred annotations** (PEP 649): type hints are evaluated lazily, so forward references just work.
- `except` without brackets for several types: `except ValueError, TypeError:`.
- The free-threaded (no-GIL) build is officially supported; `concurrent.interpreters` for multiple interpreters.
- `compression.zstd` in the standard library; coloured REPL and error output.

## 3.13 (October 2024)

- A much better **REPL**: multi-line editing, colour, history.
- Experimental **free-threaded** build and **JIT**.
- Better error messages ("Did you mean…?").

## 3.12 (October 2023)

- **Type parameter syntax**: `def first[T](xs: list[T]) -> T:` and `type Point = tuple[float, float]`.
- f-strings can nest quotes and contain anything: `f"{', '.join(names)}"`.
- `itertools.batched`, `Path.walk`.

## 3.11 and 3.10

- **3.11**: 10–60% faster, `tomllib`, exception groups and `except*`, `Self` type, much clearer tracebacks pointing at the exact expression.
- **3.10**: `match` statements, `X | Y` union types, parenthesised context managers.

> [!TIP]
> Code here avoids 3.14/3.15-only features unless the page says so, so it runs on 3.12 and newer.
