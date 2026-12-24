---
title: "AS9: lanes, sixteen bytes at a time"
group: "Part 3: Fast and safe"
summary: Use the wide registers of your processor to count and change 16 bytes with one instruction, handle the leftovers, and measure how much faster it gets.
---
## What you'll build

Two versions of a function that counts one byte in a large block of memory, such as the line breaks in a file. A race shows the difference. This is an x86-64 cloud machine:

```text
$ ./lanes race
one by one   4400582 lines   1.37 GB/s
16 at a time 4400582 lines   9.16 GB/s
```

And a third function that changes 16 letters to capitals in one go.

## What you'll learn

- What SIMD is, and what a lane is
- Comparing without branches: masks
- Adding up all the lanes of a register
- What to do with the last few bytes
- Testing the edges of a fast function

## Step 1: one instruction, many values

The registers from AS8 are 128 bits wide. A fraction uses only a part of that. You can also see one as 16 separate bytes, next to each other, and work on all of them at once. This is called **SIMD**: single instruction, multiple data. Each of the 16 places is a **lane**.

```text
v1.16b    x   x   \n  x   x   x   x   \n  x   x   x   x   x   x   x   x
v0.16b    \n  \n  \n  \n  \n  \n  \n  \n  \n  \n  \n  \n  \n  \n  \n  \n
cmeq      0   0   FF  0   0   0   0   FF  0   0   0   0   0   0   0   0
```

On ARM64 this is called **NEON**, and the registers are `v0` to `v31`. The ending says how to divide them:

| Name | Lanes |
|---|---|
| `v0.16b` | 16 bytes |
| `v0.4s` | 4 numbers of 32 bits |
| `v0.2d` | 2 numbers of 64 bits |
| `q0` | all 128 bits, for loading and storing |

(`d0` from AS8 is the lower half of `v0`.) On x86-64 it is called **SSE**. The registers are `xmm0` to `xmm15`, and the ending of the instruction gives the size: `b` for bytes, `d` for 32 bits, `q` for 64 bits.

## Step 2: the slow version first

Always write the simple one first. It is your measure for speed, and the test for the fast one:

```asm
// x0 = address, x1 = how many bytes, w2 = the byte to count. Result in x0.
function count_slow
    and w2, w2, #255
    add x1, x0, x1              // x1 = just past the end
    mov x3, #0
Lslow_next:
    cmp x0, x1
    b.hs Lslow_done
    ldrb w4, [x0], #1
    cmp w4, w2
    cinc x3, x3, eq
    b Lslow_next
Lslow_done:
    mov x0, x3
    ret
```

## Step 3: count sixteen at a time

```asm
// The same job, 16 bytes at a time.
function count_fast
    and w2, w2, #255
    dup v0.16b, w2              // the wanted byte in all 16 lanes
    mov x3, #0
Lfast_next:
    subs x1, x1, #16
    b.lo Lfast_rest             // fewer than 16 are left
    ldr q1, [x0], #16
    cmeq v1.16b, v1.16b, v0.16b // each lane: all ones (-1) if equal, or else 0
    addv b1, v1.16b             // add up the lanes: minus the number of matches
    smov x4, v1.b[0]
    sub x3, x3, x4
    b Lfast_next
Lfast_rest:
    add x1, x1, #16             // how many are really left: 0 to 15
Lfast_one:
    cbz x1, Lfast_done
    ldrb w4, [x0], #1
    cmp w4, w2
    cinc x3, x3, eq
    sub x1, x1, #1
    b Lfast_one
Lfast_done:
    mov x0, x3
    ret
```

The new instructions, one by one:

- `dup v0.16b, w2` copies the wanted byte into all 16 lanes.
- `cmeq` compares lane by lane. There are no flags, because there would be 16 answers. Each lane becomes all ones if it was equal, and 0 if not.
- `addv b1, v1.16b` adds up all 16 lanes into one byte. All ones is -1, so the sum is minus the number of matches: from 0 down to -16.
- `smov` copies one lane to a normal register, with its sign. Subtracting a number below zero adds to the count.

:::details The same for x86-64
The wanted byte gets into all lanes in two steps. `pmovmskb` takes one bit from each lane and makes a 16-bit number, and `popcnt` counts its ones:

```asm
// The same job, 16 bytes at a time.
function count_fast
    movzx ecx, dl
    imul ecx, ecx, 0x01010101   // the wanted byte, four times
    movd xmm0, ecx
    pshufd xmm0, xmm0, 0        // and now in all 16 lanes
    xor eax, eax
Lfast_next:
    sub rsi, 16
    jb Lfast_rest               // fewer than 16 are left
    movdqu xmm1, [rdi]
    pcmpeqb xmm1, xmm0          // each lane: all ones if equal, or else 0
    pmovmskb ecx, xmm1          // one bit from each lane
    popcnt ecx, ecx             // how many of them are 1
    add rax, rcx
    add rdi, 16
    jmp Lfast_next
Lfast_rest:
    add rsi, 16                 // how many are really left: 0 to 15
Lfast_one:
    test rsi, rsi
    jz Lfast_done
    xor ecx, ecx
    cmp [rdi], dl
    sete cl
    add rax, rcx
    add rdi, 1
    sub rsi, 1
    jmp Lfast_one
Lfast_done:
    ret
```
:::

> [!NOTE]
> Every ARM64 and every x86-64 processor has these registers. `popcnt` came a little later, in 2008, so practically every PC in use has it. Wider ones, such as the 256 bits of AVX2, need a check first, because some computers don't have them.

## Step 4: the leftovers

A block of 100 bytes is 6 × 16, and 4 bytes are left. You can't just load 16 more: that would read past the end. If the block ends right before memory that isn't there, the program crashes, and only on some days.

So the loop subtracts 16 first and stops when that goes below zero. After it, `add x1, x1, #16` makes the count right again, and the slow loop does the last 0 to 15 bytes.

> [!PITFALL]
> The leftovers are where fast code goes wrong. That's why the test tries every size from 0 to 100, from 17 different starting places, and compares it with an answer from plain C. A single test with 64 bytes would never have reached that part.

## Step 5: decide without branches

To make capitals, only the small letters may change. You can't branch for one lane and not for another. Instead, work out a **mask**, and use it to choose:

```asm
// x0 = address, x1 = how many bytes. Changes a-z to A-Z in place.
function upcase_fast
    movi v0.16b, #'a'
    movi v1.16b, #26
    movi v2.16b, #32
Lup_next:
    subs x1, x1, #16
    b.lo Lup_rest
    ldr q3, [x0]
    sub v4.16b, v3.16b, v0.16b
    cmhi v4.16b, v1.16b, v4.16b // all ones where 26 is higher: a small letter
    and v4.16b, v4.16b, v2.16b  // 32 there, 0 everywhere else
    sub v3.16b, v3.16b, v4.16b
    str q3, [x0], #16
    b Lup_next
Lup_rest:
    add x1, x1, #16
Lup_one:
    cbz x1, Lup_done
    ldrb w3, [x0]
    sub w4, w3, #'a'
    cmp w4, #26
    sub w4, w3, #32
    csel w3, w4, w3, lo
    strb w3, [x0], #1
    sub x1, x1, #1
    b Lup_one
Lup_done:
    ret
```

Follow one lane with `m` (109), and another with `!` (33):

| Step | `m` | `!` |
|---|---|---|
| subtract `a` (97) | 12 | 192 (it wrapped) |
| is 26 higher? | FF | 0 |
| and with 32 | 32 | 0 |
| subtract that from the letter | 77 = `M` | 33 = `!` |

It is the range check from AS3, followed by "mask and value", which turns the subtraction into nothing where it isn't wanted.

:::details The same for x86-64
SSE has no unsigned "is higher" for bytes, but it has "the smaller of the two". If the smaller of a value and 25 is the value itself, then the value was at most 25:

```asm
// rdi = address, rsi = how many bytes. Changes a-z to A-Z in place.
function upcase_fast
    movdqa xmm0, [rip + all_a]
    movdqa xmm1, [rip + all_25]
    movdqa xmm2, [rip + all_32]
Lup_next:
    sub rsi, 16
    jb Lup_rest
    movdqu xmm3, [rdi]
    movdqa xmm4, xmm3
    psubb xmm4, xmm0            // 0 to 25 for a small letter
    movdqa xmm5, xmm4
    pminub xmm5, xmm1           // the smaller of that and 25
    pcmpeqb xmm5, xmm4          // all ones where it was at most 25
    pand xmm5, xmm2             // 32 there, 0 everywhere else
    psubb xmm3, xmm5
    movdqu [rdi], xmm3
    add rdi, 16
    jmp Lup_next
Lup_rest:
    add rsi, 16
Lup_one:
    test rsi, rsi
    jz Lup_done
    movzx eax, byte ptr [rdi]
    lea ecx, [rax - 'a']
    cmp ecx, 25
    ja Lup_skip
    sub byte ptr [rdi], 32
Lup_skip:
    add rdi, 1
    sub rsi, 1
    jmp Lup_one
Lup_done:
    ret
```
:::

## Step 6: measure, and stay honest

The race runs both over 256 MB, so that the clock has something to measure. A few rules keep a measurement honest:

- Check first that both give the **same answer**.
- Run it a few times. Other programs disturb it, and the first run is often slower.
- Say what it ran on. A number without a machine means little.
- Look at the whole program. If counting takes 2% of the time, making it 7 times as fast saves less than 2%.

> [!TIP]
> Compilers write SIMD code by themselves for simple loops, at `-O2` or `-O3`. Look with `cc -S -O3` before you write it by hand: often the work is already done.

## Practice

**1.** What does `add v0.4s, v1.4s, v2.4s` do?

:::answer
Four additions of 32-bit numbers at once, lane by lane. Nothing is carried from one lane to the next.
:::

**2.** Write the main loop of `sum_fast`, which adds up 32-bit numbers, for a count that is a multiple of 4. The sum fits in 32 bits.

:::solution
```asm
function sum_fast
    movi v0.4s, #0
Lsumf_next:
    cbz x1, Lsumf_done
    ldr q1, [x0], #16
    add v0.4s, v0.4s, v1.4s
    sub x1, x1, #4
    b Lsumf_next
Lsumf_done:
    addv s0, v0.4s              // the four sums together
    fmov w0, s0
    ret
```

On x86-64: `paddd xmm0, xmm1` in the loop. At the end, add the upper half to the lower half twice, with `pshufd` and `paddd`, and then `movd eax, xmm0`.
:::

**3.** `count_fast` adds up the lanes in every round. Couldn't it keep 16 counts in one register and add them up once, at the end?

:::answer
Nearly. A lane is one byte and can count to 255. So you may collect for up to 255 rounds, and then you have to add up and start again. Fast libraries do that, and it saves most of the `addv`s.
:::

## Project solution

> [!PROJECT]
> Write `count_slow`, `count_fast` and `upcase_fast`, so that `make test` passes, and then run `./lanes race` on your computer.

:::solution lanes.arm64.S
```asm
// lanes.arm64.S - sixteen bytes at a time
#include "asm.h"

// x0 = address, x1 = how many bytes, w2 = the byte to count. Result in x0.
function count_slow
    and w2, w2, #255
    add x1, x0, x1              // x1 = just past the end
    mov x3, #0
Lslow_next:
    cmp x0, x1
    b.hs Lslow_done
    ldrb w4, [x0], #1
    cmp w4, w2
    cinc x3, x3, eq
    b Lslow_next
Lslow_done:
    mov x0, x3
    ret

// The same job, 16 bytes at a time.
function count_fast
    and w2, w2, #255
    dup v0.16b, w2              // the wanted byte in all 16 lanes
    mov x3, #0
Lfast_next:
    subs x1, x1, #16
    b.lo Lfast_rest             // fewer than 16 are left
    ldr q1, [x0], #16
    cmeq v1.16b, v1.16b, v0.16b // each lane: all ones (-1) if equal, or else 0
    addv b1, v1.16b             // add up the lanes: minus the number of matches
    smov x4, v1.b[0]
    sub x3, x3, x4
    b Lfast_next
Lfast_rest:
    add x1, x1, #16             // how many are really left: 0 to 15
Lfast_one:
    cbz x1, Lfast_done
    ldrb w4, [x0], #1
    cmp w4, w2
    cinc x3, x3, eq
    sub x1, x1, #1
    b Lfast_one
Lfast_done:
    mov x0, x3
    ret

// x0 = address, x1 = how many bytes. Changes a-z to A-Z in place.
function upcase_fast
    movi v0.16b, #'a'
    movi v1.16b, #26
    movi v2.16b, #32
Lup_next:
    subs x1, x1, #16
    b.lo Lup_rest
    ldr q3, [x0]
    sub v4.16b, v3.16b, v0.16b
    cmhi v4.16b, v1.16b, v4.16b // all ones where 26 is higher: a small letter
    and v4.16b, v4.16b, v2.16b  // 32 there, 0 everywhere else
    sub v3.16b, v3.16b, v4.16b
    str q3, [x0], #16
    b Lup_next
Lup_rest:
    add x1, x1, #16
Lup_one:
    cbz x1, Lup_done
    ldrb w3, [x0]
    sub w4, w3, #'a'
    cmp w4, #26
    sub w4, w3, #32
    csel w3, w4, w3, lo
    strb w3, [x0], #1
    sub x1, x1, #1
    b Lup_one
Lup_done:
    ret
```
:::

:::solution lanes.x86.S
```asm
// lanes.x86.S - sixteen bytes at a time
#include "asm.h"

// rdi = address, rsi = how many bytes, dl = the byte to count. Result in rax.
function count_slow
    add rsi, rdi                // rsi = just past the end
    xor eax, eax
Lslow_next:
    cmp rdi, rsi
    jae Lslow_done
    xor ecx, ecx
    cmp [rdi], dl
    sete cl                     // 1 if equal, or else 0
    add rax, rcx
    add rdi, 1
    jmp Lslow_next
Lslow_done:
    ret

// The same job, 16 bytes at a time.
function count_fast
    movzx ecx, dl
    imul ecx, ecx, 0x01010101   // the wanted byte, four times
    movd xmm0, ecx
    pshufd xmm0, xmm0, 0        // and now in all 16 lanes
    xor eax, eax
Lfast_next:
    sub rsi, 16
    jb Lfast_rest               // fewer than 16 are left
    movdqu xmm1, [rdi]
    pcmpeqb xmm1, xmm0          // each lane: all ones if equal, or else 0
    pmovmskb ecx, xmm1          // one bit from each lane
    popcnt ecx, ecx             // how many of them are 1
    add rax, rcx
    add rdi, 16
    jmp Lfast_next
Lfast_rest:
    add rsi, 16                 // how many are really left: 0 to 15
Lfast_one:
    test rsi, rsi
    jz Lfast_done
    xor ecx, ecx
    cmp [rdi], dl
    sete cl
    add rax, rcx
    add rdi, 1
    sub rsi, 1
    jmp Lfast_one
Lfast_done:
    ret

// rdi = address, rsi = how many bytes. Changes a-z to A-Z in place.
function upcase_fast
    movdqa xmm0, [rip + all_a]
    movdqa xmm1, [rip + all_25]
    movdqa xmm2, [rip + all_32]
Lup_next:
    sub rsi, 16
    jb Lup_rest
    movdqu xmm3, [rdi]
    movdqa xmm4, xmm3
    psubb xmm4, xmm0            // 0 to 25 for a small letter
    movdqa xmm5, xmm4
    pminub xmm5, xmm1           // the smaller of that and 25
    pcmpeqb xmm5, xmm4          // all ones where it was at most 25
    pand xmm5, xmm2             // 32 there, 0 everywhere else
    psubb xmm3, xmm5
    movdqu [rdi], xmm3
    add rdi, 16
    jmp Lup_next
Lup_rest:
    add rsi, 16
Lup_one:
    test rsi, rsi
    jz Lup_done
    movzx eax, byte ptr [rdi]
    lea ecx, [rax - 'a']
    cmp ecx, 25
    ja Lup_skip
    sub byte ptr [rdi], 32
Lup_skip:
    add rdi, 1
    sub rsi, 1
    jmp Lup_one
Lup_done:
    ret

constants
    .p2align 4
all_a:
    .fill 16, 1, 'a'
all_25:
    .fill 16, 1, 25
all_32:
    .fill 16, 1, 32
```
:::

:::details The files around it: lanes.h, main.c, Makefile
`lanes.h`:

```c
// lanes.h - the functions written in assembly, described for C
#include <stddef.h>

size_t count_slow(const char *bytes, size_t size, char wanted);
size_t count_fast(const char *bytes, size_t size, char wanted);
void upcase_fast(char *bytes, size_t size);
```

`main.c`:

```c
// main.c - tests, and a race between the slow and the fast way
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "lanes.h"

static int failed;

static void check(const char *what, size_t size, size_t got, size_t want) {
    if (got != want) {
        printf("FAIL %s, size %zu: got %zu, want %zu\n", what, size, got, want);
        failed = 1;
    }
}

static int run_tests(void) {
    char data[300], up[300];
    for (int i = 0; i < 300; i++) data[i] = (char)(i * 37);
    // Every start from 0 to 16 and every size from 0 to 100, so that all edges are tried.
    for (size_t start = 0; start <= 16; start++) {
        for (size_t size = 0; size <= 100; size++) {
            size_t want = 0;
            for (size_t i = 0; i < size; i++) want += data[start + i] == data[40];
            check("count_slow", size, count_slow(data + start, size, data[40]), want);
            check("count_fast", size, count_fast(data + start, size, data[40]), want);

            memcpy(up, data, 300);
            upcase_fast(up + start, size);
            for (size_t i = 0; i < 300; i++) {
                char c = data[i];
                if (i >= start && i < start + size && c >= 'a' && c <= 'z') c = (char)(c - 32);
                check("upcase_fast", size, (unsigned char)up[i], (unsigned char)c);
            }
        }
    }
    char same[64];
    memset(same, '\n', 64);
    check("all of them", 64, count_fast(same, 64, '\n'), 64);
    memset(same, -1, 64);
    check("bytes of 255", 64, count_fast(same, 64, -1), 64);
    if (!failed) puts("all tests passed");
    return failed;
}

static double seconds(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static int race(void) {
    size_t size = 256 * 1024 * 1024;
    char *data = malloc(size);
    if (!data) return 1;
    for (size_t i = 0; i < size; i++) data[i] = i % 61 == 0 ? '\n' : 'x';
    double t0 = seconds();
    size_t a = count_slow(data, size, '\n');
    double t1 = seconds();
    size_t b = count_fast(data, size, '\n');
    double t2 = seconds();
    printf("one by one   %zu lines  %5.2f GB/s\n", a, 0.268 / (t1 - t0));
    printf("16 at a time %zu lines  %5.2f GB/s\n", b, 0.268 / (t2 - t1));
    free(data);
    return a != b;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "race") == 0) return race();
    return run_tests();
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
CFLAGS ?= -std=c17 -Wall -Wextra -g -O2

.PHONY: all test clean

all: lanes

lanes: main.c lanes.$(CPU).S lanes.h asm.h
	$(CC) $(CFLAGS) main.c lanes.$(CPU).S -o $@

test: lanes
	$(RUN) ./lanes test

clean:
	rm -f lanes
```
:::

> [!CHALLENGE]
> Do the 255 trick from practice 3, and load 64 bytes in each round. Use the race to see what each change brings, and stop when a change brings nothing.

## Quick reference

| Need | ARM64 | x86-64 |
|---|---|---|
| Load, store 16 bytes | `ldr q0, [x0]` / `str` | `movdqu xmm0, [rdi]` / `movdqu [rdi], xmm0` |
| One byte in all lanes | `dup v0.16b, w0` or `movi v0.16b, #10` | `movd` and `pshufd`, or load it |
| Equal? | `cmeq v0.16b, v1.16b, v2.16b` | `pcmpeqb xmm0, xmm1` |
| Higher, unsigned? | `cmhi v0.16b, v1.16b, v2.16b` | `pminub`, then `pcmpeqb` |
| Add, subtract lanes | `add` / `sub` with `.16b` | `paddb` / `psubb` |
| And, or, exclusive or | `and` `orr` `eor` | `pand` `por` `pxor` |
| Add up all lanes | `addv b0, v0.16b` | `psadbw`, or `pmovmskb` and `popcnt` |

## Self-check

**Q1.** Why does a comparison give all ones and not 1?

:::answer
Because it is made to be used as a mask. `and` with all ones keeps a value whole, and `and` with 0 removes it. That replaces the branch.
:::

**Q2.** Why not read 16 bytes for the last 4, and ignore the rest?

:::answer
The 12 bytes after the end may lie in memory that your program doesn't have. Reading them can crash it. Even when it doesn't, you'd have to be sure that you really ignore them.
:::

**Q3.** The fast version handles 16 bytes at once. Why isn't it 16 times as fast?

:::answer
It needs more instructions for each round, and the processor already does several simple instructions at the same time in the slow loop. For large blocks, the memory sets a limit too: it can't deliver bytes any faster.
:::
