---
title: "P0: Set up your workshop"
group: "Part 1: Everyday tools"
summary: Install Python and uv, set up VS Code, use the REPL, create a project, run and debug your first script, and save it with Git.
labs: [python-repl-basics]
---
## What you'll learn

- Install a current Python and **uv**, the fast project tool
- Set up VS Code for Python
- Use the REPL to try things out
- Create a project with its own virtual environment
- Run, debug and commit your first script

## Checklist

- [ ] `python3 --version` shows 3.12 or later
- [ ] `uv --version` works
- [ ] VS Code has the **Python** extension (by Microsoft)
- [ ] `git --version` works

## Install Python and uv

**macOS:** install uv first, then let it install Python:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.14
```

**Windows (PowerShell):**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
uv python install 3.14
```

**Linux:** your distribution's `python3` is fine to start; install uv with the same `curl` line as macOS.

> [!NOTE]
> You can also install Python from python.org or Homebrew. uv is recommended because it handles Python versions, virtual environments and packages with one tool, and it's very fast. See [modules, packages and venvs](/python-reference/modules-packages-and-venv) for the pip equivalents.

## The REPL

Type `python3` (Windows: `py`) to open the interactive prompt. It's the quickest way to test an idea.

```python
>>> 2 ** 100
1267650600228229401496703205376
>>> name = "Ada"
>>> f"Hello, {name}!"
'Hello, Ada!'
>>> help(str.split)       # docs for anything
>>> dir("")               # every method of str
>>> exit()
```

> [!TIP]
> Keep a REPL open beside your editor all the time. "Does `round(2.5)` give 2 or 3?" is a two-second question there (it's 2: Python rounds halves to even).

## Create a project

```bash
mkdir -p ~/Developer/python-projects && cd ~/Developer/python-projects
uv init toolbox
cd toolbox
uv run main.py            # creates .venv on first run, then prints a greeting
code .                    # open in VS Code
```

`uv init` creates `pyproject.toml` (project settings), `main.py`, `.python-version`, `README.md`, and a Git repository.

In VS Code, press **⌘⇧P** (Windows: Ctrl+Shift+P) → **Python: Select Interpreter** → pick the `.venv` one. Now the editor knows your packages.

## Your first script

Replace `main.py` with:

```python
from datetime import date


def days_until(target: date, today: date | None = None) -> int:
    today = today or date.today()
    return (target - today).days


def main() -> None:
    new_year = date(date.today().year + 1, 1, 1)
    print(f"{days_until(new_year)} days until {new_year:%d %B %Y}")


if __name__ == "__main__":
    main()
```

```bash
uv run main.py
```

The `if __name__ == "__main__":` line means "run `main()` only when this file is started directly", so other files can import `days_until` without side effects.

## Debug it

1. Click left of the line number on `return (target - today).days` to set a breakpoint.
2. Press **F5** and choose **Python File**.
3. Hover over `target` and `today` to see their values; use **F10** to step over and **F11** to step in.

Or add `breakpoint()` on any line and run in the terminal: you get the `pdb` prompt (`p name` prints, `n` next line, `c` continue, `q` quit).

## Add a package

```bash
uv add rich
```

```python
from rich import print
print("[bold green]It works![/]")
```

`uv add` records the dependency in `pyproject.toml` and pins exact versions in `uv.lock`. Commit both.

## Save your work

```bash
git add .
git commit -m "P0: first script"
```

`uv init` already added a `.gitignore` that skips `.venv/`. Never commit the virtual environment: anyone can recreate it with `uv sync`.

## Practice

**1.** In the REPL, find out what `"a,b,,c".split(",")` and `"  a  b ".split()` return, and why they differ.

:::answer
`['a', 'b', '', 'c']` and `['a', 'b']`. With a separator, every comma splits, so two in a row give an empty string. With no argument, `split()` splits on runs of whitespace and drops empty pieces. See [strings](/python-reference/strings-and-fstrings).
:::

**2.** Change `main.py` so it also prints how many days until your next birthday. Ask for the date with `input()`.

:::solution
```python
from datetime import date


def next_birthday(month: int, day: int, today: date) -> date:
    this_year = date(today.year, month, day)
    return this_year if this_year >= today else date(today.year + 1, month, day)


def main() -> None:
    today = date.today()
    text = input("Your birthday (MM-DD): ")
    month, day = (int(part) for part in text.split("-"))
    birthday = next_birthday(month, day, today)
    print(f"{(birthday - today).days} days until your birthday")


if __name__ == "__main__":
    main()
```
(29 February needs special care in non-leap years: try it, then handle the `ValueError`.)
:::

## Quick reference

| Task | Command |
|---|---|
| New project | `uv init name` |
| Run a script | `uv run file.py` |
| Add a package | `uv add name` (dev only: `uv add --dev name`) |
| Recreate the venv | `uv sync` |
| REPL inside the project | `uv run python` |
| Debug in the terminal | `breakpoint()` |
| Docs for anything | `help(obj)` in the REPL |

## Self-check

**Q1.** Why does each project get its own virtual environment?

:::answer
So each project can have its own package versions without conflicts, and so you can recreate the exact environment anywhere from `pyproject.toml` and `uv.lock`.
:::

**Q2.** What does `if __name__ == "__main__":` do?

:::answer
It runs the code below it only when the file is executed directly (`python main.py`), not when it is imported as a module.
:::
