---
title: "AS6: detective, read what a compiler wrote"
group: "Part 2: Working with others"
summary: See how a compiler turns C into assembly, with and without optimising, learn its favourite tricks, and work out what four unknown functions do.
---
## What you'll build

Four functions without names, comments or source code. You find out what they do by reading them, and check your ideas by calling them:

```text
$ ./detective 1 30 12
18
$ ./detective 2 "one two three"
2
$ ./detective 3 64
1
$ ./detective 4 "421 files"
421
```

Reading a program from its machine code is called **reverse engineering**. People do it to find out what a virus does, why a program crashes, or how an old file format works.

## What you'll learn

- How to make the compiler show its assembly
- What "optimised" means, with real examples
- To recognise the patterns that compilers use
- A method for reading an unknown function

> [!NOTE]
> The examples come from Clang 18, building for an Apple silicon Mac. Yours may pick other registers, or another order. The patterns stay the same. A few lines of C appear here, and each one is explained.

## Step 1: ask the compiler

`-S` makes the compiler stop at the assembly. Save this as `ex.c`:

```c
int add_three(int a, int b, int c) { return a + b + c; }
```

It says: a function `add_three` takes three whole numbers (`int` is a signed 32-bit number) and returns their sum. Now ask for its assembly:

```bash
cc -S -O0 ex.c -o -        # not optimised
cc -S -O2 ex.c -o -        # optimised
```

On x86-64, add `-masm=intel`. You'll see many lines that start with a dot. They are notes for the assembler and the debugger, and you can skip them.

## Step 2: not optimised, optimised

This is `-O0`, the default:

```asm
_add_three:
    sub sp, sp, #16
    str w0, [sp, #12]
    str w1, [sp, #8]
    str w2, [sp, #4]
    ldr w8, [sp, #12]
    ldr w9, [sp, #8]
    add w8, w8, w9
    ldr w9, [sp, #4]
    add w0, w8, w9
    add sp, sp, #16
    ret
```

And this is `-O2`:

```asm
_add_three:
    add w8, w1, w0
    add w0, w8, w2
    ret
```

Without optimising, every value lives on the stack, and is loaded and stored for every step. It is slow, but a debugger can always show you each variable. With optimising, values stay in registers, and whatever isn't needed disappears.

> [!TIP]
> When you read a program you don't know, first find out which kind it is. Inputs stored to the stack straight away mean `-O0`. That code is long, but easy to follow. Optimised code is short, and every line counts.

## Step 3: the compiler's tricks

**Multiplying by a small number.** `n * 10` becomes two cheap steps, because `lsl #2` is times 4 and `lsl #1` is times 2:

```asm
_times_ten:
    add w8, w0, w0, lsl #2      // n + 4n = 5n
    lsl w0, w8, #1              // times 2
    ret
```

**Dividing by a number that is known.** Division is slow, so `n / 10` becomes a multiplication with a strange number:

```asm
_by_ten:
    mov w8, #52429
    movk w8, #52428, lsl #16    // w8 = 0xCCCCCCCD
    umull x8, w0, w8
    lsr x0, x8, #35
    ret
```

`0xCCCCCCCD` is 2 to the power of 35, divided by 10 and rounded up. Multiplying by it and then shifting right by 35 is dividing by 10, and it gives the right answer for every 32-bit number. A large odd constant, a multiplication and a shift nearly always mean a division. (`movk` fills in 16 bits and keeps the rest: a 32-bit number doesn't fit in one instruction.)

**Choosing.** In C, "if a is greater than b, return a, otherwise return b" is a decision. In the optimised code there is no jump:

```asm
_larger:
    cmp w0, w1
    csel w0, w0, w1, gt
    ret
```

**Loops** are turned around. This one adds up a list, with the address in `x0` and the count in `x1`:

```asm
_total:
    mov x8, #0
    cbz x1, LBB4_2              // an empty list: skip the loop
LBB4_1:
    ldrsw x9, [x0], #4
    add x8, x8, x9
    subs x1, x1, #1
    b.ne LBB4_1
LBB4_2:
    mov x0, x8
    ret
```

Compare it with your `sum_ints` from AS3. The test moved to the bottom, so each round has one branch instead of two. The index is gone: the count runs down to 0, and the address moves along.

## Step 4: patterns to recognise

| You see | It probably is |
|---|---|
| `stp x29, x30, [sp, #-N]!` | the start of a function that calls others |
| inputs stored to the stack at once | code that isn't optimised |
| a branch back up | a loop, and the condition next to it is its end |
| `ldrb` with `#1`, then a test for 0 | walking along a text |
| `[x0, x1, lsl #2]` or `ldr w, [x], #4` | a list of 32-bit numbers |
| `sub w, w, #48` and a comparison with 9 | is this byte a digit? (`0` is 48) |
| `sub w, w, #97` and a comparison with 25 | is this byte a small letter? |
| a large odd constant, `umull`, `lsr` | dividing by a fixed number |
| `udiv`, then `msub` | a remainder |
| `eor w0, w0, w0` or `xor eax, eax` | setting a register to 0 |
| `brk` or `ud2` | a place the program should never reach |

## Step 5: a method

1. **Inputs and result.** Which of `x0` to `x7` are read before they are written? Those are the inputs. What is in `x0` at `ret`?
2. **Sizes.** `ldrb`, `ldr w` and `ldr x` tell you what the memory holds.
3. **Shape.** Mark the labels and the branches. Up is a loop, down is a decision.
4. **Name the registers.** Write "count", "text", "sum" next to them as soon as you have an idea.
5. **Try it on paper** with one small input, and then with 0 or nothing.
6. **Say it in one sentence.** If you need three, look again.

Let's use it on the first one:

```asm
function mystery1
    sub w8, w1, w0
    subs w9, w0, w1
    csel w0, w9, w8, hi
    ret
```

`w0` and `w1` are read first, so there are two inputs, both 32-bit numbers. No loop, no memory. `w8` is b - a, and `w9` is a - b. `subs` also sets the flags, and `csel` with `hi` takes a - b if a is higher, or else b - a. So it is always the larger minus the smaller. In one sentence: **the distance between two numbers**. Now check it: 30 and 12 give 18, and so do 12 and 30.

## Practice

Work out the other three before you open the answers. Call them with your own inputs whenever you have an idea.

**1.** What does `mystery2` do?

```asm
function mystery2
    mov w8, #0
    b Ltwo_c
Ltwo_a:
    add w8, w8, #1
Ltwo_b:
    add x0, x0, #1
Ltwo_c:
    ldrb w9, [x0]
    cmp w9, #32
    b.eq Ltwo_a
    cbnz w9, Ltwo_b
    mov x0, x8
    ret
```

:::hint
32 is the code of one particular character. Which one? The loop starts in the middle.
:::

:::answer
It counts the spaces in a text. `x0` walks along the text, and `w8` is the count. A byte of 32 (a space) goes through `Ltwo_a`, which adds 1. Any other byte except 0 goes to `Ltwo_b`, which only moves on.
:::

**2.** What does `mystery3` do? Try 1, 2, 3, 4, 48, 64 and 0.

```asm
function mystery3
    sub w8, w0, #1
    tst w0, w8
    cset w8, eq
    cmp w0, #0
    csel w0, wzr, w8, eq
    ret
```

:::hint
`tst` is `and` without keeping the result. Write 64 and 63 in bits. What do they have in common?
:::

:::answer
It says whether the number is a power of two (1, 2, 4, 8 and so on). A power of two has a single bit that is 1. Subtracting 1 clears it and sets all the lower ones, so the two have no bit in common, and `n and (n - 1)` is 0. The last two lines handle 0, which isn't a power of two but would pass the test.
:::

**3.** What does `mystery4` do? What does it do with `12a4`, and with a number that is too large?

```asm
function mystery4
    ldrb w9, [x0]
    sub w10, w9, #48
    cmp w10, #9
    b.hi Lfour_b
    mov x8, x0
    mov w0, #0
    add x8, x8, #1
    mov w10, #10
Lfour_a:
    mul w11, w0, w10
    sub w9, w9, #48
    add w0, w11, w9, uxtb
    ldrb w9, [x8], #1
    sub w11, w9, #48
    cmp w11, #10
    b.lo Lfour_a
    ret
Lfour_b:
    mov w0, #0
    ret
```

:::hint
48 is the code of `0`. In the loop, the result so far is multiplied by 10.
:::

:::answer
It turns the digits at the start of a text into a number, and stops at the first byte that isn't a digit. `12a4` gives 12, and a text without digits gives 0. A number that is too large wraps, and nobody is told. If a program uses this for a size that came from outside, that is a security bug, and you just found it without seeing the source.
:::

## Project solution

> [!PROJECT]
> Build `detective`, and write one sentence for each function before you open the answers above. Then turn it around: write C or everyday words for each, compile a function of your own with `-O2`, and give it to a friend.

:::solution mystery.arm64.S
```asm
// mystery.arm64.S - written by a compiler; the comments were taken out
#include "asm.h"

function mystery1
    sub w8, w1, w0
    subs w9, w0, w1
    csel w0, w9, w8, hi
    ret

function mystery2
    mov w8, #0
    b Ltwo_c
Ltwo_a:
    add w8, w8, #1
Ltwo_b:
    add x0, x0, #1
Ltwo_c:
    ldrb w9, [x0]
    cmp w9, #32
    b.eq Ltwo_a
    cbnz w9, Ltwo_b
    mov x0, x8
    ret

function mystery3
    sub w8, w0, #1
    tst w0, w8
    cset w8, eq
    cmp w0, #0
    csel w0, wzr, w8, eq
    ret

function mystery4
    ldrb w9, [x0]
    sub w10, w9, #48
    cmp w10, #9
    b.hi Lfour_b
    mov x8, x0
    mov w0, #0
    add x8, x8, #1
    mov w10, #10
Lfour_a:
    mul w11, w0, w10
    sub w9, w9, #48
    add w0, w11, w9, uxtb
    ldrb w9, [x8], #1
    sub w11, w9, #48
    cmp w11, #10
    b.lo Lfour_a
    ret
Lfour_b:
    mov w0, #0
    ret
```
:::

:::solution mystery.x86.S
On x86-64, look out for `lea`: `[rax + 4*rax]` is times 5, and adding twice that to the digit makes "times 10, plus the digit".

```asm
// mystery.x86.S - written by a compiler; the comments were taken out
#include "asm.h"

function mystery1
    mov eax, esi
    sub eax, edi
    neg eax
    sub esi, edi
    cmovae eax, esi
    ret

function mystery2
    xor eax, eax
    jmp Ltwo_c
Ltwo_a:
    inc eax
Ltwo_b:
    inc rdi
Ltwo_c:
    movzx ecx, byte ptr [rdi]
    cmp ecx, 32
    je Ltwo_a
    test ecx, ecx
    jne Ltwo_b
    ret

function mystery3
    test edi, edi
    je Lthree_a
    lea ecx, [rdi - 1]
    xor eax, eax
    test edi, ecx
    sete al
    ret
Lthree_a:
    xor eax, eax
    ret

function mystery4
    movzx ecx, byte ptr [rdi]
    lea edx, [rcx - 48]
    xor eax, eax
    cmp dl, 9
    ja Lfour_b
    inc rdi
    xor eax, eax
Lfour_a:
    lea eax, [rax + 4*rax]
    add cl, -48
    movzx ecx, cl
    lea eax, [rcx + 2*rax]
    movzx ecx, byte ptr [rdi]
    lea edx, [rcx - 48]
    inc rdi
    cmp dl, 10
    jb Lfour_a
Lfour_b:
    ret
```
:::

:::details The files around it: main.c, Makefile
`main.c`:

```c
// main.c - call the mystery functions with your own inputs
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint32_t mystery1(uint32_t a, uint32_t b);
uint32_t mystery2(const char *text);
uint32_t mystery3(uint32_t n);
uint32_t mystery4(const char *text);

static uint32_t number(const char *text) { return (uint32_t)strtoul(text, NULL, 10); }

// Turns every clue into one line, so that a wrong copy of a function shows up.
static int run_tests(void) {
    const uint32_t got[] = {
        mystery1(30, 12), mystery1(12, 30), mystery1(0, 4294967295u), mystery1(7, 7),
        mystery2("one two  three"), mystery2(""), mystery2("ember"),
        mystery3(0), mystery3(1), mystery3(48), mystery3(64), mystery3(2147483648u),
        mystery4("421 files"), mystery4("files"), mystery4(""), mystery4("007"),
    };
    const uint32_t want[] = {18, 18, 4294967295u, 0, 3, 0, 0, 0, 1, 0, 1, 1, 421, 0, 0, 7};
    int failed = 0;
    for (size_t i = 0; i < sizeof got / sizeof got[0]; i++) {
        if (got[i] != want[i]) {
            printf("FAIL clue %zu: got %u, want %u\n", i, got[i], want[i]);
            failed = 1;
        }
    }
    if (!failed) puts("all tests passed");
    return failed;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "test") == 0) return run_tests();
    if (argc == 4 && argv[1][0] == '1') printf("%u\n", mystery1(number(argv[2]), number(argv[3])));
    else if (argc == 3 && argv[1][0] == '2') printf("%u\n", mystery2(argv[2]));
    else if (argc == 3 && argv[1][0] == '3') printf("%u\n", mystery3(number(argv[2])));
    else if (argc == 3 && argv[1][0] == '4') printf("%u\n", mystery4(argv[2]));
    else {
        fprintf(stderr, "usage: detective 1 A B | 2 TEXT | 3 N | 4 TEXT | test\n");
        return 2;
    }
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

all: detective

detective: main.c mystery.$(CPU).S asm.h
	$(CC) $(CFLAGS) main.c mystery.$(CPU).S -o $@

test: detective
	$(RUN) ./detective test

clean:
	rm -f detective
```
:::

:::solution The C they came from
```c
#include <stdint.h>
uint32_t mystery1(uint32_t a, uint32_t b) { return a > b ? a - b : b - a; }
uint32_t mystery2(const char *text) { uint32_t n = 0; for (; *text; text++) if (*text == ' ') n++; return n; }
uint32_t mystery3(uint32_t n) { return n != 0 && (n & (n - 1)) == 0; }
uint32_t mystery4(const char *text) { uint32_t n = 0; for (; *text >= '0' && *text <= '9'; text++) n = n * 10 + (uint32_t)(*text - '0'); return n; }
```

`for (; *text; text++)` means: as long as the byte at `text` isn't 0, do the work, then move on by one. `n & (n - 1)` is `and`, and `a > b ? a - b : b - a` is a choice between two values.
:::

> [!CHALLENGE]
> The website Compiler Explorer (godbolt.org) shows C and its assembly side by side, in color, for many compilers and processors. Put `mystery2` in, and compare `-O1` with `-O3`. At `-O3` you will meet registers that hold 16 bytes at once.

> [!TIP]
> Before you take apart a program that isn't yours, check that you may: licences and laws differ. Your own programs, open-source ones and exercises made for it are always fine. Never run an unknown program on your own computer just to see what it does.

## Quick reference

| Need | Command |
|---|---|
| Assembly from C | `cc -S -O2 file.c -o -` |
| Assembly from a program | `objdump -d program` |
| Only one function | `objdump --disassemble=name program` (GNU) or `--disassemble-symbols=_name` (Mac) |
| Texts inside a program | `strings program` |
| Names inside a program | `nm program` |
| Libraries it uses | `otool -L program` (Mac), `readelf -d program` (Linux) |

## Self-check

**Q1.** Why is code from `-O0` so much longer?

:::answer
It keeps every variable in memory, and loads and stores it for each step, so that a debugger can show and change it. Optimising keeps values in registers and removes work that isn't needed.
:::

**Q2.** You see `mov`, `movk`, `umull`, `lsr`, and no loop. What did the programmer write?

:::answer
Most likely a division by a fixed number. The constant and the shift together say which one.
:::

**Q3.** How do you find out how many inputs an unknown function has?

:::answer
Look for input registers (`x0` to `x7`, or `rdi`, `rsi`, `rdx` and so on) that are read before anything is written to them. It can still ignore an input, so the callers are worth a look too.
:::
