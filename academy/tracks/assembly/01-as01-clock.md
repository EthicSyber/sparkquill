---
title: "AS1: clock, seconds to hours"
group: "Part 1: The machine"
summary: Learn the registers and the arithmetic instructions, and write four functions that turn a number of seconds into a time and back.
---
## What you'll build

`clock` turns a number of seconds into hours, minutes and seconds:

```text
$ ./clock 3725
1:02:05
$ ./clock 86399
23:59:59
```

The four functions that do the arithmetic are yours, in assembly. A short C file calls them and prints the answer.

## What you'll learn

- The registers and their two sizes
- Adding, subtracting, multiplying and dividing
- How to get a remainder
- Where a function finds its inputs and leaves its result
- What happens when a number gets too big

## Step 1: the registers

ARM64 has 31 registers for everyday work, numbered 0 to 30. Each holds 64 **bits**, a bit being a single 0 or 1. You choose how much of one you use by its first letter:

| Name | Size | Largest whole number |
|---|---|---|
| `x0` to `x30` | 64 bits | 18,446,744,073,709,551,615 |
| `w0` to `w30` | the lower 32 bits of the same registers | 4,294,967,295 |

Writing to `w5` sets the upper half of `x5` to 0. There is also `xzr` (and `wzr`), which always reads as 0.

:::details The same for x86-64
x86-64 has 16 registers, and their names are older than the system behind them:

| 64 bits | Lower 32 | Lowest 8 |
|---|---|---|
| `rax` `rbx` `rcx` `rdx` | `eax` `ebx` `ecx` `edx` | `al` `bl` `cl` `dl` |
| `rsi` `rdi` `rbp` `rsp` | `esi` `edi` `ebp` `esp` | `sil` `dil` `bpl` `spl` |
| `r8` to `r15` | `r8d` to `r15d` | `r8b` to `r15b` |

Writing to a 32-bit name sets the upper half to 0 here too. `rsp` is taken: it points to the stack (AS4).
:::

## Step 2: arithmetic

An ARM64 instruction names the place for the result first, and then what goes in:

```asm
    add w0, w1, w2          // w0 = w1 + w2
    sub w0, w1, #10         // w0 = w1 - 10
    mul w0, w1, w2          // w0 = w1 * w2
    udiv w0, w1, w2         // w0 = w1 / w2, whole part only
```

The `u` in `udiv` stands for **unsigned**: numbers that are never below zero. `sdiv` is for numbers that can be. AS2 has more about that.

`add` and `sub` take a small plain number as their last input. `mul` and `udiv` only take registers, so the number has to be put in one first.

:::details The same for x86-64
Most instructions have two parts, and the first one is both an input and the result:

```asm
    add eax, ecx            // eax = eax + ecx
    sub eax, 10             // eax = eax - 10
    imul eax, ecx           // eax = eax * ecx
    imul eax, ecx, 60       // eax = ecx * 60
```

`div` is the odd one. It divides the 64-bit number in `edx:eax` (`edx` is its upper half) by the register you name. The quotient lands in `eax` and the remainder in `edx`. So you set `edx` to 0 first, and `xor edx, edx` is the usual way to do that.

> [!PITFALL]
> Forget to clear `edx`, and the division is of some huge number. When the quotient doesn't fit in `eax`, the program ends with "Floating point exception", although nothing in it uses floating point.
:::

## Step 3: a function's inputs and result

A function is a label, some instructions and a `ret`. For functions to work together, they all agree where things go. This agreement is the **calling convention**:

| | ARM64 | x86-64 (macOS, Linux) |
|---|---|---|
| Inputs, in order | `w0` to `w7` | `edi`, `esi`, `edx`, `ecx`, `r8d`, `r9d` |
| Result | `w0` | `eax` |
| Free to change | `w0` to `w17` | `eax`, `ecx`, `edx`, `esi`, `edi`, `r8d` to `r11d` |

(Use the 64-bit names for 64-bit values.) Keep to the registers in the last row and you never disturb your caller. AS4 shows how to use the others.

Hours are the seconds divided by 3600:

```asm
// w0 = total seconds. Result in w0.
function hours_of
    mov w1, #3600
    udiv w0, w0, w1
    ret
```

The input comes in `w0`, and the result leaves in `w0`. `w1` is a free register that holds 3600 for a moment.

## Step 4: remainders

`3725 / 3600` is 1. The 125 seconds that are left over are the **remainder**, and that is what the minutes come from. ARM64 has no instruction for it, so you work it out: divide, multiply back, and subtract. `msub` does the last two at once:

```asm
    udiv w2, w0, w1         // w2 = how many times w1 fits
    msub w0, w2, w1, w0     // w0 = w0 - w2 * w1
```

This pair is worth remembering. You will see it in every program that takes a number apart. Here it is in use:

```asm
function minutes_of
    mov w1, #3600
    udiv w2, w0, w1         // whole hours
    msub w0, w2, w1, w0     // w0 = w0 - w2 * w1: what the hours leave over
    mov w1, #60
    udiv w0, w0, w1
    ret
```

Follow it with 3725: `w2` becomes 1, `w0` becomes 3725 - 1 × 3600 = 125, and 125 / 60 is 2. Two minutes.

## Step 5: back to seconds

The other way round is `(hours × 60 + minutes) × 60 + seconds`. `madd` multiplies and adds in one instruction:

```asm
// w0 = hours, w1 = minutes, w2 = seconds. Result in w0.
function to_seconds
    mov w3, #60
    madd w0, w0, w3, w1     // w0 = hours * 60 + minutes
    madd w0, w0, w3, w2     // w0 = that * 60 + seconds
    ret
```

`w1` and `w2` are read before anything writes to them, so nothing needs saving.

## Step 6: watch it happen

Build the project (all the files are below), then stop inside `minutes_of`:

```text
$ lldb ./clock
(lldb) b minutes_of
(lldb) run 3725
-> 19  	    udiv w2, w0, w1         // whole hours
   20  	    msub w0, w2, w1, w0     // w0 = w0 - w2 * w1: what the hours leave over
(lldb) register read x0 x1
      x0 = 0x0000000000000e8d
      x1 = 0x0000000000000e10
(lldb) si
(lldb) si
(lldb) register read w0 w1 w2
      w0 = 0x0000007d
      w1 = 0x00000e10
      w2 = 0x00000001
```

`0xe8d` is 3725, `0xe10` is 3600 and `0x7d` is 125. To see everyday numbers, ask for decimal with `register read -f d w0`.

> [!TIP]
> When a function gives a wrong answer, don't stare at it. Stop at its first line, say out loud what each register should hold after the next instruction, type `si`, and look. The first line where you are wrong is the bug.

## Step 7: too big

A 32-bit register can't hold more than 4,294,967,295. Go past it and the number **wraps**: it starts again from 0, and nothing warns you. `to_seconds(1193047, 0, 0)` should be 4,294,969,200, which doesn't fit. You get 1904.

The processor doesn't treat that as an error. If it matters, use the 64-bit registers, or check the input before you do the arithmetic. Unchecked wrapping of a size is a classic security bug: a huge length wraps to a small one, too little memory is set aside, and then the full amount is written.

## Practice

**1.** Write `average(a, b)`, which returns the whole part of the average of two 32-bit numbers. Then think of an input for which the obvious way is wrong.

:::hint
Add the two, then divide by 2. When is the sum too big for 32 bits?
:::

:::solution
```asm
function average
    add x0, x0, x1          // 64 bits: the sum of two 32-bit numbers always fits
    lsr x0, x0, #1          // move every bit one place to the right: half of it
    ret
```

With `w` registers, the average of 4,000,000,000 and 4,000,000,000 would come out as 1,852,516,352, because the sum wraps. (This trusts the caller to have cleared the upper halves. To be safe, start with `mov w0, w0` and `mov w1, w1`, which clear them.)

On x86-64: `mov eax, edi`, `mov ecx, esi`, `add rax, rcx`, `shr rax, 1`, `ret`.
:::

**2.** What does this return for an input of 1234?

```asm
function mystery
    mov w1, #10
    udiv w2, w0, w1
    msub w0, w2, w1, w0
    ret
```

:::answer
4, the last digit. It is the remainder after dividing by 10. Do it again with the quotient and you get the next digit, 3. That is how numbers are turned into text.
:::

**3.** Why does `hours_of` put 3600 in a register, instead of writing `udiv w0, w0, #3600`?

:::answer
There is no such instruction. `udiv` only takes registers. Every ARM64 instruction is 4 bytes, and that has to hold the operation and all its parts, so most instructions have little or no room for a plain number.
:::

## Project solution

> [!PROJECT]
> Write `to_seconds`, `hours_of`, `minutes_of` and `seconds_of`, so that `make test` passes. The tests try every second of two days, and the largest number that fits. Copy `asm.h` from AS0.

:::solution clock.arm64.S
```asm
// clock.arm64.S - turn seconds into hours, minutes and seconds, and back
#include "asm.h"

// w0 = hours, w1 = minutes, w2 = seconds. Result in w0.
function to_seconds
    mov w3, #60
    madd w0, w0, w3, w1     // w0 = hours * 60 + minutes
    madd w0, w0, w3, w2     // w0 = that * 60 + seconds
    ret

// w0 = total seconds. Result in w0.
function hours_of
    mov w1, #3600
    udiv w0, w0, w1
    ret

function minutes_of
    mov w1, #3600
    udiv w2, w0, w1         // whole hours
    msub w0, w2, w1, w0     // w0 = w0 - w2 * w1: what the hours leave over
    mov w1, #60
    udiv w0, w0, w1
    ret

function seconds_of
    mov w1, #60
    udiv w2, w0, w1         // whole minutes
    msub w0, w2, w1, w0     // what the minutes leave over
    ret
```
:::

:::solution clock.x86.S
```asm
// clock.x86.S - turn seconds into hours, minutes and seconds, and back
#include "asm.h"

// edi = hours, esi = minutes, edx = seconds. Result in eax.
function to_seconds
    imul eax, edi, 60       // eax = hours * 60
    add eax, esi            //     + minutes
    imul eax, eax, 60       // eax = that * 60
    add eax, edx            //     + seconds
    ret

// edi = total seconds. Result in eax.
function hours_of
    mov eax, edi
    xor edx, edx            // div divides edx:eax, so edx must be 0
    mov ecx, 3600
    div ecx                 // eax = quotient, edx = remainder
    ret

function minutes_of
    mov eax, edi
    xor edx, edx
    mov ecx, 3600
    div ecx
    mov eax, edx            // go on with what the hours leave over
    xor edx, edx
    mov ecx, 60
    div ecx
    ret

function seconds_of
    mov eax, edi
    xor edx, edx
    mov ecx, 60
    div ecx
    mov eax, edx            // this time the remainder is the answer
    ret
```
:::

:::details The files around it: clock.h, main.c, Makefile
`clock.h` tells C what your functions are called and what they take. `uint32_t` is C's name for a 32-bit number that is never below zero:

```c
// clock.h - the functions written in assembly, described for C
#include <stdint.h>

uint32_t to_seconds(uint32_t hours, uint32_t minutes, uint32_t seconds);
uint32_t hours_of(uint32_t total);
uint32_t minutes_of(uint32_t total);
uint32_t seconds_of(uint32_t total);
```

`main.c`:

```c
// main.c - tries the assembly functions, or shows one time
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "clock.h"

static int failed;

static void check(const char *what, uint32_t got, uint32_t want) {
    if (got != want) {
        printf("FAIL %s: got %u, want %u\n", what, got, want);
        failed = 1;
    }
}

static int run_tests(void) {
    check("to_seconds(1, 2, 5)", to_seconds(1, 2, 5), 3725);
    check("to_seconds(0, 0, 0)", to_seconds(0, 0, 0), 0);
    check("hours_of(3725)", hours_of(3725), 1);
    check("minutes_of(3725)", minutes_of(3725), 2);
    check("seconds_of(3725)", seconds_of(3725), 5);
    check("hours_of(3599)", hours_of(3599), 0);
    check("minutes_of(3599)", minutes_of(3599), 59);
    check("seconds_of(3599)", seconds_of(3599), 59);
    // There and back again, for every second of two days.
    for (uint32_t t = 0; t < 172800; t++)
        check("there and back", to_seconds(hours_of(t), minutes_of(t), seconds_of(t)), t);
    // The largest number that fits in 32 bits.
    check("hours_of(4294967295)", hours_of(UINT32_MAX), 1193046);
    check("minutes_of(4294967295)", minutes_of(UINT32_MAX), 28);
    check("seconds_of(4294967295)", seconds_of(UINT32_MAX), 15);
    if (!failed) puts("all tests passed");
    return failed;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "test") == 0) return run_tests();
    if (argc != 2) {
        fprintf(stderr, "usage: clock SECONDS\n");
        return 2;
    }
    uint32_t t = (uint32_t)strtoul(argv[1], NULL, 10);
    printf("%u:%02u:%02u\n", hours_of(t), minutes_of(t), seconds_of(t));
    return 0;
}
```

`Makefile`:

```makefile
# Makefile
ARCH ?= $(shell uname -m)
ifneq ($(filter arm64 aarch64,$(ARCH)),)
CPU = arm64
else
CPU = x86
endif
CFLAGS ?= -std=c17 -Wall -Wextra -g

.PHONY: all test clean

all: clock

clock: main.c clock.$(CPU).S clock.h asm.h
	$(CC) $(CFLAGS) main.c clock.$(CPU).S -o $@

test: clock
	$(RUN) ./clock test

clean:
	rm -f clock
```
:::

> [!CHALLENGE]
> Add `days_of`, and make `hours_of` count from 0 to 23. Add a check for it to `main.c` first and watch it fail, then make it pass.

## Quick reference

| Need | ARM64 | x86-64 |
|---|---|---|
| Copy | `mov w0, w1` | `mov eax, ecx` |
| Add, subtract | `add w0, w1, w2` / `sub` | `add eax, ecx` / `sub` |
| Multiply | `mul w0, w1, w2` | `imul eax, ecx` |
| Multiply and add | `madd w0, w1, w2, w3` = w1 × w2 + w3 | two instructions |
| Divide (never below zero) | `udiv w0, w1, w2` | clear `edx`, then `div ecx` |
| Remainder | `udiv`, then `msub` | in `edx` after `div` |
| Double, halve | `lsl w0, w0, #1` / `lsr` | `shl eax, 1` / `shr` |

## Self-check

**Q1.** `w3` holds 7, and you write 9 to `x3`. What is in `w3`?

:::answer
9. They are the same register. `w3` is the lower half of `x3`.
:::

**Q2.** A function gets three numbers. Where are they, and where does the answer go?

:::answer
On ARM64 in `w0`, `w1` and `w2` (or their `x` names for 64-bit values), and the answer goes in `w0`. On x86-64 in `edi`, `esi` and `edx`, and the answer goes in `eax`.
:::

**Q3.** How do you get the remainder of a division on ARM64?

:::answer
Divide with `udiv`, then use `msub` to take the quotient times the divisor away from the number you started with.
:::
