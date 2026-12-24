---
title: "F3.6: Fast, and ready for others"
group: "Level 3: Engine (ashpack)"
summary: Measure before you change anything, make the unpacker almost three times as fast, and ship a shared library that only shows what it promises.
decks: [c-lang]
labs: [linux-processes]
tags: [c, performance, libraries, packaging]
---
## What you'll build

```text
$ build/speed text
ashpack  -1   33.3%  pack   72.2 MB/s  unpack  341.5 MB/s
ashpack  -6   29.3%  pack   27.5 MB/s  unpack  376.7 MB/s
ashpack  -9   29.2%  pack   18.4 MB/s  unpack  380.5 MB/s
zlib     -1   35.8%  pack  113.9 MB/s  unpack  297.4 MB/s
zlib     -6   29.4%  pack   35.8 MB/s  unpack  320.4 MB/s
zlib     -9   29.3%  pack   22.2 MB/s  unpack  321.1 MB/s
```

This is 10 MB of text on one Linux machine, with zlib 1.3. Unpacking is faster than zlib here, and packing is slower. On your computer, the numbers will be different. There are also newer versions of zlib, made for speed, that beat both.

## What you'll learn

- Finding out where the time goes
- Four changes that brought something, and how much
- A **shared library** that hides its insides
- What you promise when others use your header

## Step 1: measure

Where does a program spend its time? Even experienced people guess wrong. So ask a profiler:

```bash
valgrind --tool=callgrind build/ashpack test notes.gz
callgrind_annotate callgrind.out.*
```

```text
huff_find       47.8%
codes_step      35.5%
crc32_of        13.2%
memcpy           3.2%
```

Three functions, and nearly everything is in there. Everything else can stay as simple as it is, and that's the more important message. On a Mac, valgrind isn't available. There, `sample` or Instruments from Xcode show you the same.

You also need a program that measures the same thing every time. `tools/speed.c` runs each job several times and takes the **fastest** run. The average would contain whatever else your computer was doing.

> [!NOTE]
> Always measure what will be used, a build with optimization. Without it, other things are slow.

## Step 2: ask a table

`huff_find` goes through a code bit by bit. But most codes are short, that's their whole point. So we look at the next 10 bits at once and have a table with the answer:

```c
static inline int huff_find(const struct huff *h, uint64_t bits, unsigned count, unsigned *length) {
    unsigned entry = h->fast[bits & ((1 << FAST_BITS) - 1)];
    if (entry == 0) return huff_find_long(h, bits, count, length);
    *length = entry & 15;
    return *length <= count ? (int)(entry >> 4) : HUFF_MORE;
}
```

The table has 1,024 entries. If `011` means B, then all 128 numbers that begin with these three bits lead to B. The unpacker then only takes the 3 bits.

What about codes with more than 10 bits? They have no entry and go the old way. They're rare, so it doesn't matter. A table for all 15 bits would have 32,768 entries, and it would have to be filled again for every block.

See how it's filled:

```c
    /* Every number of ten bits that begins with a short code gets an entry. */
    for (uint32_t bits = 0; bits < 1 << FAST_BITS; bits++) {
        unsigned length = 0;
        int symbol = huff_find_long(h, bits, FAST_BITS, &length);
        if (symbol >= 0) h->fast[bits] = (uint16_t)((unsigned)symbol << 4 | length);
    }
```

It asks the slow function. We know that one is right, so the two can't disagree. The slow way and the fast way are one truth, and not two.

## Step 3: eight at once

An ordinary computer handles 64 bits in one step. Whoever processes byte after byte uses an eighth of it.

**The checksum.** With one table, each byte has to wait for the one before. With eight tables, we can look up eight bytes at the same time and put the results together:

```c
uint32_t crc32_of(uint32_t before, const uint8_t *d, size_t size) {
    uint32_t c = ~before;
    for (; size >= 8; d += 8, size -= 8) {
        c ^= (uint32_t)d[0] | (uint32_t)d[1] << 8 | (uint32_t)d[2] << 16 | (uint32_t)d[3] << 24;
        c = crc_table[7][c & 0xff] ^ crc_table[6][c >> 8 & 0xff] ^ crc_table[5][c >> 16 & 0xff] ^ crc_table[4][c >> 24] ^
            crc_table[3][d[4]] ^ crc_table[2][d[5]] ^ crc_table[1][d[6]] ^ crc_table[0][d[7]];
    }
    for (; size > 0; d++, size--) c = crc_table[0][(c ^ *d) & 0xff] ^ c >> 8;
    return ~c;
}
```

The tables are worked out while **building**, by the small program `mkcrc`. That also removes a bug that has been waiting since the first lesson. `fill_table` filled the table at the first call, and with two threads at the same moment, one of them could have used a half-filled table. A constant table can't have such a problem.

**The bits.** `bits_fill` now takes 8 bytes from the input when they're there, and keeps as many as there's room for.

**The copying.** And here's a trap.

## Break it: copy eight bytes, always

```c
// naive.c - eight bytes at once, always
#include <stdio.h>
#include <string.h>

static void copy(char *to, size_t distance, size_t length) {
    for (const char *from = to - distance, *end = to + length; to < end; to += 8, from += 8) memcpy(to, from, 8);
}

int main(void) {
    char far[64] = "spark and ember, ", near[64] = "ash ";
    copy(far + 17, 17, 17);
    copy(near + 4, 4, 20);
    printf("%.34s\n%.24s\n", far, near);
}
```

```text
$ ./naive
spark and ember, spark and ember, 
ash ash 
```

The first one works. The second one goes back 4 bytes and copies 20, and should give `ash ` six times. But when it takes 8 bytes, only 4 of them have been written yet. The rest is zeros. You know the reason from F3.2: matches overlap themselves.

It works as soon as the distance is at least 8. So there are three cases:

```c
/* Repeats what was said `distance` bytes ago. It may overlap itself: distance 1 repeats one byte again and again.
   May write up to 7 bytes too many; there's room for them, and the next item writes over them. */
static void copy_match(uint8_t *to, size_t distance, size_t length) {
    const uint8_t *from = to - distance, *end = to + length;
    if (distance >= 8) {
        for (; to < end; to += 8, from += 8) memcpy(to, from, 8);
    } else if (distance == 1) {
        memset(to, *from, length);
    } else {
        while (to < end) *to++ = *from++;
    }
}
```

There's a second trap in it. It always writes whole steps of 8, so up to 7 bytes too many. The next item writes over them, but at the end of the buffer there has to be room. That's what `SPARE` is for. If you leave it out, the sanitizer finds it in the tests. All of these changes were only possible because the tests from five lessons were there.

## Step 4: what did it bring?

Unpacking the 10 MB of text, after each change:

| Change | MB per second |
|---|---|
| before | 141 |
| checksum with eight tables | 187 |
| table for the codes | 289 |
| 8 bytes at once for bits and copies | 380 |

The checksum was only 13 % of the instructions, and still brought a third more speed. Why? callgrind counts instructions and not time. In the old loop, every step had to wait for the one before, and waiting isn't counted. That's why you measure the time as well, after every single change. If something doesn't bring anything, take it out again. Fast code that isn't faster is only harder to read.

Packing went from 24 to 27 MB per second, with the same idea in `same`. For more, you'd have to change the search itself.

## Step 5: a library for strangers

So far, only our program uses the library. For others, it's built as a **shared library**, `libashpack.so`, on a Mac `libashpack.dylib`. Many programs then use one file, and when a bug is fixed, it's fixed in all of them.

Normally, everyone can call every function in it that isn't `static`. Then somebody uses `huff_build`, and you can never change it again. So we hide everything, and only show what's marked:

```c
#define ASH_API __attribute__((visibility("default")))
```

```text
$ nm -D --defined-only libashpack.so | wc -l
10
```

Ten functions. That's the promise. `tests/library.sh` checks that it stays that way.

The version number has a meaning. Its first part is in the name of the file, `libashpack.so.1`. As long as old programs still run with a new version, it stays 1. If you change the order of the fields in `struct ash_io`, you need a 2. That's one more reason why `struct ash_unpacker` was never in the header: we just changed it in this lesson, and nobody has to notice.

## Step 6: try it like a stranger

```bash
cmake --install build --prefix ~/.local
cc example.c $(pkg-config --cflags --libs ashpack) -o example
```

```text
ashpack 1.0.0: 39 bytes became 26
```

`pkg-config` reads the file `ashpack.pc`, in which it says where the library is. If it doesn't find it, set `PKG_CONFIG_PATH` to `~/.local/lib/pkgconfig`.

The header has `extern "C"` in it, so that C++ programs can use it too. And because "it works for me" isn't enough here either, the test installs the library into an empty directory and builds the example there, as C and as C++.

## Practice

**1.** The library packs one stream in one thread. How can you still use all cores of your computer? You need nothing but the shell.

:::hint
A gzip file may consist of several members. What does `cat` do with them?
:::

:::solution
```bash
split -b 2M notes part.
for f in part.??; do ashpack pack "$f" & done; wait
cat part.??.gz > notes.gz
gzip -t notes.gz && ashpack info notes.gz
```

```text
notes.gz: 1458884 bytes, unpacked 5000000 (29.2%)
  3 members, blocks: 0 stored, 0 fixed, 51 dynamic
```

Only 2,614 bytes more than in one piece, because each part begins with an empty window. The program `pigz` works in a similar way.
:::

**2.** Why does `speed` check that the unpacked data is the same as before, although there are tests?

:::answer
Because a wrong program can be very fast. If one side does nothing because of a mistake, the table would show a wonderful number, and you'd believe it.
:::

**3.** `ash_io` is in the header, with all of its fields. Would it be better hidden as well?

:::answer
The caller has to fill it in, so it must be known. That makes its layout a promise. We kept it small for that reason: two pointers and two sizes. If you expect to need more later, you can put a version number or some reserved fields in it from the start.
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

# The table for the checksum is worked out while building.
add_executable(mkcrc tools/mkcrc.c)
add_custom_command(OUTPUT crc_table.h COMMAND mkcrc > crc_table.h DEPENDS mkcrc)

# The library, twice: for our own program and tests, and one to share with others. In the shared one, only what
# has ASH_API can be seen. It gets bytes and gives bytes, and never touches a file or the screen.
include(GNUInstallDirs)
set(CORE core/codes.c core/crc.c core/format.c core/huff.c core/match.c core/pack.c core/unpack.c)
foreach(kind STATIC SHARED)
  string(TOLOWER core_${kind} name)
  add_library(${name} ${kind} ${CORE} ${CMAKE_CURRENT_BINARY_DIR}/crc_table.h)
  target_include_directories(${name} PUBLIC core PRIVATE ${CMAKE_CURRENT_BINARY_DIR})
  set_target_properties(${name} PROPERTIES OUTPUT_NAME ashpack C_VISIBILITY_PRESET hidden PUBLIC_HEADER core/ashpack.h
                        VERSION ${PROJECT_VERSION} SOVERSION ${PROJECT_VERSION_MAJOR})
  install(TARGETS ${name} PUBLIC_HEADER DESTINATION ${CMAKE_INSTALL_INCLUDEDIR})
endforeach()
add_dependencies(core_shared core_static)               # so that only one of them makes the table
configure_file(core/ashpack.pc.in ashpack.pc @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/ashpack.pc DESTINATION ${CMAKE_INSTALL_LIBDIR}/pkgconfig)

add_executable(ashpack app/main.c app/file.c)
target_link_libraries(ashpack PRIVATE core_static)
install(TARGETS ashpack)

# zlib is only needed to compare with it.
find_package(ZLIB)

add_executable(speed tools/speed.c)
target_link_libraries(speed PRIVATE core_static)
if(ZLIB_FOUND)
  target_link_libraries(speed PRIVATE ZLIB::ZLIB)
  target_compile_definitions(speed PRIVATE HAVE_ZLIB)
endif()

enable_testing()
add_library(pieces STATIC tests/pieces.c)
target_include_directories(pieces PUBLIC tests)
target_link_libraries(pieces PUBLIC core_static)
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
if(NOT SANITIZE)                                        # the sanitizers add calls and names of their own
  add_test(NAME shape COMMAND sh ${CMAKE_SOURCE_DIR}/tests/shape.sh $<TARGET_FILE:core_static>)
  add_test(NAME library COMMAND sh ${CMAKE_SOURCE_DIR}/tests/library.sh ${CMAKE_BINARY_DIR} ${CMAKE_SOURCE_DIR} ${CMAKE_C_COMPILER})
endif()

if(FUZZ)
  foreach(name unpack pack)
    add_executable(fuzz_${name} fuzz/fuzz_${name}.c)
    target_link_libraries(fuzz_${name} PRIVATE core_static ZLIB::ZLIB)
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

#ifdef __cplusplus
extern "C" {
#endif

/* Everything with ASH_API can be used from outside of the library. All else stays hidden. */
#if defined(__GNUC__)
#define ASH_API __attribute__((visibility("default")))
#else
#define ASH_API
#endif

#define ASH_VERSION "1.0.0"
ASH_API const char *ash_version(void);  /* of the library that's running, which may be another one */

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

ASH_API const char *ash_text(enum ash_status s);

/* Call ash_unpack again and again, until it says ASH_DONE or an error. `last` means that nothing comes
   after this input. Never keeps more than about 100 kB, however large the file is. */
ASH_API struct ash_unpacker *ash_unpacker_new(void);
ASH_API enum ash_status ash_unpack(struct ash_unpacker *u, struct ash_io *io, bool last);
ASH_API struct ash_facts ash_unpacker_facts(const struct ash_unpacker *u);

/* Stops with ASH_TOO_LARGE before giving out more than this. Without it, there's no limit. */
ASH_API void ash_unpacker_limit(struct ash_unpacker *u, uint64_t bytes);
ASH_API void ash_unpacker_free(struct ash_unpacker *u);

/* The same in the other direction. effort goes from 1 (fast) to 9 (small). */
ASH_API struct ash_packer *ash_packer_new(int effort);
ASH_API enum ash_status ash_pack(struct ash_packer *p, struct ash_io *io, bool last);
ASH_API void ash_packer_free(struct ash_packer *p);

#ifdef __cplusplus
}
#endif

#endif
```
:::

:::solution core/ashpack.pc.in
```text
prefix=@CMAKE_INSTALL_PREFIX@
libdir=${prefix}/@CMAKE_INSTALL_LIBDIR@
includedir=${prefix}/@CMAKE_INSTALL_INCLUDEDIR@

Name: ashpack
Description: Packs and unpacks gzip files
Version: @PROJECT_VERSION@
Libs: -L${libdir} -lashpack
Cflags: -I${includedir}
```
:::

:::solution core/bits.h
```c
// bits.h - reads and writes single bits. The first bit is the lowest one of the first byte.
#ifndef BITS_H
#define BITS_H
#include "ashpack.h"
#include <string.h>

struct bits {
    uint64_t hold;                      /* the next bits, the first one lowest */
    unsigned count;                     /* how many of them are valid */
};

/* Takes whole bytes from the input while there's room. Afterwards there are at least 56 bits, or the input is empty. */
static inline void bits_fill(struct bits *b, struct ash_io *io) {
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
    if (io->in_size >= 8) {             /* eight bytes at once, and then only as many count as there's room for */
        uint64_t next;
        memcpy(&next, io->in, 8);
        b->hold |= next << b->count;
        unsigned bytes = (63 - b->count) / 8;
        io->in += bytes;
        io->in_size -= bytes;
        b->count += bytes * 8;
        return;
    }
#endif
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

:::solution core/crc.c
```c
// crc.c - the checksum of gzip, CRC-32, eight bytes at a time
#include "crc.h"
#include "crc_table.h"

uint32_t crc32_of(uint32_t before, const uint8_t *d, size_t size) {
    uint32_t c = ~before;
    for (; size >= 8; d += 8, size -= 8) {
        c ^= (uint32_t)d[0] | (uint32_t)d[1] << 8 | (uint32_t)d[2] << 16 | (uint32_t)d[3] << 24;
        c = crc_table[7][c & 0xff] ^ crc_table[6][c >> 8 & 0xff] ^ crc_table[5][c >> 16 & 0xff] ^ crc_table[4][c >> 24] ^
            crc_table[3][d[4]] ^ crc_table[2][d[5]] ^ crc_table[1][d[6]] ^ crc_table[0][d[7]];
    }
    for (; size > 0; d++, size--) c = crc_table[0][(c ^ *d) & 0xff] ^ c >> 8;
    return ~c;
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
enum { FAST_BITS = 10 };
enum { HUFF_MORE = -1, HUFF_BAD = -2 };

struct huff {
    uint16_t counts[MAX_CODE + 1];      /* how many codes have this length */
    uint16_t symbols[MAX_SYMBOLS];      /* in the order of their codes */
    uint16_t fast[1 << FAST_BITS];      /* the next bits -> symbol << 4 | length, or 0 if the code is longer */
};

/* Builds the codes from their lengths; 0 means that a symbol isn't used. false if there are more codes than
   fit, or if some bits would mean nothing. Only a single code of one bit may stand alone. */
bool huff_build(struct huff *h, const uint8_t *lengths, int count);

/* Which symbol do these bits begin with? *length is the length of its code. HUFF_MORE if `count` bits aren't
   enough to know, HUFF_BAD if no symbol has such a code. */
int huff_find_long(const struct huff *h, uint64_t bits, unsigned count, unsigned *length);

static inline int huff_find(const struct huff *h, uint64_t bits, unsigned count, unsigned *length) {
    unsigned entry = h->fast[bits & ((1 << FAST_BITS) - 1)];
    if (entry == 0) return huff_find_long(h, bits, count, length);
    *length = entry & 15;
    return *length <= count ? (int)(entry >> 4) : HUFF_MORE;
}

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

    /* Every number of ten bits that begins with a short code gets an entry. */
    for (uint32_t bits = 0; bits < 1 << FAST_BITS; bits++) {
        unsigned length = 0;
        int symbol = huff_find_long(h, bits, FAST_BITS, &length);
        if (symbol >= 0) h->fast[bits] = (uint16_t)((unsigned)symbol << 4 | length);
    }
    return true;
}

/* Codes of the same length are consecutive numbers, so it's enough to know the first one and how many there are. */
int huff_find_long(const struct huff *h, uint64_t bits, unsigned count, unsigned *length) {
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

:::solution core/match.c
```c
// match.c - finds what was already said
#include "match.h"
#include <string.h>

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
#if defined(__GNUC__) && defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
    for (; n + 8 <= most; n += 8) {     /* eight at once: the lowest bit that differs tells where */
        uint64_t x, y;
        memcpy(&x, a + n, 8);
        memcpy(&y, b + n, 8);
        if (x != y) return n + (unsigned)__builtin_ctzll(x ^ y) / 8;
    }
#endif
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

:::solution core/unpack.c
```c
// unpack.c - reads gzip, and can stop after any byte and go on later
#include "bits.h"
#include "crc.h"
#include "format.h"
#include "huff.h"
#include <stdlib.h>
#include <string.h>

enum { SPARE = 8 };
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
    uint8_t data[2 * WINDOW + LONGEST + SPARE];
};

/* Nothing is taken before all of it is there. So we can stop here, and begin this step again when there's more. */
#define NEED(n) do { if (!bits_have(&u->bits, io, n)) return ASH_NEED_INPUT; } while (0)

const char *ash_version(void) { return ASH_VERSION; }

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
        u->bits.hold = 0;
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

/* Repeats what was said `distance` bytes ago. It may overlap itself: distance 1 repeats one byte again and again.
   May write up to 7 bytes too many; there's room for them, and the next item writes over them. */
static void copy_match(uint8_t *to, size_t distance, size_t length) {
    const uint8_t *from = to - distance, *end = to + length;
    if (distance >= 8) {
        for (; to < end; to += 8, from += 8) memcpy(to, from, 8);
    } else if (distance == 1) {
        memset(to, *from, length);
    } else {
        while (to < end) *to++ = *from++;
    }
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

:::solution tools/example.c
```c
// example.c - what a program looks like that uses the library. It's also valid C++.
#include <ashpack.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    const char *text = "ash ash ash ash ash ash ash ash ash ash";
    uint8_t packed[200];
    struct ash_io io;
    memset(&io, 0, sizeof io);
    io.in = (const uint8_t *)text;
    io.in_size = strlen(text);
    io.out = packed;
    io.out_size = sizeof packed;
    struct ash_packer *p = ash_packer_new(6);
    if (!p) return 1;
    enum ash_status s = ash_pack(p, &io, true);
    ash_packer_free(p);
    if (s != ASH_DONE) {
        fprintf(stderr, "%s\n", ash_text(s));
        return 1;
    }
    printf("ashpack %s: %u bytes became %u\n", ash_version(), (unsigned)strlen(text), (unsigned)(sizeof packed - io.out_size));
    return 0;
}
```
:::

:::solution tools/mkcrc.c
```c
// mkcrc.c - writes crc_table.h while the library is built
#include <stdint.h>
#include <stdio.h>

int main(void) {
    static uint32_t t[8][256];
    for (uint32_t b = 0; b < 256; b++) {
        uint32_t c = b;
        for (int bit = 0; bit < 8; bit++) c = c & 1 ? 0xedb88320 ^ c >> 1 : c >> 1;
        t[0][b] = c;
    }
    /* t[n][b] is the same byte with n zero bytes behind it. */
    for (int n = 1; n < 8; n++)
        for (int b = 0; b < 256; b++) t[n][b] = t[0][t[n - 1][b] & 0xff] ^ t[n - 1][b] >> 8;
    printf("// made by mkcrc.c\n#include <stdint.h>\nstatic const uint32_t crc_table[8][256] = {\n");
    for (int n = 0; n < 8; n++) {
        printf("{");
        for (int b = 0; b < 256; b++) printf("0x%08x,%s", (unsigned)t[n][b], b % 8 == 7 ? "\n" : " ");
        printf("},\n");
    }
    printf("};\n");
    return 0;
}
```
:::

:::solution tools/speed.c
```c
// speed.c - how fast is it, and how small does it get? Each number is the best of five runs.
#define _POSIX_C_SOURCE 200809L
#include "ashpack.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#ifdef HAVE_ZLIB
#include <zlib.h>
#endif

enum { RUNS = 5 };

static double seconds(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static size_t ash_way(int effort, const uint8_t *in, size_t size, uint8_t *out, size_t room) {
    struct ash_io io = { .in = in, .in_size = size, .out = out, .out_size = room };
    struct ash_packer *p = effort > 0 ? ash_packer_new(effort) : NULL;
    struct ash_unpacker *u = effort > 0 ? NULL : ash_unpacker_new();
    if (!p && !u) exit(1);
    if ((p ? ash_pack(p, &io, true) : ash_unpack(u, &io, true)) != ASH_DONE) exit(1);
    ash_packer_free(p);
    ash_unpacker_free(u);
    return room - io.out_size;
}

#ifdef HAVE_ZLIB
static size_t zlib_way(int effort, const uint8_t *in, size_t size, uint8_t *out, size_t room) {
    z_stream z = { .next_in = (Bytef *)(uintptr_t)in, .avail_in = (uInt)size, .next_out = out, .avail_out = (uInt)room };
    if (effort > 0) {
        if (deflateInit2(&z, effort, Z_DEFLATED, 31, 8, Z_DEFAULT_STRATEGY) != Z_OK || deflate(&z, Z_FINISH) != Z_STREAM_END) exit(1);
        deflateEnd(&z);
    } else {
        if (inflateInit2(&z, 31) != Z_OK || inflate(&z, Z_FINISH) != Z_STREAM_END) exit(1);
        inflateEnd(&z);
    }
    return z.total_out;
}
#endif

typedef size_t (*way)(int effort, const uint8_t *in, size_t size, uint8_t *out, size_t room);

static void measure(const char *name, way f, const uint8_t *data, size_t size, uint8_t *packed, uint8_t *back) {
    static const int efforts[] = { 1, 6, 9 };
    for (int i = 0; i < 3; i++) {
        double pack = 1e9, unpack = 1e9;
        size_t n = 0;
        for (int run = 0; run < RUNS; run++) {
            double t = seconds();
            n = f(efforts[i], data, size, packed, size + size / 8 + 1000);
            double middle = seconds();
            if (f(0, packed, n, back, size + 1) != size) exit(1);
            double end = seconds();
            if (middle - t < pack) pack = middle - t;
            if (end - middle < unpack) unpack = end - middle;
        }
        printf("%-8s -%d  %5.1f%%  pack %6.1f MB/s  unpack %6.1f MB/s\n", name, efforts[i], 100.0 * (double)n / (double)size,
               (double)size / 1e6 / pack, (double)size / 1e6 / unpack);
    }
}

int main(int argc, char **argv) {
    FILE *f = argc == 2 ? fopen(argv[1], "rb") : NULL;
    if (!f) {
        fprintf(stderr, "usage: speed FILE\n");
        return 2;
    }
    enum { MOST = 100000000 };
    uint8_t *data = malloc(MOST), *packed = malloc(MOST + MOST / 8 + 1000), *back = malloc(MOST + 1);
    if (!data || !packed || !back) return 1;
    size_t size = fread(data, 1, MOST, f);
    fclose(f);
    if (size == 0) return 1;
    measure("ashpack", ash_way, data, size, packed, back);
#ifdef HAVE_ZLIB
    measure("zlib", zlib_way, data, size, packed, back);
#endif
    free(data);
    free(packed);
    free(back);
    return 0;
}
```
:::

:::solution tests/library.sh
```sh
#!/bin/sh
# Installs the library somewhere, and builds a program with it as a stranger would. Usage: library.sh BUILD SOURCE CC
build=$1 source=$2 cc=$3 dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
fail() { echo "$1"; exit 1; }

cmake --install "$build" --prefix "$dir" > /dev/null || fail "can't install"
library=$(find "$dir" -name 'libashpack.so' -o -name 'libashpack.dylib' | head -n 1)
[ -n "$library" ] || fail "there's no shared library"

# Only our own names may be visible from outside. A Mac adds a _ to every name.
names=$(nm -g "$library" | awk 'NF == 3 && $2 ~ /[TDBRSV]/ { sub(/^_/, "", $3); print $3 }' | grep -vE '^_(init|fini|edata|end|_bss_start)$')
strange=$(echo "$names" | grep -v '^ash_')
[ -z "$strange" ] || fail "these names are visible: $strange"
[ "$(echo "$names" | wc -l)" -eq 10 ] || fail "not exactly 10 functions: $names"

lib=$(dirname "$library")
"$cc" -std=c17 -I "$dir/include" "$source/tools/example.c" -L "$lib" -Wl,-rpath,"$lib" -lashpack -o "$dir/example" || fail "can't build a program"
"$dir/example" | grep -q '39 bytes became' || fail "the program doesn't work"
"$cc" -x c++ -fsyntax-only -I "$dir/include" "$source/tools/example.c" || fail "the header isn't valid C++"
grep -q "^Version: " "$(find "$dir" -name ashpack.pc)" || fail "ashpack.pc is missing"
```
:::

:::solution tests/shape.sh
```sh
#!/bin/sh
# The core may only call what is on this list. Usage: shape.sh libashpack.a
allowed='^(malloc|calloc|free|qsort|bzero|bcmp|mem[a-z]+|_+.*_chk|_+stack_chk.*)$'
export LC_ALL=C

# nm prints what each file defines (T, D, R ...) and what it needs from others (U). A Mac adds a _ to every name.
names() { nm "$1" 2>/dev/null | awk -v want="$2" 'NF > 1 && $(NF - 1) ~ want { sub(/^_/, "", $NF); print $NF }' | sort -u; }
names "$1" '^[A-TV-Z]$' > shape.has
names "$1" '^U$' > shape.needs
extra=$(comm -13 shape.has shape.needs | grep -Ev "$allowed")
seen=$(grep -c -x calloc shape.needs)
rm -f shape.has shape.needs
if [ "$seen" != 1 ]; then
    echo "nm didn't even find calloc, so this test can't see anything"
    exit 1
fi
if [ -n "$extra" ]; then
    echo "the core calls something from outside:" $extra
    exit 1
fi
```
:::

## Self-check

> [!CHECK]
> - Why does the profiler come before the first change?
> - Why isn't it a problem that the fast table doesn't know all codes?
> - When may you copy 8 bytes at once?
> - Which changes to the library force you to raise the first version number?

## Checkpoint

You've built a library from a specification. It reads every gzip file, compares itself with the one the whole world uses, and in one thing it even wins. And you know what's behind the numbers.

In the last level it gets uncomfortable. **pyrewire** speaks TCP itself, over a network that loses packets, doubles them, and delivers them in the wrong order. Next: [F4.1: A network that loses things](/tracks/c-full-scale/f4-1-a-network-that-loses-things).
