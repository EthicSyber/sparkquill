---
title: "AS11: tally, a finished tool"
group: "Part 3: Fast and safe"
summary: Put everything together in a real command-line tool that counts lines, words and bytes, handles many files and every error, and is tested against the system's own wc.
---
## What you'll build

`tally` counts lines, words and bytes, like the classic Unix tool `wc`. It is written entirely in assembly:

```text
$ ./tally tally.arm64.S asm.h
                     305                    1293                    7876 tally.arm64.S
                      78                     204                    1503 asm.h
                     383                    1497                    9379 total
$ printf 'three small words\n' | ./tally
                       1                       3                      18
$ ./tally asm.h missing.txt
                      78                     204                    1503 asm.h
missing.txt: No such file or directory
                      78                     204                    1503 total
```

It counts lines **and** words 16 bytes at a time. For a file of one gigabyte, on an x86-64 cloud machine:

```text
$ time ./tally big.txt
real    0m0.281s
$ time LC_ALL=C wc big.txt
real    0m15.254s
```

(That is wc from GNU coreutils 9.4 on Linux. Other versions, and the one on your Mac, will give other times.)

## What you'll learn

- To plan a program out of small functions
- Structures: several values in one piece of memory
- Command-line arguments
- Turning a number into text
- Finding where words begin, without a single branch
- Testing against a program that you trust

There is little new in this lesson. It is about putting the parts together.

## Step 1: the plan

```text
main
 ├── count_file            opens a file
 │    └── count_descriptor reads block after block
 │         └── count_block counts in one block (AS9)
 ├── add_counts            adds one file to the total
 └── print_counts
      ├── format_number    a number as text (AS1)
      └── write_all        writes everything (AS5)
```

Each function does one job, and you can describe it in a comment of one or two lines. If you can't, it's doing too much. Write the comment first: what comes in, where, and what goes out.

## Step 2: a structure

The counts travel together: lines, words, bytes, and one more note. So they get 32 bytes in memory, and the functions pass a single address. Names for the distances make it readable:

```asm
.equ LINES, 0
.equ WORDS, 8
.equ BYTES, 16
.equ INSIDE, 24             // 1 if the last byte so far was part of a word
```

`.equ` gives a number a name. It costs nothing when the program runs. `ldr x0, [x19, #WORDS]` then says what it means. In C this is a `struct`, and a compiler does exactly the same thing with it.

## Step 3: the command line

`main` gets the number of words on the command line in `w0`, and in `x1` the address of a list of addresses, one for each word. Word 0 is the name of the program itself:

```asm
Lmain_file:
    cmp w22, w19
    b.ge Lmain_total
    ldr x0, [x20, w22, uxtw #3]
    add x1, sp, #48
    bl count_file
    cbnz w0, Lmain_failed
    add x0, sp, #48
    ldr x1, [x20, w22, uxtw #3]
    bl print_counts
    orr w21, w21, w0
    add x0, sp, #80             // add this file to the total
    add x1, sp, #48
    bl add_counts
    b Lmain_more
Lmain_failed:
    ldr x0, [x20, w22, uxtw #3]
    callc perror                // say why, and go on with the next file
    mov w21, #1
Lmain_more:
    add w22, w22, #1
    b Lmain_file
Lmain_total:
    cmp w19, #2
    b.le Lmain_end              // a total only makes sense for two or more
    add x0, sp, #80
    address x1, total_name
    bl print_counts
    orr w21, w21, w0
```

Think about what a user expects, and not only about the case that works:

- No file at all: read the input, so that `tally` works in a pipe.
- One file is missing: say so, **go on** with the others, and end with 1.
- Two files or more: print a total at the end.

`w21` collects the result. Once it is 1 it stays 1, because `orr` never clears a bit.

## Step 4: read block after block

```asm
// w0 = descriptor, x1 = where to put the counts. Result in w0: 0, or 1 if it failed.
count_descriptor:
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov w19, w0
    mov x20, x1
    stp xzr, xzr, [x20]
    stp xzr, xzr, [x20, #16]
Ldescriptor_next:
    mov w0, w19
    address x1, buffer
    mov x2, #BUFFER
    callc read
    cmp x0, #0
    b.le Ldescriptor_end        // 0 is the end, and -1 is an error
    mov x1, x0
    address x0, buffer
    mov x2, x20
    bl count_block
    b Ldescriptor_next
Ldescriptor_end:
    lsr x0, x0, #63             // the sign: 1 for an error, 0 for the end
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret
```

The buffer has 64 KB this time, and lives in `.bss`: memory that starts as zeros and takes no room in the program file. `lsr x0, x0, #63` moves the sign bit down to bit 0, which turns -1 into 1 and leaves 0 as it is.

## Step 5: where do words begin?

A word begins where a byte **isn't** blank and the byte before it **was**. That needs no loop over the letters, only two masks. One says which bytes are blank. The other is the same mask, moved on by one place:

```text
bytes     t h e   o l d     f o x
blank     0 0 0 1 0 0 0 1 1 0 0 0
moved on  1 0 0 0 1 0 0 0 1 1 0 0
begins    1 0 0 0 1 0 0 0 0 1 0 0
```

The last row is 1 where "moved on" is 1 and "blank" is 0. Count its ones, and you have the words. The first place of "moved on" comes from the block **before** this one, so that a word across the edge isn't counted twice:

```asm
Lblock_next:
    subs x1, x1, #16
    b.lo Lblock_rest
    ldr q0, [x0], #16
    cmeq v1.16b, v0.16b, v16.16b
    addv b1, v1.16b             // minus the number of line breaks
    smov x7, v1.b[0]
    sub x3, x3, x7
    cmeq v2.16b, v0.16b, v17.16b
    sub v3.16b, v0.16b, v18.16b
    cmhi v3.16b, v19.16b, v3.16b
    orr v2.16b, v2.16b, v3.16b  // v2 = which bytes are blank
    ext v4.16b, v20.16b, v2.16b, #15    // the same, moved on by one byte
    bic v4.16b, v4.16b, v2.16b  // blank before, and not blank now: a word starts
    addv b4, v4.16b
    smov x7, v4.b[0]
    sub x4, x4, x7
    mov v20.16b, v2.16b
    b Lblock_next
```

- Blank is a space, or one of the bytes 9 to 13: tab, line break and their relatives. That is a range check with `sub` and `cmhi`.
- `ext` takes 16 bytes out of two registers put side by side. With `#15`, it is the last byte of the old block and then the first 15 of the new one.
- `bic` is "and not".

The same idea has to survive between two calls, because `read` can cut a word in two. That is what `INSIDE` is for: it remembers whether the last byte was part of a word.

:::details The same for x86-64
Here the masks become 16-bit numbers in normal registers, and "moved on" is a doubling plus the one bit from before:

```asm
Lblock_next:
    sub rsi, 16
    jb Lblock_rest
    movdqu xmm0, [rdi]
    add rdi, 16
    movdqa xmm1, xmm0
    pcmpeqb xmm1, xmm5
    pmovmskb eax, xmm1
    popcnt eax, eax             // how many line breaks
    add r8, rax
    movdqa xmm1, xmm0
    pcmpeqb xmm1, xmm6          // spaces
    psubb xmm0, xmm7            // the bytes 9 to 13 are blank too: tab, line break ...
    movdqa xmm2, xmm0
    pminub xmm2, xmm4
    pcmpeqb xmm2, xmm0
    por xmm1, xmm2
    pmovmskb eax, xmm1          // eax = one bit for each byte: is it blank?
    lea ecx, [r10 + rax*2]      // the same, moved on by one byte
    mov r10d, eax
    shr r10d, 15                // the last one is for the next block
    not eax
    and eax, ecx                // blank before, and not blank now: a word starts
    movzx eax, ax
    popcnt eax, eax
    add r9, rax
    jmp Lblock_next
```
:::

## Step 6: a number as text

You know the trick from AS1: the remainder of a division by 10 is the last digit. The digits come out backwards, so write them backwards too, from the right edge of a field of 24 places:

```asm
// x0 = a number, x1 = where to put it: 24 places, blanks first.
format_number:
    add x2, x1, #24             // from the last digit to the first
    mov x3, #10
Lformat_digit:
    udiv x4, x0, x3
    msub x5, x4, x3, x0         // the last digit
    add w5, w5, #'0'
    strb w5, [x2, #-1]!
    mov x0, x4
    cbnz x0, Lformat_digit
    mov w5, #' '
Lformat_blank:
    cmp x2, x1
    b.ls Lformat_done
    strb w5, [x2, #-1]!
    b Lformat_blank
Lformat_done:
    ret
```

The test is at the bottom of the first loop, so 0 gives one digit and not none. The largest 64-bit number has 20 digits, so 24 places are always enough. Check such things when you write them down, and say it in a comment or a test.

## Step 7: test it against wc

How do you know that a counter counts right? There is a program that everybody has trusted for 50 years. `test.sh` runs both on many files and compares the answers. What matters is which files:

- an empty file, and one without a line break at its end
- blanks of all kinds, and several in a row
- a file larger than the buffer
- **every size from 0 to 40**, so that a word is cut at every place of a block
- an input that arrives in two pieces, with a pause in the middle of a word
- a missing file, a folder, and a full disk

> [!TIP]
> Comparing with another program is one of the strongest tests there is, because you don't have to work out any answer yourself. Do it whenever there is a slower, older or simpler program for the same job.

## Practice

**1.** Remove the `INSIDE` note (always begin with 0), and run the tests. Which one fails, and why only that one?

:::answer
The long file, and the input in pieces. In both, a block ends in the middle of a word, so the second part looks like a new word and is counted again. Small files fit into one block and never show it.
:::

**2.** Why does `main` use `cmp w19, #2` and `b.le` before the total?

:::answer
Word 0 is the program's name, so 2 words mean one file. A total for one file would only repeat its line.
:::

**3.** `count_file` doesn't close the file if reading failed. Is that a mistake?

:::answer
It's a decision, and the comment says why: `close` could overwrite the reason for the error before `perror` prints it. The price is one open descriptor for each failed file until the program ends. For thousands of broken files you would save the reason first, and then close.
:::

## Project solution

> [!PROJECT]
> Write `tally`:
> 1. `tally FILE...` prints lines, words, bytes and the name for each file, and a total for two or more;
> 2. without a file it counts its input;
> 3. it goes on after a file that fails, says why, and ends with 1;
> 4. a failed write ends with 1;
> 5. `make test` finds no difference from `wc`.

:::solution tally.arm64.S
```asm
// tally.arm64.S - count lines, words and bytes: tally [FILE...]
#include "asm.h"

    .equ BUFFER, 65536          // read this much at a time
    // A set of counts is 32 bytes in memory:
    .equ LINES, 0
    .equ WORDS, 8
    .equ BYTES, 16
    .equ INSIDE, 24             // 1 if the last byte so far was part of a word

// w0 = number of words on the command line, x1 = address of the list of them.
// Result in w0: 0 if all went well, 1 if something failed.
function main
    stp x29, x30, [sp, #-112]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    stp x21, x22, [sp, #32]     // [sp, #48]: counts of one file; [sp, #80]: of all
    stp xzr, xzr, [sp, #80]
    stp xzr, xzr, [sp, #96]
    mov w19, w0                 // w19 = how many words
    mov x20, x1                 // x20 = the list
    mov w21, #0                 // w21 = the result
    mov w22, #1                 // w22 = which word is next; word 0 is our own name
    cmp w19, #1
    b.gt Lmain_file
    mov w0, #0                  // no file names: count the input
    add x1, sp, #48
    bl count_descriptor
    cbnz w0, Lmain_input_failed
    add x0, sp, #48
    mov x1, #0
    bl print_counts
    orr w21, w21, w0
    b Lmain_end
Lmain_input_failed:
    address x0, input_name
    callc perror
    mov w21, #1
    b Lmain_end

Lmain_file:
    cmp w22, w19
    b.ge Lmain_total
    ldr x0, [x20, w22, uxtw #3]
    add x1, sp, #48
    bl count_file
    cbnz w0, Lmain_failed
    add x0, sp, #48
    ldr x1, [x20, w22, uxtw #3]
    bl print_counts
    orr w21, w21, w0
    add x0, sp, #80             // add this file to the total
    add x1, sp, #48
    bl add_counts
    b Lmain_more
Lmain_failed:
    ldr x0, [x20, w22, uxtw #3]
    callc perror                // say why, and go on with the next file
    mov w21, #1
Lmain_more:
    add w22, w22, #1
    b Lmain_file
Lmain_total:
    cmp w19, #2
    b.le Lmain_end              // a total only makes sense for two or more
    add x0, sp, #80
    address x1, total_name
    bl print_counts
    orr w21, w21, w0
Lmain_end:
    mov w0, w21
    ldp x21, x22, [sp, #32]
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #112
    ret

// x0 = file name, x1 = where to put the counts. Result in w0: 0, or 1 if it failed.
count_file:
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov x19, x1
    mov w1, #0                  // 0 means: only for reading
    callc open
    tbnz w0, #31, Lfile_failed  // below zero: it didn't open
    mov w20, w0                 // w20 = the descriptor
    mov x1, x19
    bl count_descriptor
    mov w19, w0
    cbnz w19, Lfile_end         // keep it open: close could hide the reason
    mov w0, w20
    callc close
    b Lfile_end
Lfile_failed:
    mov w19, #1
Lfile_end:
    mov w0, w19
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret

// w0 = descriptor, x1 = where to put the counts. Result in w0: 0, or 1 if it failed.
count_descriptor:
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov w19, w0
    mov x20, x1
    stp xzr, xzr, [x20]
    stp xzr, xzr, [x20, #16]
Ldescriptor_next:
    mov w0, w19
    address x1, buffer
    mov x2, #BUFFER
    callc read
    cmp x0, #0
    b.le Ldescriptor_end        // 0 is the end, and -1 is an error
    mov x1, x0
    address x0, buffer
    mov x2, x20
    bl count_block
    b Ldescriptor_next
Ldescriptor_end:
    lsr x0, x0, #63             // the sign: 1 for an error, 0 for the end
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret

// x0 = address, x1 = how many bytes, x2 = the counts to add to.
count_block:
    ldp x3, x4, [x2, #LINES]    // x3 = lines, x4 = words
    ldp x5, x6, [x2, #BYTES]    // x5 = bytes, x6 = inside a word?
    add x5, x5, x1
    movi v16.16b, #10           // a line break
    movi v17.16b, #' '
    movi v18.16b, #9            // the bytes 9 to 13 are blank too: tab, line break ...
    movi v19.16b, #5
    sub w7, w6, #1              // all ones if the byte before was blank
    dup v20.16b, w7             // v20 = which bytes were blank, for the block before
Lblock_next:
    subs x1, x1, #16
    b.lo Lblock_rest
    ldr q0, [x0], #16
    cmeq v1.16b, v0.16b, v16.16b
    addv b1, v1.16b             // minus the number of line breaks
    smov x7, v1.b[0]
    sub x3, x3, x7
    cmeq v2.16b, v0.16b, v17.16b
    sub v3.16b, v0.16b, v18.16b
    cmhi v3.16b, v19.16b, v3.16b
    orr v2.16b, v2.16b, v3.16b  // v2 = which bytes are blank
    ext v4.16b, v20.16b, v2.16b, #15    // the same, moved on by one byte
    bic v4.16b, v4.16b, v2.16b  // blank before, and not blank now: a word starts
    addv b4, v4.16b
    smov x7, v4.b[0]
    sub x4, x4, x7
    mov v20.16b, v2.16b
    b Lblock_next
Lblock_rest:
    add x1, x1, #16
    umov w7, v20.b[15]          // was the last byte blank?
    cmp w7, #0
    cset x6, eq
Lblock_one:
    cbz x1, Lblock_done
    ldrb w7, [x0], #1
    sub x1, x1, #1
    cmp w7, #10
    cinc x3, x3, eq
    sub w8, w7, #9
    cmp w8, #4
    b.ls Lblock_blank
    cmp w7, #' '
    b.eq Lblock_blank
    eor x6, x6, #1              // 1 if we were outside until now
    add x4, x4, x6
    mov x6, #1
    b Lblock_one
Lblock_blank:
    mov x6, #0
    b Lblock_one
Lblock_done:
    stp x3, x4, [x2, #LINES]
    stp x5, x6, [x2, #BYTES]
    ret

// x0 = the counts to change, x1 = the counts to add.
add_counts:
    ldp x2, x3, [x0, #LINES]
    ldp x4, x5, [x1, #LINES]
    add x2, x2, x4
    add x3, x3, x5
    stp x2, x3, [x0, #LINES]
    ldr x2, [x0, #BYTES]
    ldr x4, [x1, #BYTES]
    add x2, x2, x4
    str x2, [x0, #BYTES]
    ret

// x0 = the counts, x1 = a name, or 0 for none. Result in w0: 0, or 1 if it failed.
print_counts:
    stp x29, x30, [sp, #-112]!
    mov x29, sp
    stp x19, x20, [sp, #16]     // [sp, #32]: 72 bytes for three numbers of 24 places
    mov x19, x0
    mov x20, x1
    ldr x0, [x19, #LINES]
    add x1, sp, #32
    bl format_number
    ldr x0, [x19, #WORDS]
    add x1, sp, #56
    bl format_number
    ldr x0, [x19, #BYTES]
    add x1, sp, #80
    bl format_number
    add x0, sp, #32
    mov x1, #72
    bl write_all
    cbnz w0, Lprint_end
    cbz x20, Lprint_newline
    address x0, blank
    mov x1, #1
    bl write_all
    cbnz w0, Lprint_end
    mov x0, x20
    callc strlen
    mov x1, x0
    mov x0, x20
    bl write_all
    cbnz w0, Lprint_end
Lprint_newline:
    address x0, newline
    mov x1, #1
    bl write_all
Lprint_end:
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #112
    ret

// x0 = a number, x1 = where to put it: 24 places, blanks first.
format_number:
    add x2, x1, #24             // from the last digit to the first
    mov x3, #10
Lformat_digit:
    udiv x4, x0, x3
    msub x5, x4, x3, x0         // the last digit
    add w5, w5, #'0'
    strb w5, [x2, #-1]!
    mov x0, x4
    cbnz x0, Lformat_digit
    mov w5, #' '
Lformat_blank:
    cmp x2, x1
    b.ls Lformat_done
    strb w5, [x2, #-1]!
    b Lformat_blank
Lformat_done:
    ret

// x0 = address, x1 = how many bytes. Writes all of them. Result in w0: 0, or 1 if it failed.
write_all:
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov x19, x0
    mov x20, x1
Lwrite_next:
    cbz x20, Lwrite_good
    mov w0, #1
    mov x1, x19
    mov x2, x20
    callc write
    cmp x0, #0
    b.le Lwrite_bad
    add x19, x19, x0
    sub x20, x20, x0
    b Lwrite_next
Lwrite_good:
    mov w0, #0
    b Lwrite_end
Lwrite_bad:
    address x0, output_name
    callc perror
    mov w0, #1
Lwrite_end:
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret

constants
total_name:
    .asciz "total"
input_name:
    .asciz "tally: the input"
output_name:
    .asciz "tally: the output"
blank:
    .ascii " "
newline:
    .ascii "\n"

    .bss                        // memory that starts as 0 and takes no room in the file
    .p2align 4
buffer:
    .skip BUFFER
```
:::

:::solution tally.x86.S
```asm
// tally.x86.S - count lines, words and bytes: tally [FILE...]
#include "asm.h"

    .equ BUFFER, 65536          // read this much at a time
    // A set of counts is 32 bytes in memory:
    .equ LINES, 0
    .equ WORDS, 8
    .equ BYTES, 16
    .equ INSIDE, 24             // 1 if the last byte so far was part of a word

// edi = number of words on the command line, rsi = address of the list of them.
// Result in eax: 0 if all went well, 1 if something failed.
function main
    push rbx
    push rbp
    push r12
    push r13
    sub rsp, 72                 // [rsp]: counts of one file; [rsp + 32]: of all
    xor eax, eax
    mov [rsp + 32], rax
    mov [rsp + 40], rax
    mov [rsp + 48], rax
    mov [rsp + 56], rax
    mov r12d, edi               // r12 = how many words
    mov r13, rsi                // r13 = the list
    xor ebp, ebp                // ebp = the result
    mov ebx, 1                  // rbx = which word is next; word 0 is our own name
    cmp r12d, 1
    jg Lmain_file
    xor edi, edi                // no file names: count the input
    mov rsi, rsp
    call count_descriptor
    test eax, eax
    jnz Lmain_input_failed
    mov rdi, rsp
    xor esi, esi
    call print_counts
    or ebp, eax
    jmp Lmain_end
Lmain_input_failed:
    address rdi, input_name
    callc perror
    mov ebp, 1
    jmp Lmain_end

Lmain_file:
    cmp ebx, r12d
    jge Lmain_total
    mov rdi, [r13 + rbx*8]
    mov rsi, rsp
    call count_file
    test eax, eax
    jnz Lmain_failed
    mov rdi, rsp
    mov rsi, [r13 + rbx*8]
    call print_counts
    or ebp, eax
    lea rdi, [rsp + 32]         // add this file to the total
    mov rsi, rsp
    call add_counts
    jmp Lmain_more
Lmain_failed:
    mov rdi, [r13 + rbx*8]
    callc perror                // say why, and go on with the next file
    mov ebp, 1
Lmain_more:
    add ebx, 1
    jmp Lmain_file
Lmain_total:
    cmp r12d, 2
    jle Lmain_end               // a total only makes sense for two or more
    lea rdi, [rsp + 32]
    address rsi, total_name
    call print_counts
    or ebp, eax
Lmain_end:
    mov eax, ebp
    add rsp, 72
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

// rdi = file name, rsi = where to put the counts. Result in eax: 0, or 1 if it failed.
count_file:
    push rbx
    push r12
    sub rsp, 8
    mov rbx, rsi
    xor esi, esi                // 0 means: only for reading
    xor eax, eax
    callc open
    test eax, eax
    js Lfile_failed             // below zero: it didn't open
    mov r12d, eax               // r12 = the descriptor
    mov edi, eax
    mov rsi, rbx
    call count_descriptor
    mov ebx, eax
    test eax, eax
    jnz Lfile_end               // keep it open: close could hide the reason
    mov edi, r12d
    callc close
    jmp Lfile_end
Lfile_failed:
    mov ebx, 1
Lfile_end:
    mov eax, ebx
    add rsp, 8
    pop r12
    pop rbx
    ret

// edi = descriptor, rsi = where to put the counts. Result in eax: 0, or 1 if it failed.
count_descriptor:
    push rbx
    push r12
    sub rsp, 8
    mov ebx, edi
    mov r12, rsi
    xor eax, eax
    mov [r12], rax
    mov [r12 + 8], rax
    mov [r12 + 16], rax
    mov [r12 + 24], rax
Ldescriptor_next:
    mov edi, ebx
    address rsi, buffer
    mov edx, BUFFER
    callc read
    test rax, rax
    jle Ldescriptor_end         // 0 is the end, and -1 is an error
    mov rsi, rax
    address rdi, buffer
    mov rdx, r12
    call count_block
    jmp Ldescriptor_next
Ldescriptor_end:
    shr rax, 63                 // the sign: 1 for an error, 0 for the end
    add rsp, 8
    pop r12
    pop rbx
    ret

// rdi = address, rsi = how many bytes, rdx = the counts to add to.
count_block:
    mov r8, [rdx + LINES]       // r8 = lines
    mov r9, [rdx + WORDS]       // r9 = words
    add [rdx + BYTES], rsi
    mov r10, [rdx + INSIDE]
    xor r10d, 1                 // r10 = 1 if the byte before was blank
    movdqa xmm5, [rip + all_10]
    movdqa xmm6, [rip + all_32]
    movdqa xmm7, [rip + all_9]
    movdqa xmm4, [rip + all_4]
Lblock_next:
    sub rsi, 16
    jb Lblock_rest
    movdqu xmm0, [rdi]
    add rdi, 16
    movdqa xmm1, xmm0
    pcmpeqb xmm1, xmm5
    pmovmskb eax, xmm1
    popcnt eax, eax             // how many line breaks
    add r8, rax
    movdqa xmm1, xmm0
    pcmpeqb xmm1, xmm6          // spaces
    psubb xmm0, xmm7            // the bytes 9 to 13 are blank too: tab, line break ...
    movdqa xmm2, xmm0
    pminub xmm2, xmm4
    pcmpeqb xmm2, xmm0
    por xmm1, xmm2
    pmovmskb eax, xmm1          // eax = one bit for each byte: is it blank?
    lea ecx, [r10 + rax*2]      // the same, moved on by one byte
    mov r10d, eax
    shr r10d, 15                // the last one is for the next block
    not eax
    and eax, ecx                // blank before, and not blank now: a word starts
    movzx eax, ax
    popcnt eax, eax
    add r9, rax
    jmp Lblock_next
Lblock_rest:
    add rsi, 16
Lblock_one:
    test rsi, rsi
    jz Lblock_done
    movzx eax, byte ptr [rdi]
    add rdi, 1
    sub rsi, 1
    cmp eax, 10
    jne Lblock_same_line
    add r8, 1
Lblock_same_line:
    lea ecx, [rax - 9]
    cmp ecx, 4
    jbe Lblock_blank
    cmp eax, ' '
    je Lblock_blank
    add r9, r10                 // 1 if we were outside until now
    xor r10d, r10d
    jmp Lblock_one
Lblock_blank:
    mov r10d, 1
    jmp Lblock_one
Lblock_done:
    xor r10d, 1
    mov [rdx + LINES], r8
    mov [rdx + WORDS], r9
    mov [rdx + INSIDE], r10
    ret

// rdi = the counts to change, rsi = the counts to add.
add_counts:
    mov rax, [rsi + LINES]
    add [rdi + LINES], rax
    mov rax, [rsi + WORDS]
    add [rdi + WORDS], rax
    mov rax, [rsi + BYTES]
    add [rdi + BYTES], rax
    ret

// rdi = the counts, rsi = a name, or 0 for none. Result in eax: 0, or 1 if it failed.
print_counts:
    push rbx
    push r12
    sub rsp, 88                 // room for three numbers of 24 places
    mov rbx, rdi
    mov r12, rsi
    mov rdi, [rbx + LINES]
    mov rsi, rsp
    call format_number
    mov rdi, [rbx + WORDS]
    lea rsi, [rsp + 24]
    call format_number
    mov rdi, [rbx + BYTES]
    lea rsi, [rsp + 48]
    call format_number
    mov rdi, rsp
    mov esi, 72
    call write_all
    test eax, eax
    jnz Lprint_end
    test r12, r12
    jz Lprint_newline
    address rdi, blank
    mov esi, 1
    call write_all
    test eax, eax
    jnz Lprint_end
    mov rdi, r12
    callc strlen
    mov rdi, r12
    mov rsi, rax
    call write_all
    test eax, eax
    jnz Lprint_end
Lprint_newline:
    address rdi, newline
    mov esi, 1
    call write_all
Lprint_end:
    add rsp, 88
    pop r12
    pop rbx
    ret

// rdi = a number, rsi = where to put it: 24 places, blanks first.
format_number:
    lea r8, [rsi + 24]          // from the last digit to the first
    mov rax, rdi
    mov ecx, 10
Lformat_digit:
    xor edx, edx
    div rcx
    add edx, '0'                // the last digit
    sub r8, 1
    mov [r8], dl
    test rax, rax
    jnz Lformat_digit
Lformat_blank:
    cmp r8, rsi
    jbe Lformat_done
    sub r8, 1
    mov byte ptr [r8], ' '
    jmp Lformat_blank
Lformat_done:
    ret

// rdi = address, rsi = how many bytes. Writes all of them. Result in eax: 0, or 1 if it failed.
write_all:
    push rbx
    push r12
    sub rsp, 8
    mov rbx, rdi
    mov r12, rsi
Lwrite_next:
    test r12, r12
    jz Lwrite_good
    mov edi, 1
    mov rsi, rbx
    mov rdx, r12
    callc write
    test rax, rax
    jle Lwrite_bad
    add rbx, rax
    sub r12, rax
    jmp Lwrite_next
Lwrite_good:
    xor eax, eax
    jmp Lwrite_end
Lwrite_bad:
    address rdi, output_name
    callc perror
    mov eax, 1
Lwrite_end:
    add rsp, 8
    pop r12
    pop rbx
    ret

constants
    .p2align 4
all_10:
    .fill 16, 1, 10
all_32:
    .fill 16, 1, 32
all_9:
    .fill 16, 1, 9
all_4:
    .fill 16, 1, 4
total_name:
    .asciz "total"
input_name:
    .asciz "tally: the input"
output_name:
    .asciz "tally: the output"
blank:
    .ascii " "
newline:
    .ascii "\n"

    .bss                        // memory that starts as 0 and takes no room in the file
    .p2align 4
buffer:
    .skip BUFFER
```
:::

:::details The files around it: test.sh, Makefile
`test.sh`:

```bash
# test.sh - compare tally with wc on many texts: make test
export LC_ALL=C
dir=$(mktemp -d)
fail() { echo "FAIL $1"; exit 1; }
same() {    # both programs, with every run of blanks made one
    ./tally "$@" 2> /dev/null | tr -s ' ' | sed 's/^ //' > "$dir/got"
    wc "$@" 2> /dev/null | tr -s ' ' | sed 's/^ //' > "$dir/want"
    cmp -s "$dir/got" "$dir/want" || { diff "$dir/got" "$dir/want"; fail "$*"; }
}

printf '' > "$dir/empty"
printf 'one' > "$dir/no line break"
printf '  a  b\tc\n\n d \r\n' > "$dir/blanks"
awk 'BEGIN { for (i = 0; i < 20000; i++) printf "%s%s", substr("abcdefghijklmnopqrstuvwxyz", 1, i * 7 % 26), i % 9 ? " " : "\n" }' > "$dir/long"

for file in empty "no line break" blanks long; do same "$dir/$file"; done
same "$dir/empty" "$dir/long" "$dir/blanks"
same "$dir/long" "$dir/missing" "$dir/blanks"

# Every size from 0 to 40, so that a word is cut at every place of a block of 16.
n=0
while [ $n -le 40 ]; do
    head -c $n "$dir/long" > "$dir/part"
    same "$dir/part"
    n=$((n + 1))
done

# A slow input arrives in pieces, and a word may be cut in two.
got=$( (printf 'spa'; sleep 1; printf 'rk fire\n') | ./tally | tr -s ' ')
test "$got" = " 1 2 11" || fail "input in pieces: $got"

if ./tally "$dir/missing" 2> "$dir/error"; then fail "a missing file should end with an error"; fi
grep -q "missing" "$dir/error" || fail "no message about the missing file"
if ./tally "$dir" 2> /dev/null > /dev/null; then fail "a folder should end with an error"; fi
if [ -e /dev/full ]; then
    if ./tally "$dir/long" > /dev/full 2> /dev/null; then fail "a full disk should end with an error"; fi
fi
rm -r "$dir"
echo "all tests passed"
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

.PHONY: all test clean

all: tally

tally: tally.$(CPU).S asm.h
	$(CC) -g $< -o $@

test: tally
	sh test.sh

clean:
	rm -f tally
```
:::

> [!CHALLENGE]
> Pick one:
> - Add `-l`, `-w` and `-c`, which print only that count, in any combination.
> - Also count characters: in UTF-8, every byte that is **not** between 128 and 191 begins one. That's one more mask.
> - Print the longest line. For that, the note about the last block has to grow.

## Where to go from here

You can now read what the processor reads. You have written functions, loops, a sort, a checksum and a complete tool, you know what a compiler makes of your code, and you can find your way from a crash to its cause.

The next step is the other side: write the program that writes the assembly. A compiler turns text into the instructions you have learned here, and you have everything you need to build a small one.

## Quick reference

| Need | How |
|---|---|
| Name a number | `.equ WORDS, 8` |
| Memory that starts as 0 | `.bss`, a label, `.skip 65536` |
| Command line | `w0` = how many words, `x1` = address of their addresses |
| Number to text | divide by 10 again and again, write backwards |
| The byte before, for 16 lanes | `ext v4.16b, old.16b, new.16b, #15` |
| Where something begins | "true now" and "not true before" |

## Self-check

**Q1.** Why pass one address of a structure and not four numbers?

:::answer
A function can return only one value in `x0`, but it can fill in a whole structure. And when a fifth count is added, only the functions that use it change.
:::

**Q2.** Why does the test try every size from 0 to 40?

:::answer
The code has a part for whole blocks of 16 and a part for the rest. With sizes on both sides of 16 and 32, every length of the rest is tried, and words are cut at every place.
:::

**Q3.** Which part of this program would you write in assembly in real life?

:::answer
At most `count_block`, the 5% where nearly all the time is spent. Everything else would be shorter, safer and just as fast in a higher language. Knowing when **not** to use assembly is part of knowing it.
:::
