---
title: "AS2: numbers, answers by looping"
group: "Part 1: The machine"
summary: Compare, jump and loop. Write clamp, the greatest common divisor, the Collatz steps and a prime test, and learn the difference between signed and unsigned.
---
## What you'll build

`numbers` answers three questions about whole numbers:

```text
$ ./numbers gcd 1071 462
21
$ ./numbers steps 27
111
$ ./numbers prime 97
yes
$ ./numbers prime 91
no
```

The largest number that divides both 1071 and 462 is 21. Starting from 27, the Collatz game needs 111 steps to reach 1. And 91 looks prime, but it is 7 × 13.

## What you'll learn

- How the processor compares two numbers
- Jumping, and jumping only if something is true
- The shape of a loop
- Signed and unsigned numbers, and why the instruction must match
- Choosing between two values without a jump

## Step 1: compare, then decide

There is no "if" in assembly. There are two smaller things. First, `cmp` compares two numbers and stores what it found in four single bits called the **flags**. Then a **conditional branch** looks at the flags, and jumps to a label or doesn't:

```asm
    cmp w0, #10             // compare w0 with 10
    b.eq is_ten             // equal: go on at is_ten
    // not equal: go on here
```

"Branch" is the processor's word for a jump. `b` without a condition always jumps.

Behind the scenes `cmp` subtracts and throws the result away. Only the flags stay: was it zero, was it negative, did it need a borrow, did it overflow.

## Step 2: signed or unsigned

A register holds 32 or 64 bits and doesn't know what they mean. The bits `11111111 11111111 11111111 11111111` are 4,294,967,295 if you read them as **unsigned**. Read as **signed**, they are -1. Numbers below zero are stored by wrapping: one less than 0 is all ones. (This is called two's complement.)

Adding and subtracting work the same for both. Comparing doesn't, so there are two sets of conditions, and you pick:

| Jump if the first is... | ARM64 unsigned | ARM64 signed | x86-64 unsigned | x86-64 signed |
|---|---|---|---|---|
| equal, not equal | `b.eq` `b.ne` | the same | `je` `jne` | the same |
| less | `b.lo` | `b.lt` | `jb` | `jl` |
| less or equal | `b.ls` | `b.le` | `jbe` | `jle` |
| greater | `b.hi` | `b.gt` | `ja` | `jg` |
| greater or equal | `b.hs` | `b.ge` | `jae` | `jge` |

Lower, higher, below and above are the unsigned words. Less and greater are the signed ones.

> [!PITFALL]
> Checking a size with a signed condition is a famous security hole. "Is the length less than 100?" is true for -1. Then the length is used as unsigned, and it means 4 billion. Sizes and addresses are always unsigned.

## Step 3: choose without jumping

`clamp` keeps a number between two limits. `csel` ("conditional select") picks one of two registers, depending on the flags:

```asm
// w0 = value, w1 = low, w2 = high (signed). Result in w0.
function clamp
    cmp w0, w1
    csel w0, w1, w0, lt     // if value < low, take low
    cmp w0, w2
    csel w0, w2, w0, gt     // if value > high, take high
    ret
```

`csel w0, w1, w0, lt` reads as: `w0` becomes `w1` if the comparison said "less than", and `w0` otherwise. The numbers here can be below zero, so the conditions are the signed ones.

:::details The same for x86-64
`cmovl` copies only if the flags say "less":

```asm
// edi = value, esi = low, edx = high (signed). Result in eax.
function clamp
    mov eax, edi
    cmp eax, esi
    cmovl eax, esi          // if value < low, take low
    cmp eax, edx
    cmovg eax, edx          // if value > high, take high
    ret
```
:::

> [!NOTE]
> Why have this, when a branch would do? A modern processor works on many instructions at once, and guesses which way a branch will go. A wrong guess throws work away. `csel` needs no guess, so it is a good fit for a choice that is hard to predict.

## Step 4: a loop

A loop is a jump backwards. Euclid's way to find the greatest common divisor is over 2000 years old. In words:

```text
while b is not 0:
    replace a and b by b and the remainder of a / b
the answer is a
```

And in assembly:

```asm
// x0 = a, x1 = b. Result in x0: the largest number that divides both.
function gcd
Lgcd_next:
    cbz x1, Lgcd_done       // b is 0: a is the answer
    udiv x2, x0, x1
    msub x2, x2, x1, x0     // x2 = a % b
    mov x0, x1              // a = b
    mov x1, x2              // b = the remainder
    b Lgcd_next
Lgcd_done:
    ret
```

Most loops have this shape: a label at the top, a test that leaves, the work, and a jump back up. `cbz` ("compare and branch if zero") is a `cmp` with 0 and a `b.eq` in one.

Follow it with 48 and 36: the remainder is 12, so the pair becomes 36 and 12. The remainder is now 0, so the pair becomes 12 and 0. Done: 12.

:::details The same for x86-64
`test rsi, rsi` sets the flags as if you had compared `rsi` with 0:

```asm
// rdi = a, rsi = b. Result in rax: the largest number that divides both.
function gcd
    mov rax, rdi
Lgcd_next:
    test rsi, rsi
    jz Lgcd_done            // b is 0: a is the answer
    xor edx, edx
    div rsi                 // rdx = a % b
    mov rax, rsi            // a = b
    mov rsi, rdx            // b = the remainder
    jmp Lgcd_next
Lgcd_done:
    ret
```
:::

> [!TIP]
> The labels inside a function start with a capital `L` here, as in `Lgcd_next`. On macOS that keeps them out of the program's list of names, so a debugger doesn't take them for functions. On Linux only names that start with `.L` are left out, so there you will see them.

## Step 5: a decision in a loop

The Collatz game: if the number is even, halve it. If it is odd, multiply by 3 and add 1. Count the steps until you reach 1. Nobody has proved that you always get there, but no exception is known.

```asm
// x0 = n, at least 1. Result in w0: how many steps until n is 1.
function collatz_steps
    mov w1, #0              // steps so far
Lcollatz_next:
    cmp x0, #1
    b.ls Lcollatz_done      // n <= 1: finished
    add w1, w1, #1
    tbz x0, #0, Lcollatz_even   // the last bit is 0: n is even
    add x0, x0, x0, lsl #1  // odd: n = n + 2n
    add x0, x0, #1          //        + 1
    b Lcollatz_next
Lcollatz_even:
    lsr x0, x0, #1          // even: n = n / 2
    b Lcollatz_next
Lcollatz_done:
    mov w0, w1
    ret
```

Two tricks are worth knowing:

- An even number has 0 as its last bit. `tbz x0, #0, somewhere` ("test bit and branch if zero") looks at just that bit.
- `add x0, x0, x0, lsl #1` adds a shifted copy. Shifting left by 1 doubles, so this is `x0 + 2 × x0`: three times the number, without a multiplication.

`lsr` moves all bits to the right, which halves an unsigned number.

:::details The same for x86-64
`lea` was made to work out addresses, but it is popular for small sums. This one does 3n + 1 in one go:

```asm
// rdi = n, at least 1. Result in eax: how many steps until n is 1.
function collatz_steps
    xor eax, eax            // steps so far
Lcollatz_next:
    cmp rdi, 1
    jbe Lcollatz_done       // n <= 1: finished
    add eax, 1
    test rdi, 1
    jz Lcollatz_even        // the last bit is 0: n is even
    lea rdi, [rdi + rdi*2 + 1]  // odd: n = 3n + 1
    jmp Lcollatz_next
Lcollatz_even:
    shr rdi, 1              // even: n = n / 2
    jmp Lcollatz_next
Lcollatz_done:
    ret
```
:::

## Step 6: stop early

A number is prime if nothing from 2 upwards divides it. You only have to try up to its square root: if 91 had a divisor larger than that, the other half of the pair would be smaller, and you'd have found it already.

```asm
// w0 = n. Result in w0: 1 for a prime number, 0 for any other.
function is_prime
    cmp w0, #2
    b.lo Lprime_no          // 0 and 1 are not prime
    mov w1, #2              // the first divisor to try
Lprime_next:
    umull x2, w1, w1        // x2 = divisor * divisor, in 64 bits
    cmp x2, w0, uxtw
    b.hi Lprime_yes         // past the square root: nothing divides n
    udiv w3, w0, w1
    msub w3, w3, w1, w0     // w3 = n % divisor
    cbz w3, Lprime_no       // no remainder: not prime
    add w1, w1, #1
    b Lprime_next
Lprime_yes:
    mov w0, #1
    ret
Lprime_no:
    mov w0, #0
    ret
```

There is a trap in "divisor × divisor". For the largest 32-bit numbers, the divisor reaches 65,536, and 65,536 squared is one more than 32 bits can hold. It would wrap to 0, the loop would never see that it had gone too far, and `is_prime(4294967291)` would try four billion divisors, reach the number itself, and answer no. `umull` multiplies two 32-bit numbers into a 64-bit result, so nothing wraps. `cmp x2, w0, uxtw` compares it with `w0` widened to 64 bits.

:::details The same for x86-64
```asm
// edi = n. Result in eax: 1 for a prime number, 0 for any other.
function is_prime
    cmp edi, 2
    jb Lprime_no            // 0 and 1 are not prime
    mov ecx, 2              // the first divisor to try
    mov edi, edi            // clears the upper half of rdi
Lprime_next:
    mov rax, rcx
    imul rax, rax           // rax = divisor * divisor, in 64 bits
    cmp rax, rdi
    ja Lprime_yes           // past the square root: nothing divides n
    mov eax, edi
    xor edx, edx
    div ecx                 // edx = n % divisor
    test edx, edx
    jz Lprime_no            // no remainder: not prime
    add ecx, 1
    jmp Lprime_next
Lprime_yes:
    mov eax, 1
    ret
Lprime_no:
    xor eax, eax
    ret
```
:::

> [!PITFALL]
> An infinite loop looks like a program that hangs. Press Ctrl+C to stop it. In the debugger, press Ctrl+C there: it stops where the program is, and `register read` shows which value never changes.

## Practice

**1.** Write `sum_to(n)`: 1 + 2 + ... + n, for a 32-bit n and a 64-bit result, with a loop.

:::solution
```asm
function sum_to
    mov w1, w0              // counts down; also clears the upper half
    mov x0, #0
Lsumto_next:
    cbz x1, Lsumto_done
    add x0, x0, x1
    sub x1, x1, #1
    b Lsumto_next
Lsumto_done:
    ret
```

Counting down to 0 is handy, because `cbz` needs no separate comparison. On x86-64: `mov ecx, edi`, `xor eax, eax`, then a loop with `test rcx, rcx`, `jz`, `add rax, rcx`, `sub rcx, 1`, `jmp`.
:::

**2.** `w0` holds -5 and `w1` holds 3. After `cmp w0, w1`, does `b.lo` jump? Does `b.lt`?

:::answer
`b.lt` jumps: -5 is less than 3 when read as signed. `b.lo` doesn't: read as unsigned, -5 is 4,294,967,291, which is much larger than 3.
:::

**3.** What is wrong with this loop, which should run 10 times?

```asm
    mov w1, #10
Lagain:
    sub w1, w1, #1
    b.ne Lagain
```

:::answer
`sub` doesn't set the flags on ARM64, so `b.ne` looks at whatever an older comparison left behind. Use `subs` (with an s for "set flags"), or `cbnz w1, Lagain`. On x86-64 `sub` always sets them.
:::

## Project solution

> [!PROJECT]
> Write `clamp`, `gcd`, `collatz_steps` and `is_prime`, so that `make test` passes. The tests count the primes below 1000 (there are 168) and try the largest prime that fits in 32 bits.

:::solution numbers.arm64.S
```asm
// numbers.arm64.S - decisions and loops
#include "asm.h"

// w0 = value, w1 = low, w2 = high (signed). Result in w0.
function clamp
    cmp w0, w1
    csel w0, w1, w0, lt     // if value < low, take low
    cmp w0, w2
    csel w0, w2, w0, gt     // if value > high, take high
    ret

// x0 = a, x1 = b. Result in x0: the largest number that divides both.
function gcd
Lgcd_next:
    cbz x1, Lgcd_done       // b is 0: a is the answer
    udiv x2, x0, x1
    msub x2, x2, x1, x0     // x2 = a % b
    mov x0, x1              // a = b
    mov x1, x2              // b = the remainder
    b Lgcd_next
Lgcd_done:
    ret

// x0 = n, at least 1. Result in w0: how many steps until n is 1.
function collatz_steps
    mov w1, #0              // steps so far
Lcollatz_next:
    cmp x0, #1
    b.ls Lcollatz_done      // n <= 1: finished
    add w1, w1, #1
    tbz x0, #0, Lcollatz_even   // the last bit is 0: n is even
    add x0, x0, x0, lsl #1  // odd: n = n + 2n
    add x0, x0, #1          //        + 1
    b Lcollatz_next
Lcollatz_even:
    lsr x0, x0, #1          // even: n = n / 2
    b Lcollatz_next
Lcollatz_done:
    mov w0, w1
    ret

// w0 = n. Result in w0: 1 for a prime number, 0 for any other.
function is_prime
    cmp w0, #2
    b.lo Lprime_no          // 0 and 1 are not prime
    mov w1, #2              // the first divisor to try
Lprime_next:
    umull x2, w1, w1        // x2 = divisor * divisor, in 64 bits
    cmp x2, w0, uxtw
    b.hi Lprime_yes         // past the square root: nothing divides n
    udiv w3, w0, w1
    msub w3, w3, w1, w0     // w3 = n % divisor
    cbz w3, Lprime_no       // no remainder: not prime
    add w1, w1, #1
    b Lprime_next
Lprime_yes:
    mov w0, #1
    ret
Lprime_no:
    mov w0, #0
    ret
```
:::

:::solution numbers.x86.S
```asm
// numbers.x86.S - decisions and loops
#include "asm.h"

// edi = value, esi = low, edx = high (signed). Result in eax.
function clamp
    mov eax, edi
    cmp eax, esi
    cmovl eax, esi          // if value < low, take low
    cmp eax, edx
    cmovg eax, edx          // if value > high, take high
    ret

// rdi = a, rsi = b. Result in rax: the largest number that divides both.
function gcd
    mov rax, rdi
Lgcd_next:
    test rsi, rsi
    jz Lgcd_done            // b is 0: a is the answer
    xor edx, edx
    div rsi                 // rdx = a % b
    mov rax, rsi            // a = b
    mov rsi, rdx            // b = the remainder
    jmp Lgcd_next
Lgcd_done:
    ret

// rdi = n, at least 1. Result in eax: how many steps until n is 1.
function collatz_steps
    xor eax, eax            // steps so far
Lcollatz_next:
    cmp rdi, 1
    jbe Lcollatz_done       // n <= 1: finished
    add eax, 1
    test rdi, 1
    jz Lcollatz_even        // the last bit is 0: n is even
    lea rdi, [rdi + rdi*2 + 1]  // odd: n = 3n + 1
    jmp Lcollatz_next
Lcollatz_even:
    shr rdi, 1              // even: n = n / 2
    jmp Lcollatz_next
Lcollatz_done:
    ret

// edi = n. Result in eax: 1 for a prime number, 0 for any other.
function is_prime
    cmp edi, 2
    jb Lprime_no            // 0 and 1 are not prime
    mov ecx, 2              // the first divisor to try
    mov edi, edi            // clears the upper half of rdi
Lprime_next:
    mov rax, rcx
    imul rax, rax           // rax = divisor * divisor, in 64 bits
    cmp rax, rdi
    ja Lprime_yes           // past the square root: nothing divides n
    mov eax, edi
    xor edx, edx
    div ecx                 // edx = n % divisor
    test edx, edx
    jz Lprime_no            // no remainder: not prime
    add ecx, 1
    jmp Lprime_next
Lprime_yes:
    mov eax, 1
    ret
Lprime_no:
    xor eax, eax
    ret
```
:::

:::details The files around it: numbers.h, main.c, Makefile
`numbers.h`:

```c
// numbers.h - the functions written in assembly, described for C
#include <stdint.h>

int32_t clamp(int32_t value, int32_t low, int32_t high);
uint64_t gcd(uint64_t a, uint64_t b);
uint32_t collatz_steps(uint64_t n);
int is_prime(uint32_t n);
```

`main.c`:

```c
// main.c - tries the assembly functions, or answers one question
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "numbers.h"

static int failed;

static void check(const char *what, long long got, long long want) {
    if (got != want) {
        printf("FAIL %s: got %lld, want %lld\n", what, got, want);
        failed = 1;
    }
}

static int run_tests(void) {
    check("clamp(5, 0, 10)", clamp(5, 0, 10), 5);
    check("clamp(-3, 0, 10)", clamp(-3, 0, 10), 0);
    check("clamp(99, 0, 10)", clamp(99, 0, 10), 10);
    check("clamp(-50, -20, -10)", clamp(-50, -20, -10), -20);

    check("gcd(48, 36)", (long long)gcd(48, 36), 12);
    check("gcd(17, 5)", (long long)gcd(17, 5), 1);
    check("gcd(0, 9)", (long long)gcd(0, 9), 9);
    check("gcd(9, 0)", (long long)gcd(9, 0), 9);
    check("gcd(6000000000, 4000000000)", (long long)gcd(6000000000, 4000000000), 2000000000);

    check("collatz_steps(1)", collatz_steps(1), 0);
    check("collatz_steps(6)", collatz_steps(6), 8);
    check("collatz_steps(27)", collatz_steps(27), 111);

    int primes = 0;
    for (uint32_t n = 0; n < 1000; n++) primes += is_prime(n);
    check("primes below 1000", primes, 168);
    check("is_prime(4294967291)", is_prime(4294967291u), 1);
    check("is_prime(4294967295)", is_prime(4294967295u), 0);
    if (!failed) puts("all tests passed");
    return failed;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "test") == 0) return run_tests();
    if (argc == 4 && strcmp(argv[1], "gcd") == 0) {
        printf("%llu\n", (unsigned long long)gcd(strtoull(argv[2], NULL, 10), strtoull(argv[3], NULL, 10)));
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "steps") == 0) {
        printf("%u\n", collatz_steps(strtoull(argv[2], NULL, 10)));
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "prime") == 0) {
        puts(is_prime((uint32_t)strtoul(argv[2], NULL, 10)) ? "yes" : "no");
        return 0;
    }
    fprintf(stderr, "usage: numbers test | gcd A B | steps N | prime N\n");
    return 2;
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

all: numbers

numbers: main.c numbers.$(CPU).S numbers.h asm.h
	$(CC) $(CFLAGS) main.c numbers.$(CPU).S -o $@

test: numbers
	$(RUN) ./numbers test

clean:
	rm -f numbers
```
:::

> [!CHALLENGE]
> `is_prime` tries every divisor. Except for 2, only odd ones can matter. Deal with 2 first, then go up in steps of 2. Measure it: `time ./numbers prime 4294967291` before and after, in a loop of a few thousand runs if it is too quick to see.

## Quick reference

| Need | ARM64 | x86-64 |
|---|---|---|
| Compare | `cmp w0, w1` | `cmp eax, ecx` |
| Always jump | `b label` | `jmp label` |
| Jump if equal, not equal | `b.eq` / `b.ne` | `je` / `jne` |
| Jump if zero, not zero | `cbz w0, label` / `cbnz` | `test eax, eax`, then `jz` / `jnz` |
| Jump if a bit is 0, 1 | `tbz x0, #0, label` / `tbnz` | `test edi, 1`, then `jz` / `jnz` |
| Pick one of two values | `csel w0, w1, w2, lt` | `cmovl eax, ecx` |
| Subtract and set the flags | `subs` | `sub` |
| Multiply 32 × 32 into 64 bits | `umull x0, w1, w2` | clear the upper halves, then `imul` with 64-bit names |

## Self-check

**Q1.** What do the flags hold, and who sets them?

:::answer
Four bits about the last comparison or flag-setting calculation: zero, negative, carry (or borrow) and overflow. `cmp` sets them, and so do instructions such as `subs`. Conditional branches and `csel` read them.
:::

**Q2.** You check that an index is below the size of a list. Signed or unsigned?

:::answer
Unsigned (`b.lo` or `b.hs`). Then one check is enough: an index of -1 is a huge number when read as unsigned, so it fails the check too.
:::

**Q3.** Where is the end of a loop in assembly?

:::answer
Nowhere special. A loop is a branch to a label further up, and the end is whichever branch leaves it. That is why clear label names matter so much.
:::
