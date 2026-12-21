---
title: How to build a command-line tool
group: How to
summary: From a script to an installable command: argparse, a main function, exit codes, stdin and stdout, colour, and a console-script entry point.
---
## 1. Start with a main function

```python
# src/wordcount/cli.py
import argparse
import sys
from collections import Counter
from pathlib import Path


def count_words(text: str) -> Counter[str]:
    words = (w.strip(".,!?;:\"'()").lower() for w in text.split())
    return Counter(w for w in words if w)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="wordcount", description="Show the most common words.")
    parser.add_argument("files", nargs="*", type=Path, help="files to read (default: stdin)")
    parser.add_argument("-n", "--top", type=int, default=10, help="how many words to show")
    args = parser.parse_args(argv)

    try:
        text = "".join(p.read_text(encoding="utf-8") for p in args.files) if args.files else sys.stdin.read()
    except OSError as e:
        print(f"wordcount: {e}", file=sys.stderr)
        return 1

    for word, n in count_words(text).most_common(args.top):
        print(f"{n:>6}  {word}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## 2. Follow the Unix conventions

- **Read stdin when no file is given**, so it works in pipes: `cat book.txt | wordcount -n 5`.
- **Results to stdout, errors to stderr**, so piping the output never captures error text.
- **Exit code 0 on success, non-zero on failure**, so shells, CI and `&&` can react.
- **`--help` that explains every option** (argparse writes it from your `help=` texts).
- **No surprise prompts**: a `--yes` flag for anything destructive, `--dry-run` to preview.

## 3. Make it installable

```toml
# pyproject.toml
[project]
name = "wordcount"
version = "0.1.0"
requires-python = ">=3.11"

[project.scripts]
wordcount = "wordcount.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

```bash
uv tool install .        # or: pipx install .   → `wordcount` works anywhere
uv run wordcount README.md -n 3   # while developing
```

The console script calls `main()` and uses its return value as the exit code.

## 4. Add polish (optional)

```python
from rich.console import Console
err = Console(stderr=True)
err.print("[bold red]error:[/] file not found")
```

Or rewrite the parser with **Typer** for subcommands and coloured help with less code (see [popular libraries](/python-reference/popular-libraries)).

## 5. Test it

```python
from wordcount.cli import main

def test_top_word(tmp_path, capsys):
    f = tmp_path / "t.txt"
    f.write_text("the cat and the hat", encoding="utf-8")
    assert main([str(f), "-n", "1"]) == 0
    assert capsys.readouterr().out.split() == ["2", "the"]

def test_missing_file(capsys):
    assert main(["nope.txt"]) == 1
    assert "wordcount:" in capsys.readouterr().err
```

The [Python projects track](/tracks/python-projects) builds a full CLI this way in P1.
