---
title: "CP6: loops and decisions"
group: "Part 2: A real language"
summary: Add if, else, while, and, or. See how a tree with blocks becomes a flat list of instructions with jumps, and why the right side of an "and" is sometimes never looked at.
---
## What you'll build

Programs that decide and repeat:

```flint
let n = 2;
while n < 30 {
    let divisor = 2;
    while divisor * divisor <= n and n % divisor != 0 {
        divisor = divisor + 1;
    }
    if divisor * divisor > n {
        print(n);
    }
    n = n + 1;
}
```

```text
$ python3 -m flint build primes.fl -o primes
$ ./primes | tr '\n' ' '
2 3 5 7 11 13 17 19 23 29
```

With this, Flint can in principle compute anything that any other language can. The rest of the track makes it comfortable and fast.

## What you'll learn

- To turn `if` and `while` into jumps
- Blocks, and how long a variable exists
- Short-circuit evaluation
- Why the tree helps when the output is flat

## Step 1: the parser

A **block** is any number of statements between `{` and `}`:

```python
def block(self) -> list[n.Node]:
    self.expect("{")
    self.go_deeper()
    body = []
    while self.token.kind not in ("}", "end"):
        body.append(self.statement())
    self.depth -= 1
    self.expect("}")
    return body

def if_statement(self) -> n.If:
    start = self.expect("if")
    test, then, other = self.expression(), self.block(), []
    if self.accept("else"):
        other = [self.if_statement()] if self.token.kind == "if" else self.block()
    return n.If(test, then, other, line=start.line, column=start.column)
```

The nice part is `else if`. It needs no rule of its own: after `else` comes either a block, or another `if`, which goes into the tree as the only statement of the `else` part.

Flint has no brackets around the test, `if n < 2 { ... }`. That works because the `{` shows where the test ends.

## Step 2: how long does a variable exist?

A variable that is made inside a block exists only until the end of the block. That is its **scope**. In the checker, this takes two lines:

```python
def block(self, body: list[n.Node]) -> None:
    outside = dict(self.variables)
    for node in body:
        self.statement(node)
    self.variables = outside  # what was made inside is gone
```

It notes the names from outside, and puts them back at the end. In `primes.fl`, `divisor` is made anew in each round.

The test of `if` and `while` must be a `bool`:

```python
case n.If(test, then, other):
    self.want(test, "bool")
    self.block(then)
    self.block(other)
case n.While(test, body):
    self.want(test, "bool")
    self.block(body)
```

`if n { ... }` is an error in Flint. Other languages accept a number there, and so `if n = 1` slips through where `if n == 1` was meant.

## Step 3: jumps

A processor knows no blocks. It runs one instruction after the other, unless a **jump** sends it somewhere else. So an `if` becomes this:

```text
        the code for the test
        if the result is false, jump to NO
        the first block
        jump to DONE
NO:
        the else block
DONE:
```

And a `while` becomes this:

```text
AGAIN:
        the code for the test
        if the result is false, jump to DONE
        the block
        jump to AGAIN
DONE:
```

The generator writes exactly that:

```python
case n.If(test, then, other):
    no, done = t.label(), t.label()
    self.value(test)
    t.jump_if_false(no)
    self.block(then)
    t.jump(done)
    t.place(no)
    self.block(other)
    t.place(done)
case n.While(test, body):
    again, done = t.label(), t.label()
    t.place(again)
    self.value(test)
    t.jump_if_false(done)
    self.block(body)
    t.jump(again)
    t.place(done)
```

Blocks can contain further blocks, and it still works, because each `if` and each `while` asks for its own labels.

```python
def jump(self, label: str) -> None:
    self.out(f"b {label}")

def jump_if_false(self, label: str) -> None:
    near = self.label()  # cbz can't jump very far, and b can
    self.out(f"cbnz x0, {near}", f"b {label}")
    self.place(near)
```

`cbz x0, label` ("compare and branch if zero") would jump directly, but only to places less than 1 MB away. `b` reaches 128 MB. So we jump around a `b`, which always works.

:::details The same for x86-64
`jmp` and `je` reach 2 GB, so it's simpler here:

```python
def jump(self, label: str) -> None:
    self.out(f"jmp {label}")

def jump_if_false(self, label: str) -> None:
    self.out("test rax, rax", f"je {label}")
```
:::

## Step 4: `and`, `or`, and what isn't looked at

```flint
if n != 0 and 100 / n > 5 { print(n); }
```

If `n` is 0, then the whole test is false, whatever comes after `and`. So the right side is **not worked out at all**, and nothing is divided by 0. This is called short-circuit evaluation. Programmers rely on it, so it is a part of the language and not just a trick to save time.

That's why `and` and `or` can't be handled like `+`. They need a jump:

```python
case n.Binary("and" | "or" as op, left, right):
    done = t.label()
    self.value(left)
    if op == "and":
        t.jump_if_false(done)  # the result is the false that is there already
    else:
        t.jump_if_true(done)
    self.value(right)
    t.place(done)
```

After the left side of an `and`, `x0` contains 1 or 0. If it is 0, we jump to the end, and the 0 that is already there is the result. Otherwise the result is whatever the right side gives.

In the interpreter, Python's own `and` and `or` do the same:

```python
case n.Binary("and", left, right):
    return self.value(left) and self.value(right)
case n.Binary("or", left, right):
    return self.value(left) or self.value(right)
```

## Step 5: look at the output

```flint
let n = 3;
while n > 0 {
    n = n - 1;
}
```

```text
$ python3 -m flint asm down.fl --target arm64-macos
    .text
    .globl _flint_main
    .p2align 2
_flint_main:
    sub sp, sp, #32
    stp x29, x30, [sp]
    mov x29, sp
    mov x0, #3
    str x0, [x29, #16]
L1:
    ldr x0, [x29, #16]
    str x0, [sp, #-16]!
    mov x0, #0
    mov x1, x0
    ldr x0, [sp], #16
    cmp x0, x1
    cset x0, gt
    cbnz x0, L3
    b L2
L3:
    ldr x0, [x29, #16]
    str x0, [sp, #-16]!
    mov x0, #1
    mov x1, x0
    ldr x0, [sp], #16
    sub x0, x0, x1
    str x0, [x29, #16]
    b L1
L2:
    mov sp, x29
    ldp x29, x30, [sp]
    add sp, sp, #32
    ret
```

Sixteen instructions in every round, for a loop that a person would write with two. Each time, `n` is loaded from memory twice and stored once, and the result of the comparison is turned into a number, only to be compared with 0 again. We'll come back to this very program in CP9 and CP10.

## Practice

**1.** What does this print, and how often is each side of the `or` worked out?

```flint
let n = 0;
while n == 0 or 10 / n > 4 {
    n = n + 1;
}
print(n);
```

:::answer
3. The left side is worked out four times: for 0, 1, 2 and 3. The right side only three times, for 1, 2 and 3, because for 0 the left side is already true. So nothing is divided by 0.
:::

**2.** Add `unless test { ... }`, which runs the block if the test is false. Change as little as possible.

:::solution
A new keyword in the lexer, and one more case in `statement`:

```python
elif self.accept("unless"):
    test = n.Unary("not", self.expression(), **place)
    return n.If(test, self.block(), [], **place)
```

It is sugar again. The rest of the compiler never hears about it.
:::

**3.** Add `break`, which leaves the loop. What does the code generator have to remember?

:::solution
The label for the end of the loop around it. Loops can be nested, so keep a list: `while` adds its label before the block and removes it after it.

```python
case n.Break():
    t.jump(self.loop_ends[-1])
```

The checker has to make sure that there is a loop at all, or `self.loop_ends[-1]` fails. In the interpreter, use an exception, as CP7 does for `return`.
:::

## Project solution

> [!PROJECT]
> Add blocks, `if`, `while`, `and` and `or` to all parts. Then write a program that prints the numbers of the Collatz sequence from 27: halve an even number, multiply an odd one by 3 and add 1, until you reach 1.

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 5 tests in 0.860s

OK
```

:::solution flint/checker.py, what changes
Replace in `class Checker`: `block`, `statement`, `type_of`:

```python
    def block(self, body: list[n.Node]) -> None:
        outside = dict(self.variables)
        for node in body:
            self.statement(node)
        self.variables = outside  # what was made inside is gone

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
            case n.If(test, then, other):
                self.want(test, "bool")
                self.block(then)
                self.block(other)
            case n.While(test, body):
                self.want(test, "bool")
                self.block(body)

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
            case n.Binary("and" | "or", left, right):
                self.want(left, "bool")
                self.want(right, "bool")
                return "bool"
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
:::

:::solution flint/codegen.py, what changes
Replace in `class CodeGenerator`: `statement`, `value`:

```python
    def statement(self, node: n.Node) -> None:
        t = self.target
        match node:
            case n.Let(name, value) | n.Assign(n.Name(name), value):
                self.value(value)
                t.store(self.slots[name])
            case n.ExprStatement(value):
                self.value(value)
            case n.If(test, then, other):
                no, done = t.label(), t.label()
                self.value(test)
                t.jump_if_false(no)
                self.block(then)
                t.jump(done)
                t.place(no)
                self.block(other)
                t.place(done)
            case n.While(test, body):
                again, done = t.label(), t.label()
                t.place(again)
                self.value(test)
                t.jump_if_false(done)
                self.block(body)
                t.jump(again)
                t.place(done)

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
            case n.Binary("and" | "or" as op, left, right):
                done = t.label()
                self.value(left)
                if op == "and":
                    t.jump_if_false(done)  # the result is the false that is there already
                else:
                    t.jump_if_true(done)
                self.value(right)
                t.place(done)
            case n.Binary(op, left, right):
                self.value(left)
                t.push()
                self.value(right)
                t.binary(op, node.line)
            case n.Call(name, args):
                self.call(node, name, args)
```

Replace `new_variables`:

```python
def new_variables(body: list[n.Node]) -> list[str]:
    """The names of all variables that are made in a function."""
    names = []
    for node in body:
        match node:
            case n.Let(name, _):
                names.append(name)
            case n.If(_, then, other):
                names += new_variables(then) + new_variables(other)
            case n.While(_, inner):
                names += new_variables(inner)
    return names
```
:::

:::solution flint/interpreter.py, what changes
Replace in `class Interpreter`: `statement`, `value`:

```python
    def statement(self, node: n.Node) -> None:
        match node:
            case n.Let(name, value) | n.Assign(n.Name(name), value):
                self.variables[name] = self.value(value)
            case n.ExprStatement(value):
                self.value(value)
            case n.If(test, then, other):
                self.block(then if self.value(test) else other)
            case n.While(test, body):
                while self.value(test):
                    self.block(body)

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
            case n.Binary("and", left, right):
                return self.value(left) and self.value(right)
            case n.Binary("or", left, right):
                return self.value(left) or self.value(right)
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
Add `If`, `While`:

```python
@dataclass
class If(Node):
    test: Node
    then: list[Node]
    other: list[Node]


@dataclass
class While(Node):
    test: Node
    body: list[Node]
```
:::

:::solution flint/parser.py, what changes
Replace `LEVELS`:

```python
# The later a level comes, the more tightly it holds its two sides together.
LEVELS = [
    ["or"],
    ["and"],
    ["==", "!="],
    ["<", "<=", ">", ">="],
    ["+", "-"],
    ["*", "/", "%"],
]
```

Replace in `class Parser`: `statement`:

```python
    def statement(self) -> n.Node:
        start = self.token
        place = {"line": start.line, "column": start.column}
        if self.accept("let"):
            name = self.expect("name", "the name of the variable").text
            self.expect("=")
            node: n.Node = n.Let(name, self.expression(), **place)
        elif self.accept("while"):
            return n.While(self.expression(), self.block(), **place)
        elif self.token.kind == "if":
            return self.if_statement()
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

Add to `class Parser`: `block`, `if_statement`:

```python
    def block(self) -> list[n.Node]:
        self.expect("{")
        self.go_deeper()
        body = []
        while self.token.kind not in ("}", "end"):
            body.append(self.statement())
        self.depth -= 1
        self.expect("}")
        return body

    def if_statement(self) -> n.If:
        start = self.expect("if")
        test, then, other = self.expression(), self.block(), []
        if self.accept("else"):
            other = [self.if_statement()] if self.token.kind == "if" else self.block()
        return n.If(test, then, other, line=start.line, column=start.column)
```
:::

:::solution flint/targets.py, what changes
Add to `class Arm64`: `jump`, `jump_if_false`, `jump_if_true`:

```python
    def jump(self, label: str) -> None:
        self.out(f"b {label}")

    def jump_if_false(self, label: str) -> None:
        near = self.label()  # cbz can't jump very far, and b can
        self.out(f"cbnz x0, {near}", f"b {label}")
        self.place(near)

    def jump_if_true(self, label: str) -> None:
        near = self.label()
        self.out(f"cbz x0, {near}", f"b {label}")
        self.place(near)
```

Add to `class X86`: `jump`, `jump_if_false`, `jump_if_true`:

```python
    def jump(self, label: str) -> None:
        self.out(f"jmp {label}")

    def jump_if_false(self, label: str) -> None:
        self.out("test rax, rax", f"je {label}")

    def jump_if_true(self, label: str) -> None:
        self.out("test rax, rax", f"jne {label}")
```
:::

:::solution test_flint.py, what changes
Add to `GOOD`:

```python
("if 2 > 1 { print(1); } else { print(2); }", "1\n"),
("let n = 3; if n == 1 { print(1); } else if n == 3 { print(3); } else { print(0); }", "3\n"),
("let n = 0; while n < 3 { n = n + 1; print(n * n); }", "1\n4\n9\n"),
("let n = 0; if n != 0 and 10 / n > 1 { print(1); } print(n == 0 or 10 / n > 1);", "true\n"),
(
    "print(true and false); print(false or true); print(true or false and false);",
    "false\ntrue\ntrue\n",
),
```

Add to `BAD`:

```python
("if 1 { }", "expected bool, but this is int", 1, 4),
("if true { let a = 1; } print(a);", "there is no variable 'a' here", 1, 30),
("while true { print(1);", "expected '}', but found the end of the program", 1, 23),
```
:::

:::solution The Collatz program
```flint
let n = 27;
let steps = 0;
while n != 1 {
    if n % 2 == 0 {
        n = n / 2;
    } else {
        n = 3 * n + 1;
    }
    steps = steps + 1;
}
print(steps);
```

```text
$ python3 -m flint run collatz.fl
111
```

This one prints only the number of steps.
:::

> [!CHALLENGE]
> Add `for i in 0 to 10 { ... }`. Turn it into a `Let` and a `While` in the parser, so that no other part changes. What should happen if the block changes `i`?

## Quick reference

| In the language | In the output |
|---|---|
| `if` | one jump if false, one jump over the `else` part |
| `while` | a label at the top, a jump out, a jump back |
| `a and b` | if `a` is false, jump over `b` |
| `a or b` | if `a` is true, jump over `b` |
| `{ }` | nothing: blocks exist only in the compiler |

## Self-check

**Q1.** Why does each `while` need two labels?

:::answer
One for the place to go back to, before the test, and one for the place after the loop, where it goes on when the test is false.
:::

**Q2.** Two blocks one after the other both contain `let a = ...`. Is that an error?

:::answer
No. The first `a` is gone when its block ends. In our compiler both even share one slot, because slots are given out by name, and the two never exist at the same time.
:::

**Q3.** Would `a and b` give the same result if both sides were always worked out?

:::answer
The result would be the same as long as both sides can be worked out. But the right side may stop the program, print something, or take a very long time.
:::
