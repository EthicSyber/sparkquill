---
title: "C8: an arena allocator"
group: "Part 4: Memory and shipping"
summary: Write your own memory allocator, an arena that frees everything at once, and learn alignment, how malloc works, memory layout, and how to benchmark C code.
---
## What you'll build

Programs that parse things (a compiler, a JSON reader, a request handler) make thousands of small allocations that all die at the same moment: when the file is done, or the request has been answered. Freeing each one separately is slow and easy to get wrong. An **arena** (also called a region or bump allocator) hands out memory by moving a pointer forward, and frees everything in one call:

```c
// main.c
#include <stdio.h>
#include "arena.h"

struct point { double x, y; };

int main(void) {
    arena a;
    arena_init(&a, 0);
    char *name = arena_strdup(&a, "sensor-7");
    struct point *pts = ARENA_NEW(&a, struct point, 1000);
    if (!name || !pts) { fputs("out of memory\n", stderr); return 1; }
    for (int i = 0; i < 1000; i++) pts[i] = (struct point){i * 0.5, i * 2.0};
    printf("%s: %zu bytes in use, last point (%.1f, %.1f)\n", name, a.used_total, pts[999].x, pts[999].y);
    arena_free(&a);                     // one call frees the name and all 1000 points
    return 0;
}
```

```text
sensor-7: 16009 bytes in use, last point (499.5, 1998.0)
```

You'll write the library (`arena.h` and `arena.c`, about 150 lines), make AddressSanitizer understand it so it still catches overflows, and benchmark it against `malloc`:

```text
$ make bench
1000000 nodes + 1000000 strings, best of 5 rounds
malloc/free     44.2 ms  ( 22.1 ns per allocation)
arena           15.0 ms  (  7.5 ns per allocation)
arena is 2.9x faster
```

Arenas aren't exotic: compilers (GCC's obstacks, Clang's `BumpPtrAllocator`), game engines (per-frame memory), web servers (Apache and nginx memory pools) and databases (PostgreSQL's memory contexts) all use them.

## What you'll learn

- What `malloc` and `free` do underneath, and what they cost
- Alignment: `alignof`, `max_align_t`, and rounding an address up safely
- Growing an arena in blocks, so allocations never move
- Overflow-proof size arithmetic for an allocator
- Telling ASan about your allocator with its poisoning interface
- Benchmarking with `clock_gettime`, and why the first result can mislead

## What malloc does

`malloc` has to handle any size, in any order, freed at any time. glibc's allocator keeps a small header before every block and rounds sizes up, so on 64-bit Linux the smallest allocation takes 32 bytes:

```c
#define _GNU_SOURCE
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    char *a = malloc(1), *b = malloc(1), *c = malloc(24), *d = malloc(25);
    printf("usable: %zu %zu %zu, gap a->b %td\n", malloc_usable_size(a), malloc_usable_size(c),
           malloc_usable_size(d), b - a);
    free(a); free(b); free(c); free(d);
    return 0;
}
```

```text
usable: 24 24 40, gap a->b 32
```

One byte requested, 24 usable, 32 used. `free` then has to find the block's size from its header, merge it with free neighbours, and file it in the right list for reuse. In a multi-threaded program it may also take a lock. That's fast (tens of nanoseconds), but it adds up over millions of calls, and every allocation needs a matching `free` on every path. (`malloc_usable_size` is a glibc extension, used here only to look inside.)

An arena makes a different deal: **no individual `free`**. In exchange, allocation is an addition and a comparison, there's no per-object header, and cleanup is one call that can't leak.

## Step 1: alignment

Every type has an **alignment**: its address must be a multiple of that number. On most 64-bit systems:

```c
#include <stdalign.h>
#include <stddef.h>
#include <stdio.h>

int main(void) {
    printf("char %zu, short %zu, int %zu, double %zu, void* %zu, max_align_t %zu\n",
           alignof(char), alignof(short), alignof(int), alignof(double), alignof(void *),
           alignof(max_align_t));
    return 0;
}
```

```text
char 1, short 2, int 4, double 8, void* 8, max_align_t 16
```

`max_align_t` is the type with the strictest alignment among the basic types, and `malloc` always returns memory aligned for it. A misaligned access is undefined behaviour: on x86 it's usually only slower, but on some ARM and RISC-V systems it traps, and UBSan reports it everywhere.

To align the next address up to `align` (a power of two), the arena works out how many bytes to skip:

```c
#include <stddef.h>
#include <stdint.h>

/* Bytes to add to p to reach the next multiple of align (a power of two). */
size_t padding_for(uintptr_t p, size_t align) {
    return (size_t)(-p & (align - 1));
}
```

`align - 1` is a mask of the low bits (for 8 it's `0b111`). `-p` (unsigned, so it wraps) has exactly the low bits needed to reach the next multiple: for `p = 0x1003` and `align = 8`, `-p & 7` is 5, and `0x1003 + 5 = 0x1008`. If `p` is already aligned the result is 0. A request for an alignment that isn't a power of two is refused: `(align & (align - 1)) != 0` tests that.

## Step 2: blocks

The arena gets memory from `malloc` in big **blocks** (64 KiB by default) and hands out pieces of the current block:

```c
// arena.c (excerpt)
struct arena_block {
    struct arena_block *next;
    size_t size;                        /* bytes in data */
    size_t used;                        /* bytes of data handed out */
    max_align_t data[];                 /* max_align_t elements: data starts suitably aligned */
};
```

`data` is a **flexible array member**: the block is one `malloc` of `sizeof *b + size` bytes, with the header and the data together. Declaring it as an array of `max_align_t` makes the compiler place it at an offset aligned for anything.

When the current block is full, the arena allocates a new one and links it in front. Old blocks stay where they are, so **pointers into the arena never move**, unlike a buffer grown with `realloc`. A request larger than a block gets a block of its own, linked in behind the current one so the space left in the current block isn't wasted.

## Step 3: the allocation path

```c
// arena.c (excerpt)
if (size > SIZE_MAX - REDZONE) return NULL;
size_t need = size + REDZONE;       /* the object plus its poisoned gap (0 without ASan) */
struct arena_block *b = a->head;
size_t pad = b ? padding_for(b, align) : 0;
/* Does it fit in the current block? Written as subtractions so nothing can overflow. */
if (!b || pad > b->size - b->used || need > b->size - b->used - pad) {
    /* ... get a new block ... */
}
unsigned char *p = (unsigned char *)b->data + b->used + pad;
b->used += pad + need;
```

The same rule as the bounds checks in [C7](/tracks/c-foundations/c07-bmpfilter): compare against what's **left** (`b->size - b->used`), never `b->used + pad + size > b->size`, which a huge `size` could wrap past. `arena_alloc_array` checks `n > SIZE_MAX / size` before multiplying. The tests ask for `SIZE_MAX` bytes, and `SIZE_MAX / 2` elements of 4 bytes, and expect `NULL` back.

`ARENA_NEW(&a, T, n)` wraps it all so the size and alignment can't be mismatched:

```c
// arena.h (excerpt)
#define ARENA_NEW(a, T, n) ((T *)arena_alloc_array((a), (n), sizeof(T), alignof(T)))
```

## Step 4: reset and free

`arena_free` walks the block list and frees every block. `arena_reset` is the interesting one: it forgets every allocation but **keeps** the normal-sized blocks on a spare list, so the next round of allocations needs no `malloc` at all. A parser that handles one file, or a server that handles one request, per reset settles into using the same memory over and over.

> [!PITFALL]
> After `arena_reset` or `arena_free`, every pointer from the arena is dangling, exactly like after `free`. Structure the code so arena memory is only reachable from objects with the same lifetime: if something must outlive the reset, copy it out with `malloc` (or into a longer-lived arena) first.

## Step 5: make ASan see inside the arena

AddressSanitizer tracks `malloc` blocks. To ASan, an arena block is **one** 64 KiB allocation, so writing past the end of one arena object into the next is a perfectly valid write. With the poisoning code switched off, this bug goes unnoticed even in an ASan build:

```c
// overflow_demo.c
#include <stdio.h>
#include <string.h>
#include "arena.h"

int main(void) {
    arena a;
    arena_init(&a, 0);
    char *name = arena_alloc(&a, 8, 1);
    char *next = arena_alloc(&a, 8, 1);
    memcpy(name, "12345678", 8);                         /* fills it exactly: fine */
    name[8] = '\0';                                      /* one past the end: the bug */
    printf("%s %p\n", name, (void *)next);
    arena_free(&a);
    return 0;
}
```

```text
12345678 0x531000000828
```

`next` starts at exactly `name + 8`, so the bug silently overwrote the first byte of the next object. ASan has an interface for this case: `ASAN_POISON_MEMORY_REGION` marks bytes as off-limits and `ASAN_UNPOISON_MEMORY_REGION` opens them again. The arena:

- poisons a whole block when it's created and again on reset,
- unpoisons exactly the bytes of each allocation,
- leaves a 16-byte poisoned **redzone** after each allocation, only in ASan builds.

```c
// arena.c (excerpt)
#if defined(__SANITIZE_ADDRESS__)          /* GCC */
#define ARENA_ASAN 1
#elif defined(__has_feature)
#if __has_feature(address_sanitizer)       /* Clang */
#define ARENA_ASAN 1
#endif
#endif
```

Now the same program stops at the bug:

```text
==31012==ERROR: AddressSanitizer: use-after-poison on address 0x531000000828
WRITE of size 1 at 0x531000000828 thread T0
    #0 0x558e0224b581 in main overflow_demo.c:12
```

The poisoning also catches use after reset: reading an old pointer after `arena_reset` reports `use-after-poison` too. In a normal build the macros expand to nothing and the redzone is 0 bytes, so it costs nothing.

## Step 6: benchmark honestly

`bench.c` builds a linked list of a million nodes, each with its own copy of a word (two million allocations), reads it, and frees it, five times; it reports the best round. Four rules make the numbers mean something:

1. **Time with `CLOCK_MONOTONIC`**, which doesn't jump when the system clock changes.
2. **Use the results.** If nothing reads the list, the optimiser may delete the work; here both versions sum the word lengths and the totals must match.
3. **Run several rounds and take the best**, to remove one-off noise like the first page faults.
4. **Benchmark optimised builds.** At `-O0`, the arena's code isn't optimised but glibc's `malloc` (already compiled with optimisation) is, and the gap shrinks to 1.4x.

The first version of this arena gave its blocks back to `malloc` on every reset and allocated new ones in the next round. It measured **1.1x** faster than `malloc`, barely worth the trouble. Keeping the blocks on a spare list for reuse took it to **2.9x**. Returning big blocks to `malloc` and asking again isn't free: large requests take a slower path through the allocator than small ones, and new memory may have to be mapped in by the operating system. The lesson is more general than arenas: measure before and after each change, because the cost is often not where you expect.

> [!NOTE]
> Under ASan the gap is wider (5x in this benchmark), because ASan's `malloc` does extra bookkeeping for every call. Don't quote ASan numbers as real performance; do run your tests under it.

## Practice

**1.** What does `padding_for` return for `p = 0x2000` and `align = 16`, and for `p = 0x2009`?

:::answer
`0x2000` is already a multiple of 16, so 0. For `0x2009`, the next multiple of 16 is `0x2010`, so 7. Check: `-0x2009 & 15` keeps the low 4 bits of the two's-complement negation, which is `0b0111` = 7.
:::

**2.** Why must `arena_alloc` refuse an `align` larger than `alignof(max_align_t)`?

:::answer
Blocks come from `malloc`, which only guarantees `max_align_t` alignment, and `padding_for` only pads within a block. A new block's data is assumed aligned "for anything", which is only true up to `max_align_t`. Supporting bigger alignments (say 64 bytes for cache lines) would need `aligned_alloc` for blocks or extra padding at the start of a new block.
:::

**3.** Use an arena in [logwatch](/tracks/c-foundations/c04-logwatch): allocate the host records and user-name strings from it, and replace the cleanup loop with `arena_free`.

:::hint
The growable host array uses `realloc`, which an arena can't do. Either keep that one array on `malloc` and put the strings in the arena, or switch to a linked list of hosts allocated with `ARENA_NEW`, which never moves (and fixes the use-after-`realloc` trap from C4's self-check).
:::

**4.** Add `arena_mark` and `arena_rewind(a, mark)`: save a position, allocate temporary data, then free just that data.

:::solution
A mark records the current block and how much of it was used. Rewinding frees (or spares) blocks added since, then restores `used`:

```c
// arena.h (excerpt)
typedef struct { struct arena_block *block; size_t used; size_t used_total; } arena_mark_t;
arena_mark_t arena_mark(const arena *a);
void arena_rewind(arena *a, arena_mark_t m);
```

```c
// arena.c (excerpt)
arena_mark_t arena_mark(const arena *a) {
    return (arena_mark_t){a->head, a->head ? a->head->used : 0, a->used_total};
}

void arena_rewind(arena *a, arena_mark_t m) {
    while (a->head != m.block) {                     /* blocks added after the mark */
        struct arena_block *b = a->head;
        a->head = b->next;
        free(b);
    }
    if (a->head) {
        POISON((unsigned char *)a->head->data + m.used, a->head->used - m.used);
        a->head->used = m.used;
    }
    a->used_total = m.used_total;
}
```

Oversized blocks are linked **behind** the head, so a full version must also free oversized blocks inserted after the mark; the simplest fix is to give each block a sequence number and free every block numbered after the mark's. Test it: mark, allocate across several blocks, rewind, and check the next allocation returns the address you'd expect.
:::

## Project solution

> [!PROJECT]
> Build the `arena` library:
> 1. `arena_init`, `arena_alloc` (any power-of-two alignment up to `max_align_t`), `arena_alloc_array` with an overflow check, `arena_strdup`, `arena_reset` and `arena_free`, plus the `ARENA_NEW` macro;
> 2. blocks of a configurable size, oversized requests in their own block, reset keeping blocks for reuse;
> 3. ASan poisoning with redzones, compiled away in normal builds;
> 4. `make test` runs the unit tests under ASan and UBSan and proves ASan catches an overflow inside the arena;
> 5. `make bench` compares it with `malloc` for two million small allocations.

:::hint
Start with a single fixed block and no alignment, and test it. Add alignment next, then multiple blocks, then reset, then poisoning; run the tests after each.
:::

:::solution Project solution
`arena.h`:

```c
// arena.h - a region allocator: many small allocations, one free
#ifndef ARENA_H
#define ARENA_H
#include <stdalign.h>
#include <stddef.h>

struct arena_block;                     /* defined in arena.c */

typedef struct {
    struct arena_block *head;           /* the block being filled; older blocks follow */
    struct arena_block *spare;          /* empty blocks kept by arena_reset, used first */
    size_t block_size;                  /* usable bytes in each normal block */
    size_t used_total;                  /* bytes handed out since init or reset (statistics) */
} arena;

/* block_size 0 means the default (64 KiB). Allocates nothing until the first arena_alloc. */
void arena_init(arena *a, size_t block_size);

/* size bytes aligned to align (a power of two, at most alignof(max_align_t)), or NULL if
   out of memory or the request is invalid. The memory is not zeroed. size 0 returns a
   unique pointer that must not be used. */
void *arena_alloc(arena *a, size_t size, size_t align);

/* n elements of size bytes each, with an overflow check. */
void *arena_alloc_array(arena *a, size_t n, size_t size, size_t align);

/* A copy of s in the arena, or NULL. */
char *arena_strdup(arena *a, const char *s);

/* Forgets every allocation but keeps the normal-sized blocks for reuse, so filling the
   arena again needs no malloc. Old pointers become invalid. */
void arena_reset(arena *a);

/* Releases every block. The arena can be used again after arena_init. */
void arena_free(arena *a);

/* Allocate n objects of type T: int *xs = ARENA_NEW(&a, int, 100); */
#define ARENA_NEW(a, T, n) ((T *)arena_alloc_array((a), (n), sizeof(T), alignof(T)))

#endif
```

`arena.c`:

```c
// arena.c
#include "arena.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

/* Under AddressSanitizer, keep unused arena memory poisoned and leave a poisoned gap after
   every allocation, so an overflow into the next object is still reported. */
#if defined(__SANITIZE_ADDRESS__)
#define ARENA_ASAN 1
#elif defined(__has_feature)
#if __has_feature(address_sanitizer)
#define ARENA_ASAN 1
#endif
#endif

#ifdef ARENA_ASAN
#include <sanitizer/asan_interface.h>
enum { REDZONE = 16 };
#define POISON(p, n) ASAN_POISON_MEMORY_REGION((p), (n))
#define UNPOISON(p, n) ASAN_UNPOISON_MEMORY_REGION((p), (n))
#else
enum { REDZONE = 0 };
#define POISON(p, n) ((void)(p), (void)(n))
#define UNPOISON(p, n) ((void)(p), (void)(n))
#endif

enum { DEFAULT_BLOCK = 64 * 1024 };

struct arena_block {
    struct arena_block *next;
    size_t size;                        /* bytes in data */
    size_t used;                        /* bytes of data handed out (plus alignment and redzones) */
    max_align_t data[];                 /* max_align_t elements: data starts suitably aligned */
};

void arena_init(arena *a, size_t block_size) {
    a->head = a->spare = NULL;
    a->block_size = block_size ? block_size : DEFAULT_BLOCK;
    a->used_total = 0;
}

static struct arena_block *new_block(size_t size) {
    if (size > SIZE_MAX - sizeof(struct arena_block)) return NULL;
    struct arena_block *b = malloc(sizeof *b + size);
    if (!b) return NULL;
    b->next = NULL;
    b->size = size;
    b->used = 0;
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC diagnostic push                       /* GCC thinks poisoning reads the new memory */
#pragma GCC diagnostic ignored "-Wmaybe-uninitialized"
#endif
    POISON(b->data, size);
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC diagnostic pop
#endif
    return b;
}

/* Bytes to skip from `used` so that data + used is a multiple of align. */
static size_t padding_for(const struct arena_block *b, size_t align) {
    uintptr_t p = (uintptr_t)((const unsigned char *)b->data + b->used);
    return (size_t)(-p & (align - 1));  /* distance up to the next multiple of align */
}

void *arena_alloc(arena *a, size_t size, size_t align) {
    if (align == 0 || (align & (align - 1)) != 0 || align > alignof(max_align_t)) return NULL;
    if (size > SIZE_MAX - REDZONE) return NULL;
    size_t need = size + REDZONE;       /* the object plus its poisoned gap (0 without ASan) */
    struct arena_block *b = a->head;
    size_t pad = b ? padding_for(b, align) : 0;
    /* Does it fit in the current block? Written as subtractions so nothing can overflow. */
    if (!b || pad > b->size - b->used || need > b->size - b->used - pad) {
        size_t want = need > a->block_size ? need : a->block_size;
        struct arena_block *nb;
        if (want == a->block_size && a->spare) {    /* reuse a block kept by arena_reset */
            nb = a->spare;
            a->spare = nb->next;
        } else if (!(nb = new_block(want))) {
            return NULL;
        }
        if (b && want > a->block_size) {
            /* An oversized block holds just this object; slot it in behind the current
               block so the space left in the current one isn't wasted. */
            nb->next = b->next;
            b->next = nb;
        } else {
            nb->next = b;
            a->head = nb;
        }
        b = nb;
        pad = 0;                        /* data is aligned for anything */
    }
    unsigned char *p = (unsigned char *)b->data + b->used + pad;
    b->used += pad + need;
    a->used_total += size;
    UNPOISON(p, size);
    return p;
}

void *arena_alloc_array(arena *a, size_t n, size_t size, size_t align) {
    if (size != 0 && n > SIZE_MAX / size) return NULL;
    return arena_alloc(a, n * size, align);
}

char *arena_strdup(arena *a, const char *s) {
    size_t n = strlen(s) + 1;
    char *copy = arena_alloc(a, n, 1);
    if (copy) memcpy(copy, s, n);
    return copy;
}

void arena_reset(arena *a) {
    /* Normal blocks go to the spare list, emptied and poisoned again; oversized ones are freed. */
    for (struct arena_block *b = a->head, *next; b; b = next) {
        next = b->next;
        if (b->size != a->block_size) { free(b); continue; }
        b->used = 0;
        POISON(b->data, b->size);
        b->next = a->spare;
        a->spare = b;
    }
    a->head = NULL;
    a->used_total = 0;
}

static void free_list(struct arena_block *b) {
    while (b) {
        struct arena_block *next = b->next;
        free(b);
        b = next;
    }
}

void arena_free(arena *a) {
    free_list(a->head);
    free_list(a->spare);
    a->head = a->spare = NULL;
    a->used_total = 0;
}
```

`test_arena.c`:

```c
// test_arena.c
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "arena.h"

static int aligned(const void *p, size_t align) { return ((uintptr_t)p & (align - 1)) == 0; }

int main(void) {
    arena a;
    arena_init(&a, 256);                                 /* small blocks to exercise growth */

    /* alignment for every basic type, after odd-sized allocations */
    for (int i = 0; i < 50; i++) {
        char *c = arena_alloc(&a, 1 + (size_t)i % 7, 1);
        double *d = ARENA_NEW(&a, double, 1);
        long long *ll = ARENA_NEW(&a, long long, 3);
        max_align_t *m = ARENA_NEW(&a, max_align_t, 1);
        assert(c && d && ll && m);
        assert(aligned(d, alignof(double)) && aligned(ll, alignof(long long)));
        assert(aligned(m, alignof(max_align_t)));
        *d = 1.5;
        ll[2] = 42;
        c[0] = 'x';
    }

    /* objects never move or overlap: fill many, then check them all */
    int *xs[200];
    for (int i = 0; i < 200; i++) {
        xs[i] = ARENA_NEW(&a, int, 10);
        for (int k = 0; k < 10; k++) xs[i][k] = i * 10 + k;
    }
    for (int i = 0; i < 200; i++)
        for (int k = 0; k < 10; k++) assert(xs[i][k] == i * 10 + k);

    /* strings */
    char *s = arena_strdup(&a, "hello, arena");
    assert(s && strcmp(s, "hello, arena") == 0);
    assert(strcmp(arena_strdup(&a, ""), "") == 0);

    /* bigger than a block: gets its own block, and the current block keeps filling */
    char *big = arena_alloc(&a, 10000, 16);
    assert(big && aligned(big, 16));
    memset(big, 'b', 10000);
    char *after = arena_alloc(&a, 8, 1);
    assert(after);
    memset(after, 'a', 8);
    assert(big[9999] == 'b');

    /* bad requests */
    assert(arena_alloc(&a, 8, 3) == NULL);               /* not a power of two */
    assert(arena_alloc(&a, 8, 0) == NULL);
    assert(arena_alloc(&a, 8, 2 * alignof(max_align_t)) == NULL);
    assert(arena_alloc_array(&a, SIZE_MAX / 2, 4, 4) == NULL);   /* n * size overflows */
    assert(arena_alloc(&a, SIZE_MAX, 1) == NULL);
    assert(arena_alloc(&a, SIZE_MAX - 8, 1) == NULL);

    /* reset keeps one block and starts again at its beginning */
    arena_reset(&a);
    assert(a.used_total == 0);
    char *first = arena_alloc(&a, 10, 1);
    arena_reset(&a);
    char *again = arena_alloc(&a, 10, 1);
    assert(first == again);

    arena_free(&a);
    arena_free(&a);                                      /* safe twice */

    arena b;                                             /* default block size */
    arena_init(&b, 0);
    for (int i = 0; i < 100000; i++) assert(ARENA_NEW(&b, int, 4));
    assert(b.used_total == (size_t)100000 * 4 * sizeof(int));
    arena_free(&b);

    puts("all tests passed");
    return 0;
}
```

`overflow_demo.c` is the program from Step 5. `bench.c`:

```c
// bench.c - many small allocations: malloc and free versus an arena
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "arena.h"

enum { NODES = 1000000, ROUNDS = 5 };

struct node {
    struct node *next;
    char *word;
};

static double seconds(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

static const char *words[] = {"arena", "allocator", "pointer", "alignment", "benchmark",
                              "a-much-longer-word-for-variety", "x", "malloc"};
enum { NWORDS = sizeof words / sizeof words[0] };

/* Builds a list of NODES nodes, each with its own copy of a word, then frees it all. */
static size_t with_malloc(void) {
    struct node *head = NULL;
    for (int i = 0; i < NODES; i++) {
        struct node *n = malloc(sizeof *n);
        const char *w = words[i % NWORDS];
        size_t len = strlen(w) + 1;
        n->word = malloc(len);
        if (!n || !n->word) { perror("malloc"); exit(1); }
        memcpy(n->word, w, len);
        n->next = head;
        head = n;
    }
    size_t total = 0;                                    /* use the data so it isn't optimised away */
    while (head) {
        struct node *next = head->next;
        total += strlen(head->word);
        free(head->word);
        free(head);
        head = next;
    }
    return total;
}

static size_t with_arena(arena *a) {
    struct node *head = NULL;
    for (int i = 0; i < NODES; i++) {
        struct node *n = ARENA_NEW(a, struct node, 1);
        if (!n || !(n->word = arena_strdup(a, words[i % NWORDS]))) { perror("arena"); exit(1); }
        n->next = head;
        head = n;
    }
    size_t total = 0;
    for (struct node *n = head; n; n = n->next) total += strlen(n->word);
    arena_reset(a);                                      /* "free" everything at once */
    return total;
}

int main(void) {
    double best_m = 1e9, best_a = 1e9;
    size_t check_m = 0, check_a = 0;
    arena a;
    arena_init(&a, 1 << 20);
    for (int r = 0; r < ROUNDS; r++) {
        double t0 = seconds();
        check_m = with_malloc();
        double t1 = seconds();
        check_a = with_arena(&a);
        double t2 = seconds();
        if (t1 - t0 < best_m) best_m = t1 - t0;
        if (t2 - t1 < best_a) best_a = t2 - t1;
    }
    arena_free(&a);
    if (check_m != check_a) { fputs("results differ!\n", stderr); return 1; }
    printf("%d nodes + %d strings, best of %d rounds\n", NODES, NODES, ROUNDS);
    printf("malloc/free  %7.1f ms  (%5.1f ns per allocation)\n", best_m * 1e3, best_m * 1e9 / (2.0 * NODES));
    printf("arena        %7.1f ms  (%5.1f ns per allocation)\n", best_a * 1e3, best_a * 1e9 / (2.0 * NODES));
    printf("arena is %.1fx faster\n", best_m / best_a);
    return 0;
}
```

`Makefile`:

```makefile
# Makefile
CC      ?= cc
CFLAGS  ?= -std=c17 -Wall -Wextra -Wpedantic -O2 -g
SAN     := -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all

.PHONY: all test bench clean

all: bench

bench: bench.c arena.c arena.h
	$(CC) $(CFLAGS) bench.c arena.c -o $@
	./bench

test: test_arena.c overflow_demo.c arena.c arena.h
	$(CC) $(SAN) test_arena.c arena.c -o test_arena
	./test_arena
	$(CC) $(SAN) overflow_demo.c arena.c -o overflow_demo
	@if ./overflow_demo 2> asan.log; then echo "ASan missed the overflow"; exit 1; fi
	@grep -q "use-after-poison" asan.log && echo "ASan caught the overflow inside the arena"
	@rm -f asan.log

clean:
	rm -f bench test_arena overflow_demo asan.log
```

```text
$ make test
...
./test_arena
all tests passed
ASan caught the overflow inside the arena
```
:::

> [!CHALLENGE]
> Write a **pool allocator** next to the arena: fixed-size objects (say, 48-byte tree nodes) with real `pool_free`, using a free list threaded through the freed objects themselves, so freeing and reallocating is a couple of pointer moves. Benchmark it against `malloc` with a workload that frees and allocates in random order, where an arena can't help.

## Quick reference

| Need | Use |
|---|---|
| A type's alignment | `alignof(T)` (`<stdalign.h>` in C17, a keyword in C23) |
| Strictest basic alignment | `alignof(max_align_t)` (`<stddef.h>`) |
| Is `x` a power of two? | `x != 0 && (x & (x - 1)) == 0` |
| Padding up to `align` | `-p & (align - 1)` for `uintptr_t p` |
| Header plus data in one block | a flexible array member: `max_align_t data[];` |
| Fits without overflow | `need <= size - used` (after checking `used <= size`) |
| `n * size` safely | refuse if `size != 0 && n > SIZE_MAX / size` |
| Teach ASan about your allocator | `ASAN_POISON_MEMORY_REGION`, `ASAN_UNPOISON_MEMORY_REGION` |
| Is ASan on? | `__SANITIZE_ADDRESS__` (GCC), `__has_feature(address_sanitizer)` (Clang) |
| Time code | `clock_gettime(CLOCK_MONOTONIC, ...)`, best of several runs, at `-O2` |

## Self-check

**Q1.** What does an arena give up compared with `malloc`, and what does it gain?

:::answer
It gives up freeing individual objects: memory comes back only on reset or free of the whole arena. It gains very fast allocation (an addition and a comparison), no per-object header, objects that never move, and cleanup that can't leak or double-free.
:::

**Q2.** Why doesn't ASan catch an overflow from one arena object into the next without the poisoning calls?

:::answer
ASan only knows about the `malloc` call that created the whole block. Both objects are inside that one valid allocation, so writing from one into the other looks like a legal write. Poisoning the unused bytes and leaving redzones between objects gives ASan the finer-grained picture.
:::

**Q3.** A program keeps a pointer from the arena after calling `arena_reset`, and later reads it. What happens?

:::answer
It's a dangling pointer, the arena version of use-after-free: the memory will be handed out again and overwritten by the next allocations. In an ASan build the reset re-poisons the block, so the read is reported as `use-after-poison`; in a normal build it silently reads whatever is there now.
:::

**Q4.** The benchmark at `-O0` shows the arena only 1.4x faster. Why is that misleading?

:::answer
At `-O0` your arena code isn't optimised at all, while glibc's `malloc` was compiled with optimisation when the library was built. The comparison is between unoptimised and optimised code, not between the two designs. Benchmark the build you'll ship, normally `-O2`.
:::
