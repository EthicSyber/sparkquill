---
title: "CP11: let the computer look for your mistakes"
group: "Part 3: A good compiler"
summary: Write a program that invents thousands of programs, compare all versions of your compiler with each other, find two real bugs, and shrink the failing programs until you can read them.
---
## What you'll build

A **fuzzer**. It invents programs, runs each one in the interpreter and compiled, and stops when the results differ:

```text
$ python3 -m flint.fuzz 0 100
100 programs, no difference
```

That's how it ends when all is well. The first time, it didn't.

## What you'll learn

- To invent programs that are random, but always correct
- Differential testing: comparing without knowing the right answer
- To repeat a random test exactly
- To shrink a failing program by machine
- Why unusual numbers find more than random ones

## Step 1: the idea

You have written about 30 test programs. Each one tests what you **thought of**. The mistakes are in the places you didn't think of.

A computer can write thousands of programs. But who says what they should print? Nobody has to. We have an interpreter and two compiled versions. If they don't agree, at least one is wrong. That's called **differential testing**. With this method, people have found hundreds of bugs in the C compilers that the whole world uses.

## Step 2: invent a program

The program has to be correct, or the checker rejects it and nothing is tested. So we don't throw letters together. We build the program from its rules, the way the parser reads it:

```python
def number(self, depth: int) -> str:
    if depth <= 0 or self.random.random() < 0.25:
        choices = [self.random.choice(SPECIAL), str(self.random.randrange(100))]
        return self.random.choice(choices + self.numbers[-3:])
    a = self.number(depth - 1)
    match self.random.randrange(9):
        case 0:
            return f"-({a})"
        case 1:
            return (
                f"items[({a}) % 4 * (({a}) % 4)]"
                if self.random.random() < 0.97
                else f"items[{a}]"
            )
        case 2 if self.functions:
            name, inputs = self.random.choice(self.functions)
            return f"{name}({', '.join(['items'] + [self.number(depth - 2) for _ in range(inputs)])})"
        case 3:
            # Usually by a plain number: a division by zero would end the program too early.
            b = self.pick("-1", "2", "7", "10", self.number(depth - 1))
            return f"({a} {self.pick('/', '%')} {b})"
        case _:
            return f"({a} {self.pick('+', '-', '*')} {self.number(depth - 1)})"
```

`depth` gets smaller with each call, so the expression ends at some point. The inventor remembers which variables exist, so that it never uses an unknown one.

Look at `SPECIAL`:

```python
SPECIAL = ["0", "1", "2", "-1", "7", "8", "10", "255", "4096", "4294967296",
           "9223372036854775807", "(-9223372036854775807 - 1)"]  # fmt: skip
```

Mistakes live at the **edges**: 0, 1, -1, the largest and the smallest number, and the sizes at which another instruction is needed, such as 4096. A random number of 64 bits is almost never one of them. So we help chance along. For the same reason, most divisions are by a plain number: a program that divides by 0 in its third line tests nothing after it.

A program must also **end**. That's why every loop counts up to a small number, and nothing else in the block may change its counter:

```python
case 7:
    counter = f"v{self.names}"
    self.names += 1
    self.numbers.append(counter)
    self.fixed.add(counter)
    body = self.block(depth - 1, f" {counter} = {counter} + 1;")
    self.numbers.remove(counter)
    return f"let {counter} = 0;\nwhile {counter} < {self.random.randrange(1, 6)} {body}"
```

## Step 3: repeat it exactly

`random.Random(seed)` gives numbers that look random but always come in the same order for the same `seed`. So "seed 56" is enough to get exactly the same program again. A random test that can't be repeated is worth very little.

## Step 4: compare

```python
def expected(source: str) -> tuple[int, bytes, str]:
    """What the program must do: its exit code, its output and its error message."""
    program, output = parse(source), io.BytesIO()
    check(program)
    try:
        interpret(program, output, io.BytesIO())
    except FlintError as error:
        return 1, output.getvalue(), f"{error.message}, line {error.line}\n"
    return 0, output.getvalue(), ""

def difference(source: str) -> str:
    """The first version that doesn't do the same as the interpreter, or nothing."""
    want = expected(source)
    with tempfile.TemporaryDirectory() as folder:
        for simple in (True, False):
            path = Path(folder, "simple" if simple else "optimized")
            build(source, path, simple)
            result = subprocess.run([path], capture_output=True, timeout=10)
            got = (result.returncode, result.stdout, result.stderr.decode())
            if got != want:
                return f"{path.name}: {got}, expected {want}"
    return ""
```

Programs that stop with an error are welcome too. All versions have to print the same lines before it, and give the same message with the same line number. The exit code is compared too. A program that crashes without printing anything would go unnoticed otherwise.

## Step 5: shrink it

The first failing program had 37 lines of nonsense, and the shrinker left three. Which of them matter? This too is work for a machine: leave out some lines, and see whether it still fails.

```python
def shrink(source: str, fails: Callable[[str], bool]) -> str:
    """Leave out lines, many at a time and then fewer, and keep every version that still fails."""
    lines = source.split("\n")
    before = len(lines)
    size = before // 2
    while size > 0:
        start, found = 0, False
        while start < len(lines):
            shorter = lines[:start] + lines[start + size :]
            try:
                keep = fails("\n".join(shorter))
            except FlintError:
                keep = False  # not a correct program any more
            if keep:
                lines, found = shorter, True
            else:
                start += size if size > 4 else 1
        if not found or size > 1:
            size //= 2
        if size == 0 and len(lines) < before:  # it got smaller, so try once more from the start
            before = len(lines)
            size = before // 2
    return "\n".join(lines)
```

It begins with half of the program at once, then a quarter, and so on down to single lines. If that made it smaller, it begins again. If the shorter program isn't correct any more, the checker raises an error, and the lines stay.

## Step 6: the first find

If you've followed the lessons so far, your compiler has a bug on x86-64 since CP4. This is the end of what the fuzzer prints for seed 56, already shrunk:

```text
$ python3 -m flint.fuzz 56 1
let v0 = ((5 * (4294967296 * -1)) + (((-9223372036854775807 - 1) / -1) / (7 % 5)));
if ((57 + 97) == (16 - v0)) {
}
seed 56: simple: (-8, b'', ''), expected (0, b'', '')
```

The interesting part is in the middle. An exit code of -8 means that signal 8 ended the program. Tidied up by hand:

```flint
let least = -9223372036854775807 - 1;
let m = -1;
print(least / m);
```

```text
$ python3 -m flint run least.fl
-9223372036854775808
```

```text
$ python3 -m flint build --simple least.fl -o least
$ ./least
Floating point exception
```

The exact result would be 9223372036854775808, which is one more than fits into 64 bits. Our language says that numbers wrap around, so the interpreter gives the smallest number again. ARM64 does the same. But the `idiv` of x86-64 stops the program instead. (Linux calls this a "Floating point exception", although no such number is involved.)

With the optimizer, this short program works, because the compiler does the division itself. As soon as the numbers are only known while the program runs, that version crashes too.

It would have taken a very lucky person to think of that test. For the fuzzer, both numbers are in `SPECIAL`.

The repair: dividing by -1 is the same as changing the sign, and the remainder is always 0.

```python
self.out("test rcx, rcx", f"jne {fine}")
self.number(line, "rdi")
self.call("flint_divide_error")
self.place(fine)
self.out("cmp rcx, -1", f"jne {normal}")  # idiv fails for the smallest number / -1
self.out("neg rax" if op == "/" else "xor eax, eax", f"jmp {done}")
self.place(normal)
self.out("cqo", "idiv rcx")
if op == "%":
    self.out("mov rax, rdx")
self.place(done)
```

> [!NOTE]
> If your computer has an ARM64 processor, you won't see this crash. The bug is in the assembly for the other one. That's a good reason to run tests on every system that you support.

## Step 7: the second find

The other bug was in my first version of the allocator, and CP10 already tells about it: an input that nobody read had no life of its own. Try it. In `lives`, change the line to this, and let the fuzzer run:

```python
result = {reg: Life(reg, -1, -1) for reg in code.params}
```

It takes only seconds to fail. Shrunk, the program is small enough to see the reason: a function with several inputs, of which some are never used. Then change it back.

> [!TIP]
> Every bug that the fuzzer finds becomes a normal test, in its shrunk form. The list of tests grows, and the same mistake can't come back unnoticed.

## Practice

**1.** The inventor makes no texts. What would you have to add, and what should the programs do with them?

:::answer
A variable with a random text at the start, and two new cases in `number`: `len(t)`, and `t[i]` with an index that is usually valid. Printing the text would test the output too. Include the empty text, and letters outside of ASCII.
:::

**2.** All versions agree on 10,000 programs. What do you know now, and what don't you?

:::answer
That mistakes are rare in the kinds of programs that the inventor writes. You know nothing about things that it never writes, such as texts, `put`, very long functions or deep recursion. And a mistake that is in all versions, for example in the parser, can't be found this way.
:::

**3.** Why does `difference` have a time limit for each program?

:::answer
A wrong jump can turn a loop into an endless one. Without the limit, the whole test would stand still at the most interesting moment.
:::

## Project solution

> [!PROJECT]
> Add the fuzzer and the shrinker, and let them look for differences **before** you repair the division. Then repair it, and let a few thousand programs run while you do something else:
>
> `python3 -m flint.fuzz 1000 5000`

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 8 tests in 11.126s

OK
```

:::solution flint/fuzz.py, new
```python
"""Invent programs, and compare what the interpreter and the compiled versions do."""

import io
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from .checker import check
from .driver import build
from .errors import FlintError
from .interpreter import interpret
from .parser import parse
from .shrink import shrink

SPECIAL = ["0", "1", "2", "-1", "7", "8", "10", "255", "4096", "4294967296",
           "9223372036854775807", "(-9223372036854775807 - 1)"]  # fmt: skip


class Inventor:
    """Writes a random program that is always correct and always ends."""

    def __init__(self, seed: int):
        self.random = random.Random(seed)
        self.names = 0
        self.functions: list[tuple[str, int]] = []  # name and number of inputs
        self.numbers: list[str] = []  # the variables that exist right now
        self.fixed: set[str] = set()  # loop counters, which only the loop may change

    def pick(self, *choices):
        return self.random.choice(choices)

    def number(self, depth: int) -> str:
        if depth <= 0 or self.random.random() < 0.25:
            choices = [self.random.choice(SPECIAL), str(self.random.randrange(100))]
            return self.random.choice(choices + self.numbers[-3:])
        a = self.number(depth - 1)
        match self.random.randrange(9):
            case 0:
                return f"-({a})"
            case 1:
                return (
                    f"items[({a}) % 4 * (({a}) % 4)]"
                    if self.random.random() < 0.97
                    else f"items[{a}]"
                )
            case 2 if self.functions:
                name, inputs = self.random.choice(self.functions)
                return f"{name}({', '.join(['items'] + [self.number(depth - 2) for _ in range(inputs)])})"
            case 3:
                # Usually by a plain number: a division by zero would end the program too early.
                b = self.pick("-1", "2", "7", "10", self.number(depth - 1))
                return f"({a} {self.pick('/', '%')} {b})"
            case _:
                return f"({a} {self.pick('+', '-', '*')} {self.number(depth - 1)})"

    def test(self, depth: int) -> str:
        if depth > 0 and self.random.random() < 0.4:
            a, b = self.test(depth - 1), self.test(depth - 1)
            return self.pick(f"({a} and {b})", f"({a} or {b})", f"(not {a})", f"({a} == {b})")
        return f"({self.number(1)} {self.pick('<', '<=', '>', '>=', '==', '!=')} {self.number(1)})"

    def block(self, depth: int, inside: str) -> str:
        known = list(self.numbers)
        lines = [self.statement(depth) for _ in range(self.random.randrange(1, 5))]
        self.numbers = known
        return "{" + inside + "\n" + "\n".join(lines) + "\n}"

    def statement(self, depth: int) -> str:
        changeable = [name for name in self.numbers if name not in self.fixed]
        match self.random.randrange(8 if depth > 0 else 5):
            case 0:
                text = f"let v{self.names} = {self.number(3)};"
                self.numbers.append(f"v{self.names}")
                self.names += 1
                return text
            case 1 | 2 if changeable:
                return f"{self.random.choice(changeable)} = {self.number(3)};"
            case 3:
                return f"items[{self.random.randrange(10)}] = {self.number(3)};"
            case 5 | 6:
                other = f" else {self.block(depth - 1, '')}" if self.random.random() < 0.5 else ""
                return f"if {self.test(2)} {self.block(depth - 1, '')}{other}"
            case 7:
                counter = f"v{self.names}"
                self.names += 1
                self.numbers.append(counter)
                self.fixed.add(counter)
                body = self.block(depth - 1, f" {counter} = {counter} + 1;")
                self.numbers.remove(counter)
                return f"let {counter} = 0;\nwhile {counter} < {self.random.randrange(1, 6)} {body}"
        return f"print({self.pick(self.number(3), self.test(2))});"

    def program(self) -> str:
        parts = []
        for i in range(self.random.randrange(4)):
            inputs = self.random.randrange(1, 6)
            self.numbers = [f"p{k}" for k in range(inputs)]
            params = ", ".join(["items: [int]"] + [f"{name}: int" for name in self.numbers])
            body = self.block(1, "")[1:-1]
            parts.append(f"fn f{i}({params}) -> int {{{body}return {self.number(2)};\n}}")
            self.functions.append((f"f{i}", inputs))
        self.numbers = []
        parts.append("let items = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3];")
        parts += [self.statement(2) for _ in range(self.random.randrange(3, 12))]
        return "\n".join(parts) + "\nprint(items[0]);\n"


def expected(source: str) -> tuple[int, bytes, str]:
    """What the program must do: its exit code, its output and its error message."""
    program, output = parse(source), io.BytesIO()
    check(program)
    try:
        interpret(program, output, io.BytesIO())
    except FlintError as error:
        return 1, output.getvalue(), f"{error.message}, line {error.line}\n"
    return 0, output.getvalue(), ""


def difference(source: str) -> str:
    """The first version that doesn't do the same as the interpreter, or nothing."""
    want = expected(source)
    with tempfile.TemporaryDirectory() as folder:
        for simple in (True, False):
            path = Path(folder, "simple" if simple else "optimized")
            build(source, path, simple)
            result = subprocess.run([path], capture_output=True, timeout=10)
            got = (result.returncode, result.stdout, result.stderr.decode())
            if got != want:
                return f"{path.name}: {got}, expected {want}"
    return ""


def main() -> None:
    first, count = int(sys.argv[1]), int(sys.argv[2])
    for seed in range(first, first + count):
        source = Inventor(seed).program()
        if difference(source):
            source = shrink(source, lambda smaller: difference(smaller) != "")
            print(f"{source}\nseed {seed}: {difference(source)}")
            raise SystemExit(1)
    print(f"{count} programs, no difference")


if __name__ == "__main__":
    main()
```
:::

:::solution flint/shrink.py, new
```python
"""Make a failing program smaller, as long as it still fails."""

from collections.abc import Callable

from .errors import FlintError


def shrink(source: str, fails: Callable[[str], bool]) -> str:
    """Leave out lines, many at a time and then fewer, and keep every version that still fails."""
    lines = source.split("\n")
    before = len(lines)
    size = before // 2
    while size > 0:
        start, found = 0, False
        while start < len(lines):
            shorter = lines[:start] + lines[start + size :]
            try:
                keep = fails("\n".join(shorter))
            except FlintError:
                keep = False  # not a correct program any more
            if keep:
                lines, found = shorter, True
            else:
                start += size if size > 4 else 1
        if not found or size > 1:
            size //= 2
        if size == 0 and len(lines) < before:  # it got smaller, so try once more from the start
            before = len(lines)
            size = before // 2
    return "\n".join(lines)
```
:::

:::solution flint/machine.py, what changes
Replace in `class X86Writer`: `divide`:

```python
    def divide(self, step: Step) -> None:
        b = step.args[1]
        self.into("rcx", b)
        self.into("rax", step.args[0])
        if step.matters:
            self.out("test rcx, rcx", f"je {self.fails(step)}")
        normal, done = self.target.label(), self.target.label()
        if isinstance(b, Reg) or b == -1:
            self.out("cmp rcx, -1", f"jne {normal}")  # idiv fails for the smallest number / -1
            self.out("neg rax", "xor edx, edx", f"jmp {done}")
            self.target.place(normal)
        self.out("cqo", "idiv rcx")
        self.target.place(done)
        self.move(step.to, "rax" if step.kind == "/" else "rdx")
```
:::

:::solution flint/targets.py, what changes
Replace in `class X86`: `binary`:

```python
    def binary(self, op: str, line: int) -> None:
        self.out("mov rcx, rax", "mov rax, [rsp]", "add rsp, 16")
        if op in self.CONDITIONS:
            self.out("cmp rax, rcx", f"set{self.CONDITIONS[op]} al", "movzx eax, al")
        elif op in ("/", "%"):
            fine, normal, done = self.label(), self.label(), self.label()
            self.out("test rcx, rcx", f"jne {fine}")
            self.number(line, "rdi")
            self.call("flint_divide_error")
            self.place(fine)
            self.out("cmp rcx, -1", f"jne {normal}")  # idiv fails for the smallest number / -1
            self.out("neg rax" if op == "/" else "xor eax, eax", f"jmp {done}")
            self.place(normal)
            self.out("cqo", "idiv rcx")
            if op == "%":
                self.out("mov rax, rdx")
            self.place(done)
        else:
            self.out(f"{ {'+': 'add', '-': 'sub', '*': 'imul'}[op] } rax, rcx")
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
from flint.driver import build, compile_steps
from flint.errors import FlintError
from flint.fuzz import Inventor, difference
from flint.interpreter import interpret
from flint.lexer import tokenize
from flint.nodes import show
from flint.parser import parse
from flint.shrink import shrink
from flint.stepper import run_steps
```

Add to `GOOD`:

```python
(
    "let least = -9223372036854775807 - 1; let m = -1; print(least / m); print(least % m); print(7 / m);",
    "-9223372036854775808\n0\n-7\n",
),
```

Add to `class Tests`: `test_invented_programs`, `test_shrink`:

```python
    def test_invented_programs(self):
        for seed in range(20):
            with self.subTest(seed=seed):
                self.assertEqual(difference(Inventor(seed).program()), "")

    def test_shrink(self):
        self.assertEqual(shrink("a\nb\nc\nd\ne", lambda text: "b" in text and "d" in text), "b\nd")
```
:::

> [!CHALLENGE]
> Make the fuzzer faster. Most of the time goes into starting `cc` twice for each program. Put many invented programs into one file, as functions, and print a line between them. How many programs per minute do you get?

## Quick reference

| Word | Meaning |
|---|---|
| fuzzing | testing with a large number of invented inputs |
| differential testing | several programs for the same job must agree |
| oracle | whatever says what the right result is |
| seed | the start number that makes a random test repeatable |
| shrinking | making a failing input smaller while it still fails |
| regression test | a test that keeps an old mistake from coming back |

## Self-check

**Q1.** Why not simply use random letters as programs?

:::answer
Almost all of them would be rejected by the lexer or the parser. That tests the error messages, which is useful too, but it never reaches the code generator.
:::

**Q2.** How can a test work without anybody knowing the right answer?

:::answer
It doesn't ask whether the answer is right. It asks whether two answers are the same. If they differ, one of them must be wrong.
:::

**Q3.** The shrunk program is much shorter than the invented one. Is it certain that it shows the same bug?

:::answer
No. Shrinking keeps only "it fails", and on the way it may slip from one bug to another. So after a repair, run the original program again too.
:::
