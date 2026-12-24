---
title: "F1.3: Packets become conversations"
group: "Level 1: Solid (sparkscope)"
summary: Put packets together into flows with a hash table that can't be attacked, forget the oldest in one step, and decide who owns every byte of memory.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, secure-coding]
---
## What you'll build

4,796 packets are too many to read. But most of them belong together: a question, its answer, a page that arrives in 40 pieces. All packets between the same two ports are one conversation, and the usual word for that is a **flow**:

```text
$ sparkscope flows demo.pcap 2>/dev/null | head -n 6
08:00:01  udp   10.20.0.21:42522       10.20.0.2:53              0.0 s      34 B      50 B
08:00:01  tcp   10.20.0.21:40941       203.0.113.40:443          0.2 s     392 B   40.0 kB
08:00:10  udp   10.20.0.24:44281       10.20.0.2:53              0.0 s      33 B      49 B
08:00:10  tcp   10.20.0.24:47747       203.0.113.10:443          0.1 s     740 B    4.0 kB
08:00:11  udp   10.20.0.23:54075       10.20.0.2:53              0.0 s      34 B      50 B
08:00:12  tcp   10.20.0.23:56124       198.51.100.66:443         0.1 s     180 B    1.0 kB
$ sparkscope flows demo.pcap 2>/dev/null | grep refused | head -n 3
08:03:10  tcp   10.20.0.99:51000       10.20.0.5:1               0.0 s       0 B       0 B  refused
08:03:10  tcp   10.20.0.99:51000       10.20.0.5:2               0.0 s       0 B       0 B  refused
08:03:10  tcp   10.20.0.99:51000       10.20.0.5:3               0.0 s       0 B       0 B  refused
$ sparkscope flows demo.pcap 2>/dev/null | wc -l
488
```

When it began, who asked whom, how long it lasted, how much went out and came back. And three doors that stayed closed, one after the other.

## What you'll learn

- A key for a hash table, and the invisible bytes in a struct
- An attack that makes a program slow, and the hash that stops it
- Two data structures over the same objects
- A limit on memory, and what to do when it's reached

## Step 1: what's a key?

For each packet we need the answer to "do I know this conversation?", quickly. That's a hash table, and it needs a key: the protocol, two addresses and two ports. A struct with these five fields, compared with `memcmp`, seems natural:

```c
#include <stdint.h>
#include <stdio.h>
#include <string.h>

struct key {
    uint8_t protocol;
    uint32_t from, to;
    uint16_t from_port, to_port;
};

static struct key known[1000];
static int count;

static int find_or_add(uint8_t protocol, uint32_t from, uint32_t to, uint16_t from_port, uint16_t to_port) {
    struct key k;
    k.protocol = protocol;
    k.from = from;
    k.to = to;
    k.from_port = from_port;
    k.to_port = to_port;
    for (int i = 0; i < count; i++)
        if (memcmp(&known[i], &k, sizeof k) == 0) return i;
    known[count] = k;
    return count++;
}

int main(void) {
    for (int packet = 0; packet < 5; packet++) {
        int flow = find_or_add(6, 0x0a140015, 0xcb00710a, 40000, 443);
        printf("packet %d belongs to flow %d\n", packet, flow);
    }
    return 0;
}
```

```text
$ gcc -g -Wall -Wextra naive.c -o naive && ./naive
packet 0 belongs to flow 0
packet 1 belongs to flow 0
packet 2 belongs to flow 0
...
```

No warning, and the right answer. It's still broken. Valgrind sees it:

```text
$ valgrind ./naive
==5271== Conditional jump or move depends on uninitialised value(s)
==5271==    at 0x48524EE: bcmp (in /usr/libexec/valgrind/vgpreload_memcheck-amd64-linux.so)
==5271==    by 0x109214: find_or_add (n3.c:22)
```

The fields need 13 bytes, and the struct has 16. After `protocol`, the compiler leaves 3 bytes empty, so that `from` begins at a multiple of 4. This is called **padding**. Nobody writes to it, so it contains whatever was in that memory before, and `memcmp` compares it as well.

In this small program the same rubbish is there each time. In a bigger one it changes, and one day a conversation falls apart into two for no reason you can see. It's the worst kind of bug: one that works.

So the key is an array of bytes, and an array has no gaps:

```c
/* Both directions of a conversation get the same key: the smaller end always comes first. */
static void make_key(const struct packet *p, uint8_t key[38]) {
    uint8_t a[18], b[18];
    memcpy(a, p->from.bytes, 16);
    a[16] = (uint8_t)(p->from_port >> 8);
    a[17] = (uint8_t)p->from_port;
    memcpy(b, p->to.bytes, 16);
    b[16] = (uint8_t)(p->to_port >> 8);
    b[17] = (uint8_t)p->to_port;
    bool in_order = memcmp(a, b, sizeof a) <= 0;
    key[0] = p->from.family;
    key[1] = p->protocol;
    memcpy(key + 2, in_order ? a : b, 18);
    memcpy(key + 20, in_order ? b : a, 18);
}
```

There's a second trick in it. A question goes from A to B and the answer from B to A, and both have to find the same flow. So the smaller end always comes first. Which of the two started the conversation is kept in the flow, and not in the key.

## Break it: forty thousand packets in one bucket

A hash function turns the key into a number, and the number chooses a bucket. A simple one that's in many books:

```c
uint64_t hash = 0;
for (size_t i = 0; i < sizeof key; i++) hash = hash * 31 + key[i];
```

It spreads normal traffic very well. But this program looks at traffic from people who don't want to be found, and they can read our source code. They choose the port they send from, so they choose a part of the key. A few lines are enough to find ports for which the last 16 bits of the hash are always 0. Then every flow lands in the same bucket, and each new packet has to be compared with all the ones before:

```text
$ ./bench-31 normal
normal: 40000 packets, 40000 flows, 0.008 s
$ ./bench-31 attack
attack: 40000 packets, 39640 flows, 8.338 s
```

**A thousand times slower**, with packets that look harmless. 40,000 small packets are a few megabytes, and while the program works on them, it's blind. Real programs had this problem: in 2011 it was found in most of the languages that websites are written in.

The answer is a hash with a **secret**. SipHash was made for this. Without knowing its key, nobody can say which inputs collide:

```c
uint64_t siphash(const uint8_t key[16], const void *data, size_t size) {
    const uint8_t *in = data;
    uint64_t k0 = le64(key, 8), k1 = le64(key + 8, 8);
    uint64_t v[4] = { k0 ^ 0x736f6d6570736575, k1 ^ 0x646f72616e646f6d,
                      k0 ^ 0x6c7967656e657261, k1 ^ 0x7465646279746573 };
    size_t whole = size / 8 * 8;
    for (size_t i = 0; i < whole; i += 8) {
        uint64_t m = le64(in + i, 8);
        v[3] ^= m;
        rounds(v, 2);
        v[0] ^= m;
    }
    uint64_t last = (uint64_t)size << 56 | le64(in + whole, size - whole);
    v[3] ^= last;
    rounds(v, 2);
    v[0] ^= last;
    v[2] ^= 0xff;
    rounds(v, 4);
    return v[0] ^ v[1] ^ v[2] ^ v[3];
}
```

```text
$ ./bench-siphash normal
normal: 40000 packets, 40000 flows, 0.011 s
$ ./bench-siphash attack
attack: 40000 packets, 39640 flows, 0.009 s
```

You don't have to understand why the shifts are what they are. You do have to know two things about code like this. First, never invent it yourself: use one that others have tried to break. Second, check that you copied it correctly. The paper gives one input and its result, and that's a test:

```c
/* From the paper that describes SipHash */
static void siphash_gives_the_published_value(void) {
    uint8_t key[16], message[15];
    for (uint8_t i = 0; i < 16; i++) key[i] = i;
    for (uint8_t i = 0; i < 15; i++) message[i] = i;
    CHECK(siphash(key, message, sizeof message) == 0xa129ca6149be45e5);
}
```

The secret is 16 random bytes, new for every start. The core can't fetch them, because that's the outside world. So `main.c` reads them from `/dev/urandom` and hands them in. A test hands in a fixed one, and gets the same result every time.

## Step 2: the table, and a list through it

Finding is one half of the job. The other half is **forgetting**. A capture can go on for days, so the program needs to drop flows that were quiet for long, and it needs a maximum. Which one goes first? The one that has been quiet for longest.

You could search the whole table for it, for every new flow. Or you have the answer ready:

```text
buckets     [0]        [1]              [2]       [3]
             |          |                          |
             C          A -> D                     B          chain: same bucket

oldest ->    B  <->  D  <->  A  <->  C        <- newest       older, newer: order of the last packet
```

The **same objects** are in both. The table finds a flow by its key, and the list knows the order. When a packet arrives, its flow is taken out of the list and put at the end:

```c
static void leave_list(struct flows *t, struct flow *f) {
    *(f->older ? &f->older->newer : &t->oldest) = f->newer;
    *(f->newer ? &f->newer->older : &t->newest) = f->older;
    f->older = f->newer = NULL;
}

static void join_list(struct flows *t, struct flow *f) {
    f->older = t->newest;
    *(t->newest ? &t->newest->newer : &t->oldest) = f;
    t->newest = f;
}
```

With two pointers in each flow, taking one out takes the same short time, whether there are ten or a million. The first in the list is always the one to forget:

```c
static void forget_oldest(struct flows *t) {
    struct flow *f = t->oldest;
    leave_table(t, f);
    leave_list(t, f);
    free(f);
    t->count--;
}
```

> [!NOTE]
> The two lines in `leave_list` choose **what to change** and then change it: the pointer in the neighbour, or the end of the list if there's no neighbour. That replaces four cases with an `if` each. Draw it once on paper with one, two and three elements. For lists, that's faster than any debugger.

## Step 3: who owns it?

In C, the most important sentence about any pointer is who frees it. Here's the rule for this program:

> The table owns every flow. It makes them, and only the table frees them. A pointer from `flows_add` is good until the next call.

It's a simple rule because there's **one** owner. The list and the buckets both point to a flow, but only `forget_oldest` and `flows_free` ever free one, and they take it out of both first.

`struct flows` isn't described in the header. Other files see only `struct flows *t`. Nobody can reach into it and move a pointer, so if the list is ever broken, the mistake is in one file of 180 lines.

## Step 4: a growing table

```c
/* Twice as many buckets. If there's no memory for them, the old ones still work, only slower. */
static void grow(struct flows *t) {
    struct flow **bigger = calloc(t->nbuckets * 2, sizeof *bigger);
    if (!bigger) return;
    struct flow **old = t->buckets;
    size_t n = t->nbuckets;
    t->buckets = bigger;
    t->nbuckets = n * 2;
    for (size_t i = 0; i < n; i++) {
        for (struct flow *f = old[i], *next; f; f = next) {
            next = f->chain;
            struct flow **b = bucket(t, f->hash);
            f->chain = *b;
            *b = f;
        }
    }
    free(old);
}
```

When there are as many flows as buckets, the number of buckets doubles. The flows stay where they are in memory, and only the chains are made new. The full hash is kept in each flow, so nothing has to be calculated again.

And if there's no memory for a larger table? Then the old one keeps working, a little slower. Not every failed `malloc` is a reason to stop. Ask what still works without it.

## Step 5: when is it a new conversation?

Port numbers are used again. If a computer connects at 9:00 and again at 15:00 with the same two ports, that's two conversations with the same key:

```c
static bool is_over(const struct flow *f, const struct packet *p) {
    if (p->time - f->last > PAUSE) return true;
    bool closed = (f->side[CLIENT].flags | f->side[SERVER].flags) & (TCP_FIN | TCP_RST);
    return closed && (p->flags & (TCP_SYN | TCP_ACK)) == TCP_SYN;
}
```

The old flow leaves the table, so new packets don't find it. It stays in the **list**, because the report still needs it. That's the use of `current`: in the list, yes, in the table, no more.

Who's the client? If we saw the first packet, that's easy, since only the client sends a SYN without an ACK. If the capture began in the middle, it's a guess: low port numbers are usually servers. The comment says that it's a guess, so that nobody takes it for a fact later.

## Step 6: test the promises

```c
static void old_ones_are_forgotten(void) {
    struct flows *t = flows_new(secret, (struct flow_limits){ .most = 3, .keep = 100 * SECOND });
    add(t, 0, from_pc(1, "S", 0));
    add(t, 1, from_pc(2, "S", 0));
    add(t, 2, from_pc(3, "S", 0));
    add(t, 3, from_pc(1, "A", 0));                      /* now port 2 was quiet for longest */
    add(t, 4, from_pc(4, "S", 0));
    CHECK_INT(flows_count(t), 3);
    CHECK_INT(flows_forgotten(t), 1);
    CHECK_INT(flows_oldest(t)->side[CLIENT].port, 3);
    add(t, 300 * SECOND, from_pc(5, "S", 0));
    CHECK_INT(flows_count(t), 1);
    CHECK_INT(flows_forgotten(t), 1);                   /* running out of time isn't running out of room */
    flows_free(t);
}
```

Three flows fit. Port 1 speaks again, so port 2 is now the quiet one, and it's the one that has to go. If `flows_add` didn't move flows to the end, port 1 would be dropped, and this test would say so.

Look at the last line. "Forgotten because time ran out" is normal. "Forgotten because there was no room" means that the report is incomplete, and the user gets told. They're counted separately.

```c
static void many_flows_are_all_found_again(void) {
    struct flows *t = flows_new(secret, (struct flow_limits){ .most = 100000, .keep = SECOND });
    for (int port = 1024; port < 21024; port++) add(t, port, from_pc(port, "S", 0));
    for (int port = 1024; port < 21024; port++) CHECK_INT(add(t, 30000, from_web(port, "SA", 0))->side[CLIENT].packets, 1);
    CHECK_INT(flows_count(t), 20000);
    flows_free(t);
}
```

20,000 flows, so the table grows seven times on the way. Every flow must still be found by its **answer**, which comes from the other direction.

```text
$ ctest --test-dir build-san
    Start 1: view
1/4 Test #1: view .............................   Passed    0.00 sec
    Start 2: capture
2/4 Test #2: capture ..........................   Passed    0.00 sec
    Start 3: packet
3/4 Test #3: packet ...........................   Passed    0.00 sec
    Start 4: flow
4/4 Test #4: flow .............................   Passed    0.07 sec
```

With the sanitizers on, this also proves that nothing leaks, on Linux: AddressSanitizer lists everything that wasn't freed when the program ends.

## Practice

**1.** Why does `start_flow` allocate the new flow **before** it forgets the oldest one?

:::answer
If there's no memory, the function returns `NULL` and nothing has changed. The other way round, an old flow would already be gone, for nothing. Do what can fail first, and change things only when nothing can go wrong any more.
:::

**2.** Write `print_biggest(t, 5)`, which prints the five flows with the most bytes.

:::hint
Don't sort the flows. Make an array of pointers to them and sort that. `qsort` gives your function pointers to its elements, so it gets pointers to pointers.
:::

:::solution
```c
static int most_bytes_first(const void *x, const void *y) {
    const struct flow *a = *(const struct flow *const *)x, *b = *(const struct flow *const *)y;
    uint64_t m = a->side[CLIENT].bytes + a->side[SERVER].bytes;
    uint64_t n = b->side[CLIENT].bytes + b->side[SERVER].bytes;
    if (m != n) return m > n ? -1 : 1;
    return (a->first > b->first) - (a->first < b->first);
}

static bool print_biggest(const struct flows *t, size_t most) {
    size_t n = 0;
    const struct flow **all = malloc((flows_count(t) + 1) * sizeof *all);
    if (!all) return false;
    for (const struct flow *f = flows_oldest(t); f; f = f->newer) all[n++] = f;
    qsort(all, n, sizeof *all, most_bytes_first);
    for (size_t i = 0; i < n && i < most; i++) print_flow(all[i]);
    free(all);
    return true;
}
```

The result of comparing can't be `m - n`: these are unsigned 64-bit numbers, and `qsort` wants an `int`. When two are equally big, the earlier one goes first. `qsort` promises nothing about the order of equal elements, so without that line, two computers could print two different lists.
:::

**3.** `malloc((flows_count(t) + 1) * sizeof *all)`: what's the `+ 1` for?

:::answer
For an empty table. `malloc(0)` may return `NULL` even though nothing went wrong, and the next line would take that for "no memory".
:::

## The files

In `CMakeLists.txt`, the library gets `core/siphash.c` and `core/flow.c`, and the list of tests gets `flow`.

:::solution core/siphash.h and core/siphash.c
```c
// siphash.h - a hash that nobody can predict without the key
#ifndef SIPHASH_H
#define SIPHASH_H
#include <stddef.h>
#include <stdint.h>

uint64_t siphash(const uint8_t key[16], const void *data, size_t size);

#endif
```

```c
// siphash.c - SipHash-2-4, by Jean-Philippe Aumasson and Daniel J. Bernstein
#include "siphash.h"

static uint64_t rotate(uint64_t x, int bits) { return x << bits | x >> (64 - bits); }

static uint64_t le64(const uint8_t *b, size_t n) {
    uint64_t x = 0;
    for (size_t i = 0; i < n; i++) x |= (uint64_t)b[i] << (8 * i);
    return x;
}

static void rounds(uint64_t v[4], int n) {
    while (n-- > 0) {
        v[0] += v[1]; v[1] = rotate(v[1], 13); v[1] ^= v[0]; v[0] = rotate(v[0], 32);
        v[2] += v[3]; v[3] = rotate(v[3], 16); v[3] ^= v[2];
        v[0] += v[3]; v[3] = rotate(v[3], 21); v[3] ^= v[0];
        v[2] += v[1]; v[1] = rotate(v[1], 17); v[1] ^= v[2]; v[2] = rotate(v[2], 32);
    }
}

uint64_t siphash(const uint8_t key[16], const void *data, size_t size) {
    const uint8_t *in = data;
    uint64_t k0 = le64(key, 8), k1 = le64(key + 8, 8);
    uint64_t v[4] = { k0 ^ 0x736f6d6570736575, k1 ^ 0x646f72616e646f6d,
                      k0 ^ 0x6c7967656e657261, k1 ^ 0x7465646279746573 };
    size_t whole = size / 8 * 8;
    for (size_t i = 0; i < whole; i += 8) {
        uint64_t m = le64(in + i, 8);
        v[3] ^= m;
        rounds(v, 2);
        v[0] ^= m;
    }
    uint64_t last = (uint64_t)size << 56 | le64(in + whole, size - whole);
    v[3] ^= last;
    rounds(v, 2);
    v[0] ^= last;
    v[2] ^= 0xff;
    rounds(v, 4);
    return v[0] ^ v[1] ^ v[2] ^ v[3];
}
```
:::

:::solution core/flow.h
```c
// flow.h - packets that belong to the same conversation, put together
#ifndef FLOW_H
#define FLOW_H
#include "packet.h"

enum { CLIENT = 0, SERVER = 1 };

struct side {
    struct address address;
    uint16_t port;
    uint8_t flags;                      /* every TCP flag this side has sent */
    uint64_t packets, bytes;
};

struct flow {
    struct side side[2];                /* side[CLIENT] is the one that started it */
    uint8_t protocol;
    int64_t first, last;                /* times of the first and the newest packet */
    struct flow *newer;                 /* the next one in the order of the newest packet */

    /* The rest is for the table only. */
    struct flow *older, *chain;
    uint64_t hash;
    uint8_t key[38];
    bool current;                       /* new packets with this key still belong here */
};

struct flows;

struct flow_limits {
    size_t most;                        /* never keep more than this many */
    int64_t keep;                       /* forget one after this long without a packet, in nanoseconds */
};

/* secret: 16 random bytes, so that nobody can choose addresses that all land in one bucket. */
struct flows *flows_new(const uint8_t secret[16], struct flow_limits limits);
void flows_free(struct flows *t);

/* The flow this packet belongs to, a new one if needed. NULL if there's no memory. */
struct flow *flows_add(struct flows *t, const struct packet *p);

struct flow *flows_oldest(const struct flows *t);       /* then follow ->newer */
size_t flows_count(const struct flows *t);
uint64_t flows_forgotten(const struct flows *t);        /* dropped because there were too many */

#endif
```
:::

:::solution core/flow.c
```c
// flow.c - a hash table to find a flow, and a list to know which one was quiet for longest
#include "flow.h"
#include "siphash.h"
#include <stdlib.h>
#include <string.h>

#define PAUSE (120 * (int64_t)1000000000)               /* after this, the same ports are a new conversation */

struct flows {
    struct flow **buckets;
    size_t nbuckets;                                    /* always a power of two */
    size_t count;
    struct flow *oldest, *newest;
    struct flow_limits limits;
    uint64_t forgotten;
    uint8_t secret[16];
};

struct flows *flows_new(const uint8_t secret[16], struct flow_limits limits) {
    struct flows *t = calloc(1, sizeof *t);
    if (!t) return NULL;
    t->nbuckets = 256;
    t->buckets = calloc(t->nbuckets, sizeof *t->buckets);
    if (!t->buckets) {
        free(t);
        return NULL;
    }
    t->limits = limits;
    memcpy(t->secret, secret, sizeof t->secret);
    return t;
}

void flows_free(struct flows *t) {
    if (!t) return;
    for (struct flow *f = t->oldest, *next; f; f = next) {
        next = f->newer;
        free(f);
    }
    free(t->buckets);
    free(t);
}

/* Both directions of a conversation get the same key: the smaller end always comes first. */
static void make_key(const struct packet *p, uint8_t key[38]) {
    uint8_t a[18], b[18];
    memcpy(a, p->from.bytes, 16);
    a[16] = (uint8_t)(p->from_port >> 8);
    a[17] = (uint8_t)p->from_port;
    memcpy(b, p->to.bytes, 16);
    b[16] = (uint8_t)(p->to_port >> 8);
    b[17] = (uint8_t)p->to_port;
    bool in_order = memcmp(a, b, sizeof a) <= 0;
    key[0] = p->from.family;
    key[1] = p->protocol;
    memcpy(key + 2, in_order ? a : b, 18);
    memcpy(key + 20, in_order ? b : a, 18);
}

static struct flow **bucket(const struct flows *t, uint64_t hash) {
    return &t->buckets[hash & (t->nbuckets - 1)];
}

static void leave_table(struct flows *t, struct flow *f) {
    if (!f->current) return;
    struct flow **at = bucket(t, f->hash);
    while (*at != f) at = &(*at)->chain;
    *at = f->chain;
    f->current = false;
}

static void leave_list(struct flows *t, struct flow *f) {
    *(f->older ? &f->older->newer : &t->oldest) = f->newer;
    *(f->newer ? &f->newer->older : &t->newest) = f->older;
    f->older = f->newer = NULL;
}

static void join_list(struct flows *t, struct flow *f) {
    f->older = t->newest;
    *(t->newest ? &t->newest->newer : &t->oldest) = f;
    t->newest = f;
}

static void forget_oldest(struct flows *t) {
    struct flow *f = t->oldest;
    leave_table(t, f);
    leave_list(t, f);
    free(f);
    t->count--;
}

/* Twice as many buckets. If there's no memory for them, the old ones still work, only slower. */
static void grow(struct flows *t) {
    struct flow **bigger = calloc(t->nbuckets * 2, sizeof *bigger);
    if (!bigger) return;
    struct flow **old = t->buckets;
    size_t n = t->nbuckets;
    t->buckets = bigger;
    t->nbuckets = n * 2;
    for (size_t i = 0; i < n; i++) {
        for (struct flow *f = old[i], *next; f; f = next) {
            next = f->chain;
            struct flow **b = bucket(t, f->hash);
            f->chain = *b;
            *b = f;
        }
    }
    free(old);
}

/* Is this packet from the one who started the conversation? A guess, if we came in later. */
static bool from_client(const struct packet *p) {
    if (p->protocol == PROTO_TCP && p->flags & TCP_SYN) return !(p->flags & TCP_ACK);
    return !(p->from_port < 1024 && p->to_port >= 1024);
}

static bool is_over(const struct flow *f, const struct packet *p) {
    if (p->time - f->last > PAUSE) return true;
    bool closed = (f->side[CLIENT].flags | f->side[SERVER].flags) & (TCP_FIN | TCP_RST);
    return closed && (p->flags & (TCP_SYN | TCP_ACK)) == TCP_SYN;
}

static struct flow *start_flow(struct flows *t, const struct packet *p, const uint8_t key[38], uint64_t hash) {
    struct flow *f = calloc(1, sizeof *f);
    if (!f) return NULL;
    if (t->count >= t->limits.most) {
        forget_oldest(t);
        t->forgotten++;
    }
    if (t->count >= t->nbuckets) grow(t);
    bool client = from_client(p);
    f->side[CLIENT].address = client ? p->from : p->to;
    f->side[CLIENT].port = client ? p->from_port : p->to_port;
    f->side[SERVER].address = client ? p->to : p->from;
    f->side[SERVER].port = client ? p->to_port : p->from_port;
    f->protocol = p->protocol;
    f->first = f->last = p->time;
    f->hash = hash;
    memcpy(f->key, key, sizeof f->key);
    struct flow **b = bucket(t, hash);
    f->chain = *b;
    *b = f;
    f->current = true;
    join_list(t, f);
    t->count++;
    return f;
}

struct flow *flows_add(struct flows *t, const struct packet *p) {
    while (t->oldest && p->time - t->oldest->last > t->limits.keep) forget_oldest(t);

    uint8_t key[38];
    make_key(p, key);
    uint64_t hash = siphash(t->secret, key, sizeof key);
    struct flow *f = *bucket(t, hash);
    while (f && (f->hash != hash || memcmp(f->key, key, sizeof key) != 0)) f = f->chain;
    if (f && is_over(f, p)) {
        leave_table(t, f);                              /* it stays in the list, for the report */
        f = NULL;
    }
    if (!f) f = start_flow(t, p, key, hash);
    if (!f) return NULL;

    bool client = p->from_port == f->side[CLIENT].port && address_equal(&p->from, &f->side[CLIENT].address);
    struct side *s = &f->side[client ? CLIENT : SERVER];
    s->packets++;
    s->bytes += p->size;
    s->flags |= p->flags;
    if (p->time > f->last) f->last = p->time;
    leave_list(t, f);
    join_list(t, f);
    return f;
}

struct flow *flows_oldest(const struct flows *t) { return t->oldest; }
size_t flows_count(const struct flows *t) { return t->count; }
uint64_t flows_forgotten(const struct flows *t) { return t->forgotten; }
```
:::

:::solution app/print.h and app/print.c
```c
// print.h - times and sizes as text
#ifndef PRINT_H
#define PRINT_H
#include "flow.h"

enum { TIME_TEXT = 32, SIZE_TEXT = 32, END_TEXT = ADDRESS_TEXT + 8 };

const char *time_text(int64_t time, const char *format, char out[TIME_TEXT]);
const char *size_text(uint64_t bytes, char out[SIZE_TEXT]);
const char *end_text(const struct address *a, uint16_t port, char out[END_TEXT]);
void print_flow(const struct flow *f);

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

const char *end_text(const struct address *a, uint16_t port, char out[END_TEXT]) {
    char address[ADDRESS_TEXT];
    address_text(a, address);
    if (port == 0) snprintf(out, END_TEXT, "%s", address);
    else snprintf(out, END_TEXT, a->family == 6 ? "[%s]:%u" : "%s:%u", address, port);
    return out;
}

void print_flow(const struct flow *f) {
    char start[TIME_TEXT], client[END_TEXT], server[END_TEXT], sent[SIZE_TEXT], got[SIZE_TEXT];
    const struct side *c = &f->side[CLIENT], *s = &f->side[SERVER];
    bool silent = f->protocol == PROTO_TCP && c->flags & TCP_SYN && !(s->flags & TCP_SYN);
    const char *note = !silent ? "" : s->flags & TCP_RST ? "  refused" : "  no answer";
    printf("%s  %-5s %-22s %-22s %6.1f s %9s %9s%s\n", time_text(f->first, "%H:%M:%S", start),
           protocol_name(f->protocol), end_text(&c->address, c->port, client), end_text(&s->address, s->port, server),
           (double)(f->last - f->first) / 1e9, size_text(c->bytes, sent), size_text(s->bytes, got), note);
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of sparkscope
#define _POSIX_C_SOURCE 200809L
#include "flow.h"
#include "input.h"
#include "print.h"
#include <string.h>

enum { EXIT_CLEAN = 0, EXIT_PROBLEM = 2 };

#define HOUR (3600 * (int64_t)1000000000)

static const struct flow_limits LIMITS = { .most = 200000, .keep = 1 * HOUR };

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

static int packets(const char *path) {
    struct input in;
    bool ok = input_open(&in, path);
    while (ok && input_next(&in)) {
        struct packet p;
        char time[TIME_TEXT], from[END_TEXT], to[END_TEXT];
        printf("%6llu  %s  ", (unsigned long long)in.packets, time_text(in.record.time, "%H:%M:%S", time));
        switch (packet_read(view_of(in.bytes, in.record.kept), in.record.time, &p)) {
        case PACKET_OK:
            printf("%-5s %-22s > %-22s %5u%s%s%s%s%s\n", protocol_name(p.protocol), end_text(&p.from, p.from_port, from),
                   end_text(&p.to, p.to_port, to), p.size, p.flags ? "  " : "", p.flags & TCP_SYN ? "S" : "", p.flags & TCP_ACK ? "A" : "",
                   p.flags & TCP_FIN ? "F" : "", p.flags & TCP_RST ? "R" : "");
            break;
        case PACKET_NOT_IP: printf("not IP\n"); break;
        case PACKET_CUT: printf("cut off\n"); break;
        case PACKET_BAD: printf("damaged\n"); break;
        }
    }
    return finish(&in, path, EXIT_CLEAN);
}

/* 16 bytes that nobody can guess. */
static bool random_secret(uint8_t secret[16]) {
    FILE *f = fopen("/dev/urandom", "rb");
    if (!f) return false;
    bool ok = fread(secret, 1, 16, f) == 16;
    fclose(f);
    return ok;
}

static int flows(const char *path) {
    uint8_t secret[16];
    struct flows *t = random_secret(secret) ? flows_new(secret, LIMITS) : NULL;
    if (!t) {
        fprintf(stderr, "sparkscope: can't start: no memory or no random numbers\n");
        return EXIT_PROBLEM;
    }
    struct input in;
    uint64_t left_out = 0;
    bool ok = input_open(&in, path);
    while (ok && input_next(&in)) {
        struct packet p;
        if (packet_read(view_of(in.bytes, in.record.kept), in.record.time, &p) != PACKET_OK) left_out++;
        else ok = flows_add(t, &p) != NULL;
        if (!ok) snprintf(in.error, sizeof in.error, "no memory");
    }
    for (const struct flow *f = flows_oldest(t); f; f = f->newer) print_flow(f);
    if (left_out > 0) fprintf(stderr, "sparkscope: left out: %llu packets\n", (unsigned long long)left_out);
    if (flows_forgotten(t) > 0)
        fprintf(stderr, "sparkscope: too many conversations at once, %llu were forgotten\n",
                (unsigned long long)flows_forgotten(t));
    flows_free(t);
    return finish(&in, path, EXIT_CLEAN);
}

static int usage(void) {
    fprintf(stderr, "usage: sparkscope info FILE          what's in a capture\n"
                    "       sparkscope packets FILE       every packet\n"
                    "       sparkscope flows FILE         every conversation\n");
    return EXIT_PROBLEM;
}

int main(int argc, char **argv) {
    const char *command = argc > 1 ? argv[1] : "";
    if (argc != 3) return usage();
    if (strcmp(command, "info") == 0) return info(argv[2]);
    if (strcmp(command, "packets") == 0) return packets(argv[2]);
    if (strcmp(command, "flows") == 0) return flows(argv[2]);
    return usage();
}
```
:::

:::solution tests/test_flow.c
```c
#include "build.h"
#include "check.h"
#include "flow.h"
#include "siphash.h"

#define SECOND ((int64_t)1000000000)

static const uint8_t secret[16] = "a secret for us";
static const struct flow_limits limits = { .most = 1000, .keep = 3600 * SECOND };

static struct flow *add(struct flows *t, int64_t time, struct frame f) {
    struct packet p;
    CHECK_INT(packet_read(view_of(f.bytes, f.size), time, &p), PACKET_OK);
    return flows_add(t, &p);
}

static struct frame from_pc(int port, const char *flags, size_t size) {
    static const uint8_t data[100];
    return build_tcp("10.0.0.9", port, "192.0.2.80", 80, (struct tcp){ .flags = flags, .data = data, .size = size });
}

static struct frame from_web(int port, const char *flags, size_t size) {
    static const uint8_t data[100];
    return build_tcp("192.0.2.80", 80, "10.0.0.9", port, (struct tcp){ .flags = flags, .data = data, .size = size });
}

static void both_directions_are_one_flow(void) {
    struct flows *t = flows_new(secret, limits);
    struct flow *f = add(t, 1 * SECOND, from_pc(5000, "S", 0));
    CHECK(add(t, 2 * SECOND, from_web(5000, "SA", 0)) == f);
    CHECK(add(t, 3 * SECOND, from_pc(5000, "A", 10)) == f);
    CHECK(add(t, 4 * SECOND, from_web(5000, "A", 100)) == f);
    CHECK_INT(flows_count(t), 1);
    CHECK(f->side[CLIENT].port == 5000 && f->side[SERVER].port == 80);
    CHECK(f->side[CLIENT].bytes == 10 && f->side[SERVER].bytes == 100);
    CHECK_INT(f->side[SERVER].flags, TCP_SYN | TCP_ACK);
    CHECK(f->first == 1 * SECOND && f->last == 4 * SECOND);
    flows_free(t);
}

/* The capture began in the middle. */
static void the_client_is_found_without_its_first_packet(void) {
    struct flows *t = flows_new(secret, limits);
    CHECK_INT(add(t, 0, from_web(5000, "SA", 0))->side[SERVER].port, 80);
    CHECK_INT(add(t, 0, from_web(5001, "A", 9))->side[SERVER].port, 80);
    CHECK_INT(add(t, 0, from_pc(5002, "A", 9))->side[SERVER].port, 80);
    flows_free(t);
}

static void the_same_ports_can_be_used_again(void) {
    struct flows *t = flows_new(secret, limits);
    struct flow *f = add(t, 0, from_pc(5000, "S", 0));
    CHECK(add(t, 1, from_pc(5000, "S", 0)) == f);       /* only sent again */
    add(t, 2, from_web(5000, "RA", 0));
    struct flow *second = add(t, 3, from_pc(5000, "S", 0));
    CHECK(second != f);
    CHECK(add(t, 4, from_web(5000, "SA", 0)) == second);
    CHECK(add(t, 200 * SECOND, from_pc(5000, "A", 1)) != second);
    CHECK_INT(flows_count(t), 3);
    flows_free(t);
}

static void old_ones_are_forgotten(void) {
    struct flows *t = flows_new(secret, (struct flow_limits){ .most = 3, .keep = 100 * SECOND });
    add(t, 0, from_pc(1, "S", 0));
    add(t, 1, from_pc(2, "S", 0));
    add(t, 2, from_pc(3, "S", 0));
    add(t, 3, from_pc(1, "A", 0));                      /* now port 2 was quiet for longest */
    add(t, 4, from_pc(4, "S", 0));
    CHECK_INT(flows_count(t), 3);
    CHECK_INT(flows_forgotten(t), 1);
    CHECK_INT(flows_oldest(t)->side[CLIENT].port, 3);
    add(t, 300 * SECOND, from_pc(5, "S", 0));
    CHECK_INT(flows_count(t), 1);
    CHECK_INT(flows_forgotten(t), 1);                   /* running out of time isn't running out of room */
    flows_free(t);
}

static void many_flows_are_all_found_again(void) {
    struct flows *t = flows_new(secret, (struct flow_limits){ .most = 100000, .keep = SECOND });
    for (int port = 1024; port < 21024; port++) add(t, port, from_pc(port, "S", 0));
    for (int port = 1024; port < 21024; port++) CHECK_INT(add(t, 30000, from_web(port, "SA", 0))->side[CLIENT].packets, 1);
    CHECK_INT(flows_count(t), 20000);
    flows_free(t);
}

/* From the paper that describes SipHash */
static void siphash_gives_the_published_value(void) {
    uint8_t key[16], message[15];
    for (uint8_t i = 0; i < 16; i++) key[i] = i;
    for (uint8_t i = 0; i < 15; i++) message[i] = i;
    CHECK(siphash(key, message, sizeof message) == 0xa129ca6149be45e5);
}

int main(void) {
    both_directions_are_one_flow();
    the_client_is_found_without_its_first_packet();
    the_same_ports_can_be_used_again();
    old_ones_are_forgotten();
    many_flows_are_all_found_again();
    siphash_gives_the_published_value();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - What's padding, and why can't you compare two structs with `memcmp`?
> - How does an attacker make a hash table slow, and what does the secret change?
> - Why are the flows in a table and in a list at the same time?
> - Who frees a flow, and how long may you use the pointer from `flows_add`?

## Checkpoint

A million packets are now a few thousand conversations, in a limited amount of memory, and nobody can choose which bucket they land in. Next: [F1.4: What suspicion looks like](/tracks/c-full-scale/f1-4-suspicion) asks which of them shouldn't be there.
