---
title: Modules, packages and virtual environments
group: Language
summary: Imports, __name__ == "__main__", package layout, virtual environments, pip and uv, pyproject.toml, and fixing ModuleNotFoundError.
---
## Modules and imports

Any `.py` file is a **module**. A folder of modules is a **package**.

```python
import json                       # whole module: json.loads(...)
from pathlib import Path          # one name
from collections import Counter as C   # rename
import numpy as np                # conventional alias
```

> [!PITFALL]
> Avoid `from module import *`: you can't tell where names came from and it can silently overwrite your own. And never name your file after a module you import (`random.py`, `json.py`, `requests.py`): your file shadows the real one.

## The main guard

```python
def main() -> None:
    print("running")

if __name__ == "__main__":   # true only when run directly, not when imported
    main()
```

## A project layout

```text
weather-cli/
├── pyproject.toml
├── README.md
├── src/
│   └── weather/
│       ├── __init__.py
│       ├── __main__.py      # lets you run: python -m weather
│       ├── api.py
│       └── cli.py
└── tests/
    └── test_api.py
```

Inside the package use absolute imports (`from weather.api import fetch`) or relative ones (`from .api import fetch`).

## Virtual environments

A venv is a private folder of packages for one project, so projects don't fight over versions.

```bash
python3 -m venv .venv                 # create
source .venv/bin/activate             # macOS/Linux  (Windows: .venv\Scripts\activate)
python -m pip install requests        # install into the venv
python -m pip freeze > requirements.txt
python -m pip install -r requirements.txt
deactivate
```

Always run pip as `python -m pip` so it installs into the Python you are actually using.

## uv: the fast modern workflow

[uv](https://docs.astral.sh/uv/) replaces pip, venv, pip-tools and pyenv with one fast tool.

```bash
uv init weather-cli          # new project with pyproject.toml
uv add requests rich         # add dependencies (creates .venv and uv.lock)
uv add --dev pytest ruff
uv run python -m weather     # run inside the project env, no activate needed
uv run pytest
uv python install 3.14       # install a Python version
uvx ruff check .             # run a tool without installing it
```

## pyproject.toml

```toml
[project]
name = "weather-cli"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["requests>=2.32", "rich>=13"]

[project.scripts]
weather = "weather.cli:main"     # installs a `weather` command

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

See [how to package a project](/python-reference/how-to-package-a-project) for building and publishing.

## Fixing ModuleNotFoundError

1. Is the venv active? `which python` (Windows: `where python`) should point into `.venv`.
2. Did you install into the same Python? Use `python -m pip install x`.
3. Is the import name different from the package name? `pip install beautifulsoup4` → `import bs4`; `pip install pillow` → `import PIL`; `pip install python-dateutil` → `import dateutil`.
4. Running a file inside a package? Use `python -m pkg.module` from the project root.
5. Did a file of yours shadow the module? Look for `requests.py` next to your script.

## Lazy imports (3.15+)

```python
lazy import pandas as pd     # loaded the first time pd is used, so start-up stays fast
```

Handy for CLI tools that import heavy libraries only for some commands.
