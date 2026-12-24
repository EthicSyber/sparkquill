---
title: "CP3: interpreter, run the tree"
group: "Part 1: From text to a result"
summary: Run a program directly from its tree, make the arithmetic behave exactly like a processor's, and get the second opinion that will test the compiler from now on.
---
## What you'll build

An **interpreter**: it runs a program without compiling it.

```flint
print(1 + 2 * 3);
print((1 + 2) * 3);
print(-7 / 2);
print(9223372036854775807 + 1);
print(3 < 4);
print(1 / (5 - 5));
```

```text
$ python3 -m flint run sums.fl
7
9
-3
-9223372036854775808
true
sums.fl:6:9: division by zero
    print(1 / (5 - 5));
            ^
```

## What you'll learn

- To walk a tree
- `match`, which looks at the form of a value
- What a processor does with numbers that are too large, and with division
- Why a compiler project wants an interpreter

## Step 1: walk the tree

What is the value of a node?

- A number: the number itself.
- `a + b`: find the value of `a`, find the value of `b`, and add them.

To find the value of `a`, ask the same question again. The function calls itself for each part, until only numbers are left:

```python
def value(self, node: n.Node) -> Any:
    match node:
        case n.Number(value) | n.Bool(value):
            return value
        case n.Unary("-", right):
            return wrap(-self.value(right))
        case n.Unary("not", right):
            return not self.value(right)
        case n.Binary(op, left, right):
            a, b = self.value(left), self.value(right)
            if op in ("/", "%") and b == 0:
                raise FlintError("division by zero", node.line, node.column)
            return calculate(op, a, b)
        case n.Call(name, args):
            return self.call(node, name, [self.value(arg) for arg in args])
    raise AssertionError(node)
```

`match` compares a value with several forms. `case n.Binary(op, left, right)` fits if the node is a `Binary`, and puts its three parts into three variables. `case n.Unary("-", right)` fits only if the operator is a minus.

The left side is always worked out before the right side. That sounds unimportant now, but it matters as soon as a part can print something or stop the program. A language should say what comes first, and all versions of our compiler must agree.

## Step 2: numbers of 64 bits

Python's numbers have no limit. The numbers of a processor do: a register has 64 bits. When a result doesn't fit, the upper part is lost, and the largest number plus 1 becomes the smallest one. Our compiled programs will do that, so the interpreter has to do the same:

```python
def wrap(value: int) -> int:
    """What is left of a number in 64 bits, with a sign."""
    return (value + 2**63) % 2**64 - 2**63
```

`% 2**64` keeps the lowest 64 bits. Adding and subtracting 2**63 moves the range, so that half of it is below zero.

> [!NOTE]
> That's a decision about the language, and there are others. Some languages stop the program, and some make numbers larger. The point is to decide, to write it down, and to test it.

## Step 3: division

What is `-7 / 2`? The exact answer is -3.5. Processors cut off the fraction, which gives -3. Python rounds down, which gives -4. For the remainder it's the same: a processor says -1, and Python says 1.

```python
def divide(a: int, b: int) -> int:
    """Whole division like the processor's: the rest is cut off, also below zero."""
    return abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)

def calculate(op: str, a: int, b: int) -> int:
    """One operation on two numbers. b isn't 0 for / and %."""
    match op:
        case "+":
            return wrap(a + b)
        case "-":
            return wrap(a - b)
        case "*":
            return wrap(a * b)
        case "/":
            return wrap(divide(a, b))
        case "%":
            return a - divide(a, b) * b
        case "==":
            return a == b
        case "!=":
            return a != b
        case "<":
            return a < b
        case "<=":
            return a <= b
        case ">":
            return a > b
        case ">=":
            return a >= b
    raise AssertionError(op)
```

So `divide` works with positive numbers and puts the sign back at the end. The remainder follows from it: what is missing from `divide(a, b) * b` to `a`.

Dividing by 0 has no answer. On x86-64 the processor would stop the program with a signal, and on ARM64 the result would be 0. We don't want either. It's an error with a clear message, and `node.line` tells where.

## Step 4: statements and functions

```python
def block(self, body: list[n.Node]) -> None:
    for node in body:
        self.statement(node)

def statement(self, node: n.Node) -> None:
    match node:
        case n.ExprStatement(value):
            self.value(value)

def call(self, node: n.Node, name: str, args: list[Any]) -> Any:
    match name:
        case "print":
            self.output.write(show(args[0]) + b"\n")
        case _:
            raise FlintError(f"there is no function {name!r}", node.line, node.column)

def show(value: Any) -> bytes:
    if isinstance(value, bool):
        return b"true" if value else b"false"
    return str(value).encode()
```

`print` is the only function so far. The output is written as bytes, not as text. That avoids any surprises with line breaks and special characters, and lets the tests collect it in memory.

> [!PITFALL]
> `isinstance(value, bool)` has to come first. In Python, `True` is also a number, and `str(True)` is `"True"`, with a capital T. Flint prints `true`.

## Step 5: why bother?

We want a compiler, so why write an interpreter? Because it is **simple**. There is one place for each rule of the language, and you can check it by reading. The compiler will be ten times as long, with registers, jumps and tricks.

From the next lesson on, each test program runs twice: once in the interpreter and once compiled. If the two disagree, one of them is wrong. In CP11 we'll let the computer invent thousands of programs for this, without knowing any right answers ourselves. Something that says what the right answer is, is called an **oracle**.

## Practice

**1.** What do `7 % -2`, `-7 % 2` and `-7 % -2` give in Flint?

:::solution
```flint
print(7 % -2);
print(-7 % 2);
print(-7 % -2);
```

```text
$ python3 -m flint run p1.fl
1
-1
-1
```

The remainder has the sign of the left number.
:::

**2.** What does `print(1 + true);` print? Should it?

:::answer
2, because Python counts `True` as 1. That's an accident of how the interpreter is written, not a decision about Flint. In CP5, a checker will find such mistakes before the program runs.
:::

**3.** Turn the interpreter into a calculator: read a line, work it out, print it, and go on after an error.

:::solution
```python
import sys

from flint.errors import FlintError
from flint.interpreter import interpret
from flint.parser import parse

while True:
    try:
        line = input("> ")
        interpret(parse(f"print({line});"), sys.stdout.buffer)
        sys.stdout.flush()
    except FlintError as error:
        print(error.message)
    except EOFError:
        break
```

Save it next to the folder `flint`. Ctrl+D ends it.
:::

## Project solution

> [!PROJECT]
> Add `interpreter.py`, and run the tests. They contain programs with their output from now on. Add at least three of your own.

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 4 tests in 0.002s

OK
```

:::solution flint/interpreter.py, new
```python
"""Run the tree directly. Slow, but simple: it says what a program should do."""

from typing import Any, BinaryIO

from . import nodes as n
from .errors import FlintError


def wrap(value: int) -> int:
    """What is left of a number in 64 bits, with a sign."""
    return (value + 2**63) % 2**64 - 2**63


def divide(a: int, b: int) -> int:
    """Whole division like the processor's: the rest is cut off, also below zero."""
    return abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)


def calculate(op: str, a: int, b: int) -> int:
    """One operation on two numbers. b isn't 0 for / and %."""
    match op:
        case "+":
            return wrap(a + b)
        case "-":
            return wrap(a - b)
        case "*":
            return wrap(a * b)
        case "/":
            return wrap(divide(a, b))
        case "%":
            return a - divide(a, b) * b
        case "==":
            return a == b
        case "!=":
            return a != b
        case "<":
            return a < b
        case "<=":
            return a <= b
        case ">":
            return a > b
        case ">=":
            return a >= b
    raise AssertionError(op)


class Interpreter:
    def __init__(self, program: n.Program, output: BinaryIO):
        self.program, self.output = program, output

    def run(self) -> None:
        self.block(self.program.body)

    def block(self, body: list[n.Node]) -> None:
        for node in body:
            self.statement(node)

    def statement(self, node: n.Node) -> None:
        match node:
            case n.ExprStatement(value):
                self.value(value)

    def value(self, node: n.Node) -> Any:
        match node:
            case n.Number(value) | n.Bool(value):
                return value
            case n.Unary("-", right):
                return wrap(-self.value(right))
            case n.Unary("not", right):
                return not self.value(right)
            case n.Binary(op, left, right):
                a, b = self.value(left), self.value(right)
                if op in ("/", "%") and b == 0:
                    raise FlintError("division by zero", node.line, node.column)
                return calculate(op, a, b)
            case n.Call(name, args):
                return self.call(node, name, [self.value(arg) for arg in args])
        raise AssertionError(node)

    def call(self, node: n.Node, name: str, args: list[Any]) -> Any:
        match name:
            case "print":
                self.output.write(show(args[0]) + b"\n")
            case _:
                raise FlintError(f"there is no function {name!r}", node.line, node.column)


def show(value: Any) -> bytes:
    if isinstance(value, bool):
        return b"true" if value else b"false"
    return str(value).encode()


def interpret(program: n.Program, output: BinaryIO) -> None:
    Interpreter(program, output).run()
```
:::

:::solution flint/__main__.py, what changes
The imports at the top:

```python
import argparse
import sys
from pathlib import Path
from .errors import FlintError
from .interpreter import interpret
from .lexer import tokenize
from .nodes import show
from .parser import parse
```

Replace `main`:

```python
def main() -> int:
    commands = ["tokens", "tree", "run"]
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
    elif args.command == "run":
        interpret(program, sys.stdout.buffer)
```
:::

:::solution test_flint.py, what changes
The imports at the top:

```python
import io
import unittest
from flint.errors import FlintError
from flint.interpreter import interpret
from flint.lexer import tokenize
from flint.nodes import show
from flint.parser import parse
```

Add to `class Tests`: `outcome`, `cases`, `test_interpreter`:

```python
    def outcome(self, run):
        """What a program printed, and why it stopped, if it did."""
        output = io.BytesIO()
        try:
            run(output)
        except FlintError as error:
            return output.getvalue().decode(), f"{error.message}, line {error.line}"
        return output.getvalue().decode(), ""

    def cases(self):
        for source, output in GOOD:
            yield source, (output, "")
        for source, output, why in STOPS:
            yield source, (output, why)

    def test_interpreter(self):
        for source, want in self.cases():
            with self.subTest(source=source):
                program = analyse(source)
                got = self.outcome(lambda output: interpret(program, output))
                self.assertEqual(got, want)
```

Add `GOOD`, `STOPS`:

```python
# Programs, and what they must print.
GOOD = [
    ("print(1 + 2 * 3); print((1 + 2) * 3);", "7\n9\n"),
    ("print(10 - 4 - 3); print(100 / 10 / 5);", "3\n2\n"),
    ("print(-7 / 2); print(-7 % 2); print(7 / -2);", "-3\n-1\n-3\n"),
    ("print(--5); print(-(2 + 3));", "5\n-5\n"),
    ("print(9223372036854775807 + 1);", "-9223372036854775808\n"),
    ("print(4294967296 * 4294967296 + 65536 * 65536 - 1);", "4294967295\n"),
]


# Programs that stop, and why.
STOPS = [
    ("print(1); print(5 / (2 - 2));", "1\n", "division by zero, line 1"),
]
```
:::

> [!CHALLENGE]
> Count how many nodes the interpreter visits, and print it at the end. Then add a step before it that replaces `1 + 2` by `3` in the tree. How many visits does it save? You've just written your first optimizer. A better one comes in CP9.

## Quick reference

| Need | How |
|---|---|
| Keep 64 bits, with a sign | `(value + 2**63) % 2**64 - 2**63` |
| Divide and cut off | `abs(a) // abs(b)`, then the sign |
| Look at the form of a node | `match node:` and `case Binary("+", left, right):` |
| Any other case | `case _:` |
| Write bytes | `sys.stdout.buffer.write(b"...")` |

## Self-check

**Q1.** Why does the interpreter wrap numbers, when Python could give the exact result?

:::answer
Because the compiled program can't. Both have to do the same, or the interpreter is no use as an oracle. And a program should give the same answer however you run it.
:::

**Q2.** Why is an interpreter slower than compiled code?

:::answer
For each operation it looks at a node, compares it with several forms, calls functions, and creates Python values. The processor does the operation itself in a billionth of a second, and all the rest is overhead.
:::

**Q3.** If the interpreter and the compiled program agree, is the result right?

:::answer
Probably, but it isn't certain. Both may have the same mistake, above all if one person wrote both with the same wrong idea. That's why some tests still have results that were worked out by hand.
:::
