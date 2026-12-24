---
title: "CP10: registers"
group: "Part 3: A good compiler"
summary: Give the numbered registers of the steps real ones, decide which values go to memory when there are too few, and write assembly that looks almost as if a person had written it.
---
## What you'll build

The second code generator. The loop that took sixteen instructions in each round in CP6 now takes three:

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
    mov x9, #3
L0_L1:
    sub x9, x9, #1
    cmp x9, #0
    b.gt L0_L1
    ret
    .data
```

No memory is used at all. `n` lives in the register `x9` for its whole life.

## What you'll learn

- Why registers matter
- Lives: from where to where a value is needed
- Linear scan, a short way to hand out registers
- What a call does to registers
- What happens when they run out

## Step 1: the problem

The steps from CP9 use as many registers as they like. ARM64 has 31, and some of them have a fixed job. x86-64 has 16. So several numbered registers have to **share** a real one. Two can share if they are never needed at the same time.

Take this program:

```text
0   r0 = f_read()
1   r1 = r0 * 3
2   r2 = r1 + 1
3   print(r2)
```

`r0` isn't needed after step 1, so `r1` can have its place, and then `r2`. One real register is enough for all three.

From the liveness of CP9, we know what is needed after each step. The **life** of a register goes from the first to the last step where it holds something useful:

```python
@dataclass
class Life:
    """From the first to the last step where a register holds something useful."""

    reg: Reg
    start: int
    end: int
    crosses_call: bool = False

def lives(code: Code) -> list[Life]:
    # An input arrives before the first step, even if nobody reads it.
    result = {reg: Life(reg, -1, 0) for reg in code.params}
    after = live_after(code.steps)
    for i, (step, live) in enumerate(zip(code.steps, after)):
        for reg in live | ({step.to} if step.to else set()):
            life = result.setdefault(reg, Life(reg, i, i))
            life.end = i + 1 if reg in live else max(i, life.end)
            if step.kind == "call" and reg in live and reg != step.to:
                life.crosses_call = True
    return sorted(result.values(), key=lambda life: life.start)
```

This is a bit coarse, because a life may have gaps in which the value isn't needed. It costs a register now and then, but it is never wrong.

> [!PITFALL]
> Look at the inputs: they get a life even if nobody reads them. In my first version they didn't. An input that wasn't used shared its register with one that was, and when both arrived, the useless one overwrote the other. The programs that I had tried by hand all worked. The invented programs of CP11 found it within a minute.

## Step 2: hand them out

**Linear scan** goes through the lives in the order in which they begin:

1. Which lives have ended? Their registers are free again.
2. Is a register free? Then this life gets it.
3. If not, one has to go to memory. Take the one that is needed for the longest time, because its register then becomes free for the longest time.

```python
def allocate(code: Code, free_use: list[str], saved: list[str]) -> Places:
    """Linear scan: go through the lives in order, and hand out registers as they become free.

    A call may change the registers in free_use. It leaves the ones in saved alone.
    """
    places = Places({}, {}, [])
    active: list[Life] = []
    copied_from = {s.to: s.args[0] for s in code.steps if s.kind == "copy"}
    for life in lives(code):
        active = [other for other in active if other.end > life.start]
        taken = {places.registers[other.reg] for other in active}
        choice = saved if life.crosses_call else free_use + saved
        free = [name for name in choice if name not in taken]
        if free:
            wish = places.registers.get(copied_from.get(life.reg))
            places.registers[life.reg] = wish if wish in free else free[0]
            active.append(life)
            continue
        # None is left. The one that is needed for the longest time goes to memory.
        rivals = [other for other in active if places.registers[other.reg] in choice]
        longest = max([*rivals, life], key=lambda other: other.end)
        places.slots[longest.reg] = len(places.slots)
        if longest is not life:
            places.registers[life.reg] = places.registers.pop(longest.reg)
            active.remove(longest)
            active.append(life)
    places.saved = [name for name in saved if name in places.registers.values()]
    return places
```

A value in memory is called **spilled**. It gets a slot, as in CP5.

`wish` is a small extra. For a copy `r5 = r3`, it tries to give both the same register. If that works, the copy costs nothing, and disappears.

## Step 3: calls

A function may use registers for its own work, and so may every function that it calls. Without rules, no value would survive a call. The systems have such rules:

| | ARM64 | x86-64 |
|---|---|---|
| a call may change them | `x0` to `x17` | `rax`, `rcx`, `rdx`, `rsi`, `rdi`, `r8` to `r11` |
| a function must give them back unchanged | `x19` to `x28` | `rbx`, `r12` to `r15` |

(`x18` belongs to the system on a Mac.)

So there are two groups. A value that must survive a call gets a register from the second group. We have to save the old content at the start of the function, and load it at the end. All others take one from the first group, which costs nothing. That's what `crosses_call` is for.

```python
class Arm64Writer(Writer):
    # x0 to x5 carry inputs, and x0, x1, x2 and x16 are used inside of single steps.
    FREE_USE = ["x9", "x10", "x11", "x12", "x13", "x14", "x15", "x8", "x7", "x6"]
    SAVED = [f"x{i}" for i in range(19, 29)]
    RESULT = "x0"
```

`x0` to `x5` are left out, because they carry the inputs of calls. The assembly for a single step also uses some of them for a moment.

## Step 4: write the steps

Each kind of step now becomes one or two instructions. First a few helpers. `where` answers "in which register is this value?", and loads it into a spare one if it isn't in any:

```python
def where(self, value: Operand, spare: str) -> str:
    """The register that holds a value. If it isn't in one yet, the spare one."""
    if isinstance(value, Reg) and value in self.places.registers:
        return self.places.registers[value]
    self.into(spare, value)
    return spare

def small(self, value: Operand, spare: str) -> str:
    """The same, but a number that fits into the instruction stays a number."""
    return (
        f"#{value}"
        if isinstance(value, int) and 0 <= value < 4096
        else self.where(value, spare)
    )

def goal(self, to: Reg) -> str:
    return self.places.registers.get(to, "x0")

def move(self, to: Reg, register: str) -> None:
    """Put a result where it belongs."""
    if to in self.places.slots:
        self.out(f"str {register}, {self.slot(to)}")
    elif to in self.places.registers and self.places.registers[to] != register:
        self.out(f"mov {self.places.registers[to]}, {register}")
```

With these, the steps are short:

```python
def arithmetic(self, step: Step) -> None:
    kind, (a, b), goal = step.kind, step.args, self.goal(step.to)
    if kind == "+" and isinstance(b, int) and -4096 < b < 0:
        kind, b = "-", -b
    elif kind == "-" and isinstance(b, int) and -4096 < b < 0:
        kind, b = "+", -b
    left = "xzr" if a == 0 else self.where(a, "x0")
    right = self.where(b, "x1") if kind == "*" or left == "xzr" else self.small(b, "x1")
    self.out(
        f"{ {'+': 'add', '-': 'sub', '*': 'mul', '<<': 'lsl'}[kind] } {goal}, {left}, {right}"
    )
    self.move(step.to, goal)

def compare(self, step: Step) -> None:
    self.out(f"cmp {self.where(step.args[0], 'x0')}, {self.small(step.args[1], 'x1')}")
    condition = self.target.CONDITIONS[step.kind]
    if step.to is None:
        self.out(f"b.{condition} {self.label(step.name)}")
    else:
        goal = self.goal(step.to)
        self.out(f"cset {goal}, {condition}")
        self.move(step.to, goal)

def check(self, step: Step) -> None:
    items, index = self.where(step.args[0], "x1"), self.where(step.args[1], "x0")
    self.out(f"ldr x2, [{items}]", f"cmp {index}, x2", f"b.hs {self.fails(step)}")
```

- ARM64 can calculate with a small number directly: `sub x9, x9, #1`. That's what `small` is for.
- `cmp` and `b.gt` stand right next to each other. The detour through a 0 or a 1 is gone.
- The code for errors is written at the end of the function. The normal way runs straight through, without any jump.

:::details The same for x86-64
Here an instruction has only two operands, and the first one is also the result: `add rbx, r10` means rbx = rbx + r10. So the left side has to be copied first, and the right side must not be overwritten by that:

```python
def arithmetic(self, step: Step) -> None:
    a, b = step.args
    goal, right = self.goal(step.to), self.operand(b, "rcx")
    if goal == right:
        goal = "rax"  # the first instruction would overwrite the right side
    self.into(goal, a)
    self.out(
        f"{ {'+': 'add', '-': 'sub', '*': 'imul', '<<': 'shl'}[step.kind] } {goal}, {right}"
    )
    self.move(step.to, goal)

def operand(self, value: Operand, spare: str) -> str:
    """A value as the right side of an instruction: a small number, a register or memory."""
    if isinstance(value, int):
        if -(2**31) <= value < 2**31:
            return str(value)
        self.target.number(value, spare)
        return spare
    return self.places.registers.get(value) or "qword ptr " + self.slot(value)
```

In return, one side may be in memory.
:::

## Step 5: compare

Here is `fib` with the optimizer, on ARM64:

```flint
fn fib(n: int) -> int {
    if n < 2 { return n; }
    return fib(n - 1) + fib(n - 2);
}
print(fib(38));
```

```text
$ python3 -m flint asm fib.fl --target arm64-macos | sed -n '2,35p'
    .globl _f_fib
    .p2align 2
_f_fib:
    sub sp, sp, #32
    stp x29, x30, [sp]
    mov x29, sp
    str x19, [x29, #16]
    str x20, [x29, #24]
    mov x19, x0
    cmp x19, #2
    b.ge L0_L2
    mov x0, x19
    ldr x19, [x29, #16]
    ldr x20, [x29, #24]
    ldp x29, x30, [sp]
    add sp, sp, #32
    ret
L0_L2:
    sub x9, x19, #1
    mov x0, x9
    bl _f_fib
    mov x20, x0
    sub x9, x19, #2
    mov x0, x9
    bl _f_fib
    mov x9, x0
    add x9, x20, x9
    mov x0, x9
    ldr x19, [x29, #16]
    ldr x20, [x29, #24]
    ldp x29, x30, [sp]
    add sp, sp, #32
    ret
    .globl _flint_main
```

`n` and the result of the first call have to survive a call, so they live in `x19` and `x20`.

How much does it bring? These are the times for `fib(38)`, on an x86-64 cloud machine:

| | Seconds |
|---|---|
| Python, the same function | 4.49 |
| C, not optimized (`cc -O0`) | 0.34 |
| Flint, simple | 0.28 |
| Flint, optimized | 0.22 |
| C, optimized (`cc -O2`) | 0.07 |

About twenty times as fast as Python, for a few hundred lines of code. The C compiler wins clearly, because it also inlines calls. That's the challenge from CP9.

> [!NOTE]
> The simple version isn't far behind, although it uses many more instructions. Modern processors are very good at values that go to the stack and come back at once. Always measure before you believe that something is faster.

## Practice

**1.** How many real registers do these steps need at least?

```text
r0 = f_read()
r1 = f_read()
r2 = r0 + r1
r3 = r0 - r1
r4 = r2 * r3
```

:::answer
Three. When `r2` is filled, `r0` and `r1` are both still needed for the next step. After `r3` is worked out, only `r2` and `r3` are left.
:::

**2.** A value is used in a loop that runs a million times, and lives long. Our rule sends it to memory first. Is that good?

:::answer
No. It would be loaded a million times. Better compilers count how often each value is used, and count a use inside a loop ten times as much. Then they send the cheapest one to memory.
:::

**3.** Take registers away: set `FREE_USE` to one register and `SAVED` to two, and run the tests. Why is this a good test?

:::answer
With so few registers, almost every function has to spill. The code for that is rarely used otherwise, so its mistakes would stay hidden for a long time. The tests must still pass, only the programs get slower.
:::

## Project solution

> [!PROJECT]
> Add `allocator.py` and `machine.py`. All programs now run in four ways: as a tree, as steps, compiled simply, and compiled with registers. They must all agree.

```text
$ python3 -m unittest 2>&1 | tail -3
Ran 6 tests in 17.364s

OK
```

:::solution flint/allocator.py, new
```python
"""Give each numbered register a real one, or a place in memory when they run out."""

from dataclasses import dataclass

from .flow import live_after
from .ir import Code, Reg


@dataclass
class Life:
    """From the first to the last step where a register holds something useful."""

    reg: Reg
    start: int
    end: int
    crosses_call: bool = False


@dataclass
class Places:
    registers: dict[Reg, str]
    slots: dict[Reg, int]  # the ones that live in memory
    saved: list[str]  # registers that must be given back unchanged


def lives(code: Code) -> list[Life]:
    # An input arrives before the first step, even if nobody reads it.
    result = {reg: Life(reg, -1, 0) for reg in code.params}
    after = live_after(code.steps)
    for i, (step, live) in enumerate(zip(code.steps, after)):
        for reg in live | ({step.to} if step.to else set()):
            life = result.setdefault(reg, Life(reg, i, i))
            life.end = i + 1 if reg in live else max(i, life.end)
            if step.kind == "call" and reg in live and reg != step.to:
                life.crosses_call = True
    return sorted(result.values(), key=lambda life: life.start)


def allocate(code: Code, free_use: list[str], saved: list[str]) -> Places:
    """Linear scan: go through the lives in order, and hand out registers as they become free.

    A call may change the registers in free_use. It leaves the ones in saved alone.
    """
    places = Places({}, {}, [])
    active: list[Life] = []
    copied_from = {s.to: s.args[0] for s in code.steps if s.kind == "copy"}
    for life in lives(code):
        active = [other for other in active if other.end > life.start]
        taken = {places.registers[other.reg] for other in active}
        choice = saved if life.crosses_call else free_use + saved
        free = [name for name in choice if name not in taken]
        if free:
            wish = places.registers.get(copied_from.get(life.reg))
            places.registers[life.reg] = wish if wish in free else free[0]
            active.append(life)
            continue
        # None is left. The one that is needed for the longest time goes to memory.
        rivals = [other for other in active if places.registers[other.reg] in choice]
        longest = max([*rivals, life], key=lambda other: other.end)
        places.slots[longest.reg] = len(places.slots)
        if longest is not life:
            places.registers[life.reg] = places.registers.pop(longest.reg)
            active.remove(longest)
            active.append(life)
    places.saved = [name for name in saved if name in places.registers.values()]
    return places
```
:::

:::solution flint/machine.py, new
```python
"""Write the steps as assembly, with the registers that the allocator picked."""

from .allocator import Places, allocate
from .ir import COMPARE, Code, Operand, Reg, Step
from .targets import Arm64, Target


class Writer:
    """What both processors share."""

    FREE_USE: list[str]
    SAVED: list[str]

    def __init__(self, target: Target):
        self.target, self.out = target, target.out
        self.failures: list[
            tuple[str, Step]
        ] = []  # the calls that report errors, written at the end

    def function(self, code: Code, number: int) -> None:
        self.code, self.number = code, number
        self.places: Places = allocate(code, self.FREE_USE, self.SAVED)
        self.failures = []
        self.enter()
        for i, param in enumerate(code.params):
            self.move(param, self.target.INPUTS[i])
        for step in code.steps:
            self.step(step)
        for label, step in self.failures:
            self.target.place(label)
            self.failure(step)

    def label(self, name: str) -> str:
        return f"L{self.number}_{name}"

    def fails(self, step: Step) -> str:
        """The label of the code that reports this step's error."""
        self.failures.append((self.label(f"fail{len(self.failures)}"), step))
        return self.failures[-1][0]

    def step(self, step: Step) -> None:
        match step.kind:
            case "label":
                self.target.place(self.label(step.name))
            case "jump":
                self.target.jump(self.label(step.name))
            case "copy":
                self.copy(step.to, step.args[0])
            case "return":
                if step.args:
                    self.into(self.RESULT, step.args[0])
                self.leave()
            case "call":
                for register, arg in zip(self.target.INPUTS, step.args):
                    self.into(register, arg)
                self.target.call(step.name)
                if step.to:
                    self.move(step.to, self.RESULT)
            case "text":
                self.target.text(int(step.name))
                self.move(step.to, self.RESULT)
            case kind if kind in COMPARE:
                self.compare(step)
            case "/" | "%":
                self.divide(step)
            case "+" | "-" | "*" | "<<":
                self.arithmetic(step)
            case _:
                getattr(self, step.kind)(step)


class Arm64Writer(Writer):
    # x0 to x5 carry inputs, and x0, x1, x2 and x16 are used inside of single steps.
    FREE_USE = ["x9", "x10", "x11", "x12", "x13", "x14", "x15", "x8", "x7", "x6"]
    SAVED = [f"x{i}" for i in range(19, 29)]
    RESULT = "x0"

    def slot(self, reg: Reg) -> str:
        return f"[x29, #{16 + (len(self.places.saved) + self.places.slots[reg]) * 8}]"

    def enter(self) -> None:
        saved, name = self.places.saved, self.target.symbol(self.code.name)
        self.frame = 16 + (len(saved) + len(self.places.slots) + 1) // 2 * 16
        self.has_frame = self.frame > 16 or any(s.kind == "call" for s in self.code.steps)
        self.out(f".globl {name}", ".p2align 2", f"{name}:")
        if self.has_frame:
            self.out(f"sub sp, sp, #{self.frame}", "stp x29, x30, [sp]", "mov x29, sp")
            for i, register in enumerate(saved):
                self.out(f"str {register}, [x29, #{16 + i * 8}]")

    def leave(self) -> None:
        if self.has_frame:
            for i, register in enumerate(self.places.saved):
                self.out(f"ldr {register}, [x29, #{16 + i * 8}]")
            self.out("ldp x29, x30, [sp]", f"add sp, sp, #{self.frame}")
        self.out("ret")

    def into(self, register: str, value: Operand) -> None:
        """Put a value into this real register."""
        if isinstance(value, int):
            self.target.number(value, register)
        elif value in self.places.slots:
            self.out(f"ldr {register}, {self.slot(value)}")
        else:
            self.out(f"mov {register}, {self.places.registers[value]}")

    def where(self, value: Operand, spare: str) -> str:
        """The register that holds a value. If it isn't in one yet, the spare one."""
        if isinstance(value, Reg) and value in self.places.registers:
            return self.places.registers[value]
        self.into(spare, value)
        return spare

    def small(self, value: Operand, spare: str) -> str:
        """The same, but a number that fits into the instruction stays a number."""
        return (
            f"#{value}"
            if isinstance(value, int) and 0 <= value < 4096
            else self.where(value, spare)
        )

    def goal(self, to: Reg) -> str:
        return self.places.registers.get(to, "x0")

    def move(self, to: Reg, register: str) -> None:
        """Put a result where it belongs."""
        if to in self.places.slots:
            self.out(f"str {register}, {self.slot(to)}")
        elif to in self.places.registers and self.places.registers[to] != register:
            self.out(f"mov {self.places.registers[to]}, {register}")

    def copy(self, to: Reg, value: Operand) -> None:
        if isinstance(value, Reg) and self.places.registers.get(to, 1) == self.places.registers.get(
            value, 2
        ):
            return
        goal = self.goal(to)
        self.into(goal, value)
        self.move(to, goal)

    def arithmetic(self, step: Step) -> None:
        kind, (a, b), goal = step.kind, step.args, self.goal(step.to)
        if kind == "+" and isinstance(b, int) and -4096 < b < 0:
            kind, b = "-", -b
        elif kind == "-" and isinstance(b, int) and -4096 < b < 0:
            kind, b = "+", -b
        left = "xzr" if a == 0 else self.where(a, "x0")
        right = self.where(b, "x1") if kind == "*" or left == "xzr" else self.small(b, "x1")
        self.out(
            f"{ {'+': 'add', '-': 'sub', '*': 'mul', '<<': 'lsl'}[kind] } {goal}, {left}, {right}"
        )
        self.move(step.to, goal)

    def compare(self, step: Step) -> None:
        self.out(f"cmp {self.where(step.args[0], 'x0')}, {self.small(step.args[1], 'x1')}")
        condition = self.target.CONDITIONS[step.kind]
        if step.to is None:
            self.out(f"b.{condition} {self.label(step.name)}")
        else:
            goal = self.goal(step.to)
            self.out(f"cset {goal}, {condition}")
            self.move(step.to, goal)

    def divide(self, step: Step) -> None:
        a, b, goal = (
            self.where(step.args[0], "x0"),
            self.where(step.args[1], "x1"),
            self.goal(step.to),
        )
        if step.matters:
            self.out(f"cbz {b}, {self.fails(step)}")
        if step.kind == "/":
            self.out(f"sdiv {goal}, {a}, {b}")
        else:
            self.out(f"sdiv x2, {a}, {b}", f"msub {goal}, x2, {b}, {a}")
        self.move(step.to, goal)

    def check(self, step: Step) -> None:
        items, index = self.where(step.args[0], "x1"), self.where(step.args[1], "x0")
        self.out(f"ldr x2, [{items}]", f"cmp {index}, x2", f"b.hs {self.fails(step)}")

    def element(self, step: Step, shift: int) -> str:
        """The address of an element, as it is written in a load or store."""
        items, index = self.where(step.args[0], "x1"), step.args[1]
        if isinstance(index, int) and 0 <= index < 4000:
            return f"[{items}, #{8 + (index << shift)}]"
        self.out(f"add x16, {items}, {self.where(index, 'x0')}, lsl #{shift}")
        return "[x16, #8]"

    def load(self, step: Step) -> None:
        goal = self.goal(step.to)
        self.out(f"ldr {goal}, {self.element(step, 3)}")
        self.move(step.to, goal)

    def byte(self, step: Step) -> None:
        goal = self.goal(step.to)
        self.out(f"ldrb w{goal[1:]}, {self.element(step, 0)}")
        self.move(step.to, goal)

    def store(self, step: Step) -> None:
        address = self.element(step, 3)
        self.out(f"str {self.where(step.args[2], 'x2')}, {address}")

    def length(self, step: Step) -> None:
        goal = self.goal(step.to)
        self.out(f"ldr {goal}, [{self.where(step.args[0], 'x1')}]")
        self.move(step.to, goal)

    def failure(self, step: Step) -> None:
        if step.kind == "check":
            self.into("x0", step.args[1])
            self.out("mov x1, x2")
            self.target.number(step.line, "x2")
            self.target.call("flint_index_error")
        else:
            self.target.number(step.line)
            self.target.call("flint_divide_error")


class X86Writer(Writer):
    # The input registers, rax, rcx and rdx are used inside of single steps.
    FREE_USE = ["r10", "r11"]
    SAVED = ["rbx", "r12", "r13", "r14", "r15"]
    RESULT = "rax"

    def slot(self, reg: Reg) -> str:
        return f"[rbp - {(len(self.places.saved) + self.places.slots[reg] + 1) * 8}]"

    def enter(self) -> None:
        saved, name = self.places.saved, self.target.symbol(self.code.name)
        self.out(f".globl {name}", f"{name}:", "push rbp", "mov rbp, rsp")
        size = (len(saved) + len(self.places.slots) + 1) // 2 * 16
        if size:
            self.out(f"sub rsp, {size}")
        for i, register in enumerate(saved):
            self.out(f"mov [rbp - {(i + 1) * 8}], {register}")

    def leave(self) -> None:
        for i, register in enumerate(self.places.saved):
            self.out(f"mov {register}, [rbp - {(i + 1) * 8}]")
        self.out("mov rsp, rbp", "pop rbp", "ret")

    def operand(self, value: Operand, spare: str) -> str:
        """A value as the right side of an instruction: a small number, a register or memory."""
        if isinstance(value, int):
            if -(2**31) <= value < 2**31:
                return str(value)
            self.target.number(value, spare)
            return spare
        return self.places.registers.get(value) or "qword ptr " + self.slot(value)

    def into(self, register: str, value: Operand) -> None:
        if value == 0:
            self.out(f"xor {short(register)}, {short(register)}")
        elif (source := self.operand(value, register)) != register:
            self.out(f"mov {register}, {source}")

    def where(self, value: Operand, spare: str) -> str:
        if isinstance(value, Reg) and value in self.places.registers:
            return self.places.registers[value]
        self.into(spare, value)
        return spare

    def goal(self, to: Reg) -> str:
        return self.places.registers.get(to, "rax")

    def move(self, to: Reg, register: str) -> None:
        if to in self.places.slots:
            self.out(f"mov {self.slot(to)}, {register}")
        elif to in self.places.registers and self.places.registers[to] != register:
            self.out(f"mov {self.places.registers[to]}, {register}")

    def copy(self, to: Reg, value: Operand) -> None:
        goal = self.goal(to)
        self.into(goal, value)
        self.move(to, goal)

    def arithmetic(self, step: Step) -> None:
        a, b = step.args
        goal, right = self.goal(step.to), self.operand(b, "rcx")
        if goal == right:
            goal = "rax"  # the first instruction would overwrite the right side
        self.into(goal, a)
        self.out(
            f"{ {'+': 'add', '-': 'sub', '*': 'imul', '<<': 'shl'}[step.kind] } {goal}, {right}"
        )
        self.move(step.to, goal)

    def compare(self, step: Step) -> None:
        self.out(f"cmp {self.where(step.args[0], 'rax')}, {self.operand(step.args[1], 'rcx')}")
        condition = self.target.CONDITIONS[step.kind]
        if step.to is None:
            self.out(f"j{condition} {self.label(step.name)}")
        else:
            self.out(f"set{condition} al", "movzx eax, al")
            self.move(step.to, "rax")

    def divide(self, step: Step) -> None:
        b = step.args[1]
        self.into("rcx", b)
        self.into("rax", step.args[0])
        if step.matters:
            self.out("test rcx, rcx", f"je {self.fails(step)}")
        self.out("cqo", "idiv rcx")
        self.move(step.to, "rax" if step.kind == "/" else "rdx")

    def check(self, step: Step) -> None:
        items, index = self.where(step.args[0], "rcx"), self.where(step.args[1], "rax")
        self.out(f"cmp {index}, [{items}]", f"jae {self.fails(step)}")

    def element(self, step: Step, size: int) -> str:
        items, index = self.where(step.args[0], "rcx"), step.args[1]
        if isinstance(index, int) and 0 <= index < 2**27:
            return f"[{items} + {8 + index * size}]"
        return f"[{items} + {self.where(index, 'rax')}*{size} + 8]"

    def load(self, step: Step) -> None:
        goal = self.goal(step.to)
        self.out(f"mov {goal}, {self.element(step, 8)}")
        self.move(step.to, goal)

    def byte(self, step: Step) -> None:
        goal = self.goal(step.to)
        self.out(f"movzx {short(goal)}, byte ptr {self.element(step, 1)}")
        self.move(step.to, goal)

    def store(self, step: Step) -> None:
        address = self.element(step, 8)
        self.out(f"mov {address}, {self.where(step.args[2], 'rdx')}")

    def length(self, step: Step) -> None:
        goal = self.goal(step.to)
        self.out(f"mov {goal}, [{self.where(step.args[0], 'rcx')}]")
        self.move(step.to, goal)

    def failure(self, step: Step) -> None:
        if step.kind == "check":
            items = self.where(step.args[0], "rcx")
            self.into("rdi", step.args[1])
            self.out(f"mov rsi, [{items}]")
            self.target.number(step.line, "rdx")
            self.target.call("flint_index_error")
        else:
            self.target.number(step.line, "rdi")
            self.target.call("flint_divide_error")


def short(register: str) -> str:
    """The lower half of a register: eax for rax, and r10d for r10."""
    return register + "d" if register[1].isdigit() else "e" + register[1:]


def write(codes: list[Code], texts: list[bytes], target: Target) -> str:
    target.begin()
    writer = Arm64Writer(target) if isinstance(target, Arm64) else X86Writer(target)
    for number, code in enumerate(codes):
        writer.function(code, number)
    target.texts(texts)
    return "\n".join(target.lines) + "\n"
```
:::

:::solution flint/__main__.py, what changes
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
        print(compile_source(source, args.target, args.simple), end="")
    elif args.command == "build":
        build(source, args.output or args.file.with_suffix(""), args.simple)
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
from .machine import write
from .optimizer import optimize
from .parser import parse
from .targets import pick_target
```

Replace `compile_source`:

```python
def compile_source(source: str, target: str = "", simple: bool = False) -> str:
    """The assembly of a program."""
    if simple:
        program = parse(source)
        check(program)
        return generate(program, pick_target(target))
    codes, texts = compile_steps(source)
    return write(codes, texts, pick_target(target))
```

Replace `build`:

```python
def build(source: str, output: Path, simple: bool = False) -> None:
    """Make a program that runs. cc turns the assembly into machine code and adds the runtime."""
    assembly = compile_source(source, simple=simple)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "program.s")
        path.write_text(assembly)
        command = ["cc", "-O2", str(path), str(RUNTIME), "-o", str(output)]
        subprocess.run(command, check=True)
```
:::

:::solution test_flint.py, what changes
Replace in `class Tests`: `test_compiled`:

```python
    def test_compiled(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "program")
            for source, want in self.cases():
                for simple in (True, False):
                    with self.subTest(source=source, simple=simple):
                        build(source, path, simple)
                        result = subprocess.run([path], input=b"hi", capture_output=True)
                        self.assertEqual(
                            (result.stdout.decode(), result.stderr.decode().strip()), want
                        )
```
:::

> [!CHALLENGE]
> On ARM64, `madd x0, x1, x2, x3` does x0 = x3 + x1 × x2 in one instruction. Find a multiplication whose result is read only by the addition right after it, and turn both into one step.

## Quick reference

| Word | Meaning |
|---|---|
| live | the value may still be read later |
| life | from the first to the last place where it is live |
| spill | keep a value in memory, because no register is left |
| linear scan | go through the lives in order, and free what has ended |
| callee-saved | a function must give these registers back unchanged |

## Self-check

**Q1.** When can two numbered registers share a real one?

:::answer
When their lives don't overlap. One may end in the very step in which the other one begins, because a step reads its inputs before it writes its result.
:::

**Q2.** Why not give every value a register that survives calls?

:::answer
Each one that a function uses has to be saved at its start and loaded at its end. For a short function, that's more work than the function itself.
:::

**Q3.** Why keep the simple code generator?

:::answer
As one more opinion. If the optimized program and the simple one disagree, the mistake is in the new part. It is also a way out for the user, if the optimizer ever has a bug.
:::
