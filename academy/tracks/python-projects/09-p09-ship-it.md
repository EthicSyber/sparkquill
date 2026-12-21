---
title: "P9: Ship it"
group: "Part 3: Building services"
summary: Turn one of your tools into a real package with tests, linting, type checks, CI on GitHub Actions, and a release on PyPI.
decks: [python]
labs: [python-repl-basics]
---
## What you'll build

You'll take **tidy**, the folder organizer from [P2](/tracks/python-projects/p02-file-organizer), and ship it the way real Python projects ship:

```text
$ uvx tidyfolder ~/Downloads          # anyone, anywhere, no install step
$ uv tool install tidyfolder          # or install the `tidy` command for good
```

Along the way it gets a proper layout, a test suite with coverage, a linter and formatter, strict type checking, continuous integration on every push, and a release pipeline that publishes to PyPI when you push a version tag, with no passwords stored anywhere.

## What you'll learn

- The `src/` layout, `__init__.py`, `__main__.py` and console scripts
- `pyproject.toml`: metadata, dependencies, dependency groups and tool settings
- pytest with fixtures, parametrize and coverage
- ruff for linting and formatting; mypy in strict mode
- GitHub Actions: a test matrix on every push, and a release on every tag
- Semantic versioning, a changelog, and trusted publishing to PyPI

## Step 1: the layout

```text
tidyfolder/
├── pyproject.toml
├── README.md
├── LICENSE
├── CHANGELOG.md
├── .github/workflows/
│   ├── ci.yml
│   └── release.yml
├── src/tidyfolder/
│   ├── __init__.py          # __version__ and a docstring
│   ├── __main__.py          # makes `python -m tidyfolder` work
│   └── cli.py               # your P2 code
└── tests/
    └── test_cli.py
```

```bash
uv init --package tidyfolder       # creates the src layout and pyproject for you
```

Then move your P2 `tidy.py` to `src/tidyfolder/cli.py`. The `src/` folder means tests import the *installed* package, exactly as users will, instead of whatever happens to be lying in the current folder. See [modules, packages and venvs](/python-reference/modules-packages-and-venv).

`__init__.py`:

```python
"""Sort a messy folder into tidy subfolders, safely and undoably."""

__version__ = "0.1.0"
```

`__main__.py`:

```python
from tidyfolder.cli import main

raise SystemExit(main())
```

> [!TIP]
> Check the name is free first: visit `https://pypi.org/project/<name>/`. "tidy" was taken long ago, so this lesson uses `tidyfolder` for the package and keeps `tidy` as the command name. Add your handle (`tidyfolder-ada`) if `tidyfolder` is gone by the time you get here.

## Step 2: pyproject.toml

One file describes the package, its dependencies, the command it installs, and how every tool should behave:

```toml
[project]
name = "tidyfolder"
version = "0.1.0"
description = "Sort a messy folder into tidy subfolders, with a dry run and undo."
readme = "README.md"
license = "MIT"
authors = [{ name = "Your Name" }]
requires-python = ">=3.12"
dependencies = []
classifiers = [
    "Programming Language :: Python :: 3",
    "Operating System :: OS Independent",
    "Environment :: Console",
    "Topic :: Utilities",
]

[project.urls]
Homepage = "https://github.com/you/tidyfolder"
Changelog = "https://github.com/you/tidyfolder/blob/main/CHANGELOG.md"

[project.scripts]
tidy = "tidyfolder.cli:main"

[dependency-groups]
dev = ["pytest>=8", "pytest-cov>=5", "ruff>=0.8", "mypy>=1.13"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q"

[tool.ruff]
line-length = 110
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP", "SIM", "RUF"]

[tool.mypy]
strict = true
files = ["src", "tests"]
```

- `[project.scripts]` creates the `tidy` command, which calls `main()` and uses its return value as the exit code.
- `[dependency-groups]` holds tools only developers need; `uv sync` installs them, users never get them.
- The `[tool.*]` tables configure pytest, ruff and mypy, so everyone (and CI) runs them the same way.

## Step 3: tests and coverage

Your P2 tests move to `tests/` and gain type hints (mypy is about to check them too). A parametrized test covers the categories, and one test runs the package as a module, the way users will:

```python
import subprocess
import sys
from pathlib import Path

import pytest

import tidyfolder
from tidyfolder.cli import LOG_NAME, category_for, main


def make(folder: Path, *names: str) -> None:
    for name in names:
        (folder / name).write_text(name, encoding="utf-8")


@pytest.mark.parametrize(
    ("name", "category"),
    [("a.PDF", "Documents"), ("b.heic", "Images"), ("c.tar", "Archives"), ("d.unknown", "Other")],
)
def test_category_for(name: str, category: str) -> None:
    assert category_for(Path(name)) == category


def test_dry_run_changes_nothing(tmp_path: Path) -> None:
    make(tmp_path, "a.pdf", "b.png")
    assert main([str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.pdf", "b.png"]


def test_apply_and_undo(tmp_path: Path) -> None:
    make(tmp_path, "a.pdf", "b.png", "c.weird")
    (tmp_path / "Documents").mkdir()
    make(tmp_path / "Documents", "a.pdf")
    assert main([str(tmp_path), "--apply"]) == 0
    assert (tmp_path / "Documents" / "a (1).pdf").read_text(encoding="utf-8") == "a.pdf"
    assert (tmp_path / LOG_NAME).exists()
    assert main([str(tmp_path), "--undo"]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["Documents", "a.pdf", "b.png", "c.weird"]


def test_missing_folder(tmp_path: Path) -> None:
    assert main([str(tmp_path / "nope")]) == 1


def test_runs_as_a_module() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "tidyfolder", "--help"], capture_output=True, text=True, check=True
    )
    assert "usage: tidy" in result.stdout
    assert tidyfolder.__version__.count(".") == 2
```

```bash
uv run pytest --cov=tidyfolder --cov-report=term-missing
```

Coverage shows which lines no test ran. 90% is healthy here; the misses are error branches (a missing log, a file that vanished during undo). Aim to test behaviour that matters, not to chase 100%. See [pytest](/python-reference/pytest).

## Step 4: ruff and mypy

```bash
uv run ruff check .            # lint: bugs, unused imports, outdated syntax
uv run ruff check . --fix      # fix what can be fixed automatically
uv run ruff format .           # format: one consistent style, no arguments
uv run mypy                    # type-check src and tests (strict, from pyproject)
```

On the P2 code, ruff's formatter changes two lines (a blank line after the module docstring, and two spaces before an inline comment), and the linter passes with the rule set above. `mypy --strict` passes on `cli.py` because P2 already had type hints, but flags every **untyped test function**: adding `tmp_path: Path` and `-> None` fixes them.

> [!NOTE]
> The `select` list turns on rule families: `E`/`W` style, `F` pyflakes (real bugs), `I` import sorting, `B` bugbear (likely bugs), `UP` modern syntax, `SIM` simplifications, `RUF` ruff's own. Start there and add more when you're comfortable.

## Step 5: continuous integration

`.github/workflows/ci.yml` runs every check on every push and pull request, on three operating systems and two Python versions:

```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, macos-latest, windows-latest]
        python: ["3.12", "3.14"]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v7
        with:
          python-version: ${{ matrix.python }}
      - run: uv sync --locked
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy
      - run: uv run pytest --cov=tidyfolder
```

Testing on Windows matters for a tool that moves files: path separators, case-insensitive names and locked files all differ. `uv sync --locked` fails if `uv.lock` is out of date, so CI always tests exactly the versions you locked.

## Step 6: versions and the changelog

Use **semantic versioning**, `MAJOR.MINOR.PATCH`:

| Change | Bump | Example |
|---|---|---|
| bug fix, nothing new | PATCH | 0.1.0 → 0.1.1 |
| new feature, nothing breaks | MINOR | 0.1.1 → 0.2.0 |
| something that used to work now doesn't | MAJOR | 0.2.0 → 1.0.0 |

Keep a `CHANGELOG.md` in the [Keep a Changelog](https://keepachangelog.com/) format (Added / Changed / Fixed sections per version), and update it in the same commit as the change. Before 1.0.0, anything may change; 1.0.0 is your promise of stability.

## Step 7: release with trusted publishing

**Trusted publishing** lets GitHub Actions publish to PyPI without any API token: PyPI trusts a specific workflow in a specific repository.

1. On pypi.org, go to **Your projects → Publishing → Add a new pending publisher**: project `tidyfolder`, owner and repository on GitHub, workflow `release.yml`, environment `pypi`.
2. In the GitHub repository, **Settings → Environments → New environment** `pypi` (optionally require your approval for each release).
3. Add `.github/workflows/release.yml`:

```yaml
name: Release
on:
  push:
    tags: ["v*.*.*"]

jobs:
  publish:
    runs-on: ubuntu-latest
    environment: pypi
    permissions:
      id-token: write          # lets the job prove to PyPI who it is
      contents: read
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v7
      - run: uv sync --locked
      - run: uv run pytest
      - name: Check the tag matches the version
        run: test "${GITHUB_REF_NAME#v}" = "$(uv version --short)"
      - run: uv build
      - run: uv publish
```

4. Release:

```bash
uv version --bump minor        # 0.1.0 → 0.2.0 in pyproject.toml
# update CHANGELOG.md and __version__, commit
git tag v0.2.0
git push origin main v0.2.0
```

The workflow tests, checks the tag matches `pyproject.toml`, builds the sdist and wheel, and publishes. A minute later `uvx tidyfolder` works for everyone. This is exactly how SparkQuill itself is released.

> [!WARNING]
> A version number on PyPI can never be reused, even if you delete the release. Test the package before tagging: `uv build`, then install the wheel into a throwaway environment and run the command (Step 8).

## Step 8: check the package before you tag

```bash
uv build
uv venv /tmp/try && uv pip install --python /tmp/try dist/*.whl
/tmp/try/bin/tidy --help
unzip -l dist/*.whl            # only your package and its metadata: no tests, no secrets
```

For `tidyfolder` 0.1.0 the wheel holds exactly `tidyfolder/__init__.py`, `__main__.py`, `cli.py` and the `.dist-info` metadata.

## Practice

**1.** A user reports that `tidy --undo` crashes when the log is corrupt. Which version do you release the fix as, if the current one is 0.3.2?

:::answer
0.3.3: a bug fix with no new features and nothing breaking is a PATCH release. Add a test that reproduces the crash first, then the fix, and a "Fixed" entry in the changelog.
:::

**2.** Why does the release workflow need `id-token: write`?

:::answer
Trusted publishing works by the job requesting a short-lived OpenID Connect token from GitHub that proves "this is workflow release.yml in repository X". PyPI checks it against the pending publisher you configured and issues a short-lived upload token. Without that permission the job can't request the identity token.
:::

## Project

> [!PROJECT]
> Ship your P2 organizer (or any tool from this track):
> 1. Move it into the src layout with `__init__.py`, `__main__.py` and a console script.
> 2. Fill in `pyproject.toml` with metadata, a dev dependency group, and pytest, ruff and mypy settings; add a `LICENSE` (MIT is a good default) and a `README.md` with an install line and an example.
> 3. Get `ruff check`, `ruff format --check`, `mypy` (strict) and `pytest` all passing, with coverage reported.
> 4. Add the CI workflow and push; make sure it's green on all three operating systems.
> 5. Set up trusted publishing, bump to 0.1.0, tag and release. Then run `uvx <your-package> --help` from another machine.

:::hint
If CI fails only on Windows, look for paths built with `/` in strings, files opened without `encoding="utf-8"`, and tests that compare paths as text. `Path` objects and `.as_posix()` in the log keep everything portable.
:::

Every file in Steps 1–4 is the real, checked code: with it, `ruff check`, `ruff format --check` and `mypy --strict` report no problems, 8 tests pass with 90% coverage, and `uv build` produces a wheel whose `tidy` command works when installed.

> [!CHALLENGE]
> Add a `pre-commit` hook that runs ruff before every commit, a `--version` flag that prints `tidyfolder.__version__`, and a badge for the CI status at the top of your README. Then publish a second release with a changelog entry, and watch it appear on PyPI.

## Quick reference

| Task | Command |
|---|---|
| New packaged project | `uv init --package name` |
| Install dev tools | `uv sync` (uses `[dependency-groups]`) |
| Test with coverage | `uv run pytest --cov=pkg --cov-report=term-missing` |
| Lint / fix / format | `uv run ruff check .` / `--fix` / `uv run ruff format .` |
| Type-check | `uv run mypy` |
| Bump the version | `uv version --bump patch` |
| Build | `uv build` |
| Publish (CI, trusted) | `uv publish` |
| Run without installing | `uvx package-name` |

## Self-check

**Q1.** Why does the src layout make tests more trustworthy?

:::answer
With `src/`, the package can only be imported after it's installed (uv installs it in editable mode), so tests exercise the package as users get it. In a flat layout, tests can accidentally import files from the working folder that wouldn't be in the published package.
:::

**Q2.** What's the advantage of trusted publishing over an API token stored as a GitHub secret?

:::answer
There's no long-lived secret to leak or rotate. Each release gets a short-lived token tied to one workflow in one repository, so a stolen token is useless minutes later, and forks or other workflows can't publish.
:::

**Q3.** Why run CI on Windows and macOS as well as Linux for a file tool?

:::answer
File systems differ: path separators, case sensitivity, reserved names, how moving a file that's open behaves, and default text encodings. A tool that passes only on Linux may corrupt or lose files elsewhere.
:::
