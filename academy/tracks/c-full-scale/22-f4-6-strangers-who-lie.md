---
title: "F4.6: Strangers who lie"
group: "Level 4: Expert (pyrewire)"
summary: Attack your own connections with false resets, false data and a flood of visitors who don't exist, then close all three holes.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, secure-coding, testing]
---
## What you'll build

```text
$ pyrewire attack reset
65538 false packets. The download: finished after 1.86 s
$ pyrewire attack data
131076 false packets. The download: finished after 1.86 s
$ pyrewire attack flood
4020 false packets. The download: finished after 1.86 s
```

## What you'll learn

- What somebody can do who **can't** see your packets
- How large a number has to be so that nobody can guess it
- **SYN cookies**: remembering something without remembering it
- Fuzzing a program that has a memory

## Step 1: who's attacking?

Everybody can write any sender into a packet. Most networks filter that by now, but not all. So an attacker sits somewhere, sees nothing of your connection, but knows who's talking to whom. That's called **off-path**. The ports can be guessed as well, and in the simulation they're simply known.

What protects us are the sequence numbers. How well, exactly?

> [!WARNING]
> All of this happens between two simulated computers in the memory of your own. Sending false packets into a real network is illegal nearly everywhere, unless its owner has allowed it in writing.

## Break it: three times

These are the same attacks on the program of the last lesson, which had survived 20,000 networks:

```text
$ pyrewire attack reset
65538 false packets. The download: a connection was cut off: reset after 0.50 s
$ pyrewire attack data
131076 false packets. The download: WRONG DATA ARRIVED after 0.52 s
$ pyrewire attack flood
246300 false packets. The download: a connection was cut off: no answer any more after 123.00 s
```

**reset**: There are four billion sequence numbers. But a RST was accepted if it was anywhere in the window. With a window of 65,535, one attempt for each window is enough, about 65,000 packets. They have 40 bytes each, so that's less than 3 MB. A home connection sends that in a second or two.

**data**: The same with content. "WRONG DATA ARRIVED": there's something in the download that the server never sent.

**flood**: 300 visitors say hello, and then nothing. For each one, the server keeps a place free and waits for the third packet. There are 256 places. The real visitor asks for two minutes, and gets no answer.

## Step 2: only the exact number

The one who's really there knows the number exactly. So a RST only counts if it's exactly `want`. If it's somewhere else in the window, we don't believe it, but we ask:

```c
/* Somebody who guesses numbers shouldn't be able to make us talk without end. */
static void explain(struct conn *c, uint64_t now) {
    if (now < c->allowance) return;
    c->allowance = now + SECOND / 10;
    c->answer = true;
}
```

We send an ordinary ACK, "I'm at number so-and-so". If the other side has really forgotten the connection, it answers this with a RST, and that one has the exact number. The attacker doesn't see our question. Now they'd need four billion packets instead of 65,000.

It's the same with a SYN in the middle of a connection. For data, the ACK in it has to make sense too, and not be older than one window. This all comes from [RFC 5961](https://www.rfc-editor.org/rfc/rfc5961).

`allowance` is important as well. Without it, each false packet would get an answer, and the attacker could use us to send traffic to somebody else.

> [!PITFALL]
> Even a limit can give something away. In 2016, it was found that Linux counted these answers for **all** connections together. From the count, an attacker could find out whether two strangers were talking to each other. That's why here, each connection counts for itself.

## Step 3: remember it without remembering it

For the flood, a larger table isn't enough. The attacker just sends more. We need a way to answer a SYN and then **forget everything**.

But we have to know later what was agreed. So we put it into the answer. The other side has to send our sequence number back to us, plus 1. And we may choose this number freely:

```c
/* A SYN cookie. All that we'd have to remember is hidden in the sequence number of our answer: the minute, the size
   of the segments, and 24 bits that only we can work out. */
static const uint16_t cookie_mss[4] = { 536, 1200, 1400, 1460 };

static uint32_t cookie(const struct stack *s, const struct segment *g, uint32_t seq, uint32_t minute, uint32_t size) {
    uint32_t what[] = { g->from, g->to, (uint32_t)g->from_port << 16 | g->to_port, seq, minute, size };
    return (minute & 63) << 26 | size << 24 | (uint32_t)(hash(s->key, what, 6) & 0xffffff);
}

static void send_cookie(struct stack *s, const struct segment *g) {
    uint32_t size = 0;
    while (size < 3 && cookie_mss[size + 1] <= g->mss) size++;
    struct segment r = turned_around(g, cookie(s, g, g->seq, minute_of(s->now), size), g->seq + 1, SYN | ACK);
    r.window = (uint16_t)s->room;
    r.mss = MOST_MSS;
    reply(s, &r);
}

static bool good_cookie(const struct stack *s, const struct segment *g, uint16_t *mss) {
    uint32_t got = g->ack - 1, size = got >> 24 & 3, minute = minute_of(s->now);
    *mss = cookie_mss[size];
    return got == cookie(s, g, g->seq - 1, minute, size) || (minute > 0 && got == cookie(s, g, g->seq - 1, minute - 1, size));
}
```

6 bits for the time, 2 for the size of the segments, and 24 that only we can work out, because the key is secret. If an ACK arrives that belongs to no connection, we calculate it again. If it's right, this visitor must have received our answer. So the address is real, and only **now** do we create a connection.

It costs something. The time is rough, and there are only four sizes. Therefore cookies are only used when more than 64 connections are half open. On quiet days, everything is as before.

The idea is worth keeping, also outside of TCP. If you don't want to store something for a stranger, give it to them, signed. Login tokens on the web work in the same way.

## Step 4: an attacker who knows everything

The three attacks are tests now. But somebody else will have a fourth idea. So we let a fuzzer play the other side, one that **knows** all our numbers and always aims close to the edge:

```c
/* A number near the ones that matter: a little before, exactly there, or a little behind */
static uint32_t near(struct input *in, uint32_t a, uint32_t b) {
    unsigned how = byte(in);
    uint32_t base = how & 1 ? a : b, off = byte(in);
    if (how & 2) off *= 257;
    return how & 4 ? base - off : base + off;
}
```

In [F3.3](/tracks/c-full-scale/f3-3-files-from-anyone), it had to do with a file. Here, it's a conversation. Each few bytes of the input stand for one action: send a segment, let time pass, read, hang up. After each one, `conn_problem` has to be satisfied. The invariants from the last lesson make the fuzzer far more powerful, as it doesn't have to wait for a crash.

```text
Done 348836 runs in 46 second(s)
Done 229002 runs in 61 second(s)
```

Nothing was found. In the first attempt there was a crash, but it was in the fuzz program itself, which read past the end of its own text.

## Practice

**1.** A client uses a random port out of 28,000, and the attacker doesn't know it. How many packets do they need for the RST now, with the old program and with the new one?

:::hint
Each port has to be tried with each window, or with each number.
:::

:::answer
Old: 65,538 × 28,000, which is 1.8 billion packets, or 73 GB. That's a lot, but possible over night. New: 4 billion × 28,000, more than 100 trillion. That's why random ports are a protection, and not a matter of taste.
:::

**2.** Do all these measures help if the attacker sits in the same café and can see your packets?

:::answer
No. They can read the exact number and send a RST that fits. TCP can't protect you from that. TLS keeps the content safe, but the connection can still be cut. Only protocols that also encrypt their control messages, such as QUIC or WireGuard, are better off.
:::

**3.** Why does the cookie contain the minute?

:::answer
Otherwise, a cookie would be valid forever. An attacker could collect many of them over days, with their real address, and use all of them at once. This way, one is worthless after two minutes at the latest.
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
option(FUZZ "Build the fuzz target (needs Clang and SANITIZE)" OFF)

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

# TCP itself. It doesn't know what time it is, and it can't send anything: it only says what should be sent.
add_library(core STATIC core/hash.c core/ring.c core/stack.c core/tcp.c core/wire.c)
target_include_directories(core PUBLIC core)

# A world for it, in which nothing happens by chance.
add_library(sim STATIC sim/attack.c sim/net.c sim/search.c sim/world.c)
target_include_directories(sim PUBLIC sim)
target_link_libraries(sim PUBLIC core)

add_executable(pyrewire app/main.c)
target_link_libraries(pyrewire PRIVATE sim)

enable_testing()
set(TESTS wire tcp world ways attack)
foreach(name ${TESTS})
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE sim)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
if(NOT SANITIZE)                                        # the sanitizers add calls of their own
  add_test(NAME shape COMMAND sh ${CMAKE_SOURCE_DIR}/tests/shape.sh $<TARGET_FILE:core>)
endif()

if(FUZZ)
  add_executable(fuzz_tcp fuzz/fuzz_tcp.c)
  target_link_libraries(fuzz_tcp PRIVATE core)
  target_link_options(fuzz_tcp PRIVATE -fsanitize=fuzzer)
endif()
```
:::

:::solution core/stack.h and core/stack.c
```c
// stack.h - one computer: an address, and all of its connections
#ifndef STACK_H
#define STACK_H
#include "tcp.h"

enum { MOST_CONNS = 256, REPLIES = 16 };
enum { MOST_HALF_OPEN = 64 };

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
    uint64_t now;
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

/* A SYN cookie. All that we'd have to remember is hidden in the sequence number of our answer: the minute, the size
   of the segments, and 24 bits that only we can work out. */
static const uint16_t cookie_mss[4] = { 536, 1200, 1400, 1460 };

static uint32_t cookie(const struct stack *s, const struct segment *g, uint32_t seq, uint32_t minute, uint32_t size) {
    uint32_t what[] = { g->from, g->to, (uint32_t)g->from_port << 16 | g->to_port, seq, minute, size };
    return (minute & 63) << 26 | size << 24 | (uint32_t)(hash(s->key, what, 6) & 0xffffff);
}

static uint32_t minute_of(uint64_t now) { return (uint32_t)(now / (64 * (uint64_t)SECOND)); }

static void send_cookie(struct stack *s, const struct segment *g) {
    uint32_t size = 0;
    while (size < 3 && cookie_mss[size + 1] <= g->mss) size++;
    struct segment r = turned_around(g, cookie(s, g, g->seq, minute_of(s->now), size), g->seq + 1, SYN | ACK);
    r.window = (uint16_t)s->room;
    r.mss = MOST_MSS;
    reply(s, &r);
}

static bool good_cookie(const struct stack *s, const struct segment *g, uint16_t *mss) {
    uint32_t got = g->ack - 1, size = got >> 24 & 3, minute = minute_of(s->now);
    *mss = cookie_mss[size];
    return got == cookie(s, g, g->seq - 1, minute, size) || (minute > 0 && got == cookie(s, g, g->seq - 1, minute - 1, size));
}

static int half_open(const struct stack *s) {
    int n = 0;
    for (int i = 0; i < MOST_CONNS; i++) n += s->conns[i] && s->conns[i]->state == SYN_RECEIVED;
    return n;
}

/* A packet for our port that belongs to no connection. true if it does now. */
static bool visitor(struct stack *s, const struct segment *g, uint64_t now) {
    unsigned kind = g->flags & (SYN | ACK | RST);
    struct conn **place = find_free(s);
    struct conn_setup setup_ = setup(s, g->from, g->from_port, g->to_port, now);
    if (kind == ACK && good_cookie(s, g, &setup_.mss)) {
        if (!place) return true;
        *place = conn_from_cookie(&setup_, g);
        if (*place) conn_input(*place, g, now);
        return true;
    }
    if (kind != SYN) return false;
    if (!place || half_open(s) >= MOST_HALF_OPEN) {
        send_cookie(s, g);
        return true;
    }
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
    s->now = now;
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

enum { GAPS = 8 };

struct range {
    uint32_t from, to;
};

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
    struct range early[GAPS];           /* what has arrived too soon, sorted */
    int nearly;
    bool has_fin;
    uint32_t fin;
    bool end;                           /* there's no more after `want` */
    bool answer;                        /* the other side has to hear from us */

    uint64_t timer;
    uint64_t timeout;                   /* how long we wait for an answer now */
    int tries;
    bool force;                         /* send something, even if there's no room */
    bool timing;                        /* is the clock running for the bytes up to timed_seq? */
    uint32_t timed_seq;
    uint64_t timed_at;
    int64_t rtt, spread;                /* there and back, and how much it varies; -1: not known yet */
    unsigned again;                     /* how often something was sent a second time */

    /* How much the network can take, as far as we know */
    uint32_t road, slow;                /* the standard calls them cwnd and ssthresh */
    int same;                           /* answers in a row that say nothing new */
    bool repair;                        /* something in the middle is missing */
    uint32_t repair_end;
    bool resend;                        /* the segment at una is missing */
    uint64_t allowance;                 /* when the next answer to a strange packet may be sent */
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
struct conn *conn_from_cookie(const struct conn_setup *s, const struct segment *ack);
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

const char *conn_problem(const struct conn *c); /* what must never be true, or NULL */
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
enum {
    SHORTEST_WAIT = SECOND / 5, LONGEST_WAIT = 60 * SECOND, FIRST_WAIT = SECOND,
    MOST_TRIES = 12, MOST_SYN_TRIES = 6,
};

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
    c->timeout = FIRST_WAIT;
    c->rtt = -1;
    c->road = 10 * c->mss;
    c->slow = UINT32_MAX;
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
    c->road = 10 * c->mss;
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

/* Our SYN was sent without remembering anything. This ACK proves that it has arrived. */
struct conn *conn_from_cookie(const struct conn_setup *s, const struct segment *ack) {
    struct conn *c = conn_new(s);
    if (!c) return NULL;
    struct segment syn = { .seq = ack->seq - 1, .window = ack->window, .mss = s->mss };
    c->state = ESTABLISHED;
    c->una = c->nxt = c->max = ack->ack;
    meet(c, &syn);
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

/* From RFC 6298: the average, and four times the usual deviation from it. */
static void measured(struct conn *c, int64_t rtt) {
    if (c->rtt < 0) {
        c->rtt = rtt;
        c->spread = rtt / 2;
    } else {
        int64_t off = rtt > c->rtt ? rtt - c->rtt : c->rtt - rtt;
        c->spread += (off - c->spread) / 4;
        c->rtt += (rtt - c->rtt) / 8;
    }
    c->timeout = (uint64_t)(c->rtt + 4 * c->spread);
    if (c->timeout < SHORTEST_WAIT) c->timeout = SHORTEST_WAIT;
    if (c->timeout > LONGEST_WAIT) c->timeout = LONGEST_WAIT;
}

static uint32_t smaller(uint32_t a, uint32_t b) { return a < b ? a : b; }

/* Something was lost, so the road is full. Next time, begin to be careful at half of what's on it now. */
static void too_much(struct conn *c) {
    uint32_t half = (c->max - c->una) / 2;
    c->slow = half > 2 * c->mss ? half : 2 * c->mss;
}

/* `n` new bytes have arrived. */
static void went_well(struct conn *c, uint32_t n) {
    c->same = 0;
    if (c->repair && seq_before(c->una, c->repair_end)) {
        c->resend = true;                   /* the next hole begins right here */
        c->road = (c->road > n ? c->road - n : 0) + c->mss;
    } else if (c->repair) {
        c->repair = false;
        c->road = c->slow;
    } else if (c->road < c->slow) {
        c->road += smaller(n, c->mss);      /* twice as much with each round */
    } else {
        c->road += smaller(c->mss, c->mss * c->mss / c->road + 1);      /* one segment more with each round */
    }
    c->road = smaller(c->road, 1 << 20);
}

/* The other side repeats itself: something arrives there, but not what it's waiting for. */
static void says_the_same(struct conn *c) {
    c->same++;
    if (c->repair) {
        c->road = smaller(c->road + c->mss, 1 << 20);   /* one more has left the road */
    } else if (c->same == 3 && !seq_before(c->una, c->repair_end)) {
        too_much(c);
        c->road = c->slow + 3 * c->mss;
        c->repair = c->resend = true;
        c->repair_end = c->max;
        c->timing = false;
    }
}

/* What the other side has got. */
static void take_ack(struct conn *c, const struct segment *s, uint64_t now) {
    c->tries = 0;
    if (seq_before(c->una, s->ack)) {
        uint32_t n = s->ack - c->una, bytes = n < c->out.size ? n : c->out.size;
        ring_drop(&c->out, bytes);
        c->una = s->ack;
        c->nxt = seq_later(c->nxt, c->una);
        if (n > bytes) c->finished = true;
        if (c->timing && seq_upto(c->timed_seq, s->ack)) {
            measured(c, (int64_t)(now - c->timed_at));
            c->timing = false;
        }
        c->timer = c->una == c->max ? 0 : now + c->timeout;
        went_well(c, n);
    } else if (s->ack == c->una && c->una != c->max && segment_length(s) == 0 && s->window == c->window) {
        says_the_same(c);
    }
    /* Segments overtake each other. Only a newer one may change the window. */
    if (seq_before(c->window_seq, s->seq) || (c->window_seq == s->seq && seq_upto(c->window_ack, s->ack))) {
        c->window = s->window;
        c->window_seq = s->seq;
        c->window_ack = s->ack;
    }
    if (!c->finished) return;
    if (c->state == FIN_WAIT_1) c->state = FIN_WAIT_2;
    else if (c->state == LAST_ACK) die(c, GOOD);
    else if (c->state == CLOSING) {
        c->state = TIME_WAIT;
        c->timer = now + WAIT;
    }
}

/* Remembers that from..to is there, although something before it is missing. If there are too many gaps, the piece
   that's furthest away has to go: it'll come again. false if that's the new one. */
static bool add_early(struct conn *c, uint32_t from, uint32_t to) {
    int i = 0, end;
    while (i < c->nearly && seq_before(c->early[i].to, from)) i++;
    for (end = i; end < c->nearly && seq_upto(c->early[end].from, to); end++) {
        if (seq_before(c->early[end].from, from)) from = c->early[end].from;
        to = seq_later(to, c->early[end].to);
    }
    if (end == i && c->nearly == GAPS) {
        if (i == GAPS) return false;
        c->nearly--;
    }
    memmove(&c->early[i + 1], &c->early[end], (size_t)(c->nearly - end) * sizeof c->early[0]);
    c->early[i] = (struct range){ from, to };
    c->nearly += 1 - (end - i);
    return true;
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
    if (fin) {
        c->has_fin = true;
        c->fin = to;
    }
    if (from != to && add_early(c, from, to)) ring_put(&c->in, c->in.size + (from - c->want), data, to - from);
    if (c->nearly > 0 && c->early[0].from == c->want) {
        c->in.size += c->early[0].to - c->want;
        want_from(c, c->early[0].to);
        memmove(&c->early[0], &c->early[1], (size_t)--c->nearly * sizeof c->early[0]);
    }
    if (c->has_fin && c->fin == c->want) take_end(c, now);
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
    if (c->timing) measured(c, (int64_t)(now - c->timed_at));
    c->timing = false;
    c->tries = 0;
    c->timer = 0;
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

/* Somebody who guesses numbers shouldn't be able to make us talk without end. */
static void explain(struct conn *c, uint64_t now) {
    if (now < c->allowance) return;
    c->allowance = now + SECOND / 10;
    c->answer = true;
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
        if (s->seq != c->want) {                        /* the real sender knows the exact number */
            explain(c, now);
            return true;
        }
        if (c->state != TIME_WAIT) die(c, c->state == SYN_RECEIVED ? REFUSED : RESET);
        return true;
    }
    if (s->flags & SYN) {
        explain(c, now);
        return true;
    }
    if (!(s->flags & ACK)) return true;
    if (c->state == SYN_RECEIVED) {
        if (s->ack != c->una + 1 || c->max == c->una) return false;
        c->una = c->nxt = c->max = s->ack;
        c->window = s->window;
        c->window_seq = s->seq;
        c->window_ack = s->ack;
        if (c->timing) measured(c, (int64_t)(now - c->timed_at));
        c->timing = false;
        c->tries = 0;
        c->timer = 0;
        c->state = ESTABLISHED;
        if (c->finish) leave(c);
    }
    if (seq_before(c->max, s->ack)) {                   /* an answer to something that we never said */
        c->answer = true;
        return true;
    }
    if (seq_before(s->ack, c->una - 65535)) {           /* much too old: somebody is guessing */
        explain(c, now);
        return true;
    }
    if (seq_upto(c->una, s->ack)) take_ack(c, s, now);
    if (can_receive(c)) take_data(c, s, now);
    return true;
}

/* ---- the clock ---- */

void conn_timer(struct conn *c, uint64_t now) {
    if (c->timer == 0 || now < c->timer) return;
    if (c->state == TIME_WAIT) {
        die(c, GOOD);
        return;
    }
    if (++c->tries > (c->state == SYN_SENT || c->state == SYN_RECEIVED ? MOST_SYN_TRIES : MOST_TRIES)) {
        die(c, NO_ANSWER);
        return;
    }
    if (c->max != c->una) {
        if (c->tries == 1) too_much(c);
        c->road = c->mss;
        c->repair = c->resend = false;
        c->repair_end = c->max;
        c->same = 0;
    }
    c->nxt = c->una;                                    /* everything since the last answer again, bit by bit */
    c->force = true;
    c->timing = false;                                  /* we couldn't tell which of the two was answered */
    c->timeout = c->timeout * 2 < LONGEST_WAIT ? c->timeout * 2 : LONGEST_WAIT;
    c->timer = now + c->timeout;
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
    if (seq_before(seq, c->max)) c->again++;
    else if (!c->timing) {
        c->timing = true;
        c->timed_seq = end;
        c->timed_at = now;
    }
    if (c->timer == 0) c->timer = now + c->timeout;
    c->force = false;
    c->nxt = seq_later(c->nxt, end);
    c->max = seq_later(c->max, end);
}

static bool send_syn(struct conn *c, uint64_t now, struct segment *s) {
    if (c->nxt != c->una) return false;
    prepare(c, s, c->una, c->state == SYN_SENT ? SYN : SYN | ACK);
    s->mss = MOST_MSS;
    if (c->max == c->una) {
        c->timing = true;
        c->timed_at = now;
    } else {
        c->again++;
    }
    if (c->timer == 0) c->timer = now + c->timeout;
    c->nxt = c->max = c->una + 1;
    return true;
}

/* How many new bytes may go out now? */
static uint32_t allowed(const struct conn *c, uint32_t waiting) {
    uint32_t most = c->window, on_the_way = c->nxt - c->una;
    if (c->road < most) most = c->road;
    uint32_t n = most > on_the_way ? most - on_the_way : 0;
    if (n > waiting) n = waiting;
    if (n > c->mss) n = c->mss;
    if (c->force && n == 0 && waiting > 0) n = 1;       /* asks whether there's still no room */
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
        if (c->resend) {
            c->resend = false;
            uint32_t n = smaller(c->out.size, c->mss);
            c->timer = now + c->timeout;
            send_piece(c, s, room, c->una, n, now);
            return true;
        }
        uint32_t sent = c->nxt - c->una, waiting = sent < c->out.size ? c->out.size - sent : 0, n = allowed(c, waiting);
        if (n > 0 || (c->finish && waiting == 0 && sent == c->out.size)) {
            send_piece(c, s, room, c->nxt, n, now);
            return true;
        }
        if (waiting > 0 && c->max == c->una && c->timer == 0) c->timer = now + c->timeout;      /* no room there: ask later */
    }
    if (!c->answer) return false;
    prepare(c, s, c->max, ACK);
    return true;
}

/* ---- what must always be true ---- */

const char *conn_problem(const struct conn *c) {
    if (c->state == CLOSED) return NULL;
    uint32_t on_the_way = c->max - c->una, fin = c->finish ? 1 : 0, syn = c->state == SYN_SENT || c->state == SYN_RECEIVED ? 1 : 0;
    if (!seq_upto(c->una, c->nxt) || !seq_upto(c->nxt, c->max)) return "una, nxt and max are in the wrong order";
    if (on_the_way > c->out.size + fin + syn) return "more is on the way than there is to send";
    if (c->in.size > c->in.room || c->out.size > c->out.room) return "a buffer is too full";
    if (c->state != SYN_SENT && !c->end && c->edge - c->want > c->in.room - c->in.size) return "promised more room than there is";
    if (on_the_way > 0 && c->timer == 0) return "something is on the way, and no timer is running";
    if (c->road < c->mss) return "the road is too narrow for a single segment";
    for (int i = 0; i < c->nearly; i++) {
        if (!seq_before(c->early[i].from, c->early[i].to)) return "a piece without content";
        if (!seq_before(i > 0 ? c->early[i - 1].to : c->want, c->early[i].from)) return "pieces that should have been joined";
        if (c->early[i].to - c->want > c->in.room - c->in.size) return "a piece outside of the buffer";
    }
    return NULL;
}
```
:::

:::solution sim/attack.h and sim/attack.c
```c
// attack.h - somebody who can't see our packets, but can send some with a false address
#ifndef ATTACK_H
#define ATTACK_H
#include "world.h"

enum kind { FAKE_RESET, FAKE_DATA, FLOOD };

/* A download from b to a, and an attack in the middle of it, or before a flood of false visitors. */
enum result attack_run(struct world *w, enum kind k, unsigned *packets);

#endif
```

```c
// attack.c - somebody who can't see our packets, but can send some with a false address
#include "attack.h"

enum { STEP = 65535 };                  /* one guess for each window, and none is left out */

static void fake(struct world *w, struct segment s) {
    uint8_t packet[PACKET];
    stack_input(&w->sides[s.to == w->sides[1].address], packet, wire_write(&s, packet), w->now);
}

/* Goes through all sequence numbers. The attacker knows the addresses and ports, and nothing else. */
static unsigned guess(struct world *w, unsigned flags, uint32_t ack) {
    static const uint8_t evil[MOST_MSS] = "evil";
    const struct conn *a = w->talks[0].ends[0];
    unsigned n = 0;
    for (uint64_t seq = 0; seq < 0x100000000; seq += STEP, n++)
        fake(w, (struct segment){ .from = a->remote, .to = a->local, .from_port = a->remote_port, .to_port = a->local_port,
                                  .seq = (uint32_t)seq, .ack = ack, .flags = flags, .window = 65535, .data = evil, .size = flags & RST ? 0 : sizeof evil });
    return n;
}

/* Visitors who don't exist, so nobody answers our SYN ACK. */
static unsigned flood(struct world *w, unsigned count) {
    const struct stack *b = &w->sides[1];
    for (unsigned i = 0; i < count; i++) {
        uint64_t r = net_random(&w->net.random);
        fake(w, (struct segment){ .from = 0xc0a80000 | (uint32_t)(r & 0xffff), .to = b->address, .from_port = (uint16_t)(r >> 16), .to_port = b->port,
                                  .seq = (uint32_t)(r >> 32), .flags = SYN, .window = 65535, .mss = MOST_MSS });
    }
    return count;
}

enum result attack_run(struct world *w, enum kind k, unsigned *packets) {
    struct plan p = { .road = { .delay = 20000 }, .seed = 1, .talks = 1, .up = 100, .down = 2000000, .room = 65535, .patience = SECOND };
    enum result r;
    *packets = 0;
    world_open(w, &p);
    if (k == FLOOD) {
        *packets = flood(w, 300);                       /* they were here first */
        do {                                            /* and 2000 more each second, for as long as it takes */
            *packets += flood(w, 20);
            w->plan.patience += 10000;
            r = world_run(w);
        } while (r == TOO_SLOW && w->plan.patience < 200 * (uint64_t)SECOND);
    } else {
        w->plan.patience = SECOND + SECOND / 2;
        r = world_run(w);
        if (r != TOO_SLOW) return r;
        if (k == FAKE_RESET) *packets = guess(w, RST, 0);
        else *packets = guess(w, ACK, 0) + guess(w, ACK, 0x80000000u);
        w->plan.patience = 100 * (uint64_t)SECOND;
        r = world_run(w);
    }
    return r;
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of pyrewire
#define _POSIX_C_SOURCE 200809L
#include "net.h"
#include "world.h"
#include "search.h"
#include "attack.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int usage(void) {
    fprintf(stderr, "usage: pyrewire sim [options]       two computers and a bad network\n"
                    "       pyrewire search [-s SEED] [-N COUNT]   one network after the other\n"
                    "       pyrewire attack KIND         reset, data or flood: somebody who sends false packets\n"
                    "  -s SEED     other accidents\n"
                    "  -n BYTES    how much b sends to a      -u BYTES  and a to b\n"
                    "  -c COUNT    connections at the same time\n"
                    "  -l, -d, -x PERCENT   packets that are lost, doubled, damaged\n"
                    "  -D MS       the way takes so long      -j MS     and some take up to so much longer\n"
                    "  -b KB       the narrow part takes so much each second, and in front of it\n"
                    "  -q KB       so much may wait\n"
                    "  -r BYTES    a only reads so much every 10 ms\n"
                    "  -t          shows every packet         -w FILE   writes a file for Wireshark\n"
                    "  -N COUNT    how many networks\n"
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
    unsigned again = 0;
    uint64_t bytes = 0, first = UINT64_MAX, last = 0;
    for (int i = 0; i < p->talks; i++) {
        const struct talk *t = &w.talks[i];
        bytes += t->read[0] + t->read[1];
        for (int side = 0; side < 2; side++) again += t->ends[side] ? t->ends[side]->again : 0;
        if (t->finished > 0 && t->finished < first) first = t->finished;
        if (t->finished > last) last = t->finished;
    }
    printf("  %u segments were sent again\n", again);
    printf("  %llu bytes arrived, and all of them were right", (unsigned long long)bytes);
    if (last > 0) printf(": %.0f KB/s", (double)bytes / 1e3 / ((double)(last - SECOND) / 1e6));
    printf("\n");
    if (last > 0 && p->talks > 1) printf("  the first of %d connections was done after %.2f s, the last one after %.2f s\n", p->talks, (double)(first - SECOND) / 1e6, (double)(last - SECOND) / 1e6);
    world_close(&w);
    return r == FINISHED ? 0 : 1;
}

static int attack(const char *name) {
    static const char *names[] = { "reset", "data", "flood" };
    static struct world w;
    for (int k = 0; k < 3; k++) {
        if (strcmp(name, names[k]) != 0) continue;
        unsigned packets;
        enum result r = attack_run(&w, (enum kind)k, &packets);
        printf("%u false packets. The download: %s%s%s after %.2f s\n", packets, result_text(r), w.problem ? ": " : "", w.problem ? w.problem : "", (double)(w.now - SECOND) / 1e6);
        world_close(&w);
        return r == FINISHED ? 0 : 1;
    }
    return usage();
}

int main(int argc, char **argv) {
    struct plan p = { .road = { .delay = 20000, .queue = 64000 }, .seed = 1, .talks = 1, .up = 100, .down = 100000, .room = 65535, .patience = 3600 * (uint64_t)SECOND };
    const char *file = NULL, *command = argc > 1 ? argv[1] : "";
    bool trace = false;
    int count = 1000;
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
        case 'N': count = (int)number; break;
        default: return usage();
        }
    }
    if (strcmp(command, "sim") == 0 && optind == argc) return simulate(&p, trace, file);
    if (strcmp(command, "search") == 0 && optind == argc) return search(p.seed, count);
    if (strcmp(command, "attack") == 0 && optind + 1 == argc) return attack(argv[optind]);
    return usage();
}
```
:::

:::solution tests/test_attack.c
```c
// The attacks of F4.6. A real visitor must not notice any of them.
#include "attack.h"
#include "check.h"

int main(void) {
    static struct world w;
    unsigned packets;
    for (enum kind k = FAKE_RESET; k <= FLOOD; k++) {
        CHECK_INT(attack_run(&w, k, &packets), FINISHED);
        CHECK(w.now < 10 * SECOND);
        CHECK_INT(w.talks[0].read[0], w.plan.down);
        world_close(&w);
    }
    return check_result();
}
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

static void test_lost(void) {
    open_it();
    write_(300);
    SAYS(1, 1, ACK, 100), SAYS(101, 1, ACK, 100), SAYS(201, 1, ACK, 100);
    now = c->timer - 1;
    conn_timer(c, now);
    SILENT();
    now++;
    conn_timer(c, now);
    uint64_t first = c->timer - now;
    SAYS(1, 1, ACK, 100);
    now += 50000;
    hear(1, 201, ACK, "");                              /* only the first one was missing, and the third one */
    SAYS(201, 1, ACK, 100);
    CHECK_INT(c->timeout, first);                       /* that answer says nothing about the time */
    now = c->timer;
    conn_timer(c, now);
    CHECK_INT(c->timeout, 2 * first);
    for (int i = 0; i < 20; i++) {
        while (conn_output(c, now, &out, room)) {}
        now = c->timer ? c->timer : now;
        conn_timer(c, now);
    }
    CHECK_INT(c->ending, NO_ANSWER);
}

static void test_time(void) {
    open_it();
    CHECK_INT(c->rtt, 50000);
    for (int i = 0; i < 100; i++) {                     /* the way becomes longer: 300 ms */
        write_(10);
        SAYS(1 + (uint32_t)i * 10, 1, ACK, 10);
        now += 300000;
        hear(1, 11 + (uint32_t)i * 10, ACK, "");
    }
    CHECK(c->rtt > 290000 && c->rtt <= 300000);
    CHECK(c->timeout > 300000 && c->timeout < 400000);
}

static void test_early(void) {
    uint8_t got[20];
    open_it();
    hear(5, 1, ACK, "efgh");
    SAYS(1, 1, ACK, 0);
    hear(11, 1, FIN | ACK, "kl");
    SAYS(1, 1, ACK, 0);
    hear(3, 1, ACK, "cdef");
    SAYS(1, 1, ACK, 0);
    CHECK_INT(c->nearly, 2);
    hear(1, 1, ACK, "abc");
    SAYS(1, 9, ACK, 0);
    hear(9, 1, ACK, "ij");
    SAYS(1, 14, ACK, 0);                                /* 12 letters, and the FIN that came long ago */
    IS("close wait");
    CHECK(conn_read(c, got, 20) == 12 && memcmp(got, "abcdefghijkl", 12) == 0);
    CHECK(conn_at_end(c));

    open_it();                                          /* more gaps than we can remember */
    for (uint32_t i = 0; i < 12; i++) hear(4 + i * 2, 1, ACK, "x");
    CHECK_INT(c->nearly, GAPS);
    hear(1, 1, ACK, "ab");                              /* what's needed next always finds a place */
    SAYS(1, 3, ACK, 0);
}

static void test_no_room(void) {
    open_it();
    struct segment full = { .seq = THEIRS + 1, .ack = OURS + 1, .flags = ACK, .window = 0 };
    conn_input(c, &full, now);
    write_(50);
    SILENT();
    CHECK(c->timer > now);                              /* or we'd wait forever, if the good news were lost */
    for (int i = 0; i < 30; i++) {
        now = c->timer;
        conn_timer(c, now);
        SAYS(1, 1, ACK, 1);
        SILENT();
        conn_input(c, &full, now);                      /* they're still there, so we don't give up */
    }
    IS("established");
    hear(1, 2, ACK, "");
    SAYS(2, 1, ACK, 49);
}

static void test_repair(void) {
    open_it();
    write_(1000);
    for (uint32_t i = 0; i < 10; i++) SAYS(1 + i * 100, 1, ACK, 100);
    hear(1, 101, ACK, "");
    uint64_t before = now;
    hear(1, 101, ACK, ""), hear(1, 101, ACK, "");
    SILENT();
    hear(1, 101, ACK, "");
    SAYS(101, 1, ACK, 100);                             /* the third time: no need to wait for the clock */
    SILENT();
    CHECK_INT(c->slow, 450);
    hear(1, 301, ACK, "");                              /* that filled the hole, but there's another one */
    SAYS(301, 1, ACK, 100);
    hear(1, 1001, ACK, "");
    CHECK(!c->repair);
    CHECK_INT(c->road, 450);
    CHECK_INT(now, before);
}

static void test_strangers(void) {
    open_it();
    hear(500, 1, RST, "");                              /* in the window, but not the number we wait for */
    IS("established");
    SAYS(1, 1, ACK, 0);
    hear(501, 1, RST, "");
    SILENT();                                           /* one answer is enough for a while */
    now += SECOND;
    hear(1, 1, SYN, "");
    IS("established");
    SAYS(1, 1, ACK, 0);
    now += SECOND;
    hear(1, (uint32_t)-100000, ACK, "evil");
    CHECK_INT(c->in.size, 0);
}

int main(void) {
    test_open();
    test_close();
    test_reset();
    test_window();
    test_lost();
    test_time();
    test_early();
    test_no_room();
    test_repair();
    test_strangers();
    conn_free(c);
    return check_result();
}
```
:::

:::solution fuzz/fuzz_tcp.c
```c
// fuzz_tcp.c - somebody who knows all numbers, and sends whatever the fuzzer can think of
#include "stack.h"
#include <stdlib.h>
#include <string.h>

struct input {
    const uint8_t *d;
    size_t size;
};

static unsigned byte(struct input *in) {
    if (in->size == 0) return 0;
    in->size--;
    return *in->d++;
}

/* A number near the ones that matter: a little before, exactly there, or a little behind */
static uint32_t near(struct input *in, uint32_t a, uint32_t b) {
    unsigned how = byte(in);
    uint32_t base = how & 1 ? a : b, off = byte(in);
    if (how & 2) off *= 257;
    return how & 4 ? base - off : base + off;
}

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    static const uint8_t text[2048] = "whatever";
    static const uint64_t key[2] = { 1, 2 };
    struct input in = { data, size };
    struct stack s;
    uint64_t now = SECOND;
    uint8_t packet[PACKET], out[2048];
    unsigned kind = byte(&in);

    if (kind & 1) {                                     /* raw bytes, without a right checksum */
        struct segment g;
        if (wire_read(in.d, in.size, &g) && (g.data < in.d || g.data + g.size > in.d + in.size)) abort();
        return 0;
    }
    stack_init(&s, 1, 80, kind & 2 ? 65535 : 300, key);
    struct conn *c = kind & 4 ? stack_connect(&s, 2, 80, 80, now) : NULL;
    while (in.size > 0) {
        unsigned what = byte(&in);
        if (c && (what & 7) == 0) conn_write(c, text, byte(&in) * 8);
        else if (c && (what & 7) == 1) conn_read(c, out, byte(&in) * 8);
        else if (c && (what & 7) == 2) conn_close(c);
        else if ((what & 7) == 3) {
            now = stack_next(&s) > now ? stack_next(&s) : now + byte(&in) * 1000;
            stack_timer(&s, now);
        } else {
            struct segment g = { .from = 2, .to = 1, .from_port = 80, .to_port = 80, .flags = byte(&in) & 31, .window = (uint16_t)(byte(&in) * 257), .data = text };
            g.seq = near(&in, c ? c->want : 0, c ? c->edge : 0);
            g.ack = near(&in, c ? c->una : 0, c ? c->max : 0);
            g.mss = (uint16_t)(what & 64 ? byte(&in) * 8 : 0);
            g.size = what & 128 ? byte(&in) * 5 : byte(&in) & 3;
            stack_input(&s, packet, wire_write(&g, packet), now);
        }
        while (stack_output(&s, now, packet) > 0) {
            struct segment g;
            if (!wire_read(packet, HEADERS + 4 + MOST_MSS, &g)) abort();        /* what we send has to be right */
        }
        if (!c) c = stack_accept(&s);
        if (c && conn_problem(c)) abort();
        for (int i = 0; i < MOST_CONNS; i++)
            if (s.conns[i] && conn_problem(s.conns[i])) abort();
    }
    stack_free(&s);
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

  search:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build && cmake --build build --parallel
      - run: build/pyrewire search -s ${{ github.run_number }}0000 -N 10000    # other networks each time

  fuzz:
    runs-on: ubuntu-latest
    env:
      CC: clang
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build -DSANITIZE=ON -DFUZZ=ON
      - run: cmake --build build --parallel
      - run: mkdir -p corpus && build/fuzz_tcp -max_total_time=120 -max_len=600 corpus
```
:::

## Self-check

> [!CHECK]
> - What does the window size have to do with the safety of a connection?
> - Why do we answer a doubtful RST with a question?
> - Where is the information kept while a visitor is only half there?
> - What do the invariants give the fuzzer?

## Checkpoint

Your program holds against accidents and against attackers, in a world that you've built yourself. Now comes the moment of truth. Next: [F4.7: The real network](/tracks/c-full-scale/f4-7-the-real-network), where the other side is written by somebody else.
