---
title: "CP4: assembly, let the processor do it"
group: "Part 1: From text to a result"
summary: Turn the tree into assembly for ARM64 and x86-64 with a method that always works, link it with a runtime, and check it against the interpreter.
---
## What you'll build

The **code generator**. Now programs leave Python behind:

```flint
print(1 + 2 * 3);
print(100 / (7 - 7));
```

```text
$ python3 -m flint build sums.fl -o sums
$ ./sums
7
division by zero, line 2
```

And you can read what it wrote. This is the first line of the program, for a Mac with Apple silicon:

```flint
print(1 + 2 * 3);
```

```text
$ python3 -m flint asm one.fl --target arm64-macos
    .text
    .globl _flint_main
    .p2align 2
_flint_main:
    sub sp, sp, #16
    stp x29, x30, [sp]
    mov x29, sp
    mov x0, #1
    str x0, [sp, #-16]!
    mov x0, #2
    str x0, [sp, #-16]!
    mov x0, #3
    mov x1, x0
    ldr x0, [sp], #16
    mul x0, x0, x1
    mov x1, x0
    ldr x0, [sp], #16
    add x0, x0, x1
    str x0, [sp, #-16]!
    ldr x0, [sp], #16
    bl _flint_print_int
    mov sp, x29
    ldp x29, x30, [sp]
    add sp, sp, #16
    ret
```

## What you'll learn

- To generate code for any expression, however large
- The stack as a place for results that must wait
- To support two processors with one code generator
- The rules for calling a function

## Step 1: a simple rule

A processor has only a few registers, and an expression can be as long as you like. How do you decide what goes where? In this lesson we don't. There is one rule, and it always works:

> The code for an expression leaves its value in `x0`.

For a number, that is one instruction. For `a + b`:

1. the code for `a`, which leaves its value in `x0`
2. put `x0` on the **stack**, because the next step needs `x0` for itself
3. the code for `b`, which leaves its value in `x0`
4. take the first value back from the stack, and add

The **stack** is a part of memory where the last thing you put on top is the first one you get back. `a` and `b` may be large expressions that use the stack too. It works out, because each of them takes away exactly what it put there.

That is all, and it is the same walk through the tree as in the interpreter. Only this time we don't do the work. We write down how to do it:

```python
def value(self, node: n.Node) -> None:
    """Write code that leaves the value in the first register."""
    t = self.target
    match node:
        case n.Number(value) | n.Bool(value):
            t.number(int(value))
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
```

The result is slow code with many needless steps. But it is easy to trust. CP9 and CP10 build a better one, and then this simple one is still there to compare with.

## Step 2: two processors, one generator

The code generator never mentions a register. It only says `push` or `number(42)`, and a **target** knows how to say that in one kind of assembly:

```python
class Target:
    """What both processors share. macOS puts a _ in front of every name that C can see."""

    def __init__(self, mac: bool):
        self.mac = mac
        self.lines: list[str] = []
        self.labels = 0

    def out(self, *lines: str) -> None:
        self.lines += [line if line.endswith(":") else "    " + line for line in lines]

    def symbol(self, name: str) -> str:
        return "_" + name if self.mac else name

    def label(self) -> str:
        self.labels += 1
        return f"L{self.labels}"

    def place(self, label: str) -> None:
        self.out(f"{label}:")

    def end(self) -> None:
        if not self.mac:
            self.out('.section .note.GNU-stack,"",%progbits')
```

`out` collects lines, and indents everything that isn't a label. A **label** is a name for a place in the code, and each one must be different, so `label` counts them.

Now the part for ARM64:

```python
class Arm64(Target):
    """Values are worked out in x0. The left side of an operation arrives in x1."""

    INPUTS = ["x0", "x1", "x2", "x3", "x4", "x5"]
    CONDITIONS = {"==": "eq", "!=": "ne", "<": "lt", "<=": "le", ">": "gt", ">=": "ge"}

    def begin(self) -> None:
        self.out(".text")

    def enter(self, name: str) -> None:
        self.frame = 16
        name = self.symbol(name)
        self.out(f".globl {name}", ".p2align 2", f"{name}:")
        self.out(f"sub sp, sp, #{self.frame}", "stp x29, x30, [sp]", "mov x29, sp")

    def leave(self) -> None:
        self.out("mov sp, x29", "ldp x29, x30, [sp]", f"add sp, sp, #{self.frame}", "ret")

    def number(self, value: int, to: str = "x0") -> None:
        """One instruction for a small number, or up to four pieces of 16 bits."""
        if -65536 < value < 65536:
            self.out(f"mov {to}, #{value}")
            return
        pieces = [(value >> shift & 0xFFFF, shift) for shift in (0, 16, 32, 48)]
        first, *others = [p for p in pieces if p[0]]
        self.out(f"movz {to}, #{first[0]}, lsl #{first[1]}")
        for piece, shift in others:
            self.out(f"movk {to}, #{piece}, lsl #{shift}")

    def push(self) -> None:
        self.out("str x0, [sp, #-16]!")

    def pop(self, number: int) -> None:
        """Into the register of input `number`."""
        self.out(f"ldr x{number}, [sp], #16")

    def negate(self) -> None:
        self.out("neg x0, x0")

    def invert(self) -> None:
        self.out("eor x0, x0, #1")

    def binary(self, op: str, line: int) -> None:
        """x0 = (what was pushed) op x0"""
        self.out("mov x1, x0", "ldr x0, [sp], #16")
        if op in self.CONDITIONS:
            self.out("cmp x0, x1", f"cset x0, {self.CONDITIONS[op]}")
        elif op in ("/", "%"):
            fine = self.label()
            self.out(f"cbnz x1, {fine}")
            self.number(line)
            self.call("flint_divide_error")
            self.place(fine)
            if op == "/":
                self.out("sdiv x0, x0, x1")
            else:
                self.out("sdiv x2, x0, x1", "msub x0, x2, x1, x0")
        else:
            self.out(f"{ {'+': 'add', '-': 'sub', '*': 'mul'}[op] } x0, x0, x1")

    def call(self, name: str) -> None:
        self.out(f"bl {self.symbol(name)}")
```

| Instruction | What it does |
|---|---|
| `mov x0, #5` | x0 = 5 |
| `movz x0, #1, lsl #16` | x0 = 1 × 2¹⁶, everything else 0 |
| `movk x0, #7` | replaces the lowest 16 bits, and keeps the rest |
| `str x0, [sp, #-16]!` | makes room on the stack and stores `x0` there |
| `ldr x1, [sp], #16` | loads it from there, and gives the room back |
| `add`, `sub`, `mul`, `sdiv` | calculate with two registers |
| `msub x0, x2, x1, x0` | x0 = x0 - x2 × x1, which gives the remainder |
| `cmp x0, x1` | compares, and remembers the result |
| `cset x0, lt` | x0 = 1 if the comparison said "less than", or else 0 |
| `cbnz x1, L1` | jumps to `L1` if `x1` isn't 0 |

Each `push` takes 16 bytes, although 8 would be enough for a number. On ARM64, `sp` must always be a multiple of 16 when memory is used through it.

:::details The same for x86-64
```python
class X86(Target):
    """Values are worked out in rax. The left side of an operation arrives there too."""

    INPUTS = ["rdi", "rsi", "rdx", "rcx", "r8", "r9"]
    CONDITIONS = {"==": "e", "!=": "ne", "<": "l", "<=": "le", ">": "g", ">=": "ge"}

    def begin(self) -> None:
        self.out(".intel_syntax noprefix", ".text")

    def enter(self, name: str) -> None:
        name = self.symbol(name)
        self.out(f".globl {name}", f"{name}:", "push rbp", "mov rbp, rsp")

    def leave(self) -> None:
        self.out("mov rsp, rbp", "pop rbp", "ret")

    def number(self, value: int, to: str = "rax") -> None:
        self.out(f"movabs {to}, {value}")

    def push(self) -> None:
        self.out("sub rsp, 16", "mov [rsp], rax")  # 16 bytes, so that calls find the stack in order

    def pop(self, number: int) -> None:
        self.out(f"mov {self.INPUTS[number]}, [rsp]", "add rsp, 16")

    def negate(self) -> None:
        self.out("neg rax")

    def invert(self) -> None:
        self.out("xor rax, 1")

    def binary(self, op: str, line: int) -> None:
        self.out("mov rcx, rax", "mov rax, [rsp]", "add rsp, 16")
        if op in self.CONDITIONS:
            self.out("cmp rax, rcx", f"set{self.CONDITIONS[op]} al", "movzx eax, al")
        elif op in ("/", "%"):
            fine = self.label()
            self.out("test rcx, rcx", f"jne {fine}")
            self.number(line, "rdi")
            self.call("flint_divide_error")
            self.place(fine)
            self.out("cqo", "idiv rcx")
            if op == "%":
                self.out("mov rax, rdx")
        else:
            self.out(f"{ {'+': 'add', '-': 'sub', '*': 'imul'}[op] } rax, rcx")

    def call(self, name: str) -> None:
        self.out(f"call {self.symbol(name)}")
```

| Instruction | What it does |
|---|---|
| `movabs rax, 5` | rax = 5, for any number of 64 bits |
| `mov [rsp], rax` | stores `rax` where `rsp` points |
| `add rax, rcx` | rax = rax + rcx |
| `cqo`, `idiv rcx` | divides `rax` by `rcx`: the result is in `rax`, and the remainder in `rdx` |
| `cmp`, `setl al`, `movzx eax, al` | compare, then 1 or 0 in `rax` |
| `test rcx, rcx`, `jne L1` | jumps to `L1` if `rcx` isn't 0 |
:::

## Step 3: large numbers

An ARM64 instruction has 32 bits, so a number of 64 bits can't fit into it. `mov` has room for 16. Larger numbers are put together from up to four pieces, and pieces that are 0 are left out:

```python
def number(self, value: int, to: str = "x0") -> None:
    """One instruction for a small number, or up to four pieces of 16 bits."""
    if -65536 < value < 65536:
        self.out(f"mov {to}, #{value}")
        return
    pieces = [(value >> shift & 0xFFFF, shift) for shift in (0, 16, 32, 48)]
    first, *others = [p for p in pieces if p[0]]
    self.out(f"movz {to}, #{first[0]}, lsl #{first[1]}")
    for piece, shift in others:
        self.out(f"movk {to}, #{piece}, lsl #{shift}")
```

`value >> shift & 0xFFFF` moves the wanted piece to the right end and cuts off the rest. For 1000000, that makes two instructions:

```text
movz x0, #16960, lsl #0
movk x0, #15, lsl #16        15 × 65536 + 16960 = 1000000
```

## Step 4: dividing by zero

On ARM64, dividing by 0 just gives 0. On x86-64, it ends the program with a signal. Our language says that it's an error with a line number. So the code generator writes a check before each division:

```asm
    cbnz x1, L1                // not 0: go on
    mov x0, #2                 // the line in the program
    bl _flint_divide_error     // prints the message and ends the program
L1:
    sdiv x0, x0, x1
```

This is the price of a safe language: two more instructions for each division. An optimizer can remove the check if it knows that the number isn't 0.

## Step 5: calling a function

Both systems have a rule for calls. The first input goes into `x0`, the second into `x1`, and so on. The result comes back in `x0`. (On x86-64: `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9`, and the result in `rax`.)

While we work out the second input, the first one must not be lost. So all of them go onto the stack first, and then into their registers:

```python
def call(self, node: n.Node, name: str, args: list[n.Node]) -> None:
    t = self.target
    for arg in args:
        self.value(arg)
        t.push()
    for i in reversed(range(len(args))):
        t.pop(i)
    match name:
        case "print":
            t.call("flint_print_int")
```

They come back in reverse order, because the last one is on top.

## Step 6: the runtime, and putting it together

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

`fprintf(stderr, ...)` prints to the error output. `exit(1)` ends the program with 1. And `main` checks at the end whether the output could really be written, for example if the disk is full.

The last part, `driver.py`, connects everything:

```python
def compile_source(source: str, target: str = "") -> str:
    """The assembly of a program."""
    program = parse(source)
    return generate(program, pick_target(target))

def build(source: str, output: Path) -> None:
    """Make a program that runs. cc turns the assembly into machine code and adds the runtime."""
    assembly = compile_source(source)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "program.s")
        path.write_text(assembly)
        command = ["cc", "-O2", str(path), str(RUNTIME), "-o", str(output)]
        subprocess.run(command, check=True)
```

`subprocess.run` starts `cc`. The assembly goes into a temporary folder that disappears by itself.

> [!NOTE]
> Compiled programs don't know types yet, so `print(1 < 2);` prints 1, where the interpreter prints `true`. The next lesson repairs that.

## Step 7: compare the two

The tests take the same list of programs as before. Each one now also has to give the same output when it's compiled:

```python
def test_compiled(self):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "program")
        for source, want in self.cases():
            with self.subTest(source=source):
                build(source, path)
                result = subprocess.run([path], input=b"hi", capture_output=True)
                self.assertEqual((result.stdout.decode(), result.stderr.decode().strip()), want)
```

## Practice

**1.** Look at the assembly for `1 + 2 + 3` and for `1 + (2 + 3)`. Which one needs more of the stack at the same time?

:::answer
The second. It puts 1 on the stack, and then 2 on top of it, before anything is added. The first adds 1 and 2 as soon as possible, so there is never more than one value waiting.
:::

**2.** `-5` is a `Unary` with a `Number` inside, so it needs two instructions. Give the code generator a special case for it.

:::solution
Put this case before the one for `n.Unary`:

```python
case n.Unary("-", n.Number(value)):
    t.number(-value)
```

Such small improvements are called peephole optimizations. They are easy to add and easy to get wrong, so write a test for each.
:::

**3.** Why does `call` pop the inputs only after all of them are worked out?

:::answer
Working out an input uses `x0` and `x1`, and it may even call another function. Anything that was already in its final register would be overwritten.
:::

## Project solution

> [!PROJECT]
> Add the four new files, and get all tests to pass. Then look at the assembly for a few expressions, and follow one of them by hand, instruction by instruction, with a piece of paper as the stack.

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 5 tests in 0.427s

OK
```

:::solution flint/codegen.py, new
```python
"""Walk the tree and write assembly. Simple and slow code, but easy to trust."""

from . import nodes as n
from .targets import Target


class CodeGenerator:
    def __init__(self, program: n.Program, target: Target):
        self.program, self.target = program, target

    def generate(self) -> str:
        t = self.target
        t.begin()
        self.function("flint_main", self.program.body)
        t.end()
        return "\n".join(t.lines) + "\n"

    def function(self, symbol: str, body: list[n.Node]) -> None:
        self.target.enter(symbol)
        self.block(body)
        self.target.leave()

    # Statements

    def block(self, body: list[n.Node]) -> None:
        for node in body:
            self.statement(node)

    def statement(self, node: n.Node) -> None:
        t = self.target
        match node:
            case n.ExprStatement(value):
                self.value(value)

    # Expressions

    def value(self, node: n.Node) -> None:
        """Write code that leaves the value in the first register."""
        t = self.target
        match node:
            case n.Number(value) | n.Bool(value):
                t.number(int(value))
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
                t.call("flint_print_int")


def generate(program: n.Program, target: Target) -> str:
    return CodeGenerator(program, target).generate()
```
:::

:::solution flint/driver.py, new
```python
"""From a file to a running program."""

import subprocess
import tempfile
from pathlib import Path

from .codegen import generate
from .parser import parse
from .targets import pick_target

RUNTIME = Path(__file__).with_name("runtime.c")


def compile_source(source: str, target: str = "") -> str:
    """The assembly of a program."""
    program = parse(source)
    return generate(program, pick_target(target))


def build(source: str, output: Path) -> None:
    """Make a program that runs. cc turns the assembly into machine code and adds the runtime."""
    assembly = compile_source(source)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "program.s")
        path.write_text(assembly)
        command = ["cc", "-O2", str(path), str(RUNTIME), "-o", str(output)]
        subprocess.run(command, check=True)
```
:::

:::solution flint/runtime.c, new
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

:::solution flint/targets.py, new
```python
"""How each processor says the few things the compiler needs."""

import platform

from .errors import FlintError


class Target:
    """What both processors share. macOS puts a _ in front of every name that C can see."""

    def __init__(self, mac: bool):
        self.mac = mac
        self.lines: list[str] = []
        self.labels = 0

    def out(self, *lines: str) -> None:
        self.lines += [line if line.endswith(":") else "    " + line for line in lines]

    def symbol(self, name: str) -> str:
        return "_" + name if self.mac else name

    def label(self) -> str:
        self.labels += 1
        return f"L{self.labels}"

    def place(self, label: str) -> None:
        self.out(f"{label}:")

    def end(self) -> None:
        if not self.mac:
            self.out('.section .note.GNU-stack,"",%progbits')


class Arm64(Target):
    """Values are worked out in x0. The left side of an operation arrives in x1."""

    INPUTS = ["x0", "x1", "x2", "x3", "x4", "x5"]
    CONDITIONS = {"==": "eq", "!=": "ne", "<": "lt", "<=": "le", ">": "gt", ">=": "ge"}

    def begin(self) -> None:
        self.out(".text")

    def enter(self, name: str) -> None:
        self.frame = 16
        name = self.symbol(name)
        self.out(f".globl {name}", ".p2align 2", f"{name}:")
        self.out(f"sub sp, sp, #{self.frame}", "stp x29, x30, [sp]", "mov x29, sp")

    def leave(self) -> None:
        self.out("mov sp, x29", "ldp x29, x30, [sp]", f"add sp, sp, #{self.frame}", "ret")

    def number(self, value: int, to: str = "x0") -> None:
        """One instruction for a small number, or up to four pieces of 16 bits."""
        if -65536 < value < 65536:
            self.out(f"mov {to}, #{value}")
            return
        pieces = [(value >> shift & 0xFFFF, shift) for shift in (0, 16, 32, 48)]
        first, *others = [p for p in pieces if p[0]]
        self.out(f"movz {to}, #{first[0]}, lsl #{first[1]}")
        for piece, shift in others:
            self.out(f"movk {to}, #{piece}, lsl #{shift}")

    def push(self) -> None:
        self.out("str x0, [sp, #-16]!")

    def pop(self, number: int) -> None:
        """Into the register of input `number`."""
        self.out(f"ldr x{number}, [sp], #16")

    def negate(self) -> None:
        self.out("neg x0, x0")

    def invert(self) -> None:
        self.out("eor x0, x0, #1")

    def binary(self, op: str, line: int) -> None:
        """x0 = (what was pushed) op x0"""
        self.out("mov x1, x0", "ldr x0, [sp], #16")
        if op in self.CONDITIONS:
            self.out("cmp x0, x1", f"cset x0, {self.CONDITIONS[op]}")
        elif op in ("/", "%"):
            fine = self.label()
            self.out(f"cbnz x1, {fine}")
            self.number(line)
            self.call("flint_divide_error")
            self.place(fine)
            if op == "/":
                self.out("sdiv x0, x0, x1")
            else:
                self.out("sdiv x2, x0, x1", "msub x0, x2, x1, x0")
        else:
            self.out(f"{ {'+': 'add', '-': 'sub', '*': 'mul'}[op] } x0, x0, x1")

    def call(self, name: str) -> None:
        self.out(f"bl {self.symbol(name)}")


class X86(Target):
    """Values are worked out in rax. The left side of an operation arrives there too."""

    INPUTS = ["rdi", "rsi", "rdx", "rcx", "r8", "r9"]
    CONDITIONS = {"==": "e", "!=": "ne", "<": "l", "<=": "le", ">": "g", ">=": "ge"}

    def begin(self) -> None:
        self.out(".intel_syntax noprefix", ".text")

    def enter(self, name: str) -> None:
        name = self.symbol(name)
        self.out(f".globl {name}", f"{name}:", "push rbp", "mov rbp, rsp")

    def leave(self) -> None:
        self.out("mov rsp, rbp", "pop rbp", "ret")

    def number(self, value: int, to: str = "rax") -> None:
        self.out(f"movabs {to}, {value}")

    def push(self) -> None:
        self.out("sub rsp, 16", "mov [rsp], rax")  # 16 bytes, so that calls find the stack in order

    def pop(self, number: int) -> None:
        self.out(f"mov {self.INPUTS[number]}, [rsp]", "add rsp, 16")

    def negate(self) -> None:
        self.out("neg rax")

    def invert(self) -> None:
        self.out("xor rax, 1")

    def binary(self, op: str, line: int) -> None:
        self.out("mov rcx, rax", "mov rax, [rsp]", "add rsp, 16")
        if op in self.CONDITIONS:
            self.out("cmp rax, rcx", f"set{self.CONDITIONS[op]} al", "movzx eax, al")
        elif op in ("/", "%"):
            fine = self.label()
            self.out("test rcx, rcx", f"jne {fine}")
            self.number(line, "rdi")
            self.call("flint_divide_error")
            self.place(fine)
            self.out("cqo", "idiv rcx")
            if op == "%":
                self.out("mov rax, rdx")
        else:
            self.out(f"{ {'+': 'add', '-': 'sub', '*': 'imul'}[op] } rax, rcx")

    def call(self, name: str) -> None:
        self.out(f"call {self.symbol(name)}")


def pick_target(name: str = "") -> Target:
    """A target by name, such as arm64-macos, or the one for this computer."""
    if not name:
        machine = "arm64" if platform.machine() in ("arm64", "aarch64") else "x86-64"
        name = f"{machine}-{'macos' if platform.system() == 'Darwin' else 'linux'}"
    machine, _, system = name.rpartition("-")
    if machine not in ("arm64", "x86-64") or system not in ("macos", "linux"):
        raise FlintError(f"there is no target {name!r}", 0, 0)
    return (Arm64 if machine == "arm64" else X86)(system == "macos")
```
:::

:::solution flint/__main__.py, what changes
The imports at the top:

```python
import argparse
import sys
from pathlib import Path
from .driver import build, compile_source
from .errors import FlintError
from .interpreter import interpret
from .lexer import tokenize
from .nodes import show
from .parser import parse
```

Replace `main`:

```python
def main() -> int:
    commands = ["tokens", "tree", "run", "asm", "build"]
    parser = argparse.ArgumentParser(prog="flint", description="The Flint compiler.")
    parser.add_argument("command", choices=commands)
    parser.add_argument("file", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="where build puts the program")
    parser.add_argument("--target", default="", help="for asm, such as arm64-macos or x86-64-linux")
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
    elif args.command == "asm":
        print(compile_source(source, args.target), end="")
    elif args.command == "build":
        build(source, args.output or args.file.with_suffix(""))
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
from flint.driver import build
from flint.errors import FlintError
from flint.interpreter import interpret
from flint.lexer import tokenize
from flint.nodes import show
from flint.parser import parse
```

Add to `class Tests`: `test_compiled`:

```python
    def test_compiled(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "program")
            for source, want in self.cases():
                with self.subTest(source=source):
                    build(source, path)
                    result = subprocess.run([path], input=b"hi", capture_output=True)
                    self.assertEqual((result.stdout.decode(), result.stderr.decode().strip()), want)
```
:::

> [!CHALLENGE]
> If the right side of an operation is a plain number, the stack isn't needed: work out the left side, put the number into `x1`, and calculate. Add a method for that to both targets. How many instructions does `1 + 2 * 3 - 4` need before and after?

## Quick reference

| Idea | ARM64 | x86-64 |
|---|---|---|
| Result of an expression | `x0` | `rax` |
| Save it for later | `str x0, [sp, #-16]!` | `sub rsp, 16` and `mov [rsp], rax` |
| Inputs of a call | `x0`, `x1`, `x2` ... | `rdi`, `rsi`, `rdx` ... |
| Comparison to 0 or 1 | `cmp` and `cset` | `cmp`, `setl` and `movzx` |
| Name of a C function on macOS | `_` in front | `_` in front |

## Self-check

**Q1.** Why does the interpreter's `value` function look so much like the code generator's?

:::answer
Both walk the same tree in the same order. The interpreter does each step at once, and the generator writes down the instruction that will do it later.
:::

**Q2.** What would go wrong if `a + b` didn't put `a` on the stack?

:::answer
The code for `b` would overwrite `x0`, and the result would be `b + b`.
:::

**Q3.** What is needed to support a third processor?

:::answer
One more class with the same methods as `Arm64` and `X86`. The lexer, the parser and the code generator don't change.
:::
