---
title: "P2: Downloads folder organizer"
group: "Part 1: Everyday tools"
summary: Sort a messy folder into tidy subfolders by file type or by month, safely, with a dry run, name-clash handling and a JSON undo log.
decks: [python]
labs: [python-functions, python-data-drills]
---
## What you'll build

`tidy`, a tool that cleans up a folder like `~/Downloads`:

```text
$ tidy ~/Downloads
would move  IMG_2041.HEIC         -> Images/
would move  notes.txt             -> Documents/notes (1).txt   (name taken)
would move  report-final.pdf      -> Documents/
would move  setup.dmg             -> Installers/
4 files would move. Run again with --apply to do it.

$ tidy ~/Downloads --apply
moved 4 files. Undo with: tidy ~/Downloads --undo

$ tidy ~/Downloads --undo
restored 4 files.
```

## What you'll learn

- `pathlib` for paths, listing and moving files
- Dicts that map categories to sets of extensions
- Designing a tool that is **safe by default**: dry run first, never overwrite, always undoable
- Writing and reading a JSON log
- Organizing by date with `datetime.fromtimestamp`

## Step 1: describe the categories as data

```python
CATEGORIES: dict[str, set[str]] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".svg"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".pages"},
    "Spreadsheets": {".xls", ".xlsx", ".csv", ".numbers"},
    "Archives": {".zip", ".tar", ".gz", ".tgz", ".7z", ".rar"},
    "Installers": {".dmg", ".pkg", ".exe", ".msi", ".deb", ".appimage"},
    "Audio": {".mp3", ".wav", ".m4a", ".flac"},
    "Video": {".mp4", ".mov", ".mkv", ".webm"},
    "Code": {".py", ".js", ".cs", ".html", ".css", ".json", ".sh"},
}

def category_for(path: Path) -> str:
    ext = path.suffix.lower()
    for name, extensions in CATEGORIES.items():
        if ext in extensions:
            return name
    return "Other"
```

Keeping the rules as **data** (a dict) instead of a long `if/elif` chain means adding a category is one line, and you could later load it from a JSON file. Sets make `ext in extensions` fast. `suffix.lower()` treats `.JPG` like `.jpg`.

> [!NOTE]
> The literal `{"Images": {".jpg"}}` builds a dict whose values are sets in one go. The type hint `dict[str, set[str]]` is optional documentation: Python doesn't check it when the program runs, but your editor and tools like mypy do.

## Step 2: plan before you move

Split the work into a **plan** (pure: decides what would happen) and **apply** (does it). That makes the dry run free and the planning code easy to test.

```python
from dataclasses import dataclass

@dataclass
class Move:
    source: Path
    target: Path

def plan(folder: Path, mode: str = "type") -> list[Move]:
    moves = []
    taken: set[Path] = set()
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.name.startswith(".") or path.name == LOG_NAME:
            continue
        subfolder = category_for(path) if mode == "type" else month_for(path)
        target = free_name(folder / subfolder / path.name, taken)
        taken.add(target)
        moves.append(Move(path, target))
    return moves
```

We skip folders (so the tool never moves the folders it created), hidden files like `.DS_Store`, and our own log.

## Step 3: never overwrite

If `Documents/notes.txt` already exists, a plain move would replace it, and the old file would be gone. Find a free name instead:

```python
def free_name(target: Path, taken: set[Path]) -> Path:
    candidate, n = target, 1
    while candidate.exists() or candidate in taken:
        candidate = target.with_name(f"{target.stem} ({n}){target.suffix}")
        n += 1
    return candidate
```

`taken` catches clashes **within** one run: two different files can't both be planned to `Documents/notes.txt`.

## Step 4: organize by month

```python
from datetime import datetime

def month_for(path: Path) -> str:
    modified = datetime.fromtimestamp(path.stat().st_mtime)
    return f"{modified:%Y-%m}"
```

See [dates and times](/python-reference/datetime) for the format codes.

## Step 5: apply, and remember how to undo

```python
import json, shutil

LOG_NAME = ".tidy-log.json"

def apply(folder: Path, moves: list[Move]) -> None:
    done = []
    for m in moves:
        m.target.parent.mkdir(exist_ok=True)
        shutil.move(m.source, m.target)
        done.append({"from": m.source.name, "to": str(m.target.relative_to(folder))})
    (folder / LOG_NAME).write_text(json.dumps(done, indent=2), encoding="utf-8")
```

The log stores paths **relative** to the folder, so it still works if you rename or move the whole folder. Undo reads it and moves everything back, newest first.

> [!PITFALL]
> If the program crashes halfway, the log isn't written and you can't undo the files already moved. The solution writes the log **after every move**, so it always matches the folder. Small habits like this are what "robust" means.

## Practice

**1.** Write `human_size(n_bytes)` that returns strings like `"512 B"`, `"1.5 KB"`, `"3.2 MB"`.

:::solution
```python
def human_size(n: float) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
```
:::

**2.** Print a summary like `Documents: 12 files (4.1 MB)` from a list of planned moves.

:::hint
A `Counter` counts files per category; a `defaultdict(int)` adds up sizes. See [collections](/python-reference/collections-and-itertools).
:::

:::solution
```python
from collections import Counter, defaultdict

def summary(moves):
    counts, sizes = Counter(), defaultdict(int)
    for m in moves:
        category = m.target.parent.name
        counts[category] += 1
        sizes[category] += m.source.stat().st_size
    for category, n in counts.most_common():
        print(f"{category}: {n} files ({human_size(sizes[category])})")
```
:::

## Project solution

> [!PROJECT]
> Build `tidy.py`:
> 1. `tidy FOLDER` shows the plan (a dry run) and changes nothing;
> 2. `--apply` moves the files, creating subfolders as needed, never overwriting;
> 3. `--by month` sorts into `YYYY-MM` folders instead of types;
> 4. `--undo` restores the last run from the log, then deletes the log and any subfolders left empty;
> 5. a missing folder gives a clear error and exit code 1.

:::hint
For undo, loop over `reversed(log)`, and only move a file back if its original name is free. Report the ones you had to skip.
:::

:::solution Project solution
```python
"""tidy: sort a messy folder into subfolders, safely and undoably."""
import argparse
import json
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

LOG_NAME = ".tidy-log.json"
CATEGORIES: dict[str, set[str]] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".svg"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".pages"},
    "Spreadsheets": {".xls", ".xlsx", ".csv", ".numbers"},
    "Archives": {".zip", ".tar", ".gz", ".tgz", ".7z", ".rar"},
    "Installers": {".dmg", ".pkg", ".exe", ".msi", ".deb", ".appimage"},
    "Audio": {".mp3", ".wav", ".m4a", ".flac"},
    "Video": {".mp4", ".mov", ".mkv", ".webm"},
    "Code": {".py", ".js", ".cs", ".html", ".css", ".json", ".sh"},
}


@dataclass
class Move:
    source: Path
    target: Path


def category_for(path: Path) -> str:
    ext = path.suffix.lower()
    for name, extensions in CATEGORIES.items():
        if ext in extensions:
            return name
    return "Other"


def month_for(path: Path) -> str:
    return f"{datetime.fromtimestamp(path.stat().st_mtime):%Y-%m}"


def free_name(target: Path, taken: set[Path]) -> Path:
    candidate, n = target, 1
    while candidate.exists() or candidate in taken:
        candidate = target.with_name(f"{target.stem} ({n}){target.suffix}")
        n += 1
    return candidate


def plan(folder: Path, mode: str = "type") -> list[Move]:
    moves: list[Move] = []
    taken: set[Path] = set()
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.name.startswith(".") or path.name == LOG_NAME:
            continue
        subfolder = category_for(path) if mode == "type" else month_for(path)
        target = free_name(folder / subfolder / path.name, taken)
        taken.add(target)
        moves.append(Move(path, target))
    return moves


def apply(folder: Path, moves: list[Move]) -> None:
    log_path = folder / LOG_NAME
    done: list[dict[str, str]] = []
    for m in moves:
        m.target.parent.mkdir(exist_ok=True)
        shutil.move(m.source, m.target)
        done.append({"from": m.source.name, "to": m.target.relative_to(folder).as_posix()})
        log_path.write_text(json.dumps(done, indent=2), encoding="utf-8")   # after every move


def undo(folder: Path) -> tuple[int, list[str]]:
    log_path = folder / LOG_NAME
    if not log_path.exists():
        return 0, ["nothing to undo (no log found)"]
    entries = json.loads(log_path.read_text(encoding="utf-8"))
    restored, problems = 0, []
    for entry in reversed(entries):
        current, original = folder / entry["to"], folder / entry["from"]
        if not current.exists():
            problems.append(f"missing: {entry['to']}")
        elif original.exists():
            problems.append(f"skipped {entry['to']}: {entry['from']} exists again")
        else:
            shutil.move(current, original)
            restored += 1
    log_path.unlink()
    for sub in {(folder / e["to"]).parent for e in entries}:
        if sub.is_dir() and not any(sub.iterdir()):
            sub.rmdir()
    return restored, problems


def describe(folder: Path, m: Move) -> str:
    target = m.target.relative_to(folder).as_posix()
    shown = f"{m.target.parent.name}/" if m.target.name == m.source.name else target
    note = "   (name taken)" if m.target.name != m.source.name else ""
    return f"{m.source.name:<22}-> {shown}{note}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tidy", description="Sort a folder into subfolders.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--by", choices=["type", "month"], default="type")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true", help="really move the files")
    group.add_argument("--undo", action="store_true", help="put back the last run")
    args = parser.parse_args(argv)

    folder = args.folder.expanduser()
    if not folder.is_dir():
        print(f"tidy: {folder} is not a folder", file=sys.stderr)
        return 1

    if args.undo:
        restored, problems = undo(folder)
        for p in problems:
            print(p, file=sys.stderr)
        print(f"restored {restored} files.")
        return 0

    moves = plan(folder, args.by)
    if not moves:
        print("nothing to tidy.")
        return 0
    if not args.apply:
        for m in moves:
            print("would move ", describe(folder, m))
        print(f"{len(moves)} files would move. Run again with --apply to do it.")
        return 0
    apply(folder, moves)
    print(f"moved {len(moves)} files. Undo with: tidy {args.folder} --undo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

`test_tidy.py`:

```python
from tidy import LOG_NAME, main


def make(folder, *names):
    for name in names:
        (folder / name).write_text(name, encoding="utf-8")


def test_dry_run_changes_nothing(tmp_path):
    make(tmp_path, "a.pdf", "b.png")
    assert main([str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.pdf", "b.png"]


def test_apply_and_undo(tmp_path):
    make(tmp_path, "a.pdf", "b.png", "c.weird")
    (tmp_path / "Documents").mkdir()
    make(tmp_path / "Documents", "a.pdf")                  # a clash
    assert main([str(tmp_path), "--apply"]) == 0
    assert (tmp_path / "Documents" / "a (1).pdf").read_text(encoding="utf-8") == "a.pdf"
    assert (tmp_path / "Images" / "b.png").exists()
    assert (tmp_path / "Other" / "c.weird").exists()
    assert (tmp_path / LOG_NAME).exists()

    assert main([str(tmp_path), "--undo"]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["Documents", "a.pdf", "b.png", "c.weird"]


def test_missing_folder(tmp_path):
    assert main([str(tmp_path / "nope")]) == 1
```
:::

> [!CHALLENGE]
> Load extra categories from `~/.config/tidy.json` and merge them over the defaults with `|`. Then run `tidy ~/Downloads --apply` every night with [a scheduler](/python-reference/how-to-schedule-a-script).

## Quick reference

| Need | Use |
|---|---|
| List a folder | `folder.iterdir()` / `folder.glob("*.pdf")` |
| Extension | `path.suffix.lower()` |
| Move safely | check `target.exists()`, then `shutil.move(src, dst)` |
| Create a folder | `path.mkdir(parents=True, exist_ok=True)` |
| Modified time | `datetime.fromtimestamp(path.stat().st_mtime)` |
| Save / load JSON | `json.dumps(obj, indent=2)` / `json.loads(text)` |
| Choose one flag of several | `parser.add_mutually_exclusive_group()` |

## Self-check

**Q1.** Why split the program into `plan` and `apply`?

:::answer
`plan` decides without touching anything, so the dry run is just "plan and print", and tests can check decisions without moving files. `apply` is small and only does what the plan says.
:::

**Q2.** What would go wrong without the `taken` set?

:::answer
Two files in one run could be planned to the same target, because neither target exists on disk yet during planning. For example, if `Documents/notes.txt` exists, `notes.txt` is renamed to `Documents/notes (1).txt`; a second file that is already called `notes (1).txt` would be planned to the same place, and its move would overwrite the first.
:::

**Q3.** Why are the paths in the log relative?

:::answer
So the undo still works after the whole folder is renamed or moved, and so the log doesn't leak your full home-folder path.
:::
