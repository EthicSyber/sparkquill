---
title: "CP5: variables, and mistakes found early"
group: "Part 2: A real language"
summary: Give values a name and a place on the stack, and write a checker that finds unknown names and wrong types before the program runs.
---
## What you'll build

Variables, and a **checker** that reads the whole program before anything happens:

```flint
let width = 6;
let area = width * 7;
print(area);
area = area - 2;
print(area > 40);
```

```text
$ python3 -m flint build box.fl -o box
$ ./box
42
false
```

```flint
let ready = 3 > 2;
print(1);
print(ready + 1);
```

```text
$ python3 -m flint run wrong.fl
wrong.fl:3:7: expected int, but this is bool
    print(ready + 1);
          ^
```

The 1 was **not** printed. The mistake was found before the program started.

## What you'll learn

- Where a variable lives while a program runs
- What a type is, and what it is good for
- To check a program without running it
- To pass on what one part has found out to the next

## Step 1: in the parser

Two new nodes: `Let` makes a variable, and `Assign` changes one.

```python
@dataclass
class Name(Node):
    name: str

# Statements do something.
@dataclass
class Let(Node):
    name: str
    value: Node

@dataclass
class Assign(Node):
    target: Name
    value: Node
```

The rule for statements grows. What about `area = ...`? The parser can't know that this is an assignment when it sees `area`, because `area > 40` begins in the same way. So it reads an expression first, and then looks for a `=`:

```python
def statement(self) -> n.Node:
    start = self.token
    place = {"line": start.line, "column": start.column}
    if self.accept("let"):
        name = self.expect("name", "the name of the variable").text
        self.expect("=")
        node: n.Node = n.Let(name, self.expression(), **place)
    else:
        value = self.expression()
        if self.accept("="):
            if not isinstance(value, n.Name):
                raise FlintError("only a variable can be changed", start.line, start.column)
            node = n.Assign(value, self.expression(), **place)
        else:
            node = n.ExprStatement(value, **place)
    self.expect(";")
    return node
```

The check in the middle rejects `1 = 2;` with a message that makes sense.

## Step 2: in the interpreter

A dictionary is enough:

```python
case n.Let(name, value) | n.Assign(n.Name(name), value):
    self.variables[name] = self.value(value)
case n.Name(name):
    return self.variables[name]
```

What if there is no such variable? The interpreter doesn't ask, because by then the checker has already looked.

## Step 3: a place for each variable

In the compiled program there is no dictionary, and there are no names. Each variable gets a **slot**: 8 bytes in the part of the stack that belongs to the function. The compiler counts the variables before it writes the first instruction, and gives them the numbers 0, 1, 2 and so on:

```python
def function(self, symbol: str, body: list[n.Node]) -> None:
    names = sorted(set(new_variables(body)))
    self.slots = {name: slot for slot, name in enumerate(names)}
    if len(names) > 500:
        raise FlintError("there can be at most 500 variables", body[0].line, body[0].column)
    self.target.enter(symbol, len(names))
    self.block(body)
    self.target.leave()

def new_variables(body: list[n.Node]) -> list[str]:
    """The names of all variables that are made in a function."""
    names = []
    for node in body:
        match node:
            case n.Let(name, _):
                names.append(name)
    return names
```

`sorted(set(...))` removes doubles and brings the names into a fixed order. Without a fixed order, the same program could give different assembly each time, and that makes mistakes hard to find.

`enter` makes the room, and `load` and `store` use it:

```python
def enter(self, name: str, slots: int) -> None:
    self.frame = 16 + (slots * 8 + 15) // 16 * 16
    name = self.symbol(name)
    self.out(f".globl {name}", ".p2align 2", f"{name}:")
    self.out(f"sub sp, sp, #{self.frame}", "stp x29, x30, [sp]", "mov x29, sp")

def load(self, slot: int) -> None:
    self.out(f"ldr x0, [x29, #{16 + slot * 8}]")

def store(self, slot: int) -> None:
    self.out(f"str x0, [x29, #{16 + slot * 8}]")
```

```text
x29 + 0     the caller's frame pointer, and the way back
x29 + 16    slot 0: area
x29 + 24    slot 1: width
```

`x29` is the **frame pointer**. It stays where it is while `sp` moves with every push, so the distance to each slot never changes. The odd formula rounds up to a multiple of 16.

:::details The same for x86-64
Here the slots are below the frame pointer `rbp`:

```python
def enter(self, name: str, slots: int) -> None:
    name = self.symbol(name)
    self.out(f".globl {name}", f"{name}:", "push rbp", "mov rbp, rsp")
    if slots:
        self.out(f"sub rsp, {(slots * 8 + 15) // 16 * 16}")

def load(self, slot: int) -> None:
    self.out(f"mov rax, [rbp - {slot * 8 + 8}]")

def store(self, slot: int) -> None:
    self.out(f"mov [rbp - {slot * 8 + 8}], rax")
```
:::

> [!NOTE]
> The names are gone in the finished program. That's why it's hard to find out what a program does from its machine code, and why debuggers need extra information.

## Step 4: types

A **type** says what kind of value something is, and so what you can do with it. Flint has two so far: `int` for numbers and `bool` for `true` and `false`.

In the finished program both are just 64 bits, and the processor would happily add them. Only the compiler can tell that `ready + 1` makes no sense. So the checker works out the type of every expression, again with a walk through the tree:

```python
def type_of(self, node: n.Node) -> str:
    match node:
        case n.Number():
            return "int"
        case n.Bool():
            return "bool"
        case n.Name(name):
            if name not in self.variables:
                raise self.fail(node, f"there is no variable {name!r} here")
            return self.variables[name]
        case n.Unary(op, right):
            kind = "int" if op == "-" else "bool"
            self.want(right, kind)
            return kind
        case n.Binary("==" | "!=", left, right):
            kind = self.value(left)
            if kind not in ("int", "bool"):
                raise self.fail(node, f"{kind} can't be compared")
            self.want(right, kind)
            return "bool"
        case n.Binary(op, left, right):
            self.want(left, "int")
            self.want(right, "int")
            return "bool" if op in ("<", "<=", ">", ">=") else "int"
        case n.Call(name, args):
            return self.call(node, name, args)
    raise AssertionError(node)
```

It looks like the interpreter once more, but this time the "value" of `3` is `"int"`. The type of a `+` is always `int`, and both of its sides must be `int` too. A comparison needs two `int` and gives a `bool`.

Two helpers do the rest:

```python
def want(self, node: n.Node, kind: str) -> None:
    got = self.expression(node)
    if got != kind:
        raise self.fail(node, f"expected {kind}, but this is {got}")

def value(self, node: n.Node) -> str:
    kind = self.expression(node)
    if kind == "nothing":
        raise self.fail(node, "this function returns nothing")
    return kind

def expression(self, node: n.Node) -> str:
    """The type of an expression. It is also written into the tree."""
    node.type = self.type_of(node)
    return node.type
```

- `want` is for places where only one type is allowed.
- `value` is for places where any type will do, as long as there is a value. `let a = print(1);` has none.
- `expression` writes the type into the node. That's how the code generator later knows whether to call `flint_print_int` or `flint_print_bool`.

You never write the type of a variable in Flint. `let ready = 3 > 2;` says enough. Finding out types by itself is called **type inference**.

## Step 5: names and calls

```python
def statement(self, node: n.Node) -> None:
    match node:
        case n.Let(name, value):
            kind = self.value(value)
            if name in self.variables:
                raise self.fail(node, f"there is already a variable {name!r}")
            self.variables[name] = kind
        case n.Assign(target, value):
            kind = self.value(target)
            self.want(value, kind)
        case n.ExprStatement(value):
            if not isinstance(value, n.Call):
                raise self.fail(value, "this value is never used")
            self.expression(value)

def call(self, node: n.Node, name: str, args: list[n.Node]) -> str:
    if name not in self.functions:
        raise self.fail(node, f"there is no function {name!r}")
    wanted, result = self.functions[name]
    if len(args) != len(wanted):
        raise self.fail(node, f"{name!r} takes {len(wanted)} inputs, not {len(args)}")
    for arg, kind in zip(args, wanted):
        if kind == "any":
            self.value(arg)
        else:
            self.want(arg, kind)
    return result
```

`self.variables` contains the names that exist **at this point**, with their types. So using a variable before its `let` is an error, even if the `let` comes a line later.

The table of functions has one entry for now. It says what goes in and what comes out:

```python
# The functions that every program can use: the types of their inputs, and of the result.
# "any" stands for every type that can be printed.
BUILT_IN = {
    "print": (["any"], "nothing"),
}
```

## Practice

**1.** Which of these are found by the checker, and which only when the program runs: `print(x);` without an `x`; `1 / 0`; `true < false`; `print(1 2);`?

:::answer
The checker finds the unknown `x`, and `true < false`, because `<` wants two `int`. `print(1 2);` doesn't even get that far: the parser rejects it. `1 / 0` stops the program when it runs. A checker could find it in this simple case, but not in `1 / (a - b)`.
:::

**2.** Should `let a = 1; let a = 2;` be an error?

:::answer
Flint says yes, because it's usually a mistake: you wanted to change `a`, or you forgot that it already exists. Other languages allow it and make a second variable. Both are possible. What matters is that the compiler and the interpreter agree.
:::

**3.** Add an operator `<>` that means the same as `!=`. How many files have to change?

:::solution
Only the lexer and the parser. Add `<>` to the symbols, before `<`. In `expression`, right after `op = self.advance()`:

```python
if op.kind == "<>":
    op = op._replace(kind="!=")
```

and give it a strength next to `!=`. Everything after the parser sees only `!=`. A second way to write something that exists already is called **syntactic sugar**, and it should disappear as early as possible.
:::

## Project solution

> [!PROJECT]
> Add the checker, and variables in all other parts. When the tests pass, make ten mistakes on purpose, and judge the messages: would you have understood them on your first day?

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 5 tests in 0.546s

OK
```

:::solution flint/checker.py, new
```python
"""Find mistakes before the program runs: unknown names, wrong types, missing returns."""

from . import nodes as n
from .errors import FlintError

# The functions that every program can use: the types of their inputs, and of the result.
# "any" stands for every type that can be printed.
BUILT_IN = {
    "print": (["any"], "nothing"),
}


class Checker:
    def __init__(self, program: n.Program):
        self.program = program
        self.functions = dict(BUILT_IN)
        self.variables: dict[str, str] = {}  # the names that exist right now, and their types

    def fail(self, node: n.Node, message: str) -> FlintError:
        return FlintError(message, node.line, node.column)

    def check(self) -> None:
        self.block(self.program.body)

    # Statements

    def block(self, body: list[n.Node]) -> None:
        for node in body:
            self.statement(node)

    def statement(self, node: n.Node) -> None:
        match node:
            case n.Let(name, value):
                kind = self.value(value)
                if name in self.variables:
                    raise self.fail(node, f"there is already a variable {name!r}")
                self.variables[name] = kind
            case n.Assign(target, value):
                kind = self.value(target)
                self.want(value, kind)
            case n.ExprStatement(value):
                if not isinstance(value, n.Call):
                    raise self.fail(value, "this value is never used")
                self.expression(value)

    # Expressions

    def want(self, node: n.Node, kind: str) -> None:
        got = self.expression(node)
        if got != kind:
            raise self.fail(node, f"expected {kind}, but this is {got}")

    def value(self, node: n.Node) -> str:
        kind = self.expression(node)
        if kind == "nothing":
            raise self.fail(node, "this function returns nothing")
        return kind

    def expression(self, node: n.Node) -> str:
        """The type of an expression. It is also written into the tree."""
        node.type = self.type_of(node)
        return node.type

    def type_of(self, node: n.Node) -> str:
        match node:
            case n.Number():
                return "int"
            case n.Bool():
                return "bool"
            case n.Name(name):
                if name not in self.variables:
                    raise self.fail(node, f"there is no variable {name!r} here")
                return self.variables[name]
            case n.Unary(op, right):
                kind = "int" if op == "-" else "bool"
                self.want(right, kind)
                return kind
            case n.Binary("==" | "!=", left, right):
                kind = self.value(left)
                if kind not in ("int", "bool"):
                    raise self.fail(node, f"{kind} can't be compared")
                self.want(right, kind)
                return "bool"
            case n.Binary(op, left, right):
                self.want(left, "int")
                self.want(right, "int")
                return "bool" if op in ("<", "<=", ">", ">=") else "int"
            case n.Call(name, args):
                return self.call(node, name, args)
        raise AssertionError(node)

    def call(self, node: n.Node, name: str, args: list[n.Node]) -> str:
        if name not in self.functions:
            raise self.fail(node, f"there is no function {name!r}")
        wanted, result = self.functions[name]
        if len(args) != len(wanted):
            raise self.fail(node, f"{name!r} takes {len(wanted)} inputs, not {len(args)}")
        for arg, kind in zip(args, wanted):
            if kind == "any":
                self.value(arg)
            else:
                self.want(arg, kind)
        return result


def check(program: n.Program) -> None:
    Checker(program).check()
```
:::

:::solution flint/__main__.py, what changes
The imports at the top:

```python
import argparse
import sys
from pathlib import Path
from .checker import check
from .driver import build, compile_source
from .errors import FlintError
from .interpreter import interpret
from .lexer import tokenize
from .nodes import show
from .parser import parse
```

Replace `run`:

```python
def run(args: argparse.Namespace, source: str) -> None:
    if args.command == "tokens":
        for token in tokenize(source):
            print(f"{token.line}:{token.column}\t{token.kind}\t{token.text}")
        return
    program = parse(source)
    check(program)
    if args.command == "tree":
        print(show(program))
    elif args.command == "run":
        interpret(program, sys.stdout.buffer)
    elif args.command == "asm":
        print(compile_source(source, args.target), end="")
    elif args.command == "build":
        build(source, args.output or args.file.with_suffix(""))
```
:::

:::solution flint/codegen.py, what changes
The imports at the top:

```python
from . import nodes as n
from .errors import FlintError
from .targets import Target
```

Replace in `class CodeGenerator`: `__init__`, `function`, `statement`, `value`, `call`:

```python
    def __init__(self, program: n.Program, target: Target):
        self.program, self.target = program, target
        self.slots: dict[str, int] = {}  # where each variable of this function lives

    def function(self, symbol: str, body: list[n.Node]) -> None:
        names = sorted(set(new_variables(body)))
        self.slots = {name: slot for slot, name in enumerate(names)}
        if len(names) > 500:
            raise FlintError("there can be at most 500 variables", body[0].line, body[0].column)
        self.target.enter(symbol, len(names))
        self.block(body)
        self.target.leave()

    def statement(self, node: n.Node) -> None:
        t = self.target
        match node:
            case n.Let(name, value) | n.Assign(n.Name(name), value):
                self.value(value)
                t.store(self.slots[name])
            case n.ExprStatement(value):
                self.value(value)

    def value(self, node: n.Node) -> None:
        """Write code that leaves the value in the first register."""
        t = self.target
        match node:
            case n.Number(value) | n.Bool(value):
                t.number(int(value))
            case n.Name(name):
                t.load(self.slots[name])
            case n.Unary(op, right):
                self.value(right)
                t.negate() if op == "-" else t.invert()
            case n.Binary(op, left, right):
                self.value(left)
                t.push()
                self.value(right)
                t.binary(op, node.line)
            case n.Call(name, args):
                self.call(node, name, args)

    def call(self, node: n.Node, name: str, args: list[n.Node]) -> None:
        t = self.target
        for arg in args:
            self.value(arg)
            t.push()
        for i in reversed(range(len(args))):
            t.pop(i)
        match name:
            case "print":
                t.call("flint_print_" + args[0].type)
```

Add `new_variables`:

```python
def new_variables(body: list[n.Node]) -> list[str]:
    """The names of all variables that are made in a function."""
    names = []
    for node in body:
        match node:
            case n.Let(name, _):
                names.append(name)
    return names
```
:::

:::solution flint/driver.py, what changes
The imports at the top:

```python
import subprocess
import tempfile
from pathlib import Path
from .checker import check
from .codegen import generate
from .parser import parse
from .targets import pick_target
```

Replace `compile_source`:

```python
def compile_source(source: str, target: str = "") -> str:
    """The assembly of a program."""
    program = parse(source)
    check(program)
    return generate(program, pick_target(target))
```
:::

:::solution flint/interpreter.py, what changes
Replace in `class Interpreter`: `__init__`, `statement`, `value`:

```python
    def __init__(self, program: n.Program, output: BinaryIO):
        self.program, self.output = program, output
        self.variables: dict[str, Any] = {}

    def statement(self, node: n.Node) -> None:
        match node:
            case n.Let(name, value) | n.Assign(n.Name(name), value):
                self.variables[name] = self.value(value)
            case n.ExprStatement(value):
                self.value(value)

    def value(self, node: n.Node) -> Any:
        match node:
            case n.Number(value) | n.Bool(value):
                return value
            case n.Name(name):
                return self.variables[name]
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
:::

:::solution flint/nodes.py, what changes
Replace `Node`:

```python
@dataclass
class Node:
    line: int = field(kw_only=True, default=0, compare=False)
    column: int = field(kw_only=True, default=0, compare=False)
    type: str = field(kw_only=True, default="", compare=False)  # filled in by the checker
```

Replace `ExprStatement`:

```python
@dataclass
class ExprStatement(Node):
    value: Node
```

Add `Name`, `Let`, `Assign`:

```python
@dataclass
class Name(Node):
    name: str


# Statements do something.
@dataclass
class Let(Node):
    name: str
    value: Node


@dataclass
class Assign(Node):
    target: Name
    value: Node
```
:::

:::solution flint/parser.py, what changes
Replace in `class Parser`: `statement`, `primary`:

```python
    def statement(self) -> n.Node:
        start = self.token
        place = {"line": start.line, "column": start.column}
        if self.accept("let"):
            name = self.expect("name", "the name of the variable").text
            self.expect("=")
            node: n.Node = n.Let(name, self.expression(), **place)
        else:
            value = self.expression()
            if self.accept("="):
                if not isinstance(value, n.Name):
                    raise FlintError("only a variable can be changed", start.line, start.column)
                node = n.Assign(value, self.expression(), **place)
            else:
                node = n.ExprStatement(value, **place)
        self.expect(";")
        return node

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
            return n.Name(token.text, **place)
        raise self.error(f"expected a value, but found {self.found()}")
```
:::

:::solution flint/runtime.c, the whole file
```c
// runtime.c - the small part of every program that isn't made by the compiler
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>


void flint_main(void);

static _Noreturn void stop(int64_t line) {
    fprintf(stderr, ", line %" PRId64 "\n", line);
    exit(1);
}

void flint_print_int(int64_t n) { printf("%" PRId64 "\n", n); }
void flint_print_bool(int64_t n) { puts(n ? "true" : "false"); }

void flint_divide_error(int64_t line) {
    fflush(stdout);     // first what the program printed, then the error
    fprintf(stderr, "division by zero");
    stop(line);
}
int main(void) {
    flint_main();
    if (fflush(stdout) != 0 || ferror(stdout)) {
        perror("output");
        return 1;
    }
    return 0;
}
```
:::

:::solution flint/targets.py, what changes
Replace in `class Arm64`: `enter`:

```python
    def enter(self, name: str, slots: int) -> None:
        self.frame = 16 + (slots * 8 + 15) // 16 * 16
        name = self.symbol(name)
        self.out(f".globl {name}", ".p2align 2", f"{name}:")
        self.out(f"sub sp, sp, #{self.frame}", "stp x29, x30, [sp]", "mov x29, sp")
```

Add to `class Arm64`: `load`, `store`:

```python
    def load(self, slot: int) -> None:
        self.out(f"ldr x0, [x29, #{16 + slot * 8}]")

    def store(self, slot: int) -> None:
        self.out(f"str x0, [x29, #{16 + slot * 8}]")
```

Replace in `class X86`: `enter`:

```python
    def enter(self, name: str, slots: int) -> None:
        name = self.symbol(name)
        self.out(f".globl {name}", f"{name}:", "push rbp", "mov rbp, rsp")
        if slots:
            self.out(f"sub rsp, {(slots * 8 + 15) // 16 * 16}")
```

Add to `class X86`: `load`, `store`:

```python
    def load(self, slot: int) -> None:
        self.out(f"mov rax, [rbp - {slot * 8 + 8}]")

    def store(self, slot: int) -> None:
        self.out(f"mov [rbp - {slot * 8 + 8}], rax")
```
:::

:::solution test_flint.py, what changes
The imports at the top:

```python
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from flint.checker import check
from flint.driver import build
from flint.errors import FlintError
from flint.interpreter import interpret
from flint.lexer import tokenize
from flint.nodes import show
from flint.parser import parse
```

Add to `GOOD`:

```python
("let a = 6; let b = a * 7; a = b - a; print(a); print(b);", "36\n42\n"),
("print(1 < 2); print(2 <= 1 == false); print(not 3 == 3);", "true\ntrue\nfalse\n"),
```

Add to `BAD`:

```python
("print(a);", "there is no variable 'a' here", 1, 7),
("let a = 1; let a = 2;", "there is already a variable 'a'", 1, 12),
("let a = 1; a = true;", "expected int, but this is bool", 1, 16),
("print(1 + true);", "expected int, but this is bool", 1, 11),
("prnt(1);", "there is no function 'prnt'", 1, 1),
("print(1, 2);", "'print' takes 1 inputs, not 2", 1, 1),
("1 + 2;", "this value is never used", 1, 3),
("1 = 2;", "only a variable can be changed", 1, 1),
```

Replace `analyse`:

```python
def analyse(source):
    """Everything that looks for mistakes."""
    program = parse(source)
    check(program)
    return program
```
:::

> [!CHALLENGE]
> When a name is unknown, suggest a similar one: `there is no variable 'widht' here. Did you mean 'width'?` Look at `difflib.get_close_matches` in Python's standard library.

## Quick reference

| Part | What it knows about a variable |
|---|---|
| parser | it is a name |
| checker | whether it exists here, and its type |
| interpreter | its value |
| code generator | its slot |
| finished program | an address, and nothing else |

## Self-check

**Q1.** Why does the checker run before the interpreter too?

:::answer
So that a wrong program is rejected in the same way, however you run it. And the interpreter gets simpler, because it can rely on everything the checker has made sure of.
:::

**Q2.** Why are the slots counted from `x29` and not from `sp`?

:::answer
`sp` moves each time a value is put on the stack. The distance from `sp` to a variable would be different in the middle of an expression.
:::

**Q3.** What do you gain from types if the processor doesn't know them?

:::answer
Mistakes are found early and without running the program, even in parts that are rarely used. And the compiler can pick the right code, such as printing `true` and not 1.
:::
