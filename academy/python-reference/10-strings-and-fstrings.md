---
title: Strings and f-strings
group: Language
summary: Creating, slicing, searching, splitting and formatting text, with every f-string format spec you will actually use.
---
## Creating strings

```python
single = 'it works'
double = "it's fine"
multi = """Spans
several lines"""
raw = r"C:\new\table"          # backslashes stay as typed (regex, Windows paths)
joined = "spark" + "quill"      # concatenation
line = "-" * 20                 # repetition
```

Strings are **immutable**: every method returns a new string. `s.upper()` does not change `s`.

## Indexing and slicing

```python
s = "SparkQuill"
s[0], s[-1]        # 'S', 'l'
s[0:5]             # 'Spark'   (stop is excluded)
s[5:]              # 'Quill'
s[::-1]            # 'lliuQkrapS'  reversed
len(s)             # 10
"Quill" in s       # True
```

## The methods you use every day

| Method | Does | Example → result |
|---|---|---|
| `strip()` / `lstrip()` / `rstrip()` | trim whitespace (or given chars) | `"  hi \n".strip()` → `'hi'` |
| `lower()` / `upper()` / `title()` / `casefold()` | change case | `"ß".casefold()` → `'ss'` |
| `split(sep=None, maxsplit=-1)` | break into a list | `"a,b,c".split(",")` → `['a', 'b', 'c']` |
| `splitlines()` | split on line endings | `"a\nb".splitlines()` → `['a', 'b']` |
| `sep.join(items)` | glue strings together | `", ".join(["a", "b"])` → `'a, b'` |
| `replace(old, new)` | substitute | `"a-b".replace("-", "+")` → `'a+b'` |
| `startswith()` / `endswith()` | prefix/suffix test (accepts a tuple) | `f.endswith((".png", ".jpg"))` |
| `find()` / `index()` | position, `-1` vs `ValueError` | `"abc".find("z")` → `-1` |
| `count(sub)` | occurrences | `"banana".count("a")` → `3` |
| `removeprefix()` / `removesuffix()` | drop a known prefix/suffix | `"v1.2".removeprefix("v")` → `'1.2'` |
| `partition(sep)` | split once into 3 parts | `"k=v".partition("=")` → `('k', '=', 'v')` |
| `isdigit()` / `isalpha()` / `isalnum()` / `isspace()` | character tests | `"42".isdigit()` → `True` |
| `zfill(n)` / `center(n)` / `ljust(n)` / `rjust(n)` | pad | `"7".zfill(3)` → `'007'` |

> [!PITFALL]
> `split()` with no argument splits on **any run of whitespace** and drops empty strings. `split(" ")` splits on each single space and keeps empties: `"a  b".split(" ")` is `['a', '', 'b']`.

## f-strings

```python
name, score, ratio = "Ada", 1234.5678, 0.4567
f"{name}"                 # 'Ada'
f"{name!r}"               # "'Ada'"   repr()
f"{score:.2f}"            # '1234.57'
f"{score:,.1f}"           # '1,234.6'
f"{ratio:.1%}"            # '45.7%'
f"{42:5d}|{42:<5d}|{42:^5d}|"   # '   42|42   | 42  |'
f"{7:03d}"                # '007'
f"{255:x} {255:b} {255:#x}"     # 'ff 11111111 0xff'
f"{name:>8}"              # '     Ada'
f"{name:*^9}"             # '***Ada***'
f"{score=}"               # 'score=1234.5678'   handy for debugging
width = 10
f"{name:>{width}}"        # nested: width from a variable
```

The format spec after `:` reads as `[fill][align][sign][width][,][.precision][type]`. Align is `<` left, `>` right, `^` centre. Types: `d` integer, `f` fixed, `e` scientific, `%` percent, `x`/`b`/`o` hex/binary/octal, `s` string.

Dates take `strftime` codes directly: `f"{now:%Y-%m-%d %H:%M}"`.

> [!TIP]
> Since Python 3.12 you can reuse the same quote type inside an f-string expression and split it across lines. In 3.14+, a **t-string** (`t"Hello {name}"`) builds a `Template` object instead of a `str`, so a library can escape the values safely (for example, for HTML or SQL).

## Bytes and encodings

```python
data = "café".encode("utf-8")   # b'caf\xc3\xa9'
text = data.decode("utf-8")     # 'café'
len("café"), len(data)          # 4, 5
```

Text is `str`, raw data is `bytes`. Encode on the way out (files, sockets), decode on the way in. Always name the encoding when you open text files: `open(p, encoding="utf-8")`. (UTF-8 is the default from 3.15, but being explicit costs nothing.)

## Try it

```python
log = "  2026-12-21 ERROR disk full on /dev/sda1  "
date, level, message = log.strip().split(maxsplit=2)
print(f"{date} | {level:<7} | {message.title()}")
print(f"{len(message)=}")
```

See also: [regular expressions](/python-reference/regex), [sequences and slicing](/python-reference/sequences).
