---
title: "F3.3: Files from anyone"
group: "Level 3: Engine (ashpack)"
summary: Survive decompression bombs, write files that are complete or not there at all, and let a fuzzer compare your library with zlib.
decks: [c-lang]
labs: [linux-pipes-and-text]
tags: [c, secure-coding, testing, file-formats]
---
## What you'll build

```text
$ ashpack unpack notes.gz
ashpack: notes.gz: the result is already there; -f replaces it
$ ashpack unpack bomb.gz.gz && ashpack -m 100M unpack bomb.gz
ashpack: bomb.gz: larger than allowed
$ ls bomb
ls: cannot access 'bomb': No such file or directory
```

## What you'll learn

- **Decompression bombs**, and where a limit belongs
- Writing a file so that nobody ever sees half of it
- Testing against a **reference**: a program that's known to be right
- What it means when a fuzzer finds nothing

## Break it: 25 KB

Zeros can be packed well. "Go back 1, copy 258" needs only two bits when nothing else happens in the block. So a gzip file can grow by up to 1,032 times. The result is a gzip file full of repetitions again, and can be packed once more:

```text
$ head -c 10000000000 /dev/zero | gzip | gzip > bomb.gz.gz
$ ls -l bomb.gz.gz
... 24675 ...
$ ashpack unpack < bomb.gz.gz | ashpack unpack | wc -c
10000000000
```

25 KB become 10 GB. That fits into any mail. It took our program 37 seconds, and with a disk instead of `wc`, the disk would now be full.

A program that accepts packed uploads, unpacks attachments or scans archives meets such files, and not always by accident.

The library itself is fine with it. It needs less than 100 KB, however much comes out. The harm is done by whoever **collects** the output.

## Step 1: a limit where it can't be forgotten

You could count in the program that uses the library. Then every program has to think of it, and one will forget. So the library offers it:

```c
/* Gives out what's finished, as much as there's room for. */
static void give(struct ash_unpacker *u, struct ash_io *io) {
    size_t n = u->end - u->given;
    if (n > io->out_size) n = io->out_size;
    if (n > u->limit - u->facts.out) {
        n = (size_t)(u->limit - u->facts.out);
        u->failed = ASH_TOO_LARGE;
    }
    if (n == 0) return;
    memcpy(io->out, u->data + u->given, n);
    u->crc = crc32_of(u->crc, io->out, n);
    u->size += (uint32_t)n;
    u->facts.out += n;
    u->given += n;
    io->out += n;
    io->out_size -= n;
}
```

It gives out exactly as much as is allowed, and then says `ASH_TOO_LARGE`. The check is written as `n > limit - out`, and not as `out + n > limit`. The second one could overflow with a very large limit, and then it would always be false.

There's no limit unless you set one. We can't know what's normal in your program, and a hidden limit would one day damage somebody's backup. But the comment in the header says so in the first sentence, where it's read.

## Step 2: complete, or not there at all

What happens if the disk is full after half of the file? Or if the checksum at the very end is wrong? With `ashpack unpack < x.gz > x`, half of a file is there, and it looks like a whole one.

So with file names, the program writes under another name first:

```c
bool new_file_close(struct new_file *n, bool good) {
    if (!good) {
        fail(n, NULL);
        return true;
    }
    bool written = fflush(n->file) == 0 && fsync(fileno(n->file)) == 0;
    int why = errno;
    if (fclose(n->file) != 0 && written) {
        written = false;
        why = errno;
    }
    n->file = NULL;
    if (!written) return fail(n, strerror(why));
    /* link fails if the name is taken, so nobody's file gets lost, even if it appeared just now */
    if (n->replace ? rename(n->hidden, n->name) != 0 : link(n->hidden, n->name) != 0) return fail(n, strerror(errno));
    if (!n->replace) unlink(n->hidden);
    free(n->hidden);
    n->hidden = NULL;
    return true;
}
```

1. The data goes to `x.a7Bq2c`, in the **same directory**.
2. Only when everything was right, including the checksum, `fsync` makes sure it's on the disk.
3. Then it gets its real name. The system does that in one step. Everybody sees either nothing or the whole file.

If something goes wrong before that, the other name is deleted.

Look at the line with `link`. We asked whether the name was free when we began. But since then, a minute may have passed, and somebody else could have made a file with that name. `rename` would replace it without a word. `link` fails if the name is taken. Between asking and doing, the world can change, so let the system do both at once.

The old file is never deleted, unlike with `gzip`. That's a decision. A tool that deletes should be asked to.

The new file also gets the rights of the old one. If `salaries.gz` can only be read by you, then `salaries` shouldn't be open to everybody.

## Step 3: everything that can happen on the way

`test_damage.c` takes one good file and mistreats it completely. First it's cut after every single byte. Then every single **bit** is turned around:

```c
/* Each single bit, one after the other. The checksum has to find what the rules don't. */
static void test_flipped(void) {
    uint8_t copy[sizeof packed];
    int same = 0;
    struct result good = unpack(packed, sizeof packed, 64, 64);
    CHECK_INT(good.status, ASH_DONE);
    for (size_t bit = 0; bit < sizeof packed * 8; bit++) {
        memcpy(copy, packed, sizeof packed);
        copy[bit / 8] ^= (uint8_t)(1 << bit % 8);
        struct result r = unpack_most(copy, sizeof copy, 64, 64, 1000000);
        if (r.status == ASH_DONE) {
            same++;
            CHECK(r.size == good.size && memcmp(r.data, good.data, r.size) == 0);
        }
        free(r.data);
    }
    CHECK_INT(same, 50);                                /* 49 in the head, such as the time, and one that only fills up a byte */
    free(good.data);
}
```

That's 976 damaged files. In 50 of them the content is still right, because the bit was in the time or in another part that doesn't matter. All others must be noticed, by the rules or by the checksum.

The number 50 is in the test on purpose. If it changes, we've become more careless or stricter, and either way we want to know.

## Step 4: ask someone who knows

With your own tests, you test what you've understood. If you've misread the standard, your test has the same mistake. In this level, there's something better: zlib has done this for thirty years, on billions of machines.

```c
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
```

It has settings that no normal program uses, such as "Huffman only" or a tiny memory. They produce files that `gzip` would never write, and that are allowed all the same.

The library doesn't need zlib, only the test does. If it isn't there, CMake leaves this test out.

## Step 5: let a machine search for a disagreement

In [level 1](/tracks/c-full-scale/f1-5-live), the fuzzer looked for crashes. With a reference, it can look for something much better, for files on which the two **disagree**:

```c
    z_stream z = { .next_in = (Bytef *)(uintptr_t)data, .avail_in = (uInt)size, .next_out = theirs, .avail_out = MOST };
    if (inflateInit2(&z, 31) != Z_OK) return 0;
    int r = inflate(&z, Z_FINISH);
    int good = r == Z_STREAM_END && z.avail_in == 0;
    if (good != (s == ASH_DONE)) abort();
    if (good && (z.total_out != MOST - io.out_size || memcmp(ours, theirs, z.total_out) != 0)) abort();
    inflateEnd(&z);
```

It's not only about the content. Both must have the same opinion on whether the file is good. If one accepts what the other refuses, one of them has misread the standard.

The first byte of the input says into which pieces the rest is cut. So the fuzzer also searches for a place where stopping and going on doesn't work.

```bash
CC=clang cmake -S . -B fuzzing -DSANITIZE=ON -DFUZZ=ON && cmake --build fuzzing
mkdir -p corpus && fuzzing/fuzz_unpack -max_total_time=60 corpus
```

```text
Done 658104 runs in 76 second(s)
```

Not a single disagreement. What do you know now? Not that the program is right. You know that a machine that learns from every new path through the code searched for 76 seconds and found nothing. So let it run longer now and then, and always after you've changed something.

> [!TIP]
> Give the fuzzer a few small, good gzip files in `corpus` to begin with. It would take a long time to come up with a valid head and a matching checksum by chance.

## Practice

**1.** A fixed limit doesn't fit everything. Add `-r RATIO`: refuse a file that grows more than so many times.

:::hint
`ash_unpacker_facts` knows both numbers at any time. And small files of the same letter are harmless, although they grow a lot.
:::

:::solution
Add `unsigned ratio;` to `struct job` and `-r` to `main`. In `work`, after the call of the library:

```c
/* 1 MB is always fine. Above that, the file may not become more than `ratio` times larger. */
struct ash_facts f = u ? ash_unpacker_facts(u) : (struct ash_facts){ 0 };
if (j->ratio > 0 && f.out > 1 << 20 && f.out / j->ratio > f.in) return fail(j, "suspicious: it grows too much");
```

An ordinary text grows 3 to 5 times, and a log file 10 to 20 times. With 200, hardly anything honest is stopped.
:::

**2.** Somebody has packed 5 GB of zeros into a file, and your limit is 100 MB. How much time does the attacker cost you?

:::answer
As much as unpacking 100 MB, which is some tenths of a second. That's the point of a limit: it isn't about the size of the attack any more, only about the size of your limit. But think about how many such files somebody may send you each minute.
:::

**3.** Why does `new_file_open` create the hidden file in the same directory, and not in `/tmp`?

:::answer
`/tmp` can be another disk. Then giving it a new name isn't possible, and it would have to be copied. In the middle of the copy, others would see half a file again, which is exactly what we want to prevent.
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
add_library(core STATIC core/crc.c core/format.c core/huff.c core/pack.c core/unpack.c)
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
  foreach(name unpack)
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

/* The same in the other direction. */
struct ash_packer *ash_packer_new(void);
enum ash_status ash_pack(struct ash_packer *p, struct ash_io *io, bool last);
void ash_packer_free(struct ash_packer *p);
#endif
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
    uint64_t limit;
    size_t member;                      /* where this member begins in `data`: a match can't reach over it */
    size_t given, end;                  /* data[given] to data[end - 1] still has to be given out */
    uint8_t data[2 * WINDOW + LONGEST];
};

/* Nothing is taken before all of it is there. So we can stop here, and begin this step again when there's more. */
#define NEED(n) do { if (!bits_have(&u->bits, io, n)) return ASH_NEED_INPUT; } while (0)

struct ash_unpacker *ash_unpacker_new(void) {
    struct ash_unpacker *u = calloc(1, sizeof *u);
    if (u) u->limit = UINT64_MAX;
    return u;
}

void ash_unpacker_free(struct ash_unpacker *u) { free(u); }
struct ash_facts ash_unpacker_facts(const struct ash_unpacker *u) { return u->facts; }
void ash_unpacker_limit(struct ash_unpacker *u, uint64_t bytes) { u->limit = bytes; }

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
    case ASH_TOO_LARGE: return "larger than allowed";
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
    if (n > u->limit - u->facts.out) {
        n = (size_t)(u->limit - u->facts.out);
        u->failed = ASH_TOO_LARGE;
    }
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

:::solution app/file.h and app/file.c
```c
// file.h - writes a file so that it's there completely, or not at all
#ifndef FILE_H
#define FILE_H
#include <stdbool.h>
#include <stdio.h>

struct new_file {
    FILE *file;
    const char *name, *problem;
    char *hidden;                       /* the name while it's being written */
    bool replace;
};

/* Gets the rights of `like`. false if it can't be done; `problem` says why. */
bool new_file_open(struct new_file *n, const char *name, FILE *like, bool replace);

/* Gives it its real name, if `good`. Otherwise nothing is left of it. */
bool new_file_close(struct new_file *n, bool good);

#endif
```

```c
// file.c - writes a file so that it's there completely, or not at all
#define _POSIX_C_SOURCE 200809L
#include "file.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static bool fail(struct new_file *n, const char *problem) {
    n->problem = problem;
    if (n->file) fclose(n->file);
    if (n->hidden) unlink(n->hidden);
    free(n->hidden);
    n->file = NULL;
    n->hidden = NULL;
    return false;
}

bool new_file_open(struct new_file *n, const char *name, FILE *like, bool replace) {
    struct stat old;
    *n = (struct new_file){ .name = name, .replace = replace };
    if (!replace && access(name, F_OK) == 0) return fail(n, "the result is already there; -f replaces it");
    if (fstat(fileno(like), &old) != 0) return fail(n, strerror(errno));
    if (!S_ISREG(old.st_mode)) return fail(n, "not an ordinary file");
    size_t size = strlen(name) + 8;
    char *hidden = malloc(size);
    if (!hidden) return fail(n, "no memory");
    snprintf(hidden, size, "%s.XXXXXX", name);
    int fd = mkstemp(hidden);           /* in the same directory, because only there can it get another name later */
    if (fd < 0) {
        int why = errno;
        free(hidden);
        return fail(n, strerror(why));
    }
    n->hidden = hidden;
    if (fchmod(fd, old.st_mode & 0777) != 0 || !(n->file = fdopen(fd, "wb"))) {
        int why = errno;
        close(fd);
        return fail(n, strerror(why));
    }
    return true;
}

bool new_file_close(struct new_file *n, bool good) {
    if (!good) {
        fail(n, NULL);
        return true;
    }
    bool written = fflush(n->file) == 0 && fsync(fileno(n->file)) == 0;
    int why = errno;
    if (fclose(n->file) != 0 && written) {
        written = false;
        why = errno;
    }
    n->file = NULL;
    if (!written) return fail(n, strerror(why));
    /* link fails if the name is taken, so nobody's file gets lost, even if it appeared just now */
    if (n->replace ? rename(n->hidden, n->name) != 0 : link(n->hidden, n->name) != 0) return fail(n, strerror(errno));
    if (!n->replace) unlink(n->hidden);
    free(n->hidden);
    n->hidden = NULL;
    return true;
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
    fprintf(stderr, "usage: ashpack [-f] [-m SIZE] COMMAND [FILE ...]\n"
                    "  pack     writes FILE.gz\n"
                    "  unpack   writes FILE from FILE.gz\n"
                    "  test     only says whether it's undamaged\n"
                    "  info     how it's packed\n"
                    "Without a FILE, it reads the input and writes to the output.\n"
                    "  -f       replaces a file that's already there\n"
                    "  -m SIZE  unpacks no more than this, for example 100M\n");
    return 2;
}

int main(int argc, char **argv) {
    struct job j = { .name = "input", .in = stdin };
    for (int c; (c = getopt(argc, argv, "fm:")) != -1;) {
        if (c == 'f') j.replace = true;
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

:::solution tests/program.sh
```sh
#!/bin/sh
# The whole program, with real files and with gzip. Usage: program.sh ASHPACK
ash=$1 failed=0 dir=$(mktemp -d)
cd "$dir" || exit 1
trap 'rm -rf "$dir"' EXIT
fail() { echo "$1"; failed=1; }

i=0
while [ $i -lt 5000 ]; do echo "line $i of the log, and nothing happened"; i=$((i + 1)); done > log
cp log before
chmod 640 log
"$ash" pack log || fail "pack doesn't work"
gzip -t log.gz || fail "gzip doesn't like our file"
[ "$(ls -l log.gz | cut -c 1-10)" = "-rw-r-----" ] || fail "the new file has other rights than the old one"
"$ash" pack log 2> message && fail "it replaced a file without being asked"
grep -q "already there" message || fail "the message is wrong: $(cat message)"
rm log
"$ash" unpack log.gz && cmp log before || fail "unpack gives something else"
gzip -c before | "$ash" unpack | cmp - before || fail "it can't read what gzip writes"
"$ash" pack < before | gzip -dc | cmp - before || fail "gzip can't read what it writes"

head -c 500 log.gz > cut.gz
"$ash" unpack cut.gz 2> message && fail "a file that was cut off is fine"
[ -e cut ] && fail "half a file was left behind"
"$ash" -m 1k unpack < log.gz > small 2> message && fail "the limit doesn't work"
[ "$(wc -c < small)" -eq 1024 ] || fail "the limit is wrong"
"$ash" test log.gz cut.gz 2> message && fail "one bad file of two is fine"
"$ash" test nowhere.gz 2> message && fail "a missing file is fine"
"$ash" unpack before 2> message && fail "it unpacked a file without .gz"
[ -z "$(ls | grep -E '\.[A-Za-z0-9]{6}$')" ] || fail "something was left behind: $(ls)"
if [ -c /dev/full ]; then "$ash" pack < before > /dev/full 2> message && fail "a full disk is fine"; fi
exit $failed
```
:::

:::solution tests/test_damage.c
```c
// Everything that can happen to a file on its way: it's cut off, bits change, or somebody made it on purpose
#include "check.h"
#include "pieces.h"
#include <stdlib.h>

/* From gzip: a text with a dynamic block */
static const uint8_t packed[] = {
    0x1f, 0x8b, 0x08, 0x00, 0x00, 0x00, 0x00, 0x00, 0x02, 0x03, 0x45, 0xcf, 0x4b, 0x0a, 0xc0, 0x20,
    0x0c, 0x45, 0xd1, 0xad, 0x64, 0x01, 0x0e, 0x4c, 0xfc, 0x2f, 0xa7, 0x05, 0x47, 0xa5, 0x50, 0x74,
    0xff, 0x50, 0x28, 0x79, 0xaf, 0xd3, 0x43, 0x6e, 0xa2, 0xfb, 0x39, 0xd6, 0x25, 0x51, 0xe6, 0x7d,
    0xce, 0x25, 0x31, 0xc8, 0xfe, 0x40, 0x1d, 0x1a, 0x20, 0x3b, 0x68, 0x86, 0x0c, 0x17, 0x53, 0x46,
    0x15, 0xd4, 0x41, 0x56, 0x9c, 0x98, 0x25, 0x0c, 0x29, 0xbb, 0x8c, 0x55, 0xca, 0xae, 0xe2, 0x9e,
    0x15, 0x50, 0xc7, 0x9b, 0xd8, 0x25, 0x87, 0xff, 0x1a, 0x5f, 0xc9, 0x2a, 0x37, 0x2c, 0x32, 0x50,
    0x33, 0xd0, 0x60, 0xe8, 0xc2, 0x2c, 0xf1, 0x18, 0xb3, 0x8a, 0x21, 0x65, 0x36, 0xf0, 0x3b, 0xab,
    0x41, 0x5e, 0x2d, 0xd7, 0xe2, 0x35, 0x4a, 0x01, 0x00, 0x00,
};

static void test_cut(void) {
    for (size_t n = 0; n < sizeof packed; n++) {
        struct result r = unpack(packed, n, 64, 64);
        CHECK(r.status == (n < 3 ? ASH_NOT_GZIP : ASH_CUT));
        free(r.data);
    }
}

/* Each single bit, one after the other. The checksum has to find what the rules don't. */
static void test_flipped(void) {
    uint8_t copy[sizeof packed];
    int same = 0;
    struct result good = unpack(packed, sizeof packed, 64, 64);
    CHECK_INT(good.status, ASH_DONE);
    for (size_t bit = 0; bit < sizeof packed * 8; bit++) {
        memcpy(copy, packed, sizeof packed);
        copy[bit / 8] ^= (uint8_t)(1 << bit % 8);
        struct result r = unpack_most(copy, sizeof copy, 64, 64, 1000000);
        if (r.status == ASH_DONE) {
            same++;
            CHECK(r.size == good.size && memcmp(r.data, good.data, r.size) == 0);
        }
        free(r.data);
    }
    CHECK_INT(same, 50);                                /* 49 in the head, such as the time, and one that only fills up a byte */
    free(good.data);
}

static void test_noise(void) {
    uint8_t noise[200];
    uint32_t r = 1;
    for (int round = 0; round < 20000; round++) {
        for (size_t i = 0; i < sizeof noise; i++) noise[i] = (uint8_t)dice(&r);
        memcpy(noise, packed, 10);                      /* a good head, so that it gets further */
        struct result got = unpack_most(noise, sizeof noise, 1 + dice(&r) % 200, 1 + dice(&r) % 300, 100000);
        CHECK(got.status > ASH_NEED_ROOM);
        free(got.data);
    }
}

static void test_limit(void) {
    struct result good = unpack(packed, sizeof packed, 64, 64);
    struct result r = unpack_most(packed, sizeof packed, 64, 64, good.size);
    CHECK_INT(r.status, ASH_DONE);                      /* exactly as much as allowed */
    CHECK_INT(r.size, good.size);
    free(r.data);
    r = unpack_most(packed, sizeof packed, 64, 64, good.size - 1);
    CHECK_INT(r.status, ASH_TOO_LARGE);
    CHECK_INT(r.size, good.size - 1);
    free(r.data);
    free(good.data);
}

int main(void) {
    test_cut();
    test_flipped();
    test_noise();
    test_limit();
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
    for (int i = 0; i < SAMPLES; i++) {
        sample(i, data, SIZE);
        for (size_t size = 0; size <= SIZE; size = size * 7 + 1) {
            struct result p = pack(data, size, SIZE, SIZE);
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

:::solution fuzz/fuzz_unpack.c
```c
// fuzz_unpack.c - whatever arrives, we and zlib have to agree whether it's good, and what's in it
#include "ashpack.h"
#include <stdlib.h>
#include <string.h>
#include <zlib.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

enum { MOST = 1 << 20 };

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    static uint8_t ours[MOST], theirs[MOST];
    if (size == 0) return 0;
    size_t piece = data[0] % 64 + 1u;                   /* the first byte says how the rest is cut up */
    data++;
    size--;

    struct ash_unpacker *u = ash_unpacker_new();
    if (!u) return 0;
    struct ash_io io = { .in = data, .out = ours, .out_size = MOST };
    enum ash_status s;
    size_t given = 0;
    do {
        size_t n = size - given < piece ? size - given : piece;
        io.in_size += n;
        given += n;
        s = ash_unpack(u, &io, given == size);
    } while (s == ASH_NEED_INPUT);
    unsigned members = ash_unpacker_facts(u).members;
    ash_unpacker_free(u);
    if (s == ASH_NEED_ROOM || members > 1) return 0;    /* zlib reads only the first member */

    z_stream z = { .next_in = (Bytef *)(uintptr_t)data, .avail_in = (uInt)size, .next_out = theirs, .avail_out = MOST };
    if (inflateInit2(&z, 31) != Z_OK) return 0;
    int r = inflate(&z, Z_FINISH);
    int good = r == Z_STREAM_END && z.avail_in == 0;
    if (good != (s == ASH_DONE)) abort();
    if (good && (z.total_out != MOST - io.out_size || memcmp(ours, theirs, z.total_out) != 0)) abort();
    inflateEnd(&z);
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
```
:::

## Self-check

> [!CHECK]
> - Why is the limit in the library, and why isn't it set by default?
> - How does the program make sure that nobody ever sees half a file?
> - What does a comparison with zlib find that your own tests can't?
> - What do you know after a fuzzer has found nothing?

## Checkpoint

The reading half is finished, and it has held against everything we could throw at it. Now for the other direction, where the standard only says what the result must look like, and not how to find it. Next: [F3.4: Finding repeats](/tracks/c-full-scale/f3-4-finding-repeats).
