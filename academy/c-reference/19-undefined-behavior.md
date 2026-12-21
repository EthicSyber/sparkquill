---
title: Undefined behaviour
group: Language
summary: What undefined behaviour is, why "it works on my machine" means nothing, the cases you'll actually hit, and the compiler flags and sanitizers that find them.
---
## What it means

The C standard sorts behaviour into three kinds:

| Kind | Meaning | Example |
|---|---|---|
| implementation-defined | each compiler picks, and documents it | the size of `int`; whether `char` is signed |
| unspecified | one of several outcomes, not documented | the order in which `f(a(), b())` evaluates `a()` and `b()` |
| **undefined** | the standard puts **no requirements** on the program at all | `INT_MAX + 1`, `a[10]` on a 10-element array |

Undefined behaviour (UB) isn't "it crashes" or "it gives some value". The compiler may assume UB **never happens** and optimise on that basis, so the effect can show up far from the bug, change with `-O2`, or vanish when you add a `printf`.

## A real example

```c
#include <limits.h>
#include <stdio.h>

static int will_overflow(int x) {
    return x + 1 < x;          // "if adding 1 makes it smaller, it overflowed"
}

int main(void) {
    printf("%d\n", will_overflow(INT_MAX));
    return 0;
}
```

Built with Clang at `-O0`, this prints `1`, as wrap-around would suggest. Built with `-O2` (and with GCC, even at `-O0`) it prints `0`: signed overflow is UB, so the compiler concludes `x + 1 < x` "can't" be true and compiles the whole check to `return 0`. Same source, different answers: that's UB. The correct test doesn't overflow in the first place:

```c
static int will_overflow(int x) {
    return x == INT_MAX;       // or: x > INT_MAX - 1
}
```

## The cases you'll actually meet

| UB | Example | Safer |
|---|---|---|
| out-of-bounds access | `a[n]` on an `n`-element array | loop with `i < n`; pass lengths |
| signed overflow | `INT_MAX + 1`, `abs(INT_MIN)` | check first; use unsigned for wrap-around; C23 `ckd_add` |
| null pointer dereference | `*p` with `p == NULL` | check results of `malloc`, lookups |
| use after free / double free | `free(p); *p = 1;` | `p = NULL` after `free`; clear ownership |
| uninitialised local | `int x; return x;` | initialise everything |
| shift by too much | `1 << 32` on a 32-bit int, or a negative shift | check the amount; shift unsigned values |
| modifying a string literal | `char *s = "hi"; s[0] = 'H';` | `char s[] = "hi";` |
| strict aliasing | reading a `float` through an `int *` | `memcpy` into a variable of the other type |
| data race | two threads write one variable without a lock | mutexes, atomics |
| missing return value | a non-void function falls off the end and the caller uses the result | `-Wreturn-type` (in `-Wall`) |
| division by zero | `x / 0`, `INT_MIN / -1` | check the divisor |
| unsequenced modification | `i = i++ + 1;` | one change per variable per statement |

## Tools that find it

```bash
gcc -std=c17 -Wall -Wextra -g -O1 -fsanitize=address,undefined app.c -o app && ./app
```

| Tool | Finds |
|---|---|
| `-Wall -Wextra` | many at compile time: uninitialised variables, sign comparisons, missing returns |
| `-fsanitize=undefined` (UBSan) | overflow, bad shifts, misaligned access, null dereference, at run time |
| `-fsanitize=address` (ASan) | out-of-bounds, use after free, double free, leaks |
| `-fsanitize=thread` (TSan) | data races |
| Valgrind | memory errors and leaks without recompiling |
| `clang-tidy`, `cppcheck`, `gcc -fanalyzer` | static analysis: bugs on paths your tests never run |

UBSan on the overflow example says exactly what happened:

```text
app.c:5:14: runtime error: signed integer overflow: 2147483647 + 1 cannot be represented in type 'int'
```

> [!TIP]
> Make "tests pass under `-fsanitize=address,undefined`" part of your definition of done. It catches most of the table above the first time the bad line runs, with the file and line number.
