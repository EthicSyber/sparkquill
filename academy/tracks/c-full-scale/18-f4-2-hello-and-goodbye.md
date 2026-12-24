---
title: "F4.2: Hello and goodbye"
group: "Level 4: Expert (pyrewire)"
summary: Build the state machine of a connection - why three packets are needed to say hello, why goodbye takes even longer, and how to answer calls for a program that isn't there.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, algorithms]
---
## What you'll build

```text
$ pyrewire sim -n 5000 -t
   1.0000  a > b  SYN      seq 2209896822 ack 0             0 bytes  room 65535
   1.0200  b > a  SYN ACK  seq 3440767165 ack 2209896823    0 bytes  room 65535
   1.0400  a > b  FIN ACK  seq 2209896823 ack 3440767166  100 bytes  room 65535
   1.0600  b > a  ACK      seq 3440767166 ack 2209896924 1460 bytes  room 65434
   1.0600  b > a  ACK      seq 3440768626 ack 2209896924 1460 bytes  room 65434
   1.0600  b > a  ACK      seq 3440770086 ack 2209896924 1460 bytes  room 65434
   1.0600  b > a  FIN ACK  seq 3440771546 ack 2209896924  620 bytes  room 65434
   1.0800  a > b  ACK      seq 2209896924 ack 3440768626    0 bytes  room 65535
   1.0800  a > b  ACK      seq 2209896924 ack 3440770086    0 bytes  room 65535
   1.0800  a > b  ACK      seq 2209896924 ack 3440771546    0 bytes  room 65535
   1.0800  a > b  ACK      seq 2209896924 ack 3440772167    0 bytes  room 64914
finished after 0.10 s
  11 packets: 0 lost, 0 doubled, 0 damaged, 0 found no room
  5100 bytes arrived, and all of them were right: 64 KB/s
```

`a` calls `b`, sends 100 bytes and gets 5,000 back. All of it is made by your program, on both sides.

## What you'll learn

- Why a connection needs **three** packets to begin
- A state machine with ten states, and how to keep it readable
- Windows: how the receiver protects itself
- An interface that's easy to test, because it does nothing by itself

## Step 1: hello

Both sides choose a number to begin with. Each of them has to tell the other one its number, and has to know that it was understood:

```text
a > b   SYN      my numbers begin
                 at 2209896822
b > a   SYN ACK  I've got it, and mine
                 begin at 3440767165
a > b   ACK      got it as well
```

The answer to `x` is always `x + 1`, "that's the next one I'm waiting for". SYN itself counts like one byte, and so does FIN at the end. That's a trick. This way they can be confirmed like data.

## Break it: with one packet less

Why isn't it enough if `a` says "open", and `b` begins at once?

```c
// naive.c - a server that needs only one packet to open a connection
#include <stdio.h>

int main(void) {
    static const char *arrives[] = { "OPEN", "transfer 100 to Kim", "CLOSE", "OPEN", "transfer 100 to Kim", "CLOSE" };
    int open = 0, paid = 0;
    for (int i = 0; i < 6; i++) {               /* the network has delivered everything twice */
        if (arrives[i][0] == 'O') open = 1;
        else if (arrives[i][0] == 'C') open = 0;
        else if (open) paid += 100;
    }
    printf("Kim got %d\n", paid);
}
```

```text
$ ./naive
Kim got 200
```

The network has delivered all three packets a second time, a minute later. For the server, that's a new connection like any other. It has no way to tell an old "open" from a fresh one.

With three packets, it does. `b` answers the old SYN with a **new** number. But `a` never wanted this connection, and refuses it. Only somebody who's there right now can confirm the number of today.

That's also why the first number is different each time. It comes from a clock and a secret:

```c
/* From RFC 6528: a clock, so that a new connection doesn't use the numbers of an old one, and a secret, so that
   nobody can work out where we are. */
static struct conn_setup setup(const struct stack *s, uint32_t remote, uint16_t remote_port, uint16_t local_port, uint64_t now) {
    uint32_t who[] = { s->address, remote, (uint32_t)local_port << 16 | remote_port };
    return (struct conn_setup){
        .local = s->address, .remote = remote, .local_port = local_port, .remote_port = remote_port,
        .first = (uint32_t)(hash(s->key, who, 3) + now / 4), .room = s->room, .mss = MOST_MSS,
    };
}
```

With the secret, nobody outside can work out where our numbers are. If they could, they could join in without seeing a single packet. In the nineties, that really was done.

## Step 2: a program that does nothing by itself

`tcp.c` doesn't know the time, and it can't send anything. It gets told what has happened, and can be asked what should go out:

```c
bool conn_input(struct conn *c, const struct segment *s, uint64_t now);
bool conn_output(struct conn *c, uint64_t now, struct segment *s, uint8_t *room);
void conn_timer(struct conn *c, uint64_t now);
```

So the same code runs in the simulation, in a test and, in the last lesson, against Linux. A test can play the other side line by line:

```c
    open_it();                                          /* we hang up first */
    conn_close(c);
    SAYS(1, 1, FIN | ACK, 0);
    IS("fin wait 1");
    hear(1, 2, ACK, "");
    IS("fin wait 2");
    hear(1, 2, ACK, "more");                            /* they may still talk */
    SAYS(2, 5, ACK, 0);
    hear(5, 2, FIN | ACK, "");
    IS("time wait");
    SAYS(2, 6, ACK, 0);
    hear(5, 2, FIN | ACK, "");                          /* our last answer was lost */
    SAYS(2, 6, ACK, 0);
    now = c->timer;
    conn_timer(c, now);
    IS("closed");
    CHECK_INT(c->ending, GOOD);
```

`shape.sh` from level 1 makes sure that it stays this way. If somebody calls `time` in the core, the test fails.

## Step 3: a segment comes in

```c
bool conn_input(struct conn *c, const struct segment *s, uint64_t now) {
    if (c->state == CLOSED) return (s->flags & RST) != 0;
    if (c->state == SYN_SENT) return first_answer(c, s, now);
    if (!fits(c, s)) {
        if (!(s->flags & RST)) c->answer = true;        /* perhaps our answer was lost */
        if (c->state == TIME_WAIT && (s->flags & FIN)) c->timer = now + WAIT;
        return true;
    }
    if (s->flags & RST) {
        if (c->state != TIME_WAIT) die(c, c->state == SYN_RECEIVED ? REFUSED : RESET);
        return true;
    }
    if (s->flags & SYN) {
        return true;
    }
    if (!(s->flags & ACK)) return true;
    if (c->state == SYN_RECEIVED) {
        if (s->ack != c->una + 1 || c->max == c->una) return false;
        c->una = c->nxt = c->max = s->ack;
        c->window = s->window;
        c->window_seq = s->seq;
        c->window_ack = s->ack;
        c->state = ESTABLISHED;
        if (c->finish) leave(c);
    }
    if (seq_before(c->max, s->ack)) {                   /* an answer to something that we never said */
        c->answer = true;
        return true;
    }
    if (seq_upto(c->una, s->ack)) take_ack(c, s, now);
    if (can_receive(c)) take_data(c, s, now);
    return true;
}
```

The order is important, and it's from the standard:

1. **Does it fit?** Does the segment lie where we're expecting something? If not, we answer "I'm waiting for that number". Perhaps our last answer was lost, and that's why they're sending it again.
2. **RST** ends everything at once.
3. **ACK**: what has arrived on the other side?
4. **Data**, and FIN at the end of it.

Each function changes only a little. `take_ack` moves the sending side forward, and `take_data` the receiving side. There's a state for the connection, but most of the code never asks for it. It works with the numbers. That keeps ten states from becoming a hundred special cases.

## Step 4: goodbye

A connection has two directions, and each one is closed by itself. `a` can say "that's all from me", and `b` may still send for hours. That's what you saw above. `a` sends its FIN together with the question, and then gets the answer.

```text
a: FIN      fin wait 1
b: ACK      close wait
a:          fin wait 2
b: FIN      last ack
a: ACK      time wait
b:          closed
```

`a` doesn't disappear after the last ACK, but waits for another minute. This ACK could get lost. Then `b` sends its FIN again, and somebody has to be there to answer. Old packets that are still on the way also die out in that time. You've certainly seen the message "address already in use" after restarting a server. That's where it comes from.

> [!NOTE]
> The side that closes first has to wait. For a server with many visitors, it matters who that is.

## Step 5: how much room is there?

Each segment says in `window` how much room its sender still has. Nobody may send more than that. `edge` is how far we've allowed the other side to go, and this promise is never taken back.

If a program reads slowly, the window becomes smaller and smaller. As soon as it has read 100 bytes, should we say "room for 100 again"? Then the other side would send 100 bytes, with 40 bytes of header, and that goes on forever. So we wait until it's worth it:

```c
/* The buffer may grow without telling the other side, until it's worth a packet of its own. Otherwise a slow
   reader would get its data in tiny pieces. */
static bool worth_telling(const struct conn *c) {
    uint32_t more = c->want + (c->in.room - c->in.size) - c->edge, half = c->in.room / 2;
    return !c->end && more >= (half < MOST_MSS ? half : MOST_MSS);
}
```

The sender does its share: a small piece only goes out when nothing else is on the way.

## Step 6: a computer with many connections

`stack.c` sorts the packets. A connection is known by **both** addresses and **both** ports. That's how one server on port 80 can talk to thousands. If there's nobody who fits, the answer is RST: "there's nothing here". That's what you see as "connection refused".

One rule is easily forgotten. Never answer a RST with a RST. Two computers would do that until the end of time.

## Step 7: and now with losses

`world.c` puts two computers and the network together. The clock jumps from one event to the next. Each side checks each byte that arrives, because it knows what has to come.

```text
$ pyrewire sim -l 5
stuck: nobody will ever say anything again after 0.04 s
  3 packets: 1 lost, 0 doubled, 0 damaged, 0 found no room
  0 bytes arrived, and all of them were right
```

One single packet was lost, and both sides wait for each other forever. The simulation knows it at once: no packet is on the way, and no clock is running.

## Practice

**1.** `a` and `b` call each other at the same moment, and the two SYNs pass each other. How many connections come of it?

:::hint
Look at `first_answer`. What happens with a SYN without an ACK?
:::

:::answer
One. Both go to "syn received" and say SYN again, this time with an ACK. Then both know everything. It's rare, but the standard requires it, and `test_open` checks it.
:::

**2.** Why does `find` compare all four numbers, and not only the ports?

:::answer
Two visitors can have the same port by chance, but from different addresses. If you only compared the ports, one would get the data of the other.
:::

**3.** `find` goes through 256 places for each packet. When does that become a problem, and what would you do?

:::answer
With 256 it's hardly noticeable. With 100,000, each packet would take a tenth of a millisecond or more. Then you need a hash table with a secret key, as in [F1.3](/tracks/c-full-scale/f1-3-conversations). `hash` is already here.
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
add_library(core STATIC core/hash.c core/ring.c core/stack.c core/tcp.c core/wire.c)
target_include_directories(core PUBLIC core)

# A world for it, in which nothing happens by chance.
add_library(sim STATIC sim/net.c sim/world.c)
target_include_directories(sim PUBLIC sim)
target_link_libraries(sim PUBLIC core)

add_executable(pyrewire app/main.c)
target_link_libraries(pyrewire PRIVATE sim)

enable_testing()
set(TESTS wire tcp world)
foreach(name ${TESTS})
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE sim)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
if(NOT SANITIZE)                                        # the sanitizers add calls of their own
  add_test(NAME shape COMMAND sh ${CMAKE_SOURCE_DIR}/tests/shape.sh $<TARGET_FILE:core>)
endif()
```
:::

:::solution core/hash.h and core/hash.c
```c
// hash.h - SipHash-2-4: numbers that nobody can predict without the key
#ifndef HASH_H
#define HASH_H
#include <stddef.h>
#include <stdint.h>

uint64_t hash(const uint64_t key[2], const uint32_t *words, size_t count);

#endif
```

```c
// hash.c - SipHash-2-4, for input made of whole words of 32 bits
#include "hash.h"

static uint64_t turn(uint64_t x, int bits) { return x << bits | x >> (64 - bits); }

static void rounds(uint64_t v[4], int n) {
    while (n-- > 0) {
        v[0] += v[1], v[1] = turn(v[1], 13) ^ v[0], v[0] = turn(v[0], 32);
        v[2] += v[3], v[3] = turn(v[3], 16) ^ v[2];
        v[0] += v[3], v[3] = turn(v[3], 21) ^ v[0];
        v[2] += v[1], v[1] = turn(v[1], 17) ^ v[2], v[2] = turn(v[2], 32);
    }
}

static void mix(uint64_t v[4], uint64_t m) {
    v[3] ^= m;
    rounds(v, 2);
    v[0] ^= m;
}

uint64_t hash(const uint64_t key[2], const uint32_t *words, size_t count) {
    uint64_t v[4] = { key[0] ^ 0x736f6d6570736575, key[1] ^ 0x646f72616e646f6d, key[0] ^ 0x6c7967656e657261, key[1] ^ 0x7465646279746573 };
    size_t i = 0;
    for (; i + 2 <= count; i += 2) mix(v, words[i] | (uint64_t)words[i + 1] << 32);
    mix(v, (uint64_t)(count * 4 & 0xff) << 56 | (i < count ? words[i] : 0));
    v[2] ^= 0xff;
    rounds(v, 4);
    return v[0] ^ v[1] ^ v[2] ^ v[3];
}
```
:::

:::solution core/ring.h and core/ring.c
```c
// ring.h - bytes that wait: written at the end, taken from the front
#ifndef RING_H
#define RING_H
#include <stdint.h>

struct ring {
    uint8_t *data;
    uint32_t room, start, size;
};

/* Writes behind the first `offset` bytes, without counting it yet. offset + n must not be more than the room. */
void ring_put(struct ring *r, uint32_t offset, const uint8_t *data, uint32_t n);
void ring_get(const struct ring *r, uint32_t offset, uint8_t *out, uint32_t n);
void ring_drop(struct ring *r, uint32_t n);

#endif
```

```c
// ring.c - bytes that wait
#include "ring.h"
#include <string.h>

void ring_put(struct ring *r, uint32_t offset, const uint8_t *data, uint32_t n) {
    uint32_t at = (r->start + offset) % r->room, first = n < r->room - at ? n : r->room - at;
    if (first > 0) memcpy(r->data + at, data, first);
    if (n > first) memcpy(r->data, data + first, n - first);
}

void ring_get(const struct ring *r, uint32_t offset, uint8_t *out, uint32_t n) {
    uint32_t at = (r->start + offset) % r->room, first = n < r->room - at ? n : r->room - at;
    if (first > 0) memcpy(out, r->data + at, first);
    if (n > first) memcpy(out + first, r->data, n - first);
}

void ring_drop(struct ring *r, uint32_t n) {
    r->start = (r->start + n) % r->room;
    r->size -= n;
}
```
:::

:::solution core/stack.h and core/stack.c
```c
// stack.h - one computer: an address, and all of its connections
#ifndef STACK_H
#define STACK_H
#include "tcp.h"

enum { MOST_CONNS = 256, REPLIES = 16 };

struct stack {
    uint32_t address;
    uint16_t port;                              /* takes visitors here; 0: none */
    uint32_t room;                              /* the buffers of each connection */
    uint64_t key[2];                            /* secret, and different each time */
    struct conn *conns[MOST_CONNS];
    bool taken[MOST_CONNS];                     /* the program knows about it */
    int next;                                   /* so that everybody gets a turn */
    struct segment replies[REPLIES];            /* answers that belong to no connection */
    int nreplies;
    unsigned damaged, strangers;                /* packets that were thrown away */
};

/* The key has to be random, or strangers can guess the sequence numbers. */
void stack_init(struct stack *s, uint32_t address, uint16_t port, uint32_t room, const uint64_t key[2]);
void stack_free(struct stack *s);

/* For the program */
struct conn *stack_connect(struct stack *s, uint32_t address, uint16_t port, uint16_t own_port, uint64_t now);
struct conn *stack_accept(struct stack *s);             /* a visitor that's new, or NULL */
void stack_release(struct stack *s, struct conn *c);    /* the program is done with it; it disappears once it's closed */

/* For the network */
void stack_input(struct stack *s, const uint8_t *packet, size_t size, uint64_t now);
size_t stack_output(struct stack *s, uint64_t now, uint8_t *packet);    /* 0: nothing to send right now */
uint64_t stack_next(const struct stack *s);             /* when stack_timer has to be called; 0: never */
void stack_timer(struct stack *s, uint64_t now);

#endif
```

```c
// stack.c - finds out which connection a packet belongs to
#include "stack.h"
#include "hash.h"
#include <string.h>

void stack_init(struct stack *s, uint32_t address, uint16_t port, uint32_t room, const uint64_t key[2]) {
    *s = (struct stack){ .address = address, .port = port, .room = room, .key = { key[0], key[1] } };
}

void stack_free(struct stack *s) {
    for (int i = 0; i < MOST_CONNS; i++) conn_free(s->conns[i]);
}

static struct conn **find(struct stack *s, uint32_t remote, uint16_t remote_port, uint16_t local_port) {
    for (int i = 0; i < MOST_CONNS; i++) {
        struct conn *c = s->conns[i];
        if (c && c->remote == remote && c->remote_port == remote_port && c->local_port == local_port) return &s->conns[i];
    }
    return NULL;
}

static struct conn **find_free(struct stack *s) {
    for (int i = 0; i < MOST_CONNS; i++)
        if (!s->conns[i]) return &s->conns[i];
    return NULL;
}

/* Forgets connections that are over and that nobody holds. */
static void clean(struct stack *s) {
    for (int i = 0; i < MOST_CONNS; i++) {
        if (!s->conns[i] || s->conns[i]->state != CLOSED || s->taken[i]) continue;
        conn_free(s->conns[i]);
        s->conns[i] = NULL;
    }
}

/* From RFC 6528: a clock, so that a new connection doesn't use the numbers of an old one, and a secret, so that
   nobody can work out where we are. */
static struct conn_setup setup(const struct stack *s, uint32_t remote, uint16_t remote_port, uint16_t local_port, uint64_t now) {
    uint32_t who[] = { s->address, remote, (uint32_t)local_port << 16 | remote_port };
    return (struct conn_setup){
        .local = s->address, .remote = remote, .local_port = local_port, .remote_port = remote_port,
        .first = (uint32_t)(hash(s->key, who, 3) + now / 4), .room = s->room, .mss = MOST_MSS,
    };
}

struct conn *stack_connect(struct stack *s, uint32_t address, uint16_t port, uint16_t own_port, uint64_t now) {
    clean(s);
    struct conn **place = find_free(s);
    if (!place || find(s, address, port, own_port)) return NULL;
    struct conn_setup setup_ = setup(s, address, port, own_port, now);
    *place = conn_connect(&setup_);
    s->taken[place - s->conns] = true;
    return *place;
}

struct conn *stack_accept(struct stack *s) {
    for (int i = 0; i < MOST_CONNS; i++) {
        struct conn *c = s->conns[i];
        if (!c || s->taken[i] || c->state == SYN_RECEIVED || c->state == CLOSED || c->local_port != s->port || c->finish) continue;
        s->taken[i] = true;
        return c;
    }
    return NULL;
}

void stack_release(struct stack *s, struct conn *c) {
    for (int i = 0; i < MOST_CONNS; i++)
        if (s->conns[i] == c) s->taken[i] = false;
    conn_close(c);
    clean(s);
}

static void reply(struct stack *s, const struct segment *r) {
    if (s->nreplies < REPLIES) s->replies[s->nreplies++] = *r;
}

static struct segment turned_around(const struct segment *g, uint32_t seq, uint32_t ack, unsigned flags) {
    return (struct segment){ .from = g->to, .to = g->from, .from_port = g->to_port, .to_port = g->from_port, .seq = seq, .ack = ack, .flags = flags };
}

/* "There's nothing here." It has to look as if it came from the connection that the other side has in mind. */
static void refuse(struct stack *s, const struct segment *g) {
    if (g->flags & RST) return;                         /* or two computers would do this forever */
    struct segment r = g->flags & ACK ? turned_around(g, g->ack, 0, RST) : turned_around(g, 0, g->seq + segment_length(g), RST | ACK);
    s->strangers++;
    reply(s, &r);
}

/* A packet for our port that belongs to no connection. true if it does now. */
static bool visitor(struct stack *s, const struct segment *g, uint64_t now) {
    unsigned kind = g->flags & (SYN | ACK | RST);
    struct conn **place = find_free(s);
    struct conn_setup setup_ = setup(s, g->from, g->from_port, g->to_port, now);
    if (kind != SYN) return false;
    if (!place) return true;                            /* no answer: they'll ask again */
    *place = conn_answer(&setup_, g);
    return true;
}

void stack_input(struct stack *s, const uint8_t *packet, size_t size, uint64_t now) {
    struct segment g;
    if (!wire_read(packet, size, &g)) {
        s->damaged++;
        return;
    }
    if (g.to != s->address) return;
    struct conn **place = find(s, g.from, g.from_port, g.to_port);
    if (place) {
        if (!conn_input(*place, &g, now)) refuse(s, &g);
        clean(s);
    } else if (s->port == 0 || g.to_port != s->port || !visitor(s, &g, now)) {
        refuse(s, &g);
    }
}

size_t stack_output(struct stack *s, uint64_t now, uint8_t *packet) {
    if (s->nreplies > 0) {
        size_t n = wire_write(&s->replies[0], packet);
        memmove(&s->replies[0], &s->replies[1], (size_t)--s->nreplies * sizeof s->replies[0]);
        return n;
    }
    for (int i = 0; i < MOST_CONNS; i++) {
        int at = (s->next + i) % MOST_CONNS;
        struct segment g;
        if (!s->conns[at] || !conn_output(s->conns[at], now, &g, packet + HEADERS)) continue;
        s->next = at + 1;
        return wire_write(&g, packet);
    }
    return 0;
}

uint64_t stack_next(const struct stack *s) {
    uint64_t next = 0;
    for (int i = 0; i < MOST_CONNS; i++)
        if (s->conns[i] && s->conns[i]->timer > 0 && (next == 0 || s->conns[i]->timer < next)) next = s->conns[i]->timer;
    return next;
}

void stack_timer(struct stack *s, uint64_t now) {
    for (int i = 0; i < MOST_CONNS; i++)
        if (s->conns[i]) conn_timer(s->conns[i], now);
    clean(s);
}
```
:::

:::solution core/tcp.h and core/tcp.c
```c
// tcp.h - one end of one connection
#ifndef TCP_H
#define TCP_H
#include "ring.h"
#include "seq.h"
#include "wire.h"

/* All times are microseconds. Where they begin doesn't matter, but 0 means "never". */
enum { SECOND = 1000000 };

enum state { CLOSED, SYN_SENT, SYN_RECEIVED, ESTABLISHED, FIN_WAIT_1, FIN_WAIT_2, CLOSING, TIME_WAIT, CLOSE_WAIT, LAST_ACK };
enum ending { STILL_OPEN, GOOD, REFUSED, RESET, NO_ANSWER };

struct conn {
    enum state state;
    enum ending ending;
    uint32_t local, remote;
    uint16_t local_port, remote_port;
    uint32_t mss;                       /* the largest piece of data that the other side takes */

    /* Sending. una <= nxt <= max. What's before una has arrived. */
    uint32_t una, nxt, max;             /* oldest one without an answer, next one to send, end of all that was ever sent */
    uint32_t window;                    /* how much the other side has room for, from una on */
    uint32_t window_seq, window_ack;    /* the segment that said so */
    struct ring out;                    /* begins at una */
    bool finish, finished;              /* a FIN has to follow the data; it has arrived */
    bool abort;

    /* Receiving */
    uint32_t want;                      /* the next byte we're waiting for */
    uint32_t edge;                      /* the other side may send up to here */
    struct ring in;                     /* ends at want */
    bool end;                           /* there's no more after `want` */
    bool answer;                        /* the other side has to hear from us */

    uint64_t timer;

};

struct conn_setup {
    uint32_t local, remote;
    uint16_t local_port, remote_port;
    uint32_t first;                     /* the first sequence number; nobody should be able to guess it */
    uint32_t room;                      /* for each direction, at most 65535 */
    uint16_t mss;
};

/* Both return NULL if there's no memory. The second one is the answer to a SYN. */
struct conn *conn_connect(const struct conn_setup *s);
struct conn *conn_answer(const struct conn_setup *s, const struct segment *syn);
void conn_free(struct conn *c);

/* For the program. Both say how many bytes they took or gave. */
uint32_t conn_write(struct conn *c, const uint8_t *data, uint32_t n);
uint32_t conn_read(struct conn *c, uint8_t *out, uint32_t n);
bool conn_at_end(const struct conn *c);         /* the other side has said everything, and it's been read */
void conn_close(struct conn *c);                /* no more from us */
void conn_abort(struct conn *c);                /* no more at all */

/* For the network. conn_input returns false if the sender should get a RST. conn_output has to be called until it
   returns false; it needs room for PACKET - HEADERS bytes. conn_timer has to be called when c->timer is over. */
bool conn_input(struct conn *c, const struct segment *s, uint64_t now);
bool conn_output(struct conn *c, uint64_t now, struct segment *s, uint8_t *room);
void conn_timer(struct conn *c, uint64_t now);

const char *state_name(enum state s);
const char *ending_text(enum ending e);

#endif
```

```c
// tcp.c - one end of one connection
#include "tcp.h"
#include <stdlib.h>
#include <string.h>

enum { WAIT = 60 * SECOND };                /* how long the network may still hold old packets */

const char *state_name(enum state s) {
    static const char *names[] = { "closed", "syn sent", "syn received", "established", "fin wait 1", "fin wait 2", "closing",
                                   "time wait", "close wait", "last ack" };
    return names[s];
}

const char *ending_text(enum ending e) {
    static const char *texts[] = { "still open", "closed properly", "refused", "reset", "no answer any more" };
    return texts[e];
}

static struct conn *conn_new(const struct conn_setup *s) {
    struct conn *c = calloc(1, sizeof *c);
    if (!c) return NULL;
    c->local = s->local, c->local_port = s->local_port;
    c->remote = s->remote, c->remote_port = s->remote_port;
    c->mss = s->mss;
    c->una = c->nxt = c->max = s->first;
    c->in = (struct ring){ .data = malloc(s->room), .room = s->room };
    c->out = (struct ring){ .data = malloc(s->room), .room = s->room };
    if (c->in.data && c->out.data) return c;
    conn_free(c);
    return NULL;
}

void conn_free(struct conn *c) {
    if (!c) return;
    free(c->in.data);
    free(c->out.data);
    free(c);
}

/* What a SYN tells us about the other side */
static void meet(struct conn *c, const struct segment *s) {
    uint32_t most = s->mss > 0 ? s->mss : 536;          /* the standard's value for those who say nothing */
    if (most < 64) most = 64;                           /* nobody honest wants that, and it would cost us a lot */
    if (most < c->mss) c->mss = most;
    c->want = c->edge = s->seq + 1;
    c->window = s->window;
    c->window_seq = s->seq;
    c->window_ack = c->una;
}

struct conn *conn_connect(const struct conn_setup *s) {
    struct conn *c = conn_new(s);
    if (c) c->state = SYN_SENT;
    return c;
}

struct conn *conn_answer(const struct conn_setup *s, const struct segment *syn) {
    struct conn *c = conn_new(s);
    if (!c) return NULL;
    c->state = SYN_RECEIVED;
    meet(c, syn);
    return c;
}

static void die(struct conn *c, enum ending e) {
    c->state = CLOSED;
    c->ending = e;
    c->timer = 0;
}

static bool can_send(const struct conn *c) {
    return c->state == ESTABLISHED || c->state == CLOSE_WAIT || c->state == FIN_WAIT_1 || c->state == CLOSING || c->state == LAST_ACK;
}

static bool can_receive(const struct conn *c) { return c->state == ESTABLISHED || c->state == FIN_WAIT_1 || c->state == FIN_WAIT_2; }

/* The buffer may grow without telling the other side, until it's worth a packet of its own. Otherwise a slow
   reader would get its data in tiny pieces. */
static bool worth_telling(const struct conn *c) {
    uint32_t more = c->want + (c->in.room - c->in.size) - c->edge, half = c->in.room / 2;
    return !c->end && more >= (half < MOST_MSS ? half : MOST_MSS);
}

/* ---- for the program ---- */

uint32_t conn_write(struct conn *c, const uint8_t *data, uint32_t n) {
    if (c->finish || c->state == CLOSED) return 0;
    if (n > c->out.room - c->out.size) n = c->out.room - c->out.size;
    ring_put(&c->out, c->out.size, data, n);
    c->out.size += n;
    return n;
}

uint32_t conn_read(struct conn *c, uint8_t *out, uint32_t n) {
    if (n > c->in.size) n = c->in.size;
    ring_get(&c->in, 0, out, n);
    ring_drop(&c->in, n);
    if (n > 0 && can_receive(c) && worth_telling(c)) c->answer = true;
    return n;
}

bool conn_at_end(const struct conn *c) { return c->in.size == 0 && (c->end || c->state == CLOSED); }

static void leave(struct conn *c) {
    if (c->state == ESTABLISHED) c->state = FIN_WAIT_1;
    else if (c->state == CLOSE_WAIT) c->state = LAST_ACK;
}

void conn_close(struct conn *c) {
    if (!c->finish) leave(c);
    c->finish = true;
}

void conn_abort(struct conn *c) {
    if (c->state != CLOSED && c->state != TIME_WAIT) c->abort = true;
}

/* ---- segments that come in ---- */

/* What the other side has got. */
static void take_ack(struct conn *c, const struct segment *s, uint64_t now) {
    if (seq_before(c->una, s->ack)) {
        uint32_t n = s->ack - c->una, bytes = n < c->out.size ? n : c->out.size;
        ring_drop(&c->out, bytes);
        c->una = s->ack;
        c->nxt = seq_later(c->nxt, c->una);
        if (n > bytes) c->finished = true;
    }
    /* Segments overtake each other. Only a newer one may change the window. */
    if (seq_before(c->window_seq, s->seq) || (c->window_seq == s->seq && seq_upto(c->window_ack, s->ack))) {
        c->window = s->window;
        c->window_seq = s->seq;
        c->window_ack = s->ack;
    }
    (void)now;
    if (!c->finished) return;
    if (c->state == FIN_WAIT_1) c->state = FIN_WAIT_2;
    else if (c->state == LAST_ACK) die(c, GOOD);
    else if (c->state == CLOSING) {
        c->state = TIME_WAIT;
        c->timer = now + WAIT;
    }
}

/* A byte that asks for room is taken as soon as there is some, even if we haven't told the other side yet. Then
   `want` overtakes the old promise. */
static void want_from(struct conn *c, uint32_t seq) {
    c->want = seq;
    c->edge = seq_later(c->edge, seq);
}

/* Everything before `want` is there, so the other side's FIN is what comes next. */
static void take_end(struct conn *c, uint64_t now) {
    want_from(c, c->want + 1);
    c->end = true;
    if (c->state == ESTABLISHED) c->state = CLOSE_WAIT;
    else if (c->state == FIN_WAIT_1) c->state = CLOSING;
    else if (c->state == FIN_WAIT_2) {
        c->state = TIME_WAIT;
        c->timer = now + WAIT;
    }
}

static void take_data(struct conn *c, const struct segment *s, uint64_t now) {
    uint32_t from = s->seq, to = s->seq + (uint32_t)s->size, last = c->want + (c->in.room - c->in.size);
    const uint8_t *data = s->data;
    bool fin = (s->flags & FIN) != 0;
    if (segment_length(s) == 0) return;
    c->answer = true;
    if (seq_before(from, c->want)) {                    /* cut off what we have, and what we have no room for */
        uint32_t old = c->want - from;
        if (old > s->size) old = (uint32_t)s->size;
        data += old;
        from += old;
    }
    if (seq_before(last, to)) {
        if (!seq_before(from, last)) return;
        to = last;
        fin = false;
    }
    if (from != c->want) return;                        /* too early: it'll have to come again */
    ring_put(&c->in, c->in.size, data, to - from);
    c->in.size += to - from;
    want_from(c, to);
    if (fin) take_end(c, now);
}

/* While we wait for the answer to our SYN */
static bool first_answer(struct conn *c, const struct segment *s, uint64_t now) {
    bool ack = (s->flags & ACK) != 0, good = ack && s->ack == c->una + 1 && c->max == c->una + 1;
    if (ack && !good) return (s->flags & RST) != 0;     /* that's for an older connection */
    if (s->flags & RST) {
        if (good) die(c, REFUSED);
        return true;
    }
    if (!(s->flags & SYN)) return true;
    meet(c, s);
    c->state = SYN_RECEIVED;                            /* both began at the same time: say SYN again, with an ACK */
    if (!good) {
        c->nxt = c->una;
        return true;
    }
    c->una = c->nxt = c->max = s->ack;
    c->window_ack = s->ack;
    (void)now;
    c->state = ESTABLISHED;
    c->answer = true;
    if (c->finish) leave(c);
    return true;
}

/* Can this segment belong to what we expect? The window counts as at least 1, or two sides without room could
   never hear each other again. */
static bool fits(const struct conn *c, const struct segment *s) {
    uint32_t room = c->edge - c->want, end = s->seq + segment_length(s);
    return seq_upto(c->want, end) && seq_upto(s->seq, c->want + (room > 0 ? room : 1)) && (end != c->want || s->seq == end);
}

bool conn_input(struct conn *c, const struct segment *s, uint64_t now) {
    if (c->state == CLOSED) return (s->flags & RST) != 0;
    if (c->state == SYN_SENT) return first_answer(c, s, now);
    if (!fits(c, s)) {
        if (!(s->flags & RST)) c->answer = true;        /* perhaps our answer was lost */
        if (c->state == TIME_WAIT && (s->flags & FIN)) c->timer = now + WAIT;
        return true;
    }
    if (s->flags & RST) {
        if (c->state != TIME_WAIT) die(c, c->state == SYN_RECEIVED ? REFUSED : RESET);
        return true;
    }
    if (s->flags & SYN) {
        return true;
    }
    if (!(s->flags & ACK)) return true;
    if (c->state == SYN_RECEIVED) {
        if (s->ack != c->una + 1 || c->max == c->una) return false;
        c->una = c->nxt = c->max = s->ack;
        c->window = s->window;
        c->window_seq = s->seq;
        c->window_ack = s->ack;
        c->state = ESTABLISHED;
        if (c->finish) leave(c);
    }
    if (seq_before(c->max, s->ack)) {                   /* an answer to something that we never said */
        c->answer = true;
        return true;
    }
    if (seq_upto(c->una, s->ack)) take_ack(c, s, now);
    if (can_receive(c)) take_data(c, s, now);
    return true;
}

void conn_timer(struct conn *c, uint64_t now) {
    if (c->timer == 0 || now < c->timer) return;
    if (c->state == TIME_WAIT) {
        die(c, GOOD);
        return;
    }
}

/* ---- segments that go out ---- */

static void prepare(struct conn *c, struct segment *s, uint32_t seq, unsigned flags) {
    if (worth_telling(c)) c->edge = c->want + (c->in.room - c->in.size);
    *s = (struct segment){
        .from = c->local, .to = c->remote, .from_port = c->local_port, .to_port = c->remote_port,
        .seq = seq, .ack = flags & ACK ? c->want : 0, .flags = flags,
        .window = (uint16_t)(c->edge - c->want),
    };
    if (flags & ACK) c->answer = false;
}

/* Sends n bytes from `seq` on, and the FIN if it follows. */
static void send_piece(struct conn *c, struct segment *s, uint8_t *room, uint32_t seq, uint32_t n, uint64_t now) {
    uint32_t at = seq - c->una;
    bool last = at + n == c->out.size;
    prepare(c, s, seq, ACK | (last && n > 0 ? PSH : 0u) | (last && c->finish ? FIN : 0u));
    ring_get(&c->out, at, room, n);
    s->data = room;
    s->size = n;
    uint32_t end = seq + segment_length(s);
    (void)now;
    c->nxt = seq_later(c->nxt, end);
    c->max = seq_later(c->max, end);
}

static bool send_syn(struct conn *c, uint64_t now, struct segment *s) {
    if (c->nxt != c->una) return false;
    prepare(c, s, c->una, c->state == SYN_SENT ? SYN : SYN | ACK);
    s->mss = MOST_MSS;
    (void)now;
    c->nxt = c->max = c->una + 1;
    return true;
}

/* How many new bytes may go out now? */
static uint32_t allowed(const struct conn *c, uint32_t waiting) {
    uint32_t most = c->window, on_the_way = c->nxt - c->una;
    uint32_t n = most > on_the_way ? most - on_the_way : 0;
    if (n > waiting) n = waiting;
    if (n > c->mss) n = c->mss;
    /* A small piece only goes out when nothing else is on the way. Otherwise it waits, and grows. */
    if (n < c->mss && on_the_way > 0 && !(n == waiting && c->finish)) n = 0;
    return n;
}

bool conn_output(struct conn *c, uint64_t now, struct segment *s, uint8_t *room) {
    if (c->state == CLOSED) return false;
    if (c->abort) {
        prepare(c, s, c->max, c->state == SYN_SENT ? RST : RST | ACK);
        die(c, RESET);
        return true;
    }
    if (c->state == SYN_SENT) return send_syn(c, now, s);
    if (c->state == SYN_RECEIVED && send_syn(c, now, s)) return true;
    if (can_send(c) && !c->finished) {
        uint32_t sent = c->nxt - c->una, waiting = sent < c->out.size ? c->out.size - sent : 0, n = allowed(c, waiting);
        if (n > 0 || (c->finish && waiting == 0 && sent == c->out.size)) {
            send_piece(c, s, room, c->nxt, n, now);
            return true;
        }
    }
    if (!c->answer) return false;
    prepare(c, s, c->max, ACK);
    return true;
}
```
:::

:::solution sim/world.h and sim/world.c
```c
// world.h - two computers, a network between them, and a clock that jumps from one event to the next
#ifndef WORLD_H
#define WORLD_H
#include "net.h"
#include "stack.h"

enum { TALKS = 64 };
enum result { FINISHED, STUCK, WRONG_DATA, TOO_SLOW, CUT_OFF, BROKEN_PROMISE };

struct plan {
    struct road road;
    uint64_t seed;
    int talks;                          /* connections at the same time */
    uint32_t up, down;                  /* bytes from a to b, and from b to a */
    uint32_t room;                      /* the buffers of each connection */
    uint32_t sips;                      /* a only reads so many bytes every 10 ms; 0: everything at once */
    uint64_t patience;                  /* give up after so much time */
};

struct talk {
    struct conn *ends[2];
    uint32_t written[2], read[2];
    uint64_t finished;                  /* when both had everything */
};

struct world {
    struct plan plan;
    struct net net;
    struct stack sides[2];              /* a and b */
    struct talk talks[TALKS];
    uint64_t now, sip;
    const char *problem;
};

/* The caller may set net.trace and net.capture in between. */
void world_open(struct world *w, const struct plan *p);
enum result world_run(struct world *w);
void world_close(struct world *w);
const char *result_text(enum result r);

#endif
```

```c
// world.c - two computers, a network between them, and a clock
#include "world.h"
#include <string.h>

enum { A = 0x0a000001, B = 0x0a000002, PORT = 80, FIRST_PORT = 40000, SIP_EVERY = 10000 };

const char *result_text(enum result r) {
    static const char *texts[] = { "finished", "stuck: nobody will ever say anything again", "WRONG DATA ARRIVED", "not finished in time",
                                   "a connection was cut off", "a promise was broken" };
    return texts[r];
}

void world_open(struct world *w, const struct plan *p) {
    memset(w->talks, 0, sizeof w->talks);
    w->plan = *p;
    w->now = SECOND;
    w->sip = 0;
    w->problem = NULL;
    uint64_t random = p->seed ^ 0x5eed, key[2] = { net_random(&random), net_random(&random) };
    net_init(&w->net, p->road, p->seed);
    stack_init(&w->sides[0], A, 0, p->room, key);
    stack_init(&w->sides[1], B, PORT, p->room, key);
    for (int i = 0; i < p->talks; i++) w->talks[i].ends[0] = stack_connect(&w->sides[0], B, PORT, (uint16_t)(FIRST_PORT + i), w->now);
}

void world_close(struct world *w) {
    stack_free(&w->sides[0]);
    stack_free(&w->sides[1]);
}

/* Which byte belongs at this place? So both sides know what has to arrive, without having it in memory. */
static uint8_t expected(int talk, int from, uint32_t at) { return (uint8_t)((at * 0x9e3779b1u >> 24) + (uint32_t)(talk * 7 + from)); }

/* What the program at one end does: say everything, hang up, and check what it hears. */
static bool use(struct world *w, int talk, int side) {
    struct talk *t = &w->talks[talk];
    struct conn *c = t->ends[side];
    uint32_t all = side == 0 ? w->plan.up : w->plan.down, *written = &t->written[side], *read = &t->read[side], n;
    uint8_t piece[4096];
    while (*written < all) {
        n = all - *written < sizeof piece ? all - *written : (uint32_t)sizeof piece;
        for (uint32_t i = 0; i < n; i++) piece[i] = expected(talk, side, *written + i);
        uint32_t took = conn_write(c, piece, n);
        *written += took;
        if (took < n) break;
    }
    if (*written == all) conn_close(c);

    uint32_t most = UINT32_MAX;
    if (side == 0 && w->plan.sips > 0) most = w->now >= w->sip ? w->plan.sips : 0;
    while (most > 0 && (n = conn_read(c, piece, most < sizeof piece ? most : (uint32_t)sizeof piece)) > 0) {
        for (uint32_t i = 0; i < n; i++)
            if (piece[i] != expected(talk, side == 0, *read + i)) return false;
        *read += n;
        most -= n;
    }
    return *read <= (side == 0 ? w->plan.down : w->plan.up);
}

/* STUCK means: go on. */
static enum result look(struct world *w) {
    bool all = true;
    for (int i = 0; i < w->plan.talks; i++) {
        struct talk *t = &w->talks[i];
        for (int side = 0; side < 2; side++) {
            struct conn *c = t->ends[side];
            if (!c) {
                all = false;
                continue;
            }
            if (!use(w, i, side)) return WRONG_DATA;
            if (c->state == CLOSED && c->ending != GOOD) {
                w->problem = ending_text(c->ending);
                return CUT_OFF;
            }
            if (c->state != CLOSED && c->state != TIME_WAIT) all = false;
            if (conn_at_end(c) && t->read[side] != (side == 0 ? w->plan.down : w->plan.up)) return WRONG_DATA;
        }
        if (t->finished == 0 && t->read[0] == w->plan.down && t->read[1] == w->plan.up) t->finished = w->now;
        if (t->finished == 0) all = false;
    }
    if (w->plan.sips > 0 && w->now >= w->sip) w->sip = w->now + SIP_EVERY;
    return all ? FINISHED : STUCK;
}

static void greet(struct world *w) {
    for (struct conn *c; (c = stack_accept(&w->sides[1]));) w->talks[c->remote_port - FIRST_PORT].ends[1] = c;
}

static uint64_t sooner(uint64_t a, uint64_t b) { return a == 0 || (b != 0 && b < a) ? b : a; }

enum result world_run(struct world *w) {
    for (;;) {
        greet(w);
        enum result r = look(w);
        for (int side = 0; side < 2; side++) {
            uint8_t packet[PACKET];
            for (size_t n; (n = stack_output(&w->sides[side], w->now, packet)) > 0;) net_send(&w->net, 1 - side, packet, n, w->now);
        }
        if (r != STUCK) return r;

        uint64_t next = sooner(net_next(&w->net), sooner(stack_next(&w->sides[0]), stack_next(&w->sides[1])));
        if (w->plan.sips > 0 && next != 0) next = sooner(next, w->sip);
        if (next == 0) return STUCK;
        if (next > w->plan.patience) return TOO_SLOW;
        if (next > w->now) w->now = next;
        stack_timer(&w->sides[0], w->now);
        stack_timer(&w->sides[1], w->now);
        struct packet p;                                /* only one, so that there's an answer to each */
        if (net_take(&w->net, w->now, &p)) stack_input(&w->sides[p.to], p.bytes, p.size, w->now);
    }
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of pyrewire
#define _POSIX_C_SOURCE 200809L
#include "net.h"
#include "world.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int usage(void) {
    fprintf(stderr, "usage: pyrewire sim [options]       two computers and a bad network\n"
                    "  -s SEED     other accidents\n"
                    "  -n BYTES    how much b sends to a      -u BYTES  and a to b\n"
                    "  -c COUNT    connections at the same time\n"
                    "  -l, -d, -x PERCENT   packets that are lost, doubled, damaged\n"
                    "  -D MS       the way takes so long      -j MS     and some take up to so much longer\n"
                    "  -b KB       the narrow part takes so much each second, and in front of it\n"
                    "  -q KB       so much may wait\n"
                    "  -r BYTES    a only reads so much every 10 ms\n"
                    "  -t          shows every packet         -w FILE   writes a file for Wireshark\n"
                    );
    return 2;
}

static int permille(const char *percent) { return (int)(atof(percent) * 10 + 0.5); }

static bool open_capture(struct net *n, const char *name) {
    if (!name) return true;
    n->capture = fopen(name, "wb");
    if (n->capture) capture_begin(n->capture);
    else fprintf(stderr, "pyrewire: %s: %s\n", name, strerror(errno));
    return n->capture != NULL;
}

static int simulate(const struct plan *p, bool trace, const char *file) {
    static struct world w;
    world_open(&w, p);
    if (trace) w.net.trace = stdout;
    if (!open_capture(&w.net, file)) return 1;
    enum result r = world_run(&w);
    if (w.net.capture && fclose(w.net.capture) != 0) return 1;

    double seconds = (double)(w.now - SECOND) / 1e6;
    printf("%s after %.2f s%s%s\n", result_text(r), seconds, w.problem ? ": " : "", w.problem ? w.problem : "");
    printf("  %u packets: %u lost, %u doubled, %u damaged, %u found no room\n", w.net.sent, w.net.lost, w.net.doubled, w.net.damaged, w.net.crowded);
    uint64_t bytes = 0, first = UINT64_MAX, last = 0;
    for (int i = 0; i < p->talks; i++) {
        const struct talk *t = &w.talks[i];
        bytes += t->read[0] + t->read[1];
        if (t->finished > 0 && t->finished < first) first = t->finished;
        if (t->finished > last) last = t->finished;
    }
    printf("  %llu bytes arrived, and all of them were right", (unsigned long long)bytes);
    if (last > 0) printf(": %.0f KB/s", (double)bytes / 1e3 / ((double)(last - SECOND) / 1e6));
    printf("\n");
    if (last > 0 && p->talks > 1) printf("  the first of %d connections was done after %.2f s, the last one after %.2f s\n", p->talks, (double)(first - SECOND) / 1e6, (double)(last - SECOND) / 1e6);
    world_close(&w);
    return r == FINISHED ? 0 : 1;
}
int main(int argc, char **argv) {
    struct plan p = { .road = { .delay = 20000, .queue = 64000 }, .seed = 1, .talks = 1, .up = 100, .down = 100000, .room = 65535, .patience = 3600 * (uint64_t)SECOND };
    const char *file = NULL, *command = argc > 1 ? argv[1] : "";
    bool trace = false;
    optind = 2;
    for (int o; argc > 1 && (o = getopt(argc, argv, "s:n:u:c:l:d:x:D:j:b:q:r:tw:N:")) != -1;) {
        unsigned long number = optarg ? strtoul(optarg, NULL, 10) : 0;
        switch (o) {
        case 's': p.seed = number; break;
        case 'n': p.down = (uint32_t)number; break;
        case 'u': p.up = (uint32_t)number; break;
        case 'c': p.talks = number >= 1 && number <= TALKS ? (int)number : 1; break;
        case 'l': p.road.lose = permille(optarg); break;
        case 'd': p.road.twice = permille(optarg); break;
        case 'x': p.road.damage = permille(optarg); break;
        case 'D': p.road.delay = number * 1000; break;
        case 'j': p.road.jitter = number * 1000; break;
        case 'b': p.road.rate = number * 1000; break;
        case 'q': p.road.queue = (uint32_t)number * 1000; break;
        case 'r': p.sips = (uint32_t)number; break;
        case 't': trace = true; break;
        case 'w': file = optarg; break;
        default: return usage();
        }
    }
    if (strcmp(command, "sim") == 0 && optind == argc) return simulate(&p, trace, file);
    return usage();
}
```
:::

:::solution tests/shape.sh
```sh
#!/bin/sh
# The core may only call what is on this list. Usage: shape.sh libcore.a
allowed='^(malloc|calloc|free|bzero|bcmp|mem[a-z]+|_+.*_chk|_+stack_chk.*)$'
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

:::solution tests/test_tcp.c
```c
// One end of a connection. The test plays the other end, segment by segment.
#include "check.h"
#include "tcp.h"

static struct conn *c;
static uint64_t now;
static uint8_t room[PACKET];
static struct segment out;

enum { OURS = 1000, THEIRS = 5000 };

static void hear(uint32_t seq, uint32_t ack, unsigned flags, const char *text) {
    struct segment s = { .seq = THEIRS + seq, .ack = flags & ACK ? OURS + ack : 0, .flags = flags, .window = 1000, .mss = flags & SYN ? 100 : 0, .data = (const uint8_t *)text, .size = strlen(text) };
    conn_input(c, &s, now);
}

/* The next thing it says must be this. */
static void says_(int line, uint32_t seq, uint32_t ack, unsigned flags, size_t size) {
    bool any = conn_output(c, now, &out, room);
    bool good = any && out.seq == OURS + seq && (!(flags & ACK) || out.ack == THEIRS + ack) && (out.flags & ~(unsigned)PSH) == flags && out.size == size;
    CHECK(good);
    if (!good && any) printf("  line %d: seq %d ack %d flags %u size %zu\n", line, (int)(out.seq - OURS), (int)(out.ack - THEIRS), out.flags, out.size);
    if (!any) printf("  line %d: it says nothing\n", line);
}
#define SAYS(seq, ack, flags, size) says_(__LINE__, seq, ack, flags, size)
#define SILENT() CHECK(!conn_output(c, now, &out, room))
#define IS(name) CHECK_TEXT(state_name(c->state), name)

static struct conn_setup setup(void) { return (struct conn_setup){ .local = 1, .remote = 2, .local_port = 3, .remote_port = 4, .first = OURS, .room = 1000, .mss = 1460 }; }

/* We call. */
static void open_it(void) {
    struct conn_setup s = setup();
    now = 1000 * (uint64_t)SECOND;
    conn_free(c);
    c = conn_connect(&s);
    SAYS(0, 0, SYN, 0);
    SILENT();
    now += 50000;
    hear(0, 1, SYN | ACK, "");
    IS("established");
    SAYS(1, 1, ACK, 0);
    SILENT();
}

static void write_(size_t n) {
    static const uint8_t data[2000];
    CHECK_INT(conn_write(c, data, (uint32_t)n), n);
}

static void test_open(void) {
    open_it();
    CHECK_INT(c->mss, 100);
    struct conn_setup s = setup();                      /* now they call */
    struct segment syn = { .seq = THEIRS, .flags = SYN, .window = 1000 };
    conn_free(c);
    c = conn_answer(&s, &syn);
    CHECK_INT(c->mss, 536);
    SAYS(0, 1, SYN | ACK, 0);
    hear(1, 0, ACK, "");
    IS("syn received");                                 /* that didn't answer our SYN */
    hear(1, 1, ACK, "hi");
    IS("established");
    SAYS(1, 3, ACK, 0);
    uint8_t got[10];
    CHECK_INT(conn_read(c, got, 10), 2);

    conn_free(c);
    c = conn_connect(&s);
    SAYS(0, 0, SYN, 0);
    hear(0, 1, RST | ACK, "");
    CHECK_INT(c->ending, REFUSED);

    conn_free(c);                                       /* both call at the same time */
    c = conn_connect(&s);
    SAYS(0, 0, SYN, 0);
    hear(0, 0, SYN, "");
    IS("syn received");
    SAYS(0, 1, SYN | ACK, 0);
    hear(0, 1, SYN | ACK, "");
    hear(1, 1, ACK, "");
    IS("established");
}

static void test_close(void) {
    open_it();                                          /* we hang up first */
    conn_close(c);
    SAYS(1, 1, FIN | ACK, 0);
    IS("fin wait 1");
    hear(1, 2, ACK, "");
    IS("fin wait 2");
    hear(1, 2, ACK, "more");                            /* they may still talk */
    SAYS(2, 5, ACK, 0);
    hear(5, 2, FIN | ACK, "");
    IS("time wait");
    SAYS(2, 6, ACK, 0);
    hear(5, 2, FIN | ACK, "");                          /* our last answer was lost */
    SAYS(2, 6, ACK, 0);
    now = c->timer;
    conn_timer(c, now);
    IS("closed");
    CHECK_INT(c->ending, GOOD);

    open_it();                                          /* they hang up first */
    hear(1, 1, FIN | ACK, "bye");
    IS("close wait");
    SAYS(1, 5, ACK, 0);
    write_(10);
    conn_close(c);
    CHECK_INT(conn_write(c, room, 1), 0);
    SAYS(1, 5, FIN | ACK, 10);
    IS("last ack");
    hear(5, 12, ACK, "");
    CHECK_INT(c->ending, GOOD);

    open_it();                                          /* both at the same time */
    conn_close(c);
    SAYS(1, 1, FIN | ACK, 0);
    hear(1, 1, FIN | ACK, "");
    IS("closing");
    SAYS(2, 2, ACK, 0);
    hear(2, 2, ACK, "");
    IS("time wait");
}

static void test_reset(void) {
    open_it();
    hear(5000, 1, RST, "");                             /* far away from what we expect */
    IS("established");
    hear(1, 1, RST, "");
    CHECK_INT(c->ending, RESET);
    open_it();
    conn_abort(c);
    SAYS(1, 1, RST | ACK, 0);
    IS("closed");
}

static void test_window(void) {
    open_it();
    write_(1000);
    for (uint32_t i = 0; i < 10; i++) SAYS(1 + i * 100, 1, ACK, 100);
    SILENT();
    hear(1, 1001, ACK, "");

    /* Our own buffer: 1000 bytes, and nobody reads */
    char text[101];
    memset(text, 'x', 100);
    text[100] = '\0';
    for (uint32_t i = 0; i < 10; i++) {
        hear(1 + i * 100, 1001, ACK, text);
        SAYS(1001, 101 + i * 100, ACK, 0);
        CHECK_INT(out.window, 900 - i * 100);
    }
    hear(1001, 1001, ACK, text);
    SAYS(1001, 1001, ACK, 0);
    CHECK_INT(c->in.size, 1000);
    conn_read(c, room, 100);
    SILENT();                                           /* 100 bytes of room aren't worth a packet */
    hear(1001, 1001, ACK, "x");                         /* but if they ask, there's room for this one */
    SAYS(1001, 1002, ACK, 0);
    CHECK_INT(out.window, 0);
    conn_read(c, room, 401);
    SAYS(1001, 1002, ACK, 0);
    CHECK_INT(out.window, 500);
}

int main(void) {
    test_open();
    test_close();
    test_reset();
    test_window();
    conn_free(c);
    return check_result();
}
```
:::

:::solution tests/test_wire.c
```c
// Packets as bytes, sequence numbers, and the simulated network
#include "check.h"
#include "net.h"
#include "seq.h"
#include "hash.h"
#include "ring.h"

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

static void test_ring(void) {
    uint8_t room[10], out[10];
    struct ring r = { .data = room, .room = 10 };
    for (int round = 0; round < 25; round++) {          /* the place where it goes around moves along */
        ring_put(&r, 0, (const uint8_t *)"abcdefg", 7);
        r.size += 7;
        ring_put(&r, 8, (const uint8_t *)"xy", 2);      /* early, with a hole before it */
        ring_get(&r, 2, out, 5);
        CHECK(memcmp(out, "cdefg", 5) == 0);
        ring_get(&r, 8, out, 2);
        CHECK(memcmp(out, "xy", 2) == 0);
        ring_drop(&r, 7);
        CHECK_INT(r.size, 0);
    }
}

/* From the authors of SipHash: the key is 00 01 02 ... 0f, and the message is 00 01 02 ... 07 */
static void test_hash(void) {
    static const uint64_t key[2] = { 0x0706050403020100, 0x0f0e0d0c0b0a0908 };
    static const uint32_t message[2] = { 0x03020100, 0x07060504 };
    CHECK(hash(key, message, 2) == 0x93f5f5799a932462);
    CHECK(hash(key, message, 0) == 0x726fdb47dd0e0e31);
}

int main(void) {
    test_real();
    test_damaged();
    test_round_trip();
    test_seq();
    test_net();
    test_ring();
    test_hash();
    return check_result();
}
```
:::

:::solution tests/test_world.c
```c
// Two computers and a network: whatever it does, the same bytes have to come out.
#include "check.h"
#include "world.h"
#include <stdlib.h>

static struct world w;

static struct plan quiet(void) {
    return (struct plan){ .road = { .delay = 20000 }, .seed = 1, .talks = 1, .up = 100, .down = 100000, .room = 65535, .patience = 3600 * (uint64_t)SECOND };
}

static enum result run(const struct plan *p) {
    world_open(&w, p);
    enum result r = world_run(&w);
    world_close(&w);
    return r;
}

static void test_quiet(void) {
    static const uint32_t sizes[] = { 0, 1, 1460, 1461, 65535, 65536, 300000 };
    struct plan p = quiet();
    for (int i = 0; i < 7; i++) {
        for (int k = 0; k < 7; k++) {
            p.up = sizes[i];
            p.down = sizes[k];
            CHECK_INT(run(&p), FINISHED);
        }
    }
    p.talks = TALKS;
    p.up = p.down = 10000;
    CHECK_INT(run(&p), FINISHED);
}

static void test_strangers(void) {
    static const uint64_t key[2] = { 1, 2 };
    struct stack s;
    struct segment g, call = { .from = 9, .to = 1, .from_port = 5, .to_port = 81, .seq = 77, .flags = SYN };
    uint8_t packet[PACKET];
    stack_init(&s, 1, 80, 1000, key);
    stack_input(&s, packet, wire_write(&call, packet), SECOND);
    CHECK(stack_output(&s, SECOND, packet) == HEADERS && wire_read(packet, HEADERS, &g));
    CHECK(g.flags == (RST | ACK) && g.ack == 78 && g.to == 9 && g.to_port == 5);       /* nobody lives at port 81 */
    call.flags = RST;
    stack_input(&s, packet, wire_write(&call, packet), SECOND);
    CHECK_INT(stack_output(&s, SECOND, packet), 0);     /* never answer a RST with a RST */
    stack_free(&s);
}

int main(void) {
    test_quiet();
    test_strangers();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - What does the third packet of the hello prove?
> - Why does the first number come from a clock **and** a secret?
> - Who has to wait after the goodbye, and why?
> - What does the window protect against?

## Checkpoint

On a perfect network, everything works. One lost packet, and it's over. Next: [F4.3: Say it again](/tracks/c-full-scale/f4-3-say-it-again).
