---
title: "AS10: rescue, find out why it crashed"
group: "Part 3: Fast and safe"
summary: Four broken functions, four typical symptoms. Read a crash, find the cause in the debugger, repair it, and see how compilers and systems protect programs.
---
## What you'll build

`rescue` runs four small functions. Each of them has one mistake. You find it, and repair it, until all four are healthy:

```text
$ ./rescue 1
Segmentation fault
$ ./rescue 2
Alarm clock
$ ./rescue 3
Segmentation fault
$ ./rescue 4
name "Rosalind", role "admin"
FAIL the role is still guest: got 0, want 1
FAIL the name was cut to fit: got 0, want 1
```

The last one doesn't crash. It is the most dangerous of the four.

## What you'll learn

- What the usual crash messages mean
- A method for finding the cause
- To read a crash that happens far away from its mistake
- What a buffer overflow is, and which protections exist against it

## Step 1: what a crash is

A program gets pieces of memory, each with rights: read, write, or run. When an instruction touches memory without the right to, the processor stops it and tells the kernel, and the kernel ends the program with a **signal**:

| Message | Signal | On a Mac, the debugger says | Usually it means |
|---|---|---|---|
| Segmentation fault | `SIGSEGV` | `EXC_BAD_ACCESS` | an address that isn't yours |
| Bus error | `SIGBUS` | `EXC_BAD_ACCESS` | a bad address, or `sp` isn't a multiple of 16 |
| Illegal instruction | `SIGILL` | `EXC_BAD_INSTRUCTION` | the program ran into data, or a trap |
| Trace/breakpoint trap | `SIGTRAP` | `EXC_BREAKPOINT` | a trap: a check failed on purpose |
| Abort | `SIGABRT` | `SIGABRT` | the program ended itself because something was wrong |
| Floating point exception | `SIGFPE` | `EXC_ARITHMETIC` | on x86-64: a whole number divided by 0 |

(ARM64 doesn't stop when you divide a whole number by 0. The result is 0.)

A crash is good news: the program stopped **near** the mistake. The bad ones go on with wrong values.

## Step 2: the method

1. **Make it happen again**, with the smallest input that does it.
2. **Where?** Run it in the debugger. It stops at the instruction that failed. `bt` shows who called it.
3. **What was it doing?** Read the instruction and the registers it uses. Which value can't be right?
4. **Where did that value come from?** Go back, line by line, until you find the first wrong one. That is the mistake.
5. **Repair it, and test it** with the input from step 1. Keep that test.

Build the project below with the broken file first, and take the patients one at a time.

## Step 3: patient 1

```text
$ lldb ./rescue
(lldb) run 1
* thread #1, stop reason = signal SIGSEGV
    frame #0: 0x00007f93648a0e94 rescue`last_number at rescue.arm64.S:7
   5   	function last_number
   6   	    sub x1, x1, #1
-> 7   	    ldr w0, [x1, x0, lsl #2]
   8   	    ret
(lldb) register read x0 x1
      x0 = 0x00004000007fbbb0
      x1 = 0x0000000000000004
(lldb) bt
  * frame #0: 0x00007f93648a0e94 rescue`last_number at rescue.arm64.S:7
    frame #1: 0x00007f93648a0abc rescue`patient1 at main.c:28:46
    frame #2: 0x00007f93648a0e24 rescue`main(argc=2, argv=0x00004000007fbd88) at main.c:62:43
```

The debugger shows the line that failed: a load. So its address is bad. Which of the two registers looks like an address, and which like an index?

:::hint
Learn to tell values by their looks. A long number that begins with `0x00004000...`, `0x00007f...` or, on a Mac, `0x000000016...` is an address. A small number is a count, an index, or a missing address.
:::

:::solution Patient 1
`x0` is the address and `x1` is the index, but the load multiplies `x0` by 4 and adds `x1`. The two are the wrong way round:

```asm
    ldr w0, [x0, x1, lsl #2]
```

On x86-64 it is the same mistake: `[rsi + rdi*4 - 4]` should be `[rdi + rsi*4 - 4]`.
:::

> [!TIP]
> If the bad address is 0, or a small number, then some address was missing: a function returned 0 for "I have none", and nobody checked. Those are the most common crashes of all.

## Step 4: patient 2

This one doesn't crash. It never ends, and only the alarm in `main.c` stops it after 5 seconds. Run it in the debugger, press Ctrl+C after a second, and step through one round with `si`:

```asm
// w0 = n. Result in w0: how many digits it has.
function count_digits
    mov w1, #10
    mov w2, #0
Ldigits_next:
    add w2, w2, #1
    udiv w0, w0, w1
    cbnz w1, Ldigits_next
    mov w0, w2
    ret
```

:::hint
Which register gets smaller in each round? Which one does the end of the loop look at?
:::

:::solution Patient 2
The loop ends when `w1` is 0. But `w1` is always 10. It has to look at `w0`, which is what's left of the number:

```asm
    cbnz w0, Ldigits_next
```

On x86-64, `test ecx, ecx` should be `test eax, eax`. If a loop doesn't end, find the register that its end depends on, and watch that one.
:::

## Step 5: patient 3

```text
(lldb) run 3
* thread #1, stop reason = signal SIGSEGV
    frame #0: 0x00004000007fbbd0
->  0x4000007fbbd0: .long  0x007fbbe0                ; unknown opcode
(lldb) register read x29 x30 pc sp
     x29 = 0x00007eff90320bb0  rescue`patient3 + 20 at main.c:39:5
     x30 = 0x00004000007fbbd0
      pc = 0x00004000007fbbd0
      sp = 0x00004000007fbbd0
(lldb) bt
  * frame #0: 0x00004000007fbbd0
```

No function name, no source, and no callers. `pc` is the register with the address of the current instruction, and it is the same as `sp`. The processor is trying to run the **stack** as if it were code.

How can that happen? `ret` jumps to `x30`, whatever is in it. So a function returned with the wrong value there. Look at the end of `sum_of_squares`, and compare it with its beginning:

```asm
// w0 = a, w1 = b. Result in x0: a * a + b * b.
function sum_of_squares
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov w19, w1
    bl square
    mov x20, x0
    mov w0, w19
    bl square
    add x0, x0, x20
    ldp x19, x20, [sp, #16]
    ldp x30, x29, [sp], #32
    ret
```

:::hint
The debugger even tells you where the right value is. Which register holds an address inside `patient3`?
:::

:::solution Patient 3
The last `ldp` has its registers in the wrong order. `x30` gets the old frame pointer, and `x29` gets the way back:

```asm
    ldp x29, x30, [sp], #32
```

On x86-64 the mistake is a missing `add rsp, 8` before the two `pop`s. Every value comes from 8 bytes too low, and `ret` takes the saved `rbx` for the way back.

When `pc` holds nonsense, suspect the way back: the frame was closed differently from how it was opened, or something overwrote it.
:::

## Step 6: patient 4

`copy_name` copies a name into a place with room for 8 bytes. In memory, the role of the account comes right after it:

```text
before   name: Ada\0....        role: guest\0..
after    name: Rosalind         role: admin\0..
```

The name was `Rosalindadmin`, 13 letters. The function never looks at the size, so the last five letters landed in the next field. A visitor typed a long name, and became an administrator.

This is a **buffer overflow**. No crash, no message: the program goes on, with a wrong value that somebody else chose. Bugs of this family have been behind many of the worst attacks since 1988.

```asm
// x0 = where to, x1 = its size (at least 1), x2 = a text. Cuts the text to fit.
function copy_name
Lcopy_next:
    ldrb w3, [x2], #1
    cbz w3, Lcopy_end
    strb w3, [x0], #1
    b Lcopy_next
Lcopy_end:
    strb wzr, [x0]
    ret
```

:::hint
`x1` holds the size, and nothing uses it. Leave one byte free for the 0 at the end.
:::

:::solution Patient 4
Count the room down, and stop while there is still one byte left:

```asm
// x0 = where to, x1 = its size (at least 1), x2 = a text. Cuts the text to fit.
function copy_name
Lcopy_next:
    subs x1, x1, #1
    b.eq Lcopy_end              // one byte of room left: that is for the 0
    ldrb w3, [x2], #1
    cbz w3, Lcopy_end
    strb w3, [x0], #1
    b Lcopy_next
Lcopy_end:
    strb wzr, [x0]
    ret
```

On x86-64:

```asm
// rdi = where to, rsi = its size (at least 1), rdx = a text. Cuts the text to fit.
function copy_name
Lcopy_next:
    sub rsi, 1
    jz Lcopy_end                // one byte of room left: that is for the 0
    movzx eax, byte ptr [rdx]
    add rdx, 1
    test eax, eax
    jz Lcopy_end
    mov [rdi], al
    add rdi, 1
    jmp Lcopy_next
Lcopy_end:
    mov byte ptr [rdi], 0
    ret
```

The rule for every function that writes: it must know how much room there is, and it must check before each write.
:::

## Step 7: the safety nets

People make mistakes, so compilers and systems add protections. None of them repairs the bug. They make it harder to misuse:

| Protection | What it does |
|---|---|
| Stack protector | The compiler puts a secret value, the **canary**, between the local data and the saved way back, and checks it before `ret`. If it changed, the program ends. |
| No running of data | The stack and the heap may be written but not run, and code may be run but not written. This is what stopped patient 3. |
| Random addresses (ASLR) | The program, its libraries and the stack are in a new place at each start, so an attacker can't know an address in advance. |
| Signed way back (PAC) | Newer ARM64 processors can sign the address in `x30` (`paciasp`) and check it before `ret` (`autiasp`). A changed one fails. |
| Marked jump targets (BTI, CET) | Jumps through a register may only land at places that are marked for it. |
| Sanitizers | `-fsanitize=address` checks every access in compiled code while you test. |

You can watch the first one. This C program copies its input without a check, and the compiler added a canary:

```text
$ cc -fstack-protector-strong name.c -o name
$ ./name Rosalindadminaaaaaaaa
*** stack smashing detected ***: terminated
```

(That's the message on Linux. A Mac just says "Abort trap".)

> [!NOTE]
> None of this would have saved patient 4. The role is inside the same structure as the name, so the canary was never touched. The check in the function is the only real repair. And your own assembly gets no canary and no sanitizer: the compiler doesn't change what you wrote.

## Practice

**1.** The debugger stops at `str w0, [x3]`, and `x3` is 0. Where do you look first?

:::answer
At whatever put a value in `x3`. Usually it came from a function that returned 0 for "failed", such as `malloc` without memory. The mistake is the missing check after that call, not the `str`.
:::

**2.** A program crashes at `ldp x29, x30, [sp], #48`, with "bus error". What might be wrong?

:::answer
`sp` isn't a multiple of 16. Look for an instruction before it that changed `sp` by something else, such as `sub sp, sp, #8`, or for a frame that was opened with one size and closed with another.
:::

**3.** Why is a crash better than a wrong answer?

:::answer
A crash is noticed right away, and it points to the place. A wrong answer may be saved, sent on and believed for months, and by then nobody knows where it came from.
:::

## Project solution

> [!PROJECT]
> Save the broken file as `rescue.arm64.S` or `rescue.x86.S`, and repair the four functions until `make test` passes. Use the debugger for each one, even if you see the mistake at once: the point is to know what it looks like.

:::details The broken file for ARM64
```asm
// broken.arm64.S - four functions, one mistake in each
#include "asm.h"

// x0 = address of 32-bit numbers, x1 = how many (at least 1). Result in w0: the last one.
function last_number
    sub x1, x1, #1
    ldr w0, [x1, x0, lsl #2]
    ret

// w0 = n. Result in w0: how many digits it has.
function count_digits
    mov w1, #10
    mov w2, #0
Ldigits_next:
    add w2, w2, #1
    udiv w0, w0, w1
    cbnz w1, Ldigits_next
    mov w0, w2
    ret

// w0 = n. Result in x0: n * n.
square:
    umull x0, w0, w0
    ret

// w0 = a, w1 = b. Result in x0: a * a + b * b.
function sum_of_squares
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov w19, w1
    bl square
    mov x20, x0
    mov w0, w19
    bl square
    add x0, x0, x20
    ldp x19, x20, [sp, #16]
    ldp x30, x29, [sp], #32
    ret

// x0 = where to, x1 = its size (at least 1), x2 = a text. Cuts the text to fit.
function copy_name
Lcopy_next:
    ldrb w3, [x2], #1
    cbz w3, Lcopy_end
    strb w3, [x0], #1
    b Lcopy_next
Lcopy_end:
    strb wzr, [x0]
    ret
```
:::

:::details The broken file for x86-64
```asm
// broken.x86.S - four functions, one mistake in each
#include "asm.h"

// rdi = address of 32-bit numbers, rsi = how many (at least 1). Result in eax: the last one.
function last_number
    mov eax, [rsi + rdi*4 - 4]
    ret

// edi = n. Result in eax: how many digits it has.
function count_digits
    mov eax, edi
    mov ecx, 10
    xor esi, esi
Ldigits_next:
    add esi, 1
    xor edx, edx
    div ecx
    test ecx, ecx
    jnz Ldigits_next
    mov eax, esi
    ret

// edi = n. Result in rax: n * n.
square:
    mov eax, edi
    imul rax, rax
    ret

// edi = a, esi = b. Result in rax: a * a + b * b.
function sum_of_squares
    push rbx
    push r12
    sub rsp, 8
    mov ebx, esi
    call square
    mov r12, rax
    mov edi, ebx
    call square
    add rax, r12
    pop r12
    pop rbx
    ret

// rdi = where to, rsi = its size (at least 1), rdx = a text. Cuts the text to fit.
function copy_name
Lcopy_next:
    movzx eax, byte ptr [rdx]
    add rdx, 1
    test eax, eax
    jz Lcopy_end
    mov [rdi], al
    add rdi, 1
    jmp Lcopy_next
Lcopy_end:
    mov byte ptr [rdi], 0
    ret
```
:::

:::details The files around it: main.c, Makefile
`main.c`:

```c
// main.c - runs one of the four patients, or tests all of them
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int32_t last_number(const int32_t *numbers, size_t count);  // count is at least 1
uint32_t count_digits(uint32_t n);
uint64_t sum_of_squares(uint32_t a, uint32_t b);
void copy_name(char *to, size_t size, const char *from);    // size is at least 1

struct account {
    char name[8];
    char role[8];
};

static int failed;

static void check(const char *what, unsigned long long got, unsigned long long want) {
    if (got != want) {
        printf("FAIL %s: got %llu, want %llu\n", what, got, want);
        failed = 1;
    }
}

static void patient1(void) {
    const int32_t numbers[] = {3, 1, 4, 1, 5};
    check("last_number", (unsigned long long)last_number(numbers, 5), 5);
    check("last_number of one", (unsigned long long)last_number(numbers, 1), 3);
}

static void patient2(void) {
    check("count_digits(0)", count_digits(0), 1);
    check("count_digits(907)", count_digits(907), 3);
    check("count_digits(4294967295)", count_digits(4294967295u), 10);
}

static void patient3(void) {
    check("sum_of_squares(3, 4)", sum_of_squares(3, 4), 25);
    check("sum_of_squares(100000, 1)", sum_of_squares(100000, 1), 10000000001);
}

static void patient4(void) {
    struct account a = {"", "guest"};
    copy_name(a.name, sizeof a.name, "Ada");
    check("a short name", strcmp(a.name, "Ada") == 0, 1);
    copy_name(a.name, sizeof a.name, "Rosalindadmin");
    printf("name \"%.8s\", role \"%.8s\"\n", a.name, a.role);
    check("the role is still guest", strcmp(a.role, "guest") == 0, 1);
    check("the name was cut to fit", strcmp(a.name, "Rosalin") == 0, 1);
}

int main(int argc, char **argv) {
    static void (*const patients[])(void) = {patient1, patient2, patient3, patient4};
    if (argc != 2) {
        fprintf(stderr, "usage: rescue 1 | 2 | 3 | 4 | test\n");
        return 2;
    }
    alarm(5);   // nothing here takes 5 seconds, so end a loop that never stops
    int all = strcmp(argv[1], "test") == 0;
    for (int i = 0; i < 4; i++)
        if (all || argv[1][0] == '1' + i) patients[i]();
    if (!failed) puts(all ? "all tests passed" : "healthy");
    return failed;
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

all: rescue

rescue: main.c rescue.$(CPU).S asm.h
	$(CC) $(CFLAGS) main.c rescue.$(CPU).S -o $@

test: rescue
	$(RUN) ./rescue test

clean:
	rm -f rescue
```
:::

:::solution All four repaired, ARM64
```asm
// rescue.arm64.S - the four patients, healthy again
#include "asm.h"

// x0 = address of 32-bit numbers, x1 = how many (at least 1). Result in w0: the last one.
function last_number
    sub x1, x1, #1
    ldr w0, [x0, x1, lsl #2]
    ret

// w0 = n. Result in w0: how many digits it has.
function count_digits
    mov w1, #10
    mov w2, #0
Ldigits_next:
    add w2, w2, #1
    udiv w0, w0, w1
    cbnz w0, Ldigits_next
    mov w0, w2
    ret

// w0 = n. Result in x0: n * n.
square:
    umull x0, w0, w0
    ret

// w0 = a, w1 = b. Result in x0: a * a + b * b.
function sum_of_squares
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov w19, w1
    bl square
    mov x20, x0
    mov w0, w19
    bl square
    add x0, x0, x20
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret

// x0 = where to, x1 = its size (at least 1), x2 = a text. Cuts the text to fit.
function copy_name
Lcopy_next:
    subs x1, x1, #1
    b.eq Lcopy_end              // one byte of room left: that is for the 0
    ldrb w3, [x2], #1
    cbz w3, Lcopy_end
    strb w3, [x0], #1
    b Lcopy_next
Lcopy_end:
    strb wzr, [x0]
    ret
```
:::

:::solution All four repaired, x86-64
```asm
// rescue.x86.S - the four patients, healthy again
#include "asm.h"

// rdi = address of 32-bit numbers, rsi = how many (at least 1). Result in eax: the last one.
function last_number
    mov eax, [rdi + rsi*4 - 4]
    ret

// edi = n. Result in eax: how many digits it has.
function count_digits
    mov eax, edi
    mov ecx, 10
    xor esi, esi
Ldigits_next:
    add esi, 1
    xor edx, edx
    div ecx
    test eax, eax
    jnz Ldigits_next
    mov eax, esi
    ret

// edi = n. Result in rax: n * n.
square:
    mov eax, edi
    imul rax, rax
    ret

// edi = a, esi = b. Result in rax: a * a + b * b.
function sum_of_squares
    push rbx
    push r12
    sub rsp, 8
    mov ebx, esi
    call square
    mov r12, rax
    mov edi, ebx
    call square
    add rax, r12
    add rsp, 8
    pop r12
    pop rbx
    ret

// rdi = where to, rsi = its size (at least 1), rdx = a text. Cuts the text to fit.
function copy_name
Lcopy_next:
    sub rsi, 1
    jz Lcopy_end                // one byte of room left: that is for the 0
    movzx eax, byte ptr [rdx]
    add rdx, 1
    test eax, eax
    jz Lcopy_end
    mov [rdi], al
    add rdi, 1
    jmp Lcopy_next
Lcopy_end:
    mov byte ptr [rdi], 0
    ret
```
:::

> [!CHALLENGE]
> Break one of your own functions from an earlier lesson on purpose, in a way that doesn't crash at once. Wait a week, and then find it with the method from step 2. Or trade broken functions with a friend.

## Quick reference

| You see | Look for |
|---|---|
| a bad address of 0, or a small number | an address that was never set, or a failed call |
| a bad address a little past a list | a loop that runs too far |
| `pc` in the stack, or 0, and an empty `bt` | an overwritten or badly restored way back |
| "bus error" near `sp` on ARM64 | `sp` isn't a multiple of 16 |
| the same place, but very many frames in `bt` | a recursion without an end |
| no crash, wrong value | a watchpoint: `watchpoint set expression -- address` stops when it changes |
| it only happens sometimes | memory or a register that was never set |

## Self-check

**Q1.** The crash is in `strlen`, which is part of the C library. Is the library broken?

:::answer
Almost never. It was given a bad address or a text without an end. Go up in `bt` to the first function that is yours, and look at what it passed.
:::

**Q2.** Why didn't patient 4 crash?

:::answer
The bytes after `name` belong to the program, which may write there. The processor checks whole pieces of memory, and it knows nothing about fields.
:::

**Q3.** What does a canary protect, and what doesn't it?

:::answer
It protects the saved way back from an overflow of local data in the same function, because the overflow has to run over the canary first. It doesn't protect neighbors inside the same structure, data on the heap, or code without a canary.
:::
