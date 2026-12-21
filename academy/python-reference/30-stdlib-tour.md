---
title: Standard library tour
group: Standard library
summary: The batteries that ship with Python, grouped by job, with the one-line reason to reach for each before installing anything.
---
Python's standard library is huge. Before you `pip install` something, check this list: there is often a module already on your machine.

## Files, paths and the OS

| Module | Reach for it to… |
|---|---|
| [`pathlib`](/python-reference/pathlib-and-files) | build paths, list folders, read and write files |
| [`os`, `shutil`, `subprocess`](/python-reference/os-subprocess-shutil) | environment variables, copy/move/delete trees, run other programs |
| `glob` / `fnmatch` | match file names with wildcards |
| `tempfile` | create temporary files and folders safely |
| `zipfile` / `tarfile` / `gzip` | read and write archives |
| `filecmp` / `hashlib` | compare files, compute SHA-256 checksums |
| `platform` / `sys` | which OS, Python version, command-line args (`sys.argv`), exit codes |

## Text and data formats

| Module | Reach for it to… |
|---|---|
| [`json`, `csv`, `sqlite3`](/python-reference/json-csv-sqlite) | the three formats you'll use most |
| [`re`](/python-reference/regex) | regular expressions |
| `string` | constants like `ascii_letters`, `digits`, `punctuation` |
| `textwrap` | wrap, indent and dedent paragraphs |
| `difflib` | diffs and "did you mean" fuzzy matching (`get_close_matches`) |
| `tomllib` | read TOML (pyproject, config files) |
| `configparser` | read and write INI files |
| `html` / `xml.etree.ElementTree` | escape HTML, parse XML |
| `base64` / `binascii` | encode bytes as text |
| `unicodedata` | normalize accents, character names |

## Data structures and algorithms

| Module | Reach for it to… |
|---|---|
| [`collections`, `itertools`](/python-reference/collections-and-itertools) | Counter, defaultdict, deque, namedtuple, chaining, grouping, combinations |
| `functools` | caching, `partial`, `reduce`, `singledispatch` |
| `operator` | `itemgetter`, `attrgetter` for sort keys |
| `heapq` | priority queues, top-N |
| `bisect` | binary search in sorted lists |
| `dataclasses` / `enum` / `typing` | modelling data |
| `copy` | shallow and deep copies |

## Numbers and time

| Module | Reach for it to… |
|---|---|
| `math` / `cmath` | `sqrt`, `ceil`, `floor`, `isclose`, `prod`, `comb` |
| `decimal` / `fractions` | exact money maths (`Decimal("0.10")`) and fractions |
| `random` | games, sampling, shuffling (not for secrets) |
| `secrets` | passwords, tokens, anything security-related |
| `statistics` | mean, median, stdev, quantiles |
| [`datetime`, `zoneinfo`, `time`](/python-reference/datetime) | dates, time zones, timing code |

## Programs and tooling

| Module | Reach for it to… |
|---|---|
| [`argparse`, `logging`](/python-reference/argparse-and-logging) | command-line tools that log properly |
| `getpass` | read a password without echoing it |
| `shlex` | split and quote shell-style strings |
| `pprint` | pretty-print nested data |
| `timeit` / `cProfile` / `profiling` (3.15) | measure speed |
| `pdb` | the debugger (`breakpoint()`) |
| `unittest` / `doctest` | built-in testing (most people use [pytest](/python-reference/pytest)) |
| `venv` | virtual environments |
| `warnings` | deprecation messages |

## Networking and concurrency

| Module | Reach for it to… |
|---|---|
| [`urllib.request`, `http.server`](/python-reference/http-and-urllib) | fetch a URL, serve a folder (`python -m http.server`) |
| `socket` / `ssl` | low-level networking |
| `ipaddress` | parse and test IPs and subnets |
| `email` / `smtplib` | build and send mail |
| [`asyncio`](/python-reference/asyncio) | thousands of concurrent network tasks |
| `concurrent.futures` | thread or process pools in three lines |
| `threading` / `multiprocessing` / `queue` | lower-level concurrency |

## Command-line one-liners

```bash
python -m http.server 8000          # serve the current folder
python -m json.tool data.json       # pretty-print JSON
python -m venv .venv                # new virtual environment
python -m zipfile -l archive.zip    # list a zip
python -m timeit "sum(range(1000))" # micro-benchmark
python -m calendar 2027             # print a calendar
python -m uuid                      # a random UUID (3.12+)
python -m sqlite3 data.db           # SQLite shell (3.12+)
```

## Try it

```python
import secrets, string, statistics, textwrap, difflib

alphabet = string.ascii_letters + string.digits
print("".join(secrets.choice(alphabet) for _ in range(16)))
print(statistics.median([3, 1, 4, 1, 5, 9, 2]))
print(textwrap.fill("The standard library is large. " * 3, width=40))
print(difflib.get_close_matches("pyhton", ["python", "pytorch", "perl"]))
```
