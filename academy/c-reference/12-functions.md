---
title: Functions
group: Language
summary: Prototypes, pass by value and "out" parameters, returning errors, const pointers, static helpers, recursion, variadic functions and function pointers.
---
## Declare, define, call

```c
#include <stdio.h>

int clamp(int value, int lo, int hi);      // prototype: lets main call it before the definition

int main(void) {
    printf("%d %d\n", clamp(150, 0, 100), clamp(-3, 0, 100));
    return 0;
}

int clamp(int value, int lo, int hi) {
    if (value < lo) return lo;
    if (value > hi) return hi;
    return value;
}
```

- Write `(void)` for "no parameters". In C before C23, `int f()` means "unknown parameters", which turns off argument checking.
- Calling a function with no visible prototype is an error in C99 and later; `-Wall` reports it. Put prototypes in headers (see [headers](/c-reference/headers-and-multiple-files)).

## Everything is passed by value

A function gets **copies** of its arguments. To let it change the caller's variable, pass a pointer:

```c
void reset(int n) { n = 0; }          // changes only its own copy
void reset_ptr(int *n) { *n = 0; }    // changes the caller's variable

int x = 5;
reset(x);
printf("%d\n", x);   // 5
reset_ptr(&x);
printf("%d\n", x);   // 0
```

Arrays look like an exception, but aren't: an array argument decays to a pointer to its first element, so the function can change the elements. It can't know the length, so pass it.

## Returning results and errors

C's common convention: **return a status**, and pass results back through pointer ("out") parameters.

```c
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

/* Parses a port number. Returns 0 and sets *out on success, -1 on bad input. */
int parse_port(const char *text, unsigned short *out) {
    char *end;
    errno = 0;
    long value = strtol(text, &end, 10);
    if (errno != 0 || end == text || *end != '\0' || value < 1 || value > 65535) {
        return -1;
    }
    *out = (unsigned short)value;
    return 0;
}

int main(void) {
    unsigned short port;
    const char *inputs[] = {"8080", "99999", "80x", ""};
    for (int i = 0; i < 4; i++) {
        if (parse_port(inputs[i], &port) == 0) printf("%s -> %u\n", inputs[i], port);
        else printf("\"%s\" is not a port\n", inputs[i]);
    }
    return 0;
}
```

Document the convention for each function: "returns 0 on success, -1 on error and sets errno", or "returns NULL on failure".

## const in parameters

```c
size_t count_char(const char *s, char c);  // promises not to change the string
void upcase(char *s);                       // will change it
```

`const char *p` is "pointer to read-only chars" (you can't write `*p`); `char *const p` is "a pointer that can't be moved". Mark every pointer parameter you only read as `const`: it documents the function and lets callers pass string literals.

## static functions

```c
static int helper(int x) { return x * 2; }   // only visible in this .c file
```

Make every function `static` unless another file calls it. It avoids name clashes between files and lets the compiler inline and warn about unused code.

## Recursion

```c
unsigned long long factorial(unsigned n) {
    return n <= 1 ? 1 : n * factorial(n - 1);
}
printf("%llu\n", factorial(20));   // 2432902008176640000
```

Each call uses stack space, typically a few MB in total, so deep recursion (on user-controlled input) can crash with a stack overflow. Prefer a loop when the depth isn't small and bounded.

## Variadic functions

```c
#include <stdarg.h>
#include <stdio.h>

void log_msg(const char *level, const char *fmt, ...) {
    va_list args;
    va_start(args, fmt);
    fprintf(stderr, "[%s] ", level);
    vfprintf(stderr, fmt, args);    // the v- versions take a va_list
    fputc('\n', stderr);
    va_end(args);
}

int main(void) {
    log_msg("warn", "disk %s is %d%% full", "/dev/sda1", 97);
    return 0;
}
```

Add `__attribute__((format(printf, 2, 3)))` (GCC and Clang) before such a function so the compiler checks its format strings like it does `printf`'s.

## Function pointers

```c
#include <stdio.h>
#include <stdlib.h>

static int by_value(const void *a, const void *b) {
    int x = *(const int *)a, y = *(const int *)b;
    return (x > y) - (x < y);             // -1, 0 or 1, without overflow
}

typedef double (*op_fn)(double, double);   // a name for "pointer to function (double, double) -> double"
static double add(double a, double b) { return a + b; }
static double mul(double a, double b) { return a * b; }

int main(void) {
    int v[] = {42, 7, 19, 3};
    qsort(v, 4, sizeof v[0], by_value);    // qsort calls your comparison function
    printf("%d %d %d %d\n", v[0], v[1], v[2], v[3]);

    op_fn ops[] = {add, mul};
    printf("%.0f %.0f\n", ops[0](6, 7), ops[1](6, 7));
    return 0;
}
```

Function pointers give C callbacks, plug-ins and simple "interfaces": a struct of function pointers is how C does polymorphism (it's how the Linux kernel's file operations work).
