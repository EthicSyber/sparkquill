---
title: Pointers
group: Language
summary: What a pointer is, & and *, NULL, pointer arithmetic, pointers and arrays, pointers to pointers, void pointers, const with pointers, and the rules that keep them valid.
---
A pointer is a variable that holds the **address** of something else. Pointers are how C passes things by reference, walks arrays, builds data structures and talks to hardware.

## & and *

```c
#include <stdio.h>

int main(void) {
    int score = 42;
    int *p = &score;          // &score: "the address of score"; p is a pointer to int
    printf("%d\n", *p);       // *p: "the int that p points at": 42
    *p = 50;                  // writes through the pointer
    printf("%d\n", score);    // 50
    printf("%p %p\n", (void *)p, (void *)&score); // the same address twice
    return 0;
}
```

| Read `int *p` as | "p is a pointer to int" |
|---|---|
| `p` | the address |
| `*p` | the value at that address |
| `&x` | the address of `x` |
| `p->f` | the field `f` of the struct `p` points at: `(*p).f` |

> [!TIP]
> Write `int *p`, with the star next to the name: `int *a, b;` declares a pointer `a` and a plain `int b`, which the spacing in `int* a, b;` hides.

## NULL

`NULL` means "points at nothing". Dereferencing it is undefined behaviour (in practice, a segfault). Check any pointer that might be `NULL` before using it, and set a pointer to `NULL` when what it pointed at goes away.

```c
int *find(int *values, size_t n, int target) {
    for (size_t i = 0; i < n; i++) {
        if (values[i] == target) return &values[i];
    }
    return NULL;                       // not found
}
```

## Pointer arithmetic

Adding `1` to a pointer moves it by **one element**, not one byte:

```c
int a[] = {10, 20, 30, 40};
int *p = a;               // same as &a[0]
printf("%d %d %d\n", *p, *(p + 2), p[3]);       // 10 30 40: p[i] means *(p + i)
int *end = a + 4;          // one past the last element: valid to compute and compare, not to dereference
for (int *q = a; q < end; q++) printf("%d ", *q);
puts("");
printf("%td\n", end - a);  // 4: the distance in elements (type ptrdiff_t)
```

Arithmetic is only defined **within one array** (and one past its end). Going further, or comparing pointers into different arrays, is undefined behaviour.

## Pointers and arrays

An array **is not** a pointer, but in most expressions it turns into a pointer to its first element. The differences show up with `sizeof` and assignment:

```c
int arr[8];
int *ptr = arr;
printf("%zu %zu\n", sizeof arr, sizeof ptr);   // 32 8: the whole array vs one pointer
// arr = ptr;   // error: you can't assign to an array
```

## Pointers to pointers

A function that must change **which** thing the caller's pointer points to takes a pointer to that pointer:

```c
#include <stdio.h>
#include <stdlib.h>

/* Allocates a buffer of n ints for the caller. Returns 0 on success. */
static int make_buffer(int **out, size_t n) {
    int *buf = calloc(n, sizeof *buf);
    if (!buf) return -1;
    *out = buf;           // change the caller's pointer
    return 0;
}

int main(int argc, char **argv) {     // argv: an array of strings (pointers to char)
    int *numbers = NULL;
    if (make_buffer(&numbers, 4) != 0) return 1;
    numbers[0] = argc;
    printf("%d %s\n", numbers[0], argv[0]);
    free(numbers);
    return 0;
}
```

## void pointers

`void *` is a pointer to "some type": it converts to and from any object pointer without a cast. Generic functions (`malloc`, `memcpy`, `qsort`) use it. You can't dereference a `void *` or do arithmetic on it; convert it to a real type first.

```c
void *raw = malloc(16);
unsigned char *bytes = raw;        // no cast needed in C
if (bytes) bytes[0] = 0xFF;
free(raw);
```

## const and pointers

| Declaration | Can change the pointer? | Can change what it points at? |
|---|---|---|
| `int *p` | yes | yes |
| `const int *p` | yes | no |
| `int *const p` | no | yes |
| `const int *const p` | no | no |

Read from right to left: `const int *p` is "p is a pointer to an int that is const".

## Keeping pointers valid

| Bug | Example | Prevention |
|---|---|---|
| dangling pointer to a local | returning `&local` from a function | return by value, or allocate |
| use after free | `free(p); p->x = 1;` | set `p = NULL` after `free`; one clear owner |
| double free | `free(p); free(p);` | the same |
| null dereference | `strlen(NULL)` | check results of `malloc`, `fopen`, lookups |
| out of bounds | `p[n]` on an `n`-element array | pass lengths; loop with `i < n` |
| uninitialised pointer | `int *p; *p = 1;` | always initialise, at least to `NULL` |

```c
// does not compile (with -Werror): returns the address of a local that's about to disappear
int *broken(void) {
    int local = 5;
    return &local;
}
```

Turn on `-Wall -Wextra -Werror` and test with `-fsanitize=address`: together they catch most of the table above. See [debugging and sanitizers](/c-reference/debugging-and-sanitizers).
