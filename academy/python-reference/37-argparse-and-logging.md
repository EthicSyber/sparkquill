---
title: argparse and logging
group: Standard library
summary: Building command-line interfaces with arguments, options and subcommands, and logging to the console and files with levels and formats.
---
## argparse

```python
import argparse

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="organize", description="Sort files into folders by type.")
    parser.add_argument("folder", help="folder to organize")
    parser.add_argument("-n", "--dry-run", action="store_true", help="show what would happen")
    parser.add_argument("--min-size", type=int, default=0, metavar="BYTES")
    parser.add_argument("--mode", choices=["ext", "date"], default="ext")
    parser.add_argument("-v", "--verbose", action="count", default=0)
    args = parser.parse_args(argv)

    print(args.folder, args.dry_run, args.min_size, args.mode, args.verbose)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
```

```bash
python organize.py ~/Downloads -n --mode date -vv
python organize.py --help        # generated for you
```

| `add_argument` option | Does |
|---|---|
| `"name"` | required positional |
| `"-x", "--long"` | optional flag; `args.long` |
| `type=int` / `type=Path` | convert (and validate) |
| `default=` | value when missing |
| `required=True` | make an option mandatory |
| `action="store_true"` | on/off flag |
| `action="append"` | repeatable: `--tag a --tag b` |
| `action="count"` | `-vvv` → 3 |
| `nargs="+"` / `"*"` / `"?"` | one or more / any / optional value |
| `choices=[...]` | restrict values |

> [!TIP]
> Taking `argv=None` and returning an exit code makes `main` easy to test: `assert main(["--dry-run", "tmp"]) == 0`.

### Subcommands

```python
parser = argparse.ArgumentParser(prog="todo")
sub = parser.add_subparsers(dest="command", required=True)

add = sub.add_parser("add", help="add a task")
add.add_argument("title")
add.add_argument("--priority", type=int, default=3)

sub.add_parser("list", help="show tasks")

args = parser.parse_args(["add", "write docs", "--priority", "1"])
# Namespace(command='add', title='write docs', priority=1)
```

For bigger CLIs, the third-party [Typer](/python-reference/popular-libraries) builds this from type hints.

## logging

```python
import logging

log = logging.getLogger(__name__)          # one logger per module

def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )
    log.info("starting with %d files", 3)  # lazy %-formatting
    log.warning("disk %s%% full", 91)
    try:
        1 / 0
    except ZeroDivisionError:
        log.exception("maths failed")      # ERROR + the traceback
```

| Level | Use for |
|---|---|
| `DEBUG` | details while developing |
| `INFO` | normal milestones |
| `WARNING` | something odd, but it carried on (default threshold) |
| `ERROR` | an operation failed |
| `CRITICAL` | the program can't continue |

> [!PITFALL]
> Call `basicConfig` **once**, in your entry point, not in library modules. Libraries just call `logging.getLogger(__name__)` and log.

### Logging to a file too

```python
from logging.handlers import RotatingFileHandler

handler = RotatingFileHandler("app.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
logging.getLogger().addHandler(handler)
```

`print` is for the user's output; `logging` is for diagnostics. Send logs to stderr (the default) so they don't mix with output a user might pipe into another program.

## Try it

```python
import argparse, logging

parser = argparse.ArgumentParser(prog="greet")
parser.add_argument("name")
parser.add_argument("-t", "--times", type=int, default=1)
parser.add_argument("-v", "--verbose", action="store_true")
args = parser.parse_args(["Ada", "--times", "2", "-v"])

logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING,
                    format="%(levelname)s: %(message)s", force=True)
logging.debug("args = %s", args)
for _ in range(args.times):
    print(f"Hello, {args.name}!")
```
