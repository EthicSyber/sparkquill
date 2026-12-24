---
title: "AS7: crc, bits and checksums"
group: "Part 2: Working with others"
summary: Set, clear, test and extract single bits, then build the CRC-32 checksum that ZIP and PNG files use, and make it four times as fast with a table.
---
## What you'll build

`crc` works out the CRC-32 of a file, the checksum inside ZIP, gzip and PNG files:

```text
$ printf 123456789 > n.txt; ./crc n.txt
cbf43926  n.txt
```

`cbf43926` is the right answer. Every CRC-32 in the world gives this for the nine digits, so it is used as a test.

You write it twice: once bit by bit, and once with a table that does eight bits at a time.

## What you'll learn

- `and`, `or`, `exclusive or`, `not` and shifts, and what each is good for
- Masks, and picking a few bits out of a number
- What a checksum can do, and what it can't
- Trading memory for speed, and measuring the gain

## Step 1: four operations on bits

Each works on every bit by itself:

| Operation | ARM64 | x86-64 | A bit of the result is 1 if |
|---|---|---|---|
| and | `and` | `and` | both bits are 1 |
| or | `orr` | `or` | at least one is 1 |
| exclusive or | `eor` | `xor` | exactly one is 1 |
| not | `mvn` | `not` | the bit was 0 |

A second number, the **mask**, says which bits you mean. With a mask that has a 1 in the places you care about:

```text
value          1011 0110
mask           0000 1111
value and mask 0000 0110     keep only these bits
value or mask  1011 1111     set these bits
value eor mask 1011 1001     flip these bits
```

To clear bits, use `and` with the flipped mask. ARM64 has that in one instruction, `bic`.

The bits of a number are counted from the right, starting with 0. Bit 0 is worth 1, bit 1 is worth 2, bit 2 is worth 4.

## Step 2: pick out a few bits

Programs often pack several small values into one number: a color is 8 bits each of red, green and blue. To get one back, shift it down to bit 0, and mask the rest away:

```asm
// w0 = value, w1 = number of the first bit, w2 = how many bits. Result in w0.
function get_bits
    lsr w0, w0, w1              // bring the first bit down to place 0
    mov w3, #1
    lsl w3, w3, w2
    sub w3, w3, #1              // w2 ones: the mask
    and w0, w0, w3
    ret
```

A 1 shifted left by `count`, minus 1, is that many ones: 1 shifted by 4 is `10000`, and minus 1 it is `1111`.

If the places are fixed, ARM64 does it in one instruction: `ubfx w0, w0, #8, #8` takes 8 bits, starting at bit 8.

:::details The same for x86-64
A shift by a number that isn't fixed takes it from `cl`, the lowest byte of `rcx`, and from nowhere else:

```asm
// edi = value, esi = number of the first bit, edx = how many bits. Result in eax.
function get_bits
    mov eax, edi
    mov ecx, esi
    shr eax, cl                 // bring the first bit down to place 0
    mov ecx, edx
    mov edx, 1
    shl edx, cl
    sub edx, 1                  // that many ones: the mask
    and eax, edx
    ret
```
:::

## Step 3: count the ones

You could look at all 64 bits, one after another. There is a nicer way. `n - 1` turns the lowest 1 into a 0, and all the zeros below it into ones. So `n and (n - 1)` is `n` with its lowest 1 removed:

```asm
// x0 = value. Result in w0: how many of its bits are 1.
function count_ones
    mov w1, #0
Lones_next:
    cbz x0, Lones_done
    sub x2, x0, #1
    and x0, x0, x2              // clears the lowest bit that is 1
    add w1, w1, #1
    b Lones_next
Lones_done:
    mov w0, w1
    ret
```

The loop runs once for each 1, not once for each bit. It is the same trick as in `mystery3` in AS6.

## Step 4: what a CRC is

Data gets damaged: a scratch on a disk, noise on a line. A **checksum** is a small number worked out from all the data. Send it along, work it out again at the other end, and compare.

Just adding up the bytes would miss two bytes that were swapped. A **CRC** (cyclic redundancy check) is like the remainder of a long division, with `eor` in place of subtraction. It notices every single flipped bit, and nearly every other kind of damage.

For CRC-32 the recipe is:

```text
crc = all ones
for each byte of the data:
    crc = crc eor byte
    do 8 times:
        if the lowest bit of crc is 1: shift right by 1, then eor with EDB88320
        otherwise:                     shift right by 1
flip all bits of crc
```

`EDB88320` is the number that everybody agreed on for this CRC.

> [!PITFALL]
> A CRC is for accidents, not for attackers. Anyone can change a file and then add four bytes that make the CRC right again. To check that nobody changed a file on purpose, you need a cryptographic hash such as SHA-256.

## Step 5: bit by bit

```asm
// x0 = address, x1 = how many bytes. Result in w0: the CRC-32, one bit at a time.
function crc32_bits
    mov w2, #-1                 // start with all ones
    ldr w3, polynomial
    add x1, x0, x1              // x1 = just past the last byte
Lcrc_byte:
    cmp x0, x1
    b.hs Lcrc_done
    ldrb w4, [x0], #1
    eor w2, w2, w4              // mix the byte in
    mov w5, #8
Lcrc_bit:
    and w6, w2, #1              // the bit that falls off
    lsr w2, w2, #1
    neg w6, w6                  // 0 stays 0, and 1 becomes all ones
    and w6, w6, w3
    eor w2, w2, w6              // if the bit was 1, mix in the polynomial
    subs w5, w5, #1
    b.ne Lcrc_bit
    b Lcrc_byte
Lcrc_done:
    mvn w0, w2                  // flip every bit at the end
    ret
    .p2align 2
polynomial:
    .long 0xEDB88320
```

There is no branch for the "if". `neg` turns a 1 into -1, which is all ones, and leaves 0 as it is. `and` with that gives either the whole polynomial or 0, and `eor` with 0 changes nothing. The lowest bit is random, so a branch would be guessed wrong half of the time.

`EDB88320` doesn't fit in one instruction, so it is stored right after the function, and loaded from there with `ldr w3, polynomial`.

:::details The same for x86-64
```asm
// rdi = address, rsi = how many bytes. Result in eax: the CRC-32, one bit at a time.
function crc32_bits
    mov eax, -1                 // start with all ones
    add rsi, rdi                // rsi = just past the last byte
Lcrc_byte:
    cmp rdi, rsi
    jae Lcrc_done
    movzx ecx, byte ptr [rdi]
    add rdi, 1
    xor eax, ecx                // mix the byte in
    mov edx, 8
Lcrc_bit:
    mov ecx, eax
    and ecx, 1                  // the bit that falls off
    shr eax, 1
    neg ecx                     // 0 stays 0, and 1 becomes all ones
    and ecx, 0xEDB88320
    xor eax, ecx                // if the bit was 1, mix in the polynomial
    sub edx, 1
    jnz Lcrc_bit
    jmp Lcrc_byte
Lcrc_done:
    not eax                     // flip every bit at the end
    ret
```
:::

## Step 6: eight at a time

What the eight steps add depends only on the lowest 8 bits of `crc`, and there are only 256 possibilities. So work all of them out once, and keep them in a table:

```asm
// x0 = address of 256 numbers of 32 bits. Fills in what 8 steps do to each byte.
function make_table
    ldr w1, polynomial
    mov w2, #0                  // the byte
Ltable_next:
    mov w3, w2
    mov w4, #8
Ltable_bit:
    and w5, w3, #1
    lsr w3, w3, #1
    neg w5, w5
    and w5, w5, w1
    eor w3, w3, w5
    subs w4, w4, #1
    b.ne Ltable_bit
    str w3, [x0], #4
    add w2, w2, #1
    cmp w2, #256
    b.ne Ltable_next
    ret
```

It is the same inner loop, run for the numbers 0 to 255. Now a byte takes one lookup and one shift:

```asm
// x0 = address, x1 = how many bytes, x2 = the table. Result in w0: the CRC-32.
function crc32_table
    mov w3, #-1
    add x1, x0, x1
Lfast_next:
    cmp x0, x1
    b.hs Lfast_done
    ldrb w4, [x0], #1
    eor w4, w4, w3
    and w4, w4, #255            // which row of the table
    ldr w4, [x2, x4, lsl #2]
    eor w3, w4, w3, lsr #8      // eight steps at once
    b Lfast_next
Lfast_done:
    mvn w0, w3
    ret
```

:::details The same for x86-64
```asm
// rdi = address of 256 numbers of 32 bits. Fills in what 8 steps do to each byte.
function make_table
    xor esi, esi                // the byte
Ltable_next:
    mov eax, esi
    mov edx, 8
Ltable_bit:
    mov ecx, eax
    and ecx, 1
    shr eax, 1
    neg ecx
    and ecx, 0xEDB88320
    xor eax, ecx
    sub edx, 1
    jnz Ltable_bit
    mov [rdi + rsi*4], eax
    add esi, 1
    cmp esi, 256
    jne Ltable_next
    ret
```

```asm
// rdi = address, rsi = how many bytes, rdx = the table. Result in eax: the CRC-32.
function crc32_table
    mov eax, -1
    add rsi, rdi
Lfast_next:
    cmp rdi, rsi
    jae Lfast_done
    movzx ecx, byte ptr [rdi]
    add rdi, 1
    xor ecx, eax
    movzx ecx, cl               // which row of the table
    shr eax, 8
    xor eax, [rdx + rcx*4]      // eight steps at once
    jmp Lfast_next
Lfast_done:
    not eax
    ret
```
:::

## Step 7: was it worth it?

Don't guess, measure. `./crc race` runs both over 64 MB. On an x86-64 cloud machine:

```text
$ ./crc race
bit by bit  997bf638    90 MB/s
with table  997bf638   375 MB/s
```

Four times as fast, for a table of 1024 bytes. Your numbers will be different, and an M-series Mac is much quicker. First look at the left column, though: both must give the same answer. A fast wrong answer is worth nothing.

> [!NOTE]
> It can go much faster still. Good libraries use several tables at once, or an instruction made for this job. Every Apple silicon Mac has `crc32x`, which takes 8 bytes in one go. The challenge below uses it.

## Practice

**1.** `w0` holds a color as `0x00RRGGBB`. Get the red part, and then set the blue part to 0.

:::solution
```asm
    ubfx w1, w0, #16, #8        // red: 8 bits from bit 16
    bic w0, w0, #255            // clear bits 0 to 7
```

On x86-64: `mov ecx, eax`, `shr ecx, 16`, `and ecx, 255`, and then `and eax, 0xFFFFFF00`.
:::

**2.** What does `eor w0, w0, w1`, `eor w1, w0, w1`, `eor w0, w0, w1` do?

:::answer
It swaps `w0` and `w1` without a third register. It works because applying `eor` with the same number twice gives back what you had. It's a famous puzzle, but use a third register in real code: it is clearer, and not slower.
:::

**3.** Why does `make_table` get its own test with one number after the end of the table?

:::answer
To see whether it writes too far. A loop that runs once too often would overwrite whatever comes after the table, and the CRCs would still be right. The test puts a known number there, and checks that it is unchanged.
:::

## Project solution

> [!PROJECT]
> Write `count_ones`, `get_bits`, `crc32_bits`, `make_table` and `crc32_table`, so that `make test` passes. The tests compare both CRCs for every length from 0 to 256.

:::solution crc.arm64.S
```asm
// crc.arm64.S - working with single bits
#include "asm.h"

// x0 = value. Result in w0: how many of its bits are 1.
function count_ones
    mov w1, #0
Lones_next:
    cbz x0, Lones_done
    sub x2, x0, #1
    and x0, x0, x2              // clears the lowest bit that is 1
    add w1, w1, #1
    b Lones_next
Lones_done:
    mov w0, w1
    ret

// w0 = value, w1 = number of the first bit, w2 = how many bits. Result in w0.
function get_bits
    lsr w0, w0, w1              // bring the first bit down to place 0
    mov w3, #1
    lsl w3, w3, w2
    sub w3, w3, #1              // w2 ones: the mask
    and w0, w0, w3
    ret

// x0 = address, x1 = how many bytes. Result in w0: the CRC-32, one bit at a time.
function crc32_bits
    mov w2, #-1                 // start with all ones
    ldr w3, polynomial
    add x1, x0, x1              // x1 = just past the last byte
Lcrc_byte:
    cmp x0, x1
    b.hs Lcrc_done
    ldrb w4, [x0], #1
    eor w2, w2, w4              // mix the byte in
    mov w5, #8
Lcrc_bit:
    and w6, w2, #1              // the bit that falls off
    lsr w2, w2, #1
    neg w6, w6                  // 0 stays 0, and 1 becomes all ones
    and w6, w6, w3
    eor w2, w2, w6              // if the bit was 1, mix in the polynomial
    subs w5, w5, #1
    b.ne Lcrc_bit
    b Lcrc_byte
Lcrc_done:
    mvn w0, w2                  // flip every bit at the end
    ret
    .p2align 2
polynomial:
    .long 0xEDB88320

// x0 = address of 256 numbers of 32 bits. Fills in what 8 steps do to each byte.
function make_table
    ldr w1, polynomial
    mov w2, #0                  // the byte
Ltable_next:
    mov w3, w2
    mov w4, #8
Ltable_bit:
    and w5, w3, #1
    lsr w3, w3, #1
    neg w5, w5
    and w5, w5, w1
    eor w3, w3, w5
    subs w4, w4, #1
    b.ne Ltable_bit
    str w3, [x0], #4
    add w2, w2, #1
    cmp w2, #256
    b.ne Ltable_next
    ret

// x0 = address, x1 = how many bytes, x2 = the table. Result in w0: the CRC-32.
function crc32_table
    mov w3, #-1
    add x1, x0, x1
Lfast_next:
    cmp x0, x1
    b.hs Lfast_done
    ldrb w4, [x0], #1
    eor w4, w4, w3
    and w4, w4, #255            // which row of the table
    ldr w4, [x2, x4, lsl #2]
    eor w3, w4, w3, lsr #8      // eight steps at once
    b Lfast_next
Lfast_done:
    mvn w0, w3
    ret
```
:::

:::solution crc.x86.S
```asm
// crc.x86.S - working with single bits
#include "asm.h"

// rdi = value. Result in eax: how many of its bits are 1.
function count_ones
    xor eax, eax
Lones_next:
    test rdi, rdi
    jz Lones_done
    lea rcx, [rdi - 1]
    and rdi, rcx                // clears the lowest bit that is 1
    add eax, 1
    jmp Lones_next
Lones_done:
    ret

// edi = value, esi = number of the first bit, edx = how many bits. Result in eax.
function get_bits
    mov eax, edi
    mov ecx, esi
    shr eax, cl                 // bring the first bit down to place 0
    mov ecx, edx
    mov edx, 1
    shl edx, cl
    sub edx, 1                  // that many ones: the mask
    and eax, edx
    ret

// rdi = address, rsi = how many bytes. Result in eax: the CRC-32, one bit at a time.
function crc32_bits
    mov eax, -1                 // start with all ones
    add rsi, rdi                // rsi = just past the last byte
Lcrc_byte:
    cmp rdi, rsi
    jae Lcrc_done
    movzx ecx, byte ptr [rdi]
    add rdi, 1
    xor eax, ecx                // mix the byte in
    mov edx, 8
Lcrc_bit:
    mov ecx, eax
    and ecx, 1                  // the bit that falls off
    shr eax, 1
    neg ecx                     // 0 stays 0, and 1 becomes all ones
    and ecx, 0xEDB88320
    xor eax, ecx                // if the bit was 1, mix in the polynomial
    sub edx, 1
    jnz Lcrc_bit
    jmp Lcrc_byte
Lcrc_done:
    not eax                     // flip every bit at the end
    ret

// rdi = address of 256 numbers of 32 bits. Fills in what 8 steps do to each byte.
function make_table
    xor esi, esi                // the byte
Ltable_next:
    mov eax, esi
    mov edx, 8
Ltable_bit:
    mov ecx, eax
    and ecx, 1
    shr eax, 1
    neg ecx
    and ecx, 0xEDB88320
    xor eax, ecx
    sub edx, 1
    jnz Ltable_bit
    mov [rdi + rsi*4], eax
    add esi, 1
    cmp esi, 256
    jne Ltable_next
    ret

// rdi = address, rsi = how many bytes, rdx = the table. Result in eax: the CRC-32.
function crc32_table
    mov eax, -1
    add rsi, rdi
Lfast_next:
    cmp rdi, rsi
    jae Lfast_done
    movzx ecx, byte ptr [rdi]
    add rdi, 1
    xor ecx, eax
    movzx ecx, cl               // which row of the table
    shr eax, 8
    xor eax, [rdx + rcx*4]      // eight steps at once
    jmp Lfast_next
Lfast_done:
    not eax
    ret
```
:::

:::details The files around it: crc.h, main.c, Makefile
`crc.h`:

```c
// crc.h - the functions written in assembly, described for C
#include <stddef.h>
#include <stdint.h>

int count_ones(uint64_t value);
uint32_t get_bits(uint32_t value, uint32_t first, uint32_t count);   // count is 1 to 31

uint32_t crc32_bits(const void *data, size_t size);
void make_table(uint32_t table[256]);
uint32_t crc32_table(const void *data, size_t size, const uint32_t table[256]);
```

`main.c`:

```c
// main.c - tests, a checksum for files, and a race
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "crc.h"

static int failed;

static void check(const char *what, unsigned long long got, unsigned long long want) {
    if (got != want) {
        printf("FAIL %s: got %llx, want %llx\n", what, got, want);
        failed = 1;
    }
}

static int run_tests(void) {
    check("count_ones(0)", count_ones(0), 0);
    check("count_ones(255)", count_ones(255), 8);
    check("count_ones(all)", count_ones(UINT64_MAX), 64);
    check("get_bits, the middle of c0ffee", get_bits(0xC0FFEE, 8, 8), 0xFF);
    check("get_bits, one bit", get_bits(0x80000000, 31, 1), 1);

    uint32_t table[257];
    table[256] = 0x5AFE;
    make_table(table);
    check("table[1]", table[1], 0x77073096);
    check("table[255]", table[255], 0x2D02EF8D);
    check("make_table stays inside", table[256], 0x5AFE);

    check("bits: 123456789", crc32_bits("123456789", 9), 0xCBF43926);
    check("table: 123456789", crc32_table("123456789", 9, table), 0xCBF43926);
    check("bits: nothing", crc32_bits("", 0), 0);
    check("table: nothing", crc32_table("", 0, table), 0);
    unsigned char all[256];
    for (int i = 0; i < 256; i++) all[i] = (unsigned char)i;
    for (size_t size = 0; size <= 256; size++)
        check("both ways agree", crc32_table(all, size, table), crc32_bits(all, size));
    if (!failed) puts("all tests passed");
    return failed;
}

static double seconds(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static int race(void) {
    size_t size = 64 * 1024 * 1024;
    unsigned char *data = malloc(size);
    if (!data) return 1;
    for (size_t i = 0; i < size; i++) data[i] = (unsigned char)(i * 7);
    uint32_t table[256];
    make_table(table);
    double t0 = seconds();
    uint32_t a = crc32_bits(data, size);
    double t1 = seconds();
    uint32_t b = crc32_table(data, size, table);
    double t2 = seconds();
    printf("bit by bit  %08x  %4.0f MB/s\n", a, 64 / (t1 - t0));
    printf("with table  %08x  %4.0f MB/s\n", b, 64 / (t2 - t1));
    free(data);
    return a != b;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "test") == 0) return run_tests();
    if (argc == 2 && strcmp(argv[1], "race") == 0) return race();
    if (argc != 2) {
        fprintf(stderr, "usage: crc FILE | crc test | crc race\n");
        return 2;
    }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror(argv[1]); return 1; }
    size_t size = 0, room = 1 << 16, got;
    unsigned char *data = malloc(room);
    while (data && (got = fread(data + size, 1, room - size, f)) > 0) {
        size += got;
        if (size == room) {
            unsigned char *more = realloc(data, room *= 2);
            if (!more) { free(data); data = NULL; } else data = more;
        }
    }
    if (!data || ferror(f)) { fprintf(stderr, "crc: can't read %s\n", argv[1]); return 1; }
    fclose(f);
    uint32_t table[256];
    make_table(table);
    printf("%08x  %s\n", crc32_table(data, size, table), argv[1]);
    free(data);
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
CFLAGS ?= -std=c17 -Wall -Wextra -g -O2

.PHONY: all test clean

all: crc

crc: main.c crc.$(CPU).S crc.h asm.h
	$(CC) $(CFLAGS) main.c crc.$(CPU).S -o $@

test: crc
	$(RUN) ./crc test

clean:
	rm -f crc
```
:::

> [!CHALLENGE]
> On ARM64, write `crc32_fast`. Put `.arch armv8-a+crc` (Linux) or `.arch armv8.1-a` (Mac) at the top of the file. Then `crc32x w3, w3, x4` takes 8 bytes from `x4` in one step, and `crc32b w3, w3, w4` takes a single byte for what is left at the end. Start with all ones and flip at the end, as before. (x86-64 has a `crc32` instruction too, but it uses another polynomial, so its answers are different.)

## Quick reference

| Need | ARM64 | x86-64 |
|---|---|---|
| Keep some bits | `and w0, w0, w1` | `and eax, ecx` |
| Set some bits | `orr w0, w0, w1` | `or eax, ecx` |
| Clear some bits | `bic w0, w0, w1` | `not ecx`, `and eax, ecx` |
| Flip some bits | `eor w0, w0, w1` | `xor eax, ecx` |
| Take 8 bits from bit 16 | `ubfx w1, w0, #16, #8` | shift, then `and` |
| Remove the lowest 1 | `sub`, then `and` | `lea`, then `and` |
| All ones if 1, 0 if 0 | `neg w0, w0` | `neg eax` |

## Self-check

**Q1.** How do you clear bit 5 of a number and leave the others alone?

:::answer
Use `and` with a mask that has a 0 in place 5 and a 1 everywhere else, or `bic` with the mask 32.
:::

**Q2.** Two files have the same CRC-32. Are they the same?

:::answer
Not for certain. There are only about four billion CRCs, and far more files. For accidental damage the chance is tiny. Someone who does it on purpose can always make two files match.
:::

**Q3.** Why is the table 256 entries long and not 65,536?

:::answer
256 rows of 4 bytes take 1 KB, which stays in the processor's fastest memory. A table for 16 bits would take 256 KB, more than that memory can hold, so many lookups would have to wait. Bigger tables aren't always faster.
:::
