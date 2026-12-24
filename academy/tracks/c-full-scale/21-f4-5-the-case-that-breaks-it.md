---
title: "F4.5: The case that breaks it"
group: "Level 4: Expert (pyrewire)"
summary: Write down what must always be true, try 160,000 ways a small conversation can go, and let a machine cut 2,414 accidents down to the two that matter.
decks: [c-lang]
labs: [linux-networking]
tags: [c, testing, networking, algorithms]
---
## What you'll build

```text
$ pyrewire search -N 20000
20000 networks, 20223547 packets, 2321796 accidents, 1811348869 bytes: everything arrived as it was sent
```

Twenty thousand different networks in less than two minutes, and each one was a different kind of bad. This lesson contains hardly any new TCP. It's about how you know that something is right.

## What you'll learn

- **Invariants**: sentences that must be true at every moment
- Trying out **all** possibilities, and where that ends
- Random networks from a seed
- **Shrinking**: getting from "it fails" to "it fails because of these two packets"

## Break it: change one word

You'll need a bug that could be yours. At the very end of `conn_output`, a pure answer without data is sent:

```c
prepare(c, s, c->max, ACK);
```

Change `max` to `nxt`. It sounds just as right: `nxt` is "the next number to send". Then build it, and run the tests of the last lessons. All of them pass.

It's a real bug, and connections break because of it. By the end of this lesson, you'll know in which case.

## Step 1: say what's true

A test compares a result with an expected one. An **invariant** says more: something that must be true at every moment, whatever happens. For our connection, for example:

```c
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

Look at "something is on the way, and no timer is running". If that's ever true, the connection can hang forever, perhaps only days later. The invariant reports it at the moment when it goes wrong, and not when somebody notices.

Such sentences are the most valuable part of a program that has to be right. If you can't find any, you haven't understood it yet.

## Step 2: all ways there are

For a small conversation, we can try **everything**. `a` sends 150 bytes, `b` sends 70, in pieces of at most 64. For each packet, there are decisions. Which of the waiting ones arrives next? Does it get lost? Does it come twice?

```c
/* A way is a list of decisions. next_way counts it up like a number whose digits have different sizes. */
struct ways {
    int taken[DEEPEST], options[DEEPEST];
    int at, length;
};

static int choose(struct ways *w, int options) {
    if (options == 1) return 0;
    if (w->at == w->length) {
        if (w->length == DEEPEST) {
            printf("a way without an end\n");
            exit(1);
        }
        w->taken[w->length] = 0;
        w->options[w->length++] = options;
    }
    return w->taken[w->at++];
}

static bool next_way(struct ways *w) {
    while (w->length > 0 && ++w->taken[w->length - 1] == w->options[w->length - 1]) w->length--;
    w->at = 0;
    return w->length > 0;
}
```

`choose` is asked at each decision, and `next_way` counts through all answers, like an odometer. When the last digit is through, the one before goes up by one. The conversation itself doesn't notice any of this. It only calls `choose`.

```text
$ build/test_ways
3 lost, 0 doubled, 0 overtaken: 389 ways
2 lost, 1 doubled, 1 overtaken: 24107 ways
1 lost, 0 doubled, 3 overtaken: 7276 ways
1 lost, 1 doubled, 2 overtaken: 39445 ways
4 checks, 0 failed
```

There's no luck in it. For these cases, it's a proof: with at most one loss, one double and two packets that overtake others, **no** order exists in which something goes wrong. We've also let it run with larger numbers once, 4.7 million ways in ten seconds.

And our bug? It isn't there. **All ways are fine, with the wrong word as well.** The conversation is too small for it. That's the limit of this method. It proves a lot about little.

## Step 3: large and random

So we also need the opposite, large conversations with a random selection. Everything comes from the seed: how many connections, how much data, which buffers, how bad the network is:

```c
struct plan plan_from_seed(uint64_t seed) {
    static const uint32_t sizes[] = { 0, 1, 100, 1460, 1461, 5000, 60000, 200000 }, rooms[] = { 1, 100, 1460, 3000, 16384, 65535 };
    uint64_t r = seed;
#define UP_TO(n) (net_random(&r) % (n))
    struct plan p = { .seed = seed, .talks = 1 + (int)UP_TO(3), .up = sizes[UP_TO(8)], .down = sizes[UP_TO(8)], .room = rooms[UP_TO(6)], .patience = 100000 * (uint64_t)SECOND };
    p.road = (struct road){ .lose = (int)UP_TO(100), .twice = (int)UP_TO(100), .damage = (int)UP_TO(30), .delay = UP_TO(200000), .jitter = UP_TO(100000) };
    if (UP_TO(3) == 0) p.road.rate = 20000 + UP_TO(1000000), p.road.queue = 3000 + (uint32_t)UP_TO(60000);
    if (UP_TO(4) == 0) p.sips = 100 + (uint32_t)UP_TO(3000);
#undef UP_TO
    if (p.room < 1000 && p.up > 1000) p.up = 1000;      /* byte by byte takes long, and shows nothing new */
    if (p.room < 1000 && p.down > 1000) p.down = 1000;
    return p;
}
```

The sizes aren't just any numbers. 1460 is exactly one full segment, and 1461 is one byte more. A buffer of 1 byte is absurd, and that's why it's in there. Bugs live at the edges.

With the changed word, `search` says after a second:

```text
seed 148: a connection was cut off: no answer any more
  3 connections, 60000 bytes up, 5000 down, buffers of 16384
  2414 accidents, but these are enough:
    packet 65 is damaged
    packet 110 is damaged
```

## Step 4: which of them matter?

2,414 accidents. Nobody can look through that. But two of them are enough! How does the program find that out?

`net.c` keeps a list of everything that went wrong. This list can be played again, without any randomness. And then we try to leave something out:

```c
int shrink(struct world *w, struct plan p, enum result wrong, struct event script[SCRIPT]) {
    struct event less[SCRIPT];
    p.script = less;
    int n = w->net.nscript;
    memcpy(script, w->net.script, (size_t)n * sizeof script[0]);
    for (int step = n; step > 0;) {
        bool better = false;
        for (int at = 0; at < n;) {                     /* leave out `step` of them, beginning here */
            int gone = at + step < n ? step : n - at;
            memcpy(less, script, (size_t)at * sizeof less[0]);
            memcpy(less + at, script + at + gone, (size_t)(n - at - gone) * sizeof less[0]);
            p.nscript = n - gone;
            if (attempt(w, &p) == wrong) {
                n -= gone;
                memcpy(script, less, (size_t)n * sizeof script[0]);
                better = true;
            } else {
                at += step;
            }
        }
        if (!better || step > n) step = step > n ? n : step / 2;
    }
    return n;
}
```

First it leaves out all of them, then half, then a quarter, and so on, down to single ones. If the same thing still goes wrong, these accidents weren't needed. In the end, none of them can be left out any more.

Now you can think about it. The two packets go in opposite directions, so a piece of data is missing on **both** sides. On both, the clock runs out, and `nxt` goes back. From now on, each side answers with `seq` = `nxt`, a number that's **old** for the other one. What's old gets thrown away, together with the ACK in it, and is answered with an ACK, which has an old number as well.

They hear each other all the time, and neither ever finds out that its data has arrived. After twelve attempts, one gives up.

`max` is right, because it never goes back.

## Step 5: two real ones

We put that bug in ourselves. The search also found two in our own program, which had already passed all tests:

**Seed 2399: it never ends.** The receiver remembers at most 8 gaps. If all places were taken and then the missing first piece came, it was refused: "too many gaps". But only this piece could have closed them! It was sent again and again, and refused each time. Five late packets were enough. Now the piece that's furthest away has to go.

**Seed 774: a promise was broken.** A single byte asks whether there's room, and is accepted, because a little has been read in the meantime. But we hadn't told the other side about this room yet. Then `want` was one further than `edge`, the difference was -1, and in 16 bits that's a window of 65,535 bytes. The invariant noticed it, long before any data was lost.

Would you have thought of either of these? We didn't. Both are tests in `test_tcp.c` now, with a handful of lines each. The seed finds a bug, but the small test keeps it away.

## Step 6: what does it mean if nothing's found?

It means that 20,000 networks weren't enough to break it. Not more, and not less. So the CI tries 10,000 **others** with each push, because its seed is the number of the run. Over the months, that adds up.

But the machine only finds what you ask for. If no invariant says that a connection should be fast, nobody complains about a slow one. You read about such a case in the last lesson.

## Practice

**1.** Put back the bug with the gaps: in `add_early`, always return `false` when all places are taken. Which tests find it, and how fast?

:::hint
Run `ctest` first, and then `pyrewire search -s 2399 -N 1`.
:::

:::answer
`test_tcp` finds it at once, but only because it now has a test for it. `test_ways` doesn't, because its conversation never has 8 gaps. `search` needs almost 2,400 networks, which takes a few seconds.
:::

**2.** Why doesn't `shrink` ask whether **anything** goes wrong, but whether **the same thing** goes wrong?

:::answer
If you leave out accidents, another bug could show up. Then the list would shrink towards that one, and in the end you'd explain the wrong bug.
:::

**3.** Which invariant would have found the slow recovery of F4.4?

:::answer
For example: "if a segment is lost and at least three later ones arrive, it's sent again before the clock runs out". That's harder to write down than a condition on numbers. A simple way is an upper limit for the time of a known transfer. `test_narrow` does that.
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
add_library(sim STATIC sim/net.c sim/search.c sim/world.c)
target_include_directories(sim PUBLIC sim)
target_link_libraries(sim PUBLIC core)

add_executable(pyrewire app/main.c)
target_link_libraries(pyrewire PRIVATE sim)

enable_testing()
set(TESTS wire tcp world ways)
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

:::solution sim/net.h and sim/net.c
```c
// net.h - a network that loses, doubles, damages and delays packets. The same seed gives the same accidents.
#ifndef NET_H
#define NET_H
#include "wire.h"
#include <stdio.h>

enum { IN_FLIGHT = 2048 };
enum { SCRIPT = 5000 };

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

enum accident { LOSE, TWICE, DAMAGE, LATE };

struct event {                          /* what happened to packet number n */
    uint32_t n;
    enum accident what;
    uint64_t delay;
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
    struct event script[SCRIPT];        /* everything that went wrong, or that should */
    int nscript;
    bool replay;                        /* only do what's in the script */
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
    uint32_t number = n->sent++;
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
    if (n->replay) {
        lost = twice = damaged = false;
        late = 0;
        for (int i = 0; i < n->nscript; i++) {
            const struct event *e = &n->script[i];
            if (e->n != number) continue;
            if (e->what == LOSE) lost = true;
            else if (e->what == TWICE) twice = true;
            else if (e->what == DAMAGE) damaged = true;
            else late = e->delay;
        }
    } else {
        struct event e[] = { { number, LOSE, 0 }, { number, TWICE, 0 }, { number, DAMAGE, 0 }, { number, LATE, late } };
        bool did[] = { lost, twice, damaged, late > 0 };
        for (int i = 0; i < 4; i++)
            if (did[i] && n->nscript < SCRIPT) n->script[n->nscript++] = e[i];
    }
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

:::solution sim/search.h and sim/search.c
```c
// search.h - tries one network after the other, and makes what goes wrong as small as possible
#ifndef SEARCH_H
#define SEARCH_H
#include "world.h"

/* Everything about this network and this talk follows from the seed. */
struct plan plan_from_seed(uint64_t seed);

/* Throws out accidents as long as the same thing still goes wrong. Returns how many are left in `script`. */
int shrink(struct world *w, struct plan p, enum result wrong, struct event script[SCRIPT]);

/* Prints what it finds. 0 if everything is fine. */
int search(uint64_t first, int count);

#endif
```

```c
// search.c - tries one network after the other, and makes what goes wrong as small as possible
#include "search.h"
#include <stdlib.h>
#include <string.h>

struct plan plan_from_seed(uint64_t seed) {
    static const uint32_t sizes[] = { 0, 1, 100, 1460, 1461, 5000, 60000, 200000 }, rooms[] = { 1, 100, 1460, 3000, 16384, 65535 };
    uint64_t r = seed;
#define UP_TO(n) (net_random(&r) % (n))
    struct plan p = { .seed = seed, .talks = 1 + (int)UP_TO(3), .up = sizes[UP_TO(8)], .down = sizes[UP_TO(8)], .room = rooms[UP_TO(6)], .patience = 100000 * (uint64_t)SECOND };
    p.road = (struct road){ .lose = (int)UP_TO(100), .twice = (int)UP_TO(100), .damage = (int)UP_TO(30), .delay = UP_TO(200000), .jitter = UP_TO(100000) };
    if (UP_TO(3) == 0) p.road.rate = 20000 + UP_TO(1000000), p.road.queue = 3000 + (uint32_t)UP_TO(60000);
    if (UP_TO(4) == 0) p.sips = 100 + (uint32_t)UP_TO(3000);
#undef UP_TO
    if (p.room < 1000 && p.up > 1000) p.up = 1000;      /* byte by byte takes long, and shows nothing new */
    if (p.room < 1000 && p.down > 1000) p.down = 1000;
    return p;
}

static enum result attempt(struct world *w, const struct plan *p) {
    world_open(w, p);
    enum result r = world_run(w);
    world_close(w);
    return r;
}

int shrink(struct world *w, struct plan p, enum result wrong, struct event script[SCRIPT]) {
    struct event less[SCRIPT];
    p.script = less;
    int n = w->net.nscript;
    memcpy(script, w->net.script, (size_t)n * sizeof script[0]);
    for (int step = n; step > 0;) {
        bool better = false;
        for (int at = 0; at < n;) {                     /* leave out `step` of them, beginning here */
            int gone = at + step < n ? step : n - at;
            memcpy(less, script, (size_t)at * sizeof less[0]);
            memcpy(less + at, script + at + gone, (size_t)(n - at - gone) * sizeof less[0]);
            p.nscript = n - gone;
            if (attempt(w, &p) == wrong) {
                n -= gone;
                memcpy(script, less, (size_t)n * sizeof script[0]);
                better = true;
            } else {
                at += step;
            }
        }
        if (!better || step > n) step = step > n ? n : step / 2;
    }
    return n;
}

int search(uint64_t first, int count) {
    static const char *names[] = { "is lost", "comes twice", "is damaged", "comes later" };
    struct world *w = malloc(sizeof *w);
    if (!w) return 1;
    uint64_t packets = 0, accidents = 0, bytes = 0;
    for (uint64_t seed = first; seed < first + (uint64_t)count; seed++) {
        struct plan p = plan_from_seed(seed);
        enum result r = attempt(w, &p);
        packets += w->net.sent;
        accidents += w->net.lost + w->net.doubled + w->net.damaged + w->net.crowded;
        bytes += (p.up + p.down) * (uint64_t)p.talks;
        if (r == FINISHED) continue;

        struct event script[SCRIPT];
        int before = w->net.nscript;
        printf("seed %llu: %s%s%s\n", (unsigned long long)seed, result_text(r), w->problem ? ": " : "", w->problem ? w->problem : "");
        printf("  %d connections, %u bytes up, %u down, buffers of %u\n", p.talks, p.up, p.down, p.room);
        int n = before < SCRIPT ? shrink(w, p, r, script) : 0;
        if (n > 0) printf("  %d accidents, but these are enough:\n", before);
        for (int i = 0; i < n; i++) {
            printf("    packet %u %s", script[i].n + 1, names[script[i].what]);
            if (script[i].what == LATE) printf(" by %.1f ms", (double)script[i].delay / 1e3);
            printf("\n");
        }
        free(w);
        return 1;
    }
    printf("%d networks, %llu packets, %llu accidents, %llu bytes: everything arrived as it was sent\n", count, (unsigned long long)packets,
           (unsigned long long)accidents, (unsigned long long)bytes);
    free(w);
    return 0;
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
    const struct event *script;         /* replay these accidents and no others; NULL: by chance */
    int nscript;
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
    if (p->script) {
        memcpy(w->net.script, p->script, (size_t)p->nscript * sizeof p->script[0]);
        w->net.nscript = p->nscript;
        w->net.replay = true;
    }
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
            w->problem = conn_problem(c);
            if (w->problem) return BROKEN_PROMISE;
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
#include "search.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int usage(void) {
    fprintf(stderr, "usage: pyrewire sim [options]       two computers and a bad network\n"
                    "       pyrewire search [-s SEED] [-N COUNT]   one network after the other\n"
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
    return usage();
}
```
:::

:::solution tests/test_ways.c
```c
// Every way in which a small conversation can go: each packet may arrive in any order, get lost or come twice.
#include "check.h"
#include "tcp.h"
#include <stdlib.h>

enum { FLYING = 12, DEEPEST = 200, UP = 150, DOWN = 70 };

/* ---- all ways, one after the other ---- */

/* A way is a list of decisions. next_way counts it up like a number whose digits have different sizes. */
struct ways {
    int taken[DEEPEST], options[DEEPEST];
    int at, length;
};

static int choose(struct ways *w, int options) {
    if (options == 1) return 0;
    if (w->at == w->length) {
        if (w->length == DEEPEST) {
            printf("a way without an end\n");
            exit(1);
        }
        w->taken[w->length] = 0;
        w->options[w->length++] = options;
    }
    return w->taken[w->at++];
}

static bool next_way(struct ways *w) {
    while (w->length > 0 && ++w->taken[w->length - 1] == w->options[w->length - 1]) w->length--;
    w->at = 0;
    return w->length > 0;
}

/* ---- a tiny world ---- */

struct letter {
    int to;
    struct segment s;
    uint8_t data[64];
};

struct small {
    struct conn *ends[2];
    struct letter flying[FLYING];
    int n;
    uint8_t got[2][UP + 1];
    uint32_t ngot[2];
    uint64_t now;
};

static struct conn_setup setup(int side) {
    return (struct conn_setup){ .local = (uint32_t)side + 1, .remote = 2 - (uint32_t)side, .local_port = 7, .remote_port = 7,
                                .first = side == 0 ? 0xffffffe0u : 100, .room = 160, .mss = 64 };
}

static void collect(struct small *w) {
    for (int side = 0; side < 2; side++) {
        struct conn *c = w->ends[side];
        if (!c) continue;
        w->ngot[side] += conn_read(c, w->got[side] + w->ngot[side], UP + 1 - w->ngot[side]);
        struct segment s;
        uint8_t room[PACKET];
        while (conn_output(c, w->now, &s, room)) {
            if (w->n == FLYING) continue;               /* the network is full, so this one is lost */
            struct letter *l = &w->flying[w->n++];
            *l = (struct letter){ .to = 1 - side, .s = s };
            if (s.size > 0) memcpy(l->data, s.data, s.size);
        }
    }
}

static void arrive(struct small *w, int which, bool stays) {
    struct letter l = w->flying[which];
    if (!stays) memmove(&w->flying[which], &w->flying[which + 1], (size_t)(--w->n - which) * sizeof l);
    l.s.data = l.data;
    if (w->ends[l.to]) {
        conn_input(w->ends[l.to], &l.s, w->now);
    } else if ((l.s.flags & (SYN | ACK)) == SYN) {
        struct conn_setup s = setup(1);
        w->ends[1] = conn_answer(&s, &l.s);
        for (uint8_t i = 0; i < DOWN; i++) conn_write(w->ends[1], &i, 1);
        conn_close(w->ends[1]);
    }
}

static bool over(const struct small *w) {
    for (int side = 0; side < 2; side++)
        if (!w->ends[side] || (w->ends[side]->state != CLOSED && w->ends[side]->state != TIME_WAIT)) return false;
    return true;
}

/* One way from the beginning to the end. The network may do `losses` and `doubles` bad things, and let a later
   packet overtake `swaps` times. */
static const char *walk(struct ways *ways, int losses, int doubles, int swaps) {
    static struct small w;
    const char *problem = NULL;
    struct conn_setup s = setup(0);
    memset(&w, 0, sizeof w);
    w.now = SECOND;
    w.ends[0] = conn_connect(&s);
    for (uint8_t i = 0; i < UP; i++) conn_write(w.ends[0], &i, 1);
    conn_close(w.ends[0]);
    for (int steps = 0; !problem; steps++) {
        collect(&w);
        for (int side = 0; side < 2 && !problem; side++)
            if (w.ends[side]) problem = conn_problem(w.ends[side]);
        if (problem || over(&w)) break;
        if (steps == 500) problem = "it never ends";
        w.now += 1000;
        if (w.n == 0) {                                 /* nothing on the way: the next clock rings */
            uint64_t next = 0;
            for (int side = 0; side < 2; side++)
                if (w.ends[side] && w.ends[side]->timer > 0 && (next == 0 || w.ends[side]->timer < next)) next = w.ends[side]->timer;
            if (next == 0) problem = "stuck";
            if (next > w.now) w.now = next;
            for (int side = 0; side < 2; side++)
                if (w.ends[side]) conn_timer(w.ends[side], w.now);
            continue;
        }
        int which = swaps > 0 ? choose(ways, w.n) : 0;
        swaps -= which > 0;
        int fate = choose(ways, 1 + (losses > 0) + (doubles > 0));
        if (fate == 1 && losses > 0) {
            losses--;
            memmove(&w.flying[which], &w.flying[which + 1], (size_t)(--w.n - which) * sizeof w.flying[0]);
        } else {
            doubles -= fate > 0;
            arrive(&w, which, fate > 0);
        }
    }
    if (!problem && (w.ngot[1] != UP || w.ngot[0] != DOWN)) problem = "something is missing, or too much";
    for (uint32_t i = 0; i < UP && !problem; i++)
        if (w.got[1][i] != i || (i < DOWN && w.got[0][i] != i)) problem = "wrong data";
    conn_free(w.ends[0]);
    conn_free(w.ends[1]);
    return problem;
}

static void test_all_ways(int losses, int doubles, int swaps) {
    static struct ways w;
    const char *problem;
    long n = 0;
    w.at = w.length = 0;
    do {
        problem = walk(&w, losses, doubles, swaps);
        n++;
    } while (!problem && next_way(&w));
    printf("%d lost, %d doubled, %d overtaken: %ld ways%s%s\n", losses, doubles, swaps, n, problem ? ", and the last one is wrong: " : "", problem ? problem : "");
    CHECK(problem == NULL);
}

int main(void) {
    test_all_ways(3, 0, 0);
    test_all_ways(2, 1, 1);
    test_all_ways(1, 0, 3);
    test_all_ways(1, 1, 2);
    return check_result();
}
```
:::

:::solution tests/test_world.c
```c
// Two computers and a network: whatever it does, the same bytes have to come out.
#include "check.h"
#include "world.h"
#include "search.h"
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

static void test_bad(void) {
    struct plan p = quiet();
    p.road = (struct road){ .lose = 100, .twice = 100, .damage = 50, .delay = 20000, .jitter = 50000 };
    for (p.seed = 1; p.seed <= 50; p.seed++) CHECK_INT(run(&p), FINISHED);
}

static void test_slow_reader(void) {
    struct plan p = quiet();
    p.sips = 700;
    CHECK_INT(run(&p), FINISHED);
    p.road.lose = 50;
    CHECK_INT(run(&p), FINISHED);
}

/* 20 downloads share a narrow road. They need 8 s if nothing is wasted, and should get close to that. */
static void test_narrow(void) {
    struct plan p = quiet();
    p.road.rate = 500000;
    p.road.queue = 30000;
    p.talks = 20;
    p.down = 200000;
    CHECK_INT(run(&p), FINISHED);
    CHECK(w.now < 11 * SECOND);
}

static void test_search(void) {
    for (uint64_t seed = 1; seed <= 300; seed++) {
        struct plan p = plan_from_seed(seed);
        enum result r = run(&p);
        CHECK_INT(r, FINISHED);
        if (r != FINISHED) printf("  with seed %llu\n", (unsigned long long)seed);
    }
}

/* The network can be told to do exactly the same again, and nothing else. */
static void test_replay(void) {
    static struct event script[SCRIPT];
    struct plan p = quiet();
    p.road.lose = 50;
    p.road.jitter = 10000;
    CHECK_INT(run(&p), FINISHED);
    uint32_t sent = w.net.sent, lost = w.net.lost;
    uint64_t end = w.now;
    memcpy(script, w.net.script, sizeof script);
    p.script = script;
    p.nscript = w.net.nscript;
    CHECK_INT(run(&p), FINISHED);
    CHECK_INT(w.net.sent, sent);
    CHECK_INT(w.net.lost, lost);
    CHECK_INT(w.now, end);
}

int main(void) {
    test_quiet();
    test_strangers();
    test_bad();
    test_slow_reader();
    test_narrow();
    test_search();
    test_replay();
    return check_result();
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
```
:::

## Self-check

> [!CHECK]
> - What's the difference between a test and an invariant?
> - What does trying all ways prove, and what doesn't it prove?
> - What makes it possible to leave out accidents and play the rest again?
> - Why does a bug that was found by a seed still get a small test?

## Checkpoint

The program survives a network that's only careless. Next: [F4.6: Strangers who lie](/tracks/c-full-scale/f4-6-strangers-who-lie), where somebody **wants** it to fail.
