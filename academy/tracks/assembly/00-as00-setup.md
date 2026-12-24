---
title: "AS0: Your first instructions"
group: "Part 1: The machine"
summary: Check your tools, write a program that is two instructions long, print a line of text, and watch the processor work in a debugger.
---
## What you'll build

Two tiny programs. The first ends with a number. The second prints a line of text:

```text
$ ./answer
$ echo $?
42
```

```text
$ ./hello
Hello from the metal
```

`$?` is the shell's name for the number that the last program ended with.

## What you'll learn

- What a processor does, and what assembly is
- How a text file becomes a program
- What a register, an instruction and a label are
- How to stop a program in the debugger and look inside

## Step 1: what a processor does

A processor does one simple thing, billions of times a second: it takes the next **instruction** from memory and carries it out. An instruction is tiny. "Put 42 in this place." "Add these two numbers." "If the last result was zero, go on over there."

The processor keeps the numbers it is working on in **registers**: about thirty (ARM64) or sixteen (x86-64) small boxes inside the chip, each big enough for one number.

In memory an instruction is itself just a number. **Machine code** is those numbers. **Assembly** is the same thing written with words, one line for each instruction, so that people can read it. The program that turns the words into numbers is called an **assembler**.

## Step 2: check your tools

You need an assembler, a linker and a debugger. They come together with a C compiler.

On a Mac, in Terminal:

```bash
xcode-select --install     # does nothing if you have them already
cc --version
uname -m                   # arm64 on Apple silicon, x86_64 on an Intel Mac
```

On Ubuntu or Debian Linux (also inside WSL on Windows):

```bash
sudo apt update && sudo apt install build-essential lldb
cc --version
uname -m                   # aarch64 or x86_64
```

`arm64` and `aarch64` are two names for the same thing. This track says ARM64.

Make a folder for the track, with one folder in it for each module:

```bash
mkdir -p ~/assembly/as0-hello
cd ~/assembly/as0-hello
```

## Step 3: the helper file

macOS and Linux use the same instructions, but their tools disagree about a few details, such as whether the name `main` is written `_main`. The file below hides that behind a handful of short names, so the same code works on both. You don't have to understand it yet. Save it as `asm.h`; every module uses a copy of it.

```asm
// asm.h - hides the small differences between macOS and Linux
//   function NAME        start a function that other files can call
//   callc NAME           call a function, such as puts from the C library
//   address REG, LABEL   put the address of LABEL in REG
//   constants            what follows is read-only data
//   code                 what follows is instructions

#if defined(__x86_64__)
.intel_syntax noprefix
#endif

#if defined(__APPLE__)          // macOS: C names get an underscore in front

.macro function name
    .text
    .globl _\name
    .p2align 4
_\name:
.endm
.macro constants
    .section __TEXT,__const
.endm

#if defined(__aarch64__)
.macro callc name
    bl _\name
.endm
.macro address reg, label
    adrp \reg, \label@PAGE
    add \reg, \reg, \label@PAGEOFF
.endm
#else
.macro callc name
    call _\name
.endm
.macro address reg, label
    lea \reg, [rip + \label]
.endm
#endif

#else                           // Linux

.section .note.GNU-stack, "", %progbits     // this program needs no executable stack

.macro function name
    .text
    .globl \name
    .type \name, %function
    .p2align 4
\name:
.endm
.macro constants
    .section .rodata
.endm

#if defined(__aarch64__)
.macro callc name
    bl \name
.endm
.macro address reg, label
    adrp \reg, \label
    add \reg, \reg, :lo12:\label
.endm
#else
.macro callc name
    call \name@PLT
.endm
.macro address reg, label
    lea \reg, [rip + \label]
.endm
#endif
#endif

.macro code
    .text
.endm

    .text
```

Those `.macro` lines define new words. Wherever you write `function main`, the assembler puts the lines of the macro there instead.

## Step 4: two instructions

Save this as `answer.arm64.S`, with a capital S:

```asm
// answer.arm64.S - the smallest program: end with a number
#include "asm.h"

function main
    mov w0, #42             // the result goes in w0
    ret                     // go back to whoever called us
```

:::details The same for x86-64
Save it as `answer.x86.S`:

```asm
// answer.x86.S - the smallest program: end with a number
#include "asm.h"

function main
    mov eax, 42             // the result goes in eax
    ret                     // go back to whoever called us
```
:::

Line by line:

- `//` starts a comment. Everything after it is for people.
- `#include "asm.h"` brings in the helper file.
- `function main` is a **label**: a name for the place where the next instruction is. A program starts at `main`.
- `mov w0, #42` puts the number 42 in register `w0`. The place to write to comes **first**. `#` marks a plain number in ARM64.
- `ret` goes back to whoever called this function. For `main`, that is the system's start-up code, which ends the program and hands `w0` to the shell.

Build it and run it (use `answer.x86.S` on x86-64):

```bash
cc -g answer.arm64.S -o answer
./answer
echo $?
```

```text
42
```

> [!PITFALL]
> The file name must end in `.S` with a capital S. With a small `.s`, the compiler skips the step that reads `#include`, and you get errors about unknown names such as `function`.

> [!NOTE]
> The shell keeps only the lowest 8 bits of the result, so you can see numbers from 0 to 255. Return 300 and `echo $?` shows 44, which is 300 - 256.

## Step 5: see the machine code

`objdump -d` turns machine code back into words. This is the ARM64 program:

```text
$ objdump -d answer | grep -A 2 '<main>:'
0000000000000720 <main>:
     720: 52800540     	mov	w0, #0x2a               // =42
     724: d65f03c0     	ret
```

The left column is where the instruction is, then comes the instruction as a number, then its words. Every ARM64 instruction is exactly 4 bytes long. The numbers are written in **hexadecimal**, where a digit goes from 0 to f, and `0x2a` is 42.

:::details The same for x86-64
```text
$ objdump -d -M intel answer | grep -A 2 '<main>:'
0000000000001130 <main>:
    1130:	b8 2a 00 00 00       	mov    eax,0x2a
    1135:	c3                   	ret
```

Instructions have different lengths here: 5 bytes and 1 byte.
:::

## Step 6: call a function that prints

Printing needs the operating system's help. The C library, which is part of every system, has a function `puts` that prints a line. To call it, you put the address of the text in the **first input register** and then jump to it:

```asm
// hello.arm64.S - print a line of text
#include "asm.h"

function main
    stp x29, x30, [sp, #-16]!   // save the way back (more in AS4)
    address x0, message         // first input of puts: where the text is
    callc puts
    mov w0, #0                  // 0 means "all went well"
    ldp x29, x30, [sp], #16     // restore the way back
    ret

constants
message:
    .asciz "Hello from the metal"
```

:::details The same for x86-64
```asm
// hello.x86.S - print a line of text
#include "asm.h"

function main
    push rbp                    // line up the stack for the call (more in AS4)
    address rdi, message        // first input of puts: where the text is
    callc puts
    mov eax, 0                  // 0 means "all went well"
    pop rbp
    ret

constants
message:
    .asciz "Hello from the metal"
```
:::

What is new:

- `constants` says that what follows is data that never changes. `.asciz` puts a text there, with a 0 byte at its end so that `puts` knows where to stop.
- `address x0, message` puts the **address** of the text in `x0`: a number that says where in memory it is. Not the text itself, which wouldn't fit.
- `callc puts` calls the function. When it is done, the program goes on with the next line.
- The `stp` and `ldp` lines (`push` and `pop` on x86-64) are needed around a call. AS4 explains them. For now, copy them.

`w0` and `x0` are the same register: `x0` is all 64 bits of it, `w0` the lower 32. An address needs all 64.

> [!PITFALL]
> Leave out the first and last of those lines on ARM64 and the program hangs at `ret`. The call to `puts` writes the way back from `puts` over the way back from `main`.

## Step 7: look inside

The debugger runs a program one instruction at a time. `lldb` comes with the tools on a Mac, and works the same on Linux:

```bash
lldb ./answer
```

Type these at its `(lldb)` prompt:

| Type | It means |
|---|---|
| `breakpoint set --name main` or `b main` | stop when `main` starts |
| `run` | start the program |
| `register read x0` | show a register (`eax` on x86-64) |
| `si` | carry out one instruction (step instruction) |
| `disassemble` | show the instructions around here |
| `quit` | leave |

Stop at `main`, look at `x0`, type `si`, and look at `x0` again: the 42 arrives. Everything else in this track is that, with more instructions.

> [!TIP]
> `lldb` may stop one instruction after the start of the function, because it expects the first one to be housekeeping. If `mov` is already done when you get there, set the breakpoint on the exact address instead: `breakpoint set --skip-prologue false --name main`.

> [!NOTE]
> On Linux you may meet `gdb` instead. `break main`, `run`, `info registers x0`, `stepi` and `disassemble` do the same things there.

## Practice

**1.** Change `answer` so that `echo $?` shows 7.

:::solution
Change one number: `mov w0, #7` (or `mov eax, 7`), build again, and run it.
:::

**2.** What does `echo $?` show if the program returns 256? Say it before you try it.

:::answer
0. Only the lowest 8 bits are kept, and 256 is one more than the largest number 8 bits can hold, so they are all 0. A program that returns 256 for "it failed" looks like a success.
:::

**3.** Print two lines instead of one.

:::hint
Call `puts` twice. The first input register must be set again before the second call, because `puts` is free to change it.
:::

:::solution
```asm
    address x0, message
    callc puts
    address x0, second
    callc puts
```

And next to `message`, in the `constants` part:

```asm
second:
    .asciz "And a second line"
```
:::

## Project solution

> [!PROJECT]
> Build both programs with one command, and check them with another:
> 1. `make` builds `answer` and `hello` for the processor you have;
> 2. `make test` checks that the first ends with 42 and the second prints its line.

:::solution The Makefile
`make` reads this file and runs the commands that are needed. The lines under a name start with a **tab**, not spaces. `uname -m` picks the right source file.

```makefile
# Makefile
ARCH ?= $(shell uname -m)
ifneq ($(filter arm64 aarch64,$(ARCH)),)
CPU = arm64
else
CPU = x86
endif

.PHONY: all test clean

all: answer hello

%: %.$(CPU).S asm.h
	$(CC) -g $< -o $@

test: answer hello
	$(RUN) ./answer; test $$? -eq 42
	test "$$($(RUN) ./hello)" = "Hello from the metal"
	@echo "all tests passed"

clean:
	rm -f answer hello
```

```bash
make && make test
```

```text
all tests passed
```
:::

> [!CHALLENGE]
> Run `cc -S -O1 -x c - -o -` , type `int main(void) { return 42; }`, and press Ctrl+D. The compiler prints the assembly it would write. Find your two instructions in it.

## Quick reference

| Need | ARM64 | x86-64 |
|---|---|---|
| Put a number in a register | `mov w0, #42` | `mov eax, 42` |
| Go back to the caller | `ret` | `ret` |
| Result of a function | `w0` / `x0` | `eax` / `rax` |
| First input of a function | `w0` / `x0` | `edi` / `rdi` |
| Address of a label (our macro) | `address x0, message` | `address rdi, message` |
| Call a C function (our macro) | `callc puts` | `callc puts` |
| Build | `cc -g file.S -o file` | the same |
| See machine code | `objdump -d file` | `objdump -d -M intel file` |

## Self-check

**Q1.** What is the difference between assembly and machine code?

:::answer
Machine code is the numbers that the processor reads. Assembly is the same instructions written as words, one line each. An assembler translates one into the other, and `objdump -d` translates back.
:::

**Q2.** Why does `hello` put an address in the register instead of the text?

:::answer
A register holds one number of 64 bits, which is 8 bytes. A text can be any length, so it stays in memory, and the function gets the number that says where it starts. `puts` then reads byte by byte until it finds the 0 at the end.
:::

**Q3.** What does a label cost when the program runs?

:::answer
Nothing. A label is a name for a place. The assembler and the linker replace it with a number, and no instruction is made for it.
:::
