---
title: "CP1: tokens, from letters to words"
group: "Part 1: From text to a result"
summary: Cut a program into words, numbers and symbols with one regular expression, remember where each one stands, and report errors with an arrow below the exact place.
---
## What you'll build

The first part of the real compiler, the **lexer**. It reads the letters of a program and finds the words in them:

```flint
let size = 42;   // the answer
print(size <= 7);
```

```text
$ python3 -m flint tokens first.fl
1:1	let	let
1:5	name	size
1:10	=	=
1:12	number	42
1:14	;	;
2:1	name	print
2:6	(	(
2:7	name	size
2:12	<=	<=
2:15	number	7
2:16	)	)
2:17	;	;
3:1	end
```

And it knows what to do with something it doesn't understand:

```flint
let price = 5;
print(price $ 2);
```

```text
$ python3 -m flint tokens price.fl
price.fl:2:13: unexpected character '$'
    print(price $ 2);
                ^
```

## What you'll learn

- What a token is
- Regular expressions with names
- To keep track of lines and columns
- What a good error message needs

## Step 1: why cut it into words?

You don't read `print(size <= 7)` as 17 letters. You see `print`, a bracket, `size`, "less or equal", 7, and a bracket. A compiler does the same, in a step of its own. The pieces are called **tokens**.

After this step, nobody has to think about spaces, line breaks and comments any more. That makes the next part, which is about meaning, much simpler.

A token has four parts:

```python
class Token(NamedTuple):
    kind: str  # "number", "name", "string", "end", or the keyword or symbol itself
    text: str
    line: int
    column: int
```

`NamedTuple` makes a small class with named fields whose values can't be changed. The `kind` is what the rest of the compiler looks at. For a number it is `"number"`, and the `text` says which one. For a symbol or a **keyword** (a word with a fixed meaning, such as `let`), the kind is the symbol or word itself. So later we can ask `token.kind == "let"`.

## Step 2: describe the tokens

A **regular expression** describes what a piece of text may look like. One pattern can describe all our tokens:

```python
KEYWORDS = {"let", "if", "else", "while", "fn", "return", "true", "false", "and", "or", "not"}

PATTERN = re.compile(
    r"""
    (?P<space>  [ \t\r\n]+ | //[^\n]* )
  | (?P<number> [0-9]+ )
  | (?P<name>   [A-Za-z_][A-Za-z0-9_]* )
  | (?P<string> "(?:[^"\\\n]|\\.)*" )
  | (?P<symbol> -> | == | != | <= | >= | [-+*/%<>=(){}\[\],;:] )
    """,
    re.VERBOSE,
)
```

| Part | Matches |
|---|---|
| `[0-9]+` | one or more digits |
| `[A-Za-z_][A-Za-z0-9_]*` | a letter or `_`, then any number of letters, digits and `_` |
| `//[^\n]*` | two slashes and everything up to the end of the line: a comment |
| `"(?:[^"\\\n]\|\\.)*"` | a quote, then normal characters or a backslash with any character, then a quote |
| `A \| B` | A, or else B |
| `(?P<name> ...)` | a group with a name, so that we can ask which part matched |

`re.VERBOSE` allows spaces and line breaks inside the pattern, which makes it readable.

> [!PITFALL]
> The order matters, because the first part that fits wins. `<=` has to stand before `<`. Otherwise `<=` would be read as two tokens, `<` and `=`.

Flint doesn't use all these keywords and symbols yet. The lexer is the one part that we write completely right away, because it is so short.

## Step 3: the loop

```python
def tokenize(source: str) -> list[Token]:
    tokens = []
    position, line, line_start = 0, 1, 0
    while position < len(source):
        column = position - line_start + 1
        match = PATTERN.match(source, position)
        if match is None:
            if source[position] == '"':
                raise FlintError("this text has no closing quote", line, column)
            raise FlintError(f"unexpected character {source[position]!r}", line, column)
        text = match[0]
        kind = match.lastgroup or ""
        if kind == "symbol" or text in KEYWORDS:
            kind = text
        if kind != "space":
            tokens.append(Token(kind, text, line, column))
        if "\n" in text:
            line += text.count("\n")
            line_start = position + text.rindex("\n") + 1
        position = match.end()
    tokens.append(Token("end", "", line, position - line_start + 1))
    return tokens
```

`PATTERN.match(source, position)` tries the pattern exactly at this position. There are only two results: something fits, or it is an error. `match.lastgroup` is the name of the group that fitted.

The rest is about places. `line` counts the line breaks, and `line_start` is the position of the first letter of the current line. So the column is the distance from there, plus 1, because people count from 1.

At the end comes one more token, `"end"`. It saves the next part from asking "is there anything left?" all the time.

## Step 4: errors that help

A good error message answers three questions: **what** is wrong, **where**, and what did you expect? Every part of our compiler will report errors in the same way, so this gets a file of its own:

```python
class FlintError(Exception):
    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message, self.line, self.column = message, line, column

    def show(self, name: str, source: str) -> str:
        """The message, the line, and an arrow below the exact place."""
        lines = source.split("\n")
        text = lines[self.line - 1] if self.line <= len(lines) else ""
        gap = "".join("\t" if c == "\t" else " " for c in text[: self.column - 1])
        return f"{name}:{self.line}:{self.column}: {self.message}\n    {text}\n    {gap}^"
```

An **exception** leaves all functions at once until somebody catches it. The lexer raises one, and doesn't care who shows it.

`show` prints the line itself, and an arrow below the place. The odd line with `gap` copies tabs from the line above, so that the arrow stands in the right column even if the line begins with a tab.

> [!TIP]
> Write `file:line:column: message` in exactly this form. Editors and terminals recognize it, and you can jump to the place with a click.

## Step 5: a program to start

A folder with a file `__main__.py` can be started with `python3 -m flint`. This one grows with every lesson:

```python
def main() -> int:
    commands = ["tokens"]
    parser = argparse.ArgumentParser(prog="flint", description="The Flint compiler.")
    parser.add_argument("command", choices=commands)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        source = args.file.read_text()
        run(args, source)
    except FlintError as error:
        sys.stdout.flush()
        print(error.show(str(args.file), source), file=sys.stderr)
        return 1
    return 0

def run(args: argparse.Namespace, source: str) -> None:
    if args.command == "tokens":
        for token in tokenize(source):
            print(f"{token.line}:{token.column}\t{token.kind}\t{token.text}")
        return
```

`argparse` reads the command line and explains it to the user if something is wrong. The errors go to `sys.stderr`, and the program ends with 1, so that scripts notice.

## Practice

**1.** How many tokens does `a<=b//c` have? Don't count the one for the end.

:::answer
Three: `a`, `<=` and `b`. After that comes a comment.
:::

**2.** What does the lexer say to `12abc`? Is that good?

:::answer
It gives two tokens, the number `12` and the name `abc`. The next part of the compiler will complain that it didn't expect a name there. A clearer message would be possible: add a part `(?P<bad> [0-9]+[A-Za-z_] )` before the number, and raise an error "a name can't begin with a digit".
:::

**3.** Add numbers in base 16, such as `0xFF`.

:::solution
The new form has to stand first, because `[0-9]+` would be content with the `0`:

```python
(?P<number> 0x[0-9A-Fa-f]+ | [0-9]+ )
```

In the next lesson, use `int(token.text, 16)` for a text that begins with `0x`. The 16 is the base.
:::

## Project solution

> [!PROJECT]
> Make a new folder for the compiler. Put these files into a folder `flint` inside it, and `test_flint.py` next to it. `python3 -m unittest` runs the tests:

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 2 tests in 0.000s

OK
```

:::solution flint/__init__.py, new
```python
"""Flint: a small language with a compiler."""
```
:::

:::solution flint/__main__.py, new
```python
"""python3 -m flint COMMAND FILE"""

import argparse
import sys
from pathlib import Path

from .errors import FlintError
from .lexer import tokenize


def main() -> int:
    commands = ["tokens"]
    parser = argparse.ArgumentParser(prog="flint", description="The Flint compiler.")
    parser.add_argument("command", choices=commands)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        source = args.file.read_text()
        run(args, source)
    except FlintError as error:
        sys.stdout.flush()
        print(error.show(str(args.file), source), file=sys.stderr)
        return 1
    return 0


def run(args: argparse.Namespace, source: str) -> None:
    if args.command == "tokens":
        for token in tokenize(source):
            print(f"{token.line}:{token.column}\t{token.kind}\t{token.text}")
        return


if __name__ == "__main__":
    sys.exit(main())
```
:::

:::solution flint/errors.py, new
```python
"""One kind of error for everything that is wrong with a program, with its place."""


class FlintError(Exception):
    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message, self.line, self.column = message, line, column

    def show(self, name: str, source: str) -> str:
        """The message, the line, and an arrow below the exact place."""
        lines = source.split("\n")
        text = lines[self.line - 1] if self.line <= len(lines) else ""
        gap = "".join("\t" if c == "\t" else " " for c in text[: self.column - 1])
        return f"{name}:{self.line}:{self.column}: {self.message}\n    {text}\n    {gap}^"
```
:::

:::solution flint/lexer.py, new
```python
"""Text in, tokens out."""

import re
from typing import NamedTuple

from .errors import FlintError

KEYWORDS = {"let", "if", "else", "while", "fn", "return", "true", "false", "and", "or", "not"}

PATTERN = re.compile(
    r"""
    (?P<space>  [ \t\r\n]+ | //[^\n]* )
  | (?P<number> [0-9]+ )
  | (?P<name>   [A-Za-z_][A-Za-z0-9_]* )
  | (?P<string> "(?:[^"\\\n]|\\.)*" )
  | (?P<symbol> -> | == | != | <= | >= | [-+*/%<>=(){}\[\],;:] )
    """,
    re.VERBOSE,
)


class Token(NamedTuple):
    kind: str  # "number", "name", "string", "end", or the keyword or symbol itself
    text: str
    line: int
    column: int


def tokenize(source: str) -> list[Token]:
    tokens = []
    position, line, line_start = 0, 1, 0
    while position < len(source):
        column = position - line_start + 1
        match = PATTERN.match(source, position)
        if match is None:
            if source[position] == '"':
                raise FlintError("this text has no closing quote", line, column)
            raise FlintError(f"unexpected character {source[position]!r}", line, column)
        text = match[0]
        kind = match.lastgroup or ""
        if kind == "symbol" or text in KEYWORDS:
            kind = text
        if kind != "space":
            tokens.append(Token(kind, text, line, column))
        if "\n" in text:
            line += text.count("\n")
            line_start = position + text.rindex("\n") + 1
        position = match.end()
    tokens.append(Token("end", "", line, position - line_start + 1))
    return tokens
```
:::

:::solution test_flint.py, new
```python
"""python3 -m unittest: run it in the folder that contains flint/"""

import unittest

from flint.errors import FlintError
from flint.lexer import tokenize

# Programs with a mistake that must be found before they run.
BAD = [
    ("print(3 $ 4);", "unexpected character '$'", 1, 9),
    ('print("abc);', "this text has no closing quote", 1, 7),
]


def analyse(source):
    """Everything that looks for mistakes."""
    tokenize(source)


class Tests(unittest.TestCase):
    def test_tokens(self):
        kinds = [(t.kind, t.text) for t in tokenize("let x1 = 42; // six * seven\nx1 <= 7")]
        want = [("let", "let"), ("name", "x1"), ("=", "="), ("number", "42"), (";", ";")]
        want += [("name", "x1"), ("<=", "<="), ("number", "7"), ("end", "")]
        self.assertEqual(kinds, want)
        self.assertEqual(
            [(t.line, t.column) for t in tokenize("a\n  b\n\nc")], [(1, 1), (2, 3), (4, 1), (4, 2)]
        )

    def test_mistakes_are_found(self):
        for source, message, line, column in BAD:
            with self.subTest(source=source[:60]), self.assertRaises(FlintError) as caught:
                analyse(source)
            error = caught.exception
            self.assertEqual((error.message, error.line, error.column), (message, line, column))


if __name__ == "__main__":
    unittest.main()
```
:::

`__init__.py` makes the folder a package, so that its files can import each other.

> [!CHALLENGE]
> The lexer stops at the first mistake. Let it collect all unknown characters and report them together. How do you make sure that one mistake doesn't lead to ten messages?

## Quick reference

| Need | How |
|---|---|
| Try a pattern at one place | `PATTERN.match(text, position)` |
| Which named group fitted? | `match.lastgroup` |
| The text that fitted | `match[0]` |
| Where did it end? | `match.end()` |
| Pattern over several lines | `re.compile(r"""...""", re.VERBOSE)` |
| Position to column | `position - line_start + 1` |

## Self-check

**Q1.** Why does each token remember its line and column?

:::answer
Most mistakes are found much later, by parts that never see the text. The token carries the place along, so that every message can point to it.
:::

**Q2.** Is `print` a keyword?

:::answer
No, it is a name like any other. Later, the compiler will know a function with that name. Keywords are only the words that change how a program is read.
:::

**Q3.** The lexer accepts `) + let 5 (`. Shouldn't it complain?

:::answer
No. All of these are correct words, only in a senseless order. Checking the order is the job of the next part, the parser.
:::
