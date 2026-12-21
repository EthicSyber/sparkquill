---
title: Headers and multiple files
group: Language
summary: Splitting a program into .c and .h files, what goes in a header, include guards, static and extern, opaque types, and compiling and linking several files.
---
## The split

Each `.c` file is compiled on its own. A **header** (`.h`) holds the declarations other files need to call it; the `.c` file holds the definitions.

```c
// stack.h: the public interface
#ifndef STACK_H
#define STACK_H

#include <stdbool.h>
#include <stddef.h>

typedef struct Stack Stack;           // opaque: users can't see inside

Stack *stack_new(size_t capacity);    // returns NULL if out of memory
void stack_free(Stack *s);            // accepts NULL
bool stack_push(Stack *s, int value); // false when full
bool stack_pop(Stack *s, int *out);   // false when empty
size_t stack_size(const Stack *s);

#endif
```

```c
// stack.c: the implementation
#include "stack.h"

#include <stdlib.h>

struct Stack {                // the full definition is private to this file
    size_t len, cap;
    int items[];
};

Stack *stack_new(size_t capacity) {
    Stack *s = malloc(sizeof *s + capacity * sizeof s->items[0]);
    if (!s) return NULL;
    s->len = 0;
    s->cap = capacity;
    return s;
}

void stack_free(Stack *s) { free(s); }

bool stack_push(Stack *s, int value) {
    if (s->len == s->cap) return false;
    s->items[s->len++] = value;
    return true;
}

bool stack_pop(Stack *s, int *out) {
    if (s->len == 0) return false;
    *out = s->items[--s->len];
    return true;
}

size_t stack_size(const Stack *s) { return s->len; }
```

```c
// main.c: a user of the module
#include <stdio.h>
#include "stack.h"

int main(void) {
    Stack *s = stack_new(4);
    if (!s) return 1;
    for (int i = 1; i <= 5; i++) {
        if (!stack_push(s, i * 10)) printf("full at %d\n", i);
    }
    int v;
    while (stack_pop(s, &v)) printf("%d ", v);
    printf("\n%zu left\n", stack_size(s));
    stack_free(s);
    return 0;
}
```

```bash
gcc -std=c17 -Wall -Wextra -c stack.c        # stack.o
gcc -std=c17 -Wall -Wextra -c main.c         # main.o
gcc stack.o main.o -o stackdemo               # link
./stackdemo
```

```text
full at 5
40 30 20 10
0 left
```

## What goes in a header

| In the header | In the .c file |
|---|---|
| function prototypes for the public API | function bodies |
| `typedef`s and struct declarations users need | private struct definitions (for opaque types) |
| macros and `enum`s users need | `static` helpers and file-private variables |
| `extern int global;` (a declaration) | `int global = 0;` (the one definition) |
| `static inline` tiny functions | |

Never put a variable **definition** or a non-inline function body in a header: every `.c` that includes it would define it again, and the link fails with "multiple definition".

## Include guards

`#ifndef STACK_H / #define STACK_H / … / #endif` makes a header safe to include twice (which happens when headers include each other). Most compilers also accept `#pragma once` at the top, which does the same in one line but isn't in the standard.

## Opaque types

`typedef struct Stack Stack;` in the header, with the real `struct Stack { … }` only in `stack.c`, means users can only hold a `Stack *` and call your functions. They can't touch the fields, so you can change them without breaking anyone. This is C's version of `private`, and it's how `FILE` works in `stdio.h`.

## The linker's error messages

| Message | Usually means |
|---|---|
| `undefined reference to 'stack_push'` | the `.c` (or `.o`, or library) defining it wasn't linked; or a typo; or `-lm` missing for maths |
| `multiple definition of 'counter'` | a variable or function defined in a header, or in two `.c` files |
| `implicit declaration of function 'stack_push'` (compiler) | the header wasn't included |

For more than a couple of files, let a build tool track what to recompile: see [build tools](/c-reference/build-tools).
