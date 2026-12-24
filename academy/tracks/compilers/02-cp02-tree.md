---
title: "CP2: tree, what belongs together"
group: "Part 1: From text to a result"
summary: Write a parser that turns tokens into a tree, get the order of operations right with a few lines, and give each mistake a clear message.
---
## What you'll build

The **parser**. It finds out what belongs together, and writes it down as a tree:

```flint
print(1 + 2 * 3);
```

```text
$ python3 -m flint tree sum.fl
Program
    ExprStatement
        Call print
            Binary +
                Number 1
                Binary *
                    Number 2
                    Number 3
```

`2 * 3` is one value, and the `+` adds 1 to it. The tree says so without any brackets. It also finds mistakes in the form of a program:

```flint
print(1 + 2;
```

```text
$ python3 -m flint tree bad.fl
bad.fl:1:12: expected ')', but found ';'
    print(1 + 2;
               ^
```

## What you'll learn

- What a syntax tree is
- To write a grammar down
- Recursive descent: one function for each rule
- Precedence: why `*` comes before `+`
- Data classes

## Step 1: a tree

In `1 + 2 * 3`, a list of tokens doesn't show what is multiplied with what. A **tree** does. Each **node** is one thing in the program, and the parts it is made of hang below it:

```text
        +                    *
       / \                  / \
      1   *                +   3
         / \              / \
        2   3            1   2

    1 + 2 * 3          (1 + 2) * 3
```

The brackets are gone. They were only there to say which tree is meant.

Each kind of node gets a small class:

```python
@dataclass
class Node:
    line: int = field(kw_only=True, default=0, compare=False)
    column: int = field(kw_only=True, default=0, compare=False)

# Expressions have a value.
@dataclass
class Number(Node):
    value: int

@dataclass
class Unary(Node):
    op: str
    right: Node

@dataclass
class Binary(Node):
    op: str
    left: Node
    right: Node

@dataclass
class Call(Node):
    name: str
    args: list[Node]

# Statements do something.
@dataclass
class ExprStatement(Node):
    value: Node

@dataclass
class Program(Node):
    body: list[Node]
```

`@dataclass` writes the boring parts of a class for you: a way to create it, to print it and to compare it. `Binary("+", Number(1), Number(2))` just works. Every node also has the place where it came from. `compare=False` means that two nodes are equal even if they stand in different places, which is handy for tests.

- An **expression** has a value: `5`, `a + b`, `f(3)`.
- A **statement** does something: `print(5);`.

## Step 2: the grammar

A **grammar** is a list of rules that say how a program may look. Here is ours so far:

```text
program     =  statement, any number of times
statement   =  expression ";"
expression  =  unary, then any number of: operator unary
unary       =  "-" unary   or   "not" expression   or   primary
primary     =  number   or   "true"   or   "false"
               or   "(" expression ")"
               or   name "(" expression "," expression ... ")"
```

`expression` contains `unary`, that contains `primary`, and that contains `expression` again. So brackets can be nested as deep as you like, with six short rules.

The plan for the parser: **one function for each rule**. If a rule mentions another one, the function calls the other function. This is called recursive descent. It is how the parsers of many large compilers work, because it is easy to follow and gives good error messages.

## Step 3: helpers

```python
def advance(self) -> Token:
    token = self.token
    self.position += 1
    return token

def accept(self, kind: str) -> Token | None:
    """Take the next token if it is of this kind."""
    return self.advance() if self.token.kind == kind else None

def expect(self, kind: str, what: str = "") -> Token:
    """Take the next token, which must be of this kind."""
    if self.token.kind != kind:
        raise self.error(f"expected {what or repr(kind)}, but found {self.found()}")
    return self.advance()
```

- `advance` takes the next token.
- `accept` takes it only if it is the right kind. Otherwise nothing happens, and the answer is `None`. Use it for things that may be there.
- `expect` is for things that **must** be there. If they aren't, it says what was expected and what was found.

With these, the first rules read almost like the grammar:

```python
def program(self) -> n.Program:
    body = []
    while self.token.kind != "end":
        body.append(self.statement())
    return n.Program(body)

def statement(self) -> n.Node:
    start = self.token
    node = n.ExprStatement(self.expression(), line=start.line, column=start.column)
    self.expect(";")
    return node
```

## Step 4: the smallest parts

```python
def primary(self) -> n.Node:
    token = self.token
    place = {"line": token.line, "column": token.column}
    if self.accept("number"):
        value = int(token.text) if len(token.text) < 30 else LARGEST + 1
        if value > LARGEST:
            raise FlintError("this number is too large", token.line, token.column)
        return n.Number(value, **place)
    if self.accept("true") or self.accept("false"):
        return n.Bool(token.kind == "true", **place)
    if self.accept("("):
        inner = self.expression()
        self.expect(")")
        return inner
    if self.accept("name"):
        if self.accept("("):
            return n.Call(token.text, self.values_until(")"), **place)
        raise FlintError(f"unknown name {token.text!r}", token.line, token.column)
    raise self.error(f"expected a value, but found {self.found()}")

def values_until(self, end: str) -> list[n.Node]:
    """Values with commas between them, up to the closing bracket."""
    values = []
    while self.token.kind != end:
        values.append(self.expression())
        if not self.accept(","):
            break
    self.expect(end)
    return values
```

Look at the case with `(`: it calls `expression`, expects a `)`, and returns what was inside. No node for the brackets is needed.

Numbers must fit into 64 bits with a sign, so the largest is 9223372036854775807. The check happens here, because the parser can still point at the number.

## Step 5: what comes first?

Now the interesting part. Every operator gets a **strength**. A stronger one holds its two sides together more tightly:

```python
# The later a level comes, the more tightly it holds its two sides together.
LEVELS = [
    ["==", "!="],
    ["<", "<=", ">", ">="],
    ["+", "-"],
    ["*", "/", "%"],
]

STRENGTH = {op: strength for strength, level in enumerate(LEVELS, 1) for op in level}
```

The function takes one number: the weakest operator that it may use.

```python
def expression(self, weakest: int = 1) -> n.Node:
    """An expression whose operators all have at least this strength."""
    self.go_deeper()
    left = self.unary()
    while STRENGTH.get(self.token.kind, 0) >= weakest:
        op = self.advance()
        right = self.expression(STRENGTH[op.kind] + 1)
        left = n.Binary(op.kind, left, right, line=op.line, column=op.column)
    self.depth -= 1
    return left
```

Follow `1 + 2 * 3`:

1. `expression()` reads 1, and sees `+`. That is allowed.
2. It calls itself for the right side, but only for operators **stronger** than `+`.
3. The inner call reads 2 and sees `*`, which is stronger. So it takes `2 * 3` as a whole and returns it.
4. The outer call gets that as its right side: `1 + (2 * 3)`.

And `8 - 4 - 2`: the inner call reads 4 and sees `-`. That isn't stronger than `-`, so it returns only the 4. The outer loop makes `8 - 4`, goes round once more, and makes `(8 - 4) - 2`. Exactly right: the `+ 1` is what makes equal operators go from left to right.

> [!TIP]
> This method is called precedence climbing. To add an operator, you add it to the table. The code stays the same.

## Step 6: not too deep

A program with 10,000 brackets inside each other would call `expression` 10,000 times inside itself, and Python would stop with its own error. A compiler must never fall over because of its input, so we count how deep we are, and stop with a normal message:

```python
def go_deeper(self) -> None:
    self.depth += 1
    if self.depth > 100:
        raise self.error("this is nested too deeply")
```

## Practice

**1.** Draw the tree for `-2 + 3 * (4 - 1)`, and check it with `python3 -m flint tree`.

:::solution
```flint
print(-2 + 3 * (4 - 1));
```

```text
$ python3 -m flint tree p1.fl
Program
    ExprStatement
        Call print
            Binary +
                Unary -
                    Number 2
                Binary *
                    Number 3
                    Binary -
                        Number 4
                        Number 1
```
:::

**2.** What happens if the `+ 1` in `expression` is left out?

:::answer
Then the inner call also takes operators of the same strength, and `8 - 4 - 2` becomes `8 - (4 - 2)`, which is 6 and not 2. For some operators that is what you want: "to the power of" usually goes from right to left.
:::

**3.** Add the operator `**`, to the power of, stronger than `*` and going from right to left.

:::solution
Add `\*\*` to the symbols in the lexer, before the single `*`, and `["**"]` as the last of the levels. Then change one line in `expression`:

```python
right = self.expression(STRENGTH[op.kind] + (op.kind != "**"))
```

`True` counts as 1 and `False` as 0. The interpreter and the code generator have to learn the operator too, in the next lessons.
:::

## Project solution

> [!PROJECT]
> Add `nodes.py` and `parser.py`, and change the others as shown. Then run the tests, and look at the trees of a few programs of your own.

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 3 tests in 0.001s

OK
```

:::solution flint/nodes.py, new
```python
"""The tree: one small class for each kind of thing in a program."""

from dataclasses import dataclass, field, fields


@dataclass
class Node:
    line: int = field(kw_only=True, default=0, compare=False)
    column: int = field(kw_only=True, default=0, compare=False)


# Expressions have a value.
@dataclass
class Number(Node):
    value: int


@dataclass
class Bool(Node):
    value: bool


@dataclass
class Unary(Node):
    op: str
    right: Node


@dataclass
class Binary(Node):
    op: str
    left: Node
    right: Node


@dataclass
class Call(Node):
    name: str
    args: list[Node]


# Statements do something.
@dataclass
class ExprStatement(Node):
    value: Node


@dataclass
class Program(Node):
    body: list[Node]


def show(value: object, gap: str = "") -> str:
    """A tree as text, with everything that belongs to a node written below it."""
    if isinstance(value, list):
        return "".join(show(item, gap) for item in value)
    if not isinstance(value, Node):
        return f"{gap}{value}\n"
    plain, inner = [], []
    for part in fields(value):
        if part.name not in ("line", "column", "type"):
            content = getattr(value, part.name)
            (inner if isinstance(content, Node | list) else plain).append(content)
    head = " ".join([type(value).__name__, *map(str, plain)])
    return f"{gap}{head}\n" + "".join(show(item, gap + "    ") for item in inner)
```
:::

:::solution flint/parser.py, new
```python
"""Tokens in, a tree out."""

from . import nodes as n
from .errors import FlintError
from .lexer import Token, tokenize

# The later a level comes, the more tightly it holds its two sides together.
LEVELS = [
    ["==", "!="],
    ["<", "<=", ">", ">="],
    ["+", "-"],
    ["*", "/", "%"],
]
STRENGTH = {op: strength for strength, level in enumerate(LEVELS, 1) for op in level}
LARGEST = 2**63 - 1


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens, self.position = tokens, 0
        self.depth = 0

    @property
    def token(self) -> Token:
        return self.tokens[self.position]

    def advance(self) -> Token:
        token = self.token
        self.position += 1
        return token

    def accept(self, kind: str) -> Token | None:
        """Take the next token if it is of this kind."""
        return self.advance() if self.token.kind == kind else None

    def expect(self, kind: str, what: str = "") -> Token:
        """Take the next token, which must be of this kind."""
        if self.token.kind != kind:
            raise self.error(f"expected {what or repr(kind)}, but found {self.found()}")
        return self.advance()

    def found(self) -> str:
        return "the end of the program" if self.token.kind == "end" else repr(self.token.text)

    def error(self, message: str) -> FlintError:
        return FlintError(message, self.token.line, self.token.column)

    # The whole program

    def program(self) -> n.Program:
        body = []
        while self.token.kind != "end":
            body.append(self.statement())
        return n.Program(body)

    # Statements

    def statement(self) -> n.Node:
        start = self.token
        node = n.ExprStatement(self.expression(), line=start.line, column=start.column)
        self.expect(";")
        return node

    # Expressions

    def expression(self, weakest: int = 1) -> n.Node:
        """An expression whose operators all have at least this strength."""
        self.go_deeper()
        left = self.unary()
        while STRENGTH.get(self.token.kind, 0) >= weakest:
            op = self.advance()
            right = self.expression(STRENGTH[op.kind] + 1)
            left = n.Binary(op.kind, left, right, line=op.line, column=op.column)
        self.depth -= 1
        return left

    def go_deeper(self) -> None:
        self.depth += 1
        if self.depth > 100:
            raise self.error("this is nested too deeply")

    def unary(self) -> n.Node:
        token = self.token
        if token.kind in ("-", "not"):
            self.advance()
            self.go_deeper()
            right = self.expression(STRENGTH["=="]) if token.kind == "not" else self.unary()
            self.depth -= 1
            return n.Unary(token.kind, right, line=token.line, column=token.column)
        return self.primary()

    def primary(self) -> n.Node:
        token = self.token
        place = {"line": token.line, "column": token.column}
        if self.accept("number"):
            value = int(token.text) if len(token.text) < 30 else LARGEST + 1
            if value > LARGEST:
                raise FlintError("this number is too large", token.line, token.column)
            return n.Number(value, **place)
        if self.accept("true") or self.accept("false"):
            return n.Bool(token.kind == "true", **place)
        if self.accept("("):
            inner = self.expression()
            self.expect(")")
            return inner
        if self.accept("name"):
            if self.accept("("):
                return n.Call(token.text, self.values_until(")"), **place)
            raise FlintError(f"unknown name {token.text!r}", token.line, token.column)
        raise self.error(f"expected a value, but found {self.found()}")

    def values_until(self, end: str) -> list[n.Node]:
        """Values with commas between them, up to the closing bracket."""
        values = []
        while self.token.kind != end:
            values.append(self.expression())
            if not self.accept(","):
                break
        self.expect(end)
        return values


def parse(source: str) -> n.Program:
    return Parser(tokenize(source)).program()
```
:::

:::solution flint/__main__.py, what changes
The imports at the top:

```python
import argparse
import sys
from pathlib import Path
from .errors import FlintError
from .lexer import tokenize
from .nodes import show
from .parser import parse
```

Replace `main`:

```python
def main() -> int:
    commands = ["tokens", "tree"]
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
```

Replace `run`:

```python
def run(args: argparse.Namespace, source: str) -> None:
    if args.command == "tokens":
        for token in tokenize(source):
            print(f"{token.line}:{token.column}\t{token.kind}\t{token.text}")
        return
    program = parse(source)
    if args.command == "tree":
        print(show(program))
```
:::

:::solution test_flint.py, what changes
The imports at the top:

```python
import unittest
from flint.errors import FlintError
from flint.lexer import tokenize
from flint.nodes import show
from flint.parser import parse
```

Add to `BAD`:

```python
("print(1 + );", "expected a value, but found ')'", 1, 11),
("print(1)\nprint(2);", "expected ';', but found 'print'", 2, 1),
("print((1);", "expected ')', but found ';'", 1, 10),
("print(9223372036854775808);", "this number is too large", 1, 7),
("print(" + "(" * 200, "this is nested too deeply", 1, 106),
```

Replace `analyse`:

```python
def analyse(source):
    """Everything that looks for mistakes."""
    program = parse(source)
    return program
```

Add to `class Tests`: `test_tree`:

```python
    def test_tree(self):
        self.assertEqual(parse("print(1 + 2 * 3);"), parse("print(1 + (2 * 3));"))
        self.assertEqual(parse("print(8 - 4 - 2);"), parse("print((8 - 4) - 2);"))
        self.assertNotEqual(parse("print(8 - 4 - 2);"), parse("print(8 - (4 - 2));"))
        self.assertIn("Binary *", show(parse("print(1 + 2 * 3);")))
```
:::

> [!CHALLENGE]
> Write a function that turns a tree back into a program, with as few brackets as possible. Then test it: a tree, turned into text and parsed again, must give the same tree.

## Quick reference

| Grammar | In the parser |
|---|---|
| A then B | call A, then call B |
| A or B | look at the next token, and decide |
| maybe A | `if self.accept(...)` |
| any number of A | `while` |
| must be there | `self.expect(...)` |
| binary operators | a table of strengths, and one loop |

## Self-check

**Q1.** Where are the brackets in the tree?

:::answer
Nowhere. They only decided which tree is built. After that, the form of the tree says the same.
:::

**Q2.** Which token does the parser look at to decide what to do?

:::answer
Only the next one. Flint is designed so that this is always enough: a `let` begins a new variable, a number begins an expression, and so on.
:::

**Q3.** `print(1)` without a `;` is followed by `print(2);` on the next line. Which place does the error point to?

:::answer
To the second `print`, because that is the token where something else was expected. That's a small weakness: the mistake is at the end of the line before. Some compilers remember the end of the last token and point there.
:::
