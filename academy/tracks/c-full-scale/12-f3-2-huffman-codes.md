---
title: "F3.2: Huffman codes"
group: "Level 3: Engine (ashpack)"
summary: Read codes in which frequent things are short, rebuild a whole code from nothing but its lengths, and open every gzip file there is.
decks: [c-lang]
labs: [linux-pipes-and-text]
tags: [c, file-formats, algorithms]
---
## What you'll build

```text
$ gzip < notes > notes.gz
$ ashpack info < notes.gz
input: 1459092 bytes, unpacked 5000000 (29.2%)
  1 member, blocks: 0 stored, 0 fixed, 26 dynamic
$ ashpack unpack < notes.gz | cmp - notes && echo same
same
```

## What you'll learn

- Codes of different lengths that need no separator
- Rebuilding a code from its lengths alone
- The two ideas behind gzip, and how they work together
- Telling a wrong file from one that isn't here completely

## Step 1: say it shorter

DEFLATE rests on two ideas.

**First: don't repeat yourself.** When something was already said in the last 32,768 bytes, then only "go back 120, and copy 14" is written. That's a **match**. A byte that's written as it is is called a **literal**.

**Second: frequent things get short codes.** In a normal text, each letter needs 8 bits. But `e` is far more common than `q`. If `e` has 4 bits and `q` has 11, the whole becomes shorter.

With codes of different lengths, how do you know where one ends? No code may be the beginning of another. If `00` means F, then nothing else begins with `00`. Here are eight letters, from the example in the standard:

```text
F 00     A 010    B 011    C 100    D 101    E 110    G 1110    H 1111
```

Read `0001111100` from the left. `00` is F. `011` is B, `1110` is G, and what's left is `0`, the beginning of a code that isn't here completely yet.

## Step 2: the lengths are enough

The unpacker needs to know the code. Sending all of it would be expensive. But the standard has a rule for giving out codes: shorter ones first, and codes of the same length in the order of their symbols, counting up. Then only the **lengths** have to be sent: `3 3 3 3 3 2 4 4` for A to H. Everybody gets the same code from that.

And it's easy to read. All codes with the same length are consecutive numbers. So we take one bit after the other, and ask each time: is the number I have now within the range of this length?

```c
/* Codes of the same length are consecutive numbers, so it's enough to know the first one and how many there are. */
int huff_find(const struct huff *h, uint64_t bits, unsigned count, unsigned *length) {
    int code = 0, first = 0, index = 0;
    for (unsigned n = 1; n <= MAX_CODE; n++) {
        if (n > count) return HUFF_MORE;
        code |= (int)(bits >> (n - 1) & 1);
        if (code - first < h->counts[n]) {
            *length = n;
            return h->symbols[index + code - first];
        }
        index += h->counts[n];
        first = (first + h->counts[n]) * 2;
        code *= 2;
    }
    return HUFF_BAD;
}
```

There's no tree here, and no pointers. Two small arrays are enough: how many codes there are of each length, and the symbols in order.

It returns three kinds of answers: a symbol, "this can't be a code", or "I need more bits". The last one matters, because our input can end anywhere.

## Step 3: check the code before you use it

The lengths come from a file. What about `1 1 1`, three codes of one bit? There are only two. And `1 2`? Then the bits `11` mean nothing.

```c
bool huff_build(struct huff *h, const uint8_t *lengths, int count) {
    uint16_t next[MAX_CODE + 2] = { 0 };
    memset(h, 0, sizeof *h);
    for (int i = 0; i < count; i++) h->counts[lengths[i]]++;
    int used = count - h->counts[0];
    h->counts[0] = 0;

    int left = 1;                       /* codes that are still free. Each further bit doubles them */
    for (int n = 1; n <= MAX_CODE; n++) {
        left = left * 2 - h->counts[n];
        if (left < 0) return false;
    }
    if (left > 0 && used > 0 && !(used == 1 && h->counts[1] == 1)) return false;

    for (int n = 1; n <= MAX_CODE; n++) next[n + 1] = (uint16_t)(next[n] + h->counts[n]);
    for (int i = 0; i < count; i++)
        if (lengths[i] > 0) h->symbols[next[lengths[i]]++] = (uint16_t)i;
    return true;
}
```

`left` counts the codes that are still free. With each further bit there are twice as many, and those that are used go away. Below zero, there are too many. If something is left at the end, there's a gap.

The standard allows one exception. If a block has only one distance, its code has one bit, although the other half stays unused. Reading exceptions carefully is what working with a specification is about. zlib accepts exactly this one, and in the next lesson a machine compares us with it.

## Step 4: codes for the codes

There are three kinds of blocks:

| Kind | The codes |
|---|---|
| stored | none, just bytes |
| fixed | always the same, written down in the standard |
| dynamic | made for this block, and sent before the data |

For a dynamic block, up to 316 lengths come first. Sending those takes space too, so they're packed themselves, with a third, tiny code. In it, 0 to 15 are lengths, 16 means "the same again", and 17 and 18 mean "many zeros":

```c
    /* IN_SIZES */
    unsigned all = u->literals + u->distances;
    while (u->have < all) {
        unsigned length = 0, repeat = 1;
        uint8_t value = 0;
        bits_have(&u->bits, io, 14);                    /* a code and its extra bits */
        int symbol = huff_find(&u->size_code, u->bits.hold, u->bits.count, &length);
        if (symbol == HUFF_BAD) return ASH_DAMAGED;
        unsigned extra = symbol == 16 ? 2 : symbol == 17 ? 3 : symbol == 18 ? 7 : 0;
        if (symbol == HUFF_MORE || length + extra > u->bits.count) return ASH_NEED_INPUT;
        if (symbol < 16) value = (uint8_t)symbol;
        if (symbol == 16) {                             /* the same as before, 3 to 6 times */
            if (u->have == 0) return ASH_DAMAGED;
            value = u->sizes[u->have - 1];
        }
        if (symbol >= 16) repeat = (symbol == 18 ? 11 : 3) + bits_peek(&u->bits, length, extra);
        if (repeat > all - u->have) return ASH_DAMAGED;
        bits_drop(&u->bits, length + extra);
        memset(u->sizes + u->have, value, repeat);
        u->have += repeat;
    }
```

Look at how careful this is. "The same again" as the very first thing refers to something that doesn't exist. A repeat may not go over the end. Both would be writing or reading in the wrong place, and both have been found in real unpackers.

The code and its extra bits are first only **looked at**. When both are there, they're taken together. That's the rule from the last lesson.

## Step 5: the big loop

Now everything comes together. Symbols below 256 are bytes, 256 is the end of the block, and above that it's the length of a match:

```c
/* A literal is one byte. A match is a length and a distance. This is where nearly all the time goes. */
static enum ash_status codes_step(struct ash_unpacker *u, struct ash_io *io) {
    while (u->end < 2 * WINDOW) {
        unsigned used = 0, more = 0;
        bits_have(&u->bits, io, 48);                    /* the longest match there can be: 15 + 5 + 15 + 13 */
        uint64_t hold = u->bits.hold;
        unsigned count = u->bits.count;
        int symbol = huff_find(&u->literal_code, hold, count, &used);
        if (symbol == HUFF_BAD) return ASH_DAMAGED;
        if (symbol == HUFF_MORE) return ASH_NEED_INPUT;
        if (symbol < END_OF_BLOCK) {
            u->data[u->end++] = (uint8_t)symbol;
            bits_drop(&u->bits, used);
            continue;
        }
        if (symbol == END_OF_BLOCK) {
            bits_drop(&u->bits, used);
            u->state = AT_BLOCK;
            return ASH_OK;
        }
        symbol -= END_OF_BLOCK + 1;
        if (symbol >= LENGTH_CODES) return ASH_DAMAGED;
        size_t length = length_base[symbol] + bits_peek(&u->bits, used, length_extra[symbol]);
        used += length_extra[symbol];
        if (used > count) return ASH_NEED_INPUT;
        symbol = huff_find(&u->distance_code, hold >> used, count - used, &more);
        if (symbol == HUFF_MORE) return ASH_NEED_INPUT;
        if (symbol == HUFF_BAD || symbol >= DISTANCE_CODES) return ASH_DAMAGED;
        used += more;
        size_t distance = distance_base[symbol] + bits_peek(&u->bits, used, distance_extra[symbol]);
        used += distance_extra[symbol];
        if (used > count) return ASH_NEED_INPUT;
        if (distance > u->end - u->member) return ASH_DAMAGED;  /* before the beginning */
        copy_match(u->data + u->end, distance, length);
        u->end += length;
        bits_drop(&u->bits, used);
    }
    return ASH_OK;
}
```

Nearly all the time is spent in this function. The most important line for safety is the one with "before the beginning". A match may only go back to what this member has said. Without this check, the output would contain whatever happened to be in memory. A server that unpacks something for a visitor and sends it back would hand out other people's data.

`data` is twice the window and a bit. When it's full, the last 32,768 bytes move to the front. So a match never has to go around a corner.

## Break it: copy a match

How do you copy 9 bytes from 1 byte ago? There's a function for copying:

```c
// naive.c - "go back 1 byte, and copy 9"
#include <stdio.h>
#include <string.h>

int main(void) {
    char text[32] = "a--------------------";
    memcpy(text + 1, text, 9);
    printf("%s\n", text);
}
```

`a`, and then "go back 1 byte, copy 9" has to give ten times `a`:

```text
$ ./naive
aa-------------------
```

A match may overlap itself, and good packers use that all the time. It's the shortest way to say "the same byte 200 times". The copy has to produce what it reads a moment later. `memcpy` takes everything first, and isn't defined for overlapping memory at all. AddressSanitizer says it clearly:

```text
ERROR: AddressSanitizer: memcpy-param-overlap
```

And `memmove`? That's worse. It's **made** for overlapping memory, gives the same wrong result, and no tool complains. What we need is simple, byte by byte, from front to back:

```c
/* Repeats what was said `distance` bytes ago. It may overlap itself: distance 1 repeats one byte again and again. */
static void copy_match(uint8_t *to, size_t distance, size_t length) {
    for (const uint8_t *from = to - distance; length > 0; length--) *to++ = *from++;
}
```

## Step 6: real files as tests

`test_huff.c` has the example from the standard, two files that gzip and zlib made, and files that break one rule each:

```c
/* Each of these breaks one rule. */
static void test_broken(void) {
    static const char too_far[] = HEAD "K\x04\x12\0";                /* one byte, and then "5 bytes ago" */
    static const char too_many[] = HEAD "\xfd\0\0";                     /* 288 lengths, and there are only 286 */
    static const char no_code[] = HEAD "\x05\0\0\0\0\0";                /* a code without a single symbol */
    static const char other[] = HEAD "K\x04\0" "C\xbe\xb7\xe8" "\1\0\0\0" HEAD "\x03\x02\0";     /* back into the file before */
    check_file(too_far, sizeof too_far - 1, "a", ASH_DAMAGED);
    check_file(too_many, sizeof too_many - 1, "", ASH_DAMAGED);
    check_file(other, sizeof other - 1, "a", ASH_DAMAGED);
    check_file(no_code, sizeof no_code - 1, "", ASH_DAMAGED);
}
```

Where do you get a file that's broken in exactly one way? We wrote a small script that puts together bits, and copied the bytes into the test. In the comment, it says what's wrong with them.

## Practice

**1.** Write `show_codes`, which prints the codes for a list of lengths, and use it to look at the fixed code.

:::hint
Go through the lengths from 1 to 15. Count up within a length. When you go on to the next one, double the number.
:::

:::solution
```c
static void show_codes(const uint8_t *lengths, int count) {
    int code = 0;
    for (int n = 1; n <= MAX_CODE; n++) {
        for (int i = 0; i < count; i++) {
            if (lengths[i] != n) continue;
            printf("%3d  ", i);
            for (int bit = n - 1; bit >= 0; bit--) putchar('0' + (code >> bit & 1));
            printf("\n");
            code++;
        }
        code *= 2;
    }
}
```

For `3 3 3 3 3 2 4 4` it prints the code from step 1.
:::

**2.** Why does `codes_step` ask for 48 bits at once?

:::answer
That's the most that a match can need: 15 bits for the length code, 5 extra bits, 15 for the distance code, and 13 extra bits. If they're there, nothing inside has to stop and wait. If fewer arrive, because the file ends, each part checks whether it's enough.
:::

**3.** The literal code may have at most 286 symbols, although the counter goes up to 288. Why does it matter that we refuse 287?

:::answer
The standard says that 286 and 287 never appear in the data. If one program accepts such a file and another one doesn't, a virus scanner may say "damaged, skipped" while the target opens it. You know this from [request smuggling](/tracks/c-full-scale/f2-2-requests-from-strangers): two readers with different opinions.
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

add_compile_options(-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wstrict-prototypes)
if(WERROR)
  add_compile_options(-Werror)
endif()
if(SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
  add_link_options(-fsanitize=address,undefined)
endif()

# The library. It gets bytes and gives bytes, and never touches a file or the screen.
add_library(core STATIC core/crc.c core/format.c core/huff.c core/pack.c core/unpack.c)
target_include_directories(core PUBLIC core)

add_executable(ashpack app/main.c)
target_link_libraries(ashpack PRIVATE core)
install(TARGETS ashpack)

enable_testing()
add_library(pieces STATIC tests/pieces.c)
target_include_directories(pieces PUBLIC tests)
target_link_libraries(pieces PUBLIC core)
set(TESTS unpack pack huff)
foreach(name ${TESTS})
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE pieces)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
```
:::

:::solution core/format.h and core/format.c
```c
// format.h - numbers from the standard that both directions need
#ifndef FORMAT_H
#define FORMAT_H
#include <stdint.h>

enum {
    WINDOW = 32768,                     /* how far back a match may reach */
    SHORTEST = 3, LONGEST = 258,        /* a match */
    END_OF_BLOCK = 256,
    LENGTH_CODES = 29, DISTANCE_CODES = 30
};

/* Symbol 257 + i means a length of at least length_base[i], and length_extra[i] more bits say how much more. */
extern const uint16_t length_base[LENGTH_CODES], distance_base[DISTANCE_CODES];
extern const uint8_t length_extra[LENGTH_CODES], distance_extra[DISTANCE_CODES];

/* The order in which the lengths of the code for the lengths are written */
extern const uint8_t size_order[19];

/* The codes of the block type "fixed" */
void fixed_lengths(uint8_t literals[288], uint8_t distances[32]);

#endif
```

```c
// format.c - numbers from the standard (RFC 1951, sections 3.2.5 to 3.2.7)
#include "format.h"
#include <string.h>

const uint16_t length_base[LENGTH_CODES] = { 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31,
                                             35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258 };
const uint8_t length_extra[LENGTH_CODES] = { 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0 };
const uint16_t distance_base[DISTANCE_CODES] = { 1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769,
                                                 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577 };
const uint8_t distance_extra[DISTANCE_CODES] = { 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10,
                                                 11, 11, 12, 12, 13, 13 };
const uint8_t size_order[19] = { 16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15 };

void fixed_lengths(uint8_t literals[288], uint8_t distances[32]) {
    memset(literals, 8, 144);
    memset(literals + 144, 9, 112);
    memset(literals + 256, 7, 24);
    memset(literals + 280, 8, 8);
    memset(distances, 5, 32);
}
```
:::

:::solution core/huff.h and core/huff.c
```c
// huff.h - reads Huffman codes: frequent symbols have short codes, rare ones long codes
#ifndef HUFF_H
#define HUFF_H
#include <stdbool.h>
#include <stdint.h>

enum { MAX_CODE = 15, MAX_SYMBOLS = 288 };
enum { HUFF_MORE = -1, HUFF_BAD = -2 };

struct huff {
    uint16_t counts[MAX_CODE + 1];      /* how many codes have this length */
    uint16_t symbols[MAX_SYMBOLS];      /* in the order of their codes */
};

/* Builds the codes from their lengths; 0 means that a symbol isn't used. false if there are more codes than
   fit, or if some bits would mean nothing. Only a single code of one bit may stand alone. */
bool huff_build(struct huff *h, const uint8_t *lengths, int count);

/* Which symbol do these bits begin with? *length is the length of its code. HUFF_MORE if `count` bits aren't
   enough to know, HUFF_BAD if no symbol has such a code. */
int huff_find(const struct huff *h, uint64_t bits, unsigned count, unsigned *length);

#endif
```

```c
// huff.c - reads Huffman codes
#include "huff.h"
#include <string.h>

bool huff_build(struct huff *h, const uint8_t *lengths, int count) {
    uint16_t next[MAX_CODE + 2] = { 0 };
    memset(h, 0, sizeof *h);
    for (int i = 0; i < count; i++) h->counts[lengths[i]]++;
    int used = count - h->counts[0];
    h->counts[0] = 0;

    int left = 1;                       /* codes that are still free. Each further bit doubles them */
    for (int n = 1; n <= MAX_CODE; n++) {
        left = left * 2 - h->counts[n];
        if (left < 0) return false;
    }
    if (left > 0 && used > 0 && !(used == 1 && h->counts[1] == 1)) return false;

    for (int n = 1; n <= MAX_CODE; n++) next[n + 1] = (uint16_t)(next[n] + h->counts[n]);
    for (int i = 0; i < count; i++)
        if (lengths[i] > 0) h->symbols[next[lengths[i]]++] = (uint16_t)i;
    return true;
}

/* Codes of the same length are consecutive numbers, so it's enough to know the first one and how many there are. */
int huff_find(const struct huff *h, uint64_t bits, unsigned count, unsigned *length) {
    int code = 0, first = 0, index = 0;
    for (unsigned n = 1; n <= MAX_CODE; n++) {
        if (n > count) return HUFF_MORE;
        code |= (int)(bits >> (n - 1) & 1);
        if (code - first < h->counts[n]) {
            *length = n;
            return h->symbols[index + code - first];
        }
        index += h->counts[n];
        first = (first + h->counts[n]) * 2;
        code *= 2;
    }
    return HUFF_BAD;
}
```
:::

:::solution core/pack.c
```c
// pack.c - writes gzip
#include "bits.h"
#include "crc.h"
#include <stdlib.h>
#include <string.h>

enum { BLOCK = 32768 };

struct ash_packer {
    bool begun, ended;
    uint32_t crc, size;
    size_t have;                        /* in `data` */
    struct bit_writer out;
    size_t given;                       /* how much of out.data is already with the caller */
    uint8_t data[BLOCK], space[BLOCK + 32];
};

struct ash_packer *ash_packer_new(void) {
    struct ash_packer *p = calloc(1, sizeof *p);
    if (p) p->out.data = p->space;
    return p;
}

void ash_packer_free(struct ash_packer *p) { free(p); }

static void write_block(struct ash_packer *p, bool last) {
    struct bit_writer *w = &p->out;
    if (!p->begun) {
        static const uint8_t head[] = { 0x1f, 0x8b, 8, 0, 0, 0, 0, 0, 0, 255 };
        for (size_t i = 0; i < sizeof head; i++) bits_put(w, head[i], 8);
        p->begun = true;
    }
    bits_put(w, last, 1);
    bits_put(w, 0, 2);                                  /* the kind "stored" */
    bits_align(w);
    bits_put(w, (uint32_t)p->have, 16);
    bits_put(w, (uint32_t)p->have ^ 0xffff, 16);
    memcpy(w->data + w->size, p->data, p->have);
    w->size += p->have;
    p->crc = crc32_of(p->crc, p->data, p->have);
    p->size += (uint32_t)p->have;
    p->have = 0;
    if (last) {
        bits_put(w, p->crc & 0xffff, 16);
        bits_put(w, p->crc >> 16, 16);
        bits_put(w, p->size & 0xffff, 16);
        bits_put(w, p->size >> 16, 16);
        p->ended = true;
    }
}

enum ash_status ash_pack(struct ash_packer *p, struct ash_io *io, bool last) {
    for (;;) {
        size_t n = p->out.size - p->given;
        if (n > io->out_size) n = io->out_size;
        if (n > 0) memcpy(io->out, p->out.data + p->given, n);
        io->out += n;
        io->out_size -= n;
        p->given += n;
        if (p->given < p->out.size) return ASH_NEED_ROOM;
        p->given = p->out.size = 0;
        if (p->ended) return ASH_DONE;

        n = BLOCK - p->have < io->in_size ? BLOCK - p->have : io->in_size;
        if (n > 0) memcpy(p->data + p->have, io->in, n);
        io->in += n;
        io->in_size -= n;
        p->have += n;
        if (p->have < BLOCK && !last) return ASH_NEED_INPUT;
        write_block(p, last && io->in_size == 0);
    }
}
```
:::

:::solution core/unpack.c
```c
// unpack.c - reads gzip, and can stop after any byte and go on later
#include "bits.h"
#include "crc.h"
#include "format.h"
#include "huff.h"
#include <stdlib.h>
#include <string.h>

enum { HEAD_CRC = 2, EXTRA = 4, NAME = 8, COMMENT = 16, RESERVED = 0xe0 };      /* flags in the head */

enum state {
    AT_START, AT_FLAGS, AT_EXTRA_SIZE, IN_EXTRA, IN_NAME, IN_COMMENT, AT_HEAD_CRC,
    AT_BLOCK, AT_STORED_SIZE, IN_STORED,
    AT_COUNTS, IN_SIZE_CODE, IN_SIZES, IN_CODES,
    AT_TRAILER, AT_SIZE, AFTER_MEMBER
};

struct ash_unpacker {
    enum state state;
    enum ash_status failed;             /* an error stays */
    struct bits bits;
    unsigned flags;
    bool last_block;
    uint32_t left;                      /* bytes of a stored block, or of an extra field */
    unsigned literals, distances, size_codes, have;     /* how many lengths there are, and how many we've read */
    uint8_t sizes[320];
    struct huff size_code, literal_code, distance_code;
    uint32_t crc, head_crc;
    uint32_t size;                      /* of this member, as the trailer has it: without what's above 32 bits */
    struct ash_facts facts;
    size_t member;                      /* where this member begins in `data`: a match can't reach over it */
    size_t given, end;                  /* data[given] to data[end - 1] still has to be given out */
    uint8_t data[2 * WINDOW + LONGEST];
};

/* Nothing is taken before all of it is there. So we can stop here, and begin this step again when there's more. */
#define NEED(n) do { if (!bits_have(&u->bits, io, n)) return ASH_NEED_INPUT; } while (0)

struct ash_unpacker *ash_unpacker_new(void) {
    struct ash_unpacker *u = calloc(1, sizeof *u);
    return u;
}

void ash_unpacker_free(struct ash_unpacker *u) { free(u); }
struct ash_facts ash_unpacker_facts(const struct ash_unpacker *u) { return u->facts; }

const char *ash_text(enum ash_status s) {
    switch (s) {
    case ASH_OK: return "go on";
    case ASH_DONE: return "done";
    case ASH_NEED_INPUT: return "more input needed";
    case ASH_NEED_ROOM: return "more room needed";
    case ASH_NOT_GZIP: return "not a gzip file";
    case ASH_CUT: return "the file ends too early";
    case ASH_DAMAGED: return "the file is damaged";
    case ASH_WRONG_SUM: return "the checksum is wrong";
    case ASH_UNKNOWN: return "packed in a way that isn't known";
    case ASH_TRAILING: return "something else follows after the end";
    }
    return "?";
}

/* A byte of the head. All of them count for the checksum that the head may have. */
static uint8_t head_byte(struct ash_unpacker *u) {
    uint8_t byte = (uint8_t)bits_take(&u->bits, 8);
    u->head_crc = crc32_of(u->head_crc, &byte, 1);
    return byte;
}

/* Which part of the head comes after `now`? The flags say what's there. */
static enum state after(const struct ash_unpacker *u, enum state now) {
    if (now < AT_EXTRA_SIZE && u->flags & EXTRA) return AT_EXTRA_SIZE;
    if (now < IN_NAME && u->flags & NAME) return IN_NAME;
    if (now < IN_COMMENT && u->flags & COMMENT) return IN_COMMENT;
    if (now < AT_HEAD_CRC && u->flags & HEAD_CRC) return AT_HEAD_CRC;
    return AT_BLOCK;
}

static enum ash_status head_step(struct ash_unpacker *u, struct ash_io *io) {
    switch (u->state) {
    case AT_START:
        NEED(24);
        u->head_crc = 0;
        if (head_byte(u) != 0x1f || head_byte(u) != 0x8b) return u->facts.members > 0 ? ASH_TRAILING : ASH_NOT_GZIP;
        if (head_byte(u) != 8) return ASH_UNKNOWN;      /* the only method there is */
        u->facts.members++;
        u->state = AT_FLAGS;
        return ASH_OK;
    case AT_FLAGS:
        NEED(56);
        u->flags = head_byte(u);
        if (u->flags & RESERVED) return ASH_UNKNOWN;
        for (int i = 0; i < 6; i++) head_byte(u);       /* time, effort and system don't matter to us */
        u->state = after(u, AT_FLAGS);
        return ASH_OK;
    case AT_EXTRA_SIZE:
        NEED(16);
        u->left = head_byte(u);
        u->left |= (uint32_t)head_byte(u) << 8;
        u->state = IN_EXTRA;
        return ASH_OK;
    case IN_EXTRA:
        if (u->left == 0) {
            u->state = after(u, IN_EXTRA);
            return ASH_OK;
        }
        NEED(8);
        head_byte(u);
        u->left--;
        return ASH_OK;
    case IN_NAME:
    case IN_COMMENT:
        NEED(8);
        if (head_byte(u) == 0) u->state = after(u, u->state);
        return ASH_OK;
    default:                                            /* AT_HEAD_CRC */
        NEED(16);
        if (bits_take(&u->bits, 16) != (u->head_crc & 0xffff)) return ASH_WRONG_SUM;
        u->state = AT_BLOCK;
        return ASH_OK;
    }
}

static enum ash_status block_step(struct ash_unpacker *u, struct ash_io *io) {
    if (u->state == AT_BLOCK) {
        if (u->last_block) {
            bits_drop(&u->bits, u->bits.count % 8);     /* the trailer begins with a whole byte */
            u->state = AT_TRAILER;
            return ASH_OK;
        }
        NEED(3);
        u->last_block = bits_take(&u->bits, 1);
        switch (bits_take(&u->bits, 2)) {
        case 0:
            bits_drop(&u->bits, u->bits.count % 8);
            u->facts.stored++;
            u->state = AT_STORED_SIZE;
            return ASH_OK;
        case 1:
            fixed_lengths(u->sizes, u->sizes + 288);
            huff_build(&u->literal_code, u->sizes, 288);
            huff_build(&u->distance_code, u->sizes + 288, 32);
            u->facts.fixed++;
            u->state = IN_CODES;
            return ASH_OK;
        case 2:
            u->facts.dynamic++;
            u->state = AT_COUNTS;
            return ASH_OK;
        default: return ASH_DAMAGED;
        }
    }
    if (u->state == AT_STORED_SIZE) {
        NEED(32);
        u->left = bits_take(&u->bits, 16);
        if ((bits_take(&u->bits, 16) ^ 0xffff) != u->left) return ASH_DAMAGED;     /* the size is there twice */
        u->state = IN_STORED;
        return ASH_OK;
    }
    /* IN_STORED: first what's already in u->bits, and then directly from the input */
    for (; u->left > 0 && u->bits.count > 0 && u->end < 2 * WINDOW; u->left--) u->data[u->end++] = (uint8_t)bits_take(&u->bits, 8);
    if (u->left > 0 && u->bits.count == 0) {
        size_t n = u->left;
        if (n > io->in_size) n = io->in_size;
        if (n > 2 * WINDOW - u->end) n = 2 * WINDOW - u->end;
        if (n == 0 && io->in_size == 0) return ASH_NEED_INPUT;
        if (n > 0) memcpy(u->data + u->end, io->in, n);
        io->in += n;
        io->in_size -= n;
        u->end += n;
        u->left -= (uint32_t)n;
    }
    if (u->left == 0) u->state = AT_BLOCK;
    return ASH_OK;
}

/* The codes of a dynamic block are packed themselves: a code for the lengths, then the lengths, in that code. */
static enum ash_status sizes_step(struct ash_unpacker *u, struct ash_io *io) {
    if (u->state == AT_COUNTS) {
        NEED(14);
        u->literals = bits_take(&u->bits, 5) + 257;
        u->distances = bits_take(&u->bits, 5) + 1;
        u->size_codes = bits_take(&u->bits, 4) + 4;
        if (u->literals > 286 || u->distances > DISTANCE_CODES) return ASH_DAMAGED;
        memset(u->sizes, 0, sizeof u->sizes);
        u->have = 0;
        u->state = IN_SIZE_CODE;
        return ASH_OK;
    }
    if (u->state == IN_SIZE_CODE) {
        for (; u->have < u->size_codes; u->have++) {
            NEED(3);
            u->sizes[size_order[u->have]] = (uint8_t)bits_take(&u->bits, 3);
        }
        if (!huff_build(&u->size_code, u->sizes, 19)) return ASH_DAMAGED;
        u->have = 0;
        u->state = IN_SIZES;
        return ASH_OK;
    }
    /* IN_SIZES */
    unsigned all = u->literals + u->distances;
    while (u->have < all) {
        unsigned length = 0, repeat = 1;
        uint8_t value = 0;
        bits_have(&u->bits, io, 14);                    /* a code and its extra bits */
        int symbol = huff_find(&u->size_code, u->bits.hold, u->bits.count, &length);
        if (symbol == HUFF_BAD) return ASH_DAMAGED;
        unsigned extra = symbol == 16 ? 2 : symbol == 17 ? 3 : symbol == 18 ? 7 : 0;
        if (symbol == HUFF_MORE || length + extra > u->bits.count) return ASH_NEED_INPUT;
        if (symbol < 16) value = (uint8_t)symbol;
        if (symbol == 16) {                             /* the same as before, 3 to 6 times */
            if (u->have == 0) return ASH_DAMAGED;
            value = u->sizes[u->have - 1];
        }
        if (symbol >= 16) repeat = (symbol == 18 ? 11 : 3) + bits_peek(&u->bits, length, extra);
        if (repeat > all - u->have) return ASH_DAMAGED;
        bits_drop(&u->bits, length + extra);
        memset(u->sizes + u->have, value, repeat);
        u->have += repeat;
    }
    if (u->sizes[END_OF_BLOCK] == 0 || !huff_build(&u->literal_code, u->sizes, (int)u->literals) ||
        !huff_build(&u->distance_code, u->sizes + u->literals, (int)u->distances)) return ASH_DAMAGED;
    u->state = IN_CODES;
    return ASH_OK;
}

/* Repeats what was said `distance` bytes ago. It may overlap itself: distance 1 repeats one byte again and again. */
static void copy_match(uint8_t *to, size_t distance, size_t length) {
    for (const uint8_t *from = to - distance; length > 0; length--) *to++ = *from++;
}

/* A literal is one byte. A match is a length and a distance. This is where nearly all the time goes. */
static enum ash_status codes_step(struct ash_unpacker *u, struct ash_io *io) {
    while (u->end < 2 * WINDOW) {
        unsigned used = 0, more = 0;
        bits_have(&u->bits, io, 48);                    /* the longest match there can be: 15 + 5 + 15 + 13 */
        uint64_t hold = u->bits.hold;
        unsigned count = u->bits.count;
        int symbol = huff_find(&u->literal_code, hold, count, &used);
        if (symbol == HUFF_BAD) return ASH_DAMAGED;
        if (symbol == HUFF_MORE) return ASH_NEED_INPUT;
        if (symbol < END_OF_BLOCK) {
            u->data[u->end++] = (uint8_t)symbol;
            bits_drop(&u->bits, used);
            continue;
        }
        if (symbol == END_OF_BLOCK) {
            bits_drop(&u->bits, used);
            u->state = AT_BLOCK;
            return ASH_OK;
        }
        symbol -= END_OF_BLOCK + 1;
        if (symbol >= LENGTH_CODES) return ASH_DAMAGED;
        size_t length = length_base[symbol] + bits_peek(&u->bits, used, length_extra[symbol]);
        used += length_extra[symbol];
        if (used > count) return ASH_NEED_INPUT;
        symbol = huff_find(&u->distance_code, hold >> used, count - used, &more);
        if (symbol == HUFF_MORE) return ASH_NEED_INPUT;
        if (symbol == HUFF_BAD || symbol >= DISTANCE_CODES) return ASH_DAMAGED;
        used += more;
        size_t distance = distance_base[symbol] + bits_peek(&u->bits, used, distance_extra[symbol]);
        used += distance_extra[symbol];
        if (used > count) return ASH_NEED_INPUT;
        if (distance > u->end - u->member) return ASH_DAMAGED;  /* before the beginning */
        copy_match(u->data + u->end, distance, length);
        u->end += length;
        bits_drop(&u->bits, used);
    }
    return ASH_OK;
}

static enum ash_status trailer_step(struct ash_unpacker *u, struct ash_io *io) {
    if (u->state == AT_TRAILER) {
        NEED(32);
        uint32_t sum = bits_take(&u->bits, 16);
        sum |= bits_take(&u->bits, 16) << 16;
        if (sum != u->crc) return ASH_WRONG_SUM;
        u->state = AT_SIZE;
        return ASH_OK;
    }
    if (u->state == AT_SIZE) {
        NEED(32);
        uint32_t size = bits_take(&u->bits, 16);
        size |= bits_take(&u->bits, 16) << 16;
        if (size != u->size) return ASH_WRONG_SUM;
        u->state = AFTER_MEMBER;
        return ASH_OK;
    }
    NEED(8);                                            /* AFTER_MEMBER: is there another one? */
    u->crc = u->size = 0;
    u->last_block = false;
    u->member = u->end;
    u->state = AT_START;
    return ASH_OK;
}

static enum ash_status step(struct ash_unpacker *u, struct ash_io *io) {
    if (u->state <= AT_HEAD_CRC) return head_step(u, io);
    if (u->state <= IN_STORED) return block_step(u, io);
    if (u->state <= IN_SIZES) return sizes_step(u, io);
    if (u->state == IN_CODES) return codes_step(u, io);
    return trailer_step(u, io);
}

/* Gives out what's finished, as much as there's room for. */
static void give(struct ash_unpacker *u, struct ash_io *io) {
    size_t n = u->end - u->given;
    if (n > io->out_size) n = io->out_size;
    if (n == 0) return;
    memcpy(io->out, u->data + u->given, n);
    u->crc = crc32_of(u->crc, io->out, n);
    u->size += (uint32_t)n;
    u->facts.out += n;
    u->given += n;
    io->out += n;
    io->out_size -= n;
}

/* All is given out. Keeps only what a match can still reach. */
static void make_room(struct ash_unpacker *u) {
    if (u->end < 2 * WINDOW) return;
    size_t away = u->end - WINDOW;
    memmove(u->data, u->data + away, WINDOW);
    u->member = u->member > away ? u->member - away : 0;
    u->given = u->end = WINDOW;
}

static enum ash_status run(struct ash_unpacker *u, struct ash_io *io, bool last) {
    enum ash_status s = ASH_OK;
    for (;;) {
        give(u, io);                                    /* also what came before an error */
        if (u->failed) return u->failed;
        if (u->given < u->end) return ASH_NEED_ROOM;
        if (s == ASH_NEED_INPUT) {
            if (!last) return s;
            if (u->state == AFTER_MEMBER) return ASH_DONE;
            if (u->state == AT_START) return u->failed = u->facts.members > 0 ? ASH_TRAILING : ASH_NOT_GZIP;
            return u->failed = ASH_CUT;
        }
        if (s != ASH_OK) return u->failed = s;
        make_room(u);
        s = step(u, io);
    }
}

enum ash_status ash_unpack(struct ash_unpacker *u, struct ash_io *io, bool last) {
    size_t before = io->in_size;
    enum ash_status s = run(u, io, last);
    u->facts.in += before - io->in_size;
    return s;
}
```
:::

:::solution tests/test_huff.c
```c
#include "check.h"
#include "pieces.h"
#include "huff.h"
#include <stdlib.h>

/* The example from the standard (RFC 1951, 3.2.2): the letters A to H with these lengths */
static void test_example(void) {
    static struct huff h;
    static const uint8_t lengths[] = { 3, 3, 3, 3, 3, 2, 4, 4 };
    static const char *const codes[] = { "010", "011", "100", "101", "110", "00", "1110", "1111" };
    CHECK(huff_build(&h, lengths, 8));
    for (int i = 0; i < 8; i++) {
        uint64_t bits = 0;
        unsigned length = 0, n = (unsigned)strlen(codes[i]);
        for (unsigned b = 0; b < n; b++) bits |= (uint64_t)(codes[i][b] - '0') << b;
        CHECK_INT(huff_find(&h, bits, n, &length), i);
        CHECK_INT(length, n);
        CHECK_INT(huff_find(&h, bits, n - 1, &length), HUFF_MORE);
    }
}

static void test_wrong_codes(void) {
    static struct huff h;
    CHECK(!huff_build(&h, (const uint8_t[]){ 1, 1, 1 }, 3));            /* three codes of one bit */
    CHECK(!huff_build(&h, (const uint8_t[]){ 1, 2 }, 2));               /* nobody has 11 */
    CHECK(!huff_build(&h, (const uint8_t[]){ 2 }, 1));
    CHECK(huff_build(&h, (const uint8_t[]){ 0, 1 }, 2));                /* the one exception */
    unsigned length;
    CHECK_INT(huff_find(&h, 0, 1, &length), 1);
    CHECK_INT(huff_find(&h, 1, 20, &length), HUFF_BAD);
    CHECK(huff_build(&h, (const uint8_t[]){ 0, 0 }, 2));                /* no codes at all: fine, as long as none is used */
    CHECK_INT(huff_find(&h, 0, 20, &length), HUFF_BAD);
}

static void check_file(const void *data, size_t size, const char *expected, enum ash_status status) {
    for (size_t in = 1; in <= size; in += 5) {
        struct result r = unpack(data, size, in, 7);
        CHECK_INT(r.status, status);
        CHECK(r.size == strlen(expected) && (r.size == 0 || memcmp(r.data, expected, r.size) == 0));
        free(r.data);
    }
}

#define HEAD "\x1f\x8b\x08\0\0\0\0\0\x02\x03"

/* These files were made by gzip and zlib. */
static void test_files(void) {
    static const char fixed[] = "\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\x03K,\xcePH\xc4\xc4\x8a\x00\x0a\xd0\x0d\x61\x18\x00\x00\x00";
    static const char dynamic[] = "\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\x03\x45\xcfK\x0a\xc0 \x0c\x45\xd1\xad\x64\x01\x0eL\xfc/\xa7\x05"
        "G\xa5Pt\xffP(y\xaf\xd3\x43n\xa2\xfb\x39\xd6%Q\xe6}\xce%1\xc8\xfe@\x1d\x1a ;h\x86\x0c\x17SF\x15\xd4"
        "\x41V\x9c\x98%\x0c)\xbb\x8cU\xca\xae\xe2\x9e\x15P\xc7\x9b\xd8%\x87\xff\x1a_\xc9*7,2P3\xd0`\xe8\xc2,"
        "\xf1\x18\xb3\x8a!e6\xf0;\xab\x41^-\xd7\xe2\x35J\x01\x00\x00";
    check_file(fixed, sizeof fixed - 1, "ash ash ash ash ash ash!", ASH_DONE);
    check_file(dynamic, sizeof dynamic - 1, 
               "spark 0 ember 0, spark 1 ember 7, spark 4 ember 14, spark 9 ember 21, spark 16 ember 28, s"
               "park 25 ember 4, spark 36 ember 11, spark 49 ember 18, spark 64 ember 25, spark 81 ember 1"
               ", spark 3 ember 8, spark 24 ember 15, spark 47 ember 22, spark 72 ember 29, spark 2 ember "
               "5, spark 31 ember 12, spark 62 ember 19, spark 95 ember 26, ", ASH_DONE);
}

/* Each of these breaks one rule. */
static void test_broken(void) {
    static const char too_far[] = HEAD "K\x04\x12\0";                /* one byte, and then "5 bytes ago" */
    static const char too_many[] = HEAD "\xfd\0\0";                     /* 288 lengths, and there are only 286 */
    static const char no_code[] = HEAD "\x05\0\0\0\0\0";                /* a code without a single symbol */
    static const char other[] = HEAD "K\x04\0" "C\xbe\xb7\xe8" "\1\0\0\0" HEAD "\x03\x02\0";     /* back into the file before */
    check_file(too_far, sizeof too_far - 1, "a", ASH_DAMAGED);
    check_file(too_many, sizeof too_many - 1, "", ASH_DAMAGED);
    check_file(other, sizeof other - 1, "a", ASH_DAMAGED);
    check_file(no_code, sizeof no_code - 1, "", ASH_DAMAGED);
}

int main(void) {
    test_example();
    test_wrong_codes();
    test_files();
    test_broken();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - Why does no code need a separator?
> - How can the unpacker know the code, when it only gets the lengths?
> - What would happen without the check of the distance?
> - Why is `memmove` as wrong as `memcpy` for a match?

## Checkpoint

You can open every gzip file on your computer. Now think of the ones that were made to hurt you. Next: [F3.3: Files from anyone](/tracks/c-full-scale/f3-3-files-from-anyone), where 25 KB become 10 GB.
