---
title: "AS5: shout, talk to the system"
group: "Part 2: Working with others"
summary: Write a whole command-line tool in assembly that reads, changes and writes data of any size, handles every error, and see what a system call is.
---
## What you'll build

`shout` copies its input to its output in capitals. It works in a pipe, on files of any size, and it says what went wrong when something does:

```text
$ printf 'one spark\n' | ./shout
ONE SPARK
$ ls | ./shout | head -3
MAKEFILE
ASM.H
RAW.ARM64.S
$ ./shout < .
shout: can't read: Is a directory
```

(The last line tries to read a folder, which can't be read as if it were a file.)

This time there is no C file. The whole program is yours.

## What you'll learn

- What a system call is
- Reading and writing with `read` and `write`
- A buffer on the stack
- Why `write` may write less than you asked, and what to do
- Ending with the right result, so that other programs can trust yours

## Step 1: asking the system

A program can't touch the disk, the screen or the network. Only the **kernel**, the core of the operating system, can. A program asks for it with a **system call**: it puts a number for the wish and its inputs in registers, and carries out one special instruction (`svc` on ARM64, `syscall` on x86-64). The processor switches to the kernel, the kernel checks the wish and does it, and the program goes on.

Normally you call a small function in the C library, such as `read` or `write`, and it does those steps for you. On a Mac that is also the rule: the numbers of the system calls are private and may change with every version, so programs always go through the library. `shout` does that, and works on both systems. Step 6 shows the bare instruction on Linux.

## Step 2: read and write

An open file has a small number, its **file descriptor**. Three are open from the start: 0 is the input, 1 is the output, and 2 is for error messages.

| Function | Inputs | Result |
|---|---|---|
| `read` | descriptor, address, most bytes to read | how many bytes arrived, 0 at the end, -1 for an error |
| `write` | descriptor, address, how many bytes | how many bytes were written, or -1 for an error |

The bytes go to memory that you provide, a **buffer**. `shout` takes 4096 bytes of the stack for it. The plan:

```text
repeat:
    read up to 4096 bytes from the input into the buffer
    0 bytes: finished, end with 0
    an error: say so, end with 1
    change the bytes that arrived to capitals
    write all of them; if that fails, say so and end with 1
```

## Step 3: the main loop

```asm
function main
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    sub sp, sp, #4096           // a buffer of 4096 bytes on the stack
Lmain_next:
    mov w0, #0                  // 0 is the input
    mov x1, sp                  // where to put the bytes
    mov x2, #4096               // at most this many
    callc read
    cmp x0, #0
    b.eq Lmain_good             // 0 bytes: the end of the input
    b.lt Lmain_read_failed      // -1: something went wrong
    mov x19, x0                 // x19 = how many bytes arrived
    mov x0, sp
    mov x1, x19
    bl upcase_bytes
    mov x0, sp
    mov x1, x19
    bl write_all
    cbnz w0, Lmain_write_failed
    b Lmain_next
Lmain_read_failed:
    address x0, read_failed
    b Lmain_bad
Lmain_write_failed:
    address x0, write_failed
Lmain_bad:
    callc perror                // prints our text and the reason
    mov w0, #1
    b Lmain_end
Lmain_good:
    mov w0, #0
Lmain_end:
    add sp, sp, #4096
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret
```

- `sub sp, sp, #4096` makes room for the buffer below the frame, and `add sp, sp, #4096` gives it back. In between, `sp` is the buffer's address.
- One `cmp` serves two branches: `b.eq` for the end, `b.lt` for an error. The result is signed, because -1 means something.
- `x19` keeps the number of bytes. The buffer is full only when there is a lot of input, so always use the number that arrived, and not 4096.
- `perror` prints your text, a colon, and the system's reason for the last error. It writes to descriptor 2, so the message doesn't end up in the output file.

:::details The same for x86-64
`test rax, rax` followed by `js` ("jump if sign") catches a negative number:

```asm
function main
    push rbx
    sub rsp, 4096               // a buffer of 4096 bytes on the stack
Lmain_next:
    xor edi, edi                // 0 is the input
    mov rsi, rsp                // where to put the bytes
    mov edx, 4096               // at most this many
    callc read
    test rax, rax
    jz Lmain_good               // 0 bytes: the end of the input
    js Lmain_read_failed        // -1: something went wrong
    mov rbx, rax                // rbx = how many bytes arrived
    mov rdi, rsp
    mov rsi, rbx
    call upcase_bytes
    mov rdi, rsp
    mov rsi, rbx
    call write_all
    test eax, eax
    jnz Lmain_write_failed
    jmp Lmain_next
Lmain_read_failed:
    address rdi, read_failed
    jmp Lmain_bad
Lmain_write_failed:
    address rdi, write_failed
Lmain_bad:
    callc perror                // prints our text and the reason
    mov eax, 1
    jmp Lmain_end
Lmain_good:
    xor eax, eax
Lmain_end:
    add rsp, 4096
    pop rbx
    ret
```
:::

> [!PITFALL]
> The buffer isn't a text with a 0 at its end. It is a number of bytes, and any of them may be 0. That is why this version of `upcase` takes a length, unlike the one in AS3.

## Step 4: write all of it

`write` may write **less** than you asked: the reader of a pipe is slow, a disk fills up, a signal arrives. That is not an error. The result says how much it took, and the rest is still your job:

```asm
// x0 = address, x1 = how many bytes. Writes all of them to the output.
// Result in w0: 0 if all went well, 1 if not.
write_all:
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov x19, x0                 // x19 = what is still to be written
    mov x20, x1                 // x20 = how much of it
Lwrite_next:
    cbz x20, Lwrite_good
    mov w0, #1                  // 1 is the output
    mov x1, x19
    mov x2, x20
    callc write
    cmp x0, #0
    b.le Lwrite_bad
    add x19, x19, x0            // it may have taken only a part: go on after that
    sub x20, x20, x0
    b Lwrite_next
Lwrite_good:
    mov w0, #0
    b Lwrite_end
Lwrite_bad:
    mov w0, #1
Lwrite_end:
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret
```

Many programs forget this. They work in every test, and lose data once a month.

This function has no `function` line, only a label. Nobody outside this file needs it, so it isn't made visible to other files. That's why it is called with plain `bl write_all`.

:::details The same for x86-64
```asm
// rdi = address, rsi = how many bytes. Writes all of them to the output.
// Result in eax: 0 if all went well, 1 if not.
write_all:
    push rbx
    push r12
    sub rsp, 8                  // lines up the stack
    mov rbx, rdi                // rbx = what is still to be written
    mov r12, rsi                // r12 = how much of it
Lwrite_next:
    test r12, r12
    jz Lwrite_good
    mov edi, 1                  // 1 is the output
    mov rsi, rbx
    mov rdx, r12
    callc write
    test rax, rax
    jle Lwrite_bad
    add rbx, rax                // it may have taken only a part: go on after that
    sub r12, rax
    jmp Lwrite_next
Lwrite_good:
    xor eax, eax
    jmp Lwrite_end
Lwrite_bad:
    mov eax, 1
Lwrite_end:
    add rsp, 8
    pop r12
    pop rbx
    ret
```
:::

## Step 5: the result matters

Other programs look at the number yours ends with. 0 means it worked. Anything else means it didn't, and then a script can stop, or `make` can refuse to go on:

```bash
./shout < notes.txt > loud.txt && echo saved
```

If `shout` ended with 0 after a failed write, this would say "saved" over a broken file. On Linux you can try it: `/dev/full` is a device that acts like a full disk.

```text
$ echo hi | ./shout > /dev/full
shout: can't write: No space left on device
$ echo $?
1
```

## Step 6: without any library (Linux)

This program uses no library at all. It starts at `_start`, the real first instruction of a program, and makes two system calls: number 64 is `write` and number 93 is `exit`.

> [!NOTE]
> This step is for Linux only. On a Mac, read along: Apple's linker won't build it like this, and the numbers are different. If you want to run it there, use a Linux container or a virtual machine.

```asm
// raw.arm64.S - Linux only: no C library, only system calls
    .text
    .globl _start
_start:
    mov x0, #1                  // to the output
    adrp x1, message
    add x1, x1, :lo12:message
    mov x2, #message_size
    mov x8, #64                 // system call 64: write
    svc #0
    mov x0, #0                  // the result of the program
    mov x8, #93                 // system call 93: exit
    svc #0

    .section .rodata
message:
    .ascii "No library was used.\n"
    .equ message_size, . - message
```

:::details The same for x86-64
The numbers differ between processors: `write` is 1 and `exit` is 60.

```asm
// raw.x86.S - Linux only: no C library, only system calls
    .intel_syntax noprefix
    .text
    .globl _start
_start:
    mov edi, 1                  // to the output
    lea rsi, [rip + message]
    mov edx, offset message_size
    mov eax, 1                  // system call 1: write
    syscall
    xor edi, edi                // the result of the program
    mov eax, 60                 // system call 60: exit
    syscall

    .section .rodata
message:
    .ascii "No library was used.\n"
    .equ message_size, . - message
```
:::

```text
$ make raw
$ ./raw
No library was used.
$ strace -c ./raw        # strace shows the system calls of a program
```

There is no `ret` at the end, because nobody called `_start`. A program that forgets to `exit` runs on into whatever bytes come next. A failed system call returns a small negative number, such as -9 for a bad descriptor. The library turns that into the -1 you know, and keeps the reason for `perror`.

> [!TIP]
> `strace` on Linux (and `dtruss` on a Mac, which needs special permission) shows every system call that a program makes. It is one of the best tools for finding out what an unknown program does: which files it opens, and which addresses it connects to.

## Practice

**1.** Run `strace ./shout < shout.arm64.S > /dev/null` on Linux and look at the last lines. How many bytes does each `read` get?

:::answer
4096 each, until the last piece, which is smaller. Then comes one more `read` with the result 0: that is how the program learns that the file has ended.
:::

**2.** Make a version that writes everything in small letters. What changes?

:::solution
Only the range check and the sum in `upcase_bytes`:

```asm
    sub w3, w2, #'A'
    cmp w3, #25
    b.hi Lup_skip
    add w2, w2, #32
```

(On x86-64: `lea ecx, [rax - 'A']` and `add byte ptr [rdi], 32`.)
:::

**3.** Why not read one byte at a time? It would need no buffer.

:::answer
Because of the cost. Every `read` is a trip into the kernel and back, and that takes hundreds of times longer than changing one letter. With 4096 bytes for each trip, the trips hardly matter any more. This is why files are read in blocks everywhere.
:::

## Project solution

> [!PROJECT]
> Write `shout` so that `make test` passes. The tests check a short text, no input at all, 3000 lines against `tr a-z A-Z`, a folder as input, and on Linux a full disk.

:::solution shout.arm64.S
```asm
// shout.arm64.S - copy the input to the output in capitals
#include "asm.h"

// main has no inputs here. Result in w0: 0 if all went well, 1 if not.
function main
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    sub sp, sp, #4096           // a buffer of 4096 bytes on the stack
Lmain_next:
    mov w0, #0                  // 0 is the input
    mov x1, sp                  // where to put the bytes
    mov x2, #4096               // at most this many
    callc read
    cmp x0, #0
    b.eq Lmain_good             // 0 bytes: the end of the input
    b.lt Lmain_read_failed      // -1: something went wrong
    mov x19, x0                 // x19 = how many bytes arrived
    mov x0, sp
    mov x1, x19
    bl upcase_bytes
    mov x0, sp
    mov x1, x19
    bl write_all
    cbnz w0, Lmain_write_failed
    b Lmain_next
Lmain_read_failed:
    address x0, read_failed
    b Lmain_bad
Lmain_write_failed:
    address x0, write_failed
Lmain_bad:
    callc perror                // prints our text and the reason
    mov w0, #1
    b Lmain_end
Lmain_good:
    mov w0, #0
Lmain_end:
    add sp, sp, #4096
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret

// x0 = address, x1 = how many bytes. Writes all of them to the output.
// Result in w0: 0 if all went well, 1 if not.
write_all:
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov x19, x0                 // x19 = what is still to be written
    mov x20, x1                 // x20 = how much of it
Lwrite_next:
    cbz x20, Lwrite_good
    mov w0, #1                  // 1 is the output
    mov x1, x19
    mov x2, x20
    callc write
    cmp x0, #0
    b.le Lwrite_bad
    add x19, x19, x0            // it may have taken only a part: go on after that
    sub x20, x20, x0
    b Lwrite_next
Lwrite_good:
    mov w0, #0
    b Lwrite_end
Lwrite_bad:
    mov w0, #1
Lwrite_end:
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret

// x0 = address, x1 = how many bytes. Changes a-z to A-Z in place.
upcase_bytes:
    add x1, x0, x1              // x1 = just past the last byte
Lup_next:
    cmp x0, x1
    b.hs Lup_done
    ldrb w2, [x0]
    sub w3, w2, #'a'
    cmp w3, #25
    b.hi Lup_skip
    sub w2, w2, #32
    strb w2, [x0]
Lup_skip:
    add x0, x0, #1
    b Lup_next
Lup_done:
    ret

constants
read_failed:
    .asciz "shout: can't read"
write_failed:
    .asciz "shout: can't write"
```
:::

:::solution shout.x86.S
```asm
// shout.x86.S - copy the input to the output in capitals
#include "asm.h"

// main has no inputs here. Result in eax: 0 if all went well, 1 if not.
function main
    push rbx
    sub rsp, 4096               // a buffer of 4096 bytes on the stack
Lmain_next:
    xor edi, edi                // 0 is the input
    mov rsi, rsp                // where to put the bytes
    mov edx, 4096               // at most this many
    callc read
    test rax, rax
    jz Lmain_good               // 0 bytes: the end of the input
    js Lmain_read_failed        // -1: something went wrong
    mov rbx, rax                // rbx = how many bytes arrived
    mov rdi, rsp
    mov rsi, rbx
    call upcase_bytes
    mov rdi, rsp
    mov rsi, rbx
    call write_all
    test eax, eax
    jnz Lmain_write_failed
    jmp Lmain_next
Lmain_read_failed:
    address rdi, read_failed
    jmp Lmain_bad
Lmain_write_failed:
    address rdi, write_failed
Lmain_bad:
    callc perror                // prints our text and the reason
    mov eax, 1
    jmp Lmain_end
Lmain_good:
    xor eax, eax
Lmain_end:
    add rsp, 4096
    pop rbx
    ret

// rdi = address, rsi = how many bytes. Writes all of them to the output.
// Result in eax: 0 if all went well, 1 if not.
write_all:
    push rbx
    push r12
    sub rsp, 8                  // lines up the stack
    mov rbx, rdi                // rbx = what is still to be written
    mov r12, rsi                // r12 = how much of it
Lwrite_next:
    test r12, r12
    jz Lwrite_good
    mov edi, 1                  // 1 is the output
    mov rsi, rbx
    mov rdx, r12
    callc write
    test rax, rax
    jle Lwrite_bad
    add rbx, rax                // it may have taken only a part: go on after that
    sub r12, rax
    jmp Lwrite_next
Lwrite_good:
    xor eax, eax
    jmp Lwrite_end
Lwrite_bad:
    mov eax, 1
Lwrite_end:
    add rsp, 8
    pop r12
    pop rbx
    ret

// rdi = address, rsi = how many bytes. Changes a-z to A-Z in place.
upcase_bytes:
    add rsi, rdi                // rsi = just past the last byte
Lup_next:
    cmp rdi, rsi
    jae Lup_done
    movzx eax, byte ptr [rdi]
    lea ecx, [rax - 'a']
    cmp ecx, 25
    ja Lup_skip
    sub byte ptr [rdi], 32
Lup_skip:
    add rdi, 1
    jmp Lup_next
Lup_done:
    ret

constants
read_failed:
    .asciz "shout: can't read"
write_failed:
    .asciz "shout: can't write"
```
:::

:::details The files around it: test.sh, Makefile
`test.sh`:

```bash
# test.sh - run with: make test
fail() { echo "FAIL $1"; exit 1; }

test "$(printf 'Spark 42, ember!' | ./shout)" = "SPARK 42, EMBER!" || fail "a short text"
test "$(printf '' | ./shout | wc -c | tr -d ' ')" = 0 || fail "an empty input"

# More than the buffer holds: every byte must arrive, in capitals.
dir=$(mktemp -d)
i=0
while [ $i -lt 3000 ]; do echo "line $i of a long text"; i=$((i + 1)); done > "$dir/long"
./shout < "$dir/long" > "$dir/got" || fail "a long text ended with an error"
tr a-z A-Z < "$dir/long" > "$dir/want"
cmp "$dir/got" "$dir/want" || fail "a long text"

# A folder can't be read, so this must end with 1 and say why.
if ./shout < "$dir" 2> "$dir/error"; then fail "reading a folder should end with an error"; fi
grep -q "can't read" "$dir/error" || fail "no message about the read error"

# Linux has a device that is always full.
if [ -e /dev/full ]; then
    if ./shout < "$dir/long" > /dev/full 2> "$dir/error"; then fail "a full disk should end with an error"; fi
    grep -q "can't write" "$dir/error" || fail "no message about the write error"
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

all: shout

shout: shout.$(CPU).S asm.h
	$(CC) -g $< -o $@

# Linux only
raw: raw.$(CPU).S
	$(CC) -g -nostdlib -static $< -o $@

test: shout
	sh test.sh

clean:
	rm -f shout raw
```
:::

> [!CHALLENGE]
> A `main` gets two inputs: the number of words on the command line in `w0`, and the address of a list of their addresses in `x1`. Use them: if there is a file name, `open` it (inputs: the name, and 0 for reading; -1 means it failed) and read from the number it gives you instead of 0.

## Quick reference

| Need | Use |
|---|---|
| Input, output, errors | descriptors 0, 1, 2 |
| Read a piece | `read(descriptor, address, size)`: count, 0 at the end, -1 for an error |
| Write everything | call `write` in a loop, until nothing is left |
| Say why it failed | `perror(text)` right after the failure |
| Room on the stack | `sub sp, sp, #4096` ... `add sp, sp, #4096` |
| System call, ARM64 Linux | number in `x8`, inputs in `x0` to `x5`, `svc #0` |
| System call, x86-64 Linux | number in `rax`, inputs in `rdi rsi rdx r10 r8 r9`, `syscall` |

## Self-check

**Q1.** `read` returns 100, although you asked for 4096. Is that the end of the file?

:::answer
No. It only means that 100 bytes were there just now, as often happens with pipes and keyboards. The end is a result of 0.
:::

**Q2.** Why must a program use the number `write` returns?

:::answer
Because it may have written only a part. The loop moves its address on by that number, and tries again with the rest.
:::

**Q3.** What is the difference between a function call and a system call?

:::answer
A function call jumps to other code in the same program, with the same rights. A system call switches the processor to the kernel, which has all rights, checks the request, and does what the program may not do itself.
:::
