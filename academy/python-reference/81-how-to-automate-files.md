---
title: How to automate file chores
group: How to
summary: Recipes for renaming in bulk, sorting a downloads folder, finding duplicates, backing up to a zip, and cleaning old files, with a dry-run habit.
---
All recipes use [pathlib](/python-reference/pathlib-and-files) and print what they would do first.

> [!WARNING]
> Automations that move or delete files should **default to a dry run** and only act with an explicit flag. Test them on a copy of the folder first.

## Bulk rename with a pattern

```python
from pathlib import Path

def rename_photos(folder: Path, prefix: str, apply: bool = False) -> None:
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    for n, p in enumerate(files, start=1):
        target = p.with_name(f"{prefix}-{n:03d}{p.suffix.lower()}")
        print(f"{p.name} -> {target.name}")
        if apply and not target.exists():
            p.rename(target)
```

## Sort files into folders by type

```python
import shutil

KINDS = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"},
    "Documents": {".pdf", ".docx", ".txt", ".md", ".xlsx", ".csv"},
    "Archives": {".zip", ".tar", ".gz", ".7z"},
    "Installers": {".dmg", ".pkg", ".exe", ".msi"},
}

def organize(folder: Path, apply: bool = False) -> None:
    for p in folder.iterdir():
        if not p.is_file() or p.name.startswith("."):
            continue
        kind = next((k for k, exts in KINDS.items() if p.suffix.lower() in exts), "Other")
        dest = folder / kind / p.name
        print(f"{p.name} -> {kind}/")
        if apply:
            dest.parent.mkdir(exist_ok=True)
            shutil.move(p, dest)
```

The [P2 lesson](/tracks/python-projects/p02-file-organizer) turns this into a full tool with undo.

## Find duplicate files

```python
import hashlib
from collections import defaultdict

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def duplicates(folder: Path) -> list[list[Path]]:
    by_size = defaultdict(list)
    for p in folder.rglob("*"):
        if p.is_file():
            by_size[p.stat().st_size].append(p)
    by_hash = defaultdict(list)
    for same_size in by_size.values():
        if len(same_size) > 1:                 # only hash files that could match
            for p in same_size:
                by_hash[sha256(p)].append(p)
    return [group for group in by_hash.values() if len(group) > 1]
```

## Back up a folder to a dated zip

```python
from datetime import date

def backup(src: Path, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    base = dest_dir / f"{src.name}-{date.today():%Y-%m-%d}"
    return Path(shutil.make_archive(str(base), "zip", root_dir=src))
```

## Delete files older than N days

```python
import time

def clean_old(folder: Path, days: int, apply: bool = False) -> int:
    cutoff = time.time() - days * 86_400
    old = [p for p in folder.glob("*.log") if p.stat().st_mtime < cutoff]
    for p in old:
        print("delete", p.name)
        if apply:
            p.unlink()
    return len(old)
```

## Run it on a schedule

See [how to schedule a script](/python-reference/how-to-schedule-a-script).
