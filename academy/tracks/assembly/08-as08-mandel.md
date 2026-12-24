---
title: "AS8: mandel, numbers with a fraction"
group: "Part 3: Fast and safe"
summary: Work with floating-point registers, find out why 0.1 + 0.2 isn't 0.3, write your own square root, and draw the Mandelbrot set in the terminal.
---
## What you'll build

`mandel` draws one of the most famous pictures in mathematics, and every point of it is worked out by your function:

```text
$ ./mandel
                                           .                    
                                            ..:                 
                                         ...#+.                 
                                         =#####.                
                                 ..:. -:*-:###.-#.:    .        
                                  =#################@#=.        
                               .=#####################.         
                   ..: .:..   .:########################-       
                   ..#######:..#########################:       
               ....=##########:########################.        
   ##################################################.          
               ....=##########:########################.        
                   ..#######:..#########################:       
                   ..: .:..   .:########################-       
                               .=#####################.         
                                  =#################@#=.        
                                 ..:. -:*-:###.-#.:    .        
                                         =#####.                
                                         ...#+.                 
                                            ..:                 
                                           .
```

## What you'll learn

- The second set of registers, for numbers with a fraction
- How such numbers are stored, and why they are rarely exact
- Comparing them, and the odd value called NaN
- Turning whole numbers into fractions
- Getting closer to an answer step by step

## Step 1: how a fraction is stored

A register holds bits, so how do you write 0.1 in it? Like scientists write large and small numbers: 6.02 × 10²³. A **floating-point** number has three parts: a sign, the digits, and a power that says where the point goes. The processor uses powers of 2 instead of 10.

| Name in C | Bits | Correct digits | ARM64 | x86-64 |
|---|---|---|---|---|
| `float` | 32 | about 7 | `s0` to `s31` | `xmm0`, with instructions that end in `ss` |
| `double` | 64 | about 16 | `d0` to `d31` | `xmm0`, with instructions that end in `sd` |

These registers are separate from `x0` to `x30`. As before, `s0` is the lower half of `d0`.

Some numbers can't be written exactly with powers of 2, just as 1/3 can't be written exactly with decimals. 0.1 is one of them. What is stored is the nearest number that fits, so a small error creeps in:

```text
0.1 + 0.2 = 0.30000000000000004
```

> [!PITFALL]
> Don't check two fractions with "equal". Check whether they are close enough, as the tests of this lesson do. And never use them for money: count cents in whole numbers.

## Step 2: arithmetic

The names are the ones you know, with an `f` in front. Inputs come in `d0` to `d7`, and the result goes back in `d0`:

```asm
// d0 = degrees Fahrenheit. Result in d0: degrees Celsius.
function to_celsius
    address x0, thirty_two
    ldp d1, d2, [x0]            // d1 = 32, d2 = 1.8
    fsub d0, d0, d1
    fdiv d0, d0, d2
    ret
```

A few simple numbers, such as 1.0, 0.5 or 4.0, fit in an instruction: `fmov d1, #4.0`. Others come from memory. `ldp d1, d2, [x0]` loads two at once, from these:

```asm
constants
    .p2align 3
thirty_two:
    .double 32.0, 1.8
```

:::details The same for x86-64
Instructions can take one number straight from memory. `sd` stands for "scalar double": one 64-bit fraction.

```asm
// xmm0 = degrees Fahrenheit. Result in xmm0: degrees Celsius.
function to_celsius
    subsd xmm0, [rip + thirty_two]
    divsd xmm0, [rip + one_point_eight]
    ret
```
:::

## Step 3: an average

The count is a whole number, and the sum is a fraction. They are stored in completely different ways, so the count has to be converted first. `ucvtf` does that ("unsigned convert to float"):

```asm
// x0 = address of 64-bit fractions, x1 = how many (at least 1). Result in d0.
function average
    fmov d0, xzr                // the sum: 0
    mov x2, #0                  // index
Lavg_next:
    ldr d1, [x0, x2, lsl #3]    // 8 bytes each
    fadd d0, d0, d1
    add x2, x2, #1
    cmp x2, x1
    b.lo Lavg_next
    ucvtf d1, x1                // the count as a fraction
    fdiv d0, d0, d1
    ret
```

The other direction is `fcvtzs`: to a signed whole number, dropping what is after the point. 2.9 becomes 2, and -2.9 becomes -2.

:::details The same for x86-64
`cvtsi2sd` converts a whole number to a fraction, and `cvttsd2si` converts back:

```asm
// rdi = address of 64-bit fractions, rsi = how many (at least 1). Result in xmm0.
function average
    xorpd xmm0, xmm0            // the sum: 0
    xor ecx, ecx                // index
Lavg_next:
    addsd xmm0, [rdi + rcx*8]   // 8 bytes each
    add rcx, 1
    cmp rcx, rsi
    jb Lavg_next
    cvtsi2sd xmm1, rsi          // the count as a fraction
    divsd xmm0, xmm1
    ret
```
:::

## Step 4: a square root, by getting closer

How do you find the square root of 2? Guess. If your guess is too large, then 2 divided by the guess is too small, and the truth lies between them. So take the middle of the two, and do it again:

```text
guess 3        2 / 3 = 0.667       middle 1.8333
guess 1.8333   2 / 1.8333 = 1.091  middle 1.4621
guess 1.4621   ...                 middle 1.4150
                                   middle 1.4142137
                                   middle 1.4142135623731
```

The number of right digits doubles with each round. Isaac Newton described the general idea, and it is still used.

```asm
// d0 = n, 0 or more. Result in d0: its square root, by guessing better and better.
function square_root
    fcmp d0, #0.0
    b.eq Lroot_done             // the root of 0 is 0, and we can't divide by it
    fmov d1, #1.0
    fadd d1, d0, d1             // the first guess is n + 1: too large, never too small
    fmov d3, #0.5
Lroot_next:
    fdiv d2, d0, d1
    fadd d2, d2, d1
    fmul d2, d2, d3             // better = (guess + n / guess) / 2
    fcmp d2, d1
    b.pl Lroot_found            // not smaller than the last one: as good as it gets
    fmov d1, d2
    b Lroot_next
Lroot_found:
    fmov d0, d1
Lroot_done:
    ret
```

From a guess that is too large, the guesses only go down. When the next one isn't smaller any more, the 16 digits are used up, and we are done. That is a better end than "do it 20 times", which would waste time on some numbers and be too few for others.

(There is an instruction for it, `fsqrt d0, d0`, or `sqrtsd` on x86-64. Use that in real programs.)

:::details The same for x86-64
```asm
// xmm0 = n, 0 or more. Result in xmm0: its square root, by guessing better and better.
function square_root
    xorpd xmm1, xmm1
    ucomisd xmm0, xmm1
    je Lroot_done               // the root of 0 is 0, and we can't divide by it
    movsd xmm1, [rip + one]
    addsd xmm1, xmm0            // the first guess is n + 1: too large, never too small
Lroot_next:
    movapd xmm2, xmm0
    divsd xmm2, xmm1
    addsd xmm2, xmm1
    mulsd xmm2, [rip + half]    // better = (guess + n / guess) / 2
    ucomisd xmm1, xmm2
    jbe Lroot_found             // not smaller than the last one: as good as it gets
    movapd xmm1, xmm2
    jmp Lroot_next
Lroot_found:
    movapd xmm0, xmm1
Lroot_done:
    ret
```
:::

## Step 5: comparing, and NaN

`fcmp` sets the same flags as `cmp`, but the conditions to use are different ones, because of a special value: **NaN**, "not a number". You get it from 0 divided by 0, for example. NaN is not smaller than anything, not larger, and not equal to anything, not even to itself.

| Jump if the first is... | ARM64 after `fcmp` | x86-64 after `ucomisd` |
|---|---|---|
| less | `b.mi` | turn the two around and use `ja` |
| less or equal | `b.ls` | turn them around and use `jae` |
| greater | `b.gt` | `ja` |
| greater or equal | `b.ge` | `jae` |

These never jump when one of the numbers is NaN. In `square_root`, that matters the other way round: `b.pl` is the opposite of `b.mi`, so it **does** leave the loop when a NaN turns up. Otherwise the function would run forever for an input of NaN.

On x86-64, watch out for `je`: after `ucomisd` it **does** jump when one of the numbers is NaN, so a real test for "equal" also needs `jp`, which jumps for NaN.

There are also values for infinity. A division by 0 doesn't end the program, as it does for whole numbers on x86-64. It gives infinity.

## Step 6: the picture

Take a point (x, y). Start with a = 0 and b = 0, and repeat this:

```text
new a = a * a - b * b + x
new b = 2 * a * b + y
```

For some points, a and b stay small forever. For others they grow and grow. Once a × a + b × b is more than 4, there is no way back. The Mandelbrot set is all the points that never escape. The function counts the steps, up to a limit:

```asm
// d0 = x, d1 = y, w0 = most steps. Result in w0: steps until the point escapes.
function mandel_steps
    fmov d2, xzr                // a = 0
    fmov d3, xzr                // b = 0
    fmov d7, #4.0
    mov w1, #0                  // steps so far
Lmandel_next:
    cmp w1, w0
    b.hs Lmandel_done
    fmul d4, d2, d2             // a * a
    fmul d5, d3, d3             // b * b
    fadd d6, d4, d5
    fcmp d6, d7
    b.gt Lmandel_done           // more than 2 away from the middle: it escaped
    fmul d3, d3, d2
    fadd d3, d3, d3
    fadd d3, d3, d1             // b = 2 * a * b + y
    fsub d2, d4, d5
    fadd d2, d2, d0             // a = a * a - b * b + x
    add w1, w1, #1
    b Lmandel_next
Lmandel_done:
    mov w0, w1
    ret
```

The `new b` needs the old `a`, so `b` is worked out first. The squares are kept in `d4` and `d5`, because they are needed twice.

:::details The same for x86-64
```asm
// xmm0 = x, xmm1 = y, edi = most steps. Result in eax: steps until the point escapes.
function mandel_steps
    xorpd xmm2, xmm2            // a = 0
    xorpd xmm3, xmm3            // b = 0
    movsd xmm7, [rip + four]
    xor eax, eax                // steps so far
Lmandel_next:
    cmp eax, edi
    jae Lmandel_done
    movapd xmm4, xmm2
    mulsd xmm4, xmm2            // a * a
    movapd xmm5, xmm3
    mulsd xmm5, xmm3            // b * b
    movapd xmm6, xmm4
    addsd xmm6, xmm5
    ucomisd xmm6, xmm7
    ja Lmandel_done             // more than 2 away from the middle: it escaped
    mulsd xmm3, xmm2
    addsd xmm3, xmm3
    addsd xmm3, xmm1            // b = 2 * a * b + y
    movapd xmm2, xmm4
    subsd xmm2, xmm5
    addsd xmm2, xmm0            // a = a * a - b * b + x
    add eax, 1
    jmp Lmandel_next
Lmandel_done:
    ret
```
:::

The C part calls this for 64 × 21 points, and picks a character by the number of steps. The middle is solid, and the edge has detail at every size: zoom in on it and new shapes keep coming.

## Practice

**1.** Write `circle_area(r)`: 3.141592653589793 × r × r.

:::solution
```asm
function circle_area
    fmul d0, d0, d0
    address x0, pi
    ldr d1, [x0]
    fmul d0, d0, d1
    ret

constants
    .p2align 3
pi:
    .double 3.141592653589793
```

On x86-64: `mulsd xmm0, xmm0`, then `mulsd xmm0, [rip + pi]`.
:::

**2.** A function takes `(int count, double price)` on ARM64. Which registers hold the two?

:::answer
`w0` and `d0`. Whole numbers and fractions are counted separately, so both start at 0. On x86-64 it is `edi` and `xmm0`.
:::

**3.** You add 0.1 ten times and compare the sum with 1.0. Are they equal?

:::answer
No. The sum is 0.9999999999999999, because each addition rounds a little. A loop that waits for exactly 1.0 would never end. Count the rounds in a whole number instead, and work the fraction out from that.
:::

## Project solution

> [!PROJECT]
> Write `to_celsius`, `average`, `square_root` and `mandel_steps`, so that `make test` passes. The tests accept answers that are right to about 15 digits.

:::solution mandel.arm64.S
```asm
// mandel.arm64.S - numbers with a fraction
#include "asm.h"

// d0 = degrees Fahrenheit. Result in d0: degrees Celsius.
function to_celsius
    address x0, thirty_two
    ldp d1, d2, [x0]            // d1 = 32, d2 = 1.8
    fsub d0, d0, d1
    fdiv d0, d0, d2
    ret

// x0 = address of 64-bit fractions, x1 = how many (at least 1). Result in d0.
function average
    fmov d0, xzr                // the sum: 0
    mov x2, #0                  // index
Lavg_next:
    ldr d1, [x0, x2, lsl #3]    // 8 bytes each
    fadd d0, d0, d1
    add x2, x2, #1
    cmp x2, x1
    b.lo Lavg_next
    ucvtf d1, x1                // the count as a fraction
    fdiv d0, d0, d1
    ret

// d0 = n, 0 or more. Result in d0: its square root, by guessing better and better.
function square_root
    fcmp d0, #0.0
    b.eq Lroot_done             // the root of 0 is 0, and we can't divide by it
    fmov d1, #1.0
    fadd d1, d0, d1             // the first guess is n + 1: too large, never too small
    fmov d3, #0.5
Lroot_next:
    fdiv d2, d0, d1
    fadd d2, d2, d1
    fmul d2, d2, d3             // better = (guess + n / guess) / 2
    fcmp d2, d1
    b.pl Lroot_found            // not smaller than the last one: as good as it gets
    fmov d1, d2
    b Lroot_next
Lroot_found:
    fmov d0, d1
Lroot_done:
    ret

// d0 = x, d1 = y, w0 = most steps. Result in w0: steps until the point escapes.
function mandel_steps
    fmov d2, xzr                // a = 0
    fmov d3, xzr                // b = 0
    fmov d7, #4.0
    mov w1, #0                  // steps so far
Lmandel_next:
    cmp w1, w0
    b.hs Lmandel_done
    fmul d4, d2, d2             // a * a
    fmul d5, d3, d3             // b * b
    fadd d6, d4, d5
    fcmp d6, d7
    b.gt Lmandel_done           // more than 2 away from the middle: it escaped
    fmul d3, d3, d2
    fadd d3, d3, d3
    fadd d3, d3, d1             // b = 2 * a * b + y
    fsub d2, d4, d5
    fadd d2, d2, d0             // a = a * a - b * b + x
    add w1, w1, #1
    b Lmandel_next
Lmandel_done:
    mov w0, w1
    ret

constants
    .p2align 3
thirty_two:
    .double 32.0, 1.8
```
:::

:::solution mandel.x86.S
```asm
// mandel.x86.S - numbers with a fraction
#include "asm.h"

// xmm0 = degrees Fahrenheit. Result in xmm0: degrees Celsius.
function to_celsius
    subsd xmm0, [rip + thirty_two]
    divsd xmm0, [rip + one_point_eight]
    ret

// rdi = address of 64-bit fractions, rsi = how many (at least 1). Result in xmm0.
function average
    xorpd xmm0, xmm0            // the sum: 0
    xor ecx, ecx                // index
Lavg_next:
    addsd xmm0, [rdi + rcx*8]   // 8 bytes each
    add rcx, 1
    cmp rcx, rsi
    jb Lavg_next
    cvtsi2sd xmm1, rsi          // the count as a fraction
    divsd xmm0, xmm1
    ret

// xmm0 = n, 0 or more. Result in xmm0: its square root, by guessing better and better.
function square_root
    xorpd xmm1, xmm1
    ucomisd xmm0, xmm1
    je Lroot_done               // the root of 0 is 0, and we can't divide by it
    movsd xmm1, [rip + one]
    addsd xmm1, xmm0            // the first guess is n + 1: too large, never too small
Lroot_next:
    movapd xmm2, xmm0
    divsd xmm2, xmm1
    addsd xmm2, xmm1
    mulsd xmm2, [rip + half]    // better = (guess + n / guess) / 2
    ucomisd xmm1, xmm2
    jbe Lroot_found             // not smaller than the last one: as good as it gets
    movapd xmm1, xmm2
    jmp Lroot_next
Lroot_found:
    movapd xmm0, xmm1
Lroot_done:
    ret

// xmm0 = x, xmm1 = y, edi = most steps. Result in eax: steps until the point escapes.
function mandel_steps
    xorpd xmm2, xmm2            // a = 0
    xorpd xmm3, xmm3            // b = 0
    movsd xmm7, [rip + four]
    xor eax, eax                // steps so far
Lmandel_next:
    cmp eax, edi
    jae Lmandel_done
    movapd xmm4, xmm2
    mulsd xmm4, xmm2            // a * a
    movapd xmm5, xmm3
    mulsd xmm5, xmm3            // b * b
    movapd xmm6, xmm4
    addsd xmm6, xmm5
    ucomisd xmm6, xmm7
    ja Lmandel_done             // more than 2 away from the middle: it escaped
    mulsd xmm3, xmm2
    addsd xmm3, xmm3
    addsd xmm3, xmm1            // b = 2 * a * b + y
    movapd xmm2, xmm4
    subsd xmm2, xmm5
    addsd xmm2, xmm0            // a = a * a - b * b + x
    add eax, 1
    jmp Lmandel_next
Lmandel_done:
    ret

constants
    .p2align 3
thirty_two:
    .double 32.0
one_point_eight:
    .double 1.8
one:
    .double 1.0
half:
    .double 0.5
four:
    .double 4.0
```
:::

:::details The files around it: mandel.h, main.c, Makefile
`mandel.h`:

```c
// mandel.h - the functions written in assembly, described for C
#include <stddef.h>

double to_celsius(double fahrenheit);
double average(const double *numbers, size_t count);    // count is at least 1
double square_root(double n);                           // n is 0 or more
int mandel_steps(double x, double y, int most);
```

`main.c`:

```c
// main.c - tries the assembly functions, or draws the Mandelbrot set
#include <stdio.h>
#include <string.h>
#include "mandel.h"

static int failed;

// Fractions are rarely exact, so "right" means very close.
static void close_to(const char *what, double got, double want) {
    double off = got > want ? got - want : want - got;
    double size = want < 0 ? -want : want;
    if (!(off <= 1e-15 * (size + 1e-300) * 2)) {
        printf("FAIL %s: got %.17g, want %.17g\n", what, got, want);
        failed = 1;
    }
}

static int run_tests(void) {
    close_to("to_celsius(212)", to_celsius(212), 100);
    close_to("to_celsius(-40)", to_celsius(-40), -40);
    const double n[] = {1.5, 2.5, -1.0, 5.0};
    close_to("average", average(n, 4), 2);
    close_to("average of one", average(n, 1), 1.5);
    close_to("square_root(2)", square_root(2), 1.4142135623730951);
    close_to("square_root(0.25)", square_root(0.25), 0.5);
    close_to("square_root(1e200)", square_root(1e200), 1e100);
    if (square_root(0) != 0) { puts("FAIL square_root(0)"); failed = 1; }
    if (mandel_steps(0, 0, 50) != 50) { puts("FAIL the middle never escapes"); failed = 1; }
    if (mandel_steps(2, 2, 50) != 1) { puts("FAIL 2, 2 escapes at once"); failed = 1; }
    if (mandel_steps(-0.75, 0.3, 50) != 11) {
        printf("FAIL a point near the edge: got %d, want 11\n", mandel_steps(-0.75, 0.3, 50));
        failed = 1;
    }
    if (!failed) puts("all tests passed");
    return failed;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "test") == 0) return run_tests();
    const char shades[] = " .:-=+*%@#";
    for (int row = -10; row <= 10; row++) {
        for (int column = 0; column < 64; column++) {
            int steps = mandel_steps(-2.1 + column * 0.045, row * 0.11, 90);
            putchar(shades[steps / 10]);
        }
        putchar('\n');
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

all: mandel

mandel: main.c mandel.$(CPU).S mandel.h asm.h
	$(CC) $(CFLAGS) main.c mandel.$(CPU).S -o $@

test: mandel
	$(RUN) ./mandel test

clean:
	rm -f mandel
```
:::

> [!CHALLENGE]
> Take four numbers from the command line, for the left edge, the top, the width and the most steps, and zoom in on the edge near -0.75, 0.1. Then change `mandel_steps` to `fmadd`, which multiplies and adds in one instruction, and see whether the picture changes. (`fmadd` rounds once instead of twice, so single points on the edge may.)

## Quick reference

| Need | ARM64 | x86-64 |
|---|---|---|
| Load, store 64 bits | `ldr d0, [x0]` / `str` | `movsd xmm0, [rdi]` / `movsd [rdi], xmm0` |
| Copy | `fmov d1, d0` | `movapd xmm1, xmm0` |
| Zero | `fmov d0, xzr` | `xorpd xmm0, xmm0` |
| Calculate | `fadd` `fsub` `fmul` `fdiv` `fsqrt` | `addsd` `subsd` `mulsd` `divsd` `sqrtsd` |
| Compare | `fcmp d0, d1` | `ucomisd xmm0, xmm1` |
| Whole number to fraction | `scvtf d0, x0` (`ucvtf` unsigned) | `cvtsi2sd xmm0, rdi` |
| Fraction to whole number | `fcvtzs x0, d0` | `cvttsd2si rax, xmm0` |
| Survive a call | the lower halves of `v8` to `v15` | none of them |

## Self-check

**Q1.** Why is 0.1 + 0.2 not exactly 0.3?

:::answer
None of the three can be written exactly with powers of 2, so each is stored as the nearest number that fits. The two small errors add up to a result that is one step away from the nearest number to 0.3.
:::

**Q2.** `d3` holds NaN. What does `fcmp d3, d3` followed by `b.eq` do?

:::answer
It doesn't jump. NaN isn't equal to anything, itself included. That is also the usual test for it: a number that isn't equal to itself is NaN.
:::

**Q3.** What is the difference between `fmov d0, x0` and `scvtf d0, x0`?

:::answer
`fmov` copies the 64 bits as they are, which gives a completely different number. `scvtf` converts the value, so 5 becomes 5.0.
:::
