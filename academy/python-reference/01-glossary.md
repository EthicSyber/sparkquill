---
title: Python glossary
group: Start here
summary: The words you'll meet in Python, A to Z, in one plain sentence each, with links to the pages that go deeper.
---
Use your browser's find (Ctrl+F or ⌘F) to jump to a word.

## A–D

| Term | Meaning |
|---|---|
| **argument / parameter** | The value passed in a call / the name in the function definition. |
| **`*args` / `**kwargs`** | Collect extra positional / keyword arguments into a tuple / dict. See [functions](/python-reference/functions-and-arguments). |
| **async / await** | Syntax for cooperative concurrency with `asyncio`. See [asyncio](/python-reference/asyncio). |
| **attribute** | A name on an object: `user.name`, `path.suffix`. |
| **bytecode** | What CPython compiles your `.py` into (the `__pycache__/*.pyc` files). |
| **callable** | Anything you can call with `()`: functions, classes, objects with `__call__`. |
| **class** | A blueprint for objects. See [classes](/python-reference/classes-and-dataclasses). |
| **comprehension** | `[x * 2 for x in xs if x]`: build a list, dict or set in one expression. |
| **context manager** | An object used with `with` that sets up and cleans up (files, locks). |
| **CPython** | The standard Python interpreter, written in C. |
| **dataclass** | A class whose `__init__`, `__repr__` and `__eq__` are generated from annotated fields. |
| **decorator** | `@something` above a function or class that wraps or registers it. |
| **dict** | A key → value mapping: `{"a": 1}`. Keeps insertion order. |
| **docstring** | The string literal right under a `def` or `class`, shown by `help()`. |
| **duck typing** | "If it has the methods I need, I can use it", whatever its class. |
| **dunder** | "Double underscore" names like `__init__`, `__len__`: hooks Python calls for you. |

## E–I

| Term | Meaning |
|---|---|
| **EAFP** | "Easier to ask forgiveness than permission": try it and catch the exception, rather than checking first. |
| **exception** | An error object raised with `raise` and handled with `try`/`except`. |
| **f-string** | `f"{name} has {n:,} points"`: formatted string literal. |
| **frozendict / frozenset** | Immutable dict (3.15+) / set, usable as dict keys. |
| **GIL** | The global interpreter lock: one thread runs Python bytecode at a time in the default build. 3.13+ also ships an optional free-threaded build. |
| **generator** | A function with `yield` that produces values lazily. |
| **hashable** | Has a stable hash, so it can be a dict key or set member (`str`, `int`, `tuple` of hashables). |
| **immutable** | Can't change after creation: `str`, `int`, `tuple`, `frozenset`. |
| **import** | Load a module: `import json`, `from pathlib import Path`. |
| **indentation** | Python's block structure: 4 spaces per level, no braces. |
| **iterable / iterator** | Something you can loop over / the object that hands out items one at a time (`next()`). |

## J–P

| Term | Meaning |
|---|---|
| **JSON** | Text data format; `json.loads` / `json.dumps`. |
| **keyword argument** | `f(x=1)`: passed by name. |
| **lambda** | A one-expression anonymous function: `lambda x: x * 2`. |
| **list** | Ordered, mutable sequence: `[1, 2, 3]`. |
| **match** | Structural pattern matching (3.10+): `match command: case ["go", direction]: ...`. |
| **module / package** | A `.py` file / a folder of modules (with `__init__.py`). |
| **mutable** | Can change in place: `list`, `dict`, `set`, most objects. |
| **namespace** | A mapping of names to objects: each module, function call and class has one. |
| **None** | The "no value" object. Test with `is None`. |
| **PEP** | Python Enhancement Proposal; PEP 8 is the style guide. |
| **pip / PyPI** | The package installer / the Python Package Index it installs from. |
| **pyproject.toml** | The file that describes a project: name, version, dependencies, tools. |

## R–Z

| Term | Meaning |
|---|---|
| **REPL** | The interactive prompt (`python` or `python -i script.py`). |
| **self** | The instance a method was called on, passed explicitly as the first parameter. |
| **set** | Unordered collection of unique items: `{1, 2}`. |
| **slice** | `xs[start:stop:step]`. |
| **standard library (stdlib)** | The modules that ship with Python. See the [stdlib tour](/python-reference/stdlib-tour). |
| **traceback** | The error report: read it from the **bottom** up. |
| **truthy / falsy** | Falsy: `False`, `None`, `0`, `0.0`, `""`, empty containers. Everything else is truthy. |
| **tuple** | Ordered, immutable sequence: `(1, 2)`. |
| **type hint** | `def f(n: int) -> str:`: annotations checked by tools like mypy or pyright, not at run time. See [typing](/python-reference/typing). |
| **unpacking** | `a, b = pair`, `first, *rest = items`, `f(*args, **kwargs)`. |
| **uv** | A fast all-in-one tool for Python versions, virtual environments and packages. |
| **venv / virtual environment** | A per-project folder of installed packages. See [modules and environments](/python-reference/modules-packages-and-venv). |
| **walrus** | `:=` assigns inside an expression: `while (line := f.readline()):`. |
| **Zen of Python** | `import this`: the language's design principles. |
