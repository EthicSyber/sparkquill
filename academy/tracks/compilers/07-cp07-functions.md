---
title: "CP7: functions"
group: "Part 2: A real language"
summary: Add functions with inputs and results, give every call its own frame, and make sure that no path through a function forgets to return.
---
## What you'll build

Functions that call each other, and themselves:

```flint
fn fib(n: int) -> int {
    if n < 2 { return n; }
    return fib(n - 1) + fib(n - 2);
}

fn report(n: int) {
    print(n);
    print(fib(n));
}

report(10);
report(25);
```

```text
$ python3 -m flint build fib.fl -o fib
$ ./fib
10
55
25
75025
```

`fn` begins a function. `n: int` is an input with its type, and `-> int` is the type of the result. `report` has no result.

## What you'll learn

- What a frame is, and why recursion works
- To pass inputs and results by the rules of the system
- To check that a function always returns
- An exception as a way out of many nested calls

## Step 1: the parser

A program is now a list of functions, and the statements outside of them:

```python
def program(self) -> n.Program:
    functions, body = [], []
    while self.token.kind != "end":
        if self.token.kind == "fn":
            functions.append(self.function())
        else:
            body.append(self.statement())
    return n.Program(functions, body)

def function(self) -> n.Function:
    start = self.expect("fn")
    name = self.expect("name", "the name of the function").text
    self.expect("(")
    params = []
    while self.token.kind != ")":
        param = self.expect("name", "the name of an input").text
        self.expect(":")
        params.append((param, self.type_name()))
        if not self.accept(","):
            break
    self.expect(")")
    result = self.type_name() if self.accept("->") else "nothing"
    return n.Function(name, params, result, self.block(), line=start.line, column=start.column)

def type_name(self) -> str:
    return self.expect("name", "a type").text
```

Flint wants the types of inputs to be written down, although it finds out all others by itself. A function is a promise to its callers. With the types in its first line, you can read the promise without reading the function, and a mistake inside it isn't reported at some call far away.

## Step 2: the checker

Two functions may call each other, so one of them is always used before it is defined. The checker therefore goes through the program **twice**: first it collects the names, inputs and results of all functions, and then it looks inside:

```python
def check(self) -> None:
    for f in self.program.functions:
        if f.name in self.functions:
            raise self.fail(f, f"there is already a function {f.name!r}")
        if len(f.params) > 6:
            raise self.fail(f, "a function can have at most 6 inputs")
        for kind in [t for _, t in f.params] + ([f.result] if f.result != "nothing" else []):
            if kind not in TYPES:
                raise self.fail(f, f"there is no type {kind!r}")
        self.functions[f.name] = ([t for _, t in f.params], f.result)
    for f in self.program.functions:
        self.variables, self.result = {}, f.result
        for name, kind in f.params:
            if name in self.variables:
                raise self.fail(f, f"two inputs are called {name!r}")
            self.variables[name] = kind
        self.block(f.body)
        if f.result != "nothing" and not always_returns(f.body):
            raise self.fail(f, f"{f.name!r} can reach its end without a return")
    self.variables, self.result = {}, None
    self.block(self.program.body)
```

Each function begins with only its own inputs as variables. The variables outside of all functions don't exist inside them. If a function needs something, you pass it in.

> [!NOTE]
> There can be at most six inputs, because x86-64 Linux and macOS pass the first six in registers. For more, the rest would go onto the stack. It isn't difficult, but it's different on each system.

What if a function promises an `int`, but reaches its end without a `return`? The caller would get whatever is in the register. So the checker looks for a path like that:

```python
def always_returns(body: list[n.Node]) -> bool:
    for node in body:
        if isinstance(node, n.Return):
            return True
        if isinstance(node, n.If) and always_returns(node.then) and always_returns(node.other):
            return True
    return False
```

A list of statements always returns if it contains a `return`, or an `if` where **both** sides always return.

> [!TIP]
> This check is careful. It also rejects some functions that are fine, such as one that ends with `while true { ... }`. It can't be exact: nobody can write a program that always knows whether a loop ends. In such a case, a good check errs on the safe side, and the user adds a `return` that is never reached.

## Step 3: the interpreter

`return` may stand inside of three loops and two `if`s. In the interpreter, each of them is a Python function that is still running. An exception gets out of all of them at once, and carries the result:

```python
class Returned(Exception):
    """Carries the value of a return out of all the blocks around it."""

    def __init__(self, value: Any):
        self.value = value

def call_function(self, function: n.Function, args: list[Any]) -> Any:
    outside = self.variables
    self.variables = {name: arg for (name, _), arg in zip(function.params, args)}
    try:
        self.block(function.body)
    except Returned as returned:
        return returned.value
    finally:
        self.variables = outside
```

`self.variables` is replaced by a new dictionary that contains only the inputs. `finally` brings the old one back, whatever happens. So every call has its own variables, even if a function calls itself.

## Step 4: frames

In the compiled program, that is the job of the **frame**: the piece of the stack that belongs to one call. `enter` makes it, and `leave` gives it back. When `fib(3)` calls `fib(2)`, which calls `fib(1)`, there are three frames, each with its own `n`:

```text
higher addresses
    flint_main    way back to the runtime
    fib           n = 3    way back into flint_main
    fib           n = 2    way back into fib
    fib           n = 1    way back into fib
lower addresses                              <- sp
```

We have had all of that since CP5. What is missing is the inputs. They arrive in registers, and the function stores them in its first slots right away:

```python
def function(self, symbol: str, params: list[str], body: list[n.Node]) -> None:
    names = params + sorted(set(new_variables(body)) - set(params))
    self.slots = {name: slot for slot, name in enumerate(names)}
    if len(names) > 500:
        raise FlintError("there can be at most 500 variables", body[0].line, body[0].column)
    self.target.enter(symbol, len(names))
    for i in range(len(params)):
        self.target.store(i, i)
    self.block(body)
    self.target.leave()
```

And `return`: work out the value, which leaves it in `x0`, where the caller expects it. Then leave.

```python
case n.Return(value):
    if value is not None:
        self.value(value)
    t.leave()
```

Every function from the program gets `f_` in front of its name. Otherwise a function called `exit` would clash with the C library, and on x86-64 one called `rax` with a register.

Here is `fib` for a Mac. Find the two calls, and the value that waits on the stack during the second one:

```flint
fn fib(n: int) -> int {
    if n < 2 { return n; }
    return fib(n - 1) + fib(n - 2);
}
print(fib(10));
```

```text
$ python3 -m flint asm justfib.fl --target arm64-macos | sed -n '2,53p'
    .globl _f_fib
    .p2align 2
_f_fib:
    sub sp, sp, #32
    stp x29, x30, [sp]
    mov x29, sp
    str x0, [x29, #16]
    ldr x0, [x29, #16]
    str x0, [sp, #-16]!
    mov x0, #2
    mov x1, x0
    ldr x0, [sp], #16
    cmp x0, x1
    cset x0, lt
    cbnz x0, L3
    b L1
L3:
    ldr x0, [x29, #16]
    mov sp, x29
    ldp x29, x30, [sp]
    add sp, sp, #32
    ret
    b L2
L1:
L2:
    ldr x0, [x29, #16]
    str x0, [sp, #-16]!
    mov x0, #1
    mov x1, x0
    ldr x0, [sp], #16
    sub x0, x0, x1
    str x0, [sp, #-16]!
    ldr x0, [sp], #16
    bl _f_fib
    str x0, [sp, #-16]!
    ldr x0, [x29, #16]
    str x0, [sp, #-16]!
    mov x0, #2
    mov x1, x0
    ldr x0, [sp], #16
    sub x0, x0, x1
    str x0, [sp, #-16]!
    ldr x0, [sp], #16
    bl _f_fib
    mov x1, x0
    ldr x0, [sp], #16
    add x0, x0, x1
    mov sp, x29
    ldp x29, x30, [sp]
    add sp, sp, #32
    ret
    mov sp, x29
```

> [!PITFALL]
> Each call uses some of the stack, and the stack isn't endless: usually 8 MB. A recursion that never stops uses it up, and the program ends with "Segmentation fault". A language that wants to be kind would count the depth and print a message.

## Practice

**1.** What does the checker say to this function, and what is the best repair?

```flint
fn sign(n: int) -> int {
    if n > 0 { return 1; }
    if n < 0 { return -1; }
}
```

:::answer
`'sign' can reach its end without a return`. That happens for 0. Add `return 0;` as the last line.
:::

**2.** Write a function `power(base: int, exponent: int) -> int` in Flint that needs only a few multiplications even for large exponents.

:::solution
```flint
fn power(base: int, exponent: int) -> int {
    if exponent == 0 { return 1; }
    let half = power(base, exponent / 2);
    if exponent % 2 == 0 { return half * half; }
    return half * half * base;
}
print(power(3, 13));
print(power(2, 62));
```

```text
$ python3 -m flint run power.fl
1594323
4611686018427387904
```
:::

**3.** Why does the generated code work out all the inputs before it puts the first one into its register?

:::answer
`f(1, g(2))` shows it. The call of `g` needs `x0` for its own input. If the 1 were in `x0` already, it would be lost.
:::

## Project solution

> [!PROJECT]
> Add functions to all parts. Then write a program in Flint with at least three functions that you'd like to have, such as the greatest common divisor, a test for primes, and the digits of a number added up.

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 5 tests in 6.642s

OK
```

:::solution flint/checker.py, what changes
Replace in `class Checker`: `__init__`, `check`, `statement`:

```python
    def __init__(self, program: n.Program):
        self.program = program
        self.functions = dict(BUILT_IN)
        self.variables: dict[str, str] = {}  # the names that exist right now, and their types
        self.result: str | None = None  # what the function around us returns

    def check(self) -> None:
        for f in self.program.functions:
            if f.name in self.functions:
                raise self.fail(f, f"there is already a function {f.name!r}")
            if len(f.params) > 6:
                raise self.fail(f, "a function can have at most 6 inputs")
            for kind in [t for _, t in f.params] + ([f.result] if f.result != "nothing" else []):
                if kind not in TYPES:
                    raise self.fail(f, f"there is no type {kind!r}")
            self.functions[f.name] = ([t for _, t in f.params], f.result)
        for f in self.program.functions:
            self.variables, self.result = {}, f.result
            for name, kind in f.params:
                if name in self.variables:
                    raise self.fail(f, f"two inputs are called {name!r}")
                self.variables[name] = kind
            self.block(f.body)
            if f.result != "nothing" and not always_returns(f.body):
                raise self.fail(f, f"{f.name!r} can reach its end without a return")
        self.variables, self.result = {}, None
        self.block(self.program.body)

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
            case n.Return(value):
                if self.result is None:
                    raise self.fail(node, "there is no function here to return from")
                if value is None or self.result == "nothing":
                    if value is not None or self.result != "nothing":
                        raise self.fail(node, f"this function must return {self.result}")
                else:
                    self.want(value, self.result)
```

Add `TYPES`, `always_returns`:

```python
TYPES = {"int", "bool"}


def always_returns(body: list[n.Node]) -> bool:
    for node in body:
        if isinstance(node, n.Return):
            return True
        if isinstance(node, n.If) and always_returns(node.then) and always_returns(node.other):
            return True
    return False
```
:::

:::solution flint/codegen.py, what changes
Replace in `class CodeGenerator`: `generate`, `function`, `statement`, `call`:

```python
    def generate(self) -> str:
        t = self.target
        t.begin()
        for f in self.program.functions:
            self.function("f_" + f.name, [name for name, _ in f.params], f.body)
        self.function("flint_main", [], self.program.body)
        t.end()
        return "\n".join(t.lines) + "\n"

    def function(self, symbol: str, params: list[str], body: list[n.Node]) -> None:
        names = params + sorted(set(new_variables(body)) - set(params))
        self.slots = {name: slot for slot, name in enumerate(names)}
        if len(names) > 500:
            raise FlintError("there can be at most 500 variables", body[0].line, body[0].column)
        self.target.enter(symbol, len(names))
        for i in range(len(params)):
            self.target.store(i, i)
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
            case n.Return(value):
                if value is not None:
                    self.value(value)
                t.leave()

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
            case _:
                t.call("f_" + name)
```
:::

:::solution flint/interpreter.py, what changes
The imports at the top:

```python
import sys
from typing import Any, BinaryIO
from . import nodes as n
from .errors import FlintError
```

Replace in `class Interpreter`: `__init__`, `statement`, `call`:

```python
    def __init__(self, program: n.Program, output: BinaryIO):
        self.program, self.output = program, output
        self.functions = {f.name: f for f in program.functions}
        self.variables: dict[str, Any] = {}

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
            case n.Return(value):
                raise Returned(None if value is None else self.value(value))

    def call(self, node: n.Node, name: str, args: list[Any]) -> Any:
        match name:
            case "print":
                self.output.write(show(args[0]) + b"\n")
            case _:
                return self.call_function(self.functions[name], args)
```

Add to `class Interpreter`: `call_function`:

```python
    def call_function(self, function: n.Function, args: list[Any]) -> Any:
        outside = self.variables
        self.variables = {name: arg for (name, _), arg in zip(function.params, args)}
        try:
            self.block(function.body)
        except Returned as returned:
            return returned.value
        finally:
            self.variables = outside
```

Replace `interpret`:

```python
def interpret(program: n.Program, output: BinaryIO) -> None:
    sys.setrecursionlimit(100_000)
    Interpreter(program, output).run()
```

Add `Returned`:

```python
class Returned(Exception):
    """Carries the value of a return out of all the blocks around it."""

    def __init__(self, value: Any):
        self.value = value
```
:::

:::solution flint/nodes.py, what changes
Replace `Program`:

```python
@dataclass
class Program(Node):
    functions: list[Function]
    body: list[Node]  # the statements outside of all functions
```

Add `Return`, `Function`:

```python
@dataclass
class Return(Node):
    value: Node | None


@dataclass
class Function(Node):
    name: str
    params: list[tuple[str, str]]  # name and type
    result: str  # its type, or "nothing"
    body: list[Node]
```
:::

:::solution flint/parser.py, what changes
Replace in `class Parser`: `program`, `statement`:

```python
    def program(self) -> n.Program:
        functions, body = [], []
        while self.token.kind != "end":
            if self.token.kind == "fn":
                functions.append(self.function())
            else:
                body.append(self.statement())
        return n.Program(functions, body)

    def statement(self) -> n.Node:
        start = self.token
        place = {"line": start.line, "column": start.column}
        if self.accept("let"):
            name = self.expect("name", "the name of the variable").text
            self.expect("=")
            node: n.Node = n.Let(name, self.expression(), **place)
        elif self.accept("return"):
            node = n.Return(None if self.token.kind == ";" else self.expression(), **place)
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

Add to `class Parser`: `function`, `type_name`:

```python
    def function(self) -> n.Function:
        start = self.expect("fn")
        name = self.expect("name", "the name of the function").text
        self.expect("(")
        params = []
        while self.token.kind != ")":
            param = self.expect("name", "the name of an input").text
            self.expect(":")
            params.append((param, self.type_name()))
            if not self.accept(","):
                break
        self.expect(")")
        result = self.type_name() if self.accept("->") else "nothing"
        return n.Function(name, params, result, self.block(), line=start.line, column=start.column)

    def type_name(self) -> str:
        return self.expect("name", "a type").text
```
:::

:::solution flint/targets.py, what changes
Replace in `class Arm64`: `store`:

```python
    def store(self, slot: int, source: int = 0) -> None:
        self.out(f"str x{source}, [x29, #{16 + slot * 8}]")
```

Replace in `class X86`: `store`:

```python
    def store(self, slot: int, source: int | None = None) -> None:
        register = "rax" if source is None else self.INPUTS[source]
        self.out(f"mov [rbp - {slot * 8 + 8}], {register}")
```
:::

:::solution test_flint.py, what changes
Add to `GOOD`:

```python
(
    "fn f(n: int) -> int { if n < 2 { return 1; } return n * f(n - 1); } print(f(20));",
    "2432902008176640000\n",
),
(
    "fn f(a: int, b: int, c: int, d: int, e: int, g: int) -> int { return a - b * c + d * e - g; } print(f(1, 2, 3, 4, 5, 6));",
    "9\n",
),
(
    "fn even(n: int) -> bool { if n == 0 { return true; } return odd(n - 1); } fn odd(n: int) -> bool { if n == 0 { return false; } return even(n - 1); } print(even(10));",
    "true\n",
),
("fn say(n: int) { if n < 0 { return; } print(n); } say(-1); say(5);", "5\n"),
(
    "fn f(n: int) -> int { return n * 10; } print(f(1) + f(2) * f(3)); print(1 + f(f(2)));",
    "610\n201\n",
),
(
    "fn f(a: int, b: int, c: int, d: int, e: int, g: int) -> int { return c * 10 + e; } print(f(1, 2, 3, 4, 5, 6));",
    "35\n",
),
```

Add to `BAD`:

```python
("fn f() -> int { if true { return 1; } }", "'f' can reach its end without a return", 1, 1),
("fn f(a: number) { }", "there is no type 'number'", 1, 1),
("let a = 1; fn f() { print(a); }", "there is no variable 'a' here", 1, 27),
("return 1;", "there is no function here to return from", 1, 1),
("fn f() { return 1; }", "this function must return nothing", 1, 10),
("fn f() { } let a = f();", "this function returns nothing", 1, 20),
```
:::

> [!CHALLENGE]
> If the very last thing a function does is to call itself (`return f(n - 1, total + n);`), no new frame is needed: put the new inputs into the slots, and jump to the beginning. This is called tail call elimination. Which of the functions in this lesson would profit?

## Quick reference

| Word | Meaning |
|---|---|
| frame | the piece of the stack that belongs to one call |
| way back | the address after the call, in `x30`, or on the stack on x86-64 |
| signature | the inputs, their types, and the type of the result |
| calling convention | the rules for who puts what where |
| two passes | collect all names first, look inside second |

## Self-check

**Q1.** Why can a function in Flint be used above the place where it is defined?

:::answer
The checker collects all functions before it looks at any call. The assembler and the linker don't mind either: a name can be used before the line where it stands.
:::

**Q2.** Where is the result of a function between `ret` and the next instruction of the caller?

:::answer
In `x0`, or `rax` on x86-64. The called function's frame is gone by then, so it can't be in there.
:::

**Q3.** Two calls of the same function run at the same time, one inside the other. Why don't they mix up their variables?

:::answer
Each call has its own frame, and all slots are counted from `x29`, which points to the frame of the current call.
:::
