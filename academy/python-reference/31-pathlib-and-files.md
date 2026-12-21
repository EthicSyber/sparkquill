---
title: pathlib and files
group: Standard library
summary: Building paths, reading and writing text and bytes, walking folders, globbing, and file metadata with pathlib.
---
## Paths

```python
from pathlib import Path

home = Path.home()                    # /Users/ada
here = Path.cwd()
script_dir = Path(__file__).parent    # the folder this .py file lives in
p = home / "Documents" / "notes.txt"  # join with /

p.name        # 'notes.txt'
p.stem        # 'notes'
p.suffix      # '.txt'
p.parent      # /Users/ada/Documents
p.with_suffix(".md")
p.exists(), p.is_file(), p.is_dir()
p.resolve()   # absolute, with .. and symlinks resolved
p.relative_to(home)   # Documents/notes.txt
```

> [!TIP]
> Build paths from `Path(__file__).parent`, not from the current directory, so your script finds its data files no matter where it is run from.

## Reading and writing

```python
text = p.read_text(encoding="utf-8")
p.write_text("hello\n", encoding="utf-8")       # creates or overwrites
data = Path("logo.png").read_bytes()

with p.open("a", encoding="utf-8") as f:        # append
    f.write("another line\n")

with p.open(encoding="utf-8") as f:             # stream large files line by line
    for line in f:
        print(line.rstrip("\n"))
```

| Mode | Means |
|---|---|
| `"r"` | read (default) |
| `"w"` | write, truncating first |
| `"a"` | append |
| `"x"` | create, fail if it exists |
| `"b"` | binary, e.g. `"rb"` |

## Folders

```python
out = Path("output/reports")
out.mkdir(parents=True, exist_ok=True)   # like mkdir -p

for child in Path(".").iterdir():        # one level
    print(child)

list(Path(".").glob("*.py"))             # this folder
list(Path(".").rglob("*.log"))           # recursive
for dirpath, dirnames, filenames in Path(".").walk():   # 3.12+, like os.walk
    ...
```

## Deleting, renaming, copying

```python
p.rename(p.with_name("old-notes.txt"))
p.replace(target)              # rename, overwriting the target
p.unlink(missing_ok=True)      # delete a file
Path("empty_dir").rmdir()      # only if empty
import shutil
shutil.copy2(src, dst)         # copy with metadata
shutil.rmtree("build")         # delete a whole tree: careful
```

Python 3.14 adds `Path.copy()`, `Path.copy_into()`, `Path.move()` and `Path.move_into()`.

## Metadata

```python
st = p.stat()
st.st_size                     # bytes
from datetime import datetime
datetime.fromtimestamp(st.st_mtime)   # last modified
```

## Safer writes

Write to a temporary file, then replace, so a crash never leaves a half-written file:

```python
import os, tempfile

def atomic_write(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
```

## Try it

```python
from pathlib import Path
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ["a.txt", "b.log", "sub/c.txt"]:
        f = root / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(name * 3, encoding="utf-8")
    for f in sorted(root.rglob("*.txt")):
        print(f.relative_to(root), f.stat().st_size, "bytes")
```
