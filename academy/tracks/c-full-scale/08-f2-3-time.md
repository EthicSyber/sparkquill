---
title: "F2.3: Time"
group: "Level 2: Running (torchgate)"
summary: Give every wait an end - a heap of deadlines, limits that slow visitors can't stretch, and idle connections that cost almost nothing.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, secure-coding, algorithms]
---
## What you'll build

A visitor who sends one header each second, forever, is thrown out after ten seconds, even though something arrives all the time:

```text
$ slow 8080 200
second 1: 200 connections
second 2: 200 connections
...
second 12: 200 connections
second 13: 0 connections
```

And for everybody else, nothing changes meanwhile:

```text
$ curl -w '%{time_total}\n' http://127.0.0.1:8080/
hello from 127.0.0.1:9001
0.000462
```

## What you'll learn

- **Slowloris**: how one laptop can stop a server without sending much
- A heap that always has the next deadline at hand
- Which limits a server needs, and why "nothing arrived for 30 seconds" isn't enough
- A clock that tests can turn forward

## Break it: 200 visitors who never finish

The program from the last lesson, with one restriction. `ulimit -n 100` allows it 100 open files, so that we don't need thousands of connections. Real limits are higher, and real attackers have more than 200 connections:

```text
$ (ulimit -n 100; ./torchgate -l 127.0.0.1:8080 -b 127.0.0.1:9001) &
$ slow 8080 200 &
$ curl -m 2 http://127.0.0.1:8080/; echo "exit $?"
exit 28
```

`slow` opens 200 connections, begins a request on each, and then sends `X: 1` once a second. It never sends the empty line. That's 1,200 bytes a second, less than a phone call. And the gateway is out of service for as long as the attacker likes.

This attack is called **Slowloris**. It's from 2009, and it stopped large web servers. The visitor does nothing that's forbidden. They're only slow.

> [!PITFALL]
> `tools/slow.c` can only reach `127.0.0.1`. Leave it that way. Trying this on a server that isn't yours is a crime in most countries, even "just to see".

## Step 1: many deadlines, one question

Every connection needs a deadline. With 10,000 connections, the loop has to know two things in each round: how long may I sleep, and whose time is up?

Looking through all of them each time would be 10,000 steps for each round. A sorted list makes finding easy and changing expensive, and deadlines change with every request. A **heap** is in between: the earliest one is always at the top, and a change takes about 13 steps for 10,000 entries.

A heap is an array with one rule: the entry at place `n` is never later than the ones at `2n` and `2n + 1`. Nothing else is sorted. When a deadline changes, it moves up or down until the rule is true again:

```c
/* Moves t from this place to where it belongs. */
static void settle(struct timers *h, struct timer *t, size_t place) {
    while (place > 1 && at(h, place / 2)->when > t->when) {
        put(h, at(h, place / 2), place);
        place /= 2;
    }
    for (size_t child; (child = place * 2) <= h->count; place = child) {
        if (child < h->count && at(h, child + 1)->when < at(h, child)->when) child++;
        if (at(h, child)->when >= t->when) break;
        put(h, at(h, child), place);
    }
    put(h, t, place);
}
```

Each timer knows its own place in the heap. That's why one can be cancelled without searching for it:

```c
void timers_cancel(struct timers *h, struct timer *t) {
    if (t->place == 0) return;
    size_t place = t->place;
    struct timer *last = at(h, h->count--);
    t->place = 0;
    if (last != t) settle(h, last, place);
}
```

The last entry fills the gap and then finds its place.

How do you test a heap? With a second version that's too simple to be wrong. 100,000 random steps go to the heap and to a plain search through all timers, and both have to give the same answer:

```c
/* 100,000 random steps with the heap and with a plain search through all of them. They have to agree. */
static void test_timers(void) {
    static struct timer list[TIMERS];
    struct timers h = { 0 };
    uint32_t random = 1;
    int wrong = 0;
    for (int step = 0; step < 100000; step++) {
        random = random * 1664525 + 1013904223;
        struct timer *t = &list[(random >> 8) % TIMERS];
        int64_t when = random >> 20;
        if (random >> 31) {
            if (!timers_set(&h, t, when)) wrong++;
        } else if (random >> 30 & 1) {
            timers_cancel(&h, t);
        } else {
            struct timer *first = NULL;
            for (int i = 0; i < TIMERS; i++)
                if (list[i].place != 0 && (!first || list[i].when < first->when)) first = &list[i];
            if (timers_wait(&h, 0) != (first ? first->when : -1)) wrong++;
            if (first && timers_due(&h, first->when - 1)) wrong++;
            int64_t expected = first ? first->when : 0;
            struct timer *due = timers_due(&h, expected);
            if (!due != !first || (due && (due->when != expected || due->place != 0))) wrong++;
        }
    }
    CHECK_INT(wrong, 0);
    timers_free(&h);
}
```

The numbers come from three lines of arithmetic with a fixed start, so a failure happens again in the next run.

## Step 2: the loop gets a clock

Two lines are new in `loop_round`: how long to sleep at most, and whose time is up afterwards.

```c
void loop_round(struct loop *l, int most) {
    int64_t wait = timers_wait(&l->timers, l->clock());
    if (wait >= 0 && (most < 0 || wait < most)) most = (int)(wait < 60000 ? wait : 60000);
    size_t count = l->count;                            /* new ones have to wait for the next round */
    int n = poll(l->fds, (nfds_t)count, most);
    l->now = l->clock();
    for (size_t i = 0; i < count && n > 0; i++) {
        if (l->fds[i].revents == 0) continue;
        n--;
        struct watch *w = l->watches[i];
        if (!w) continue;                               /* an earlier one has ended it in this round */
        short events = (short)(l->fds[i].revents & (w->want | POLLERR | POLLHUP));
        if (events != 0) w->ready(w, events);
    }
    for (struct timer *t; (t = timers_due(&l->timers, l->now)) != NULL;) t->fire(t);
    close_gaps(l);
    collect_garbage(l);
}
```

`l->now` is read once in each round. So everything in one round has the same time, and we don't ask the system again for each connection.

The clock is `CLOCK_MONOTONIC`. The clock on your wall can be set back, by hand or by the network, and then all deadlines would be an hour late. This one only goes forward.

And `clock` is a function pointer, for a reason you'll see in step 5.

## Step 3: which waits need an end?

All of them. There's one timer for each connection, and its meaning depends on the phase:

| Limit | Default | Ends |
|---|---|---|
| `head` | 10 s | a request that doesn't get finished: `408` |
| `idle` | 60 s | a connection nobody uses, without a word |
| `connect` | 2 s | trying to reach a server: `504` |
| `stall` | 30 s | an exchange in which nothing moves |
| `LINGER` | 1 s | waiting for the visitor to say goodbye |

```c
static void time_is_up(struct timer *t) {
    struct conn *c = OWNER(t, struct conn, timer);
    switch (c->phase) {
    case HEAD:
        refuse(c, 408, "Request Timeout", "The request took too long.\n", "too slow");
        break;
    case CONNECT:
        answer(c, 504, "Gateway Timeout", "The server can't be reached.\n");
        break;
    case ANSWER:
        if (!c->x->up.done) {
            refuse(c, 408, "Request Timeout", "The request took too long.\n", "too slow");
        } else {
            answer(c, 504, "Gateway Timeout", "The server took too long.\n");
        }
        break;
    case BODY: cut(c); return;
    case IDLE:
    case LAST:
    case GOODBYE: end(c); return;
    }
    step(c);
}
```

Look at `head`. The deadline is set when the first byte arrives, and **no later byte moves it**. Slowloris works against servers that begin to count again with each byte. "Nothing for ten seconds" can be stretched forever. "Ten seconds for all of it" can't.

For bodies that rule doesn't work, because a large file may take an hour. So there, something has to move. But one byte every 29 seconds is also something. That's why this part of `work` counts:

```c
    x->moved += up + down;
    bool their_turn = buf_used(&x->to_client) > 0 || !x->up.done;
    if (c->phase != CONNECT && (their_turn ? x->moved >= PACE : up + on + down > 0)) {
        x->moved = 0;
        deadline(c, c->gate->limits.stall);
    }
```

When it's the visitor's turn, 1,024 bytes have to move in each 30 seconds. The worst phone connection can do that. When it's the server's turn, one byte is enough: it's our server, and we trust it.

## Step 4: idle has to be cheap

Browsers open connections in advance and leave them open. Most connections do nothing most of the time. An exchange with four buffers has 64 KB. For 10,000 connections, that would be 640 MB for silence.

So the memory belongs to the request, and not to the connection. `client_ready` creates the `struct exchange` with the first byte, and `finish` gives it back. What stays is a `struct conn` of 160 bytes. Measured with 5,000 idle connections: the program needed 5.3 MB before, and 6.4 MB with them.

There's a detail in `client_ready`. The exchange comes from `malloc`, and only the part before the buffers is set to zero. The buffers don't need it, because `start` and `end` say what's valid, and clearing 64 KB for each small request would cost more than the request.

And at some point it's enough. With `limits.connections`, the listener is forgotten until somebody leaves:

```c
static void accept_ready(struct watch *w, short events) {
    struct gate *g = OWNER(w, struct gate, listener);
    (void)events;
    for (int i = 0; i < 64; i++) {                      /* then the others get their turn */
        if (g->open >= (size_t)g->limits.connections) {
            loop_want(g->loop, w, 0);                   /* full: the rest wait in the queue of the system */
            return;
        }
        struct conn *c = calloc(1, sizeof *c);
        if (!c) return;
        c->client = (struct watch){ .fd = net_accept(w->fd, c->address, sizeof c->address), .ready = client_ready };
        if (c->client.fd < 0) {
            /* No more files allowed: the visitor stays in the queue, and asking again at once would only burn time. */
            if ((errno == EMFILE || errno == ENFILE) && g->open > 0) loop_want(g->loop, w, 0);
            free(c);
            return;
        }
        c->gate = g;
        c->timer.fire = time_is_up;
        c->next = g->conns;
        if (g->conns) g->conns->before = c;
        g->conns = c;
        g->open++;
        if (!loop_want(g->loop, &c->client, POLLIN) || !deadline(c, g->limits.head)) end(c);
    }
}
```

Newcomers then wait in a queue of the system, and nothing is lost. Without this, the program would run out of files. `accept` would fail with `EMFILE`, `poll` would report the same visitor again at once, and the processor would run hot while nothing happens.

## Step 5: test ten minutes in a blink

Nobody runs tests that take 30 seconds each. In the test, time only passes when we say so:

```c
void world_wait(struct world *w, int64_t ms) {
    while (ms > 0) {
        int64_t step = ms < 1000 ? ms : 1000;
        fake_now += step;
        ms -= step;
        world_turn(w);
    }
}
```

```c
static void test_slow_visitor(void) {
    world_open(&w, limits);
    int quiet = visitor(&w), slow = visitor(&w);
    say(&w, slow, "GET / HTTP/1.1\r\n");
    for (int i = 0; i < 9; i++) {
        world_wait(&w, 1000);
        say(&w, slow, "X: 1\r\n");                      /* always busy, and still it gets no more time */
    }
    CHECK_TEXT(hear(&w, slow), "");
    world_wait(&w, 1000);
    CHECK(begins(hear(&w, slow), "HTTP/1.1 408 Request Timeout\r\n"));
    CHECK_TEXT(hear(&w, quiet), "(closed)");
    world_wait(&w, 1000);
    CHECK_INT(w.gate.open, 0);                          /* although the visitor hasn't closed its side */
    close(quiet);
    close(slow);

    int upload = visitor(&w);
    say(&w, upload, "POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 100000\r\n\r\n");
    int s = served(&w, 0);
    for (int i = 0; i < 31; i++) {
        say(&w, upload, "x");
        world_wait(&w, 1000);
    }
    CHECK(begins(hear(&w, upload), "HTTP/1.1 408 Request Timeout\r\n"));
    CHECK(ends(hear(&w, s), "(closed)"));
    close(upload);
    close(s);
    world_close(&w);
}
```

In this test, 42 seconds go by. In reality it's a fraction of a second. And there's no "it usually works if the computer isn't busy".

## Step 6: limits from outside

Different places need different numbers, so they can be set: `-o head=5000 -o connections=2000`. `set_limit` has a table of names, and it's picky. `strtol` alone would read `5s` as 5, and somebody would wonder why every request is refused after 5 milliseconds.

## Practice

**1.** Why does a too-slow request get an answer (`408`), and an idle connection doesn't?

:::answer
On an idle connection, nobody has asked anything. An answer without a question would be read by the browser as the answer to its **next** request. Closing without a word is right, and browsers know what to do.
:::

**2.** One address can still take all 10,000 connections. Allow each address at most `limits.each` of them.

:::hint
Go through `g->conns` when a visitor arrives. Is that fast enough? Think about when it happens, and how often.
:::

:::solution
Add `each` to `struct limits`, to `DEFAULT_LIMITS` (100 is a good start) and to the table in `main.c`. In `accept_ready`, right after `net_accept` has worked:

```c
int same = 0;
for (const struct conn *other = g->conns; other; other = other->next) same += strcmp(other->address, c->address) == 0;
if (same >= g->limits.each) {
    close(c->client.fd);
    free(c);
    continue;
}
```

It takes 10,000 steps for each new connection when the gateway is full, which is some microseconds. A hash table like the one in [F1.3](/tracks/c-full-scale/f1-3-conversations) would be faster. Measure first whether you need it.

And be careful with the number. A whole school or a mobile network can share one address.
:::

**3.** Why is there no limit for a whole exchange, such as "five minutes and that's it"?

:::answer
Because honest downloads can take longer. A limit should separate slow **behavior** from large **work**. The pace does that, and a total time doesn't.
:::

## The files

:::solution CMakeLists.txt
```cmake
cmake_minimum_required(VERSION 3.20)
project(torchgate VERSION 1.0.0 LANGUAGES C)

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
find_package(Threads REQUIRED)

# The core decides. It gets bytes and gives answers, and never touches a socket or a clock.
add_library(core STATIC core/buf.c core/http.c core/timers.c)
target_include_directories(core PUBLIC core)

# Everything with sockets, but without main: the tests use it too.
add_library(gate STATIC app/loop.c app/net.c app/gate.c)
target_include_directories(gate PUBLIC app)
target_link_libraries(gate PUBLIC core)

add_executable(torchgate app/main.c)
target_link_libraries(torchgate PRIVATE gate)
install(TARGETS torchgate)

add_executable(backend tools/backend.c)
target_link_libraries(backend PRIVATE gate Threads::Threads)
add_executable(slow tools/slow.c)
target_link_libraries(slow PRIVATE gate)

enable_testing()
foreach(name http core)
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE core)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
add_library(world STATIC tests/world.c)
target_include_directories(world PUBLIC tests)
target_link_libraries(world PUBLIC gate)
foreach(name gate)
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE world)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
```
:::

:::solution core/timers.h and core/timers.c
```c
// timers.h - many deadlines, and always the next one at hand
#ifndef TIMERS_H
#define TIMERS_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct timer {
    int64_t when;                       /* milliseconds */
    void (*fire)(struct timer *t);
    size_t place;                       /* where it is in the heap, counted from 1; 0 if it isn't set */
};

struct timers {
    struct timer **heap;
    size_t count, room;
};

/* Sets a timer, or moves one that's already set. false if there's no memory. */
bool timers_set(struct timers *h, struct timer *t, int64_t when);
void timers_cancel(struct timers *h, struct timer *t);

/* Takes out the earliest one that is due. NULL if there's none. */
struct timer *timers_due(struct timers *h, int64_t now);

/* Milliseconds until the earliest one, or -1 if none is set. */
int64_t timers_wait(const struct timers *h, int64_t now);
void timers_free(struct timers *h);

#endif
```

```c
// timers.c - a binary heap. The timer at place n is never later than the ones at 2n and 2n + 1.
#include "timers.h"
#include <stdlib.h>

static void put(struct timers *h, struct timer *t, size_t place) {
    h->heap[place - 1] = t;
    t->place = place;
}

static struct timer *at(const struct timers *h, size_t place) { return h->heap[place - 1]; }

/* Moves t from this place to where it belongs. */
static void settle(struct timers *h, struct timer *t, size_t place) {
    while (place > 1 && at(h, place / 2)->when > t->when) {
        put(h, at(h, place / 2), place);
        place /= 2;
    }
    for (size_t child; (child = place * 2) <= h->count; place = child) {
        if (child < h->count && at(h, child + 1)->when < at(h, child)->when) child++;
        if (at(h, child)->when >= t->when) break;
        put(h, at(h, child), place);
    }
    put(h, t, place);
}

bool timers_set(struct timers *h, struct timer *t, int64_t when) {
    if (t->place == 0) {
        if (h->count == h->room) {
            size_t room = h->room ? h->room * 2 : 64;
            struct timer **heap = realloc(h->heap, room * sizeof *heap);
            if (!heap) return false;
            h->heap = heap;
            h->room = room;
        }
        put(h, t, ++h->count);
    }
    t->when = when;
    settle(h, t, t->place);
    return true;
}

void timers_cancel(struct timers *h, struct timer *t) {
    if (t->place == 0) return;
    size_t place = t->place;
    struct timer *last = at(h, h->count--);
    t->place = 0;
    if (last != t) settle(h, last, place);
}

struct timer *timers_due(struct timers *h, int64_t now) {
    if (h->count == 0 || at(h, 1)->when > now) return NULL;
    struct timer *t = at(h, 1);
    timers_cancel(h, t);
    return t;
}

int64_t timers_wait(const struct timers *h, int64_t now) {
    if (h->count == 0) return -1;
    return at(h, 1)->when > now ? at(h, 1)->when - now : 0;
}

void timers_free(struct timers *h) {
    free(h->heap);
    *h = (struct timers){ 0 };
}
```
:::

:::solution app/gate.h and app/gate.c
```c
// gate.h - takes requests and passes them on to the servers behind it
#ifndef GATE_H
#define GATE_H
#include "loop.h"
#include "net.h"
#include <stdio.h>

struct limits {                         /* times in milliseconds */
    int head;                           /* for the whole head of a request */
    int idle;                           /* between two requests */
    int connect;                        /* to reach a server */
    int stall;                          /* without a single byte in either direction */
    int connections;
};

extern const struct limits DEFAULT_LIMITS;

struct gate {
    struct loop *loop;
    struct limits limits;
    struct place server;
    FILE *log;                          /* one line for each request, or NULL */
    struct watch listener;
    struct conn *conns;                 /* a list of all of them */
    size_t open;
};

/* Fill in loop, limits, server and log first. */
bool gate_open(struct gate *g, const struct place *listen);

void gate_close(struct gate *g);

#endif
```

```c
// gate.c - the life of a connection, from the first byte to the last
#define _POSIX_C_SOURCE 200809L
#include "gate.h"
#include "http.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

const struct limits DEFAULT_LIMITS = {
    .head = 10000, .idle = 60000, .connect = 2000, .stall = 30000, .connections = 10000,
};

enum {
    LINGER = 1000,
    PACE = 1024                         /* bytes a client has to move in each `stall`, or it's holding us up */
};

enum phase {
    IDLE,                               /* nothing has arrived since the last answer */
    HEAD,                               /* a part of the head of a request is here */
    CONNECT,                            /* waiting for the connection to a server */
    ANSWER,                             /* waiting for the head of its answer */
    BODY,                               /* passing on the answer */
    LAST,                               /* sending the last bytes to the client */
    GOODBYE                             /* all is sent; waiting for the client to close */
};

/* What a request needs. A connection that's idle doesn't have one, so it costs almost nothing. */
struct exchange {
    struct garbage garbage;
    struct conn *conn;
    struct watch server;
    struct body up, down;
    bool to_head, close, server_ended, server_broken;
    size_t client_searched, server_searched;
    int64_t began;
    int status;
    uint64_t bytes;
    size_t moved;                       /* to and from the client since the deadline was set */
    char what[128];                     /* method and target, for the log */
    struct buf from_client, to_server, from_server, to_client;
};

struct conn {
    struct garbage garbage;
    struct gate *gate;
    struct conn *next, *before;
    struct watch client;
    struct timer timer;
    struct exchange *x;
    enum phase phase;
    bool ended;                         /* the client won't send any more */
    char address[64];
};

#define OWNER(pointer, type, member) ((type *)(void *)((char *)(pointer) - offsetof(type, member)))

static void step(struct conn *c);
static void server_ready(struct watch *w, short events);

static bool deadline(struct conn *c, int ms) { return timers_set(&c->gate->loop->timers, &c->timer, c->gate->loop->now + ms); }

static void leave_server(struct conn *c) {
    struct exchange *x = c->x;
    if (x->server.fd >= 0) {
        loop_want(c->gate->loop, &x->server, 0);
        close(x->server.fd);
        x->server.fd = -1;
    }
}

static void drop_exchange(struct conn *c) {
    if (!c->x) return;
    leave_server(c);
    loop_free(c->gate->loop, &c->x->garbage);
    c->x = NULL;
}

static void write_log(struct conn *c) {
    FILE *log = c->gate->log;
    struct exchange *x = c->x;
    if (log && x->status != 0)
        fprintf(log, "%s %d %llu bytes %lld ms %s\n", c->address, x->status, (unsigned long long)x->bytes,
                (long long)(c->gate->loop->now - x->began), x->what);
    x->status = 0;
}

static void end(struct conn *c) {
    struct gate *g = c->gate;
    if (c->x) write_log(c);
    drop_exchange(c);
    timers_cancel(&g->loop->timers, &c->timer);
    loop_want(g->loop, &c->client, 0);
    close(c->client.fd);
    c->client.fd = -1;
    *(c->before ? &c->before->next : &g->conns) = c->next;
    if (c->next) c->next->before = c->before;
    g->open--;
    loop_free(g->loop, &c->garbage);
    if (g->listener.fd >= 0) loop_want(g->loop, &g->listener, POLLIN);  /* there's room again */
}

/* An answer of our own. Afterwards the connection is closed, because we may have lost our place in it. */
static void answer(struct conn *c, int status, const char *reason, const char *text) {
    struct exchange *x = c->x;
    leave_server(c);
    if (x->status == 0) x->status = status;
    x->close = true;
    c->phase = LAST;
    if (!buf_print(&x->to_client, "HTTP/1.1 %d %s\r\nContent-Type: text/plain\r\nContent-Length: %zu\r\nConnection: close\r\n\r\n",
                   status, reason, strlen(text)) ||
        (!x->to_head && !buf_print(&x->to_client, "%s", text))) c->phase = GOODBYE;
    deadline(c, c->gate->limits.stall);
}

static void refuse(struct conn *c, int status, const char *reason, const char *text, const char *problem) {
    snprintf(c->x->what, sizeof c->x->what, "refused: %s", problem);
    answer(c, status, reason, text);
}

/* It's too late for an error message, so breaking the connection is the only sign we can give. */
static void cut(struct conn *c) {
    net_cut(c->client.fd);
    end(c);
}

static void connect_server(struct conn *c) {
    struct gate *g = c->gate;
    struct exchange *x = c->x;
    x->server = (struct watch){ .fd = net_connect(&g->server), .ready = server_ready };
    if (x->server.fd >= 0 && loop_want(g->loop, &x->server, POLLOUT)) {
        c->phase = CONNECT;
        deadline(c, g->limits.connect);
    } else {
        answer(c, 502, "Bad Gateway", "The server can't be reached.\n");
    }
}

/* false if there's nothing more to do before the next event */
static bool read_request(struct conn *c) {
    struct exchange *x = c->x;
    struct buf *b = &x->from_client;
    if (buf_used(&x->to_client) > 0 || buf_used(b) == 0) return false;
    if (c->phase == IDLE) {
        c->phase = HEAD;
        deadline(c, c->gate->limits.head);
        x->began = c->gate->loop->now;
    }
    size_t size = head_size(buf_at(b), buf_used(b), &x->client_searched);
    if (size > MAX_HEAD || (size == 0 && buf_used(b) > MAX_HEAD)) {
        refuse(c, 431, "Request Header Fields Too Large", "The head of the request is too large.\n", "too large");
        return true;
    }
    if (size == 0) return false;

    struct head h;
    const char *problem = parse_request(buf_at(b), size, &h);
    if (problem) {
        refuse(c, 400, "Bad Request", "This request can't be understood.\n", problem);
        return true;
    }
    snprintf(x->what, sizeof x->what, "%.*s %.*s", (int)h.method.size, h.method.at, (int)h.target.size, h.target.at);
    x->to_head = h.method.size == 4 && memcmp(h.method.at, "HEAD", 4) == 0;
    x->close = h.close;
    x->up = body_start(&h);
    if (!write_request(&x->to_server, &h, c->address)) {
        refuse(c, 431, "Request Header Fields Too Large", "The head of the request is too large.\n", "too large");
        return true;
    }
    buf_drop(b, size);
    x->client_searched = 0;
    connect_server(c);
    return true;
}

/* Moves what belongs to the body from one buffer to the next. */
static size_t pass(struct buf *from, struct buf *to, struct body *body) {
    size_t n = buf_used(from) < buf_room(to) ? buf_used(from) : buf_room(to);
    n = body_take(body, buf_at(from), n);
    buf_add(to, buf_at(from), n);
    buf_drop(from, n);
    return n;
}

static bool read_answer(struct conn *c) {
    struct exchange *x = c->x;
    struct buf *b = &x->from_server;
    size_t size = head_size(buf_at(b), buf_used(b), &x->server_searched);
    if (size == 0 && !x->server_ended && buf_room(b) > 0) return false;

    struct head h;
    const char *problem = size == 0 ? "no answer" : parse_response(buf_at(b), size, x->to_head, &h);
    if (problem || h.status == 101) {
        answer(c, 502, "Bad Gateway", "The server gave no proper answer.\n");
        return true;
    }
    bool more = h.status < 200;         /* 100 Continue: the real answer is still to come */
    if (!more) x->close = x->close || h.framing == UNTIL_CLOSE || !x->up.done;
    if (!write_response(&x->to_client, &h, !more && x->close)) {
        if (buf_used(&x->to_client) > 0) return false;
        answer(c, 502, "Bad Gateway", "The answer of the server is too large.\n");
        return true;
    }
    buf_drop(b, size);
    x->server_searched = 0;
    if (more) return true;
    x->status = h.status;
    x->down = body_start(&h);
    c->phase = BODY;
    return true;
}

/* Sends what it can. false if the connection is broken. */
static bool flush(int fd, struct buf *b, size_t *moved) {
    while (buf_used(b) > 0) {
        ssize_t n = write(fd, buf_at(b), buf_used(b));
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return errno == EAGAIN || errno == EWOULDBLOCK;
        buf_drop(b, (size_t)n);
        *moved += (size_t)n;
    }
    return true;
}

/* Reads once. false if the connection is broken. */
static bool fill(int fd, struct buf *b, bool *ended) {
    if (buf_room(b) == 0) return true;          /* read would say 0, and that would look like the end */
    char *tail = buf_tail(b);
    ssize_t n = read(fd, tail, buf_room(b));
    if (n < 0) return errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR;
    if (n == 0) *ended = true;
    b->end += (size_t)n;
    return true;
}

/* The answer is complete and sent. */
static void finish(struct conn *c) {
    struct exchange *x = c->x;
    write_log(c);
    leave_server(c);
    if (x->close) {
        shutdown(c->client.fd, SHUT_WR);
        c->phase = GOODBYE;
        deadline(c, LINGER);
        return;
    }
    c->phase = IDLE;
    deadline(c, c->gate->limits.idle);
    if (buf_used(&x->from_client) == 0) {
        drop_exchange(c);
        return;
    }
    /* The next request is already here. */
    x->server_ended = x->server_broken = false;
    x->server_searched = 0;
    x->from_server.start = x->from_server.end = 0;
    x->bytes = 0;
    x->moved = 0;
}

/* One small part of the work. false if there's nothing to do. */
static bool work(struct conn *c) {
    struct exchange *x = c->x;
    size_t up = 0, on = 0, down = 0;    /* bytes from the client, to and from the server, and to the client */
    if (c->phase == IDLE || c->phase == HEAD) {
        if (read_request(c)) return true;
        if (!c->ended || buf_used(&x->to_client) > 0) return false;
        end(c);
        return false;
    }
    if (c->phase == CONNECT || c->phase == ANSWER || c->phase == BODY) {
        up = pass(&x->from_client, &x->to_server, &x->up);
        if (x->up.bad && c->phase != BODY) {
            refuse(c, 400, "Bad Request", "The body of the request is broken.\n", "a broken body");
            return true;
        }
        if (x->up.bad || (c->ended && !x->up.done && buf_used(&x->from_client) == 0)) {
            cut(c);
            return false;
        }
    }
    if (c->phase == ANSWER || c->phase == BODY) {
        /* A server may answer and close before it has read everything, so an error here isn't the end. */
        if (!flush(x->server.fd, &x->to_server, &on)) x->to_server.start = x->to_server.end = 0;
    }
    if (c->phase == ANSWER && read_answer(c)) return true;
    if (c->phase == BODY) {
        size_t n = pass(&x->from_server, &x->to_client, &x->down);
        x->bytes += n;
        on += n;
        if (x->server_ended && !x->server_broken && buf_used(&x->from_server) == 0 && x->down.framing == UNTIL_CLOSE) x->down.done = true;
        if (x->down.bad || (x->server_ended && buf_used(&x->from_server) == 0 && !x->down.done)) {
            cut(c);
            return false;
        }
    }
    if (!flush(c->client.fd, &x->to_client, &down)) {
        end(c);
        return false;
    }
    x->moved += up + down;
    bool their_turn = buf_used(&x->to_client) > 0 || !x->up.done;
    if (c->phase != CONNECT && (their_turn ? x->moved >= PACE : up + on + down > 0)) {
        x->moved = 0;
        deadline(c, c->gate->limits.stall);
    }
    if (buf_used(&x->to_client) == 0 && (c->phase == LAST || (c->phase == BODY && x->down.done))) {
        finish(c);
        return c->phase == IDLE && c->x != NULL;
    }
    return up + on + down > 0;
}

static void step(struct conn *c) {
    struct loop *l = c->gate->loop;
    while (c->client.fd >= 0 && c->x && c->phase != GOODBYE && work(c)) {}
    if (c->client.fd < 0) return;

    struct exchange *x = c->x;
    short client = 0;
    if (!c->ended && c->phase != LAST && (!x || c->phase == GOODBYE || buf_room(&x->from_client) > 0)) client |= POLLIN;
    if (x && buf_used(&x->to_client) > 0) client |= POLLOUT;
    bool ok = loop_want(l, &c->client, client);
    if (x && x->server.fd >= 0 && c->phase != CONNECT) {
        short server = 0;
        if (!x->server_ended && buf_room(&x->from_server) > 0) server |= POLLIN;
        if (buf_used(&x->to_server) > 0) server |= POLLOUT;
        ok = loop_want(l, &x->server, server) && ok;
    }
    if (!ok || (c->phase == GOODBYE && c->ended)) end(c);
}

static void client_ready(struct watch *w, short events) {
    struct conn *c = OWNER(w, struct conn, client);
    if (c->phase == GOODBYE) {
        char nowhere[4096];
        ssize_t n = read(w->fd, nowhere, sizeof nowhere);
        if (n == 0 || (n < 0 && errno != EAGAIN && errno != EINTR)) end(c);
        return;
    }
    if (!c->x) {
        struct exchange *x = malloc(sizeof *x);         /* calloc would touch all 64 kB of the buffers */
        if (!x) {
            end(c);
            return;
        }
        memset(x, 0, offsetof(struct exchange, from_client));
        x->from_client.start = x->from_client.end = x->to_server.start = x->to_server.end = 0;
        x->from_server.start = x->from_server.end = x->to_client.start = x->to_client.end = 0;
        x->conn = c;
        x->server.fd = -1;
        c->x = x;
    }
    if (events & (POLLIN | POLLERR | POLLHUP) && !fill(w->fd, &c->x->from_client, &c->ended)) {
        end(c);
        return;
    }
    step(c);
}

static void server_ready(struct watch *w, short events) {
    struct exchange *x = OWNER(w, struct exchange, server);
    struct conn *c = x->conn;
    if (c->phase == CONNECT) {
        int result = net_connect_result(w->fd);
        if (result == EINPROGRESS) return;              /* an event of the connection before this one */
        if (result != 0) {
            answer(c, 502, "Bad Gateway", "The server can't be reached.\n");
        } else {
            c->phase = ANSWER;
            deadline(c, c->gate->limits.stall);
        }
    } else if (events & (POLLIN | POLLERR | POLLHUP) && !fill(w->fd, &x->from_server, &x->server_ended)) {
        x->server_ended = x->server_broken = true;
    }
    step(c);
}

static void time_is_up(struct timer *t) {
    struct conn *c = OWNER(t, struct conn, timer);
    switch (c->phase) {
    case HEAD:
        refuse(c, 408, "Request Timeout", "The request took too long.\n", "too slow");
        break;
    case CONNECT:
        answer(c, 504, "Gateway Timeout", "The server can't be reached.\n");
        break;
    case ANSWER:
        if (!c->x->up.done) {
            refuse(c, 408, "Request Timeout", "The request took too long.\n", "too slow");
        } else {
            answer(c, 504, "Gateway Timeout", "The server took too long.\n");
        }
        break;
    case BODY: cut(c); return;
    case IDLE:
    case LAST:
    case GOODBYE: end(c); return;
    }
    step(c);
}

static void accept_ready(struct watch *w, short events) {
    struct gate *g = OWNER(w, struct gate, listener);
    (void)events;
    for (int i = 0; i < 64; i++) {                      /* then the others get their turn */
        if (g->open >= (size_t)g->limits.connections) {
            loop_want(g->loop, w, 0);                   /* full: the rest wait in the queue of the system */
            return;
        }
        struct conn *c = calloc(1, sizeof *c);
        if (!c) return;
        c->client = (struct watch){ .fd = net_accept(w->fd, c->address, sizeof c->address), .ready = client_ready };
        if (c->client.fd < 0) {
            /* No more files allowed: the visitor stays in the queue, and asking again at once would only burn time. */
            if ((errno == EMFILE || errno == ENFILE) && g->open > 0) loop_want(g->loop, w, 0);
            free(c);
            return;
        }
        c->gate = g;
        c->timer.fire = time_is_up;
        c->next = g->conns;
        if (g->conns) g->conns->before = c;
        g->conns = c;
        g->open++;
        if (!loop_want(g->loop, &c->client, POLLIN) || !deadline(c, g->limits.head)) end(c);
    }
}

bool gate_open(struct gate *g, const struct place *listen) {
    g->listener = (struct watch){ .fd = net_listen(listen), .ready = accept_ready };
    if (g->listener.fd < 0 || !loop_want(g->loop, &g->listener, POLLIN)) return false;
    return true;
}

void gate_close(struct gate *g) {
    loop_want(g->loop, &g->listener, 0);
    close(g->listener.fd);
    g->listener.fd = -1;
    while (g->conns) end(g->conns);
}
```
:::

:::solution app/loop.h and app/loop.c
```c
// loop.h - one thread that waits for everything at the same time
#ifndef LOOP_H
#define LOOP_H
#include "timers.h"
#include <poll.h>

struct watch {
    int fd;
    short want;                         /* POLLIN, POLLOUT, both, or 0 */
    size_t slot;
    void (*ready)(struct watch *w, short events);
};

/* The first member of everything that's freed with loop_free. */
struct garbage {
    struct garbage *next;
};

struct loop {
    int64_t (*clock)(void);             /* milliseconds; a test may bring its own */
    int64_t now;                        /* the time when this round began */
    struct timers timers;
    struct garbage *garbage;
    struct pollfd *fds;                 /* these two have the same order */
    struct watch **watches;
    size_t count, room;
};

void loop_open(struct loop *l, int64_t (*clock)(void));
void loop_close(struct loop *l);

/* Says what to wait for on w->fd from now on. 0 forgets it, and must be called before the fd is closed. */
bool loop_want(struct loop *l, struct watch *w, short want);

/* Frees it at the end of this round. Until then, an event that's already on its way may still point to it. */
void loop_free(struct loop *l, struct garbage *g);

/* Waits until something happens, at most `most` milliseconds (-1: as long as it takes), and handles it. */
void loop_round(struct loop *l, int most);

int64_t loop_clock(void);

#endif
```

```c
// loop.c - one thread that waits for everything at the same time
#define _POSIX_C_SOURCE 200809L
#include "loop.h"
#include <stdlib.h>
#include <time.h>

int64_t loop_clock(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

void loop_open(struct loop *l, int64_t (*clock)(void)) { *l = (struct loop){ .clock = clock, .now = clock() }; }

static void collect_garbage(struct loop *l) {
    while (l->garbage) {
        struct garbage *g = l->garbage;
        l->garbage = g->next;
        free(g);
    }
}

void loop_close(struct loop *l) {
    collect_garbage(l);
    timers_free(&l->timers);
    free(l->fds);
    free(l->watches);
}

bool loop_want(struct loop *l, struct watch *w, short want) {
    if (w->want == want) return true;
    if (w->want == 0) {
        if (l->count == l->room) {
            size_t room = l->room ? l->room * 2 : 64;
            struct pollfd *fds = realloc(l->fds, room * sizeof *fds);
            if (!fds) return false;
            l->fds = fds;
            struct watch **watches = realloc(l->watches, room * sizeof(struct watch *));
            if (!watches) return false;
            l->watches = watches;
            l->room = room;
        }
        w->slot = l->count++;
        l->watches[w->slot] = w;
        l->fds[w->slot] = (struct pollfd){ .fd = w->fd };
    }
    l->fds[w->slot].events = want;
    if (want == 0) {
        l->fds[w->slot].fd = -1;                        /* poll passes over it, and the round clears it away */
        l->watches[w->slot] = NULL;
    }
    w->want = want;
    return true;
}

void loop_free(struct loop *l, struct garbage *g) {
    g->next = l->garbage;
    l->garbage = g;
}

/* Closes the gaps that loop_want(..., 0) has left. */
static void close_gaps(struct loop *l) {
    size_t kept = 0;
    for (size_t i = 0; i < l->count; i++) {
        if (!l->watches[i]) continue;
        l->fds[kept] = l->fds[i];
        l->watches[kept] = l->watches[i];
        l->watches[kept]->slot = kept;
        kept++;
    }
    l->count = kept;
}

void loop_round(struct loop *l, int most) {
    int64_t wait = timers_wait(&l->timers, l->clock());
    if (wait >= 0 && (most < 0 || wait < most)) most = (int)(wait < 60000 ? wait : 60000);
    size_t count = l->count;                            /* new ones have to wait for the next round */
    int n = poll(l->fds, (nfds_t)count, most);
    l->now = l->clock();
    for (size_t i = 0; i < count && n > 0; i++) {
        if (l->fds[i].revents == 0) continue;
        n--;
        struct watch *w = l->watches[i];
        if (!w) continue;                               /* an earlier one has ended it in this round */
        short events = (short)(l->fds[i].revents & (w->want | POLLERR | POLLHUP));
        if (events != 0) w->ready(w, events);
    }
    for (struct timer *t; (t = timers_due(&l->timers, l->now)) != NULL;) t->fire(t);
    close_gaps(l);
    collect_garbage(l);
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of torchgate
#define _POSIX_C_SOURCE 200809L
#include "gate.h"
#include <errno.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static bool set_limit(struct limits *l, const char *text) {
    const struct { const char *name; int *value; } all[] = {
        { "head", &l->head }, { "idle", &l->idle }, { "connect", &l->connect }, { "stall", &l->stall },
        { "connections", &l->connections },
    };
    const char *equals = strchr(text, '=');
    if (!equals) return false;
    char *rest;
    errno = 0;
    long n = strtol(equals + 1, &rest, 10);
    if (rest == equals + 1 || *rest || errno || n < 0 || n > 86400000) return false;
    for (size_t i = 0; i < sizeof all / sizeof all[0]; i++) {
        if (strlen(all[i].name) != (size_t)(equals - text) || memcmp(all[i].name, text, (size_t)(equals - text)) != 0) continue;
        if (n == 0) return false;
        *all[i].value = (int)n;
        return true;
    }
    return false;
}

static int usage(void) {
    fprintf(stderr, "usage: torchgate -l ADDRESS:PORT -b ADDRESS:PORT [-o LIMIT=NUMBER ...]\n"
                    "  -l  where visitors come in\n"
                    "  -b  the server behind the gateway\n"
                    "  -o  head, idle, connect, stall (milliseconds) or connections\n");
    return 2;
}

static int fail(const char *what) {
    fprintf(stderr, "torchgate: %s: %s\n", what, strerror(errno));
    return 1;
}

int main(int argc, char **argv) {
    struct loop loop;
    struct gate g = { .loop = &loop, .limits = DEFAULT_LIMITS, .log = stdout };
    struct place listen;
    bool has_listen = false, has_server = false;
    loop_open(&loop, loop_clock);
    for (int c; (c = getopt(argc, argv, "l:b:o:")) != -1;) {
        bool ok = false;
        if (c == 'l') ok = has_listen = net_place(optarg, &listen);
        if (c == 'b') ok = has_server = net_place(optarg, &g.server);
        if (c == 'o') ok = set_limit(&g.limits, optarg);
        if (c != '?' && !ok) fprintf(stderr, "torchgate: can't use -%c %s\n", c, optarg);
        if (!ok) return usage();
    }
    if (optind != argc || !has_listen || !has_server) return usage();
    signal(SIGPIPE, SIG_IGN);           /* writing to a closed connection is an error, and not the end of the program */
    setvbuf(stdout, NULL, _IOLBF, 0);                   /* so each line of the log is there at once */
    if (!gate_open(&g, &listen)) return fail("can't listen");
    for (;;) loop_round(&loop, -1);
}
```
:::

:::solution tools/slow.c
```c
// slow.c - many visitors who never finish their request. It only works on this computer, and that's on purpose.
#define _POSIX_C_SOURCE 200809L
#include "net.h"
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main(int argc, char **argv) {
    int count = argc == 3 ? atoi(argv[2]) : 0;
    char text[32];
    struct place p;
    snprintf(text, sizeof text, "127.0.0.1:%s", argc == 3 ? argv[1] : "");
    if (count < 1 || count > 10000 || !net_place(text, &p)) {
        fprintf(stderr, "usage: slow PORT CONNECTIONS\n");
        return 2;
    }
    signal(SIGPIPE, SIG_IGN);
    int *fds = malloc((size_t)count * sizeof *fds), open = 0;
    if (!fds) return 1;
    while (open < count && (fds[open] = net_connect(&p)) >= 0) open++;
    sleep(1);
    for (int i = 0; i < open; i++)
        if (write(fds[i], "GET / HTTP/1.1\r\n", 16) < 0) fds[i] = -1;
    for (int second = 1;; second++) {                   /* one more header each second, and never an empty line */
        int left = 0;
        for (int i = 0; i < open; i++) {
            if (fds[i] >= 0 && write(fds[i], "X: 1\r\n", 6) < 0) {
                close(fds[i]);
                fds[i] = -1;
            }
            left += fds[i] >= 0;
        }
        printf("second %d: %d connections\n", second, left);
        fflush(stdout);
        if (left == 0) return 0;
        sleep(1);
    }
}
```
:::

:::solution tests/test_core.c
```c
// The small parts: timers
#include "check.h"
#include "timers.h"
#include <stdlib.h>

enum { TIMERS = 200 };

/* 100,000 random steps with the heap and with a plain search through all of them. They have to agree. */
static void test_timers(void) {
    static struct timer list[TIMERS];
    struct timers h = { 0 };
    uint32_t random = 1;
    int wrong = 0;
    for (int step = 0; step < 100000; step++) {
        random = random * 1664525 + 1013904223;
        struct timer *t = &list[(random >> 8) % TIMERS];
        int64_t when = random >> 20;
        if (random >> 31) {
            if (!timers_set(&h, t, when)) wrong++;
        } else if (random >> 30 & 1) {
            timers_cancel(&h, t);
        } else {
            struct timer *first = NULL;
            for (int i = 0; i < TIMERS; i++)
                if (list[i].place != 0 && (!first || list[i].when < first->when)) first = &list[i];
            if (timers_wait(&h, 0) != (first ? first->when : -1)) wrong++;
            if (first && timers_due(&h, first->when - 1)) wrong++;
            int64_t expected = first ? first->when : 0;
            struct timer *due = timers_due(&h, expected);
            if (!due != !first || (due && (due->when != expected || due->place != 0))) wrong++;
        }
    }
    CHECK_INT(wrong, 0);
    timers_free(&h);
}

int main(void) {
    test_timers();
    return check_result();
}
```
:::

:::solution tests/test_gate.c
```c
#define _POSIX_C_SOURCE 200809L
#include "check.h"
#include "world.h"
#include <signal.h>
#include <stdlib.h>
#include <unistd.h>

#define GET "GET / HTTP/1.1\r\nHost: a\r\n\r\n"
#define SENT "GET / HTTP/1.1\r\nHost: a\r\nX-Forwarded-For: 127.0.0.1\r\nConnection: close\r\n\r\n"
#define OK "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"
#define BAD_GATEWAY "HTTP/1.1 502 Bad Gateway\r\n"

static struct world w;
static struct limits limits;

static bool begins(const char *text, const char *with) { return strncmp(text, with, strlen(with)) == 0; }
static bool ends(const char *text, const char *with) {
    size_t a = strlen(text), b = strlen(with);
    return a >= b && strcmp(text + a - b, with) == 0;
}

static void test_pass(void) {
    world_open(&w, limits);
    int v = visitor(&w);
    for (int i = 0; i < 4; i++) {                       /* four requests in one connection */
        say(&w, v, GET);
        int s = served(&w, i % SERVERS);
        CHECK(s >= 0);
        CHECK_TEXT(hear(&w, s), SENT);
        say(&w, s, OK);
        CHECK_TEXT(hear(&w, v), OK);
        close(s);
    }
    say(&w, v, GET GET);                                /* two at once: one after the other */
    int s = served(&w, 0);
    CHECK_INT(served(&w, 1 % SERVERS), -1);
    say(&w, s, OK);
    CHECK_TEXT(hear(&w, v), OK);
    close(s);
    s = served(&w, 1 % SERVERS);
    say(&w, s, OK);
    CHECK_TEXT(hear(&w, v), OK);
    close(s);
    close(v);
    world_turn(&w);
    CHECK_INT(w.gate.open, 0);
    world_close(&w);
}

static void test_pieces(void) {
    const char *request = "POST /x HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n3\r\nabc\r\n0\r\n\r\n";
    const char *reply = "HTTP/1.1 100 Continue\r\n\r\nHTTP/1.0 200 OK\r\n\r\nuntil the end";
    world_open(&w, limits);
    int v = visitor(&w);
    for (const char *c = request; *c; c++) say(&w, v, (char[]){ *c, '\0' });
    int s = served(&w, 0);
    CHECK(ends(hear(&w, s), "\r\n\r\n3\r\nabc\r\n0\r\n\r\n"));
    for (const char *c = reply; *c; c++) say(&w, s, (char[]){ *c, '\0' });
    close(s);
    CHECK_TEXT(hear(&w, v), "HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 200 OK\r\nConnection: close\r\n\r\nuntil the end(closed)");
    close(v);
    world_close(&w);
}

static void test_smuggling(void) {
    world_open(&w, limits);
    int v = visitor(&w);
    say(&w, v, "POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 6\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\nG");
    CHECK(begins(hear(&w, v), "HTTP/1.1 400 Bad Request\r\n"));
    CHECK_INT(served(&w, 0), -1);                       /* no server has seen any of it */
    close(v);
    world_close(&w);
}

static void test_slow_visitor(void) {
    world_open(&w, limits);
    int quiet = visitor(&w), slow = visitor(&w);
    say(&w, slow, "GET / HTTP/1.1\r\n");
    for (int i = 0; i < 9; i++) {
        world_wait(&w, 1000);
        say(&w, slow, "X: 1\r\n");                      /* always busy, and still it gets no more time */
    }
    CHECK_TEXT(hear(&w, slow), "");
    world_wait(&w, 1000);
    CHECK(begins(hear(&w, slow), "HTTP/1.1 408 Request Timeout\r\n"));
    CHECK_TEXT(hear(&w, quiet), "(closed)");
    world_wait(&w, 1000);
    CHECK_INT(w.gate.open, 0);                          /* although the visitor hasn't closed its side */
    close(quiet);
    close(slow);

    int upload = visitor(&w);
    say(&w, upload, "POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 100000\r\n\r\n");
    int s = served(&w, 0);
    for (int i = 0; i < 31; i++) {
        say(&w, upload, "x");
        world_wait(&w, 1000);
    }
    CHECK(begins(hear(&w, upload), "HTTP/1.1 408 Request Timeout\r\n"));
    CHECK(ends(hear(&w, s), "(closed)"));
    close(upload);
    close(s);
    world_close(&w);
}

static void test_broken_server(void) {
    world_open(&w, limits);
    int v = visitor(&w);
    say(&w, v, GET);
    int s = served(&w, 0);
    hear(&w, s);
    close(s);
    CHECK(begins(hear(&w, v), BAD_GATEWAY));
    CHECK_INT(served(&w, 1 % SERVERS), -1);
    close(v);

    v = visitor(&w);
    say(&w, v, GET);
    s = served(&w, 1 % SERVERS);
    say(&w, s, "SSH-2.0-OpenSSH\r\n\r\n");
    CHECK(begins(hear(&w, v), BAD_GATEWAY));
    close(s);
    close(v);

    v = visitor(&w);
    say(&w, v, GET);
    s = served(&w, 0);
    say(&w, s, "HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\nhalf");
    close(s);
    CHECK_TEXT(hear(&w, v), "HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\nhalf(cut)");
    close(v);

    v = visitor(&w);
    say(&w, v, GET);
    s = served(&w, 1 % SERVERS);
    world_wait(&w, 30000);
    CHECK(begins(hear(&w, v), "HTTP/1.1 504 Gateway Timeout\r\n"));
    close(s);
    close(v);
    world_turn(&w);
    CHECK_INT(w.gate.open, 0);
    world_close(&w);
}

/* The server sends as fast as it can, and the visitor doesn't read. The gateway must not collect it all. */
static void test_pressure(void) {
    static char lots[1 << 16];
    memset(lots, 'x', sizeof lots);
    world_open(&w, limits);
    int v = visitor(&w);
    say(&w, v, GET);
    int s = served(&w, 0);
    say(&w, s, "HTTP/1.1 200 OK\r\nContent-Length: 50000000\r\n\r\n");
    size_t left = 50000000;
    for (int quiet = 0; quiet < 3; quiet++) {
        for (ssize_t n; (n = write(s, lots, sizeof lots)) > 0; quiet = 0) left -= (size_t)n;
        world_turn(&w);
    }
    CHECK(left > 10000000);                             /* the rest waits at the server, where it belongs */
    size_t got = 0;
    while (got < 50000000) {
        size_t n = strlen(hear(&w, v));
        if (n == 0 && left == 0) break;
        got += got == 0 ? n - strlen("HTTP/1.1 200 OK\r\nContent-Length: 50000000\r\n\r\n") : n;
        while (left > 0) {
            ssize_t sent = write(s, lots, left < sizeof lots ? left : sizeof lots);
            if (sent <= 0) break;
            left -= (size_t)sent;
        }
    }
    CHECK_INT(got, 50000000);
    close(s);
    close(v);
    world_close(&w);
}

static void test_full(void) {
    struct limits few = limits;
    few.connections = 2;
    world_open(&w, few);
    int a = visitor(&w), b = visitor(&w), c = visitor(&w);
    say(&w, c, GET);
    CHECK_INT(w.gate.open, 2);
    CHECK_INT(served(&w, 0), -1);
    close(a);
    int s = served(&w, 0);                              /* now it's c's turn, and nothing was lost */
    CHECK(s >= 0);
    say(&w, s, OK);
    CHECK_TEXT(hear(&w, c), OK);
    close(s);
    close(b);
    close(c);
    world_close(&w);
}

int main(void) {
    signal(SIGPIPE, SIG_IGN);
    limits = DEFAULT_LIMITS;
    test_pass();
    test_pieces();
    test_smuggling();
    test_slow_visitor();
    test_broken_server();
    test_pressure();
    test_full();
    return check_result();
}
```
:::

:::solution tests/world.h and tests/world.c
```c
// world.h - a gateway with visitors and servers around it, all in one thread, and a clock that we set ourselves
#ifndef WORLD_H
#define WORLD_H
#include "gate.h"

enum { SERVERS = 1 };                   /* there will be more */

struct world {
    struct loop loop;
    struct gate gate;
    int servers[SERVERS];               /* where the gateway comes in */
    char text[1 << 16];                 /* what hear() has heard last */
};

void world_open(struct world *w, struct limits limits);
void world_close(struct world *w);
void world_turn(struct world *w);       /* lets the gateway do everything it can do now */
void world_wait(struct world *w, int64_t ms);   /* lets time pass, in steps of at most a second */

int visitor(struct world *w);           /* a new connection to the gateway */
int served(struct world *w, int n);     /* the next connection of the gateway to server n, or -1 */

void say(struct world *w, int fd, const char *text);
const char *hear(struct world *w, int fd);      /* all that has arrived. "(closed)" or "(cut)" at the end if it is */

#endif
```

```c
// world.c - a gateway with visitors and servers around it
#define _POSIX_C_SOURCE 200809L
#include "world.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int64_t fake_now;
static int64_t fake_clock(void) { return fake_now; }
static int must(int result) {
    if (result < 0) {
        perror("world");
        exit(1);
    }
    return result;
}

static struct place port(int number) {
    char text[32];
    struct place p;
    snprintf(text, sizeof text, "127.0.0.1:%d", number);
    if (!net_place(text, &p)) must(-1);
    return p;
}

void world_open(struct world *w, struct limits limits) {
    memset(w, 0, sizeof *w);
    fake_now = 1000000;
    loop_open(&w->loop, fake_clock);
    w->gate.loop = &w->loop;
    w->gate.limits = limits;
    struct place any = port(0);
    w->servers[0] = must(net_listen(&any));
    w->gate.server = port(net_port(w->servers[0]));
    if (!gate_open(&w->gate, &any)) must(-1);
}

void world_close(struct world *w) {
    gate_close(&w->gate);
    loop_close(&w->loop);
    for (int n = 0; n < SERVERS; n++) close(w->servers[n]);
}

/* A wait of 1 ms gives the system time to carry the bytes over. */
void world_turn(struct world *w) {
    for (int i = 0; i < 5; i++) loop_round(&w->loop, i < 4 ? 1 : 0);
}

void world_wait(struct world *w, int64_t ms) {
    while (ms > 0) {
        int64_t step = ms < 1000 ? ms : 1000;
        fake_now += step;
        ms -= step;
        world_turn(w);
    }
}

int visitor(struct world *w) {
    struct place p = port(net_port(w->gate.listener.fd));
    int fd = must(net_connect(&p));
    world_turn(w);
    return fd;
}

int served(struct world *w, int n) {
    char address[64];
    world_turn(w);
    return net_accept(w->servers[n], address, sizeof address);
}

void say(struct world *w, int fd, const char *text) {
    size_t size = strlen(text);
    ssize_t n = write(fd, text, size);
    if (n >= 0 && (size_t)n != size) must(-1);
    world_turn(w);
}

const char *hear(struct world *w, int fd) {
    size_t used = 0;
    world_turn(w);
    for (;;) {
        ssize_t n = read(fd, w->text + used, sizeof w->text - 16 - used);
        if (n > 0) {
            used += (size_t)n;
            if (used < sizeof w->text - 16) continue;
            n = -1;
            errno = EAGAIN;
        }
        strcpy(w->text + used, n == 0 ? "(closed)" : errno == EAGAIN ? "" : "(cut)");
        return w->text;
    }
}
```
:::

## Self-check

> [!CHECK]
> - Why does the deadline for the head not move when bytes arrive?
> - What does each timer have to know, so that it can be cancelled quickly?
> - What does an idle connection cost, and why so little?
> - What would happen at the file limit without `limits.connections`?

## Checkpoint

No visitor can keep anything for longer than you allow. But behind the gateway there's still a single server, and when it's gone, so is the website. Next: [F2.4: Servers come and go](/tracks/c-full-scale/f2-4-servers-come-and-go).
