---
title: "CP0: number, the smallest compiler"
group: "Part 1: From text to a result"
summary: Write a compiler of 40 lines that turns one number into a program, and see what the assembler, the linker and the runtime do for you.
---
## What you'll build

A compiler for a very small language. A program in it is one number, and running the program prints that number:

```text
$ python3 number.py 42 > answer.s
$ cc answer.s runtime.c -o answer
$ ./answer
42
```

It isn't useful yet. But it does what every compiler does: a text goes in, and a program that runs on its own comes out.

## What you'll learn

- What a compiler does, and what it leaves to others
- To write assembly from Python
- What a runtime is
- To support two processors and two systems from the start

## Step 1: who does what

A processor runs **machine code**, which is just numbers. **Assembly** is the same thing written for people: one line for each instruction. Most compilers write assembly and let other tools do the rest:

```text
42  ->  number.py  ->  answer.s  ->  cc  ->  answer
text    your compiler  assembly      assembler   a program
                                     and linker
```

- The **assembler** turns each line of assembly into machine code.
- The **linker** puts the pieces together into one file that the system can start.

`cc` starts both. It is also a compiler for the language C, and we use that for a small helper file in step 3.

## Step 2: what do we want to come out?

Always begin with the result. Write by hand what the compiler should produce, and check that it works. Only then write the code that produces it. This is the assembly for the program `42` on a Mac with Apple silicon:

```asm
    .text
    .globl _flint_main
    .p2align 2
_flint_main:
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    mov x0, #42
    bl _flint_print_int
    ldp x29, x30, [sp], #16
    ret
```

Lines with a dot in front are not instructions. They tell the assembler something: `.text` says that code follows, `.globl` makes a name visible to other files, and `.p2align 2` puts the code at an address that is a multiple of 4.

The instructions:

| Instruction | What it does |
|---|---|
| `stp x29, x30, [sp, #-16]!` | saves the way back in memory, because the call below would overwrite it |
| `mov x29, sp` | notes where this function's part of the memory begins |
| `mov x0, #42` | puts 42 into the register `x0`, where a function expects its first input |
| `bl _flint_print_int` | calls the function that prints a number |
| `ldp x29, x30, [sp], #16` | gets the way back |
| `ret` | goes back |

A **register** is one of the few places inside the processor that hold a number. `x0` is one of them.

:::details The same for x86-64
```asm
    .intel_syntax noprefix
    .text
    .globl flint_main
flint_main:
    push rbp
    mov rdi, 42
    call flint_print_int
    pop rbp
    ret
```

`rdi` is the register for the first input. `push rbp` saves a register, and it also brings the stack to a multiple of 16, which calls need.
:::

## Step 3: the runtime

Printing a number is surprisingly long in assembly: divide by 10 again and again, collect the digits, ask the system to write them. Our compiler doesn't want to write that into every program. So we write it once, in a file that is added to every program. That is called the **runtime**. Every language has one, and some are huge.

`runtime.c` is written in C. You don't need to know C for this track, because these files are always given in full:

```c
// runtime.c - the small part of every program that isn't made by the compiler
#include <inttypes.h>
#include <stdio.h>

void flint_main(void);

void flint_print_int(int64_t n) { printf("%" PRId64 "\n", n); }

int main(void) {
    flint_main();
    return 0;
}
```

- `main` is the place where the system starts a program. It calls `flint_main`, which is the part that comes from our compiler.
- `flint_print_int` prints one number of 64 bits, and a line break.

All names begin with `flint_`, so that they can't clash with names from other files.

## Step 4: write the compiler

There are two processors and two systems. macOS wants a `_` in front of names, and Linux doesn't. Python knows where it runs:

```python
MAC = platform.system() == "Darwin"
ARM = platform.machine() in ("arm64", "aarch64")
_ = "_" if MAC else ""  # macOS puts this in front of every name
```

Then the program is a text with two gaps in it: the `_`, and the number.

```python
"""python3 number.py 42 > answer.s"""

import platform
import sys

MAC = platform.system() == "Darwin"
ARM = platform.machine() in ("arm64", "aarch64")
_ = "_" if MAC else ""  # macOS puts this in front of every name

if len(sys.argv) != 2 or not sys.argv[1].isdigit() or int(sys.argv[1]) > 65535:
    sys.exit("number.py: expected one number from 0 to 65535")
number = int(sys.argv[1])

if ARM:
    print(f"""\
    .text
    .globl {_}flint_main
    .p2align 2
{_}flint_main:
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    mov x0, #{number}
    bl {_}flint_print_int
    ldp x29, x30, [sp], #16
    ret""")
else:
    print(f"""\
    .intel_syntax noprefix
    .text
    .globl {_}flint_main
{_}flint_main:
    push rbp
    mov rdi, {number}
    call {_}flint_print_int
    pop rbp
    ret""")
if not MAC:
    print('    .section .note.GNU-stack,"",%progbits')
```

`f"""..."""` is a text over several lines in which `{number}` is replaced by the value of `number`. The backslash after the quotes leaves out the first line break.

> [!NOTE]
> The last line belongs to Linux. It says that this program doesn't need to run code from its stack. Without it, the linker prints a warning.

Try it, and look at `answer.s`. It is a normal text file, and you can change it and build it again:

```text
$ python3 number.py 1000 > answer.s && cc answer.s runtime.c -o answer && ./answer
1000
$ python3 number.py seven
number.py: expected one number from 0 to 65535
```

> [!PITFALL]
> Check what comes in. Without the test at the top, `number.py seven` would write `mov x0, #seven`, and the user would get a message from the assembler about a file they have never seen. A mistake in the program must be reported by the compiler, in words that belong to the program.

## Step 5: test it

`test.sh` compiles a few numbers, runs them, and compares:

```bash
# test.sh - compile a few numbers and run them: sh test.sh
for number in 0 7 42 65535; do
    python3 number.py $number > answer.s && cc answer.s runtime.c -o answer || exit 1
    got=$(./answer)
    test "$got" = "$number" || { echo "FAIL $number: got $got"; exit 1; }
done
if python3 number.py seven 2> /dev/null; then echo "FAIL seven should be an error"; exit 1; fi
echo "all tests passed"
```

```text
$ sh test.sh
all tests passed
$ rm -f answer answer.s
```

## Practice

**1.** Which of these are done by our compiler, and which by `cc`: writing `mov x0, #42`; turning it into machine code; finding `flint_print_int`; checking that the input is a number?

:::answer
Our compiler checks the input and writes the instruction. The assembler inside `cc` turns it into machine code, and the linker finds `flint_print_int` in the runtime.
:::

**2.** Change `number.py` so that it takes several numbers and prints each of them.

:::solution
Check each number, and write the two lines in the middle once for each:

```python
numbers = [int(text) for text in sys.argv[1:]]
lines = "\n".join(f"    mov x0, #{number}\n    bl {_}flint_print_int" for number in numbers)
```

Then put `{lines}` in the place of the two lines. On x86-64 the two lines are `mov rdi, {number}` and `call {_}flint_print_int`.
:::

**3.** The program `answer` runs without Python. Why?

:::answer
Python was only needed to write `answer.s`. After that, `answer` contains nothing but machine code, and the processor runs it directly. That is the difference between a compiler and an interpreter, which has to be there each time.
:::

## Project solution

> [!PROJECT]
> Make a folder with `number.py`, `runtime.c` and `test.sh` from this page, and get `sh test.sh` to print "all tests passed". Type the compiler yourself. It is short, and you'll need its ideas again in CP4.

All three files are shown in full above.

> [!CHALLENGE]
> Compile a number that is larger than 65535. On ARM64, one `mov` has room for only 16 bits, so a large number has to be put together from pieces: `movz x0, #1` followed by `movk x0, #2, lsl #16` makes 1 + 2 × 65536. On x86-64, `movabs rdi, NUMBER` takes any number of 64 bits. In CP4 you'll see one way to do it.

## Quick reference

| Word | Meaning |
|---|---|
| compiler | turns a program into another form, here into assembly |
| assembler | turns assembly into machine code |
| linker | joins pieces of machine code into one program |
| runtime | the part that every compiled program needs, written once |
| target | the kind of computer that the result is for |

## Self-check

**Q1.** Why write the wanted assembly by hand before writing the compiler?

:::answer
So that only one thing can be wrong at a time. If the output works when you write it by hand, then later mistakes are in the code that produces it.
:::

**Q2.** Why does the runtime contain `main`, and not our compiler's output?

:::answer
Things that are the same for every program belong in the runtime. The compiler only writes what is different: the program itself.
:::

**Q3.** Could a compiler write machine code directly, without assembly?

:::answer
Yes, and many do, because it is faster. But then it has to know how each instruction is written as a number, and how a program file is built. Assembly is much easier to read when you're looking for a mistake.
:::
