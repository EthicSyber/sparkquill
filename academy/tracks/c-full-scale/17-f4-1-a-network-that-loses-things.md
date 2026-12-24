---
title: "F4.1: A network that loses things"
group: "Level 4: Expert (pyrewire)"
summary: Write TCP packets byte by byte, compare numbers that go around in a circle, and build a network that loses, doubles and damages packets the same way each time.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, testing]
---
## What you'll build

Every download, every login and every web page relies on a promise: what's sent arrives completely, once, and in the right order. The network doesn't promise that. It loses packets, doubles them, and lets them overtake each other. **TCP** makes up for it, and normally it's hidden in the operating system.

In this level you write it yourself. By the end, `curl` and the TCP of Linux talk to your program and don't notice any difference. The specification is [RFC 9293](https://www.rfc-editor.org/rfc/rfc9293).

Today there are only packets, and a network that you wouldn't wish on anybody:

```text
$ pyrewire
   1.0000  a > b  ACK      seq 4294967200 ack 0            25 bytes  room 65535
   1.0100  a > b  ACK      seq 4294967225 ack 0            25 bytes  room 65535  (doubled, one damaged)
   1.0200  a > b  ACK      seq 4294967250 ack 0            25 bytes  room 65535
   1.0300  a > b  ACK      seq 4294967275 ack 0            25 bytes  room 65535
   1.0400  a > b  ACK      seq 4          ack 0            25 bytes  room 65535  (doubled)
   1.0500  a > b  ACK      seq 29         ack 0            25 bytes  room 65535
   1.0600  a > b  ACK      seq 54         ack 0            25 bytes  room 65535
   1.0700  a > b  ACK      seq 79         ack 0            25 bytes  room 65535  (doubled)
   1.0800  a > b  ACK      seq 104        ack 0            25 bytes  room 65535
   1.0900  a > b  ACK      seq 129        ack 0            25 bytes  room 65535

What arrives:
   1.0302  seq 4294967200  this is message number 01
   1.0405  damaged, thrown away
   1.0480  seq 4294967225  this is message number 02
   1.0508  seq 4294967250  this is message number 03
   1.0596  seq 4294967275  this is message number 04
   1.0714  seq 4           this is message number 05
   1.0777  seq 29          this is message number 06
   1.0789  seq 4           this is message number 05  <- an old one
   1.0872  seq 54          this is message number 07
   1.1001  seq 79          this is message number 08
   1.1061  seq 104         this is message number 09
   1.1076  seq 79          this is message number 08  <- an old one
   1.1126  seq 129         this is message number 10
```

Messages 5 and 8 come twice, and one copy of message 2 is damaged. In the next lessons, this chaos has to become a clean stream of bytes.

## What you'll learn

- How a TCP packet is built
- Numbers that go around like a clock
- **Simulation from a seed**: a bad network that you can repeat exactly
- Checking your packets with somebody else's tools

## Step 1: a packet

A TCP packet has three parts. The IP header says from which computer to which computer. The TCP header says from which program to which program, and more. Then comes the data.

```text
IP    who, to whom, how long
TCP   from port, to port
      seq     number of the first byte
      ack     "I have everything
               before this number"
      flags   SYN, ACK, FIN, RST ...
      window  "I have room for so much"
data
```

TCP counts **bytes**, and not packets. If a segment begins at `seq` 1000 and has 500 bytes, the next one begins at 1500. `wire.c` turns bytes into a `struct segment` and back:

```c
struct segment {
    uint32_t from, to;                  /* IP addresses: 10.0.0.1 is 0x0a000001 */
    uint16_t from_port, to_port;
    uint32_t seq, ack;
    unsigned flags;
    uint16_t window;
    uint16_t mss;                       /* 0: not mentioned */
    const uint8_t *data;
    size_t size;
};
```

When you read, everything is a claim, as in [level 1](/tracks/c-full-scale/f1-2-layers). Four lengths have to fit together, and two checksums have to be right:

```c
bool wire_read(const uint8_t *p, size_t size, struct segment *s) {
    if (size < 20 || p[0] >> 4 != 4) return false;
    size_t head = (size_t)(p[0] & 15) * 4, total = get16(p + 2);
    if (head < 20 || total < head + 20 || total > size) return false;
    if (p[9] != 6 || (get16(p + 6) & 0x3fff) != 0) return false;        /* not TCP, or only a part of a packet */
    if (fold(add(0, p, head)) != 0xffff) return false;

    const uint8_t *t = p + head;
    size_t length = total - head, tcp_head = (size_t)(t[12] >> 4) * 4;
    if (tcp_head < 20 || tcp_head > length) return false;
    if (tcp_sum(p, t, length) != 0xffff) return false;
    *s = (struct segment){
        .from = get32(p + 12), .to = get32(p + 16), .from_port = (uint16_t)get16(t), .to_port = (uint16_t)get16(t + 2),
        .seq = get32(t + 4), .ack = get32(t + 8), .flags = t[13] & 31u, .window = (uint16_t)get16(t + 14),
        .data = t + tcp_head, .size = length - tcp_head,
    };
    return read_options(t + 20, tcp_head - 20, s);
}
```

## Step 2: numbers in a circle

`seq` has 32 bits. After 4,294,967,295 comes 0. On a fast line, that happens every few seconds. And a connection doesn't begin at 0, but at a number that nobody can guess. So even a short one can go over the edge.

## Break it: which one is older?

```c
// naive.c - is this segment new, or have we had it already?
#include <stdint.h>
#include <stdio.h>

int main(void) {
    static const uint32_t arrives[] = { 4294966000, 4294967000, 704, 4294967000, 704 };
    uint32_t want = 4294966000;                 /* what the receiver is waiting for */
    for (int i = 0; i < 5; i++) {
        uint32_t seq = arrives[i];
        printf("segment %-10u  %s\n", seq, seq < want ? "old, thrown away" : "new");
        if (seq >= want) want = seq + 1000;
    }
}
```

```text
$ ./naive
segment 4294966000  new
segment 4294967000  new
segment 704         new
segment 4294967000  new
segment 704         new
```

The last two are copies of old segments, and the program takes them for new ones. The same 2,000 bytes end up in the file twice. With small numbers, everything works. That's a bug that waits until a customer transfers more than 4 GB.

What's 11 o'clock, seen from 1 o'clock? Two hours ago, or ten hours from now? We take the shorter way:

```c
/* Is a before b? The way from a to b is shorter than half of the clock. */
static inline bool seq_before(uint32_t a, uint32_t b) { return a != b && b - a < 0x80000000u; }
```

`b - a` is the way forward from `a` to `b`, and `uint32_t` goes around by itself. If this way is shorter than half of the circle, then `a` comes first. This works as long as never more than 2 GB are on the way. TCP makes sure of that.

From now on, there's never a `<` between two sequence numbers in this program. That's why the functions have names.

## Step 3: the checksum

```c
/* Adds up numbers of 16 bits. What doesn't fit is added again at the lower end. */
static uint32_t add(uint32_t sum, const uint8_t *d, size_t size) {
    for (; size >= 2; d += 2, size -= 2) sum += get16(d);
    if (size == 1) sum += (uint32_t)d[0] << 8;
    return sum;
}

static unsigned fold(uint32_t sum) {
    while (sum > 0xffff) sum = (sum & 0xffff) + (sum >> 16);
    return sum;
}
```

Add up all numbers of 16 bits, and add what overflows at the lower end. The sender writes the opposite into the packet, and then the sum on the other side is always `ffff`. It's from the seventies, and was quick to compute on any machine.

It's weak, much weaker than the CRC from level 3. But it also covers the two addresses. So a packet that was delivered to the wrong computer is thrown away as well.

## Step 4: a network from a seed

How do you test a program against bad luck? With a real network, you'd wait for days, and when it fails at last, you can't repeat it. So we build a network in which **nothing** happens by chance:

```c
void net_send(struct net *n, int to, const uint8_t *packet, size_t size, uint64_t now) {
    const struct road *r = &n->road;
    uint64_t *busy = &n->busy[to], at = now;
    n->sent++;
    n->bytes += size;
    if (n->capture) capture(n->capture, packet, size, now);
    if (r->rate > 0) {                                  /* wait until the ones before are through */
        uint64_t waits = *busy > now ? *busy - now : 0;
        if (waits * r->rate / 1000000 + size > r->queue) {
            n->crowded++;
            if (n->trace) trace(n->trace, to, packet, size, now, "  (no room in the queue)");
            return;
        }
        *busy = now + waits + size * 1000000 / r->rate;
        at = *busy;
    }
    bool lost = happens(n, r->lose), twice = happens(n, r->twice), damaged = happens(n, r->damage);
    uint64_t late = r->jitter > 0 ? net_random(&n->random) % r->jitter : 0;
    if (n->trace) trace(n->trace, to, packet, size, now, lost ? "  (lost)" : damaged && twice ? "  (doubled, one damaged)" : damaged ? "  (damaged)" : twice ? "  (doubled)" : "");
    n->lost += lost, n->doubled += twice, n->damaged += damaged;
    if (lost) return;
    at += r->delay + late;
    if (at <= now) at = now + 1;
    fly(n, to, packet, size, at, damaged ? (int)(net_random(&n->random) % (size * 8)) : -1);
    if (twice) fly(n, to, packet, size, at + r->jitter / 2 + 1, -1);
}
```

A random generator decides which packet gets lost. It begins with a **seed**, a number that you choose. The same seed always gives the same accidents, on every computer. "It fails with seed 148" is worth more than any description of a bug.

Time isn't real either. `now` is just a number that somebody passes in. A connection of an hour runs in a few milliseconds.

`rate` and `queue` are for later. They stand for a narrow part of the way, with a line of waiting packets in front of it. In F4.4, that becomes the main thing.

## Step 5: ask somebody else

With `-w`, the program writes a file with all packets. You know the format from [F1.1](/tracks/c-full-scale/f1-1-bytes-you-cant-trust). Open it with Wireshark, or with your own sparkscope. We asked `tshark`, the Wireshark for the terminal, to check every checksum. It found no wrong one.

`test_wire.c` has the other direction. The bytes at the top are the first packet of a real download with `curl`, just as Linux sent it. Every single one of its 480 bits gets turned around once, and each time the packet has to be refused.

```text
$ ctest --test-dir build
1/1 Test #1: wire .............................   Passed
100% tests passed, 0 tests failed out of 1
```

## Practice

**1.** The checksum doesn't see it when two pieces of 16 bits trade places. Show it with a payment.

:::hint
Write a packet with the text `pay 10 to 20`. Then change the two numbers in the finished packet. Both begin at an even place.
:::

:::solution
```c
static void test_blind_spot(void) {
    uint8_t packet[PACKET];
    struct segment got, s = { .flags = ACK, .data = (const uint8_t *)"pay 10 to 20", .size = 12 };
    size_t size = wire_write(&s, packet);
    uint8_t *text = packet + HEADERS;
    memcpy(text + 4, "20", 2);
    memcpy(text + 10, "10", 2);
    CHECK(wire_read(packet, size, &got) && memcmp(got.data, "pay 20 to 10", 12) == 0);
}
```

An addition doesn't care about the order. That's one reason why important data has a better checksum of its own, for example in TLS.
:::

**2.** What does `seq_before(0, 0x80000000)` say, and `seq_before(0x80000000, 0)`? Is that a problem?

:::answer
Both are false. The two numbers are exactly opposite each other, and no way is shorter. In a connection it can't happen, because at most 64 KB are on the way. If an attacker sends such a number, it's treated as "doesn't fit".
:::

**3.** Why does `net_send` ask the random generator about loss, doubling, damage and delay every time, even if a packet is lost anyway?

:::answer
So that each packet uses the same amount of random numbers. If you then change one setting, the fate of the other packets stays as it was. That makes two runs easier to compare.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.20)
project(pyrewire LANGUAGES C)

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

# TCP itself. It doesn't know what time it is, and it can't send anything: it only says what should be sent.
add_library(core STATIC core/wire.c)
target_include_directories(core PUBLIC core)

# A world for it, in which nothing happens by chance.
add_library(sim STATIC sim/net.c)
target_include_directories(sim PUBLIC sim)
target_link_libraries(sim PUBLIC core)

add_executable(pyrewire app/main.c)
target_link_libraries(pyrewire PRIVATE sim)

enable_testing()
set(TESTS wire)
foreach(name ${TESTS})
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE sim)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
```
:::

:::solution .gitignore
```text
build*/
corpus*/
*.pcap
crash-*
```
:::

:::solution core/seq.h
```c
// seq.h - sequence numbers: 32 bits that go around like a clock. After 4294967295 comes 0.
#ifndef SEQ_H
#define SEQ_H
#include <stdbool.h>
#include <stdint.h>

/* Is a before b? The way from a to b is shorter than half of the clock. */
static inline bool seq_before(uint32_t a, uint32_t b) { return a != b && b - a < 0x80000000u; }
static inline bool seq_upto(uint32_t a, uint32_t b) { return !seq_before(b, a); }
static inline uint32_t seq_later(uint32_t a, uint32_t b) { return seq_before(a, b) ? b : a; }

#endif
```
:::

:::solution core/wire.h and core/wire.c
```c
// wire.h - what's on the wire: an IPv4 header, a TCP header, and the data
#ifndef WIRE_H
#define WIRE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { FIN = 1, SYN = 2, RST = 4, PSH = 8, ACK = 16 };
enum { HEADERS = 40, MOST_MSS = 1460, PACKET = 1500 };

/* One TCP packet, taken apart. The standard calls it a segment. */
struct segment {
    uint32_t from, to;                  /* IP addresses: 10.0.0.1 is 0x0a000001 */
    uint16_t from_port, to_port;
    uint32_t seq, ack;
    unsigned flags;
    uint16_t window;
    uint16_t mss;                       /* 0: not mentioned */
    const uint8_t *data;
    size_t size;
};

/* How much room it takes in the sequence numbers. SYN and FIN count as one byte each. */
static inline uint32_t segment_length(const struct segment *s) {
    return (uint32_t)s->size + ((s->flags & SYN) != 0) + ((s->flags & FIN) != 0);
}

/* false if it isn't a whole and undamaged TCP packet. s->data points into the packet. */
bool wire_read(const uint8_t *packet, size_t size, struct segment *s);

/* Writes at most PACKET bytes and returns how many. */
size_t wire_write(const struct segment *s, uint8_t *packet);

#endif
```

```c
// wire.c - reads and writes packets
#include "wire.h"
#include <string.h>

static unsigned get16(const uint8_t *p) { return (unsigned)p[0] << 8 | p[1]; }
static uint32_t get32(const uint8_t *p) { return (uint32_t)get16(p) << 16 | get16(p + 2); }

static void put16(uint8_t *p, unsigned v) {
    p[0] = (uint8_t)(v >> 8);
    p[1] = (uint8_t)v;
}

static void put32(uint8_t *p, uint32_t v) {
    put16(p, v >> 16);
    put16(p + 2, v & 0xffff);
}

/* Adds up numbers of 16 bits. What doesn't fit is added again at the lower end. */
static uint32_t add(uint32_t sum, const uint8_t *d, size_t size) {
    for (; size >= 2; d += 2, size -= 2) sum += get16(d);
    if (size == 1) sum += (uint32_t)d[0] << 8;
    return sum;
}

static unsigned fold(uint32_t sum) {
    while (sum > 0xffff) sum = (sum & 0xffff) + (sum >> 16);
    return sum;
}

/* The checksum of TCP also covers the addresses. So a packet that went to the wrong place is noticed as well. */
static unsigned tcp_sum(const uint8_t *packet, const uint8_t *tcp, size_t size) {
    return fold(add(add(0, packet + 12, 8) + 6 + (uint32_t)size, tcp, size));
}

static bool read_options(const uint8_t *o, size_t size, struct segment *s) {
    while (size > 0 && o[0] != 0) {
        size_t n = o[0] == 1 ? 1 : size >= 2 ? o[1] : 0;        /* 1 only fills up, and has no length */
        if (n == 0 || n > size || (o[0] != 1 && n < 2)) return false;
        if (o[0] == 2 && n == 4) s->mss = (uint16_t)get16(o + 2);
        o += n;
        size -= n;
    }
    return true;
}

bool wire_read(const uint8_t *p, size_t size, struct segment *s) {
    if (size < 20 || p[0] >> 4 != 4) return false;
    size_t head = (size_t)(p[0] & 15) * 4, total = get16(p + 2);
    if (head < 20 || total < head + 20 || total > size) return false;
    if (p[9] != 6 || (get16(p + 6) & 0x3fff) != 0) return false;        /* not TCP, or only a part of a packet */
    if (fold(add(0, p, head)) != 0xffff) return false;

    const uint8_t *t = p + head;
    size_t length = total - head, tcp_head = (size_t)(t[12] >> 4) * 4;
    if (tcp_head < 20 || tcp_head > length) return false;
    if (tcp_sum(p, t, length) != 0xffff) return false;
    *s = (struct segment){
        .from = get32(p + 12), .to = get32(p + 16), .from_port = (uint16_t)get16(t), .to_port = (uint16_t)get16(t + 2),
        .seq = get32(t + 4), .ack = get32(t + 8), .flags = t[13] & 31u, .window = (uint16_t)get16(t + 14),
        .data = t + tcp_head, .size = length - tcp_head,
    };
    return read_options(t + 20, tcp_head - 20, s);
}

size_t wire_write(const struct segment *s, uint8_t *p) {
    size_t tcp_head = s->mss > 0 ? 24 : 20, total = 20 + tcp_head + s->size;
    uint8_t *t = p + 20;
    if (s->size > 0) memmove(t + tcp_head, s->data, s->size);
    memset(p, 0, 20 + tcp_head);
    p[0] = 0x45;                                /* version 4, and 5 * 4 bytes of header */
    put16(p + 2, (unsigned)total);
    p[6] = 0x40;                                /* don't cut it into pieces on the way */
    p[8] = 64;                                  /* how many routers it may pass */
    p[9] = 6;
    put32(p + 12, s->from);
    put32(p + 16, s->to);
    put16(p + 10, ~fold(add(0, p, 20)) & 0xffff);

    put16(t, s->from_port);
    put16(t + 2, s->to_port);
    put32(t + 4, s->seq);
    put32(t + 8, s->ack);
    t[12] = (uint8_t)(tcp_head / 4 << 4);
    t[13] = (uint8_t)s->flags;
    put16(t + 14, s->window);
    if (s->mss > 0) {
        put16(t + 20, 0x0204);
        put16(t + 22, s->mss);
    }
    put16(t + 16, ~tcp_sum(p, t, tcp_head + s->size) & 0xffff);
    return total;
}
```
:::

:::solution sim/net.h and sim/net.c
```c
// net.h - a network that loses, doubles, damages and delays packets. The same seed gives the same accidents.
#ifndef NET_H
#define NET_H
#include "wire.h"
#include <stdio.h>

enum { IN_FLIGHT = 2048 };

struct road {                           /* chances in thousandths, times in microseconds */
    int lose, twice, damage;
    uint64_t delay, jitter;             /* one way, and up to so much more */
    uint64_t rate;                      /* bytes per second; 0: no limit */
    uint32_t queue;                     /* bytes that may wait in front of the narrow part; more are thrown away */
};

struct packet {
    struct packet *next;                /* the one that arrives after it */
    uint64_t at;
    int to;
    size_t size;
    uint8_t bytes[PACKET];
};

struct net {
    struct road road;
    uint64_t random;
    uint64_t busy[2];                   /* until when the narrow part is taken, for each direction */
    uint32_t sent, lost, doubled, damaged, crowded;     /* crowded: thrown away because the queue was full */
    uint64_t bytes;
    struct packet *first, *free;        /* on the way, in the order of their arrival; places that can be used again */
    int used;
    FILE *trace, *capture;              /* NULL: don't */
    struct packet places[IN_FLIGHT];
};

uint64_t net_random(uint64_t *state);
void net_init(struct net *n, struct road road, uint64_t seed);
void net_send(struct net *n, int to, const uint8_t *packet, size_t size, uint64_t now);     /* to: 0 or 1 */
uint64_t net_next(const struct net *n);                 /* when the next packet arrives; 0: there's none */
bool net_take(struct net *n, uint64_t now, struct packet *p);   /* a packet that has arrived, if there's one */

/* A file that Wireshark, tcpdump and sparkscope can open */
void capture_begin(FILE *f);

#endif
```

```c
// net.c - a network that you wouldn't wish on anybody
#include "net.h"
#include <stddef.h>
#include <string.h>

/* splitmix64: a small generator that is good enough for accidents */
uint64_t net_random(uint64_t *state) {
    uint64_t z = *state += 0x9e3779b97f4a7c15;
    z = (z ^ z >> 30) * 0xbf58476d1ce4e5b9;
    z = (z ^ z >> 27) * 0x94d049bb133111eb;
    return z ^ z >> 31;
}

void net_init(struct net *n, struct road road, uint64_t seed) {
    memset(n, 0, offsetof(struct net, places));
    n->road = road;
    n->random = seed;
}

static bool happens(struct net *n, int thousandths) { return (int)(net_random(&n->random) % 1000) < thousandths; }

/* ---- what can be seen from outside ---- */

static void put32(FILE *f, uint32_t v) {
    for (int i = 0; i < 4; i++) putc((int)(v >> 8 * i & 255), f);
}

void capture_begin(FILE *f) {
    put32(f, 0xa1b2c3d4);
    put32(f, 4 << 16 | 2);              /* version 2.4 */
    put32(f, 0), put32(f, 0);
    put32(f, 65535);
    put32(f, 101);                      /* what follows are IP packets, without Ethernet */
}

static void capture(FILE *f, const uint8_t *packet, size_t size, uint64_t now) {
    put32(f, (uint32_t)(now / 1000000)), put32(f, (uint32_t)(now % 1000000));
    put32(f, (uint32_t)size), put32(f, (uint32_t)size);
    fwrite(packet, 1, size, f);
}

static void trace(FILE *f, int to, const uint8_t *packet, size_t size, uint64_t now, const char *note) {
    struct segment s;
    if (!wire_read(packet, size, &s)) return;
    char flags[24] = "";
    static const struct { unsigned bit; const char *name; } names[] = { { SYN, "SYN " }, { FIN, "FIN " }, { RST, "RST " }, { ACK, "ACK " } };
    for (int i = 0; i < 4; i++)
        if (s.flags & names[i].bit) strcat(flags, names[i].name);
    fprintf(f, "%9.4f  %s  %-8s seq %-10u ack %-10u %4zu bytes  room %5u%s\n", (double)now / 1e6, to == 1 ? "a > b" : "b > a", flags, s.seq, s.ack, s.size, s.window, note);
}

/* ---- on the way ---- */

static void fly(struct net *n, int to, const uint8_t *packet, size_t size, uint64_t at, int damaged_bit) {
    struct packet *p = n->free;
    if (p) n->free = p->next;
    else if (n->used < IN_FLIGHT) p = &n->places[n->used++];
    else {
        n->crowded++;
        return;
    }
    p->at = at;
    p->to = to;
    p->size = size;
    memcpy(p->bytes, packet, size);
    if (damaged_bit >= 0) p->bytes[damaged_bit / 8] ^= (uint8_t)(1 << damaged_bit % 8);
    struct packet **place = &n->first;
    while (*place && (*place)->at <= at) place = &(*place)->next;
    p->next = *place;
    *place = p;
}

void net_send(struct net *n, int to, const uint8_t *packet, size_t size, uint64_t now) {
    const struct road *r = &n->road;
    uint64_t *busy = &n->busy[to], at = now;
    n->sent++;
    n->bytes += size;
    if (n->capture) capture(n->capture, packet, size, now);
    if (r->rate > 0) {                                  /* wait until the ones before are through */
        uint64_t waits = *busy > now ? *busy - now : 0;
        if (waits * r->rate / 1000000 + size > r->queue) {
            n->crowded++;
            if (n->trace) trace(n->trace, to, packet, size, now, "  (no room in the queue)");
            return;
        }
        *busy = now + waits + size * 1000000 / r->rate;
        at = *busy;
    }
    bool lost = happens(n, r->lose), twice = happens(n, r->twice), damaged = happens(n, r->damage);
    uint64_t late = r->jitter > 0 ? net_random(&n->random) % r->jitter : 0;
    if (n->trace) trace(n->trace, to, packet, size, now, lost ? "  (lost)" : damaged && twice ? "  (doubled, one damaged)" : damaged ? "  (damaged)" : twice ? "  (doubled)" : "");
    n->lost += lost, n->doubled += twice, n->damaged += damaged;
    if (lost) return;
    at += r->delay + late;
    if (at <= now) at = now + 1;
    fly(n, to, packet, size, at, damaged ? (int)(net_random(&n->random) % (size * 8)) : -1);
    if (twice) fly(n, to, packet, size, at + r->jitter / 2 + 1, -1);
}

uint64_t net_next(const struct net *n) { return n->first ? n->first->at : 0; }

bool net_take(struct net *n, uint64_t now, struct packet *p) {
    struct packet *f = n->first;
    if (!f || f->at > now) return false;
    *p = *f;
    n->first = f->next;
    f->next = n->free;
    n->free = f;
    return true;
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of pyrewire
#define _POSIX_C_SOURCE 200809L
#include "net.h"
#include "seq.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int usage(void) {
    fprintf(stderr, "usage: pyrewire [-s SEED] [-l PERCENT] [-d PERCENT] [-x PERCENT] [-j MS] [-n PACKETS] [-w FILE]\n"
                    "Sends packets through a bad network and shows what arrives.\n"
                    "  -s  another seed, other accidents\n"
                    "  -l, -d, -x  so many are lost, doubled, damaged\n"
                    "  -j  some take up to so much longer\n"
                    "  -w  writes a file for Wireshark\n");
    return 2;
}

/* One message after the other, every 10 ms, without asking whether they arrive */
static void run(struct net *n, int count) {
    uint64_t now = 1000000;
    uint32_t seq = 4294967200, want = seq;              /* close to the end of the numbers, on purpose */
    for (int i = 0; i < count; i++) {
        char text[40];
        uint8_t packet[PACKET];
        struct segment s = { .from = 0x0a000001, .to = 0x0a000002, .from_port = 40000, .to_port = 80, .flags = ACK, .window = 65535, .seq = seq };
        s.size = (size_t)snprintf(text, sizeof text, "this is message number %02d", i + 1);
        s.data = (const uint8_t *)text;
        net_send(n, 1, packet, wire_write(&s, packet), now + (uint64_t)i * 10000);
        seq += segment_length(&s);
    }
    printf("\nWhat arrives:\n");
    for (struct packet p; net_take(n, UINT64_MAX, &p);) {
        struct segment s;
        printf("%9.4f  ", (double)p.at / 1e6);
        if (!wire_read(p.bytes, p.size, &s)) {
            printf("damaged, thrown away\n");
            continue;
        }
        const char *note = s.seq == want ? "" : seq_before(s.seq, want) ? "  <- an old one" : "  <- something is missing";
        printf("seq %-10u  %.*s%s\n", s.seq, (int)s.size, (const char *)s.data, note);
        want = seq_later(want, s.seq + segment_length(&s));
    }
}

static int permille(const char *percent) { return (int)(atof(percent) * 10 + 0.5); }

static bool open_capture(struct net *n, const char *name) {
    if (!name) return true;
    n->capture = fopen(name, "wb");
    if (n->capture) capture_begin(n->capture);
    else fprintf(stderr, "pyrewire: %s: %s\n", name, strerror(errno));
    return n->capture != NULL;
}
int main(int argc, char **argv) {
    static struct net n;
    struct road road = { .lose = 100, .twice = 100, .damage = 50, .delay = 20000, .jitter = 15000 };
    uint64_t seed = 1;
    int count = 10;
    const char *file = NULL;
    for (int o; (o = getopt(argc, argv, "s:l:d:x:j:n:w:")) != -1;) {
        switch (o) {
        case 's': seed = strtoull(optarg, NULL, 10); break;
        case 'l': road.lose = permille(optarg); break;
        case 'd': road.twice = permille(optarg); break;
        case 'x': road.damage = permille(optarg); break;
        case 'j': road.jitter = strtoull(optarg, NULL, 10) * 1000; break;
        case 'n': count = atoi(optarg); break;
        case 'w': file = optarg; break;
        default: return usage();
        }
    }
    if (optind != argc || count < 1 || count > 1000) return usage();
    net_init(&n, road, seed);
    n.trace = stdout;
    if (!open_capture(&n, file)) return 1;
    run(&n, count);
    return n.capture && fclose(n.capture) != 0;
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

:::solution tests/test_wire.c
```c
// Packets as bytes, sequence numbers, and the simulated network
#include "check.h"
#include "net.h"
#include "seq.h"

/* The first packet of a real download with curl, as Linux sent it */
static const uint8_t real[] = {
    0x45, 0x00, 0x00, 0x3c, 0x4b, 0xbd, 0x40, 0x00, 0x40, 0x06, 0xda, 0xea, 0x0a, 0x09, 0x00, 0x01,
    0x0a, 0x09, 0x00, 0x02, 0x8e, 0x42, 0x00, 0x50, 0x77, 0x43, 0xbc, 0x0f, 0x00, 0x00, 0x00, 0x00,
    0xa0, 0x02, 0xfa, 0xf0, 0x63, 0x03, 0x00, 0x00, 0x02, 0x04, 0x05, 0xb4, 0x04, 0x02, 0x08, 0x0a,
    0x0d, 0x31, 0x06, 0xde, 0x00, 0x00, 0x00, 0x00, 0x01, 0x03, 0x03, 0x0a,
};

static void test_real(void) {
    struct segment s;
    CHECK(wire_read(real, sizeof real, &s));
    CHECK_INT(s.from, 0x0a090001);
    CHECK_INT(s.to, 0x0a090002);
    CHECK_INT(s.from_port, 36418);
    CHECK_INT(s.to_port, 80);
    CHECK_INT(s.seq, 2000927759);
    CHECK_INT(s.flags, SYN);
    CHECK_INT(s.window, 64240);
    CHECK_INT(s.mss, 1460);
    CHECK_INT(s.size, 0);
    CHECK_INT(segment_length(&s), 1);
}

static void test_damaged(void) {
    struct segment s;
    uint8_t copy[sizeof real];
    for (size_t n = 0; n < sizeof real; n++) CHECK(!wire_read(real, n, &s));
    for (size_t bit = 0; bit < sizeof real * 8; bit++) {
        memcpy(copy, real, sizeof real);
        copy[bit / 8] ^= (uint8_t)(1 << bit % 8);
        CHECK(!wire_read(copy, sizeof copy, &s));
    }
}

static void test_round_trip(void) {
    uint8_t packet[PACKET], data[MOST_MSS];
    for (size_t i = 0; i < sizeof data; i++) data[i] = (uint8_t)(i * 7);
    for (size_t n = 0; n <= MOST_MSS; n++) {
        struct segment got, s = { .from = 1, .to = 0xffffffff, .from_port = 65535, .to_port = 1, .seq = 0xfffffff0, .ack = 5, .flags = ACK | PSH, .window = 9, .data = data, .size = n };
        size_t size = wire_write(&s, packet);
        CHECK_INT(size, HEADERS + n);
        CHECK(wire_read(packet, size, &got) && got.size == n && memcmp(got.data, data, n) == 0);
        CHECK(got.from == s.from && got.to == s.to && got.from_port == s.from_port && got.to_port == s.to_port);
        CHECK(got.seq == s.seq && got.ack == s.ack && got.flags == s.flags && got.window == s.window && got.mss == 0);
    }
}

static void test_seq(void) {
    CHECK(seq_before(1, 2) && !seq_before(2, 1) && !seq_before(2, 2));
    CHECK(seq_before(4294967290u, 5) && !seq_before(5, 4294967290u));
    CHECK(seq_upto(7, 7) && seq_upto(4294967295u, 0) && !seq_upto(0, 4294967295u));
    CHECK_INT(seq_later(4294967295u, 3), 3);
}

/* What arrives, as a number that changes with everything */
static uint64_t send_many(struct road road, uint64_t seed, struct net *n) {
    uint8_t packet[PACKET];
    uint64_t sum = 0;
    net_init(n, road, seed);
    for (uint32_t i = 0; i < 1000; i++) {
        struct segment s = { .flags = ACK, .seq = i };
        net_send(n, 1, packet, wire_write(&s, packet), i * 100);
    }
    uint64_t before = 0;
    for (struct packet p; net_take(n, UINT64_MAX, &p); before = p.at) {
        CHECK(p.at >= before);
        for (size_t i = 0; i < p.size; i++) sum = sum * 31 + p.bytes[i];
        sum = sum * 31 + p.at;
    }
    return sum;
}

static void test_net(void) {
    static struct net n;
    struct road road = { .lose = 100, .twice = 50, .damage = 20, .delay = 5000, .jitter = 3000 };
    uint64_t one = send_many(road, 1, &n);
    CHECK(n.lost > 60 && n.lost < 140);
    CHECK(n.doubled > 25 && n.doubled < 75);
    CHECK(n.damaged > 5 && n.damaged < 40);
    CHECK(send_many(road, 1, &n) == one);               /* the same seed, the same accidents */
    CHECK(send_many(road, 2, &n) != one);

    struct road narrow = { .rate = 40000, .queue = 400 };
    send_many(narrow, 1, &n);                           /* 1000 packets of 40 bytes in 0.1 s; there's room for a tenth */
    CHECK_INT(n.lost, 0);
    CHECK(n.crowded > 880 && n.crowded < 900);
}

int main(void) {
    test_real();
    test_damaged();
    test_round_trip();
    test_seq();
    test_net();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - What do `seq` and `ack` count?
> - Why may you never compare two sequence numbers with `<`?
> - What's a seed good for when a test fails?
> - Which mistakes does the checksum of TCP miss?

## Checkpoint

You can write packets, and you have a network that swallows them. Nobody is listening yet. Next: [F4.2: Hello and goodbye](/tracks/c-full-scale/f4-2-hello-and-goodbye), where two sides agree that there's a connection at all.
