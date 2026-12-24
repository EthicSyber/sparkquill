---
title: "CP9: steps, and making them fewer"
group: "Part 3: A good compiler"
summary: Put a form between the tree and the assembly, a list of small steps, and write an optimizer that works things out in advance, removes what nobody needs, and never changes the result.
---
## What you'll build

An **optimizer**. This program does a lot of work for a result that never changes:

```flint
let size = 8;
let area = size * size;
let twice = size * size * 2;
print(area + twice);
if area < 10 { print(1); }
```

Without it, the compiler makes these steps:

```text
$ python3 -m flint steps sq.fl --simple
flint_main()
    r0 = 8
    r1 = r0 * r0
    r2 = r1
    r3 = r0 * r0
    r4 = r3 * 2
    r5 = r4
    r6 = r2 + r5
    flint_print_int(r6)
    if r2 >= 10 jump L1
    flint_print_int(1)
L1:
L2:
    return
```

With it, these are left:

```text
$ python3 -m flint steps sq.fl
flint_main()
    flint_print_int(192)
    return
```

All of the arithmetic was done by the compiler.

## What you'll learn

- Why compilers use a form between the tree and the assembly
- Constant folding, copy propagation, and removing dead code
- Which values are still needed at some place: liveness
- To optimize without breaking anything

## Step 1: something in between

A tree is good for reading a program, but hard to improve. `n > 0` in a loop is one node, although it runs many times, and jumps aren't visible at all. Assembly is hard to improve too: it is full of registers, and it's different for each processor.

So most compilers have an **intermediate representation**, or IR, between the two. Ours is a list of **steps**. Each one does one small thing:

```python
@dataclass(frozen=True)
class Reg:
    """A register that doesn't exist yet. Later, each one gets a real register or a place in memory."""

    number: int

    def __str__(self) -> str:
        return f"r{self.number}"

@dataclass
class Step:
    """One step: `to` = `kind` of the `args`. `name` is a label, a function or a comparison."""

    kind: str
    to: Reg | None = None
    args: list[Operand] = field(default_factory=list)
    name: str = ""
    line: int = 0

    def __str__(self) -> str:
        args = ", ".join(map(str, self.args))
        match self.kind:
            case "label":
                return f"{self.name}:"
            case "jump":
                return f"    jump {self.name}"
            case kind if kind in COMPARE and self.to is None:
                return f"    if {self.args[0]} {kind} {self.args[1]} jump {self.name}"
            case kind if kind in ARITHMETIC:
                return f"    {self.to} = {self.args[0]} {kind} {self.args[1]}"
            case "copy":
                return f"    {self.to} = {args}"
            case "call":
                return (f"    {self.to} = " if self.to else "    ") + f"{self.name}({args})"
        return (f"    {self.to} = " if self.to else "    ") + f"{self.kind} {args}".rstrip()

    @property
    def is_branch(self) -> bool:
        return self.kind == "jump" or (self.kind in COMPARE and self.to is None)

    @property
    def matters(self) -> bool:
        """True if the step does more than fill its register."""
        if self.kind in ("/", "%"):
            return self.args[1] == 0 or isinstance(self.args[1], Reg)  # it may end the program
        return self.to is None or self.kind == "call"
```

- `r1 = r0 * r0` is a step with a result. The registers are numbered, and there are as many as you like. In CP10 they get real ones.
- `if r1 >= 10 jump L1` is a step without a result.
- Every condition contains its comparison. So a test no longer takes the detour through a 0 or a 1.

`__str__` prints a step in a readable form. Write something like it on the first day: you'll look at steps very often.

## Step 2: from the tree to steps

It's the same walk as always. The difference to the code generator is that `value` **returns** where the value is, either a register or a plain number:

```python
def value(self, node: n.Node) -> Operand:
    """Add the steps for an expression. Returns where its value is."""
    match node:
        case n.Number(value) | n.Bool(value):
            return int(value)
        case n.Text(value):
            self.texts.append(value.encode())
            return self.add("text", name=str(len(self.texts) - 1))
        case n.Name(name):
            return self.variables[name]
        case n.Unary("-", right):
            return self.add("-", [0, self.value(right)])
        case n.Unary("not", right):
            return self.add("==", [self.value(right), 0])
        case n.Binary("and" | "or", _, _):
            result, done = self.new(), self.label()
            self.steps.append(Step("copy", result, [0]))
            self.unless(node, done)
            self.steps.append(Step("copy", result, [1]))
            self.do("label", name=done)
            return result
        case n.Binary(op, left, right):
            a = self.value(left)
            return self.add(op, [a, self.value(right)], line=node.line)
        case n.ListOf(items):
            values = [self.value(item) for item in items]
            result = self.add("call", [len(items), 0, node.line], "flint_list")
            for i, item in enumerate(values):
                self.do("store", [result, i, item])
            return result
        case n.Index(target, index):
            items, at = self.value(target), self.value(index)
            self.do("check", [items, at], line=node.line)
            return self.add("byte" if target.type == "text" else "load", [items, at])
        case n.Call("len", [arg]):
            return self.add("length", [self.value(arg)])
        case n.Call(name, args):
            values = [self.value(arg) for arg in args]
            match name:
                case "list":
                    return self.add("call", [*values, node.line], "flint_list")
                case "print":
                    name = f"flint_print_{args[0].type}"
                case "put" | "read":
                    name = "flint_" + name
                case _:
                    name = "f_" + name
            if node.type == "nothing":
                self.do("call", values, name)
                return 0
            return self.add("call", values, name)
    raise AssertionError(node)
```

Nothing is pushed on a stack any more. If `a + b` needs a place for `a`, it gets a new register.

Tests get two functions of their own, `when` and `unless`. They jump directly:

```python
def unless(self, test: n.Node, label: str) -> None:
    """Jump to the label if the test is false."""
    match test:
        case n.Unary("not", right):
            self.when(right, label)
        case n.Binary("and", left, right):
            self.unless(left, label)
            self.unless(right, label)
        case n.Binary("or", left, right):
            yes = self.label()
            self.when(left, yes)
            self.unless(right, label)
            self.do("label", name=yes)
        case n.Binary(op, left, right) if op in COMPARE:
            a = self.value(left)
            self.do(OPPOSITE[op], [a, self.value(right)], label)
        case _:
            self.do("==", [self.value(test), 0], label)
```

`unless(test, label)` jumps if the test is false. `not` swaps the two functions and costs nothing. `a and b` becomes two jumps to the same label.

And a small improvement for loops: the test stands at the end, so there is one jump in each round and not two.

```python
case n.While(test, body):
    again, done = self.label(), self.label()
    self.unless(test, done)  # once before the loop, and then at its bottom
    self.do("label", name=again)
    self.block(body)
    self.when(test, again)
    self.do("label", name=done)
```

## Step 3: what is known already

The first and most useful pass goes through the steps from top to bottom, and remembers what it knows. After `r0 = 8`, it can write 8 wherever `r0` is read. Then `r1 = 8 * 8` has only numbers in it, and can be worked out right away:

```python
def simplify(step: Step) -> Step:
    """The same result with less work, if there is a way."""
    if step.kind not in ARITHMETIC:
        return step
    kind, (a, b) = step.kind, step.args
    if isinstance(a, int) and isinstance(b, Reg) and kind in SWAPPED:
        kind, a, b = SWAPPED[kind], b, a  # the number goes to the right
        step = Step(kind, step.to, [a, b], step.name, step.line)
    if isinstance(a, int) and isinstance(b, int) and not (kind in ("/", "%") and b == 0):
        value = int(calculate(kind, a, b)) if kind != "<<" else wrap(a << b)
        if step.to:
            return Step("copy", step.to, [value])
        return Step("jump", name=step.name) if value else Step("nothing")
    if step.to is None:
        return step
    match kind, b:
        case ("+" | "-" | "<<", 0) | ("*" | "/", 1):
            return Step("copy", step.to, [a])
        case ("*", 0) | ("%", 1):
            return Step("copy", step.to, [0])
        case ("*", int()) if b > 0 and b & (b - 1) == 0:
            return Step("<<", step.to, [a, b.bit_length() - 1])
    if a == b and kind == "-":
        return Step("copy", step.to, [0])
    return step
```

`calculate` is the function from the interpreter. So the compiler and the interpreter can't disagree about the arithmetic.

The other lines use rules that you know from school: `a + 0` is `a`, `a * 0` is 0. A multiplication by 2, 4, 8 and so on becomes a shift, which is cheaper.

> [!PITFALL]
> `5 / 0` is left alone. It must stop the program **when that line runs**, and perhaps it never runs. An optimizer may do anything, as long as nobody can tell the difference from outside.

Here is the whole pass:

```python
def propagate(code: Code) -> None:
    """Use known numbers and copies directly, and don't work anything out twice."""
    filled = Counter([s.to for s in code.steps if s.to] + code.params)
    everywhere: dict[Reg, Operand] = {}  # for registers that are filled at just one place
    here: dict[Reg, Operand] = {}  # true until the next label
    done: dict[tuple, Reg | None] = {}  # results that are still in a register
    steps = []
    for step in code.steps:
        if step.kind == "label":
            here, done = {}, {}
        args = [
            here.get(arg, everywhere.get(arg, arg)) if isinstance(arg, Reg) else arg
            for arg in step.args
        ]
        step = simplify(Step(step.kind, step.to, args, step.name, step.line))
        key = (step.kind, *step.args, step.name)
        if key in done and step.kind != "call":
            if step.to is None:
                continue  # this check was made before
            step = Step("copy", step.to, [done[key]])
        if step.kind in ("store", "call"):
            done = {k: v for k, v in done.items() if k[0] != "load"}
        if step.to:
            here = {reg: known for reg, known in here.items() if step.to not in (reg, known)}
            done = {k: v for k, v in done.items() if step.to not in k and step.to != v}
            if step.kind == "copy" and step.args[0] != step.to:
                known = step.args[0]
                if isinstance(known, int) or filled[step.to] == 1:
                    here[step.to] = known
                if filled[step.to] == 1 and (isinstance(known, int) or filled[known] == 1):
                    everywhere[step.to] = known
        if step.kind == "check" or (
            step.to and step.kind not in ("copy", "call") and step.to not in step.args
        ):
            done[(step.kind, *step.args, step.name)] = step.to
        if step.kind != "nothing":
            steps.append(step)
    code.steps = steps
```

There are three kinds of knowledge:

- `here` is true until the next label. A label is a place where the program can arrive from somewhere else, with other values, so everything is forgotten there.
- `everywhere` holds registers that are filled at just one place in the program. They can't have any other value, so labels don't matter.
- `done` remembers results. If `r3 = r0 * r1` was worked out and neither has changed, a second `r0 * r1` becomes a copy of `r3`. This also removes checks of an index that has been checked before.

And whenever a register is filled again, everything that was known about it is thrown away. Forgetting too little is the classic mistake here.

## Step 4: jumps

```python
def clean_jumps(code: Code) -> None:
    """Remove steps that are never reached, and jumps that lead to the next step."""
    steps: list[Step] = []
    for step in code.steps:
        if steps and steps[-1].kind in ("jump", "return") and step.kind != "label":
            continue
        if step.kind == "label" and steps and steps[-1].is_branch and steps[-1].name == step.name:
            steps.pop()
        steps.append(step)
    # A jump to a label that is followed by another jump can go there directly.
    onward = {
        a.name: b.name
        for a, b in zip(steps, steps[1:])
        if a.kind == "label" and b.kind in ("label", "jump")
    }
    for step in steps:
        seen = set()
        while step.is_branch and step.name in onward and step.name not in seen:
            seen.add(step.name)
            step.name = onward[step.name]
    used = {step.name for step in steps if step.is_branch}
    code.steps = [step for step in steps if step.kind != "label" or step.name in used]
```

After a jump, nothing is reached until the next label. In the example, `if 64 >= 10` turned into a plain jump, so the `print(1)` behind it was dead, and disappeared.

## Step 5: what nobody needs

If the result of a step is never read, the step can go. How do you know? A register is **live** at some place if its value may still be read later on. That is worked out **backwards**: what is needed before a step is everything that is needed after it, without the register that it fills, plus the ones that it reads.

```python
def live_after(steps: list[Step]) -> list[set[Reg]]:
    """For each step, the registers whose values are read later on."""
    after: list[set[Reg]] = [set() for _ in steps]
    before: list[set[Reg]] = [set() for _ in steps]
    following = next_steps(steps)
    changed = True
    while changed:  # a loop can need values from its last round, so go on until nothing changes
        changed = False
        for i in reversed(range(len(steps))):
            after[i] = set().union(*(before[j] for j in following[i]))
            needed = (after[i] - {steps[i].to}) | set(registers_in(steps[i]))
            if needed != before[i]:
                before[i], changed = needed, True
    return after
```

With loops, the end of the loop is followed by its beginning. So one pass isn't enough. It is repeated until nothing changes any more.

Then removing is one line:

```python
def remove_unused(code: Code) -> None:
    """Remove steps whose result nobody reads."""
    after = live_after(code.steps)
    code.steps = [s for s, live in zip(code.steps, after) if s.matters or s.to in live]
```

`matters` is true for steps that do more than fill a register: calls, stores, jumps, and a division that could stop the program.

## Step 6: again and again

Each pass makes work for the others. A number that becomes known makes a jump disappear, then code is dead, then a register isn't needed. So all passes are repeated until nothing changes:

```python
def optimize(code: Code) -> None:
    """Repeat all passes until none of them finds anything."""
    before = None
    while before != (before := [str(step) for step in code.steps]):
        propagate(code)
        clean_jumps(code)
        merge_copies(code)
        remove_unused(code)
```

The loop from CP6, which took sixteen instructions in each round, is now this:

```flint
let n = 3;
while n > 0 {
    n = n - 1;
}
```

```text
$ python3 -m flint steps down.fl
flint_main()
    r0 = 3
L1:
    r0 = r0 - 1
    if r0 > 0 jump L1
    return
```

The optimizer even saw that the test before the first round is always true, and removed it. It didn't see that the whole loop is useless. A larger compiler would.

## Step 7: a way to test it

There is no assembly for the steps yet. But we can already test them, with a second small interpreter that runs steps and not trees:

```python
def call(self, name: str, args: list[Any]) -> Any:
    """Run one function."""
    code = self.codes[name]
    labels = {step.name: i for i, step in enumerate(code.steps) if step.kind == "label"}
    values: dict[Operand, Any] = dict(zip(code.params, args, strict=True))
    position = 0
    while True:
        step = code.steps[position]
        position += 1
        args = [arg if isinstance(arg, int) else values[arg] for arg in step.args]
        result: Any = None
        match step.kind:
            case "return":
                return args[0] if args else 0
            case "jump":
                position = labels[step.name]
            case "copy":
                result = args[0]
            case "text":
                result = self.texts[int(step.name)]
            case "length":
                result = len(args[0])
            case "check":
                if not 0 <= args[1] < len(args[0]):
                    raise FlintError(
                        f"there is no element {args[1]}, the length is {len(args[0])}",
                        step.line,
                        0,
                    )
            case "load" | "byte":
                result = args[0][args[1]]
            case "store":
                args[0][args[1]] = args[2]
            case "call":
                result = (
                    self.call(step.name, args)
                    if step.name in self.codes
                    else self.runtime(step.name, args)
                )
            case "<<":
                result = wrap(args[0] << args[1])
            case "/" | "%" if args[1] == 0:
                raise FlintError("division by zero", step.line, 0)
            case kind if kind in COMPARE and step.to is None:
                if calculate(kind, *args):
                    position = labels[step.name]
            case kind if kind in ARITHMETIC:
                result = int(calculate(kind, *args))
        if step.to:
            values[step.to] = result
```

If the tree and the steps give different results, the mistake is in `ir.py` or `optimizer.py`. Being able to test each part by itself is worth these few lines many times over.

## Practice

**1.** What is left of this program after optimizing? Think first, and then look.

```flint
let a = 5;
let b = a * 0 + 2;
while b < 1 { print(a); }
print(b * 4);
```

:::solution
```flint
let a = 5;
let b = a * 0 + 2;
while b < 1 { print(a); }
print(b * 4);
```

```text
$ python3 -m flint steps p1.fl
flint_main()
    flint_print_int(8)
    return
```
:::

**2.** Why may the optimizer not turn `x * 0` into 0 if `x` is a call, such as `f() * 0`?

:::answer
It may, and it does. The call is a step of its own, `r1 = f_f()`, and it matters, so it stays. Only the multiplication disappears. That's a big advantage of small steps: each one has just one effect.
:::

**3.** Add a rule: `x == x` is always true. What do you have to look out for in a language with fractions?

:::solution
In `simplify`, at the end:

```python
if a == b and kind in ("==", "<=", ">="):
    return Step("copy", step.to, [1])
```

This is right for whole numbers. For fractions there is the special value NaN, which isn't equal to itself, so the rule would be wrong there.
:::

## Project solution

> [!PROJECT]
> Add the four new files. Then take the programs from the earlier lessons, look at their steps with and without `--simple`, and explain every difference.

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 6 tests in 10.825s

OK
```

:::solution flint/flow.py, new
```python
"""Where can the program go next, and which registers are still needed there?"""

from .ir import Reg, Step, registers_in


def next_steps(steps: list[Step]) -> list[list[int]]:
    """For each step, the numbers of the steps that can come after it."""
    labels = {s.name: i for i, s in enumerate(steps) if s.kind == "label"}
    result = []
    for i, step in enumerate(steps):
        after = [labels[step.name]] if step.is_branch else []
        if step.kind not in ("jump", "return"):
            after.append(i + 1)
        result.append([j for j in after if j < len(steps)])
    return result


def live_after(steps: list[Step]) -> list[set[Reg]]:
    """For each step, the registers whose values are read later on."""
    after: list[set[Reg]] = [set() for _ in steps]
    before: list[set[Reg]] = [set() for _ in steps]
    following = next_steps(steps)
    changed = True
    while changed:  # a loop can need values from its last round, so go on until nothing changes
        changed = False
        for i in reversed(range(len(steps))):
            after[i] = set().union(*(before[j] for j in following[i]))
            needed = (after[i] - {steps[i].to}) | set(registers_in(steps[i]))
            if needed != before[i]:
                before[i], changed = needed, True
    return after
```
:::

:::solution flint/ir.py, new
```python
"""A form between the tree and the machine: short steps with numbered registers, as many as needed."""

from collections.abc import Iterator
from dataclasses import dataclass, field

from . import nodes as n


@dataclass(frozen=True)
class Reg:
    """A register that doesn't exist yet. Later, each one gets a real register or a place in memory."""

    number: int

    def __str__(self) -> str:
        return f"r{self.number}"


Operand = Reg | int

COMPARE = {"==", "!=", "<", "<=", ">", ">="}
ARITHMETIC = {"+", "-", "*", "/", "%", "<<"} | COMPARE
OPPOSITE = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">"}


@dataclass
class Step:
    """One step: `to` = `kind` of the `args`. `name` is a label, a function or a comparison."""

    kind: str
    to: Reg | None = None
    args: list[Operand] = field(default_factory=list)
    name: str = ""
    line: int = 0

    def __str__(self) -> str:
        args = ", ".join(map(str, self.args))
        match self.kind:
            case "label":
                return f"{self.name}:"
            case "jump":
                return f"    jump {self.name}"
            case kind if kind in COMPARE and self.to is None:
                return f"    if {self.args[0]} {kind} {self.args[1]} jump {self.name}"
            case kind if kind in ARITHMETIC:
                return f"    {self.to} = {self.args[0]} {kind} {self.args[1]}"
            case "copy":
                return f"    {self.to} = {args}"
            case "call":
                return (f"    {self.to} = " if self.to else "    ") + f"{self.name}({args})"
        return (f"    {self.to} = " if self.to else "    ") + f"{self.kind} {args}".rstrip()

    @property
    def is_branch(self) -> bool:
        return self.kind == "jump" or (self.kind in COMPARE and self.to is None)

    @property
    def matters(self) -> bool:
        """True if the step does more than fill its register."""
        if self.kind in ("/", "%"):
            return self.args[1] == 0 or isinstance(self.args[1], Reg)  # it may end the program
        return self.to is None or self.kind == "call"


@dataclass
class Code:
    """One function."""

    name: str
    params: list[Reg]
    steps: list[Step]
    registers: int

    def __str__(self) -> str:
        return "\n".join(
            [f"{self.name}({', '.join(map(str, self.params))})", *map(str, self.steps)]
        )


class Lowering:
    """Turns the tree of one function into steps."""

    def __init__(self, texts: list[bytes]):
        self.texts = texts
        self.steps: list[Step] = []
        self.registers = 0
        self.labels = 0
        self.variables: dict[str, Reg] = {}

    def new(self) -> Reg:
        self.registers += 1
        return Reg(self.registers - 1)

    def label(self) -> str:
        self.labels += 1
        return f"L{self.labels}"

    def add(
        self, kind: str, args: list[Operand] | None = None, name: str = "", line: int = 0
    ) -> Reg:
        """A step with a result, in a new register."""
        to = self.new()
        self.steps.append(Step(kind, to, args or [], name, line))
        return to

    def do(
        self, kind: str, args: list[Operand] | None = None, name: str = "", line: int = 0
    ) -> None:
        """A step without a result."""
        self.steps.append(Step(kind, None, args or [], name, line))

    def function(self, name: str, params: list[str], body: list[n.Node]) -> Code:
        self.variables = {param: self.new() for param in params}
        inputs = list(self.variables.values())
        self.block(body)
        self.do("return")
        return Code(name, inputs, self.steps, self.registers)

    # Statements

    def block(self, body: list[n.Node]) -> None:
        for node in body:
            self.statement(node)

    def statement(self, node: n.Node) -> None:
        match node:
            case n.Let(name, value):
                result = self.value(value)
                self.variables[name] = self.new()
                self.steps.append(Step("copy", self.variables[name], [result]))
            case n.Assign(n.Name(name), value):
                self.steps.append(Step("copy", self.variables[name], [self.value(value)]))
            case n.Assign(n.Index(target, index) as place, value):
                items, at = self.value(target), self.value(index)
                self.do("check", [items, at], line=place.line)
                self.do("store", [items, at, self.value(value)])
            case n.ExprStatement(value):
                self.value(value)
            case n.If(test, then, other):
                no, done = self.label(), self.label()
                self.unless(test, no)
                self.block(then)
                if other:
                    self.do("jump", name=done)
                self.do("label", name=no)
                self.block(other)
                self.do("label", name=done)
            case n.While(test, body):
                again, done = self.label(), self.label()
                self.unless(test, done)  # once before the loop, and then at its bottom
                self.do("label", name=again)
                self.block(body)
                self.when(test, again)
                self.do("label", name=done)
            case n.Return(value):
                self.do("return", [] if value is None else [self.value(value)])

    # Conditions: jump, or go on with the next step

    def when(self, test: n.Node, label: str) -> None:
        """Jump to the label if the test is true."""
        match test:
            case n.Unary("not", right):
                self.unless(right, label)
            case n.Binary("and", left, right):
                no = self.label()
                self.unless(left, no)
                self.when(right, label)
                self.do("label", name=no)
            case n.Binary("or", left, right):
                self.when(left, label)
                self.when(right, label)
            case n.Binary(op, left, right) if op in COMPARE:
                a = self.value(left)
                self.do(op, [a, self.value(right)], label)
            case _:
                self.do("!=", [self.value(test), 0], label)

    def unless(self, test: n.Node, label: str) -> None:
        """Jump to the label if the test is false."""
        match test:
            case n.Unary("not", right):
                self.when(right, label)
            case n.Binary("and", left, right):
                self.unless(left, label)
                self.unless(right, label)
            case n.Binary("or", left, right):
                yes = self.label()
                self.when(left, yes)
                self.unless(right, label)
                self.do("label", name=yes)
            case n.Binary(op, left, right) if op in COMPARE:
                a = self.value(left)
                self.do(OPPOSITE[op], [a, self.value(right)], label)
            case _:
                self.do("==", [self.value(test), 0], label)

    # Expressions

    def value(self, node: n.Node) -> Operand:
        """Add the steps for an expression. Returns where its value is."""
        match node:
            case n.Number(value) | n.Bool(value):
                return int(value)
            case n.Text(value):
                self.texts.append(value.encode())
                return self.add("text", name=str(len(self.texts) - 1))
            case n.Name(name):
                return self.variables[name]
            case n.Unary("-", right):
                return self.add("-", [0, self.value(right)])
            case n.Unary("not", right):
                return self.add("==", [self.value(right), 0])
            case n.Binary("and" | "or", _, _):
                result, done = self.new(), self.label()
                self.steps.append(Step("copy", result, [0]))
                self.unless(node, done)
                self.steps.append(Step("copy", result, [1]))
                self.do("label", name=done)
                return result
            case n.Binary(op, left, right):
                a = self.value(left)
                return self.add(op, [a, self.value(right)], line=node.line)
            case n.ListOf(items):
                values = [self.value(item) for item in items]
                result = self.add("call", [len(items), 0, node.line], "flint_list")
                for i, item in enumerate(values):
                    self.do("store", [result, i, item])
                return result
            case n.Index(target, index):
                items, at = self.value(target), self.value(index)
                self.do("check", [items, at], line=node.line)
                return self.add("byte" if target.type == "text" else "load", [items, at])
            case n.Call("len", [arg]):
                return self.add("length", [self.value(arg)])
            case n.Call(name, args):
                values = [self.value(arg) for arg in args]
                match name:
                    case "list":
                        return self.add("call", [*values, node.line], "flint_list")
                    case "print":
                        name = f"flint_print_{args[0].type}"
                    case "put" | "read":
                        name = "flint_" + name
                    case _:
                        name = "f_" + name
                if node.type == "nothing":
                    self.do("call", values, name)
                    return 0
                return self.add("call", values, name)
        raise AssertionError(node)


def lower(program: n.Program) -> tuple[list[Code], list[bytes]]:
    """Every function of the program as steps, and the texts it uses."""
    texts: list[bytes] = []
    codes = [
        Lowering(texts).function("f_" + f.name, [p for p, _ in f.params], f.body)
        for f in program.functions
    ]
    codes.append(Lowering(texts).function("flint_main", [], program.body))
    return codes, texts


def registers_in(step: Step) -> Iterator[Reg]:
    """The registers that a step reads."""
    return (arg for arg in step.args if isinstance(arg, Reg))
```
:::

:::solution flint/optimizer.py, new
```python
"""Make the steps fewer and cheaper, without changing what the program does."""

from collections import Counter

from .flow import live_after
from .interpreter import calculate, wrap
from .ir import ARITHMETIC, Code, Operand, Reg, Step, registers_in

SWAPPED = {"+": "+", "*": "*", "==": "==", "!=": "!=", "<": ">", ">": "<", "<=": ">=", ">=": "<="}


def optimize(code: Code) -> None:
    """Repeat all passes until none of them finds anything."""
    before = None
    while before != (before := [str(step) for step in code.steps]):
        propagate(code)
        clean_jumps(code)
        merge_copies(code)
        remove_unused(code)


def simplify(step: Step) -> Step:
    """The same result with less work, if there is a way."""
    if step.kind not in ARITHMETIC:
        return step
    kind, (a, b) = step.kind, step.args
    if isinstance(a, int) and isinstance(b, Reg) and kind in SWAPPED:
        kind, a, b = SWAPPED[kind], b, a  # the number goes to the right
        step = Step(kind, step.to, [a, b], step.name, step.line)
    if isinstance(a, int) and isinstance(b, int) and not (kind in ("/", "%") and b == 0):
        value = int(calculate(kind, a, b)) if kind != "<<" else wrap(a << b)
        if step.to:
            return Step("copy", step.to, [value])
        return Step("jump", name=step.name) if value else Step("nothing")
    if step.to is None:
        return step
    match kind, b:
        case ("+" | "-" | "<<", 0) | ("*" | "/", 1):
            return Step("copy", step.to, [a])
        case ("*", 0) | ("%", 1):
            return Step("copy", step.to, [0])
        case ("*", int()) if b > 0 and b & (b - 1) == 0:
            return Step("<<", step.to, [a, b.bit_length() - 1])
    if a == b and kind == "-":
        return Step("copy", step.to, [0])
    return step


def propagate(code: Code) -> None:
    """Use known numbers and copies directly, and don't work anything out twice."""
    filled = Counter([s.to for s in code.steps if s.to] + code.params)
    everywhere: dict[Reg, Operand] = {}  # for registers that are filled at just one place
    here: dict[Reg, Operand] = {}  # true until the next label
    done: dict[tuple, Reg | None] = {}  # results that are still in a register
    steps = []
    for step in code.steps:
        if step.kind == "label":
            here, done = {}, {}
        args = [
            here.get(arg, everywhere.get(arg, arg)) if isinstance(arg, Reg) else arg
            for arg in step.args
        ]
        step = simplify(Step(step.kind, step.to, args, step.name, step.line))
        key = (step.kind, *step.args, step.name)
        if key in done and step.kind != "call":
            if step.to is None:
                continue  # this check was made before
            step = Step("copy", step.to, [done[key]])
        if step.kind in ("store", "call"):
            done = {k: v for k, v in done.items() if k[0] != "load"}
        if step.to:
            here = {reg: known for reg, known in here.items() if step.to not in (reg, known)}
            done = {k: v for k, v in done.items() if step.to not in k and step.to != v}
            if step.kind == "copy" and step.args[0] != step.to:
                known = step.args[0]
                if isinstance(known, int) or filled[step.to] == 1:
                    here[step.to] = known
                if filled[step.to] == 1 and (isinstance(known, int) or filled[known] == 1):
                    everywhere[step.to] = known
        if step.kind == "check" or (
            step.to and step.kind not in ("copy", "call") and step.to not in step.args
        ):
            done[(step.kind, *step.args, step.name)] = step.to
        if step.kind != "nothing":
            steps.append(step)
    code.steps = steps


def clean_jumps(code: Code) -> None:
    """Remove steps that are never reached, and jumps that lead to the next step."""
    steps: list[Step] = []
    for step in code.steps:
        if steps and steps[-1].kind in ("jump", "return") and step.kind != "label":
            continue
        if step.kind == "label" and steps and steps[-1].is_branch and steps[-1].name == step.name:
            steps.pop()
        steps.append(step)
    # A jump to a label that is followed by another jump can go there directly.
    onward = {
        a.name: b.name
        for a, b in zip(steps, steps[1:])
        if a.kind == "label" and b.kind in ("label", "jump")
    }
    for step in steps:
        seen = set()
        while step.is_branch and step.name in onward and step.name not in seen:
            seen.add(step.name)
            step.name = onward[step.name]
    used = {step.name for step in steps if step.is_branch}
    code.steps = [step for step in steps if step.kind != "label" or step.name in used]


def merge_copies(code: Code) -> None:
    """Turn `r5 = r1 + 1`, `r1 = r5` into `r1 = r1 + 1`, if nothing else reads r5."""
    reads = Counter(reg for step in code.steps for reg in registers_in(step))
    filled = Counter(step.to for step in code.steps)
    steps: list[Step] = []
    for step in code.steps:
        source = step.args[0] if step.kind == "copy" else None
        if (
            isinstance(source, Reg)
            and steps
            and steps[-1].to == source
            and reads[source] == filled[source] == 1
        ):
            steps[-1].to = step.to
        else:
            steps.append(step)
    code.steps = steps


def remove_unused(code: Code) -> None:
    """Remove steps whose result nobody reads."""
    after = live_after(code.steps)
    code.steps = [s for s, live in zip(code.steps, after) if s.matters or s.to in live]
```
:::

:::solution flint/stepper.py, new
```python
"""Run steps without a processor. Good for finding out who made a mistake: the steps, or the assembly."""

from typing import Any, BinaryIO

from .errors import FlintError
from .interpreter import calculate, show, wrap
from .ir import ARITHMETIC, COMPARE, Code, Operand


class Stepper:
    def __init__(self, codes: list[Code], texts: list[bytes], output: BinaryIO, input: BinaryIO):
        self.codes = {code.name: code for code in codes}
        self.texts, self.output, self.input = texts, output, input

    def call(self, name: str, args: list[Any]) -> Any:
        """Run one function."""
        code = self.codes[name]
        labels = {step.name: i for i, step in enumerate(code.steps) if step.kind == "label"}
        values: dict[Operand, Any] = dict(zip(code.params, args, strict=True))
        position = 0
        while True:
            step = code.steps[position]
            position += 1
            args = [arg if isinstance(arg, int) else values[arg] for arg in step.args]
            result: Any = None
            match step.kind:
                case "return":
                    return args[0] if args else 0
                case "jump":
                    position = labels[step.name]
                case "copy":
                    result = args[0]
                case "text":
                    result = self.texts[int(step.name)]
                case "length":
                    result = len(args[0])
                case "check":
                    if not 0 <= args[1] < len(args[0]):
                        raise FlintError(
                            f"there is no element {args[1]}, the length is {len(args[0])}",
                            step.line,
                            0,
                        )
                case "load" | "byte":
                    result = args[0][args[1]]
                case "store":
                    args[0][args[1]] = args[2]
                case "call":
                    result = (
                        self.call(step.name, args)
                        if step.name in self.codes
                        else self.runtime(step.name, args)
                    )
                case "<<":
                    result = wrap(args[0] << args[1])
                case "/" | "%" if args[1] == 0:
                    raise FlintError("division by zero", step.line, 0)
                case kind if kind in COMPARE and step.to is None:
                    if calculate(kind, *args):
                        position = labels[step.name]
                case kind if kind in ARITHMETIC:
                    result = int(calculate(kind, *args))
            if step.to:
                values[step.to] = result

    def runtime(self, name: str, args: list[Any]) -> Any:
        """The functions that runtime.c has for real programs."""
        match name:
            case "flint_print_int" | "flint_print_text":
                self.output.write(show(args[0]) + b"\n")
            case "flint_print_bool":
                self.output.write(show(bool(args[0])) + b"\n")
            case "flint_put":
                self.output.write(bytes([args[0] % 256]))
            case "flint_read":
                byte = self.input.read(1)
                return byte[0] if byte else -1
            case "flint_list":
                if args[0] < 0:
                    raise FlintError(f"a list can't have the length {args[0]}", args[2], 0)
                return [args[1]] * args[0]
        return 0


def run_steps(codes: list[Code], texts: list[bytes], output: BinaryIO, input: BinaryIO) -> None:
    Stepper(codes, texts, output, input).call("flint_main", [])
```
:::

:::solution flint/__main__.py, what changes
The imports at the top:

```python
import argparse
import sys
from pathlib import Path
from .checker import check
from .driver import build, compile_source, compile_steps
from .errors import FlintError
from .interpreter import interpret
from .lexer import tokenize
from .nodes import show
from .parser import parse
```

Replace `main`:

```python
def main() -> int:
    commands = ["tokens", "tree", "run", "steps", "asm", "build"]
    parser = argparse.ArgumentParser(prog="flint", description="The Flint compiler.")
    parser.add_argument("command", choices=commands)
    parser.add_argument("file", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="where build puts the program")
    parser.add_argument("--target", default="", help="for asm, such as arm64-macos or x86-64-linux")
    parser.add_argument("--simple", action="store_true", help="leave out the optimizer")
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
    check(program)
    if args.command == "tree":
        print(show(program))
    elif args.command == "run":
        interpret(program, sys.stdout.buffer)
    elif args.command == "steps":
        codes, _ = compile_steps(source, args.simple)
        print("\n\n".join(map(str, codes)))
    elif args.command == "asm":
        print(compile_source(source, args.target), end="")
    elif args.command == "build":
        build(source, args.output or args.file.with_suffix(""))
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
from .ir import Code, lower
from .optimizer import optimize
from .parser import parse
from .targets import pick_target
```

Add `compile_steps`:

```python
def compile_steps(source: str, simple: bool = False) -> tuple[list[Code], list[bytes]]:
    """The steps of a program, optimized unless the simple version is wanted."""
    program = parse(source)
    check(program)
    codes, texts = lower(program)
    if not simple:
        for code in codes:
            optimize(code)
    return codes, texts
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
from flint.interpreter import interpret
from flint.lexer import tokenize
from flint.nodes import show
from flint.parser import parse
from flint.stepper import run_steps
```

Add to `class Tests`: `test_steps`:

```python
    def test_steps(self):
        for source, want in self.cases():
            with self.subTest(source=source):
                codes, texts = compile_steps(source)
                got = self.outcome(
                    lambda output: run_steps(codes, texts, output, io.BytesIO(b"hi"))
                )
                self.assertEqual(got, want)
```
:::

> [!CHALLENGE]
> Add inlining: replace the call of a very short function by its steps. The registers and labels of the copy need new numbers, and each `return` becomes a copy and a jump. After that, the other passes find a lot to do.

## Quick reference

| Pass | Before | After |
|---|---|---|
| constant folding | `r1 = 2 * 3` | `r1 = 6` |
| copy propagation | `r2 = r1`, `r3 = r2 + 1` | `r3 = r1 + 1` |
| common subexpressions | `r3 = a * b`, `r4 = a * b` | `r4 = r3` |
| strength reduction | `r1 = r0 * 8` | `r1 = r0 << 3` |
| dead code | a result that nobody reads | nothing |
| jump cleaning | a jump to the next step | nothing |

## Self-check

**Q1.** Why is everything in `here` forgotten at a label?

:::answer
Because the program can get there on more than one way. On one of them, `r0` may be 8, and on another one 9.
:::

**Q2.** Why is liveness worked out from the end to the beginning?

:::answer
The question is about the future: will this value be read later? At the end nothing is needed any more, and from there you can go back step by step.
:::

**Q3.** An optimizer makes a program 100 times faster, but in one case out of a million the result is wrong. Is it a good one?

:::answer
No. A compiler that is sometimes wrong is worse than a slow one, because nobody looks for the mistake there. That's why CP11 is all about testing.
:::
