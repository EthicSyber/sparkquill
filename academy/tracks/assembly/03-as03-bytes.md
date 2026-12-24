---
title: "AS3: bytes, work on text and lists"
group: "Part 1: The machine"
summary: Load from memory and store to it. Write six functions that measure text, add up a list, change letters in place and print a number in hexadecimal.
---
## What you'll build

Six functions that work on memory, and a small program that shows them:

```text
$ ./bytes ember
length   5
upcase   EMBER
reverse  REBME
hex      00000005
```

## What you'll learn

- What an address is, and how to load and store
- Sizes: 1, 2, 4 and 8 bytes
- Walking through a text and through a list of numbers
- Why the order of the bytes in a number matters
- Looking up an answer in a table

## Step 1: memory is one long row of bytes

Registers are few. Everything else lives in **memory**: a very long row of bytes, each with a number, its **address**. A byte holds 8 bits, so a value from 0 to 255.

Text is bytes too. In the common code, `A` is 65, `a` is 97 and `0` is 48. The word `ember` is five bytes, and a sixth byte of 0 marks the end:

```text
address   +0   +1   +2   +3   +4   +5
byte      101  109  98   101  114  0
          e    m    b    e    r    end
```

ARM64 can't do arithmetic on memory. You **load** a value into a register, work on it, and **store** it back:

```asm
    ldrb w2, [x1]           // load 1 byte from the address in x1
    strb w2, [x1]           // store 1 byte to the address in x1
```

The square brackets mean "the memory at this address". Note that a store has its parts the other way round: the register is the source, and the memory is where it goes.

| Size | Load | Store | Load a signed value into 64 bits |
|---|---|---|---|
| 1 byte | `ldrb w0` | `strb w0` | `ldrsb x0` |
| 2 bytes | `ldrh w0` | `strh w0` | `ldrsh x0` |
| 4 bytes | `ldr w0` | `str w0` | `ldrsw x0` |
| 8 bytes | `ldr x0` | `str x0` | |

:::details The same for x86-64
`mov` does it all, and the register gives the size:

```asm
    mov al, [rdi]                   // 1 byte
    mov eax, [rdi]                  // 4 bytes
    mov rax, [rdi]                  // 8 bytes
    movzx eax, byte ptr [rdi]       // 1 byte, the rest of eax set to 0
    movsxd rax, dword ptr [rdi]     // 4 bytes, widened as a signed number
    mov byte ptr [rdi], 0           // no register to give the size, so say it
```

Prefer `movzx` to load a byte. `mov al, ...` leaves old bits in the rest of the register. Many instructions can work on memory directly, such as `sub byte ptr [rdi], 32`.
:::

## Step 2: how long is a text

Walk along the bytes until you find the 0, and see how far you came:

```asm
// x0 = address of the text. Result in x0: bytes before the 0 at the end.
function text_length
    mov x1, x0              // x1 walks along the text
Llength_next:
    ldrb w2, [x1], #1       // load one byte, then move x1 on by 1
    cbnz w2, Llength_next
    sub x0, x1, x0          // how far x1 walked
    sub x0, x0, #1          // without the 0 byte itself
    ret
```

`ldrb w2, [x1], #1` loads a byte, and then adds 1 to `x1`. This is called **post-index**, and it makes for short loops. When the 0 is found, `x1` is already one past it, so the last line takes 1 off.

:::details The same for x86-64
```asm
// rdi = address of the text. Result in rax: bytes before the 0 at the end.
function text_length
    mov rax, rdi            // rax walks along the text
Llength_next:
    movzx ecx, byte ptr [rax]   // load one byte
    add rax, 1
    test ecx, ecx
    jnz Llength_next
    sub rax, rdi            // how far rax walked
    sub rax, 1              // without the 0 byte itself
    ret
```
:::

> [!PITFALL]
> This function trusts the text to have a 0 at its end. Without one, it runs on into whatever comes next, until it finds a 0 or touches memory that isn't there and crashes. That is why careful code passes a length along, as the next functions do.

## Step 3: a list of numbers

A list (an **array**) of 32-bit numbers is one number after another, 4 bytes each. Number 0 is at the start, number 1 is at +4, number 2 at +8. The address of number `i` is `start + i × 4`, and a load can work that out itself:

```asm
// x0 = address of 32-bit numbers, x1 = how many. Result in x0.
function sum_ints
    mov x2, #0              // the sum
    mov x3, #0              // index
Lsum_next:
    cmp x3, x1
    b.hs Lsum_done
    ldrsw x4, [x0, x3, lsl #2]  // load numbers[x3], widened to 64 bits
    add x2, x2, x4
    add x3, x3, #1
    b Lsum_next
Lsum_done:
    mov x0, x2
    ret
```

`[x0, x3, lsl #2]` means: `x0` plus `x3` shifted left by 2, and shifting by 2 multiplies by 4. The shift has to fit the size of the numbers.

`ldrsw` loads 32 bits as a signed number and widens it to 64, so -9 stays -9. The sum is kept in 64 bits because two numbers of two billion are already too much for 32.

:::details The same for x86-64
```asm
// rdi = address of 32-bit numbers, rsi = how many. Result in rax.
function sum_ints
    xor eax, eax            // the sum
    xor ecx, ecx            // index
Lsum_next:
    cmp rcx, rsi
    jae Lsum_done
    movsxd rdx, dword ptr [rdi + rcx*4]     // load numbers[rcx], widened to 64 bits
    add rax, rdx
    add rcx, 1
    jmp Lsum_next
Lsum_done:
    ret
```
:::

`max_int` uses the same loop, but keeps the larger value with `csel`. It starts from the first number and not from 0, or a list of numbers that are all below zero would give 0.

## Step 4: change a text in place

Small letters are 97 to 122, and capitals are 65 to 90: always 32 apart. So making a capital is subtracting 32, but only for the 26 small letters. The check uses a trick:

```asm
// x0 = address of the text. Changes a-z to A-Z in place.
function upcase
Lup_next:
    ldrb w1, [x0]
    cbz w1, Lup_done
    sub w2, w1, #'a'        // 0 to 25 for a small letter
    cmp w2, #25
    b.hi Lup_skip           // anything else: leave it
    sub w1, w1, #32         // 'a' - 'A' is 32
    strb w1, [x0]
Lup_skip:
    add x0, x0, #1
    b Lup_next
Lup_done:
    ret
```

After subtracting `'a'`, the small letters are 0 to 25. A byte below `'a'` goes under zero, and as an unsigned number that is huge. So one unsigned comparison checks both ends of the range at once. Compilers do this too, and AS6 will show it to you.

:::details The same for x86-64
```asm
// rdi = address of the text. Changes a-z to A-Z in place.
function upcase
Lup_next:
    movzx eax, byte ptr [rdi]
    test eax, eax
    jz Lup_done
    lea ecx, [rax - 'a']    // 0 to 25 for a small letter
    cmp ecx, 25
    ja Lup_skip             // anything else: leave it
    sub byte ptr [rdi], 32  // 'a' - 'A' is 32
Lup_skip:
    add rdi, 1
    jmp Lup_next
Lup_done:
    ret
```
:::

## Step 5: from both ends

To turn a text around, swap the first byte with the last, the second with the one before it, and stop when the two places meet:

```asm
// x0 = address, x1 = how many bytes. Turns them around in place.
function reverse
    add x1, x0, x1          // x1 = just past the last byte
Lrev_next:
    sub x1, x1, #1
    cmp x0, x1
    b.hs Lrev_done          // the two ends met
    ldrb w2, [x0]
    ldrb w3, [x1]
    strb w3, [x0], #1       // store, then move x0 on by 1
    strb w2, [x1]
    b Lrev_next
Lrev_done:
    ret
```

`x1` starts just past the end and is moved before it is used. The check comes before the swap, so lengths 0 and 1 are fine too.

> [!TIP]
> Loops go wrong at their edges. Test every function that walks over memory with nothing, with one thing, with an even number and with an odd one.

## Step 6: look it up

A byte in hexadecimal is two digits, and each digit stands for 4 bits. To print a 32-bit number, take 4 bits at a time, and use them as an index into a table of digits:

```asm
// w0 = value, x1 = where to write 8 hex digits and a 0 byte.
function to_hex
    address x2, digits
    mov w3, #8              // digits left
Lhex_next:
    ror w0, w0, #28         // bring the top 4 bits down to the bottom
    and w4, w0, #15         // keep only those
    ldrb w5, [x2, x4]       // look up the digit
    strb w5, [x1], #1
    subs w3, w3, #1
    b.ne Lhex_next
    strb wzr, [x1]          // the 0 byte that ends a text
    ret
```

```asm
constants
digits:
    .ascii "0123456789abcdef"
```

- `ror` (rotate right) moves the bits to the right, and those that fall off come back at the left. Rotating by 28 brings the top 4 bits down to the bottom.
- `and w4, w0, #15` keeps only the lowest 4 bits: 15 is `1111` in bits.
- `strb wzr` stores a 0 byte from the zero register.
- `subs` subtracts and sets the flags, so `b.ne` can use them.

A lookup table is often the shortest and fastest way to turn one small value into another.

:::details The same for x86-64
```asm
// edi = value, rsi = where to write 8 hex digits and a 0 byte.
function to_hex
    address rdx, digits
    mov ecx, 8              // digits left
Lhex_next:
    rol edi, 4              // bring the top 4 bits round to the bottom
    mov eax, edi
    and eax, 15             // keep only those
    mov al, [rdx + rax]     // look up the digit
    mov [rsi], al
    add rsi, 1
    sub ecx, 1
    jnz Lhex_next
    mov byte ptr [rsi], 0   // the 0 byte that ends a text
    ret
```
:::

## Step 7: the order of the bytes

Store the 32-bit number `0x11223344` and look at its four bytes. Both processors put the **lowest** byte first:

```text
address   +0   +1   +2   +3
byte      44   33   22   11
```

This is called **little-endian**. You don't notice while you load and store with the same size. You do when you look at memory in a debugger, or read a file or a network packet, where numbers often have the highest byte first. `rev w0, w0` turns the four bytes around (`bswap eax` on x86-64).

In `lldb`, `memory read --size 1 --format x --count 6 $x0` shows six bytes at the address in `x0`, and `x/s $x0` shows them as text.

## Practice

**1.** Write `count_byte(text, byte)`: how often a byte occurs in a text that ends with 0.

:::hint
Start from `text_length`. Compare each byte with `w1`. `cinc w3, w3, eq` adds 1 only if the last comparison said "equal".
:::

:::solution
```asm
function count_byte
    mov w3, #0
Lcount_next:
    ldrb w2, [x0], #1
    cbz w2, Lcount_done
    cmp w2, w1
    cinc w3, w3, eq
    b Lcount_next
Lcount_done:
    mov w0, w3
    ret
```

On x86-64, after `cmp ecx, esi`, the pair `sete dl` and `movzx edx, dl` gives 1 or 0 to add.
:::

**2.** `x0` is the address of a list of 64-bit numbers. Which load gets number `x1`?

:::answer
`ldr x2, [x0, x1, lsl #3]`. Each number takes 8 bytes, and shifting left by 3 multiplies by 8. On x86-64 it is `mov rdx, [rdi + rsi*8]`.
:::

**3.** Memory at `x0` holds the bytes `01 00 00 00`. What does `ldr w1, [x0]` put in `w1`? What if the bytes are `00 00 00 01`?

:::answer
1 for the first. For the second, 16,777,216, which is `0x01000000`: the last byte is the highest one, because both processors are little-endian.
:::

## Project solution

> [!PROJECT]
> Write `text_length`, `sum_ints`, `max_int`, `upcase`, `reverse` and `to_hex`, so that `make test` passes. The tests include empty texts and lists, sums that don't fit in 32 bits, and a check that `to_hex` writes nothing past its ninth byte.

:::solution bytes.arm64.S
```asm
// bytes.arm64.S - reading and writing memory
#include "asm.h"

// x0 = address of the text. Result in x0: bytes before the 0 at the end.
function text_length
    mov x1, x0              // x1 walks along the text
Llength_next:
    ldrb w2, [x1], #1       // load one byte, then move x1 on by 1
    cbnz w2, Llength_next
    sub x0, x1, x0          // how far x1 walked
    sub x0, x0, #1          // without the 0 byte itself
    ret

// x0 = address of 32-bit numbers, x1 = how many. Result in x0.
function sum_ints
    mov x2, #0              // the sum
    mov x3, #0              // index
Lsum_next:
    cmp x3, x1
    b.hs Lsum_done
    ldrsw x4, [x0, x3, lsl #2]  // load numbers[x3], widened to 64 bits
    add x2, x2, x4
    add x3, x3, #1
    b Lsum_next
Lsum_done:
    mov x0, x2
    ret

// x0 = address of 32-bit numbers, x1 = how many (at least 1). Result in w0.
function max_int
    ldr w2, [x0]            // the largest so far: the first one
    mov x3, #1
Lmax_next:
    cmp x3, x1
    b.hs Lmax_done
    ldr w4, [x0, x3, lsl #2]
    cmp w4, w2
    csel w2, w4, w2, gt     // keep the larger one
    add x3, x3, #1
    b Lmax_next
Lmax_done:
    mov w0, w2
    ret

// x0 = address of the text. Changes a-z to A-Z in place.
function upcase
Lup_next:
    ldrb w1, [x0]
    cbz w1, Lup_done
    sub w2, w1, #'a'        // 0 to 25 for a small letter
    cmp w2, #25
    b.hi Lup_skip           // anything else: leave it
    sub w1, w1, #32         // 'a' - 'A' is 32
    strb w1, [x0]
Lup_skip:
    add x0, x0, #1
    b Lup_next
Lup_done:
    ret

// x0 = address, x1 = how many bytes. Turns them around in place.
function reverse
    add x1, x0, x1          // x1 = just past the last byte
Lrev_next:
    sub x1, x1, #1
    cmp x0, x1
    b.hs Lrev_done          // the two ends met
    ldrb w2, [x0]
    ldrb w3, [x1]
    strb w3, [x0], #1       // store, then move x0 on by 1
    strb w2, [x1]
    b Lrev_next
Lrev_done:
    ret

// w0 = value, x1 = where to write 8 hex digits and a 0 byte.
function to_hex
    address x2, digits
    mov w3, #8              // digits left
Lhex_next:
    ror w0, w0, #28         // bring the top 4 bits down to the bottom
    and w4, w0, #15         // keep only those
    ldrb w5, [x2, x4]       // look up the digit
    strb w5, [x1], #1
    subs w3, w3, #1
    b.ne Lhex_next
    strb wzr, [x1]          // the 0 byte that ends a text
    ret

constants
digits:
    .ascii "0123456789abcdef"
```
:::

:::solution bytes.x86.S
```asm
// bytes.x86.S - reading and writing memory
#include "asm.h"

// rdi = address of the text. Result in rax: bytes before the 0 at the end.
function text_length
    mov rax, rdi            // rax walks along the text
Llength_next:
    movzx ecx, byte ptr [rax]   // load one byte
    add rax, 1
    test ecx, ecx
    jnz Llength_next
    sub rax, rdi            // how far rax walked
    sub rax, 1              // without the 0 byte itself
    ret

// rdi = address of 32-bit numbers, rsi = how many. Result in rax.
function sum_ints
    xor eax, eax            // the sum
    xor ecx, ecx            // index
Lsum_next:
    cmp rcx, rsi
    jae Lsum_done
    movsxd rdx, dword ptr [rdi + rcx*4]     // load numbers[rcx], widened to 64 bits
    add rax, rdx
    add rcx, 1
    jmp Lsum_next
Lsum_done:
    ret

// rdi = address of 32-bit numbers, rsi = how many (at least 1). Result in eax.
function max_int
    mov eax, [rdi]          // the largest so far: the first one
    mov ecx, 1
Lmax_next:
    cmp rcx, rsi
    jae Lmax_done
    mov edx, [rdi + rcx*4]
    cmp edx, eax
    cmovg eax, edx          // keep the larger one
    add rcx, 1
    jmp Lmax_next
Lmax_done:
    ret

// rdi = address of the text. Changes a-z to A-Z in place.
function upcase
Lup_next:
    movzx eax, byte ptr [rdi]
    test eax, eax
    jz Lup_done
    lea ecx, [rax - 'a']    // 0 to 25 for a small letter
    cmp ecx, 25
    ja Lup_skip             // anything else: leave it
    sub byte ptr [rdi], 32  // 'a' - 'A' is 32
Lup_skip:
    add rdi, 1
    jmp Lup_next
Lup_done:
    ret

// rdi = address, rsi = how many bytes. Turns them around in place.
function reverse
    add rsi, rdi            // rsi = just past the last byte
Lrev_next:
    sub rsi, 1
    cmp rdi, rsi
    jae Lrev_done           // the two ends met
    mov al, [rdi]
    mov cl, [rsi]
    mov [rdi], cl
    mov [rsi], al
    add rdi, 1
    jmp Lrev_next
Lrev_done:
    ret

// edi = value, rsi = where to write 8 hex digits and a 0 byte.
function to_hex
    address rdx, digits
    mov ecx, 8              // digits left
Lhex_next:
    rol edi, 4              // bring the top 4 bits round to the bottom
    mov eax, edi
    and eax, 15             // keep only those
    mov al, [rdx + rax]     // look up the digit
    mov [rsi], al
    add rsi, 1
    sub ecx, 1
    jnz Lhex_next
    mov byte ptr [rsi], 0   // the 0 byte that ends a text
    ret

constants
digits:
    .ascii "0123456789abcdef"
```
:::

:::details The files around it: bytes.h, main.c, Makefile
`bytes.h`:

```c
// bytes.h - the functions written in assembly, described for C
#include <stddef.h>
#include <stdint.h>

size_t text_length(const char *text);
int64_t sum_ints(const int32_t *numbers, size_t count);
int32_t max_int(const int32_t *numbers, size_t count);   // count is at least 1
void upcase(char *text);
void reverse(char *bytes, size_t count);
void to_hex(uint32_t value, char *out);                  // writes 8 digits and a 0 byte
```

`main.c`:

```c
// main.c - tries the assembly functions, or works on one word
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bytes.h"

static int failed;

static void check(const char *what, long long got, long long want) {
    if (got != want) {
        printf("FAIL %s: got %lld, want %lld\n", what, got, want);
        failed = 1;
    }
}

static void check_text(const char *what, const char *got, const char *want) {
    if (strcmp(got, want) != 0) {
        printf("FAIL %s: got \"%s\", want \"%s\"\n", what, got, want);
        failed = 1;
    }
}

static int run_tests(void) {
    check("text_length of nothing", (long long)text_length(""), 0);
    check("text_length(ember)", (long long)text_length("ember"), 5);

    const int32_t n[] = {4, -9, 2000000000, 2000000000, 7};
    check("sum_ints", sum_ints(n, 5), 4000000002);
    check("sum_ints of none", sum_ints(n, 0), 0);
    check("max_int", max_int(n, 5), 2000000000);
    const int32_t below[] = {-8, -3, -5};
    check("max_int below zero", max_int(below, 3), -3);

    char a[] = "Hello, `World` {42}";
    upcase(a);
    check_text("upcase", a, "HELLO, `WORLD` {42}");

    char odd[] = "spark", even[] = "ab", none[] = "";
    reverse(odd, 5);
    reverse(even, 2);
    reverse(none, 0);
    check_text("reverse(spark)", odd, "kraps");
    check_text("reverse(ab)", even, "ba");
    check_text("reverse of nothing", none, "");

    char hex[10] = "#########";
    to_hex(0xC0FFEE, hex);
    check_text("to_hex", hex, "00c0ffee");
    check("to_hex stays in its 9 bytes", hex[9], 0);
    if (!failed) puts("all tests passed");
    return failed;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "test") == 0) return run_tests();
    if (argc != 2) {
        fprintf(stderr, "usage: bytes test | bytes WORD\n");
        return 2;
    }
    char *word = argv[1];
    printf("length   %zu\n", text_length(word));
    upcase(word);
    printf("upcase   %s\n", word);
    reverse(word, text_length(word));
    printf("reverse  %s\n", word);
    char hex[9];
    to_hex((uint32_t)text_length(word), hex);
    printf("hex      %s\n", hex);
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

all: bytes

bytes: main.c bytes.$(CPU).S bytes.h asm.h
	$(CC) $(CFLAGS) main.c bytes.$(CPU).S -o $@

test: bytes
	$(RUN) ./bytes test

clean:
	rm -f bytes
```
:::

> [!CHALLENGE]
> Write `from_hex(text)`, which turns up to 8 hex digits back into a number, for small and capital letters. Decide what it does with a byte that isn't a hex digit, and test that too.

## Quick reference

| Need | ARM64 | x86-64 |
|---|---|---|
| Load, store 1 byte | `ldrb w0, [x1]` / `strb w0, [x1]` | `movzx eax, byte ptr [rcx]` / `mov [rcx], al` |
| Load, store 4 bytes | `ldr w0, [x1]` / `str w0, [x1]` | `mov eax, [rcx]` / `mov [rcx], eax` |
| 8 bytes further on | `[x1, #8]` | `[rcx + 8]` |
| Number `i` of a 32-bit list | `[x1, x2, lsl #2]` | `[rcx + rdx*4]` |
| Load, then move on | `ldrb w0, [x1], #1` | load, then `add rcx, 1` |
| Move on, then load | `ldrb w0, [x1, #1]!` | `add rcx, 1`, then load |
| Turn the bytes of a number around | `rev w0, w0` | `bswap eax` |

## Self-check

**Q1.** What is the difference between `mov x0, x1` and `ldr x0, [x1]`?

:::answer
`mov` copies the number that is in `x1`. `ldr` treats that number as an address, and copies the 8 bytes of memory at that place.
:::

**Q2.** Why does the sum of 32-bit numbers use `ldrsw` and not `ldr w4`?

:::answer
`ldr w4` sets the upper half of `x4` to 0, so -9 would turn into 4,294,967,287 in the 64-bit sum. `ldrsw` fills the upper half with copies of the sign bit, so the value stays the same.
:::

**Q3.** How can one comparison check that a byte is between `'a'` and `'z'`?

:::answer
Subtract `'a'` first, then check with an unsigned condition that the result is at most 25. Anything below `'a'` wraps to a huge number and fails the same check.
:::
