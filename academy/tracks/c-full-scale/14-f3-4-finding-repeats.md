---
title: "F3.4: Finding repeats"
group: "Level 3: Engine (ashpack)"
summary: Search 32 KB of history for every byte without waiting for it - hash chains, a look ahead, and a promise that the result never gets much larger than the input.
decks: [c-lang]
labs: [linux-pipes-and-text]
tags: [c, algorithms, performance, file-formats]
---
## What you'll build

```text
$ ashpack pack notes
$ ashpack info notes.gz
notes.gz: 1676557 bytes, unpacked 5000000 (33.5%)
  1 member, blocks: 0 stored, 50 fixed, 0 dynamic
$ gzip -dc notes.gz | cmp - notes && echo same
same
```

## What you'll learn

- Turning a search that takes hours into one that takes a blink
- A hash table that needs no cleaning up
- **Lazy matching**: when it's worth passing up a good thing
- Why no program can make every file smaller

## The other direction is different

For unpacking, there's exactly one right result. For packing, there are countless ones. The standard only says what a packed file may look like. How you find a small one is up to you, and that's why there have been better and better packers for the same format for thirty years. Every old unpacker can read their files.

## Break it: look everywhere

For each place in the data, we need the longest match in the 32,768 bytes before it. So look at all of them:

```c
// naive.c - for each byte: look at every place in the window
#include <stdio.h>
#include <stdlib.h>

static unsigned char data[1 << 20];

int main(void) {
    size_t size = fread(data, 1, sizeof data, stdin), items = 0;
    for (size_t at = 0; at < size; items++) {
        size_t best = 0;
        for (size_t from = at > 32768 ? at - 32768 : 0; from < at; from++) {
            size_t n = 0;
            while (n < 258 && at + n < size && data[from + n] == data[at + n]) n++;
            if (n > best) best = n;
        }
        at += best >= 3 ? best : 1;
    }
    printf("%zu bytes, %zu items\n", size, items);
}
```

```text
$ head -c 1000000 notes | ./naive
1000000 bytes, 145372 items
5.221 s
$ head -c 200000 /dev/zero | ./naive
200000 bytes, 777 items
2.875 s
```

It finds the longest match every time, and five seconds for one megabyte is far too slow. A backup of 100 GB would take six days. And the zeros show something nasty. They're a fifth of the size and take more than half of the time, because each of the 32,768 places matches to the very end. How long it takes depends on the content, so somebody can choose content that hurts you.

At the end of this lesson, the first megabyte takes 0.05 seconds.

## Step 1: only look where it can work

A match has at least three bytes. So a place is only interesting if the same three bytes are there. We remember for each group of three where it was last seen:

```c
struct finder {
    uint32_t newest[1 << HASH_BITS];    /* for a hash of three bytes: the last place where it was seen */
    uint32_t older[WINDOW];             /* for a place: the one before it with the same hash */
};
```

`newest` is a hash table: three bytes become a number of 15 bits. `older` is a chain: for each place, the one before it with the same hash. To add a place, two lines are enough:

```c
void finder_add(struct finder *f, const uint8_t *d, uint32_t at, size_t ahead) {
    if (ahead < SHORTEST) return;
    uint32_t h = hash(d);
    f->older[at % WINDOW] = f->newest[h];
    f->newest[h] = at;
}
```

And what about places that have become too old? **Nothing.** Nobody removes them. When we follow a chain and get to a place that's more than 32,768 bytes away, we stop, because all further ones are even older. In `older`, new places take the slots of old ones, so a chain can suddenly lead to somewhere wrong. That doesn't hurt either:

```c
struct match finder_find(const struct finder *f, const uint8_t *d, uint32_t at, size_t ahead, size_t behind, const struct effort *e) {
    struct match best = { 0, 0 };
    if (ahead < SHORTEST) return best;
    unsigned most = ahead < LONGEST ? (unsigned)ahead : LONGEST;
    uint32_t reach = behind < WINDOW ? (uint32_t)behind : WINDOW, before = 0;
    uint32_t place = f->newest[hash(d)];
    for (int i = 0; i < e->tries; i++) {
        /* An old entry can be wrong, for example after 4 GB. That does no harm: we always compare the bytes, and
           the distance has to grow in each round, so this ends. */
        uint32_t distance = at - place;
        if (distance <= before || distance > reach) break;
        before = distance;
        if (best.length == 0 || d[best.length] == (d - distance)[best.length]) {
            unsigned length = same(d, d - distance, most);
            if (length >= SHORTEST && length > best.length) {
                best = (struct match){ length, distance };
                if (length >= e->enough || length == most) break;
            }
        }
        place = f->older[place % WINDOW];
    }
    /* Three bytes from far away cost more bits than the three bytes. */
    if (best.length == SHORTEST && best.distance > 4096) best.length = 0;
    return best;
}
```

Three checks protect this function. The distance has to grow in each round, so it can't go around in circles. It may not go further back than there is data. And the bytes themselves are always compared. The table only gives **hints**, and a wrong hint costs a little time, but never a wrong result. Such structures are pleasant, because you can't damage anything by being a little careless with them.

There's another trick in the middle. Before it compares from the start, it looks at the one byte that would make this match **longer** than the best so far. Most places fail there at once.

## Step 2: know when to stop

A chain can be long. In an English text, the three bytes `the` are everywhere. How many places should we look at? With a few changes to one number, for our 5 MB of text:

| Places | Packed | Time |
|---|---|---|
| 4 | 1,848,809 | 0.09 s |
| 32 | 1,695,658 | 0.14 s |
| 128 | 1,676,554 | 0.20 s |
| all | 1,671,430 | 0.30 s |

The first few places bring nearly everything. We take 128. In the next lesson, the user may choose.

This limit also takes care of the nasty content. However bad it is, there are never more than 128 comparisons for each byte.

## Step 3: pass up a good thing

Say the text so far contains `ash` and `shovel`, and now comes `ashovel`. At `a` we find `ash`, 3 bytes. After that, `ovel` is left. But if we write the `a` by itself, then `shovel` follows, 6 bytes at once.

So before we take a match, we look at whether the next byte begins a longer one:

```c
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
```

This is called **lazy matching**. It's not the best possible choice, only one step of thinking ahead. The best would be to compare all possible ways through the block. Programs such as `zopfli` do that. They save a few percent more, and need about a hundred times as long.

## Step 4: write it down

For now we use the fixed code from the standard, the same for all files. Two details:

- Codes are written beginning with their **highest** bit, and all other numbers with their lowest. That's in the standard, for a reason that made sense in 1990. `codes_make` turns the codes around once, and from then on nobody has to think about it.
- The packer must not decide based on what isn't here yet. If the input comes in pieces, then the end of a piece isn't the end of the data. So `ash_pack` only packs while 262 further bytes are there, as many as a decision can depend on. That's why the result never depends on the pieces.

## Step 5: when nothing helps

Can a program make every file smaller? No. There are more files with 1,000 bytes than there are with 999. If every one became smaller, two of them would have to become the same, and nobody could say which one it was.

So some files must get larger. Data that's already packed, encrypted or random contains nothing to find. With the fixed code, most bytes would even need 9 bits. That's when the stored blocks from the first lesson come back:

```c
static void write_block(struct ash_packer *p, bool last) {
    struct bit_writer *w = &p->out;
    struct code_set fixed;
    fixed_lengths(fixed.lengths, fixed.distance_lengths);
    bits_put(w, last, 1);
    codes_make(fixed.lengths, 288, fixed.codes);
    codes_make(fixed.distance_lengths, 32, fixed.distance_codes);

    /* First try it, and look at the size. If it didn't help, take it back and store the bytes as they are. */
    struct bit_writer before = *w;
    bits_put(w, 1, 2);
    write_items(p, &fixed);
    if (w->size - before.size > p->raw + 4 && p->raw <= WINDOW) {
        *w = before;
        bits_put(w, 0, 2);
        write_stored(p);
    }
    p->nitems = 0;
    p->raw = 0;
}
```

```text
$ head -c 3000000 /dev/urandom | ashpack pack | wc -c
3000938
```

938 bytes more, on three million. That's a promise you can give: never more than a small fraction of a percent. Whoever uses the library can rely on it when they decide how much space they need.

## Step 6: test what you can say

What's a test for a packer? You can't write down the right result, because there isn't just one. But you can say what must always be true:

- What was packed comes out again. We test it with ours and with zlib.
- It doesn't get larger than promised.
- However the input is cut, the result stays the same.
- Text gets smaller. A packer that only writes stored blocks would pass all the others!

`fuzz_pack.c` checks the first three with inputs that a machine comes up with: 197,841 of them in 76 seconds, without a finding.

## Practice

**1.** Test `finder_find` by itself: for 60,000 bytes of each sample, what it finds must really be there.

:::hint
A match says "the next `length` bytes are the same as those `distance` ago". That's one `memcmp`.
:::

:::solution
In `test_pack.c`, with `#include "match.h"`, and a line in `main` that calls it:

```c
static void test_real(void) {
    enum { MANY = 60000 };
    static struct finder f;
    static uint8_t data[MANY];
    struct effort e = { 128, 258, false };
    for (int kind = 0; kind < SAMPLES; kind++) {
        sample(kind, data, MANY);
        for (uint32_t at = 0; at < MANY; at++) {
            struct match m = finder_find(&f, data + at, at, MANY - at, at, &e);
            if (m.length > 0)
                CHECK(m.length <= MANY - at && m.distance <= at && memcmp(data + at, data + at - m.distance, m.length) == 0);
            finder_add(&f, data + at, at, MANY - at);
        }
    }
}
```

It's a strong test, because it doesn't depend on how the search works. You can rewrite `match.c` from scratch and keep it.
:::

**2.** A match of 3 bytes from more than 4,096 bytes away is thrown out at the end of `finder_find`. Why?

:::answer
The further away, the more extra bits the distance needs. In the fixed code, 3 bytes from 20,000 bytes ago cost 7 + 5 + 13 = 25 bits. Three common letters by themselves have 24, and with the codes of the next lesson often only 15.
:::

**3.** `same` is called with `most`, at most 258 bytes. What would be wrong without this limit, apart from the format?

:::answer
At the end of the data it would read past the last byte. `most` is the smaller one of 258 and what's left. In tests this easily stays hidden, because behind the data there's usually something harmless. With pieces of exact size and the sanitizer, it's found at once.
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
set(TESTS unpack pack huff damage)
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

:::solution core/codes.h and core/codes.c
```c
// codes.h - makes Huffman codes
#ifndef CODES_H
#define CODES_H
#include <stdint.h>

/* The codes that belong to these lengths, turned around, because a code is written with its highest bit first. */
void codes_make(const uint8_t *lengths, int count, uint16_t *codes);

#endif
```

```c
// codes.c - makes Huffman codes
#include "codes.h"

enum { LONGEST_CODE = 15 };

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

:::solution core/match.h and core/match.c
```c
// match.h - finds what was already said
#ifndef MATCH_H
#define MATCH_H
#include "format.h"
#include <stdbool.h>
#include <stddef.h>

enum { HASH_BITS = 15 };

struct finder {
    uint32_t newest[1 << HASH_BITS];    /* for a hash of three bytes: the last place where it was seen */
    uint32_t older[WINDOW];             /* for a place: the one before it with the same hash */
};

struct match {
    unsigned length, distance;          /* length 0: there's none */
};

struct effort {
    int tries;                          /* how many old places are looked at */
    unsigned enough;                    /* a match of this length is good enough */
    bool wait;                          /* first see whether the next byte begins a better one */
};

/* `at` is a place counted from the beginning of everything, and `d` points to its byte. There are `ahead` bytes
   from there on, and `behind` before it. */
void finder_add(struct finder *f, const uint8_t *d, uint32_t at, size_t ahead);
struct match finder_find(const struct finder *f, const uint8_t *d, uint32_t at, size_t ahead, size_t behind, const struct effort *e);

#endif
```

```c
// match.c - finds what was already said
#include "match.h"

static uint32_t hash(const uint8_t *d) {
    return ((uint32_t)d[0] | (uint32_t)d[1] << 8 | (uint32_t)d[2] << 16) * 0x9e3779b1u >> (32 - HASH_BITS);
}

void finder_add(struct finder *f, const uint8_t *d, uint32_t at, size_t ahead) {
    if (ahead < SHORTEST) return;
    uint32_t h = hash(d);
    f->older[at % WINDOW] = f->newest[h];
    f->newest[h] = at;
}

static unsigned same(const uint8_t *a, const uint8_t *b, unsigned most) {
    unsigned n = 0;
    while (n < most && a[n] == b[n]) n++;
    return n;
}

struct match finder_find(const struct finder *f, const uint8_t *d, uint32_t at, size_t ahead, size_t behind, const struct effort *e) {
    struct match best = { 0, 0 };
    if (ahead < SHORTEST) return best;
    unsigned most = ahead < LONGEST ? (unsigned)ahead : LONGEST;
    uint32_t reach = behind < WINDOW ? (uint32_t)behind : WINDOW, before = 0;
    uint32_t place = f->newest[hash(d)];
    for (int i = 0; i < e->tries; i++) {
        /* An old entry can be wrong, for example after 4 GB. That does no harm: we always compare the bytes, and
           the distance has to grow in each round, so this ends. */
        uint32_t distance = at - place;
        if (distance <= before || distance > reach) break;
        before = distance;
        if (best.length == 0 || d[best.length] == (d - distance)[best.length]) {
            unsigned length = same(d, d - distance, most);
            if (length >= SHORTEST && length > best.length) {
                best = (struct match){ length, distance };
                if (length >= e->enough || length == most) break;
            }
        }
        place = f->older[place % WINDOW];
    }
    /* Three bytes from far away cost more bits than the three bytes. */
    if (best.length == SHORTEST && best.distance > 4096) best.length = 0;
    return best;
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
    uint8_t length_symbol[LONGEST + 1];
    struct finder finder;
    uint8_t data[BUFFER], space[SPACE];
};

struct ash_packer *ash_packer_new(void) {
    struct ash_packer *p = calloc(1, sizeof *p);
    if (!p) return NULL;
    p->effort = (struct effort){ 128, 128, true };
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
    codes_make(fixed.lengths, 288, fixed.codes);
    codes_make(fixed.distance_lengths, 32, fixed.distance_codes);

    /* First try it, and look at the size. If it didn't help, take it back and store the bytes as they are. */
    struct bit_writer before = *w;
    bits_put(w, 1, 2);
    write_items(p, &fixed);
    if (w->size - before.size > p->raw + 4 && p->raw <= WINDOW) {
        *w = before;
        bits_put(w, 0, 2);
        write_stored(p);
    }
    p->nitems = 0;
    p->raw = 0;
}

static void add_item(struct ash_packer *p, unsigned length, unsigned distance) {
    p->items[p->nitems++] = (struct item){ (uint16_t)length, (uint16_t)distance };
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

:::solution tests/test_pack.c
```c
#include "check.h"
#include "pieces.h"
#include <stdlib.h>

enum { SIZE = 100000 };

static bool equal(const uint8_t *a, size_t na, const uint8_t *b, size_t nb) { return na == nb && (na == 0 || memcmp(a, b, na) == 0); }

static void round_trip(const uint8_t *data, size_t size) {
    struct result p = pack(data, size, 65536, 65536), u = unpack(p.data, p.size, 65536, 65536);
    CHECK_INT(p.status, ASH_DONE);
    CHECK_INT(u.status, ASH_DONE);
    CHECK(equal(u.data, u.size, data, size));
    free(p.data);
    free(u.data);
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
        struct result whole = pack(data, SIZE, SIZE, SIZE * 2);
        for (size_t i = 0; i < sizeof pieces / sizeof pieces[0]; i++) {
            struct result p = pack(data, SIZE, pieces[i], pieces[6 - i]);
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
    static const size_t expected[SAMPLES] = { 652, 100053, 42422, 34540, 42278, 16924 };
    for (int kind = 0; kind < SAMPLES; kind++) {
        sample(kind, data, SIZE);
        struct result p = pack(data, SIZE, 65536, 65536);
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
    data++;
    size--;
    size_t room = size + size / 8 + 100;
    uint8_t *packed = malloc(room), *back = malloc(size + 1);
    struct ash_packer *p = ash_packer_new();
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

:::solution .github/workflows/ci.yml
```yaml
name: CI
on: [push, pull_request]
permissions:
  contents: read

jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        include:
          - { os: ubuntu-latest, cc: gcc, sanitize: "OFF" }
          - { os: ubuntu-latest, cc: gcc, sanitize: "ON" }
          - { os: ubuntu-latest, cc: clang, sanitize: "ON" }
          - { os: macos-latest, cc: clang, sanitize: "OFF" }
          - { os: macos-latest, cc: clang, sanitize: "ON" }
    runs-on: ${{ matrix.os }}
    env:
      CC: ${{ matrix.cc }}
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build -DWERROR=ON -DSANITIZE=${{ matrix.sanitize }}
      - run: cmake --build build --parallel
      - run: ctest --test-dir build --output-on-failure

  fuzz:
    runs-on: ubuntu-latest
    env:
      CC: clang
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y zlib1g-dev
      - run: cmake -S . -B build -DSANITIZE=ON -DFUZZ=ON
      - run: cmake --build build --parallel
      - run: mkdir -p corpus && build/fuzz_unpack -max_total_time=120 -max_len=4096 corpus
      - run: mkdir -p corpus-pack && build/fuzz_pack -max_total_time=120 -max_len=20000 corpus-pack
```
:::

## Self-check

> [!CHECK]
> - Why may there be old and wrong entries in the hash table?
> - What makes the naive search dangerous, and not just slow?
> - When does it pay to not take a match?
> - Why can't there be a packer that makes every file smaller?

## Checkpoint

33.5 %, and gzip gets 29.2 %. The difference is in the codes. Ours are the same for every file, and gzip makes new ones for each block. Next: [F3.5: The best code](/tracks/c-full-scale/f3-5-the-best-code), where we catch up.
