---
title: "F3.5: The best code"
group: "Level 3: Engine (ashpack)"
summary: Make the shortest possible code for each block, find out why the textbook way breaks on real files, and let the program choose by counting bits.
decks: [c-lang]
labs: [linux-pipes-and-text]
tags: [c, algorithms, file-formats]
---
## What you'll build

```text
$ ashpack pack notes && ashpack info notes.gz
notes.gz: 1456270 bytes, unpacked 5000000 (29.1%)
  1 member, blocks: 0 stored, 0 fixed, 50 dynamic
$ gzip < notes | wc -c
1459088
```

That's 2,818 bytes less than gzip. Level pegging with a program that's more than thirty years old.

## What you'll learn

- How Huffman's method works
- An input that breaks the textbook version, and **package-merge**, which can keep a limit
- Deciding by cost and not by feeling
- An honest comparison with a well-known program

## Step 1: Huffman's idea

Which code makes a text as short as possible? David Huffman found the answer as a student in 1951. Take the two rarest symbols and join them. They'll differ only in their last bit. From now on, treat the pair as one symbol that's as frequent as both together. Repeat until only one is left.

```text
a: 5   b: 2   c: 1   d: 1

c + d       -> 2
b + (c+d)   -> 4
a + ...     -> 9

a 1 bit,  b 2 bits,  c and d 3 bits
```

9 letters need 5 + 4 + 3 + 3 = 15 bits, and not 18 with two bits for each. It's proven that no other code of this kind does better.

## Break it: the Fibonacci file

That's in every textbook, and it's easy to write:

```c
// naive.c - the way it's in every textbook: always join the two rarest ones
#include <stdio.h>

int main(void) {
    enum { N = 19 };
    long often[2 * N] = { 1, 1 }, sum = 0;
    int parent[2 * N] = { 0 }, longest = 0;
    for (int i = 2; i < N; i++) often[i] = often[i - 1] + often[i - 2];
    for (int i = 0; i < N; i++) sum += often[i];
    for (int made = N; made < 2 * N - 1; made++) {
        for (int k = 0; k < 2; k++) {
            int rarest = -1;
            for (int i = 0; i < made; i++)
                if (!parent[i] && (rarest < 0 || often[i] < often[rarest])) rarest = i;
            parent[rarest] = made;
            often[made] += often[rarest];
        }
    }
    for (int i = 0; i < N; i++) {
        int length = 0;
        for (int at = i; parent[at]; at = parent[at]) length++;
        if (length > longest) longest = length;
    }
    printf("%ld bytes, %d different ones, longest code: %d bits\n", sum, N, longest);
}
```

```text
$ ./naive
10945 bytes, 19 different ones, longest code: 18 bits
```

DEFLATE allows at most **15** bits. If the frequencies grow like 1, 1, 2, 3, 5, 8, then each new pair is always among the two rarest, and the codes get longer by one bit every time. For the small third code from F3.2, with its limit of 7 bits, far less is enough.

What does a program do with 18 bits in a place where 4 bits are written for the length? If it doesn't check, 18 becomes 2, and the file is destroyed. You notice when you need the backup. That's a bug that hides: normal texts almost never get there, and the unit test with "hello world" certainly doesn't.

> [!PITFALL]
> When a format has a limit, build an input on purpose that would go beyond it. Chance won't do it for you, and a file from the real world will do it at the worst time.

## Step 2: the best code within the limit

You could shorten the codes that are too long and lengthen others until it fits again. zlib does that, and the result is good, but not always the best. There's a method that gives the best one directly, **package-merge**:

```c
/* "Package-merge". In each round, a list is made of all symbols and of pairs from the list before, sorted by how
   often they occur. In the end, the first 2n - 2 entries of the last list are taken, and with a pair also the two
   entries it was made of. The length of a code is the number of times that its symbol was taken. */
void codes_lengths(const uint32_t *often, int count, int longest, uint8_t *lengths) {
    struct coin coins[MOST];
    uint32_t list[2 * MOST], pairs[MOST];
    bool is_pair[LONGEST_CODE][2 * MOST];
    int n = 0, npairs = 0;
    memset(lengths, 0, (size_t)count);
    for (int i = 0; i < count; i++)
        if (often[i] > 0) coins[n++] = (struct coin){ often[i], i };
    for (int i = 0; n < 2; i++)                         /* a code needs two sides */
        if (often[i] == 0) coins[n++] = (struct coin){ 0, i };
    qsort(coins, (size_t)n, sizeof coins[0], compare);

    for (int round = 0; round < longest; round++) {
        int c = 0, p = 0, size = 0;
        while (c < n || p < npairs) {
            bool pair = c == n || (p < npairs && pairs[p] < coins[c].often);
            is_pair[round][size] = pair;
            list[size++] = pair ? pairs[p++] : coins[c++].often;
        }
        npairs = size / 2;
        for (int i = 0; i < npairs; i++) pairs[i] = list[2 * i] + list[2 * i + 1];
    }
    int take = 2 * n - 2;
    for (int round = longest - 1; round >= 0; round--) {
        int npair = 0;
        for (int i = 0; i < take; i++) npair += is_pair[round][i];
        for (int i = 0; i < take - npair; i++) lengths[coins[i].symbol]++;
        take = 2 * npair;
    }
}
```

Think of it as shopping. Every symbol can be bought up to 15 times, and each time its code gets one bit longer. The price is how often it occurs. To have a valid code, you need to buy exactly `2n - 2` things in the end, as cheaply as possible.

In each round, there's a list of all symbols and of **pairs** from the round before, sorted by price. A pair stands for two things that you buy together one level deeper. There are 15 rounds, so no code gets longer than 15 bits. The limit isn't repaired afterwards. It's part of how the method works.

Two special cases are in here as well. If only one symbol occurs, or none at all, there are still two codes. The standard allows a single one, but some old unpackers fail with it. When you write files for the world, write what everybody understands.

`compare` looks at the symbol when two are equally frequent. Otherwise, `qsort` could sort them differently on a Mac than on Linux, and the same input would give two different files.

## Step 3: test it against something stupid

How do you check that a code is the **best** one? With a second program that's too slow for real use, but so simple that you can believe it. `test_codes.c` tries out every possible set of lengths for a few symbols, and compares the cost:

```c
/* Tries every length for every symbol. `left` is the room for codes that's still there, in units of the longest one. */
static uint64_t best_of_all(const uint32_t *often, int count, int longest, int left) {
    if (count == 0) return 0;
    uint64_t best = UINT64_MAX;
    for (int n = 1; n <= longest; n++) {
        int room = 1 << (longest - n);
        if (room > left) continue;
        uint64_t rest = best_of_all(often + 1, count - 1, longest, left - room);
        if (rest != UINT64_MAX && rest + (uint64_t)often[0] * (uint64_t)n < best) best = rest + (uint64_t)often[0] * (uint64_t)n;
    }
    return best;
}
```

It's the same idea as with zlib two lessons ago. There, someone else's program was the reference. Here we write it ourselves.

## Step 4: send the code as well

The unpacker needs the lengths, and they cost space: about 70 to 110 bytes for each block. `pack_sizes` is the opposite of `sizes_step` from F3.2, with "the same again" and "many zeros", and with a third code around it.

Is it worth it? For a block of 200 bytes, it isn't. So we don't guess. We work out what each kind costs, to the bit, and take the cheapest:

```c
/* How many bits the items need with these codes, without the extra bits, which are always the same */
static uint32_t cost(const struct ash_packer *p, const struct code_set *c) {
    uint32_t bits = 0;
    for (int i = 0; i < 286; i++) bits += p->often[i] * c->lengths[i];
    for (int i = 0; i < DISTANCE_CODES; i++) bits += p->often_distance[i] * c->distance_lengths[i];
    return bits;
}
```

```c
    uint32_t with_own = sizes.bits + cost(p, &own) + extra, with_fixed = cost(p, &fixed) + extra;
    uint32_t best = with_own < with_fixed ? with_own : with_fixed;

    if (p->raw <= WINDOW && (p->raw + 5) * 8 < best) {
        bits_put(w, 0, 2);
        write_stored(p);
```

This works without writing anything on trial, because we've counted how often each symbol occurs. Frequency times length, added up, is the size.

And how large should a block be? With small ones, the code fits its data better, but it has to be sent more often. We tried it out, with our text and with 5 MB from a folder of programs:

| Items per block | Text | Programs |
|---|---|---|
| 2,048 | 1,469,280 | 1,414,897 |
| 4,096 | 1,461,827 | 1,404,943 |
| 8,192 | 1,458,342 | 1,401,088 |
| **16,384** | **1,456,270** | **1,400,282** |
| 32,768 | 1,455,419 | 1,407,382 |
| 65,536 | 1,455,031 | 1,413,075 |

The text is much the same everywhere, so it likes large blocks. The folder changes from file to file. 16,384 is good for both. zlib also uses that number.

## Step 5: let the user choose

`-1` to `-9` are a tradition by now: from fast to small. Behind each there are only three numbers from the last lesson, how many places are looked at, which length is good enough, and whether to look ahead:

```c
    static const struct effort efforts[] = {
        { 4, 8, false }, { 8, 16, false }, { 16, 32, false }, { 16, 16, true }, { 32, 32, true },
        { 128, 128, true }, { 256, 128, true }, { 1024, 258, true }, { 4096, 258, true },
    };
```

## Step 6: compare honestly

| | ashpack | gzip |
|---|---|---|
| `-1` | 1,659,787 | 1,785,000 |
| `-6` | 1,456,270 | 1,459,088 |
| `-9` | 1,451,888 | 1,452,690 |

Smaller everywhere! But it isn't the whole story. For `-1`, ours is also slower, so it's no fair fight. In the next lesson, we measure the speed as well. And with 20 MB of zeros, gzip wins, with 19,446 bytes to 19,465. Random data goes to gzip too, by a hair.

If you ever publish such a table, say with which data, which versions and which settings, and show the lines where you lose. Others will find them anyway.

## Practice

**1.** Work out by hand: `a` 4 times, `b` 3, `c` 2, `d` 1. Which lengths does Huffman give, and how many bits is that for the text?

:::hint
Join `c` and `d` first. Then there are 4, 3 and 3.
:::

:::answer
`d + c` = 3. Then `b` and the pair are the rarest, together 6. Then `a` joins them, 10. So `a` has 1 bit, `b` has 2, `c` and `d` have 3. That's 4 + 6 + 6 + 3 = 19 bits. With two bits for each letter it would be 20.
:::

**2.** What would `codes_lengths` do with 20 symbols and a limit of 4?

:::answer
It can't work: with 4 bits there are only 16 codes. The function would give nonsense. In our case it can't happen, because 286 symbols fit into 15 bits, and 19 into 7. Such a condition should be in the comment of a function, and if the numbers come from outside, it has to be checked.
:::

**3.** Many files contain a part with text and then a part with pictures. How could a packer place its blocks better than after a fixed number of items?

:::answer
It could compare the frequencies of the last few thousand items with those of the block so far. If they've become very different, it ends the block there. Or it works out the cost for one common block and for two separate ones, and takes the cheaper way. `cost` is all you need for it.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.20)
project(ashpack VERSION 1.0.0 LANGUAGES C)

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE RelWithDebInfo CACHE STRING "Build type" FORCE)
endif()

option(SANITIZE "Stop at the first wrong read, write or calculation" OFF)
option(WERROR "Treat warnings as errors" OFF)
option(FUZZ "Build the fuzz targets (needs Clang and SANITIZE)" OFF)

add_compile_options(-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wstrict-prototypes)
if(WERROR)
  add_compile_options(-Werror)
endif()
if(SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
  add_link_options(-fsanitize=address,undefined)
endif()
if(FUZZ)
  add_compile_options(-fsanitize=fuzzer-no-link)
endif()

# The library. It gets bytes and gives bytes, and never touches a file or the screen.
add_library(core STATIC core/codes.c core/crc.c core/format.c core/huff.c core/match.c core/pack.c core/unpack.c)
target_include_directories(core PUBLIC core)

add_executable(ashpack app/main.c app/file.c)
target_link_libraries(ashpack PRIVATE core)
install(TARGETS ashpack)

# zlib is only needed to compare with it.
find_package(ZLIB)

enable_testing()
add_library(pieces STATIC tests/pieces.c)
target_include_directories(pieces PUBLIC tests)
target_link_libraries(pieces PUBLIC core)
set(TESTS unpack pack huff damage codes)
if(ZLIB_FOUND)
  list(APPEND TESTS zlib)
endif()
foreach(name ${TESTS})
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE pieces)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
if(ZLIB_FOUND)
  target_link_libraries(test_zlib PRIVATE ZLIB::ZLIB)
endif()
add_test(NAME program COMMAND sh ${CMAKE_SOURCE_DIR}/tests/program.sh $<TARGET_FILE:ashpack>)

if(FUZZ)
  foreach(name unpack pack)
    add_executable(fuzz_${name} fuzz/fuzz_${name}.c)
    target_link_libraries(fuzz_${name} PRIVATE core ZLIB::ZLIB)
    target_link_options(fuzz_${name} PRIVATE -fsanitize=fuzzer)
  endforeach()
endif()
```
:::

:::solution core/ashpack.h
```c
// ashpack.h - packs and unpacks gzip files (RFC 1951 and RFC 1952), piece by piece
#ifndef ASHPACK_H
#define ASHPACK_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum ash_status {
    ASH_OK,                             /* never returned; it's what the parts inside say to go on */
    ASH_DONE,                           /* all is packed or unpacked */
    ASH_NEED_INPUT,                     /* all input is used up: come back with more */
    ASH_NEED_ROOM,                      /* the output is full: empty it and come back */
    ASH_NOT_GZIP,                       /* from here on, it's an error, and it stays one */
    ASH_CUT,                            /* the input ends too early */
    ASH_DAMAGED,                        /* it breaks the rules of the format */
    ASH_WRONG_SUM,                      /* it could be unpacked, but isn't what was packed */
    ASH_UNKNOWN,                        /* a method or an option that isn't in the standard */
    ASH_TRAILING,                       /* something that isn't gzip follows after the end */
    ASH_TOO_LARGE                       /* more output than you've allowed */
};

struct ash_io {                         /* both move forward while the bytes are used */
    const uint8_t *in;
    size_t in_size;
    uint8_t *out;
    size_t out_size;
};

struct ash_facts {
    uint64_t in, out;                   /* bytes so far */
    unsigned members;                   /* a gzip file may be several, one after the other */
    unsigned stored, fixed, dynamic;    /* the three kinds of blocks */
};

const char *ash_text(enum ash_status s);

/* Call ash_unpack again and again, until it says ASH_DONE or an error. `last` means that nothing comes
   after this input. Never keeps more than about 100 kB, however large the file is. */
struct ash_unpacker *ash_unpacker_new(void);
enum ash_status ash_unpack(struct ash_unpacker *u, struct ash_io *io, bool last);
struct ash_facts ash_unpacker_facts(const struct ash_unpacker *u);

/* Stops with ASH_TOO_LARGE before giving out more than this. Without it, there's no limit. */
void ash_unpacker_limit(struct ash_unpacker *u, uint64_t bytes);
void ash_unpacker_free(struct ash_unpacker *u);

/* The same in the other direction. effort goes from 1 (fast) to 9 (small). */
struct ash_packer *ash_packer_new(int effort);
enum ash_status ash_pack(struct ash_packer *p, struct ash_io *io, bool last);
void ash_packer_free(struct ash_packer *p);
#endif
```
:::

:::solution core/codes.h and core/codes.c
```c
// codes.h - makes Huffman codes
#ifndef CODES_H
#define CODES_H
#include <stdint.h>

/* The best lengths for symbols that occur so often, and none longer than `longest`. At least two get a code. */
void codes_lengths(const uint32_t *often, int count, int longest, uint8_t *lengths);

/* The codes that belong to these lengths, turned around, because a code is written with its highest bit first. */
void codes_make(const uint8_t *lengths, int count, uint16_t *codes);

#endif
```

```c
// codes.c - makes Huffman codes
#include "codes.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

enum { LONGEST_CODE = 15, MOST = 288 };

struct coin {
    uint32_t often;
    int symbol;
};

static int compare(const void *a, const void *b) {
    const struct coin *x = a, *y = b;
    if (x->often != y->often) return x->often < y->often ? -1 : 1;
    return x->symbol - y->symbol;       /* so that every qsort gives the same order */
}

/* "Package-merge". In each round, a list is made of all symbols and of pairs from the list before, sorted by how
   often they occur. In the end, the first 2n - 2 entries of the last list are taken, and with a pair also the two
   entries it was made of. The length of a code is the number of times that its symbol was taken. */
void codes_lengths(const uint32_t *often, int count, int longest, uint8_t *lengths) {
    struct coin coins[MOST];
    uint32_t list[2 * MOST], pairs[MOST];
    bool is_pair[LONGEST_CODE][2 * MOST];
    int n = 0, npairs = 0;
    memset(lengths, 0, (size_t)count);
    for (int i = 0; i < count; i++)
        if (often[i] > 0) coins[n++] = (struct coin){ often[i], i };
    for (int i = 0; n < 2; i++)                         /* a code needs two sides */
        if (often[i] == 0) coins[n++] = (struct coin){ 0, i };
    qsort(coins, (size_t)n, sizeof coins[0], compare);

    for (int round = 0; round < longest; round++) {
        int c = 0, p = 0, size = 0;
        while (c < n || p < npairs) {
            bool pair = c == n || (p < npairs && pairs[p] < coins[c].often);
            is_pair[round][size] = pair;
            list[size++] = pair ? pairs[p++] : coins[c++].often;
        }
        npairs = size / 2;
        for (int i = 0; i < npairs; i++) pairs[i] = list[2 * i] + list[2 * i + 1];
    }
    int take = 2 * n - 2;
    for (int round = longest - 1; round >= 0; round--) {
        int npair = 0;
        for (int i = 0; i < take; i++) npair += is_pair[round][i];
        for (int i = 0; i < take - npair; i++) lengths[coins[i].symbol]++;
        take = 2 * npair;
    }
}

void codes_make(const uint8_t *lengths, int count, uint16_t *codes) {
    unsigned counts[LONGEST_CODE + 1] = { 0 }, next[LONGEST_CODE + 2] = { 0 };
    for (int i = 0; i < count; i++) counts[lengths[i]]++;
    counts[0] = 0;
    for (int n = 1; n <= LONGEST_CODE; n++) next[n + 1] = (next[n] + counts[n]) * 2;
    for (int i = 0; i < count; i++) {
        unsigned code = lengths[i] > 0 ? next[lengths[i]]++ : 0, turned = 0;
        for (int bit = 0; bit < lengths[i]; bit++) turned |= (code >> bit & 1) << (lengths[i] - 1 - bit);
        codes[i] = (uint16_t)turned;
    }
}
```
:::

:::solution core/pack.c
```c
// pack.c - writes gzip
#include "bits.h"
#include "codes.h"
#include "crc.h"
#include "match.h"
#include <stdlib.h>
#include <string.h>

enum {
    BUFFER = 3 * WINDOW,
    AHEAD = LONGEST + 1 + SHORTEST,     /* with so many bytes, a decision doesn't depend on what comes later */
    ITEMS = 16384,                      /* in a block */
    SPACE = 80000                       /* enough for the largest block: 16384 items of at most 31 bits, and its head */
};

struct item {
    uint16_t length, distance;          /* distance 0: `length` is a byte as it is */
};

struct ash_packer {
    struct effort effort;
    bool begun, ended;
    uint32_t crc, size;
    struct bit_writer out;
    size_t given;                       /* how much of out.data is already with the caller */

    uint32_t base;                      /* the place of data[0], counted from the beginning of everything */
    size_t at, end;                     /* data[at] is the next byte to pack, data[end - 1] the last one we have */
    size_t raw;                         /* bytes in this block, before packing */
    struct match next;                  /* what was found for data[at] while looking ahead */
    bool has_next;

    struct item items[ITEMS];
    int nitems;
    uint32_t often[286], often_distance[DISTANCE_CODES];
    uint8_t length_symbol[LONGEST + 1];
    struct finder finder;
    uint8_t data[BUFFER], space[SPACE];
};

struct ash_packer *ash_packer_new(int effort) {
    static const struct effort efforts[] = {
        { 4, 8, false }, { 8, 16, false }, { 16, 32, false }, { 16, 16, true }, { 32, 32, true },
        { 128, 128, true }, { 256, 128, true }, { 1024, 258, true }, { 4096, 258, true },
    };
    if (effort < 1 || effort > 9) return NULL;
    struct ash_packer *p = calloc(1, sizeof *p);
    if (!p) return NULL;
    p->effort = efforts[effort - 1];
    p->out.data = p->space;
    for (int i = 0; i < LENGTH_CODES; i++)
        for (int n = length_base[i]; n < length_base[i] + (1 << length_extra[i]) && n <= LONGEST; n++) p->length_symbol[n] = (uint8_t)i;
    return p;
}

void ash_packer_free(struct ash_packer *p) { free(p); }

/* The last symbol whose base isn't larger. The bases double with every second symbol. */
static unsigned distance_symbol(unsigned distance) {
    unsigned i = 0;
    for (unsigned half = DISTANCE_CODES / 2; half > 0; half /= 2)
        while (i + half < DISTANCE_CODES && distance_base[i + half] <= distance) i += half;
    return i;
}

struct code_set {
    uint8_t lengths[288], distance_lengths[32];
    uint16_t codes[288], distance_codes[32];
};

static void write_items(struct ash_packer *p, const struct code_set *c) {
    struct bit_writer *w = &p->out;
    for (int i = 0; i < p->nitems; i++) {
        unsigned length = p->items[i].length, distance = p->items[i].distance;
        if (distance == 0) {
            bits_put(w, c->codes[length], c->lengths[length]);
            continue;
        }
        unsigned s = p->length_symbol[length], d = distance_symbol(distance);
        bits_put(w, c->codes[257 + s], c->lengths[257 + s]);
        bits_put(w, length - length_base[s], length_extra[s]);
        bits_put(w, c->distance_codes[d], c->distance_lengths[d]);
        bits_put(w, distance - distance_base[d], distance_extra[d]);
    }
    bits_put(w, c->codes[END_OF_BLOCK], c->lengths[END_OF_BLOCK]);
}

/* The lengths of all codes, one after the other, with a short way to say "the same again" and "many zeros" */
struct sizes {
    uint8_t symbols[320], extra[320];
    int n;
    uint32_t often[19];
    uint8_t lengths[19];
    int literals, distances, size_codes;
    uint32_t bits;                      /* for all of it, together with the counts */
};

static void add_size(struct sizes *z, uint8_t symbol, int extra) {
    z->symbols[z->n] = symbol;
    z->extra[z->n++] = (uint8_t)extra;
    z->often[symbol]++;
}

static void pack_sizes(struct sizes *z, const struct code_set *c) {
    uint8_t all[320];
    memset(z, 0, sizeof *z);
    z->literals = 286;
    z->distances = DISTANCE_CODES;
    while (z->literals > 257 && c->lengths[z->literals - 1] == 0) z->literals--;
    while (z->distances > 1 && c->distance_lengths[z->distances - 1] == 0) z->distances--;
    int count = z->literals + z->distances;
    memcpy(all, c->lengths, (size_t)z->literals);
    memcpy(all + z->literals, c->distance_lengths, (size_t)z->distances);
    for (int i = 0; i < count;) {
        int run = 1;
        while (i + run < count && all[i + run] == all[i]) run++;
        if (all[i] == 0 && run >= 3) {
            if (run > 138) run = 138;
            add_size(z, run < 11 ? 17 : 18, run < 11 ? run - 3 : run - 11);
        } else if (i > 0 && all[i] == all[i - 1] && run >= 3) {
            if (run > 6) run = 6;
            add_size(z, 16, run - 3);
        } else {
            run = 1;
            add_size(z, all[i], 0);
        }
        i += run;
    }
    codes_lengths(z->often, 19, 7, z->lengths);
    z->size_codes = 19;
    while (z->size_codes > 4 && z->lengths[size_order[z->size_codes - 1]] == 0) z->size_codes--;
    z->bits = 14 + 3 * (uint32_t)z->size_codes + 2 * z->often[16] + 3 * z->often[17] + 7 * z->often[18];
    for (int i = 0; i < 19; i++) z->bits += z->often[i] * z->lengths[i];
}

static void write_sizes(struct bit_writer *w, const struct sizes *z) {
    uint16_t codes[19];
    codes_make(z->lengths, 19, codes);
    bits_put(w, (uint32_t)z->literals - 257, 5);
    bits_put(w, (uint32_t)z->distances - 1, 5);
    bits_put(w, (uint32_t)z->size_codes - 4, 4);
    for (int i = 0; i < z->size_codes; i++) bits_put(w, z->lengths[size_order[i]], 3);
    for (int i = 0; i < z->n; i++) {
        uint8_t s = z->symbols[i];
        bits_put(w, codes[s], z->lengths[s]);
        if (s >= 16) bits_put(w, z->extra[i], s == 16 ? 2 : s == 17 ? 3 : 7);
    }
}

/* How many bits the items need with these codes, without the extra bits, which are always the same */
static uint32_t cost(const struct ash_packer *p, const struct code_set *c) {
    uint32_t bits = 0;
    for (int i = 0; i < 286; i++) bits += p->often[i] * c->lengths[i];
    for (int i = 0; i < DISTANCE_CODES; i++) bits += p->often_distance[i] * c->distance_lengths[i];
    return bits;
}

static void write_stored(struct ash_packer *p) {
    struct bit_writer *w = &p->out;
    bits_align(w);
    bits_put(w, (uint32_t)p->raw, 16);
    bits_put(w, (uint32_t)p->raw ^ 0xffff, 16);
    memcpy(w->data + w->size, p->data + p->at - p->raw, p->raw);
    w->size += p->raw;
}

static void write_block(struct ash_packer *p, bool last) {
    struct bit_writer *w = &p->out;
    struct code_set fixed;
    fixed_lengths(fixed.lengths, fixed.distance_lengths);
    bits_put(w, last, 1);

    struct code_set own;
    struct sizes sizes;
    uint32_t extra = 0;
    p->often[END_OF_BLOCK]++;
    codes_lengths(p->often, 286, 15, own.lengths);
    codes_lengths(p->often_distance, DISTANCE_CODES, 15, own.distance_lengths);
    pack_sizes(&sizes, &own);
    for (int i = 0; i < LENGTH_CODES; i++) extra += p->often[257 + i] * length_extra[i];
    for (int i = 0; i < DISTANCE_CODES; i++) extra += p->often_distance[i] * distance_extra[i];
    uint32_t with_own = sizes.bits + cost(p, &own) + extra, with_fixed = cost(p, &fixed) + extra;
    uint32_t best = with_own < with_fixed ? with_own : with_fixed;

    if (p->raw <= WINDOW && (p->raw + 5) * 8 < best) {
        bits_put(w, 0, 2);
        write_stored(p);
    } else if (with_fixed <= with_own) {
        bits_put(w, 1, 2);
        codes_make(fixed.lengths, 288, fixed.codes);
        codes_make(fixed.distance_lengths, 32, fixed.distance_codes);
        write_items(p, &fixed);
    } else {
        bits_put(w, 2, 2);
        write_sizes(w, &sizes);
        codes_make(own.lengths, 286, own.codes);
        codes_make(own.distance_lengths, DISTANCE_CODES, own.distance_codes);
        write_items(p, &own);
    }
    memset(p->often, 0, sizeof p->often);
    memset(p->often_distance, 0, sizeof p->often_distance);
    p->nitems = 0;
    p->raw = 0;
}

static void add_item(struct ash_packer *p, unsigned length, unsigned distance) {
    p->items[p->nitems++] = (struct item){ (uint16_t)length, (uint16_t)distance };
    if (distance > 0) p->often_distance[distance_symbol(distance)]++;
    p->often[distance > 0 ? 257u + p->length_symbol[length] : length]++;
}

static struct match find(const struct ash_packer *p, size_t at) {
    return finder_find(&p->finder, p->data + at, p->base + (uint32_t)at, p->end - at, at, &p->effort);
}

/* Packs what's next: one byte, or a match. */
static void pack_item(struct ash_packer *p) {
    struct match m = p->has_next ? p->next : find(p, p->at);
    unsigned n = m.length > 0 ? m.length : 1;
    p->has_next = false;
    finder_add(&p->finder, p->data + p->at, p->base + (uint32_t)p->at, p->end - p->at);
    if (m.length > 0 && p->effort.wait && m.length < p->effort.enough) {
        p->next = find(p, p->at + 1);
        p->has_next = p->next.length > m.length;        /* better: this byte goes alone, and the match comes next */
        if (p->has_next) n = 1;
    }
    if (n == 1) add_item(p, p->data[p->at], 0);
    else add_item(p, m.length, m.distance);
    for (unsigned i = 1; i < n; i++) finder_add(&p->finder, p->data + p->at + i, p->base + (uint32_t)(p->at + i), p->end - p->at - i);
    p->at += n;
    p->raw += n;
}

static void begin(struct ash_packer *p) {
    static const uint8_t head[] = { 0x1f, 0x8b, 8, 0, 0, 0, 0, 0, 0, 255 };     /* no time and no name: see the lesson */
    for (size_t i = 0; i < sizeof head; i++) bits_put(&p->out, head[i], 8);
    p->begun = true;
}

static void finish(struct ash_packer *p) {
    write_block(p, true);
    bits_align(&p->out);
    bits_put(&p->out, p->crc & 0xffff, 16);
    bits_put(&p->out, p->crc >> 16, 16);
    bits_put(&p->out, p->size & 0xffff, 16);
    bits_put(&p->out, p->size >> 16, 16);
    p->ended = true;
}

/* Gives out what's written. false if there isn't enough room for all of it. */
static bool give(struct ash_packer *p, struct ash_io *io) {
    size_t n = p->out.size - p->given;
    if (n > io->out_size) n = io->out_size;
    if (n > 0) memcpy(io->out, p->out.data + p->given, n);
    io->out += n;
    io->out_size -= n;
    p->given += n;
    if (p->given < p->out.size) return false;
    p->given = p->out.size = 0;
    return true;
}

static void take(struct ash_packer *p, struct ash_io *io) {
    if (p->at >= 2 * WINDOW) {                          /* keep what a match can reach, and make room behind it */
        size_t away = p->at - WINDOW;
        memmove(p->data, p->data + away, p->end - away);
        p->base += (uint32_t)away;
        p->at -= away;
        p->end -= away;
    }
    size_t n = BUFFER - p->end < io->in_size ? BUFFER - p->end : io->in_size;
    if (n == 0) return;
    memcpy(p->data + p->end, io->in, n);
    p->crc = crc32_of(p->crc, io->in, n);
    p->size += (uint32_t)n;
    p->end += n;
    io->in += n;
    io->in_size -= n;
}

enum ash_status ash_pack(struct ash_packer *p, struct ash_io *io, bool last) {
    if (!p->begun) begin(p);
    for (;;) {
        if (!give(p, io)) return ASH_NEED_ROOM;
        if (p->ended) return ASH_DONE;
        take(p, io);
        bool all = last && io->in_size == 0;
        while (p->nitems < ITEMS && p->at < 2 * WINDOW && p->end - p->at >= (all ? 1 : AHEAD)) pack_item(p);
        if (p->nitems == ITEMS) write_block(p, false);
        else if (all && p->at == p->end) finish(p);
        else if (p->at < 2 * WINDOW && !all) return ASH_NEED_INPUT;
    }
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of ashpack
#define _POSIX_C_SOURCE 200809L
#include "ashpack.h"
#include "file.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

struct job {
    const char *command, *name;         /* the name is only for messages */
    FILE *in, *out;                     /* out is NULL for test and info */
    bool replace;
    uint64_t limit;                     /* 0: none */
    int effort;
};

static int fail(const struct job *j, const char *why) {
    fprintf(stderr, "ashpack: %s: %s\n", j->name, why);
    return 1;
}

static void print_facts(const struct job *j, struct ash_facts f) {
    printf("%s: %llu bytes, unpacked %llu", j->name, (unsigned long long)f.in, (unsigned long long)f.out);
    if (f.out > 0) printf(" (%.1f%%)", 100.0 * (double)f.in / (double)f.out);
    printf("\n  %u member%s, blocks: %u stored, %u fixed, %u dynamic\n", f.members, f.members == 1 ? "" : "s", f.stored, f.fixed, f.dynamic);
}

/* Reads, packs or unpacks, and writes, until the end or the first problem. */
static int work(const struct job *j, struct ash_packer *p, struct ash_unpacker *u) {
    static uint8_t in[65536], out[65536];
    struct ash_io io = { .in = in };
    bool last = false;
    for (;;) {
        io.out = out;
        io.out_size = sizeof out;
        enum ash_status s = p ? ash_pack(p, &io, last) : ash_unpack(u, &io, last);
        size_t n = sizeof out - io.out_size;
        if (j->out && fwrite(out, 1, n, j->out) != n) return fail(j, strerror(errno));
        if (s == ASH_DONE) break;
        if (s == ASH_NEED_INPUT) {
            io.in = in;
            io.in_size = fread(in, 1, sizeof in, j->in);
            if (ferror(j->in)) return fail(j, strerror(errno));
            last = feof(j->in);
        } else if (s != ASH_NEED_ROOM) {
            return fail(j, ash_text(s));
        }
    }
    if (j->out && fflush(j->out) != 0) return fail(j, strerror(errno));
    if (strcmp(j->command, "info") == 0) print_facts(j, ash_unpacker_facts(u));
    return 0;
}

static int run(const struct job *j) {
    bool pack = strcmp(j->command, "pack") == 0;
    struct ash_packer *p = pack ? ash_packer_new(j->effort) : NULL;
    struct ash_unpacker *u = pack ? NULL : ash_unpacker_new();
    if (u && j->limit > 0) ash_unpacker_limit(u, j->limit);
    int result = p || u ? work(j, p, u) : fail(j, "no memory");
    ash_packer_free(p);
    ash_unpacker_free(u);
    return result;
}

/* The name of the result: with .gz, or without it. NULL if there's no good one. */
static char *other_name(const char *name, bool pack) {
    size_t n = strlen(name);
    if (!pack && (n <= 3 || strcmp(name + n - 3, ".gz") != 0 || name[n - 4] == '/')) return NULL;
    char *other = malloc(n + 4);
    if (!other) return NULL;
    memcpy(other, name, n + 1);
    if (pack) memcpy(other + n, ".gz", 4);
    else other[n - 3] = '\0';
    return other;
}

/* The old file stays, and the new one appears only when it's complete. */
static int run_file(struct job j) {
    struct new_file new;
    bool pack = strcmp(j.command, "pack") == 0, writes = pack || strcmp(j.command, "unpack") == 0;
    char *name = writes ? other_name(j.name, pack) : NULL;
    if (writes && !name) return fail(&j, "the name doesn't end with .gz");
    int result = 1;
    j.in = fopen(j.name, "rb");
    if (!j.in) fail(&j, strerror(errno));
    else if (!writes) result = run(&j);
    else if (!new_file_open(&new, name, j.in, j.replace)) fail(&j, new.problem);
    else {
        j.out = new.file;
        result = run(&j);
        if (!new_file_close(&new, result == 0)) result = fail(&j, new.problem);
    }
    if (j.in) fclose(j.in);
    free(name);
    return result;
}

static bool read_size(const char *text, uint64_t *out) {
    char *end;
    errno = 0;
    unsigned long long n = strtoull(text, &end, 10);
    int shift = *end == 'k' ? 10 : *end == 'M' ? 20 : *end == 'G' ? 30 : 0;
    if (text[0] < '0' || text[0] > '9' || errno || end[shift > 0] != '\0' || n == 0 || n > UINT64_MAX >> shift) return false;
    *out = (uint64_t)n << shift;
    return true;
}

static int usage(void) {
    fprintf(stderr, "usage: ashpack [-1 ... -9] [-f] [-m SIZE] COMMAND [FILE ...]\n"
                    "  pack     writes FILE.gz\n"
                    "  unpack   writes FILE from FILE.gz\n"
                    "  test     only says whether it's undamaged\n"
                    "  info     how it's packed\n"
                    "Without a FILE, it reads the input and writes to the output.\n"
                    "  -1 ... -9  fast or small; 6 if you don't say\n"
                    "  -f       replaces a file that's already there\n"
                    "  -m SIZE  unpacks no more than this, for example 100M\n");
    return 2;
}

int main(int argc, char **argv) {
    struct job j = { .name = "input", .in = stdin, .effort = 6 };
    for (int c; (c = getopt(argc, argv, "123456789fm:")) != -1;) {
        if (c == 'f') j.replace = true;
        else if (c >= '1' && c <= '9') j.effort = c - '0';
        else if (c != 'm' || !read_size(optarg, &j.limit)) return usage();
    }
    j.command = optind < argc ? argv[optind++] : "";
    bool reads = strcmp(j.command, "test") == 0 || strcmp(j.command, "info") == 0;
    if (!reads && strcmp(j.command, "pack") != 0 && strcmp(j.command, "unpack") != 0) return usage();
    if (optind == argc) {
        if (!reads) j.out = stdout;
        return run(&j);
    }
    int result = 0;
    for (; optind < argc; optind++) {
        j.name = argv[optind];
        if (run_file(j) != 0) result = 1;
    }
    return result;
}
```
:::

:::solution tests/pieces.h and tests/pieces.c
```c
// pieces.h - packs and unpacks whole buffers, in pieces of any size
#ifndef PIECES_H
#define PIECES_H
#include "ashpack.h"

struct result {
    enum ash_status status;
    uint8_t *data;                      /* free it */
    size_t size;
    struct ash_facts facts;
};

/* Gives the library at most `in` bytes at once, and room for at most `out`. Each piece is a copy of exactly its
   size, so that a sanitizer sees every byte that's read or written too far. */
struct result unpack(const uint8_t *data, size_t size, size_t in, size_t out);
struct result unpack_most(const uint8_t *data, size_t size, size_t in, size_t out, uint64_t limit);
struct result pack(const uint8_t *data, size_t size, int effort, size_t in, size_t out);

/* Test data of different kinds: text, noise, zeros, long repeats ... */
enum { SAMPLES = 6 };
void sample(int kind, uint8_t *data, size_t size);

uint32_t dice(uint32_t *state);         /* the same numbers in every run */

#endif
```

```c
// pieces.c - packs and unpacks whole buffers, in pieces of any size
#include "pieces.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void *must(void *memory) {
    if (!memory) {
        printf("no memory\n");
        exit(1);
    }
    return memory;
}

static struct result run(struct ash_packer *p, struct ash_unpacker *u, const uint8_t *data, size_t size, size_t in, size_t out) {
    struct result r = { .data = must(malloc(1)) };
    size_t room = 1, at = 0;
    must(p ? (void *)p : (void *)u);
    do {
        size_t n = size - at < in ? size - at : in;
        uint8_t *from = must(malloc(n > 0 ? n : 1)), *to = must(malloc(out));
        if (n > 0) memcpy(from, data + at, n);
        struct ash_io io = { .in = from, .in_size = n, .out = to, .out_size = out };
        r.status = p ? ash_pack(p, &io, at + n == size) : ash_unpack(u, &io, at + n == size);
        size_t got = out - io.out_size;
        at += n - io.in_size;
        while (r.size + got > room) r.data = must(realloc(r.data, room *= 2));
        if (got > 0) memcpy(r.data + r.size, to, got);
        r.size += got;
        free(from);
        free(to);
    } while (r.status == ASH_NEED_INPUT || r.status == ASH_NEED_ROOM);
    if (u) r.facts = ash_unpacker_facts(u);
    ash_packer_free(p);
    ash_unpacker_free(u);
    return r;
}

struct result unpack(const uint8_t *data, size_t size, size_t in, size_t out) {
    return run(NULL, ash_unpacker_new(), data, size, in, out);
}

struct result unpack_most(const uint8_t *data, size_t size, size_t in, size_t out, uint64_t limit) {
    struct ash_unpacker *u = must(ash_unpacker_new());
    ash_unpacker_limit(u, limit);
    return run(NULL, u, data, size, in, out);
}

struct result pack(const uint8_t *data, size_t size, int effort, size_t in, size_t out) {
    return run(ash_packer_new(effort), NULL, data, size, in, out);
}

uint32_t dice(uint32_t *state) {
    *state = *state * 1664525 + 1013904223;
    uint32_t x = (*state ^ *state >> 15) * 0x2c1b3c6d;  /* the low bits alone would repeat soon */
    return x >> 8;
}

void sample(int kind, uint8_t *data, size_t size) {
    static const char *const words[] = { "the ", "packet ", "from ", "10.0.0.", "was ", "lost\n", "again ", "and " };
    uint32_t r = 1;
    for (size_t i = 0; i < size;) {
        switch (kind) {
        case 0: data[i++] = 0; break;
        case 1: data[i++] = (uint8_t)dice(&r); break;                           /* noise */
        case 2: data[i++] = (uint8_t)(dice(&r) % 4 + 'a'); break;               /* four letters */
        case 3: data[i] = i < 32768 ? (uint8_t)dice(&r) : data[i - 32768]; i++; break;     /* as far back as it goes */
        case 4: {                                                               /* some letters far more often than others */
            uint32_t x = dice(&r) & 0xffff;
            uint8_t letter = 0;
            while (x & 1) x >>= 1, letter++;
            data[i++] = letter;
            break;
        }
        default:
            for (const char *w = words[dice(&r) % 8]; *w && i < size; w++) data[i++] = (uint8_t)*w;
        }
    }
}
```
:::

:::solution tests/test_codes.c
```c
// Are the codes really the best ones? For small cases we can try all others.
#include "check.h"
#include "codes.h"
#include "pieces.h"
#include "huff.h"
#include <stdlib.h>

static uint64_t cost(const uint32_t *often, const uint8_t *lengths, int count) {
    uint64_t bits = 0;
    for (int i = 0; i < count; i++) bits += (uint64_t)often[i] * lengths[i];
    return bits;
}

/* Tries every length for every symbol. `left` is the room for codes that's still there, in units of the longest one. */
static uint64_t best_of_all(const uint32_t *often, int count, int longest, int left) {
    if (count == 0) return 0;
    uint64_t best = UINT64_MAX;
    for (int n = 1; n <= longest; n++) {
        int room = 1 << (longest - n);
        if (room > left) continue;
        uint64_t rest = best_of_all(often + 1, count - 1, longest, left - room);
        if (rest != UINT64_MAX && rest + (uint64_t)often[0] * (uint64_t)n < best) best = rest + (uint64_t)often[0] * (uint64_t)n;
    }
    return best;
}

static void test_best(void) {
    uint32_t r = 1;
    for (int round = 0; round < 3000; round++) {
        uint32_t often[6];
        uint8_t lengths[6];
        int count = 2 + (int)(dice(&r) % 5), longest = 3 + (int)(dice(&r) % 3);
        for (int i = 0; i < count; i++) often[i] = 1 + (dice(&r) % 1000 >> dice(&r) % 10);
        codes_lengths(often, count, longest, lengths);
        CHECK_INT(cost(often, lengths, count), best_of_all(often, count, longest, 1 << longest));
    }
}

/* Each number is the sum of the two before. Nothing makes Huffman codes longer. */
static void test_longest(void) {
    static struct huff h;
    uint32_t often[40] = { 1, 1 };
    uint8_t lengths[40];
    int longest = 0;
    for (int i = 2; i < 40; i++) often[i] = often[i - 1] + often[i - 2];
    codes_lengths(often, 40, 15, lengths);
    for (int i = 0; i < 40; i++) longest = lengths[i] > longest ? lengths[i] : longest;
    CHECK_INT(longest, 15);
    CHECK(huff_build(&h, lengths, 40));                 /* and no code is missing or there twice */
}

static void test_few(void) {
    uint8_t lengths[30];
    static const uint32_t none[30], one[30] = { [7] = 5 };
    codes_lengths(none, 30, 15, lengths);
    CHECK_INT(lengths[0] + lengths[1], 2);
    codes_lengths(one, 30, 15, lengths);
    CHECK_INT(lengths[0] + lengths[7], 2);
}

/* What codes_make writes, huff_find has to read. */
static void test_both_ways(void) {
    static struct huff h;
    uint32_t often[286], r = 1;
    uint8_t lengths[286];
    uint16_t codes[286];
    for (int i = 0; i < 286; i++) often[i] = dice(&r) >> dice(&r) % 24;
    codes_lengths(often, 286, 15, lengths);
    codes_make(lengths, 286, codes);
    CHECK(huff_build(&h, lengths, 286));
    for (int i = 0; i < 286; i++) {
        unsigned length = 0;
        if (lengths[i] == 0) continue;
        CHECK_INT(huff_find(&h, codes[i], lengths[i], &length), i);
        CHECK_INT(length, lengths[i]);
    }
}

int main(void) {
    test_best();
    test_longest();
    test_few();
    test_both_ways();
    return check_result();
}
```
:::

:::solution tests/test_pack.c
```c
#include "check.h"
#include "pieces.h"
#include <stdlib.h>

enum { SIZE = 100000 };

static bool equal(const uint8_t *a, size_t na, const uint8_t *b, size_t nb) { return na == nb && (na == 0 || memcmp(a, b, na) == 0); }

static void round_trip(const uint8_t *data, size_t size) {
    for (int effort = 1; effort <= 9; effort += 4) {
        struct result p = pack(data, size, effort, 65536, 65536), u = unpack(p.data, p.size, 65536, 65536);
        CHECK_INT(p.status, ASH_DONE);
        CHECK_INT(u.status, ASH_DONE);
        CHECK(equal(u.data, u.size, data, size));
        free(p.data);
        free(u.data);
    }
}

static void test_sizes(uint8_t *data) {
    static const size_t sizes[] = { 0, 1, 2, 3, 4, 257, 258, 259, 260, 32767, 32768, 32769, 65535, 65536, 65537, 98304, SIZE };
    for (int kind = 0; kind < SAMPLES; kind++) {
        sample(kind, data, SIZE);
        for (size_t i = 0; i < sizeof sizes / sizeof sizes[0]; i++) round_trip(data, sizes[i]);
    }
}

/* However the input is cut into pieces, the result is the same file, byte for byte. */
static void test_pieces(uint8_t *data) {
    static const size_t pieces[] = { 1, 7, 261, 262, 263, 4096, 100000 };
    for (int kind = 0; kind < SAMPLES; kind++) {
        sample(kind, data, SIZE);
        struct result whole = pack(data, SIZE, 6, SIZE, SIZE * 2);
        for (size_t i = 0; i < sizeof pieces / sizeof pieces[0]; i++) {
            struct result p = pack(data, SIZE, 6, pieces[i], pieces[6 - i]);
            CHECK(equal(p.data, p.size, whole.data, whole.size));
            struct result u = unpack(p.data, p.size, pieces[i], pieces[6 - i]);
            CHECK(equal(u.data, u.size, data, SIZE));
            free(p.data);
            free(u.data);
        }
        free(whole.data);
    }
}

/* The sizes are written down here. If one changes, something in the packer has changed, for better or worse. */
static void test_result(uint8_t *data) {
    static const size_t expected[SAMPLES] = { 132, 100053, 29640, 33354, 32442, 12945 };
    for (int kind = 0; kind < SAMPLES; kind++) {
        sample(kind, data, SIZE);
        struct result p = pack(data, SIZE, 6, 65536, 65536);
        CHECK_INT(p.size, expected[kind]);
        free(p.data);
    }
}

int main(void) {
    uint8_t *data = malloc(SIZE);
    if (!data) return 1;
    test_sizes(data);
    test_pieces(data);
    test_result(data);
    free(data);
    return check_result();
}
```
:::

:::solution tests/test_zlib.c
```c
// The same as zlib? It's the library that nearly every program uses for gzip.
#include "check.h"
#include "pieces.h"
#include <stdlib.h>
#include <zlib.h>

enum { SIZE = 100000 };

/* What zlib can write, with all of its settings */
static void test_from_zlib(uint8_t *data, uint8_t *packed, size_t room) {
    static const int levels[] = { 0, 1, 6, 9 }, strategies[] = { Z_DEFAULT_STRATEGY, Z_FILTERED, Z_HUFFMAN_ONLY, Z_RLE, Z_FIXED };
    for (int kind = 0; kind < SAMPLES; kind++) {
        sample(kind, data, SIZE);
        for (int i = 0; i < 4 * 5 * 2; i++) {
            z_stream z = { .next_in = data, .avail_in = SIZE, .next_out = packed, .avail_out = (uInt)room };
            CHECK_INT(deflateInit2(&z, levels[i % 4], Z_DEFLATED, i < 20 ? 31 : 25, i < 20 ? 9 : 1, strategies[i / 4 % 5]), Z_OK);
            CHECK_INT(deflate(&z, Z_FINISH), Z_STREAM_END);
            struct result r = unpack(packed, z.total_out, 5000, 5000);
            CHECK_INT(r.status, ASH_DONE);
            CHECK(r.size == SIZE && memcmp(r.data, data, SIZE) == 0);
            free(r.data);
            deflateEnd(&z);
        }
    }
}

/* And zlib has to understand us. */
static void test_to_zlib(uint8_t *data, uint8_t *back) {
    for (int i = 0; i < SAMPLES * 9; i++) {
        sample(i % SAMPLES, data, SIZE);
        for (size_t size = 0; size <= SIZE; size = size * 7 + 1) {
            struct result p = pack(data, size, 1 + i / SAMPLES, SIZE, SIZE);
            z_stream z = { .next_in = p.data, .avail_in = (uInt)p.size, .next_out = back, .avail_out = SIZE };
            CHECK_INT(inflateInit2(&z, 31), Z_OK);
            CHECK_INT(inflate(&z, Z_FINISH), Z_STREAM_END);
            CHECK_INT(z.total_out, size);
            CHECK_INT(z.avail_in, 0);
            CHECK(size == 0 || memcmp(back, data, size) == 0);
            inflateEnd(&z);
            free(p.data);
        }
    }
}

int main(void) {
    size_t room = SIZE * 2;
    uint8_t *data = malloc(SIZE), *packed = malloc(room);
    if (!data || !packed) return 1;
    test_from_zlib(data, packed, room);
    test_to_zlib(data, packed);
    free(data);
    free(packed);
    return check_result();
}
```
:::

:::solution fuzz/fuzz_pack.c
```c
// fuzz_pack.c - whatever is packed has to come back, through zlib
#include "ashpack.h"
#include <stdlib.h>
#include <string.h>
#include <zlib.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    if (size == 0) return 0;
    int effort = data[0] % 9 + 1;
    data++;
    size--;
    size_t room = size + size / 8 + 100;
    uint8_t *packed = malloc(room), *back = malloc(size + 1);
    struct ash_packer *p = ash_packer_new(effort);
    if (!packed || !back || !p) abort();
    struct ash_io io = { .in = data, .in_size = size, .out = packed, .out_size = room };
    if (ash_pack(p, &io, true) != ASH_DONE) abort();
    z_stream z = { .next_in = packed, .avail_in = (uInt)(room - io.out_size), .next_out = back, .avail_out = (uInt)size + 1 };
    if (inflateInit2(&z, 31) != Z_OK || inflate(&z, Z_FINISH) != Z_STREAM_END) abort();
    if (z.total_out != size || (size > 0 && memcmp(back, data, size) != 0)) abort();
    inflateEnd(&z);
    ash_packer_free(p);
    free(packed);
    free(back);
    return 0;
}
```
:::

## Self-check

> [!CHECK]
> - Which inputs make the longest codes?
> - How does package-merge make sure that no code gets too long?
> - How does the packer know which kind of block is the smallest, without writing all three?
> - Why must equal frequencies always be sorted in the same way?

## Checkpoint

As small as gzip. Only one thing is missing. Next: [F3.6: Fast, and ready for others](/tracks/c-full-scale/f3-6-fast-and-ready-for-others). You'll make it almost three times as fast without guessing once, and turn it into a library that strangers can install.
