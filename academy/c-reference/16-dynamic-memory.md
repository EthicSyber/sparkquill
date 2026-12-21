---
title: Dynamic memory
group: Language
summary: The stack and the heap, malloc, calloc, realloc and free, ownership rules, a growable array, common mistakes and how to find leaks.
---
## Stack and heap

| | Stack | Heap |
|---|---|---|
| holds | local variables | anything you `malloc` |
| size | small (often 1–8 MB per thread) | as much as the system allows |
| lifetime | until the function returns | until you `free` it |
| speed | very fast | slower: the allocator does work |
| mistakes | returning `&local` | leaks, double frees, use after free |

Use the heap when data must outlive the function that creates it, or its size is only known at run time, or it's too big for the stack.

## The four functions

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t n = 5;
    int *a = malloc(n * sizeof *a);       // n ints, contents undefined
    int *b = calloc(n, sizeof *b);        // n ints, all zero (and checks n * size for overflow)
    if (!a || !b) {
        perror("allocation");
        free(a);
        free(b);
        return 1;
    }
    for (size_t i = 0; i < n; i++) a[i] = (int)(i * i);

    int *bigger = realloc(a, 2 * n * sizeof *a);   // grow; may move the block
    if (!bigger) {                                  // on failure, a is still valid and still yours
        free(a);
        free(b);
        return 1;
    }
    a = bigger;
    printf("%d %d\n", a[4], b[4]);   // 16 0
    free(a);
    free(b);
    return 0;
}
```

- Write `malloc(n * sizeof *p)`: `sizeof *p` stays right if the type of `p` changes.
- `malloc` returns `NULL` on failure. Check it.
- **Never** write `p = realloc(p, …)`: if it fails, you've lost your only pointer to the old block (a leak). Use a temporary as above.
- `free(NULL)` is allowed and does nothing.

## Ownership: decide who frees

C has no ownership rules, so make your own and write them down. A common set:

- A function that **returns** allocated memory transfers ownership to the caller: document it ("the caller must free the result").
- A function that **takes** a pointer only borrows it unless its name or docs say otherwise (`list_push_take`, "takes ownership").
- Pair every constructor with a destructor: `buf_new` / `buf_free`, `fopen` / `fclose`.

```c
#include <stdlib.h>
#include <string.h>

/* Returns a newly allocated copy of s; the caller frees it. NULL on failure. */
char *dup_upper(const char *s) {
    size_t len = strlen(s);
    char *out = malloc(len + 1);
    if (!out) return NULL;
    for (size_t i = 0; i <= len; i++) {
        char c = s[i];
        out[i] = (c >= 'a' && c <= 'z') ? (char)(c - 'a' + 'A') : c;
    }
    return out;
}
```

(POSIX and C23 have `strdup` for a plain copy.)

## A growable array

The pattern behind every dynamic array (C#'s `List<T>`, Rust's `Vec<T>`): a pointer, a length and a capacity, doubling the capacity when it fills up.

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int *items;
    size_t len, cap;
} IntVec;

static int vec_push(IntVec *v, int x) {
    if (v->len == v->cap) {
        size_t cap = v->cap ? v->cap * 2 : 8;
        int *grown = realloc(v->items, cap * sizeof *grown);
        if (!grown) return -1;
        v->items = grown;
        v->cap = cap;
    }
    v->items[v->len++] = x;
    return 0;
}

static void vec_free(IntVec *v) {
    free(v->items);
    *v = (IntVec){0};
}

int main(void) {
    IntVec v = {0};
    for (int i = 0; i < 100; i++) {
        if (vec_push(&v, i * i) != 0) { vec_free(&v); return 1; }
    }
    printf("%zu items, capacity %zu, last %d\n", v.len, v.cap, v.items[v.len - 1]);
    vec_free(&v);
    return 0;
}
```

Doubling makes `push` cost O(1) on average: 100 pushes cause only 5 reallocations (8, 16, 32, 64, 128).

## Mistakes and what catches them

| Mistake | What happens | Caught by |
|---|---|---|
| forget to `free` | leak: memory use grows | `-fsanitize=address` (LeakSanitizer, on Linux), Valgrind |
| `free` twice | heap corruption, crash, exploitable | ASan, Valgrind, glibc's "double free detected" |
| use after `free` | reads stale data, exploitable | ASan, Valgrind |
| write past the end | corrupts the next allocation | ASan, Valgrind |
| `malloc(n * size)` overflows | a tiny buffer, then an overflow | use `calloc(n, size)`, or check `n > SIZE_MAX / size` |
| read uninitialised `malloc` memory | garbage values | Valgrind (`--track-origins=yes`), MemorySanitizer (Clang) |
| `free` a pointer you didn't allocate | crash | ASan |

Run your tests under AddressSanitizer as a habit:

```bash
gcc -std=c17 -g -fsanitize=address,undefined -fno-omit-frame-pointer app.c -o app
./app
valgrind --leak-check=full ./app-built-without-asan
```

See [debugging and sanitizers](/c-reference/debugging-and-sanitizers).

## Arenas: allocate together, free together

When many allocations share one lifetime (everything for one request, one parse, one frame of a game), an **arena** hands out pieces of one big block and frees them all at once. No per-object `free`, so no leaks or double frees inside it. The C track's outlined module C8 builds one.
