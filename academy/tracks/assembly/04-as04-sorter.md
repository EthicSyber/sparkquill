---
title: "AS4: sorter, functions that call functions"
group: "Part 2: Working with others"
summary: Learn the stack, which registers survive a call, recursion, and calling a function whose address you were given. Sort a list in any order the caller asks for.
---
## What you'll build

`sorter` puts a list in order, prints a line with `printf`, and works out a factorial with a function that calls itself:

```text
$ ./sorter
300 120 45 7 
Ember has 300 points
20! = 2432902008176640000
```

## What you'll learn

- What the stack is, and how to take room on it and give it back
- Which registers a call may change, and which it must leave alone
- Recursion: a function that calls itself
- Calling a function through its address
- Why `printf` is different on a Mac

## Step 1: the problem with two calls

`bl` ("branch with link") calls a function. It writes the address of the next instruction to `x30`, and `ret` jumps back to it. There is only one `x30`. If `main` calls `sort` and `sort` calls something else, the second call overwrites the way back to `main`.

So a function that calls another one must first put `x30` somewhere safe. That place is the stack.

## Step 2: the stack

The **stack** is a piece of memory that every program gets for notes like this. The register `sp`, the **stack pointer**, holds the address of its top. The stack grows **downwards**: to take 32 bytes you subtract 32 from `sp`, and to give them back you add 32.

```text
higher addresses   | the caller's notes       |
                   +--------------------------+  <- sp when the function starts
                   | 8 bytes free             |  sp + 24
                   | saved x19                |  sp + 16
                   | saved x30 (the way back) |  sp + 8
                   | saved x29                |  sp + 0
lower addresses    +--------------------------+  <- sp after taking 32 bytes
```

The part that belongs to one call is its **stack frame**. Two lines open one and close it again:

```asm
    stp x29, x30, [sp, #-32]!   // take 32 bytes, then store two registers there
    ...
    ldp x29, x30, [sp], #32     // load them back, then give up the 32 bytes
```

`stp` and `ldp` store and load a **pair**. The `!` means that `sp` itself is changed before the store. Without `!`, and with the number after the brackets, it changes afterwards.

`x29` is the **frame pointer**. Each frame keeps the `x29` of the one before it, so they form a chain that a debugger can follow. On a Mac, `x29` must always point to a valid frame, so save it and set it with `mov x29, sp`.

> [!PITFALL]
> On ARM64, `sp` must be a multiple of 16 whenever you use it to reach memory. Take 32 bytes when you need 24. If not, the program ends with a "bus error".

:::details The same for x86-64
`call` pushes the way back on the stack by itself, and `ret` takes it off, so a second call doesn't overwrite it. `push rbx` takes 8 bytes and stores `rbx`, and `pop rbx` loads it back.

The rule about 16 is this: at the moment of a `call`, `rsp` must be a multiple of 16. Your caller obeyed that, and then its `call` pushed 8 bytes. So after an **odd** number of pushes, you are lined up again. If you don't need an odd number, add `sub rsp, 8`.
:::

## Step 3: who saves what

A function has to be able to use registers, and its caller has values in them. The agreement splits them:

| | ARM64 | x86-64 |
|---|---|---|
| A call may change these | `x0` to `x17` | `rax` `rcx` `rdx` `rsi` `rdi` `r8` to `r11` |
| A call leaves these as they were | `x19` to `x28`, `x29`, `sp` | `rbx` `rbp` `r12` to `r15`, `rsp` |

(`x18` belongs to the system on a Mac. Never use it.)

So if a value has to survive a call, put it in a register from the second row. But that row has a price: you must save the old value first and put it back before you return, because your own caller relies on it too.

> [!PITFALL]
> A value in `x1` often survives a call by luck, because that function didn't happen to need `x1`. Then the library is updated, and your program breaks. After every call, treat the first row as garbage.

## Step 4: a function that calls itself

The **factorial** of 5 is 5 × 4 × 3 × 2 × 1. Another way to say that: 5 times the factorial of 4. A function can use itself for the smaller problem, as long as there is a smallest one that it answers directly:

```asm
// x0 = n. Result in x0: n * (n - 1) * ... * 1. Calls itself.
function factorial
    cmp x0, #1
    b.hi Lfact_more
    mov x0, #1                  // 0! and 1! are 1
    ret
Lfact_more:
    stp x29, x30, [sp, #-32]!   // take 32 bytes; save x29 and the way back
    mov x29, sp
    str x19, [sp, #16]          // x19 belongs to our caller: save it
    mov x19, x0                 // n must survive the call
    sub x0, x0, #1
    callc factorial             // x0 = factorial(n - 1)
    mul x0, x0, x19
    ldr x19, [sp, #16]
    ldp x29, x30, [sp], #32     // put everything back; give up the 32 bytes
    ret
```

`x19` keeps `n` while the inner call runs. The inner call wants `x19` for its own `n`, so it saves ours first and puts it back. Every call has its own frame, with its own copy.

:::details The same for x86-64
```asm
// rdi = n. Result in rax: n * (n - 1) * ... * 1. Calls itself.
function factorial
    cmp rdi, 1
    ja Lfact_more
    mov eax, 1                  // 0! and 1! are 1
    ret
Lfact_more:
    push rbx                    // rbx belongs to our caller: save it
    mov rbx, rdi                // n must survive the call
    sub rdi, 1
    callc factorial             // rax = factorial(n - 1)
    imul rax, rbx
    pop rbx
    ret
```
:::

Stop in `factorial` three calls deep, and ask the debugger how it got there with `bt` (backtrace):

```text
$ lldb ./sorter
(lldb) b factorial
(lldb) run
(lldb) c
(lldb) c
(lldb) bt
  * frame #0: 0x00007fe108430ed4 sorter`factorial at sorter.arm64.S:7
    frame #1: 0x00007fe108430ef8 sorter`Lfact_more at sorter.arm64.S:16
    frame #2: 0x00007fe108430ef8 sorter`Lfact_more at sorter.arm64.S:16
    frame #3: 0x00007fe108430e7c sorter`main(argc=1, argv=0x00004000007fbda8) at main.c:59:48
(lldb) memory read --size 8 --format x --count 4 $x29
0x4000007fbbb0: 0x00004000007fbbd0 0x00007fe108430ef8
0x4000007fbbc0: 0x0000000000000014 0x000000000000012c
```

(This is from Linux. On a Mac the frames in between are called `factorial` too.)

The four numbers are one frame, just as in the drawing. First the `x29` of the frame before it. Then the way back, the same address as in frame 1. Then the saved `x19`: `0x14` is 20, the first `n`. The last 8 bytes are the free ones, and hold whatever was there before.

> [!NOTE]
> Every call takes room, and the stack is limited: 8 MB is usual for the main part of a program. A recursion that never stops uses it up, and the program crashes. That is a **stack overflow**.

## Step 5: call a function you were given

An address can also be the address of a function. `change_all` gets one as an input, and calls it for each number in a list:

```asm
// x0 = address of 32-bit numbers, x1 = how many, x2 = address of a function.
function change_all
    stp x29, x30, [sp, #-48]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    str x21, [sp, #32]
    mov x19, x0                 // x19 = the next number
    add x20, x0, x1, lsl #2     // x20 = just past the last one
    mov x21, x2                 // x21 = the function
Lchange_next:
    cmp x19, x20
    b.hs Lchange_done
    ldr w0, [x19]
    blr x21                     // call the function whose address is in x21
    str w0, [x19], #4
    b Lchange_next
Lchange_done:
    ldr x21, [sp, #32]
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #48
    ret
```

`blr x21` is `bl` with the address in a register. The caller decides what happens to the numbers, and `change_all` only knows how to walk the list. A function that you hand over like this is a **callback**.

:::details The same for x86-64
```asm
// rdi = address of 32-bit numbers, rsi = how many, rdx = address of a function.
function change_all
    push rbx
    push r12
    push r13                    // three pushes: the stack is lined up for calls
    mov rbx, rdi                // rbx = the next number
    lea r12, [rdi + rsi*4]      // r12 = just past the last one
    mov r13, rdx                // r13 = the function
Lchange_next:
    cmp rbx, r12
    jae Lchange_done
    mov edi, [rbx]
    call r13                    // call the function whose address is in r13
    mov [rbx], eax
    add rbx, 4
    jmp Lchange_next
Lchange_done:
    pop r13
    pop r12
    pop rbx
    ret
```
:::

## Step 6: sorting

**Insertion sort** works the way many people sort playing cards. Take the next card, and move it left past every card that belongs after it:

```text
120 | 45 300 7        45 is taken; 120 may stay before it (largest first)
120 45 | 300 7        300 is taken; 45 and 120 move right
300 120 45 | 7        7 stays where it is
```

`sort_ints` asks a callback whether one number may stand before another. So the same code sorts up, down, or by any other rule:

```asm
// x0 = address of 32-bit numbers, x1 = how many, x2 = address of in_order.
// Takes one number after another and moves it left to its place.
function sort_ints
    stp x29, x30, [sp, #-64]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    stp x21, x22, [sp, #32]
    stp x23, x24, [sp, #48]
    mov x19, x0                 // x19 = the list
    mov x20, x1                 // x20 = how many
    mov x21, x2                 // x21 = in_order
    mov x22, #1                 // x22 = index of the number to place
Lsort_next:
    cmp x22, x20
    b.hs Lsort_done
    ldr w24, [x19, x22, lsl #2] // w24 = the number to place
    mov x23, x22                // x23 = the gap it left
Lsort_shift:
    cbz x23, Lsort_place        // the gap reached the start
    add x0, x19, x23, lsl #2
    ldr w0, [x0, #-4]           // the number left of the gap
    mov w1, w24
    blr x21                     // may it stand before ours?
    cbnz w0, Lsort_place
    add x0, x19, x23, lsl #2    // no: move it one place to the right
    ldr w1, [x0, #-4]
    str w1, [x0]
    sub x23, x23, #1
    b Lsort_shift
Lsort_place:
    str w24, [x19, x23, lsl #2]
    add x22, x22, #1
    b Lsort_next
Lsort_done:
    ldp x23, x24, [sp, #48]
    ldp x21, x22, [sp, #32]
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #64
    ret
```

Six values must survive the callback, so it saves six registers. The address `x19 + x23 × 4 - 4` is worked out twice, because the first result was in `x0`, and `x0` doesn't survive.

> [!NOTE]
> Insertion sort is quick for short lists and for lists that are nearly sorted. For a list twice as long, it needs up to four times the work. Good library sorts use faster methods for long lists, and many switch to insertion sort for the short pieces.

## Step 7: printf, and a difference on the Mac

`printf` takes any number of inputs. Functions like that are called **variadic**. Linux passes their inputs in registers, like all others. Apple's rules for ARM64 say that the ones that vary go **on the stack**, 8 bytes each. If you use only registers there, `printf` prints garbage.

`print_score` does both, so it works on both systems:

```asm
// x0 = address of a name, w1 = a value. Prints both with printf.
function print_score
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    mov w2, w1                  // Linux: inputs 2 and 3 go in x1 and x2
    mov x1, x0
    sxtw x3, w2
    stp x1, x3, [sp, #-16]!     // macOS: printf looks for them on the stack
    address x0, score_line
    callc printf
    mov sp, x29
    ldp x29, x30, [sp], #32
    ret
```

On x86-64, macOS and Linux agree, but there is another rule: `al` says how many floating-point inputs there are. Here that is 0.

## Practice

**1.** What is wrong with this function?

```asm
function twice_plus_one
    mov x19, x0
    callc report
    add x0, x19, x19
    add x0, x0, #1
    ret
```

:::answer
Two things. It calls `report` without saving `x30`, so its own `ret` goes to the wrong place. And it changes `x19` without saving it, so its caller loses a value. Open a frame, save both, and restore them.
:::

**2.** Write `fib(n)`: fib(0) is 0, fib(1) is 1, and every other one is the sum of the two before it. Use recursion.

:::hint
Two values must survive a call: `n`, and the first of the two results. You can keep both in one register, one after the other.
:::

:::solution
```asm
function fib
    cmp x0, #1
    b.ls Lfib_small             // fib(0) is 0 and fib(1) is 1: x0 is right already
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    mov x19, x0
    sub x0, x0, #1
    callc fib
    mov x20, x0                 // fib(n - 1)
    sub x0, x19, #2
    callc fib
    add x0, x0, x20
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
Lfib_small:
    ret
```

On x86-64 it has the same shape, with `rbx` and `r12`, and a `sub rsp, 8` to line up the stack.
:::

**3.** How many bytes of stack does `factorial(20)` use at its deepest point on ARM64?

:::answer
608. `factorial(20)` down to `factorial(2)` are 19 calls that open a frame of 32 bytes. `factorial(1)` opens none.
:::

## Project solution

> [!PROJECT]
> Write `factorial`, `change_all`, `sort_ints` and `print_score`, so that `make test` passes. The tests sort 200 jumbled numbers both ways and check that none got lost.

:::solution sorter.arm64.S
```asm
// sorter.arm64.S - functions that call other functions
#include "asm.h"

// x0 = n. Result in x0: n * (n - 1) * ... * 1. Calls itself.
function factorial
    cmp x0, #1
    b.hi Lfact_more
    mov x0, #1                  // 0! and 1! are 1
    ret
Lfact_more:
    stp x29, x30, [sp, #-32]!   // take 32 bytes; save x29 and the way back
    mov x29, sp
    str x19, [sp, #16]          // x19 belongs to our caller: save it
    mov x19, x0                 // n must survive the call
    sub x0, x0, #1
    callc factorial             // x0 = factorial(n - 1)
    mul x0, x0, x19
    ldr x19, [sp, #16]
    ldp x29, x30, [sp], #32     // put everything back; give up the 32 bytes
    ret

// x0 = address of 32-bit numbers, x1 = how many, x2 = address of a function.
function change_all
    stp x29, x30, [sp, #-48]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    str x21, [sp, #32]
    mov x19, x0                 // x19 = the next number
    add x20, x0, x1, lsl #2     // x20 = just past the last one
    mov x21, x2                 // x21 = the function
Lchange_next:
    cmp x19, x20
    b.hs Lchange_done
    ldr w0, [x19]
    blr x21                     // call the function whose address is in x21
    str w0, [x19], #4
    b Lchange_next
Lchange_done:
    ldr x21, [sp, #32]
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #48
    ret

// x0 = address of 32-bit numbers, x1 = how many, x2 = address of in_order.
// Takes one number after another and moves it left to its place.
function sort_ints
    stp x29, x30, [sp, #-64]!
    mov x29, sp
    stp x19, x20, [sp, #16]
    stp x21, x22, [sp, #32]
    stp x23, x24, [sp, #48]
    mov x19, x0                 // x19 = the list
    mov x20, x1                 // x20 = how many
    mov x21, x2                 // x21 = in_order
    mov x22, #1                 // x22 = index of the number to place
Lsort_next:
    cmp x22, x20
    b.hs Lsort_done
    ldr w24, [x19, x22, lsl #2] // w24 = the number to place
    mov x23, x22                // x23 = the gap it left
Lsort_shift:
    cbz x23, Lsort_place        // the gap reached the start
    add x0, x19, x23, lsl #2
    ldr w0, [x0, #-4]           // the number left of the gap
    mov w1, w24
    blr x21                     // may it stand before ours?
    cbnz w0, Lsort_place
    add x0, x19, x23, lsl #2    // no: move it one place to the right
    ldr w1, [x0, #-4]
    str w1, [x0]
    sub x23, x23, #1
    b Lsort_shift
Lsort_place:
    str w24, [x19, x23, lsl #2]
    add x22, x22, #1
    b Lsort_next
Lsort_done:
    ldp x23, x24, [sp, #48]
    ldp x21, x22, [sp, #32]
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #64
    ret

// x0 = address of a name, w1 = a value. Prints both with printf.
function print_score
    stp x29, x30, [sp, #-32]!
    mov x29, sp
    mov w2, w1                  // Linux: inputs 2 and 3 go in x1 and x2
    mov x1, x0
    sxtw x3, w2
    stp x1, x3, [sp, #-16]!     // macOS: printf looks for them on the stack
    address x0, score_line
    callc printf
    mov sp, x29
    ldp x29, x30, [sp], #32
    ret

constants
score_line:
    .asciz "%s has %d points\n"
```
:::

:::solution sorter.x86.S
```asm
// sorter.x86.S - functions that call other functions
#include "asm.h"

// rdi = n. Result in rax: n * (n - 1) * ... * 1. Calls itself.
function factorial
    cmp rdi, 1
    ja Lfact_more
    mov eax, 1                  // 0! and 1! are 1
    ret
Lfact_more:
    push rbx                    // rbx belongs to our caller: save it
    mov rbx, rdi                // n must survive the call
    sub rdi, 1
    callc factorial             // rax = factorial(n - 1)
    imul rax, rbx
    pop rbx
    ret

// rdi = address of 32-bit numbers, rsi = how many, rdx = address of a function.
function change_all
    push rbx
    push r12
    push r13                    // three pushes: the stack is lined up for calls
    mov rbx, rdi                // rbx = the next number
    lea r12, [rdi + rsi*4]      // r12 = just past the last one
    mov r13, rdx                // r13 = the function
Lchange_next:
    cmp rbx, r12
    jae Lchange_done
    mov edi, [rbx]
    call r13                    // call the function whose address is in r13
    mov [rbx], eax
    add rbx, 4
    jmp Lchange_next
Lchange_done:
    pop r13
    pop r12
    pop rbx
    ret

// rdi = address of 32-bit numbers, rsi = how many, rdx = address of in_order.
// Takes one number after another and moves it left to its place.
function sort_ints
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 8                  // six pushes and 8 bytes: lined up
    mov rbx, rdi                // rbx = the list
    mov r12, rsi                // r12 = how many
    mov r13, rdx                // r13 = in_order
    mov r14d, 1                 // r14 = index of the number to place
Lsort_next:
    cmp r14, r12
    jae Lsort_done
    mov ebp, [rbx + r14*4]      // ebp = the number to place
    mov r15, r14                // r15 = the gap it left
Lsort_shift:
    test r15, r15
    jz Lsort_place              // the gap reached the start
    mov edi, [rbx + r15*4 - 4]  // the number left of the gap
    mov esi, ebp
    call r13                    // may it stand before ours?
    test eax, eax
    jnz Lsort_place
    mov eax, [rbx + r15*4 - 4]  // no: move it one place to the right
    mov [rbx + r15*4], eax
    sub r15, 1
    jmp Lsort_shift
Lsort_place:
    mov [rbx + r15*4], ebp
    add r14, 1
    jmp Lsort_next
Lsort_done:
    add rsp, 8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

// rdi = address of a name, esi = a value. Prints both with printf.
function print_score
    push rbp                    // lines up the stack
    mov edx, esi
    mov rsi, rdi
    address rdi, score_line
    xor eax, eax                // printf wants to know: no floating-point inputs
    callc printf
    pop rbp
    ret

constants
score_line:
    .asciz "%s has %d points\n"
```
:::

:::details The files around it: sorter.h, main.c, Makefile
`sorter.h`. A type such as `int32_t (*change)(int32_t)` means "the address of a function that takes one number and returns one":

```c
// sorter.h - the functions written in assembly, described for C
#include <stddef.h>
#include <stdint.h>

uint64_t factorial(uint64_t n);

// Calls change(number) for every number, and stores the result in its place.
void change_all(int32_t *numbers, size_t count, int32_t (*change)(int32_t));

// Sorts the numbers. in_order(a, b) says whether a may stand before b (1) or not (0).
void sort_ints(int32_t *numbers, size_t count, int (*in_order)(int32_t, int32_t));

// Prints "NAME has VALUE points".
void print_score(const char *name, int value);
```

`main.c`:

```c
// main.c - tries the assembly functions, or shows them at work
#include <stdio.h>
#include <string.h>
#include "sorter.h"

static int failed;

static void check(const char *what, long long got, long long want) {
    if (got != want) {
        printf("FAIL %s: got %lld, want %lld\n", what, got, want);
        failed = 1;
    }
}

static int32_t twice(int32_t n) { return n * 2; }
static int small_first(int32_t a, int32_t b) { return a <= b; }
static int large_first(int32_t a, int32_t b) { return a >= b; }

static int run_tests(void) {
    check("factorial(0)", (long long)factorial(0), 1);
    check("factorial(5)", (long long)factorial(5), 120);
    check("factorial(20)", (long long)factorial(20), 2432902008176640000);

    int32_t n[] = {3, -1, 0};
    change_all(n, 3, twice);
    check("change_all, first", n[0], 6);
    check("change_all, second", n[1], -2);
    change_all(n, 0, twice);
    check("change_all of none", n[0], 6);

    // 200 numbers in a jumbled order, sorted both ways.
    int32_t many[200];
    uint32_t x = 1;
    for (int i = 0; i < 200; i++) {
        x = x * 1103515245u + 12345u;
        many[i] = (int32_t)(x >> 8) % 1000 - 500;
    }
    long long before = 0, after = 0;
    for (int i = 0; i < 200; i++) before += many[i];
    sort_ints(many, 200, small_first);
    for (int i = 1; i < 200; i++) check("small first", many[i - 1] <= many[i], 1);
    sort_ints(many, 200, large_first);
    for (int i = 1; i < 200; i++) check("large first", many[i - 1] >= many[i], 1);
    for (int i = 0; i < 200; i++) after += many[i];
    check("the sum after sorting", after, before);
    sort_ints(many, 0, small_first);
    sort_ints(many, 1, small_first);
    if (!failed) puts("all tests passed");
    return failed;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "test") == 0) return run_tests();
    int32_t scores[] = {120, 45, 300, 7};
    sort_ints(scores, 4, large_first);
    for (int i = 0; i < 4; i++) printf("%d ", scores[i]);
    puts("");
    print_score("Ember", scores[0]);
    printf("20! = %llu\n", (unsigned long long)factorial(20));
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

all: sorter

sorter: main.c sorter.$(CPU).S sorter.h asm.h
	$(CC) $(CFLAGS) main.c sorter.$(CPU).S -o $@

test: sorter
	$(RUN) ./sorter test

clean:
	rm -f sorter
```
:::

> [!CHALLENGE]
> Write a second comparison in assembly, `even_first(a, b)`, which puts all even numbers before all odd ones. Then think about this: does `sort_ints` keep the even numbers in the order they had? (It does. A sort that promises that is called **stable**.)

## Quick reference

| Need | ARM64 | x86-64 |
|---|---|---|
| Call, and come back | `bl name` / `ret` | `call name` / `ret` |
| Call an address in a register | `blr x21` | `call r13` |
| Open a frame | `stp x29, x30, [sp, #-32]!` and `mov x29, sp` | `push rbx` and so on |
| Close it | `ldp x29, x30, [sp], #32` | `pop rbx` and so on |
| Survives a call | `x19` to `x28` | `rbx` `rbp` `r12` to `r15` |
| Stack rule | `sp` is always a multiple of 16 | `rsp` is one at every `call` |
| Who called this, in lldb | `bt` | `bt` |

## Self-check

**Q1.** Why does `factorial` keep `n` in `x19` and not in `x9`?

:::answer
A call may change `x9`, and the inner `factorial` would. `x19` is one of the registers that every function gives back as it found it.
:::

**Q2.** What happens to the stack if you open a frame of 32 bytes, but close it with 16?

:::answer
`sp` is 16 too low when you return. Your caller then looks for its own saved registers 16 bytes too low, loads the wrong values, and usually crashes at its own `ret`. The crash shows up in the caller, not where the mistake is.
:::

**Q3.** What makes a function "leaf", and why is it cheaper?

:::answer
A leaf function calls no other function. Its way back stays safe in `x30`, and it can work in the registers that are free to change, so it needs no frame at all. All functions in AS1 to AS3 were leaves.
:::
