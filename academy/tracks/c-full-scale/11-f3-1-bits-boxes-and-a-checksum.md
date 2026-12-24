---
title: "F3.1: Bits, boxes and a checksum"
group: "Level 3: Engine (ashpack)"
summary: Start a gzip library from its specification - read single bits, stop after any byte and go on later, and never trust a file that says it's fine.
decks: [c-lang]
labs: [linux-pipes-and-text]
tags: [c, file-formats, algorithms]
---
## What you'll build

In level 2 you wrote a program that others run. Now you write something that others **build on**: a library that packs and unpacks gzip files. Web servers send gzip, `git` and PNG pictures use the same method, and almost every program gets it from zlib, a library from 1995. By the end of this level, **ashpack** reads everything that zlib writes, faster than zlib does on our test file, and its own files are as small.

There's a specification for it, with every bit in it: [RFC 1951](https://www.rfc-editor.org/rfc/rfc1951) for the method, which is called DEFLATE, and [RFC 1952](https://www.rfc-editor.org/rfc/rfc1952) for the file around it. That's what's new in this level. Somebody else has decided what's right, and a billion files already exist.

Today's version doesn't make anything smaller yet. But `gzip` accepts what it writes. (`notes` is a text of 5 MB, the lessons of this site in one file.)

```text
$ ashpack pack < notes > notes.gz
$ gzip -t notes.gz && ashpack info < notes.gz
input: 5000783 bytes, unpacked 5000000 (100.0%)
  1 member, blocks: 153 stored, 0 fixed, 0 dynamic
```

## What you'll learn

- Working from a specification
- An interface for data that comes in pieces, without threads and without callbacks
- Reading bits
- CRC-32, and what a checksum can and can't do

## Step 1: what's in a gzip file

```text
1f 8b 08        "this is gzip", and the method: 8 is DEFLATE, the only one there is
00              flags: is there a name, a comment ...
00 00 00 00     a time
00 ff           how hard the packer tried, and on which system
...             the packed data, in blocks
86 a6 10 36     a checksum of what was packed
05 00 00 00     and its size
```

All of this together is a **member**. There may be several in one file, one after the other, and then their contents are joined. That's why `cat a.gz b.gz > both.gz` gives you a valid file.

The data comes in blocks of three kinds. Today it's only the simplest one, `stored`: a size, and then the bytes as they are. The packer needs it for things that can't get any smaller.

## Break it: ask the file

How much memory will you need for the unpacked data? The size is in the last four bytes. So this looks clever:

```c
// naive.c - how large will it be? The last four bytes of a gzip file say so.
#include <stdint.h>
#include <stdio.h>

int main(int argc, char **argv) {
    FILE *f = argc == 2 ? fopen(argv[1], "rb") : NULL;
    uint32_t size;
    if (!f) return 1;
    fseek(f, -4, SEEK_END);
    fread(&size, 4, 1, f);
    printf("%u bytes\n", size);
}
```

`notes.gz` holds 5,000,000 bytes. `two.gz` is `notes.gz` twice, and `extra.gz` has the word `hello` behind it:

```text
$ ./naive notes.gz
5000000 bytes
$ ./naive two.gz
5000000 bytes
$ ./naive extra.gz
175074412 bytes
```

The first answer is right, by luck. The second one is half of the truth. The third one is nonsense, and whoever allocates that much and trusts it has a problem. Four bytes also can't say more than 4 GB. For larger files, only what's left over is there.

The size at the end is good for **checking** afterwards. It's no good for planning, because the file may have been made by anybody. So the library never promises a size, and never allocates one that it has read.

## Step 2: data that comes in pieces

A library doesn't know where the bytes come from. From a file, a network connection, or another library? So it can't call `read`. And it can't ask for the whole file in memory either, because the file may be larger than that.

This is the whole interface for one direction:

```c
struct ash_io {                         /* both move forward while the bytes are used */
    const uint8_t *in;
    size_t in_size;
    uint8_t *out;
    size_t out_size;
};
```

```c
enum ash_status ash_unpack(struct ash_unpacker *u, struct ash_io *io, bool last);
```

The caller brings a piece of input and some room for output, of any size. The library uses as much as it can, moves the pointers forward, and says why it stopped: `ASH_NEED_INPUT`, `ASH_NEED_ROOM`, `ASH_DONE`, or an error. Then the caller does something about it, and calls again.

There are no callbacks and no threads, and the caller stays in charge. It fits into a loop with `fread` as well as into the event loop of torchgate. `last` says that nothing more is coming. Only then can the library tell "not here yet" from "the file is cut off".

`struct ash_unpacker` has no contents in the header. Programs that use the library only have a pointer to it. So we may change what's inside, and they don't even have to be built again.

## Step 3: bits

DEFLATE isn't made of bytes. A code may have 7 bits, the next one 9, and they follow each other without a gap. So we keep up to 64 bits in a number, and take from its lower end:

```c
/* Takes whole bytes from the input while there's room. Afterwards there are at least 56 bits, or the input is empty. */
static inline void bits_fill(struct bits *b, struct ash_io *io) {
    while (b->count <= 56 && io->in_size > 0) {
        b->hold |= (uint64_t)*io->in++ << b->count;
        io->in_size--;
        b->count += 8;
    }
}

/* Are there n bits (at most 56)? */
static inline bool bits_have(struct bits *b, struct ash_io *io, unsigned n) {
    if (b->count < n) bits_fill(b, io);
    return b->count >= n;
}

static inline uint32_t bits_peek(const struct bits *b, unsigned skip, unsigned n) {
    return (uint32_t)(b->hold >> skip) & (((uint32_t)1 << n) - 1);
}

static inline void bits_drop(struct bits *b, unsigned n) {
    b->hold >>= n;
    b->count -= n;
}
```

The first bit is the **lowest** one of the first byte. That's a decision of the standard. Other formats, such as JPEG, do it the other way round, and mixing it up gives you plausible garbage.

## Step 4: stop anywhere, go on later

The input can end after any byte, in the middle of a number. The usual trick is one state for each byte in which we could be. That gets long. We do it with a rule: **take nothing before all of it is there.**

```c
/* Nothing is taken before all of it is there. So we can stop here, and begin this step again when there's more. */
#define NEED(n) do { if (!bits_have(&u->bits, io, n)) return ASH_NEED_INPUT; } while (0)
```

A step begins with `NEED(32)`. If there are fewer bits, it returns, and nothing has happened. The next call begins the same step again. The bits that were there wait in `u->bits`. So a step is written as if everything were always there:

```c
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
```

The function around it does everything that has to do with the caller. Read it slowly, it's the heart of the library:

```c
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
```

What's finished is always given out first, even when an error has happened behind it. Somebody with a damaged backup wants every byte that can be saved. And an error stays: whoever calls again gets it again, and no half-finished state is used by mistake.

## Step 5: the checksum

Adding up all bytes would be a checksum too. But if two bytes trade places, the sum stays the same. A CRC treats the whole file as one enormous number, divides it by a fixed one, and keeps the rest. Each bit has an effect on all later ones:

```c
/* table[b] is what a byte b does to the sum, worked out once for each of the 256 values. */
static uint32_t table[256];

static void fill_table(void) {
    for (uint32_t b = 0; b < 256; b++) {
        uint32_t c = b;
        for (int bit = 0; bit < 8; bit++) c = c & 1 ? 0xedb88320 ^ c >> 1 : c >> 1;
        table[b] = c;
    }
}

uint32_t crc32_of(uint32_t before, const uint8_t *data, size_t size) {
    if (table[1] == 0) fill_table();
    uint32_t c = ~before;
    for (size_t i = 0; i < size; i++) c = table[(c ^ data[i]) & 0xff] ^ c >> 8;
    return ~c;
}
```

You don't have to understand the mathematics to test it. The CRC-32 of the text `123456789` is `cbf43926`, in every correct program in the world. That's the first line of `test_crc`.

> [!PITFALL]
> A CRC finds accidents, and not attacks. Everybody can change a file and work out the right CRC for it. For protection against people, you need a signature.

## Step 6: test by hand, and in all pieces

The library has a small packer already. Then why does the test have files as bytes, written by hand?

```c
static void test_good(void) {
    CHECK_TEXT(TEXT(HEAD HELLO), "hello");
    CHECK_TEXT(TEXT(HEAD "\0\0\0\xff\xff" HELLO), "hello");             /* an empty block before it */
    CHECK_TEXT(TEXT(HEAD HELLO HEAD HELLO), "hellohello");              /* two files in one are allowed */
    const char all[] = HEAD HELLO HEAD HELLO;
    for (size_t in = 1; in < sizeof all; in++)
        for (size_t out = 1; out < 12; out++) CHECK_TEXT(text(all, sizeof all - 1, in, out), "hellohello");
}
```

Because a packer and an unpacker by the same person can share the same mistake. They'd understand each other perfectly, and nobody else would understand them. The bytes in this file come from the standard.

The two loops at the end cut the input into pieces of every size, and give room of every size. `tests/pieces.c` copies each piece into memory of exactly that size. So the sanitizer notices when a single byte too many is read.

`test_pack.c` has another strong promise: however the input is cut, the packed file is the same, byte for byte.

```text
$ ctest --test-dir build
1/2 Test #1: unpack ...........................   Passed
2/2 Test #2: pack .............................   Passed
100% tests passed, 0 tests failed out of 2
```

## Practice

**1.** Write a CRC without a table, and compare the two for a few hundred random inputs.

:::hint
`fill_table` has the inner loop already. Without a table, it runs for each byte of the data.
:::

:::solution
```c
static uint32_t slow_crc(const uint8_t *data, size_t size) {
    uint32_t c = 0xffffffff;
    for (size_t i = 0; i < size; i++) {
        c ^= data[i];
        for (int bit = 0; bit < 8; bit++) c = c & 1 ? 0xedb88320 ^ c >> 1 : c >> 1;
    }
    return ~c;
}
```

It's about ten times slower, and so simple that it can hardly be wrong. That's what you want from the second version in a test.
:::

**2.** The head of a gzip file can hold the name of the original file. Should `ashpack unpack` use it for the result?

:::answer
No. The name comes from whoever made the file, and it could be `../../.ssh/authorized_keys`. Old versions of several tools fell for that. Even printing it is risky, because it may contain control characters for your terminal. ashpack takes the name from the file that you gave it.
:::

**3.** `ash_packer` writes a time of 0. Why not the real one?

:::answer
With a time in it, packing the same file twice gives two different results. Then nobody can check whether two packages are the same by comparing them. 0 officially means "no time available".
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
add_library(core STATIC core/crc.c core/pack.c core/unpack.c)
target_include_directories(core PUBLIC core)

add_executable(ashpack app/main.c)
target_link_libraries(ashpack PRIVATE core)
install(TARGETS ashpack)

enable_testing()
add_library(pieces STATIC tests/pieces.c)
target_include_directories(pieces PUBLIC tests)
target_link_libraries(pieces PUBLIC core)
set(TESTS unpack pack)
foreach(name ${TESTS})
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE pieces)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
```
:::

:::solution .gitignore
```text
build*/
fuzzing/
corpus*/
crash-*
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
void ash_unpacker_free(struct ash_unpacker *u);

/* The same in the other direction. */
struct ash_packer *ash_packer_new(void);
enum ash_status ash_pack(struct ash_packer *p, struct ash_io *io, bool last);
void ash_packer_free(struct ash_packer *p);
#endif
```
:::

:::solution core/bits.h
```c
// bits.h - reads and writes single bits. The first bit is the lowest one of the first byte.
#ifndef BITS_H
#define BITS_H
#include "ashpack.h"

struct bits {
    uint64_t hold;                      /* the next bits, the first one lowest */
    unsigned count;                     /* how many of them are valid */
};

/* Takes whole bytes from the input while there's room. Afterwards there are at least 56 bits, or the input is empty. */
static inline void bits_fill(struct bits *b, struct ash_io *io) {
    while (b->count <= 56 && io->in_size > 0) {
        b->hold |= (uint64_t)*io->in++ << b->count;
        io->in_size--;
        b->count += 8;
    }
}

/* Are there n bits (at most 56)? */
static inline bool bits_have(struct bits *b, struct ash_io *io, unsigned n) {
    if (b->count < n) bits_fill(b, io);
    return b->count >= n;
}

static inline uint32_t bits_peek(const struct bits *b, unsigned skip, unsigned n) {
    return (uint32_t)(b->hold >> skip) & (((uint32_t)1 << n) - 1);
}

static inline void bits_drop(struct bits *b, unsigned n) {
    b->hold >>= n;
    b->count -= n;
}

static inline uint32_t bits_take(struct bits *b, unsigned n) {          /* n is at most 16 */
    uint32_t value = bits_peek(b, 0, n);
    bits_drop(b, n);
    return value;
}

struct bit_writer {
    uint64_t hold;
    unsigned count;
    uint8_t *data;                      /* the owner takes care that there's room */
    size_t size;
};

static inline void bits_put(struct bit_writer *w, uint32_t value, unsigned n) {
    w->hold |= (uint64_t)value << w->count;
    w->count += n;
    while (w->count >= 8) {
        w->data[w->size++] = (uint8_t)w->hold;
        w->hold >>= 8;
        w->count -= 8;
    }
}

/* Fills up the last byte with zeros. */
static inline void bits_align(struct bit_writer *w) {
    if (w->count > 0) bits_put(w, 0, 8 - w->count);
}

#endif
```
:::

:::solution core/crc.h and core/crc.c
```c
// crc.h - the checksum of gzip, CRC-32
#ifndef CRC_H
#define CRC_H
#include <stddef.h>
#include <stdint.h>

/* Begin with 0, and give the last result to continue. */
uint32_t crc32_of(uint32_t before, const uint8_t *data, size_t size);

#endif
```

```c
// crc.c - the checksum of gzip, CRC-32
#include "crc.h"

/* table[b] is what a byte b does to the sum, worked out once for each of the 256 values. */
static uint32_t table[256];

static void fill_table(void) {
    for (uint32_t b = 0; b < 256; b++) {
        uint32_t c = b;
        for (int bit = 0; bit < 8; bit++) c = c & 1 ? 0xedb88320 ^ c >> 1 : c >> 1;
        table[b] = c;
    }
}

uint32_t crc32_of(uint32_t before, const uint8_t *data, size_t size) {
    if (table[1] == 0) fill_table();
    uint32_t c = ~before;
    for (size_t i = 0; i < size; i++) c = table[(c ^ data[i]) & 0xff] ^ c >> 8;
    return ~c;
}
```
:::

:::solution core/pack.c
```c
// pack.c - writes gzip, but doesn't make anything smaller yet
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
#include <stdlib.h>
#include <string.h>

enum { WINDOW = 32768 };                /* how far back a file may refer to what it has already said */
enum { HEAD_CRC = 2, EXTRA = 4, NAME = 8, COMMENT = 16, RESERVED = 0xe0 };      /* flags in the head */

enum state {
    AT_START, AT_FLAGS, AT_EXTRA_SIZE, IN_EXTRA, IN_NAME, IN_COMMENT, AT_HEAD_CRC,
    AT_BLOCK, AT_STORED_SIZE, IN_STORED,
    AT_TRAILER, AT_SIZE, AFTER_MEMBER
};

struct ash_unpacker {
    enum state state;
    enum ash_status failed;             /* an error stays */
    struct bits bits;
    unsigned flags;
    bool last_block;
    uint32_t left;                      /* bytes of a stored block, or of an extra field */
    uint32_t crc, head_crc;
    uint32_t size;                      /* of this member, as the trailer has it: without what's above 32 bits */
    struct ash_facts facts;
    size_t member;                      /* where this member begins in `data`: a match can't reach over it */
    size_t given, end;                  /* data[given] to data[end - 1] still has to be given out */
    uint8_t data[2 * WINDOW];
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
        case 2: return ASH_UNKNOWN;                     /* that's for the next lesson */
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

:::solution app/main.c
```c
// main.c - the command line of ashpack
#define _POSIX_C_SOURCE 200809L
#include "ashpack.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct job {
    const char *command, *name;         /* the name is only for messages */
    FILE *in, *out;                     /* out is NULL for test and info */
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
    struct ash_packer *p = pack ? ash_packer_new() : NULL;
    struct ash_unpacker *u = pack ? NULL : ash_unpacker_new();
    int result = p || u ? work(j, p, u) : fail(j, "no memory");
    ash_packer_free(p);
    ash_unpacker_free(u);
    return result;
}

static int usage(void) {
    fprintf(stderr, "usage: ashpack COMMAND < INPUT\n"
                    "  pack     writes a gzip file to the output\n"
                    "  unpack   writes what's in a gzip file\n"
                    "  test     only says whether it's undamaged\n"
                    "  info     how it's packed\n");
    return 2;
}

int main(int argc, char **argv) {
    struct job j = { .command = argc == 2 ? argv[1] : "", .name = "input", .in = stdin };
    bool reads = strcmp(j.command, "test") == 0 || strcmp(j.command, "info") == 0;
    if (!reads && strcmp(j.command, "pack") != 0 && strcmp(j.command, "unpack") != 0) return usage();
    if (!reads) j.out = stdout;
    return run(&j);
}
```
:::

:::solution tests/check.h
```c
// check.h - the smallest test framework that is still pleasant to use
#ifndef CHECK_H
#define CHECK_H
#include <stdio.h>
#include <string.h>

static int check_count, check_failures;

#define CHECK(condition) do { \
        check_count++; \
        if (!(condition)) { \
            check_failures++; \
            printf("%s:%d: %s\n", __FILE__, __LINE__, #condition); \
        } \
    } while (0)

/* Shows both values, because "they differ" is never enough to find the mistake. */
#define CHECK_INT(actual, expected) do { \
        long long a_ = (long long)(actual), e_ = (long long)(expected); \
        check_count++; \
        if (a_ != e_) { \
            check_failures++; \
            printf("%s:%d: %s is %lld, expected %lld\n", __FILE__, __LINE__, #actual, a_, e_); \
        } \
    } while (0)

#define CHECK_TEXT(actual, expected) do { \
        const char *a_ = (actual), *e_ = (expected); \
        check_count++; \
        if (strcmp(a_, e_) != 0) { \
            check_failures++; \
            printf("%s:%d: %s is \"%s\", expected \"%s\"\n", __FILE__, __LINE__, #actual, a_, e_); \
        } \
    } while (0)

/* The last line of every main. */
static inline int check_result(void) {
    printf("%d checks, %d failed\n", check_count, check_failures);
    return check_failures == 0 ? 0 : 1;
}

#endif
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
};

/* Gives the library at most `in` bytes at once, and room for at most `out`. Each piece is a copy of exactly its
   size, so that a sanitizer sees every byte that's read or written too far. */
struct result unpack(const uint8_t *data, size_t size, size_t in, size_t out);
struct result pack(const uint8_t *data, size_t size, size_t in, size_t out);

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
    ash_packer_free(p);
    ash_unpacker_free(u);
    return r;
}

struct result unpack(const uint8_t *data, size_t size, size_t in, size_t out) {
    return run(NULL, ash_unpacker_new(), data, size, in, out);
}

struct result pack(const uint8_t *data, size_t size, size_t in, size_t out) {
    return run(ash_packer_new(), NULL, data, size, in, out);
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

int main(void) {
    uint8_t *data = malloc(SIZE);
    if (!data) return 1;
    test_sizes(data);
    test_pieces(data);
    free(data);
    return check_result();
}
```
:::

:::solution tests/test_unpack.c
```c
#include "check.h"
#include "crc.h"
#include "pieces.h"
#include <stdlib.h>

#define HEAD "\x1f\x8b\x08\x00\0\0\0\0\0\xff"
#define HELLO "\x01\x05\x00\xfa\xffhello\x86\xa6\x10\x36\x05\0\0\0"      /* stored, and the last block */

/* What comes out, or the error in brackets */
static const char *text(const void *data, size_t size, size_t in, size_t out) {
    static char shown[256];
    struct result r = unpack(data, size, in, out);
    snprintf(shown, sizeof shown, "%.*s%s%s%s", (int)r.size, (const char *)r.data, r.status == ASH_DONE ? "" : "(",
             r.status == ASH_DONE ? "" : ash_text(r.status), r.status == ASH_DONE ? "" : ")");
    free(r.data);
    return shown;
}
#define TEXT(literal) text(literal, sizeof(literal) - 1, 1000, 1000)

static void test_crc(void) {
    const uint8_t *digits = (const uint8_t *)"123456789";
    CHECK_INT(crc32_of(0, digits, 9), 0xcbf43926);      /* the value that everybody uses to check their CRC-32 */
    for (size_t cut = 0; cut <= 9; cut++) CHECK_INT(crc32_of(crc32_of(0, digits, cut), digits + cut, 9 - cut), 0xcbf43926);
    CHECK_INT(crc32_of(0, NULL, 0), 0);
}

static void test_good(void) {
    CHECK_TEXT(TEXT(HEAD HELLO), "hello");
    CHECK_TEXT(TEXT(HEAD "\0\0\0\xff\xff" HELLO), "hello");             /* an empty block before it */
    CHECK_TEXT(TEXT(HEAD HELLO HEAD HELLO), "hellohello");              /* two files in one are allowed */
    const char all[] = HEAD HELLO HEAD HELLO;
    for (size_t in = 1; in < sizeof all; in++)
        for (size_t out = 1; out < 12; out++) CHECK_TEXT(text(all, sizeof all - 1, in, out), "hellohello");
}

static void test_head(void) {
    CHECK_TEXT(TEXT("\x1f\x8b\x08\x08\0\0\0\0\0\xff" "name\0" HELLO), "hello");
    CHECK_TEXT(TEXT("\x1f\x8b\x08\x1c\0\0\0\0\0\xff" "\x03\0abc" "name\0" "comment\0" HELLO), "hello");
    CHECK_TEXT(TEXT("\x1f\x8b\x08\x04\0\0\0\0\0\xff" "\0\0" HELLO), "hello");
    CHECK_TEXT(TEXT("\x1f\x8b\x08\x02\0\0\0\0\0\xff" "\x90\xc9" HELLO), "hello");
    CHECK_TEXT(TEXT("\x1f\x8b\x08\x02\0\0\0\0\0\xff" "\x90\xca" HELLO), "(the checksum is wrong)");
    CHECK_TEXT(TEXT("\x1f\x8b\x08\x20\0\0\0\0\0\xff" HELLO), "(packed in a way that isn't known)");
    CHECK_TEXT(TEXT("\x1f\x8b\x07\x00\0\0\0\0\0\xff" HELLO), "(packed in a way that isn't known)");
}

static void test_bad(void) {
    CHECK_TEXT(TEXT(""), "(not a gzip file)");
    CHECK_TEXT(TEXT("P"), "(not a gzip file)");
    CHECK_TEXT(TEXT("PK\3\4"), "(not a gzip file)");
    CHECK_TEXT(TEXT(HEAD "\x01\x05\x00\xfb\xffhello\x86\xa6\x10\x36\x05\0\0\0"), "(the file is damaged)");
    CHECK_TEXT(TEXT(HEAD "\x01\x05\x00\xfa\xffhellp\x86\xa6\x10\x36\x05\0\0\0"), "hellp(the checksum is wrong)");
    CHECK_TEXT(TEXT(HEAD "\x01\x05\x00\xfa\xffhello\x86\xa6\x10\x36\x06\0\0\0"), "hello(the checksum is wrong)");
    CHECK_TEXT(TEXT(HEAD "\x07"), "(the file is damaged)");             /* there's no fourth kind of block */
    CHECK_TEXT(TEXT(HEAD "\x01\x05\x00\xfa\xffhe"), "he(the file ends too early)");
    CHECK_TEXT(TEXT(HEAD HELLO "x"), "hello(something else follows after the end)");
    CHECK_TEXT(TEXT(HEAD HELLO "something"), "hello(something else follows after the end)");
}

int main(void) {
    test_crc();
    test_good();
    test_head();
    test_bad();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - Why does the library not open files itself?
> - What does `last` tell the library that it can't find out alone?
> - Why is the size at the end of the file no good for allocating memory?
> - Why does nothing go wrong when the input ends in the middle of a number?

## Checkpoint

You have the frame: pieces, bits, errors and a checksum. Real gzip files still give you "packed in a way that isn't known". Next: [F3.2: Huffman codes](/tracks/c-full-scale/f3-2-huffman-codes), and after that, you can open every one of them.
