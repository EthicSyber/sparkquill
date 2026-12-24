---
title: "F1.1: Bytes you can't trust"
group: "Level 1: Solid (sparkscope)"
summary: Start the traffic analyzer - open a capture file, give the program one safe way to read bytes, and a core that touches nothing outside itself.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, secure-coding]
---
## What you'll build

When something is wrong on a network, somebody records the traffic with `tcpdump` or Wireshark. The result is a **capture**: every packet, byte by byte. Half an hour of a small office is easily a million packets, and nobody reads those. **sparkscope** will. By the end of level 1 it says this:

```text
scan    10.20.0.99      tried 200 ports on 1 machine, and 2 answered
beacon  10.20.0.23      calls 198.51.100.66 port 443 (cdn-sync.example) every 30 s, 19 times so far
tunnel  10.20.0.22      asked for 60 different names in example.net, 39 characters long on average
```

Today it learns to open the file:

```text
$ sparkscope info demo.pcap
4796 packets, 3.5 MB, 584.6 s from 2026-12-21 08:00:01 UTC
$ sparkscope info cut.pcap
2531 packets, 1.8 MB, 281.7 s from 2026-12-21 08:00:01 UTC
sparkscope: cut.pcap: packet 2532: the file ends in the middle of it
```

You don't need to know networking. Everything the program has to know about packets is explained when it comes up.

## What you'll learn

- Splitting a program into a **core** that decides and an **edge** that reads and prints
- One small type through which every untrusted byte has to pass
- File formats, byte order, and sizes that somebody else chose
- A test framework in 40 lines

## Step 1: the project

```bash
mkdir -p sparkscope/core sparkscope/app sparkscope/tests sparkscope/tools
cd sparkscope && git init
```

Take three files from [the files](#the-files) now, without studying them: `tests/build.h` and `tests/build.c` make packets, and `tools/mkdemo.c` uses them to write `demo.pcap`. We'll look inside when we need them.

`demo.pcap` holds ten minutes in a small office. Four computers visit websites, and three things happen that shouldn't.

## Break it: the short way

A capture file has a header of 24 bytes. Then, for each packet, there's a header of 16 bytes with its size, and the packet itself. C has structs and `fread`, so this looks like a short program:

```c
#include <stdint.h>
#include <stdio.h>

struct file_header { uint32_t magic; uint16_t major, minor; uint32_t zone, sigfigs, snaplen, link; };
struct record_header { uint32_t seconds, micros, kept, length; };

int main(int argc, char **argv) {
    struct file_header file;
    struct record_header record;
    uint8_t bytes[65536];
    unsigned packets = 0;
    FILE *f = fopen(argv[argc - 1], "rb");
    fread(&file, sizeof file, 1, f);
    while (fread(&record, sizeof record, 1, f) == 1) {
        fread(bytes, 1, record.kept, f);
        packets++;
    }
    printf("%u packets\n", packets);
    return 0;
}
```

It works on the first try:

```text
$ ./naive demo.pcap
4796 packets
```

Now three other files. `cut.pcap` is the first half of the same capture, because the disk was full. `big.pcap` has the same packets, written by a computer that stores numbers the other way round. And in `evil.pcap`, somebody wrote 70000 as the size of a packet:

```text
$ ./naive cut.pcap
2532 packets
$ ./naive big.pcap
*** buffer overflow detected ***: terminated
$ ./naive evil.pcap
*** buffer overflow detected ***: terminated
```

- **The cut file counts as fine.** The last of these packets isn't even whole. A program that searches for attacks would now say "nothing found" about the hour that's missing.
- **The other two write over the stack.** `record.kept` comes from the file, and `fread` believes it. This time the compiler's protection stopped the program. Without it, whoever made the file decides what's written over your return address.

Tools like this one read what attackers send, because that's their job. Wireshark gets new security fixes for its decoders every year. So before we read a single packet, we need a way of reading that can't go wrong.

## Step 2: a window onto bytes

```c
struct view {
    const uint8_t *at;                  /* the next byte */
    size_t left;                        /* how many there are from here */
    bool ok;                            /* false as soon as one read went too far, and it stays false */
};
```

A pointer alone doesn't know where its memory ends. A `view` does. And there's exactly **one** function that moves it forward:

```c
struct view view_take(struct view *v, size_t n) {
    if (!v->ok || n > v->left) {
        *v = (struct view){ .at = v->at, .left = 0, .ok = false };
        return *v;
    }
    struct view part = { .at = v->at, .left = n, .ok = true };
    v->at += n;
    v->left -= n;
    return part;
}
```

Everything else is built on that one:

```c
bool view_copy(struct view *v, void *out, size_t n) {
    struct view part = view_take(v, n);
    if (part.ok) memcpy(out, part.at, n);
    else memset(out, 0, n);
    return part.ok;
}

uint16_t view_be16(struct view *v) {
    uint8_t b[2];
    view_copy(v, b, sizeof b);
    return (uint16_t)(b[0] << 8 | b[1]);
}
```

**The error sticks.** You could check after every read. A header with twelve fields then has twelve `if`s, and one day somebody forgets the ninth. With a view you read all twelve and ask once: `if (!v.ok)`. A read that went too far gives 0, never whatever was in memory, and every read after it gives 0 as well.

Why compare `n > v->left` and not `v->at + n > end`? Because `at + n` may be far outside of the buffer, and just calculating such a pointer is already undefined behaviour. Compare sizes, not pointers.

> [!NOTE]
> `view_be16` puts the number together from single bytes. That gives the same result on every computer, whatever its own byte order is, and it doesn't care whether the address is even. "Big-endian" means that the largest part comes first, as in the way we write numbers. Networks do it like that, and most computers do it the other way round.

## Step 3: decide what goes where

Now the most important decision of the whole level. sparkscope gets two folders:

```text
app/    the edge:  main.c     arguments, exit codes
                   input.c    files and pipes
                   print.c    text for people
           |
           v  bytes go in, answers come out
core/   the core:  view.c     the only code that reads untrusted bytes
                   capture.c  headers of a capture file
```

**The core never opens a file, prints, or looks at the clock.** It gets values and returns values. That brings three things:

1. A test for it is an array of bytes and a line that checks the answer. No files, no setup.
2. When the packets come from a live network in F1.5, the core won't change at all.
3. When there's a bug, you know where to look: either the wrong bytes went in, or the core made a mistake with the right ones.

The arrows go in one direction only. In F1.5 a test will make sure that it stays so.

## Step 4: the header

```c
enum capture_result capture_header(struct view v, struct capture *out) {
    struct capture c = { 0 };
    uint32_t magic = view_be32(&v);
    if (!v.ok) return CAPTURE_SHORT;
    switch (magic) {
    case 0xa1b2c3d4: c.big_endian = true; break;
    case 0xa1b23c4d: c.big_endian = true; c.nanoseconds = true; break;
    case 0xd4c3b2a1: break;
    case 0x4d3cb2a1: c.nanoseconds = true; break;
    case 0x0a0d0d0a: return CAPTURE_PCAPNG;
    default: return CAPTURE_NOT_PCAP;
    }
    uint16_t major = u16(&c, &v);
    view_take(&v, 2 + 4 + 4 + 4);       /* minor version, two unused fields, the snapshot length */
    c.link = u32(&c, &v) & 0xffff;      /* the upper half holds flags */
    if (!v.ok) return CAPTURE_SHORT;
    if (major != 2) return CAPTURE_VERSION;
    if (c.link != LINK_ETHERNET) return CAPTURE_LINK;
    *out = c;
    return CAPTURE_OK;
}
```

The first four bytes are the **magic number**. It says what kind of file this is, and also in which order the computer that wrote it stores its numbers: they're the same four bytes, forwards or backwards. After that, `u16` and `u32` read in the right order.

A pcapng file gets a result of its own, since that's what Wireshark writes by default. "This isn't a pcap file" would be true, and useless. The message says how to convert it instead.

And nothing is written to `*out` until everything is right. Whoever calls this never sees half a result.

## Step 5: a size is a claim

```c
enum capture_result capture_record(const struct capture *c, struct view v, struct record *out) {
    int64_t seconds = u32(c, &v);
    int64_t fraction = u32(c, &v);
    struct record r = { 0 };
    r.kept = u32(c, &v);
    r.length = u32(c, &v);
    if (!v.ok) return CAPTURE_SHORT;
    if (r.kept > MAX_PACKET || r.kept > r.length) return CAPTURE_BAD_RECORD;
    if (fraction >= (c->nanoseconds ? 1000000000 : 1000000)) return CAPTURE_BAD_RECORD;
    r.time = seconds * 1000000000 + fraction * (c->nanoseconds ? 1 : 1000);
    *out = r;
    return CAPTURE_OK;
}
```

`kept` is how many bytes of the packet are in the file, and `length` is how many there were on the wire. The first can be smaller, because `tcpdump -s 96` only keeps the beginning of each packet. It can't be larger. And it can't be more than 262144, the most that tcpdump ever keeps.

So this line refuses a file before anybody reserves memory for it or reads into a buffer. Checking a number **where it comes in** means that the rest of the program can rely on it.

> [!PITFALL]
> It's tempting to write `struct record r = { .kept = u32(c, &v), .length = u32(c, &v) };`. It compiles without a warning, and it's wrong. In C, the values between the braces may be worked out **in any order**, like the arguments of a function. If the second is read first, the two sizes change places. When a call moves something forward, give it a line of its own.
>
> This isn't theory. The first version of `mkdemo.c` had two random numbers in one function call. GCC and Clang then wrote two different files from the same source.

## Step 6: the edge

```c
bool input_next(struct input *in) {
    uint8_t header[RECORD_HEADER];
    size_t n = fread(header, 1, sizeof header, in->file);
    if (n == 0 && feof(in->file)) return false;
    enum capture_result r = CAPTURE_SHORT;
    if (n == sizeof header) r = capture_record(&in->capture, view_of(header, n), &in->record);
    if (r == CAPTURE_OK && fread(in->bytes, 1, in->record.kept, in->file) == in->record.kept) {
        in->packets++;
        return true;
    }
    const char *why = ferror(in->file) ? strerror(errno)
                    : r == CAPTURE_BAD_RECORD ? capture_message(r) : "the file ends in the middle of it";
    snprintf(in->error, sizeof in->error, "packet %llu: %s", (unsigned long long)in->packets + 1, why);
    return false;
}
```

There are three ways out of here: a packet, the end, or a problem. The function returns `false` for the last two, and `error` tells them apart. The end is only the end if the file stops **exactly between two packets**. One byte more, and something is missing.

`main.c` has one place where that becomes a message and an exit code:

```c
/* Says why the reading stopped. "Nothing found" and "couldn't read it" must never look the same. */
static int finish(struct input *in, const char *path, int code) {
    if (fflush(stdout) != 0) {
        perror("sparkscope: can't write the result");
        code = EXIT_PROBLEM;
    }
    if (in->error[0]) {
        fprintf(stderr, "sparkscope: %s: %s\n", path, in->error);
        code = EXIT_PROBLEM;
    }
    input_close(in);
    return code;
}
```

`fflush` is there because `printf` doesn't write to the disk. It writes to a buffer, and the disk may be full when the buffer finally goes out. Without this check you'd get half a result and exit code 0:

```text
$ sparkscope info demo.pcap > /dev/full; echo $?
sparkscope: can't write the result: No space left on device
2
```

(`/dev/full` is a file on Linux that always answers "no space". It's there for exactly this test.)

## Step 7: tests

The whole framework is a header with three macros. This is the one you'll use most:

```c
#define CHECK_INT(actual, expected) do { \
        long long a_ = (long long)(actual), e_ = (long long)(expected); \
        check_count++; \
        if (a_ != e_) { \
            check_failures++; \
            printf("%s:%d: %s is %lld, expected %lld\n", __FILE__, __LINE__, #actual, a_, e_); \
        } \
    } while (0)
```

It shows **both values**. "They differ" is never enough to find a mistake. Since it's a macro, it also knows the line and the text of what you compared. The values are stored first, so that a function with a side effect runs only once.

```c
static void one_byte_too_far(void) {
    const uint8_t bytes[] = { 1, 2, 3 };
    struct view v = view_of(bytes, sizeof bytes);
    CHECK_INT(view_be32(&v), 0);
    CHECK(!v.ok);
}

static void a_failure_stays(void) {
    const uint8_t bytes[] = { 1, 2, 3 };
    struct view v = view_of(bytes, sizeof bytes);
    view_take(&v, 4);
    CHECK_INT(view_u8(&v), 0);                          /* there would be a byte, but we lost our place */
    CHECK(!v.ok);
}
```

Look at the first of these two. Three bytes, and a number of four is asked for. The first version of `view_be32` called `view_be16` twice, which is short and elegant. The test said:

```text
tests/test_view.c:19: view_be32(&v) is 16908288, expected 0
```

The first half worked and the second didn't, and the two together were a number that nobody ever sent. Now all four bytes are copied together or not at all. Test the case where it fails **in the middle**, not only the one where there's nothing.

```text
$ CC=clang cmake -S . -B build -DSANITIZE=ON && cmake --build build && ctest --test-dir build
    Start 1: view
1/2 Test #1: view .............................   Passed    0.00 sec
    Start 2: capture
2/2 Test #2: capture ..........................   Passed    0.00 sec

100% tests passed, 0 tests failed out of 2
```

Keep two folders: `build` for a normal build, and `build-san` with `-DSANITIZE=ON`. Run the tests in both, from the first day.

## Practice

**1.** When a read fails, `view_take` also sets `left` to 0. `ok` is already false, so why?

:::answer
Loops such as `while (v.left > 0)` have to end. In F1.4 there's one that takes a label apart like that. If `left` stayed as it was, the loop would never stop, because a failed view doesn't move forward any more.
:::

**2.** Let `info` also say how many packets are in the file only in part, because of the snapshot length.

:::solution
```c
// main.c, in the loop of info()
if (in.record.kept < in.record.length) shortened++;
```

```c
// main.c, after the first printf
if (shortened > 0) printf("%llu of them only in part\n", (unsigned long long)shortened);
```

Both numbers are already there, since `capture_record` keeps them apart. If it had only returned "the size", this question couldn't be answered any more.
:::

**3.** The time of a packet is an `int64_t` with nanoseconds since 1970. How long does that work? And how long does the file format work, which has 32 bits for the seconds?

:::answer
2^63 nanoseconds are about 292 years, so until 2262. The 32 bits in the file count up to 2106 if you read them as unsigned, which `u32` does. Read as a signed number, they'd end in January 2038.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.20)
project(sparkscope VERSION 1.0.0 LANGUAGES C)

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

# The core decides. It gets bytes and gives answers, and never touches a file, a clock or the screen.
add_library(core STATIC core/view.c core/capture.c)
target_include_directories(core PUBLIC core)

add_executable(sparkscope app/main.c app/input.c app/print.c)
target_link_libraries(sparkscope PRIVATE core)
install(TARGETS sparkscope)

# Tests and the example capture share the code that builds packets.
add_library(build STATIC tests/build.c)
target_include_directories(build PUBLIC tests)
add_executable(mkdemo tools/mkdemo.c)
target_link_libraries(mkdemo PRIVATE build)
add_custom_command(OUTPUT demo.pcap COMMAND mkdemo demo.pcap DEPENDS mkdemo)
add_custom_target(demo ALL DEPENDS demo.pcap)

enable_testing()
foreach(name view capture)
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE core build)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
```
:::

:::solution core/view.h
```c
// view.h - a window onto bytes that can't be read past its end
#ifndef VIEW_H
#define VIEW_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct view {
    const uint8_t *at;                  /* the next byte */
    size_t left;                        /* how many there are from here */
    bool ok;                            /* false as soon as one read went too far, and it stays false */
};

struct view view_of(const void *data, size_t size);

/* Each of these moves forward. Past the end they return 0 and set ok to false. */
uint8_t view_u8(struct view *v);
uint16_t view_be16(struct view *v);
uint32_t view_be32(struct view *v);
uint16_t view_le16(struct view *v);
uint32_t view_le32(struct view *v);
bool view_copy(struct view *v, void *out, size_t n);

/* The next n bytes as a view of their own. */
struct view view_take(struct view *v, size_t n);

#endif
```
:::

:::solution core/view.c
```c
// view.c - the only place in the program that reads bytes from a packet
#include "view.h"
#include <string.h>

struct view view_of(const void *data, size_t size) {
    return (struct view){ .at = data, .left = size, .ok = true };
}

struct view view_take(struct view *v, size_t n) {
    if (!v->ok || n > v->left) {
        *v = (struct view){ .at = v->at, .left = 0, .ok = false };
        return *v;
    }
    struct view part = { .at = v->at, .left = n, .ok = true };
    v->at += n;
    v->left -= n;
    return part;
}

bool view_copy(struct view *v, void *out, size_t n) {
    struct view part = view_take(v, n);
    if (part.ok) memcpy(out, part.at, n);
    else memset(out, 0, n);
    return part.ok;
}

uint8_t view_u8(struct view *v) {
    uint8_t b;
    view_copy(v, &b, 1);
    return b;
}

uint16_t view_be16(struct view *v) {
    uint8_t b[2];
    view_copy(v, b, sizeof b);
    return (uint16_t)(b[0] << 8 | b[1]);
}

uint32_t view_be32(struct view *v) {
    uint8_t b[4];
    view_copy(v, b, sizeof b);
    return (uint32_t)b[0] << 24 | (uint32_t)b[1] << 16 | (uint32_t)b[2] << 8 | b[3];
}

uint16_t view_le16(struct view *v) {
    uint8_t b[2];
    view_copy(v, b, sizeof b);
    return (uint16_t)(b[1] << 8 | b[0]);
}

uint32_t view_le32(struct view *v) {
    uint8_t b[4];
    view_copy(v, b, sizeof b);
    return (uint32_t)b[3] << 24 | (uint32_t)b[2] << 16 | (uint32_t)b[1] << 8 | b[0];
}
```
:::

:::solution core/capture.h
```c
// capture.h - the pcap file format: one header, then a small header before each packet
#ifndef CAPTURE_H
#define CAPTURE_H
#include "view.h"

enum {
    CAPTURE_HEADER = 24,
    RECORD_HEADER = 16,
    MAX_PACKET = 262144,                /* the most tcpdump ever keeps of one packet */
    LINK_ETHERNET = 1
};

struct capture {
    bool big_endian;                    /* the byte order of the computer that wrote it */
    bool nanoseconds;                   /* otherwise microseconds */
    uint32_t link;                      /* what kind of network it was */
};

struct record {
    int64_t time;                       /* nanoseconds since 1970 */
    uint32_t kept;                      /* bytes in the file */
    uint32_t length;                    /* bytes on the wire, which can be more */
};

enum capture_result {
    CAPTURE_OK,
    CAPTURE_SHORT,
    CAPTURE_NOT_PCAP,
    CAPTURE_PCAPNG,
    CAPTURE_VERSION,
    CAPTURE_LINK,
    CAPTURE_BAD_RECORD
};

enum capture_result capture_header(struct view v, struct capture *out);
enum capture_result capture_record(const struct capture *c, struct view v, struct record *out);
const char *capture_message(enum capture_result r);

#endif
```
:::

:::solution core/capture.c
```c
// capture.c - reads the headers of a pcap file from bytes that somebody else has fetched
#include "capture.h"

static uint16_t u16(const struct capture *c, struct view *v) {
    return c->big_endian ? view_be16(v) : view_le16(v);
}

static uint32_t u32(const struct capture *c, struct view *v) {
    return c->big_endian ? view_be32(v) : view_le32(v);
}

enum capture_result capture_header(struct view v, struct capture *out) {
    struct capture c = { 0 };
    uint32_t magic = view_be32(&v);
    if (!v.ok) return CAPTURE_SHORT;
    switch (magic) {
    case 0xa1b2c3d4: c.big_endian = true; break;
    case 0xa1b23c4d: c.big_endian = true; c.nanoseconds = true; break;
    case 0xd4c3b2a1: break;
    case 0x4d3cb2a1: c.nanoseconds = true; break;
    case 0x0a0d0d0a: return CAPTURE_PCAPNG;
    default: return CAPTURE_NOT_PCAP;
    }
    uint16_t major = u16(&c, &v);
    view_take(&v, 2 + 4 + 4 + 4);       /* minor version, two unused fields, the snapshot length */
    c.link = u32(&c, &v) & 0xffff;      /* the upper half holds flags */
    if (!v.ok) return CAPTURE_SHORT;
    if (major != 2) return CAPTURE_VERSION;
    if (c.link != LINK_ETHERNET) return CAPTURE_LINK;
    *out = c;
    return CAPTURE_OK;
}

enum capture_result capture_record(const struct capture *c, struct view v, struct record *out) {
    int64_t seconds = u32(c, &v);
    int64_t fraction = u32(c, &v);
    struct record r = { 0 };
    r.kept = u32(c, &v);
    r.length = u32(c, &v);
    if (!v.ok) return CAPTURE_SHORT;
    if (r.kept > MAX_PACKET || r.kept > r.length) return CAPTURE_BAD_RECORD;
    if (fraction >= (c->nanoseconds ? 1000000000 : 1000000)) return CAPTURE_BAD_RECORD;
    r.time = seconds * 1000000000 + fraction * (c->nanoseconds ? 1 : 1000);
    *out = r;
    return CAPTURE_OK;
}

const char *capture_message(enum capture_result r) {
    switch (r) {
    case CAPTURE_OK: return "fine";
    case CAPTURE_SHORT: return "the file ends too early";
    case CAPTURE_NOT_PCAP: return "this isn't a pcap file";
    case CAPTURE_PCAPNG: return "this is a pcapng file; convert it with: editcap -F pcap IN OUT";
    case CAPTURE_VERSION: return "this version of the pcap format isn't supported";
    case CAPTURE_LINK: return "this capture isn't from an Ethernet network; choose an interface with tcpdump -i";
    case CAPTURE_BAD_RECORD: return "the header of a packet makes no sense, so the file is damaged";
    }
    return "unknown problem";
}
```
:::

:::solution app/input.h
```c
// input.h - gets packets out of a file or a pipe
#ifndef INPUT_H
#define INPUT_H
#include "capture.h"
#include <stdio.h>

struct input {
    FILE *file;
    struct capture capture;
    struct record record;                   /* the header of the packet that was read last */
    uint8_t *bytes;                         /* and its content, until the next call */
    uint64_t packets;
    char error[160];                        /* why it stopped, or empty */
};

/* "-" is the standard input. false: see error. Call input_close in every case. */
bool input_open(struct input *in, const char *path);

/* false at the end, or when something is wrong: then error isn't empty. */
bool input_next(struct input *in);
void input_close(struct input *in);

#endif
```
:::

:::solution app/input.c
```c
// input.c - reads files. What the bytes mean is the business of capture.c.
#include "input.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>

bool input_open(struct input *in, const char *path) {
    *in = (struct input){ 0 };
    in->file = strcmp(path, "-") == 0 ? stdin : fopen(path, "rb");
    if (!in->file) {
        snprintf(in->error, sizeof in->error, "%s", strerror(errno));
        return false;
    }
    in->bytes = malloc(MAX_PACKET);
    if (!in->bytes) {
        snprintf(in->error, sizeof in->error, "no memory");
        return false;
    }
    uint8_t header[CAPTURE_HEADER];
    size_t n = fread(header, 1, sizeof header, in->file);
    enum capture_result r = capture_header(view_of(header, n), &in->capture);
    if (r != CAPTURE_OK) snprintf(in->error, sizeof in->error, "%s", capture_message(r));
    return r == CAPTURE_OK;
}

bool input_next(struct input *in) {
    uint8_t header[RECORD_HEADER];
    size_t n = fread(header, 1, sizeof header, in->file);
    if (n == 0 && feof(in->file)) return false;
    enum capture_result r = CAPTURE_SHORT;
    if (n == sizeof header) r = capture_record(&in->capture, view_of(header, n), &in->record);
    if (r == CAPTURE_OK && fread(in->bytes, 1, in->record.kept, in->file) == in->record.kept) {
        in->packets++;
        return true;
    }
    const char *why = ferror(in->file) ? strerror(errno)
                    : r == CAPTURE_BAD_RECORD ? capture_message(r) : "the file ends in the middle of it";
    snprintf(in->error, sizeof in->error, "packet %llu: %s", (unsigned long long)in->packets + 1, why);
    return false;
}

void input_close(struct input *in) {
    if (in->file && in->file != stdin) fclose(in->file);
    free(in->bytes);
    *in = (struct input){ 0 };
}
```
:::

:::solution app/print.h and app/print.c
```c
// print.h - times and sizes as text
#ifndef PRINT_H
#define PRINT_H
#include <stdint.h>

enum { TIME_TEXT = 32, SIZE_TEXT = 32 };

const char *time_text(int64_t time, const char *format, char out[TIME_TEXT]);
const char *size_text(uint64_t bytes, char out[SIZE_TEXT]);

#endif
```

```c
// print.c - times and sizes as text
#define _POSIX_C_SOURCE 200809L
#include "print.h"
#include <stdio.h>
#include <time.h>

const char *time_text(int64_t time, const char *format, char out[TIME_TEXT]) {
    time_t seconds = (time_t)(time / 1000000000);
    struct tm tm;
    if (!gmtime_r(&seconds, &tm) || strftime(out, TIME_TEXT, format, &tm) == 0) snprintf(out, TIME_TEXT, "-");
    return out;
}

const char *size_text(uint64_t bytes, char out[SIZE_TEXT]) {
    const char *units[] = { "B", "kB", "MB", "GB", "TB" };
    double n = (double)bytes;
    int u = 0;
    while (n >= 1000 && u < 4) {
        n /= 1000;
        u++;
    }
    snprintf(out, SIZE_TEXT, u == 0 ? "%.0f %s" : "%.1f %s", n, units[u]);
    return out;
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of sparkscope
#define _POSIX_C_SOURCE 200809L
#include "input.h"
#include "print.h"
#include <string.h>

enum { EXIT_CLEAN = 0, EXIT_PROBLEM = 2 };

/* Says why the reading stopped. "Nothing found" and "couldn't read it" must never look the same. */
static int finish(struct input *in, const char *path, int code) {
    if (fflush(stdout) != 0) {
        perror("sparkscope: can't write the result");
        code = EXIT_PROBLEM;
    }
    if (in->error[0]) {
        fprintf(stderr, "sparkscope: %s: %s\n", path, in->error);
        code = EXIT_PROBLEM;
    }
    input_close(in);
    return code;
}

static int info(const char *path) {
    struct input in;
    uint64_t bytes = 0;
    int64_t first = 0, last = 0;
    if (input_open(&in, path)) {
        while (input_next(&in)) {
            if (in.packets == 1) first = in.record.time;
            last = in.record.time;
            bytes += in.record.length;
        }
        char start[TIME_TEXT], size[SIZE_TEXT];
        printf("%llu packets, %s, %.1f s from %s UTC\n", (unsigned long long)in.packets, size_text(bytes, size),
               (double)(last - first) / 1e9, time_text(first, "%Y-%m-%d %H:%M:%S", start));
    }
    return finish(&in, path, EXIT_CLEAN);
}

static int usage(void) {
    fprintf(stderr, "usage: sparkscope info FILE          what's in a capture\n");
    return EXIT_PROBLEM;
}

int main(int argc, char **argv) {
    const char *command = argc > 1 ? argv[1] : "";
    if (argc != 3) return usage();
    if (strcmp(command, "info") == 0) return info(argv[2]);
    return usage();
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

:::solution tests/test_view.c
```c
#include "check.h"
#include "view.h"

static void numbers_in_both_orders(void) {
    const uint8_t bytes[] = { 1, 2, 3, 4, 5, 6, 0xfe };
    struct view v = view_of(bytes, sizeof bytes);
    CHECK_INT(view_be16(&v), 0x0102);
    CHECK_INT(view_be32(&v), 0x03040506);
    CHECK_INT(view_u8(&v), 0xfe);
    CHECK(v.ok && v.left == 0);
    v = view_of(bytes, sizeof bytes);
    CHECK_INT(view_le16(&v), 0x0201);
    CHECK_INT(view_le32(&v), 0x06050403);
}

static void one_byte_too_far(void) {
    const uint8_t bytes[] = { 1, 2, 3 };
    struct view v = view_of(bytes, sizeof bytes);
    CHECK_INT(view_be32(&v), 0);
    CHECK(!v.ok);
}

static void a_failure_stays(void) {
    const uint8_t bytes[] = { 1, 2, 3 };
    struct view v = view_of(bytes, sizeof bytes);
    view_take(&v, 4);
    CHECK_INT(view_u8(&v), 0);                          /* there would be a byte, but we lost our place */
    CHECK(!v.ok);
}

static void a_part_ends_where_it_should(void) {
    const uint8_t bytes[] = { 1, 2, 3, 4 };
    struct view v = view_of(bytes, sizeof bytes);
    struct view part = view_take(&v, 2);
    CHECK_INT(view_be16(&part), 0x0102);
    CHECK_INT(view_u8(&part), 0);
    CHECK(!part.ok && v.ok);
    CHECK_INT(view_u8(&v), 3);
}

int main(void) {
    numbers_in_both_orders();
    one_byte_too_far();
    a_failure_stays();
    a_part_ends_where_it_should();
    return check_result();
}
```
:::

:::solution tests/test_capture.c
```c
#include "capture.h"
#include "check.h"

static const uint8_t little[] = { 0xd4, 0xc3, 0xb2, 0xa1, 2, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 0, 1, 0, 0, 0 };
static const uint8_t big[] = { 0xa1, 0xb2, 0x3c, 0x4d, 0, 2, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 0, 0, 0, 0, 0, 1 };

static void both_byte_orders(void) {
    struct capture c;
    struct record r;
    CHECK_INT(capture_header(view_of(little, sizeof little), &c), CAPTURE_OK);
    CHECK(!c.big_endian && !c.nanoseconds);
    const uint8_t one[] = { 10, 0, 0, 0, 5, 0, 0, 0, 60, 0, 0, 0, 0xdc, 5, 0, 0 };
    CHECK_INT(capture_record(&c, view_of(one, sizeof one), &r), CAPTURE_OK);
    CHECK_INT(r.time, 10000005000);
    CHECK(r.kept == 60 && r.length == 1500);

    CHECK_INT(capture_header(view_of(big, sizeof big), &c), CAPTURE_OK);
    CHECK(c.big_endian && c.nanoseconds);
    const uint8_t two[] = { 0, 0, 0, 10, 0, 0, 0, 5, 0, 0, 0, 60, 0, 0, 5, 0xdc };
    CHECK_INT(capture_record(&c, view_of(two, sizeof two), &r), CAPTURE_OK);
    CHECK_INT(r.time, 10000000005);
    CHECK(r.kept == 60 && r.length == 1500);
}

static enum capture_result header_with(size_t at, uint8_t value) {
    uint8_t bytes[sizeof little];
    struct capture c;
    memcpy(bytes, little, sizeof bytes);
    bytes[at] = value;
    return capture_header(view_of(bytes, sizeof bytes), &c);
}

static void other_files_are_refused(void) {
    struct capture c;
    CHECK_INT(capture_header(view_of("\x0a\x0d\x0d\x0a....", 8), &c), CAPTURE_PCAPNG);
    CHECK_INT(capture_header(view_of("GIF89a", 6), &c), CAPTURE_NOT_PCAP);
    CHECK_INT(capture_header(view_of("", 0), &c), CAPTURE_SHORT);
    CHECK_INT(capture_header(view_of(little, sizeof little - 1), &c), CAPTURE_SHORT);
    CHECK_INT(header_with(4, 3), CAPTURE_VERSION);
    CHECK_INT(header_with(20, 113), CAPTURE_LINK);
    CHECK_INT(header_with(23, 0x10), CAPTURE_OK);       /* only a flag */
}

static void a_size_is_a_claim(void) {
    struct capture c = { 0 };
    struct record r;
    const uint8_t huge[] = { 0, 0, 0, 0, 0, 0, 0, 0, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff };
    CHECK_INT(capture_record(&c, view_of(huge, 16), &r), CAPTURE_BAD_RECORD);
    const uint8_t more_than_there_was[] = { 0, 0, 0, 0, 0, 0, 0, 0, 61, 0, 0, 0, 60, 0, 0, 0 };
    CHECK_INT(capture_record(&c, view_of(more_than_there_was, 16), &r), CAPTURE_BAD_RECORD);
    const uint8_t a_million_microseconds[] = { 0, 0, 0, 0, 0x40, 0x42, 0x0f, 0, 60, 0, 0, 0, 60, 0, 0, 0 };
    CHECK_INT(capture_record(&c, view_of(a_million_microseconds, 16), &r), CAPTURE_BAD_RECORD);
}

int main(void) {
    both_byte_orders();
    other_files_are_refused();
    a_size_is_a_claim();
    return check_result();
}
```
:::

The next three make packets. All addresses are from ranges that are reserved for documentation or for private networks. Put `build*/` and `*.pcap` into `.gitignore`: the capture is made new with every build.

:::solution tests/build.h
```c
// build.h - makes packets and capture files, so that a test can say exactly what it wants
#ifndef BUILD_H
#define BUILD_H
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

struct frame {
    uint8_t bytes[2048];
    size_t size;
};

struct tcp {
    const char *flags;                  /* as in "S", "SA", "FA" */
    uint32_t seq, ack;
    const void *data;
    size_t size;
};

/* Addresses are written as text. An IPv6 address makes an IPv6 packet. */
struct frame build_tcp(const char *from, int from_port, const char *to, int to_port, struct tcp t);
struct frame build_udp(const char *from, int from_port, const char *to, int to_port, const void *data, size_t size);
struct frame build_arp(void);

/* A DNS message. address may be NULL for a question. Returns its size. */
size_t build_dns(uint8_t out[512], const char *name, const char *address);

void write_capture_header(FILE *f);
void write_frame(FILE *f, int64_t time, const struct frame *frame);

#endif
```
:::

:::solution tests/build.c
```c
// build.c - makes packets and capture files
#define _POSIX_C_SOURCE 200809L
#include "build.h"
#include <arpa/inet.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

/* Unlike assert, this is still there in a release build. */
static void must(bool condition) {
    if (!condition) abort();
}

static void put8(struct frame *f, int value) {
    must(f->size < sizeof f->bytes);
    f->bytes[f->size++] = (uint8_t)value;
}

static void put16(struct frame *f, size_t value) {
    put8(f, (int)(value >> 8 & 0xff));
    put8(f, (int)(value & 0xff));
}

static void put32(struct frame *f, uint32_t value) {
    put16(f, value >> 16);
    put16(f, value & 0xffff);
}

static void put_bytes(struct frame *f, const void *data, size_t size) {
    must(size <= sizeof f->bytes - f->size);
    if (size > 0) memcpy(f->bytes + f->size, data, size);
    f->size += size;
}

/* The internet checksum: add up 16-bit numbers, carry over what doesn't fit, turn all bits around. */
static uint32_t add_up(uint32_t sum, const uint8_t *b, size_t n) {
    for (size_t i = 0; i < n; i++) sum += i % 2 ? b[i] : (uint32_t)b[i] << 8;
    return sum;
}

static void set_checksum(uint8_t *at, uint32_t sum) {
    while (sum >> 16) sum = (sum & 0xffff) + (sum >> 16);
    at[0] = (uint8_t)(~sum >> 8);
    at[1] = (uint8_t)~sum;
}

static struct frame build_ip(const char *from, const char *to, int protocol, const struct frame *inner) {
    struct frame f = { .size = 0 };
    uint8_t a[16], b[16];
    bool v6 = strchr(from, ':') != NULL;
    size_t length = v6 ? 16 : 4;
    int good = inet_pton(v6 ? AF_INET6 : AF_INET, from, a) + inet_pton(v6 ? AF_INET6 : AF_INET, to, b);
    must(good == 2);
    put_bytes(&f, "\x02\0\0\0\0\x01\x02\0\0\0\0\x02", 12);
    put16(&f, v6 ? 0x86dd : 0x0800);
    if (v6) {
        put_bytes(&f, "\x60\0\0", 4);
        put16(&f, inner->size);
        put8(&f, protocol);
        put8(&f, 64);
    } else {
        put_bytes(&f, "\x45\0", 2);
        put16(&f, 20 + inner->size);
        put_bytes(&f, "\0\0\x40\0\x40", 5);
        put8(&f, protocol);
        put16(&f, 0);
    }
    put_bytes(&f, a, length);
    put_bytes(&f, b, length);
    if (!v6) set_checksum(f.bytes + 24, add_up(0, f.bytes + 14, 20));
    size_t start = f.size;
    put_bytes(&f, inner->bytes, inner->size);
    uint32_t sum = add_up(add_up((uint32_t)protocol + (uint32_t)inner->size, a, length), b, length);
    set_checksum(f.bytes + start + (protocol == 6 ? 16 : 6), add_up(sum, f.bytes + start, inner->size));
    while (f.size < 60) put8(&f, 0);                    /* Ethernet frames have a smallest size */
    return f;
}

struct frame build_tcp(const char *from, int from_port, const char *to, int to_port, struct tcp t) {
    struct frame f = { .size = 0 };
    int bits = 0;
    for (const char *c = t.flags; *c; c++) bits |= *c == 'F' ? 1 : *c == 'S' ? 2 : *c == 'R' ? 4 : 16;
    put16(&f, (size_t)from_port);
    put16(&f, (size_t)to_port);
    put32(&f, t.seq);
    put32(&f, t.ack);
    put8(&f, 0x50);
    put8(&f, bits);
    put16(&f, 64240);
    put16(&f, 0);
    put16(&f, 0);
    put_bytes(&f, t.data, t.size);
    return build_ip(from, to, 6, &f);
}

struct frame build_udp(const char *from, int from_port, const char *to, int to_port, const void *data, size_t size) {
    struct frame u = { .size = 0 };
    put16(&u, (size_t)from_port);
    put16(&u, (size_t)to_port);
    put16(&u, 8 + size);
    put16(&u, 0);
    put_bytes(&u, data, size);
    return build_ip(from, to, 17, &u);
}

struct frame build_arp(void) {
    struct frame f = { .size = 0 };
    put_bytes(&f, "\xff\xff\xff\xff\xff\xff\x02\0\0\0\0\x01\x08\x06\0\x01\x08\0\x06\x04\0\x01", 22);
    while (f.size < 60) put8(&f, 0);
    return f;
}

size_t build_dns(uint8_t out[512], const char *name, const char *address) {
    struct frame m = { .size = 0 };
    put16(&m, 7);
    put16(&m, address ? 0x8180 : 0x0100);
    put16(&m, 1);
    put16(&m, address ? 1 : 0);
    put_bytes(&m, "\0\0\0", 4);
    while (*name) {
        size_t n = strcspn(name, ".");
        put8(&m, (int)n);
        put_bytes(&m, name, n);
        name += n + (name[n] == '.');
    }
    put8(&m, 0);
    put_bytes(&m, "\0\x01\0\x01", 4);
    if (address) {
        uint8_t a[4];
        inet_pton(AF_INET, address, a);
        put_bytes(&m, "\xc0\x0c\0\x01\0\x01\0\0\0\x3c\0\x04", 12);
        put_bytes(&m, a, 4);
    }
    must(m.size <= 512);
    memcpy(out, m.bytes, m.size);
    return m.size;
}

static void write32(FILE *f, uint32_t n) {
    uint8_t b[4] = { (uint8_t)n, (uint8_t)(n >> 8), (uint8_t)(n >> 16), (uint8_t)(n >> 24) };
    fwrite(b, 1, sizeof b, f);
}

void write_capture_header(FILE *f) {
    write32(f, 0xa1b2c3d4);
    fwrite("\x02\0\x04", 1, 4, f);
    write32(f, 0);
    write32(f, 0);
    write32(f, 262144);
    write32(f, 1);
}

void write_frame(FILE *f, int64_t time, const struct frame *frame) {
    write32(f, (uint32_t)(time / 1000000000));
    write32(f, (uint32_t)(time % 1000000000 / 1000));
    write32(f, (uint32_t)frame->size);
    write32(f, (uint32_t)frame->size);
    fwrite(frame->bytes, 1, frame->size, f);
}
```
:::

:::solution tools/mkdemo.c
```c
// mkdemo.c - writes demo.pcap: ten minutes in a small office, with three things that shouldn't be there
#include "build.h"
#include <stdlib.h>

#define SECOND ((int64_t)1000000000)
#define START (1797840000 * SECOND)                     /* 2026-12-21 08:00:00 UTC */

enum { MAX_EVENTS = 20000 };

struct event {
    int64_t time;
    size_t number;
    struct frame frame;
};

static struct event *events;
static size_t nevents;
static uint32_t state = 2026;

/* Our own random numbers, so that everybody gets exactly the same file. */
static int between(int low, int high) {
    state = state * 1664525 + 1013904223;
    return low + (int)((state >> 16) % (uint32_t)(high - low + 1));
}

static void at(int64_t time, struct frame frame) {
    if (nevents == MAX_EVENTS) abort();
    events[nevents] = (struct event){ .time = time, .number = nevents, .frame = frame };
    nevents++;
}

static int64_t ms(int n) { return n * (SECOND / 1000); }

static void lookup(int64_t t, const char *client, const char *name, const char *address) {
    uint8_t message[512];
    int port = between(40000, 60000);
    size_t n = build_dns(message, name, NULL);
    at(t, build_udp(client, port, "10.20.0.2", 53, message, n));
    n = build_dns(message, name, address);
    at(t + ms(between(4, 30)), build_udp("10.20.0.2", 53, client, port, message, n));
}

/* A connection that asks for something and gets an answer of `kilobytes`. */
static void visit(int64_t t, const char *client, const char *server, size_t question, int kilobytes) {
    static const uint8_t data[1400];
    int port = between(40000, 60000);
    uint32_t c = 1, s = 1;                              /* the next sequence number of each side */
    at(t, build_tcp(client, port, server, 443, (struct tcp){ .flags = "S" }));
    at(t + ms(18), build_tcp(server, 443, client, port, (struct tcp){ .flags = "SA", .ack = c }));
    at(t + ms(19), build_tcp(client, port, server, 443, (struct tcp){ .flags = "A", .seq = c, .ack = s }));
    at(t + ms(20), build_tcp(client, port, server, 443,
                             (struct tcp){ .flags = "A", .seq = c, .ack = s, .data = data, .size = question }));
    c += (uint32_t)question;
    t += ms(60);
    for (int i = 0; i < kilobytes; i++, t += ms(2), s += 1000)
        at(t, build_tcp(server, 443, client, port,
                        (struct tcp){ .flags = "A", .seq = s, .ack = c, .data = data, .size = 1000 }));
    at(t, build_tcp(client, port, server, 443, (struct tcp){ .flags = "FA", .seq = c, .ack = s }));
    at(t + ms(18), build_tcp(server, 443, client, port, (struct tcp){ .flags = "FA", .seq = s, .ack = c + 1 }));
    at(t + ms(19), build_tcp(client, port, server, 443, (struct tcp){ .flags = "A", .seq = c + 1, .ack = s + 1 }));
}

static void office(void) {
    const char *names[] = { "www.example.com", "mail.example.org", "docs.example.com" };
    const char *servers[] = { "203.0.113.10", "203.0.113.25", "203.0.113.40" };
    for (int pc = 21; pc <= 24; pc++) {
        char client[16];
        snprintf(client, sizeof client, "10.20.0.%d", pc);
        for (int64_t t = ms(between(0, 20000)); t < 590 * SECOND; t += ms(between(4000, 45000))) {
            int i = between(0, 2);
            lookup(START + t, client, names[i], servers[i]);
            size_t question = (size_t)between(200, 900);
            int kilobytes = between(2, 60);
            visit(START + t + ms(40), client, servers[i], question, kilobytes);
        }
    }
    for (int i = 0; i < 10; i++) at(START + (30 + 60 * i) * SECOND, build_arp());
}

static void scan(void) {
    for (int i = 0; i < 200; i++) {
        int port = i + 1;
        int64_t t = START + 190 * SECOND + ms(50 * i);
        at(t, build_tcp("10.20.0.99", 51000, "10.20.0.5", port, (struct tcp){ .flags = "S" }));
        const char *answer = port == 22 || port == 80 ? "SA" : "RA";
        at(t + ms(1), build_tcp("10.20.0.5", port, "10.20.0.99", 51000, (struct tcp){ .flags = answer, .ack = 1 }));
    }
}

static void beacon(void) {
    lookup(START + 11 * SECOND, "10.20.0.23", "cdn-sync.example", "198.51.100.66");
    for (int i = 0; i < 19; i++)
        visit(START + (12 + 30 * i) * SECOND + ms(between(0, 1500)), "10.20.0.23", "198.51.100.66", 180, 1);
}

static void tunnel(void) {
    for (int i = 0; i < 60; i++) {
        char name[64];
        int n = 0;
        while (n < 36) name[n++] = "abcdefghijklmnopqrstuvwxyz234567"[between(0, 31)];
        snprintf(name + n, sizeof name - (size_t)n, ".t.example.net");
        lookup(START + 400 * SECOND + ms(1500 * i), "10.20.0.22", name, "192.0.2.1");
    }
}

static int by_time(const void *x, const void *y) {
    const struct event *a = x, *b = y;
    if (a->time != b->time) return a->time < b->time ? -1 : 1;
    return a->number < b->number ? -1 : 1;
}

int main(int argc, char **argv) {
    FILE *f = argc == 2 ? fopen(argv[1], "wb") : NULL;
    events = malloc(MAX_EVENTS * sizeof *events);
    if (!f || !events) {
        fprintf(stderr, "usage: mkdemo FILE\n");
        return 2;
    }
    office();
    scan();
    beacon();
    tunnel();
    qsort(events, nevents, sizeof *events, by_time);
    write_capture_header(f);
    for (size_t i = 0; i < nevents; i++) write_frame(f, events[i].time, &events[i].frame);
    free(events);
    return fclose(f) == 0 ? 0 : 2;
}
```
:::

## Self-check

> [!CHECK]
> - What may a file in `core/` not do, and what do you gain by it?
> - Why does the error in a `view` stick?
> - How does the program notice that a capture was cut off, and why does it matter?
> - What can go wrong in `f(next(&v), next(&v))`?

## Checkpoint

You have a safe way to read bytes, a program in two halves, and tests that run with sanitizers. Next: [F1.2: Layers inside layers](/tracks/c-full-scale/f1-2-layers) opens the packets themselves.
