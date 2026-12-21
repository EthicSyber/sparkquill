---
title: "C2: wordfreq, a word counter"
group: "Part 1: First tools"
summary: Build wordfreq, which finds the most common words in any text, and learn malloc and free, structs and pointers to structs, linked lists, your own hash table, and sorting with qsort.
---
## What you'll build

`wordfreq` reads text files (or standard input) and lists the most common words:

```text
$ wordfreq -n 3 story.txt
10 words, 7 different
      4  the
      1  and
      1  bone
$ curl -s https://raw.githubusercontent.com/python/cpython/main/LICENSE | wordfreq -n 5
2129 words, 442 different
     90  the
     86  or
     66  1
     66  of
     54  and
```

Python has `collections.Counter` and C# has `Dictionary<string, int>`. C has neither, so you'll build the data structure underneath them: a **hash table**. It's the most useful structure in programming, and building one is the best way to get comfortable with pointers and memory.

## What you'll learn

- `malloc`, `calloc`, `free`, and who owns each allocation
- Structs, pointers to structs and the `->` operator
- Linked lists, the building block of the table's buckets
- Hash functions (FNV-1a) and why the table size is a power of two
- Growing a table when it fills up (rehashing)
- Sorting any array with `qsort` and a comparison function
- Splitting a program into a header, an implementation and a test

## Step 1: memory you ask for

Local variables live on the **stack** and vanish when the function returns. When you don't know the size ahead of time, or data must outlive the function, ask for **heap** memory with `malloc` and give it back with `free`:

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static char *copy_string(const char *s) {
    size_t len = strlen(s);
    char *p = malloc(len + 1);        // + 1 for the '\0' at the end
    if (p == NULL) return NULL;       // malloc can fail: always check
    memcpy(p, s, len + 1);
    return p;                         // the caller now owns p
}

int main(void) {
    char *word = copy_string("hello");
    if (!word) return 1;
    printf("%s\n", word);
    free(word);                       // the owner frees it, exactly once
    return 0;
}
```

The rule that keeps C programs correct: **every allocation has one owner**, and the owner frees it exactly once. Write down who owns what in comments and headers. See [dynamic memory](/c-reference/dynamic-memory) for `calloc`, `realloc` and the common mistakes.

## Step 2: a struct per word

Each distinct word needs its text, its count, and a link to the next entry in the same bucket:

```c
#include <stddef.h>

struct entry {
    char *word;             // owned by the table
    size_t count;
    struct entry *next;     // the next entry in the same bucket, or NULL
};
```

A struct can contain a pointer to its own type: that's a **linked list**. Given `struct entry *e`, use `e->count` to reach a field; it means `(*e).count`. See [structs, unions and enums](/c-reference/structs-unions-and-enums).

## Step 3: hashing

A **hash function** turns a string into a big number. The table keeps an array of **buckets**; the hash, reduced to the array size, picks a bucket. Equal strings always land in the same bucket, so a lookup only compares against the few entries there instead of every word.

```c
#include <stdint.h>
#include <stdio.h>

/* FNV-1a: XOR each byte in, then multiply by a large prime. */
static uint64_t hash(const char *s) {
    uint64_t h = 14695981039346656037u;
    for (; *s; s++) {
        h ^= (unsigned char)*s;
        h *= 1099511628211u;
    }
    return h;
}

int main(void) {
    const char *words[] = {"cat", "dog", "cats"};
    for (int i = 0; i < 3; i++)
        printf("%-5s %016llx  bucket %llu of 64\n", words[i],
               (unsigned long long)hash(words[i]), (unsigned long long)(hash(words[i]) & 63));
    return 0;
}
```

When the number of buckets is a power of two, `h & (n - 1)` is the same as `h % n` but cheaper. Unsigned overflow in `h *= ...` is fine: unsigned arithmetic **wraps** by definition (it's signed overflow that is undefined).

> [!NOTE]
> FNV-1a is fast and well spread for short keys, which is right for a word counter. A table that stores keys chosen by an attacker (say, HTTP headers) should use a **keyed** hash such as SipHash, or an attacker can send keys that all collide and make every lookup slow.

## Step 4: find and add

Lookup walks the bucket's list:

```c
// table.c (excerpt)
static struct entry *find(const struct table *t, const char *word, uint64_t h) {
    for (struct entry *e = t->buckets[h & (t->nbuckets - 1)]; e; e = e->next)
        if (strcmp(e->word, word) == 0) return e;
    return NULL;
}
```

Adding a new word allocates an entry and a copy of the text, then pushes the entry on the front of its bucket's list. If either allocation fails, free whichever one succeeded (`free(NULL)` is a safe no-op) and report the failure.

> [!PITFALL]
> Store a **copy** of each word, not the pointer you were given. `count_words` reuses one buffer for every word it reads; if the table kept that pointer, every entry would point at the same, constantly changing, text.

## Step 5: growing

With a fixed number of buckets, lists get longer as words arrive and lookups slow down. Keep the **load factor** (entries ÷ buckets) under 0.75 by doubling the bucket array and moving every entry to its new bucket:

```c
// table.c (excerpt)
static int grow(struct table *t) {
    size_t n = t->nbuckets * 2;
    struct entry **b = calloc(n, sizeof *b);      // calloc zeroes: every bucket starts NULL
    if (!b) return -1;
    for (size_t i = 0; i < t->nbuckets; i++) {
        struct entry *e = t->buckets[i];
        while (e) {
            struct entry *next = e->next;         // save it: we are about to change e->next
            size_t j = hash(e->word) & (n - 1);
            e->next = b[j];
            b[j] = e;
            e = next;
        }
    }
    free(t->buckets);
    t->buckets = b;
    t->nbuckets = n;
    return 0;
}
```

Entries themselves don't move, only the links between them. Doubling keeps the average cost of an insert constant, the same trick C#'s `Dictionary` and Python's `dict` use.

## Step 6: sorting with qsort

To print the top words, collect pointers to every entry into an array and sort it. `qsort` sorts any array; you give it a function that compares two elements and returns negative, zero or positive:

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct pair { const char *word; size_t count; };

static int by_count_then_word(const void *a, const void *b) {
    const struct pair *x = a, *y = b;
    if (x->count != y->count) return x->count < y->count ? 1 : -1;   // higher first
    return strcmp(x->word, y->word);                                  // ties: A to Z
}

int main(void) {
    struct pair p[] = {{"dog", 2}, {"the", 4}, {"cat", 2}, {"end", 1}};
    size_t n = sizeof p / sizeof p[0];
    qsort(p, n, sizeof p[0], by_count_then_word);
    for (size_t i = 0; i < n; i++) printf("%zu %s\n", p[i].count, p[i].word);
    return 0;
}
```

```text
4 the
2 cat
2 dog
1 end
```

> [!PITFALL]
> Don't write `return y->count - x->count;`. With `size_t` the subtraction wraps to a huge number instead of going negative, and with `int` it can overflow. Compare and return -1, 0 or 1.

In the project the array holds **pointers** to entries (`struct entry **`), so each `void *` the comparator receives points at a pointer: `*(const struct entry *const *)a`.

## Step 7: reading words

`count_words` reads one character at a time with `getc`. Letters and digits extend the current word (lowercased with `tolower`), an apostrophe inside a word is kept (`dog's`), and anything else ends the word. Words longer than 63 characters are cut so they always fit the fixed buffer.

`isalnum` and `tolower` take an `int` that must be `EOF` or fit in `unsigned char`; the value from `getc` always does. Bytes of UTF-8 text such as `é` are not letters in the default "C" locale, so `café` splits into `caf`: fine for English logs and source code, and a good challenge below.

## Practice

**1.** What does this print, and what's the bug?

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
    char *a = malloc(6);
    if (!a) return 1;
    strcpy(a, "hello");
    char *b = a;
    free(a);
    printf("%s\n", b);
    return 0;
}
```

:::answer
It may print `hello`, garbage, or crash: `b` points at the same memory as `a`, and that memory was freed. This is a **use after free**. Copying a pointer does not copy the data, so after `free(a)` every copy is dangling. GCC 12+ warns about this one (`-Wuse-after-free`) and ASan reports `heap-use-after-free` at run time.
:::

**2.** Add `table_remove(struct table *t, const char *word)` that deletes a word and frees its memory.

:::hint
Walk the bucket with a pointer to the previous link, `struct entry **link = &t->buckets[i]`. When `(*link)` matches, save it, set `*link = (*link)->next`, then free the word and the entry.
:::

:::solution
```c
// table.c (excerpt)
int table_remove(struct table *t, const char *word) {
    struct entry **link = &t->buckets[hash(word) & (t->nbuckets - 1)];
    for (; *link; link = &(*link)->next) {
        if (strcmp((*link)->word, word) == 0) {
            struct entry *gone = *link;
            *link = gone->next;          // unlink first
            free(gone->word);
            free(gone);
            t->size--;
            return 1;
        }
    }
    return 0;
}
```

The pointer-to-pointer means removing the first entry in a bucket needs no special case.
:::

**3.** Why does `table_init` use `calloc` for the buckets instead of `malloc`?

:::answer
Every bucket must start as `NULL` (an empty list). `calloc` returns zeroed memory, and on every platform you'll meet, all-zero bits is a null pointer. With `malloc` the array would hold garbage that the code would follow as pointers.
:::

## Project solution

> [!PROJECT]
> Build `wordfreq`:
> 1. a hash table in `table.h` / `table.c` with `table_init`, `table_add`, `table_get`, `table_sorted` and `table_free`, which grows at 75% full;
> 2. `wordfreq [-n TOP] [FILE...]` prints the total and distinct word counts, then the top words (default 10), highest count first and ties A to Z;
> 3. words are lowercased runs of letters and digits, keeping apostrophes inside a word;
> 4. missing files print an error, the rest are still counted, and the exit code is 1;
> 5. `make test` runs unit tests under ASan and UBSan, and Valgrind reports no leaks.

:::hint
Free in the reverse order of ownership: each entry's word, then the entry, then the bucket array. `table_sorted` returns an array of pointers **into** the table, so free that array but not what it points to, and before the table itself.
:::

:::solution Project solution
`table.h`:

```c
// table.h - a hash table from words to counts
#ifndef TABLE_H
#define TABLE_H
#include <stddef.h>

struct entry {
    char *word;             // owned by the table
    size_t count;
    struct entry *next;     // the next entry in the same bucket
};

struct table {
    struct entry **buckets;
    size_t nbuckets;        // always a power of two
    size_t size;            // number of distinct words
};

int table_init(struct table *t);                    // 0 on success, -1 if out of memory
int table_add(struct table *t, const char *word);   // count one more; 0 or -1
size_t table_get(const struct table *t, const char *word);
void table_free(struct table *t);

/* Returns a new array of pointers to every entry, sorted by count (highest first)
   then by word. The caller frees the array (not the entries). NULL if out of memory. */
struct entry **table_sorted(const struct table *t);

#endif
```

`table.c`:

```c
// table.c
#include "table.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

enum { INITIAL_BUCKETS = 64 };

/* FNV-1a: a simple, well-spread hash for short strings. */
static uint64_t hash(const char *s) {
    uint64_t h = 14695981039346656037u;
    for (; *s; s++) {
        h ^= (unsigned char)*s;
        h *= 1099511628211u;
    }
    return h;
}

int table_init(struct table *t) {
    t->buckets = calloc(INITIAL_BUCKETS, sizeof *t->buckets);
    t->nbuckets = INITIAL_BUCKETS;
    t->size = 0;
    return t->buckets ? 0 : -1;
}

static struct entry *find(const struct table *t, const char *word, uint64_t h) {
    for (struct entry *e = t->buckets[h & (t->nbuckets - 1)]; e; e = e->next)
        if (strcmp(e->word, word) == 0) return e;
    return NULL;
}

/* Doubles the bucket array and moves every entry to its new bucket. */
static int grow(struct table *t) {
    size_t n = t->nbuckets * 2;
    struct entry **b = calloc(n, sizeof *b);
    if (!b) return -1;
    for (size_t i = 0; i < t->nbuckets; i++) {
        struct entry *e = t->buckets[i];
        while (e) {
            struct entry *next = e->next;
            size_t j = hash(e->word) & (n - 1);
            e->next = b[j];
            b[j] = e;
            e = next;
        }
    }
    free(t->buckets);
    t->buckets = b;
    t->nbuckets = n;
    return 0;
}

int table_add(struct table *t, const char *word) {
    uint64_t h = hash(word);
    struct entry *e = find(t, word, h);
    if (e) {
        e->count++;
        return 0;
    }
    if (t->size + 1 > t->nbuckets * 3 / 4) {      // keep chains short: grow at 75% full
        if (grow(t) != 0) return -1;
    }
    e = malloc(sizeof *e);
    size_t len = strlen(word);
    char *copy = malloc(len + 1);
    if (!e || !copy) {
        free(e);
        free(copy);
        return -1;
    }
    memcpy(copy, word, len + 1);
    size_t i = h & (t->nbuckets - 1);
    *e = (struct entry){ .word = copy, .count = 1, .next = t->buckets[i] };
    t->buckets[i] = e;
    t->size++;
    return 0;
}

size_t table_get(const struct table *t, const char *word) {
    const struct entry *e = find(t, word, hash(word));
    return e ? e->count : 0;
}

void table_free(struct table *t) {
    for (size_t i = 0; i < t->nbuckets; i++) {
        struct entry *e = t->buckets[i];
        while (e) {
            struct entry *next = e->next;
            free(e->word);
            free(e);
            e = next;
        }
    }
    free(t->buckets);
    *t = (struct table){0};
}

static int by_count_then_word(const void *a, const void *b) {
    const struct entry *x = *(const struct entry *const *)a;
    const struct entry *y = *(const struct entry *const *)b;
    if (x->count != y->count) return x->count < y->count ? 1 : -1;   // higher counts first
    return strcmp(x->word, y->word);
}

struct entry **table_sorted(const struct table *t) {
    struct entry **all = malloc((t->size ? t->size : 1) * sizeof *all);
    if (!all) return NULL;
    size_t n = 0;
    for (size_t i = 0; i < t->nbuckets; i++)
        for (struct entry *e = t->buckets[i]; e; e = e->next)
            all[n++] = e;
    qsort(all, n, sizeof *all, by_count_then_word);
    return all;
}
```

`wordfreq.c`:

```c
// wordfreq.c - the most common words in text files
#include <ctype.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "table.h"

enum { EXIT_USAGE = 2, MAX_WORD = 64 };

/* Reads words (letters, digits and apostrophes inside a word) from f, lowercased, into t.
   Longer words are cut at MAX_WORD - 1 characters. Returns 0, or -1 on error. */
static int count_words(FILE *f, struct table *t, size_t *total) {
    char word[MAX_WORD];
    size_t len = 0;
    int ch;
    do {
        ch = getc(f);
        if (ch != EOF && (isalnum(ch) || (ch == '\'' && len > 0))) {
            if (len < MAX_WORD - 1) word[len++] = (char)tolower(ch);
            continue;
        }
        while (len > 0 && word[len - 1] == '\'') len--;          // "dogs'" counts as "dogs"
        if (len > 0) {
            word[len] = '\0';
            if (table_add(t, word) != 0) return -1;
            (*total)++;
            len = 0;
        }
    } while (ch != EOF);
    return ferror(f) ? -1 : 0;
}

int main(int argc, char **argv) {
    long top = 10;
    int first = 1;
    if (argc > 2 && strcmp(argv[1], "-n") == 0) {
        char *end;
        errno = 0;
        top = strtol(argv[2], &end, 10);
        if (errno || *end || top < 1) {
            fprintf(stderr, "wordfreq: -n needs a positive number\n");
            return EXIT_USAGE;
        }
        first = 3;
    } else if (argc > 1 && argv[1][0] == '-' && argv[1][1] != '\0') {
        fprintf(stderr, "usage: wordfreq [-n TOP] [FILE...]\n");
        return EXIT_USAGE;
    }

    struct table t;
    if (table_init(&t) != 0) { perror("wordfreq"); return EXIT_FAILURE; }
    size_t total = 0;
    int status = EXIT_SUCCESS;

    if (first == argc) {
        if (count_words(stdin, &t, &total) != 0) { perror("wordfreq: stdin"); status = EXIT_FAILURE; }
    }
    for (int i = first; i < argc; i++) {
        FILE *f = fopen(argv[i], "r");
        if (!f) {
            fprintf(stderr, "wordfreq: %s: %s\n", argv[i], strerror(errno));
            status = EXIT_FAILURE;
            continue;
        }
        if (count_words(f, &t, &total) != 0) {
            fprintf(stderr, "wordfreq: %s: read error or out of memory\n", argv[i]);
            status = EXIT_FAILURE;
        }
        fclose(f);
    }

    struct entry **sorted = table_sorted(&t);
    if (!sorted) { perror("wordfreq"); table_free(&t); return EXIT_FAILURE; }
    printf("%zu words, %zu different\n", total, t.size);
    for (size_t i = 0; i < t.size && i < (size_t)top; i++)
        printf("%7zu  %s\n", sorted[i]->count, sorted[i]->word);
    free(sorted);
    table_free(&t);
    return status;
}
```

`test_table.c`:

```c
// test_table.c
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "table.h"

int main(void) {
    struct table t;
    assert(table_init(&t) == 0);
    assert(table_get(&t, "missing") == 0);

    assert(table_add(&t, "cat") == 0);
    assert(table_add(&t, "dog") == 0);
    assert(table_add(&t, "cat") == 0);
    assert(table_get(&t, "cat") == 2);
    assert(table_get(&t, "dog") == 1);
    assert(t.size == 2);

    // Enough distinct words to force several resizes.
    char word[32];
    for (int i = 0; i < 10000; i++) {
        snprintf(word, sizeof word, "w%d", i);
        assert(table_add(&t, word) == 0);
    }
    assert(t.size == 10002);
    assert(t.nbuckets >= 10002 * 4 / 3);
    assert(table_get(&t, "w9999") == 1);
    assert(table_get(&t, "cat") == 2);

    struct entry **s = table_sorted(&t);
    assert(s != NULL);
    assert(strcmp(s[0]->word, "cat") == 0);       // highest count first
    assert(strcmp(s[1]->word, "dog") == 0);       // then ties sorted by word
    assert(strcmp(s[2]->word, "w0") == 0);
    free(s);

    table_free(&t);
    assert(t.buckets == NULL && t.size == 0);
    puts("all tests passed");
    return 0;
}
```

`Makefile` (recipe lines start with a tab):

```makefile
# Makefile
CC      ?= cc
CFLAGS  ?= -std=c17 -Wall -Wextra -Wpedantic -O2 -g
SAN     := -std=c17 -Wall -Wextra -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all

.PHONY: all test clean

all: wordfreq

wordfreq: wordfreq.c table.c table.h
	$(CC) $(CFLAGS) wordfreq.c table.c -o $@

test: test_table.c table.c table.h
	$(CC) $(SAN) test_table.c table.c -o test_table
	./test_table

clean:
	rm -f wordfreq test_table
```

```bash
make test                         # all tests passed
make && ./wordfreq -n 5 *.c
valgrind --leak-check=full ./wordfreq table.c    # Linux: "All heap blocks were freed"
```
:::

> [!CHALLENGE]
> Add `-s FILE` to skip **stop words** (the, and, of...) listed one per line in FILE: load them into a second table and skip any word found there. Then make the counter UTF-8 aware: treat any byte `>= 0x80` as part of a word, so `café` stays whole.

## Quick reference

| Need | Use |
|---|---|
| Memory of any size | `T *p = malloc(n * sizeof *p);` then check for `NULL` |
| Zeroed memory | `calloc(n, sizeof *p)` (also checks `n * size` for overflow) |
| Give it back | `free(p);` once, by its owner; `free(NULL)` is fine |
| Copy a string | `malloc(strlen(s) + 1)` then `memcpy`, or POSIX `strdup` |
| Field through a pointer | `e->count` |
| Hash to bucket (power-of-two size) | `h & (n - 1)` |
| Sort anything | `qsort(arr, n, sizeof arr[0], cmp)` |
| Comparator | `int cmp(const void *a, const void *b)` returning <0, 0, >0 |
| Find leaks | ASan (`-fsanitize=address`) or `valgrind --leak-check=full` |

## Self-check

**Q1.** Why does `table_add` copy each word instead of storing the pointer it was given?

:::answer
The caller's buffer is reused for the next word (and may be on the stack). Storing its address would make every entry point at the same memory, which changes with each word and becomes invalid when the caller returns. The table owns its own copies and frees them in `table_free`.
:::

**Q2.** What does the load factor control, and what happens if a table never grows?

:::answer
Load factor is entries per bucket. Without growing, each bucket's list keeps getting longer, so lookups go from about one comparison to many: with 64 buckets and 100,000 different words, each list holds about 1,500 entries. Doubling at 75% keeps lists short and lookups fast.
:::

**Q3.** `wordfreq` exits normally but Valgrind says "definitely lost: 7 bytes in 1 blocks". Where would you look?

:::answer
At the stack Valgrind prints for that block: it shows the `malloc` call that made it. 7 bytes suggests a 6-letter word plus its terminator, so the likely bug is a word copy that wasn't freed, for example in `table_free` or on the failure path in `table_add`.
:::
