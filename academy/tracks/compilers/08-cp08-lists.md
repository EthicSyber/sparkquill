---
title: "CP8: text and lists"
group: "Part 2: A real language"
summary: Add text and lists, find out what a variable holds when a value doesn't fit into a register, and check every index so that no program can read memory that isn't its own.
---
## What you'll build

Flint gets values that are larger than one number:

```flint
// How often does each letter appear?
fn count(words: text) -> [int] {
    let counts = list(26, 0);
    let i = 0;
    while i < len(words) {
        let place = words[i] - 97;    // 97 is the letter a
        if place >= 0 and place < 26 {
            counts[place] = counts[place] + 1;
        }
        i = i + 1;
    }
    return counts;
}

let counts = count("the quick brown fox jumps over the lazy dog");
print("the letter o:");
print(counts[14]);
print(counts[26]);
```

```text
$ python3 -m flint build count.fl -o count
$ ./count
the letter o:
4
there is no element 26, the length is 26, line 18
```

The last line asks for something that isn't there. The program stops with a message, and doesn't print whatever happens to lie in memory behind the list.

## What you'll learn

- Addresses: what a variable holds when the value is too large for it
- How text and lists look in memory
- To check an index with a single comparison
- What the missing check has caused in other languages

## Step 1: an address

A slot has 8 bytes, and a list of 1000 numbers needs 8000. So the numbers live somewhere else in memory, and the variable holds their **address**: the number of the first byte.

Both kinds of values begin with their length:

```text
list    | length = 3 |    5     |    7     |    9     |      8 bytes each
text    | length = 5 | h | e | l | l | o |                   1 byte each
```

This has a consequence that you can see in the language:

```flint
let a = [1, 2, 3];
let b = a;
b[0] = 100;
print(a[0]);
```

```text
$ python3 -m flint run same.fl
100
```

`let b = a;` copies the address, not the numbers. Both names mean the same list. That is also why a function can change a list that it gets.

## Step 2: in the language

- `"abc"` is a text. `\n`, `\t`, `\"` and `\\` stand for characters that you can't type inside the quotes.
- `[5, 7, 9]` is a list of numbers, and `list(1000, 0)` makes one with 1000 zeros. Its type is written `[int]`.
- `a[i]` is one element, counted from 0. In a text, it's the number of the byte: 97 for `a`.
- `len(a)` is the length.
- `put(65)` writes one byte, here an `A`. `read()` reads one byte of the input, and gives -1 at the end.

The parser reads `[...]` after any value, as often as it appears:

```python
def postfix(self) -> n.Node:
    node = self.primary()
    while start := self.accept("["):
        index = self.expression()
        self.expect("]")
        node = n.Index(node, index, line=start.line, column=start.column)
    return node
```

The assignment `counts[place] = ...` works without a new rule, because CP5 reads an expression first and then looks for a `=`. Only the check changes: now an `Index` may stand on the left side too.

A text can't be changed. The checker makes sure of it. So the compiler can store it together with the program, where it exists only once.

## Step 3: text in the program file

The bytes of a text are known when the program is compiled. They go into the data part of the assembly:

```flint
print("Hi!");
```

```text
$ python3 -m flint asm hi.fl --target arm64-macos | tail -14
    adrp x0, flint_text0@PAGE
    add x0, x0, flint_text0@PAGEOFF
    str x0, [sp, #-16]!
    ldr x0, [sp], #16
    bl _flint_print_text
    mov sp, x29
    ldp x29, x30, [sp]
    add sp, sp, #16
    ret
    .data
    .p2align 3
flint_text0:
    .quad 3
    .byte 72, 105, 33
```

`.quad` writes 8 bytes, and `.byte` writes one for each number. `adrp` and `add` put the address into `x0`. It takes two instructions, because an address doesn't fit into one: `adrp` finds the block of 4096 bytes, and `add` adds the place within it.

```python
def texts(self, texts: list[bytes]) -> None:
    """The texts of the program: the length, and then the bytes."""
    self.out(".data")
    for i, text in enumerate(texts):
        self.out(".p2align 3", f"flint_text{i}:", f".quad {len(text)}")
        if text:
            self.out(".byte " + ", ".join(map(str, text)))
    if not self.mac:
        self.out('.section .note.GNU-stack,"",%progbits')

def text(self, index: int) -> None:
    page, rest = ("@PAGE", "@PAGEOFF") if self.mac else ("", "")
    low = "" if self.mac else ":lo12:"
    self.out(f"adrp x0, flint_text{index}{page}", f"add x0, x0, {low}flint_text{index}{rest}")
```

## Step 4: lists from the runtime

A list may get its length only while the program runs. The memory for it comes from the C library's `malloc`. That's a job for the runtime:

```c
struct many *flint_list(int64_t length, int64_t value, int64_t line)
```

It checks the length, asks for the memory, and fills it.

> [!NOTE]
> Flint never gives memory back. For programs that run for a second, this is fine, and even fast. A language for servers needs an answer: the programmer gives memory back, the compiler works out when, or a **garbage collector** looks for lists that nobody can reach any more.

For `[5, 7, 9]`, the generator makes a list of the right length, and stores one number after the other:

```python
def new_list(self, node: n.Node, items: list[n.Node]) -> None:
    t = self.target
    self.call(node, "list", [n.Number(len(items)), n.Number(0)])
    t.push()
    for i, item in enumerate(items):
        self.value(item)
        t.store_item(i)
    t.pop_value()
```

## Step 5: check every index

This is the most important part of the lesson. What happens at `counts[26]`, if the list has 26 elements?

In a language without checks, the processor calculates an address, and reads what's there. With a write, it's worse: the program overwrites something else. That is a **buffer overflow**, one of the oldest and most dangerous kinds of security holes. Attackers have used it for decades to make programs do things that nobody wrote.

Our compiler closes that hole for every program, once and for all. Before each access it writes a check:

```python
def check_index(self, line: int) -> None:
    """x0 = the index, and the list was pushed. Leaves the index in x0 and the list in x1."""
    fine = self.label()
    self.out("ldr x1, [sp], #16", "ldr x2, [x1]", "cmp x0, x2", f"b.lo {fine}")
    self.out("mov x1, x2")
    self.number(line, "x2")
    self.call("flint_index_error")
    self.place(fine)
    self.out("add x1, x1, #8")
```

`b.lo` means "jump if lower", for numbers **without a sign**. That makes one comparison do the work of two. Without a sign, -1 is the largest number there is, so it isn't lower than the length either. Both mistakes, below 0 and too large, are caught at once.

:::details The same for x86-64
```python
def check_index(self, line: int) -> None:
    """rax = the index, and the list was pushed. Leaves the index in rax and the list in rcx."""
    fine = self.label()
    self.out("mov rcx, [rsp]", "add rsp, 16", "cmp rax, [rcx]", f"jb {fine}")
    self.out("mov rdi, rax", "mov rsi, [rcx]")
    self.number(line, "rdx")
    self.call("flint_index_error")
    self.place(fine)
    self.out("add rcx, 8")
```

`jb` is the jump for "lower without a sign" here.
:::

> [!TIP]
> The check costs very little. The processor guesses which way a branch goes, and this one always goes the same way.

## Step 6: more types for the checker

```python
case n.ListOf(items):
    if len(items) > 1000:
        raise self.fail(node, "a list can be written with at most 1000 numbers")
    for item in items:
        self.want(item, "int")
    return "[int]"
case n.Index(target, index):
    if self.value(target) not in ("text", "[int]"):
        raise self.fail(node, f"{target.type} has no elements")
    self.want(index, "int")
    return "int"
```

`print` takes a number, a truth value or a text, and `len` takes a text or a list. For these two, the table of functions has the special types `any` and `many`:

```python
# The functions that every program can use: the types of their inputs, and of the result.
# "any" stands for int, bool or text, and "many" for a text or a list.
BUILT_IN = {
    "print": (["any"], "nothing"),
    "put": (["int"], "nothing"),
    "read": ([], "int"),
    "len": (["many"], "int"),
    "list": (["int", "int"], "[int]"),
}
```

## Practice

**1.** Write a program that copies its input to the output, with small letters turned into capitals.

:::solution
```flint
let c = read();
while c != -1 {
    if c >= 97 and c <= 122 { c = c - 32; }
    put(c);
    c = read();
}
```

```text
$ python3 -m flint build upper.fl -o upper
$ echo "hello, flint" | ./upper
HELLO, FLINT
```
:::

**2.** What is `len("é")` in Flint?

:::answer
2. Flint counts bytes, and in UTF-8 the letter `é` takes two of them. Printing works, because all bytes are written out again.
:::

**3.** `items[i] = items[i] + 1` checks the same index twice. Is the second check needed?

:::answer
No. Nothing between the two can change the list's length or `i`. The simple code generator doesn't see that, because it looks at one node at a time. In CP9, the optimizer removes the second check.
:::

## Project solution

> [!PROJECT]
> Add text and lists. Then try to break your own language: indexes that are negative, huge, or just one too large, lists of length 0, and texts with odd characters. Every one of them must end in a result or a clear message, and never in "Segmentation fault".

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 5 tests in 10.122s

OK
```

:::solution flint/checker.py, what changes
Replace `BUILT_IN`:

```python
# The functions that every program can use: the types of their inputs, and of the result.
# "any" stands for int, bool or text, and "many" for a text or a list.
BUILT_IN = {
    "print": (["any"], "nothing"),
    "put": (["int"], "nothing"),
    "read": ([], "int"),
    "len": (["many"], "int"),
    "list": (["int", "int"], "[int]"),
}
```

Replace `TYPES`:

```python
TYPES = {"int", "bool", "text", "[int]"}
```

Replace in `class Checker`: `statement`, `type_of`, `call`:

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
                if isinstance(target, n.Index) and target.target.type == "text":
                    raise self.fail(target, "a text can't be changed")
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

    def type_of(self, node: n.Node) -> str:
        match node:
            case n.Number():
                return "int"
            case n.Bool():
                return "bool"
            case n.Text():
                return "text"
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
            case n.ListOf(items):
                if len(items) > 1000:
                    raise self.fail(node, "a list can be written with at most 1000 numbers")
                for item in items:
                    self.want(item, "int")
                return "[int]"
            case n.Index(target, index):
                if self.value(target) not in ("text", "[int]"):
                    raise self.fail(node, f"{target.type} has no elements")
                self.want(index, "int")
                return "int"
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
                if self.value(arg) not in ("int", "bool", "text"):
                    raise self.fail(arg, f"{arg.type} can't be printed")
            elif kind == "many":
                if self.value(arg) not in ("text", "[int]"):
                    raise self.fail(arg, f"{arg.type} has no length")
            else:
                self.want(arg, kind)
        return result
```
:::

:::solution flint/codegen.py, what changes
Replace in `class CodeGenerator`: `__init__`, `generate`, `statement`, `value`, `call`:

```python
    def __init__(self, program: n.Program, target: Target):
        self.program, self.target = program, target
        self.slots: dict[str, int] = {}  # where each variable of this function lives
        self.texts: list[bytes] = []

    def generate(self) -> str:
        t = self.target
        t.begin()
        for f in self.program.functions:
            self.function("f_" + f.name, [name for name, _ in f.params], f.body)
        self.function("flint_main", [], self.program.body)
        t.texts(self.texts)
        return "\n".join(t.lines) + "\n"

    def statement(self, node: n.Node) -> None:
        t = self.target
        match node:
            case n.Let(name, value) | n.Assign(n.Name(name), value):
                self.value(value)
                t.store(self.slots[name])
            case n.Assign(n.Index() as place, value):
                self.element(place)
                t.element_address()
                t.push()
                self.value(value)
                t.store_element()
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

    def value(self, node: n.Node) -> None:
        """Write code that leaves the value in the first register."""
        t = self.target
        match node:
            case n.Number(value) | n.Bool(value):
                t.number(int(value))
            case n.Text(value):
                self.texts.append(value.encode())
                t.text(len(self.texts) - 1)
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
            case n.ListOf(items):
                self.new_list(node, items)
            case n.Index(target, _):
                self.element(node)
                t.load_element(byte=target.type == "text")
            case n.Call(name, args):
                self.call(node, name, args)

    def call(self, node: n.Node, name: str, args: list[n.Node]) -> None:
        t = self.target
        if name == "len":
            self.value(args[0])
            t.length()
            return
        if name == "list":
            args = [*args, n.Number(node.line)]  # for the error message
        for arg in args:
            self.value(arg)
            t.push()
        for i in reversed(range(len(args))):
            t.pop(i)
        match name:
            case "print":
                t.call("flint_print_" + args[0].type)
            case "put" | "read" | "list":
                t.call("flint_" + name)
            case _:
                t.call("f_" + name)
```

Add to `class CodeGenerator`: `element`, `new_list`:

```python
    def element(self, node: n.Index) -> None:
        self.value(node.target)
        self.target.push()
        self.value(node.index)
        self.target.check_index(node.line)

    def new_list(self, node: n.Node, items: list[n.Node]) -> None:
        t = self.target
        self.call(node, "list", [n.Number(len(items)), n.Number(0)])
        t.push()
        for i, item in enumerate(items):
            self.value(item)
            t.store_item(i)
        t.pop_value()
```
:::

:::solution flint/interpreter.py, what changes
Replace in `class Interpreter`: `__init__`, `statement`, `value`, `call`:

```python
    def __init__(self, program: n.Program, output: BinaryIO, input: BinaryIO):
        self.program, self.output, self.input = program, output, input
        self.functions = {f.name: f for f in program.functions}
        self.variables: dict[str, Any] = {}

    def statement(self, node: n.Node) -> None:
        match node:
            case n.Let(name, value) | n.Assign(n.Name(name), value):
                self.variables[name] = self.value(value)
            case n.Assign(n.Index() as place, value):
                items, index = self.element(place)
                items[index] = self.value(value)
            case n.ExprStatement(value):
                self.value(value)
            case n.If(test, then, other):
                self.block(then if self.value(test) else other)
            case n.While(test, body):
                while self.value(test):
                    self.block(body)
            case n.Return(value):
                raise Returned(None if value is None else self.value(value))

    def value(self, node: n.Node) -> Any:
        match node:
            case n.Number(value) | n.Bool(value):
                return value
            case n.Text(value):
                return value.encode()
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
            case n.ListOf(items):
                return [self.value(item) for item in items]
            case n.Index():
                items, index = self.element(node)
                return items[index]
            case n.Call(name, args):
                return self.call(node, name, [self.value(arg) for arg in args])
        raise AssertionError(node)

    def call(self, node: n.Node, name: str, args: list[Any]) -> Any:
        match name:
            case "print":
                self.output.write(show(args[0]) + b"\n")
            case "put":
                self.output.write(bytes([args[0] % 256]))
            case "read":
                byte = self.input.read(1)
                return byte[0] if byte else -1
            case "len":
                return len(args[0])
            case "list":
                if args[0] < 0:
                    raise FlintError(
                        f"a list can't have the length {args[0]}", node.line, node.column
                    )
                return [args[1]] * args[0]
            case _:
                return self.call_function(self.functions[name], args)
```

Add to `class Interpreter`: `element`:

```python
    def element(self, node: n.Index) -> tuple[Any, int]:
        items, index = self.value(node.target), self.value(node.index)
        if not 0 <= index < len(items):
            raise FlintError(
                f"there is no element {index}, the length is {len(items)}", node.line, node.column
            )
        return items, index
```

Replace `show`:

```python
def show(value: Any) -> bytes:
    if isinstance(value, bool):
        return b"true" if value else b"false"
    return value if isinstance(value, bytes) else str(value).encode()
```

Replace `interpret`:

```python
def interpret(program: n.Program, output: BinaryIO, input: BinaryIO = sys.stdin.buffer) -> None:
    sys.setrecursionlimit(100_000)
    Interpreter(program, output, input).run()
```
:::

:::solution flint/nodes.py, what changes
Replace `Assign`:

```python
@dataclass
class Assign(Node):
    target: Name | Index
    value: Node
```

Add `Text`, `ListOf`, `Index`:

```python
@dataclass
class Text(Node):
    value: str


@dataclass
class ListOf(Node):
    items: list[Node]


@dataclass
class Index(Node):
    target: Node
    index: Node
```
:::

:::solution flint/parser.py, what changes
Replace in `class Parser`: `type_name`, `statement`, `unary`, `primary`:

```python
    def type_name(self) -> str:
        if self.accept("["):
            inner = self.type_name()
            self.expect("]")
            return f"[{inner}]"
        return self.expect("name", "a type").text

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
                if not isinstance(value, n.Name | n.Index):
                    raise FlintError(
                        "only a variable or a list element can be changed", start.line, start.column
                    )
                node = n.Assign(value, self.expression(), **place)
            else:
                node = n.ExprStatement(value, **place)
        self.expect(";")
        return node

    def unary(self) -> n.Node:
        token = self.token
        if token.kind in ("-", "not"):
            self.advance()
            self.go_deeper()
            right = self.expression(STRENGTH["=="]) if token.kind == "not" else self.unary()
            self.depth -= 1
            return n.Unary(token.kind, right, line=token.line, column=token.column)
        return self.postfix()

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
        if self.accept("string"):
            return n.Text(self.unescape(token), **place)
        if self.accept("("):
            inner = self.expression()
            self.expect(")")
            return inner
        if self.accept("["):
            return n.ListOf(self.values_until("]"), **place)
        if self.accept("name"):
            if self.accept("("):
                return n.Call(token.text, self.values_until(")"), **place)
            return n.Name(token.text, **place)
        raise self.error(f"expected a value, but found {self.found()}")
```

Add to `class Parser`: `postfix`, `unescape`:

```python
    def postfix(self) -> n.Node:
        node = self.primary()
        while start := self.accept("["):
            index = self.expression()
            self.expect("]")
            node = n.Index(node, index, line=start.line, column=start.column)
        return node

    def unescape(self, token: Token) -> str:
        text, result, i = token.text[1:-1], "", 0
        while i < len(text):
            if text[i] == "\\":
                i += 1
                if text[i] not in ESCAPES:
                    raise FlintError(f"unknown escape \\{text[i]}", token.line, token.column + i)
                result += ESCAPES[text[i]]
            else:
                result += text[i]
            i += 1
        return result
```

Add `ESCAPES`:

```python
ESCAPES = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
```
:::

:::solution flint/runtime.c, the whole file
```c
// runtime.c - the small part of every program that isn't made by the compiler
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

struct many { int64_t length; int64_t items[]; };             // a list
struct text { int64_t length; unsigned char bytes[]; };

void flint_main(void);

static _Noreturn void stop(int64_t line) {
    fprintf(stderr, ", line %" PRId64 "\n", line);
    exit(1);
}

void flint_print_int(int64_t n) { printf("%" PRId64 "\n", n); }
void flint_print_bool(int64_t n) { puts(n ? "true" : "false"); }
void flint_print_text(const struct text *t) {
    fwrite(t->bytes, 1, (size_t)t->length, stdout);
    putchar('\n');
}
void flint_put(int64_t byte) { putchar((unsigned char)byte); }
int64_t flint_read(void) { return getchar(); }

struct many *flint_list(int64_t length, int64_t value, int64_t line) {
    struct many *list = NULL;
    if (length >= 0 && length < INT64_MAX / 16) list = malloc(sizeof *list + (size_t)length * 8);
    if (!list) {
        fflush(stdout);
        fprintf(stderr, "a list can't have the length %" PRId64, length);
        stop(line);
    }
    list->length = length;
    for (int64_t i = 0; i < length; i++) list->items[i] = value;
    return list;    // never given back: programs in Flint are short
}

void flint_divide_error(int64_t line) {
    fflush(stdout);     // first what the program printed, then the error
    fprintf(stderr, "division by zero");
    stop(line);
}
void flint_index_error(int64_t index, int64_t length, int64_t line) {
    fflush(stdout);
    fprintf(stderr, "there is no element %" PRId64 ", the length is %" PRId64, index, length);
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
Add to `class Target`: `texts`:

```python
    def texts(self, texts: list[bytes]) -> None:
        """The texts of the program: the length, and then the bytes."""
        self.out(".data")
        for i, text in enumerate(texts):
            self.out(".p2align 3", f"flint_text{i}:", f".quad {len(text)}")
            if text:
                self.out(".byte " + ", ".join(map(str, text)))
        if not self.mac:
            self.out('.section .note.GNU-stack,"",%progbits')
```

Add to `class Arm64`: `text`, `pop_value`, `check_index`, `load_element`, `element_address`, `store_element`, `store_item`, `length`:

```python
    def text(self, index: int) -> None:
        page, rest = ("@PAGE", "@PAGEOFF") if self.mac else ("", "")
        low = "" if self.mac else ":lo12:"
        self.out(f"adrp x0, flint_text{index}{page}", f"add x0, x0, {low}flint_text{index}{rest}")

    def pop_value(self) -> None:
        self.pop(0)

    def check_index(self, line: int) -> None:
        """x0 = the index, and the list was pushed. Leaves the index in x0 and the list in x1."""
        fine = self.label()
        self.out("ldr x1, [sp], #16", "ldr x2, [x1]", "cmp x0, x2", f"b.lo {fine}")
        self.out("mov x1, x2")
        self.number(line, "x2")
        self.call("flint_index_error")
        self.place(fine)
        self.out("add x1, x1, #8")

    def load_element(self, byte: bool) -> None:
        self.out("ldrb w0, [x1, x0]" if byte else "ldr x0, [x1, x0, lsl #3]")

    def element_address(self) -> None:
        self.out("add x0, x1, x0, lsl #3")

    def store_element(self) -> None:
        """x0 = the value, and the address was pushed."""
        self.out("ldr x1, [sp], #16", "str x0, [x1]")

    def store_item(self, number: int) -> None:
        """Into the list that was pushed, which stays there."""
        self.out("ldr x1, [sp]", f"str x0, [x1, #{8 + number * 8}]")

    def length(self) -> None:
        self.out("ldr x0, [x0]")
```

Add to `class X86`: `text`, `pop_value`, `check_index`, `load_element`, `element_address`, `store_element`, `store_item`, `length`:

```python
    def text(self, index: int) -> None:
        self.out(f"lea rax, [rip + flint_text{index}]")

    def pop_value(self) -> None:
        self.out("mov rax, [rsp]", "add rsp, 16")

    def check_index(self, line: int) -> None:
        """rax = the index, and the list was pushed. Leaves the index in rax and the list in rcx."""
        fine = self.label()
        self.out("mov rcx, [rsp]", "add rsp, 16", "cmp rax, [rcx]", f"jb {fine}")
        self.out("mov rdi, rax", "mov rsi, [rcx]")
        self.number(line, "rdx")
        self.call("flint_index_error")
        self.place(fine)
        self.out("add rcx, 8")

    def load_element(self, byte: bool) -> None:
        self.out("movzx eax, byte ptr [rcx + rax]" if byte else "mov rax, [rcx + rax*8]")

    def element_address(self) -> None:
        self.out("lea rax, [rcx + rax*8]")

    def store_element(self) -> None:
        self.out("mov rcx, [rsp]", "add rsp, 16", "mov [rcx], rax")

    def store_item(self, number: int) -> None:
        self.out("mov rcx, [rsp]", f"mov [rcx + {8 + number * 8}], rax")

    def length(self) -> None:
        self.out("mov rax, [rax]")
```

Delete `end` in `Target`.
:::

:::solution test_flint.py, what changes
Add to `GOOD`:

```python
(
    'print("caf\u00e9"); print(len("caf\u00e9")); print("a\\"b\\\\"); print("abc"[1]); print("");',
    'caf\u00e9\n5\na"b\\\n98\n\n',
),
(
    "let a = [3, 1, 2]; a[1] = a[0] + a[2]; print(a[1]); print(len(a)); print(len([]));",
    "5\n3\n0\n",
),
(
    "fn fill(a: [int], v: int) { let i = 0; while i < len(a) { a[i] = v; i = i + 1; } } let a = list(4, 0); fill(a, 7); print(a[3]);",
    "7\n",
),
(
    "put(79); put(75); put(10); print(read()); print(read()); print(read());",
    "OK\n104\n105\n-1\n",
),
```

Add to `STOPS`:

```python
("let a = [1, 2];\nprint(a[2]);", "", "there is no element 2, the length is 2, line 2"),
(
    "let a = [1, 2];\nlet i = -1;\na[i] = 5;",
    "",
    "there is no element -1, the length is 2, line 3",
),
("print(len(list(-1, 0)));", "", "a list can't have the length -1, line 1"),
```

Add to `BAD`:

```python
("1 = 2;", "only a variable or a list element can be changed", 1, 1),
('print("a\\q");', "unknown escape \\q", 1, 9),
('let t = "abc"; t[0] = 1;', "a text can't be changed", 1, 17),
('print("a" == "a");', "text can't be compared", 1, 11),
("print([1]);", "[int] can't be printed", 1, 7),
("let n = 5; print(n[0]);", "int has no elements", 1, 19),
```

Take out of `BAD`:

```python
('1 = 2;', 'only a variable can be changed', 1, 1),
```

Replace in `class Tests`: `test_interpreter`:

```python
    def test_interpreter(self):
        for source, want in self.cases():
            with self.subTest(source=source):
                program = analyse(source)
                got = self.outcome(lambda output: interpret(program, output, io.BytesIO(b"hi")))
                self.assertEqual(got, want)
```
:::

> [!CHALLENGE]
> Add `==` for texts: first compare the lengths, and then byte by byte, in a new function of the runtime. Where does the checker have to allow it, and how does the code generator find out that it is a text comparison?

## Quick reference

| Value | In a variable | In memory |
|---|---|---|
| `int` | the number | |
| `bool` | 0 or 1 | |
| `text` | an address | length, then the bytes |
| `[int]` | an address | length, then 8 bytes for each number |

## Self-check

**Q1.** Why does a list store its length?

:::answer
For `len`, and above all for the check before each access. Without it, the program couldn't know where the list ends.
:::

**Q2.** How does one comparison catch both -1 and a number that is too large?

:::answer
It compares without a sign. The bits of -1 are all ones, which is the largest number without a sign. So it is "not lower" than any length.
:::

**Q3.** Why can the texts be stored in the program file, but not the lists?

:::answer
A text is known when the program is compiled, and it never changes. A list can be changed, its length may depend on the input, and each time the line runs there must be a new one.
:::
