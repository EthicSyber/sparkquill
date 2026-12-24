---
title: "F2.4: Servers come and go"
group: "Level 2: Running (torchgate)"
summary: Share the work between several servers, find out which ones are dead before a visitor does, and learn when a second try is dangerous.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, reliability]
---
## What you'll build

Three servers, one of them dies, and no visitor notices:

```text
$ torchgate -l 127.0.0.1:8080 -b 127.0.0.1:9001 -b 127.0.0.1:9002 -b 127.0.0.1:9003 > log.txt &
$ for i in 1 2 3 4; do curl http://127.0.0.1:8080/; done
hello from 127.0.0.1:9002
hello from 127.0.0.1:9003
hello from 127.0.0.1:9001
hello from 127.0.0.1:9002
$ kill %2
$ for i in 1 2 3 4; do curl http://127.0.0.1:8080/; done
hello from 127.0.0.1:9003
hello from 127.0.0.1:9001
hello from 127.0.0.1:9003
hello from 127.0.0.1:9001
```

The log says what happened, and also when the server came back:

```text
127.0.0.1 200 26 bytes 0 ms 127.0.0.1:9003 GET /
127.0.0.1 200 26 bytes 14 ms 127.0.0.1:9001 GET /
backend 127.0.0.1:9002 is out: the check failed
backend 127.0.0.1:9002 is back
127.0.0.1 200 26 bytes 0 ms 127.0.0.1:9002 GET /
```

## What you'll learn

- Choosing a server, and why "take turns" isn't enough
- Health checks, and why one failure means nothing
- The most dangerous convenience in distributed systems: trying again
- What to do when all servers seem to be dead

## Step 1: who gets the next request?

Taking turns is fair in the number of requests, and not in the work. If one server is busy with ten slow reports, the next request still goes to it when its turn comes.

So we count what each server is **working on**, and take the one with the least. A server that's slow for any reason gets less by itself, because its requests stay open longer. Nobody has to measure its speed:

```c
static int pick(struct balance *b, uint32_t tried, bool also_out) {
    int best = -1;
    for (size_t i = 1; i <= b->count; i++) {
        size_t n = (b->last + i) % b->count;            /* begin behind the last one, so that equals take turns */
        const struct backend *x = &b->list[n];
        if (tried >> n & 1 || (x->out && !also_out)) continue;
        if (best < 0 || x->active < b->list[best].active) best = (int)n;
    }
    if (best >= 0) b->last = (size_t)best;
    return best;
}
```

When several have equally little to do, they take turns, because the search begins behind the last one. Without that, the first in the list would get everything on a quiet day.

`tried` is a number with one bit for each server. We'll need it in a moment.

## Step 2: dead, or just unlucky?

A failure can be a coincidence. If you take a server out after a single one, a short hiccup on the network empties your whole list. So it takes three in a row to leave, and two successful checks in a row to return:

```c
bool balance_failed(struct backend *b) {
    b->checks = 0;
    if (b->out || ++b->fails < FAILS_TO_LEAVE) return false;
    b->out = true;
    return true;
}

bool balance_worked(struct backend *b, bool was_check) {
    b->fails = 0;
    if (!b->out || !was_check || ++b->checks < CHECKS_TO_RETURN) return false;
    b->out = false;
    b->checks = 0;
    return true;
}
```

The two numbers are different on purpose. If leaving and returning were equally easy, a half-dead server would go in and out all the time.

And only a **check** brings a server back. A server that's out gets no requests, so there's nothing else it could prove itself with.

This is pure arithmetic without a socket, so the tests are easy to read:

```c
static void test_balance(void) {
    struct balance b = { .count = 3, .last = 2 };
    for (int i = 0; i < 6; i++) CHECK_INT(balance_pick(&b, 0), i % 3);
    b.list[0].active = 2;
    b.list[1].active = 1;
    b.list[2].active = 1;
    CHECK_INT(balance_pick(&b, 0), 1);
    CHECK_INT(balance_pick(&b, 0), 2);
    CHECK_INT(balance_pick(&b, 1u << 1 | 1u << 2), 0);
    CHECK_INT(balance_pick(&b, 7), -1);

    struct backend *x = &b.list[1];
    CHECK(!balance_failed(x));
    CHECK(!balance_failed(x));
    CHECK(!balance_worked(x, false));           /* not three in a row */
    CHECK(!balance_failed(x));
    CHECK(!balance_failed(x));
    CHECK(balance_failed(x));
    CHECK(x->out);
    for (int i = 0; i < 6; i++) CHECK(balance_pick(&b, 0) != 1);
    CHECK(!balance_worked(x, true));
    CHECK(!balance_failed(x));                  /* and not two checks in a row */
    CHECK(!balance_worked(x, true));
    CHECK(balance_worked(x, true));
    CHECK(!x->out);

    for (int i = 0; i < 3; i++) b.list[i].out = true;
    CHECK(balance_pick(&b, 0) >= 0);            /* all out: better a try than nothing */
    CHECK_INT(balance_pick(&b, 1), -1);
}
```

## Step 3: ask before somebody else does

Waiting for a visitor to run into a dead server is a bad way to find out. `health.c` asks each server every two seconds. It's a small connection with one watch and one timer, in the same loop as everything else:

```c
static void ready(struct watch *w, short events) {
    struct probe *p = OWNER(w, struct probe, watch);
    (void)events;
    if (w->want == POLLOUT) {
        static const char question[] = "GET / HTTP/1.1\r\nHost: torchgate-check\r\nConnection: close\r\n\r\n";
        int result = net_connect_result(w->fd);
        if (result == EINPROGRESS) return;
        /* A new connection has room for these few bytes, so there's no need to handle half of them. */
        if (result != 0 || write(w->fd, question, sizeof question - 1) != (ssize_t)sizeof question - 1 ||
            !loop_want(p->gate->loop, w, POLLIN)) finish(p, false);
        return;
    }
    ssize_t n = read(w->fd, p->answer + p->size, sizeof p->answer - p->size);
    if (n < 0 && (errno == EAGAIN || errno == EINTR)) return;
    if (n > 0) p->size += (size_t)n;
    if (n > 0 && p->size < 12) return;
    finish(p, p->size >= 12 && memcmp(p->answer, "HTTP/1.", 7) == 0 && (p->answer[9] == '2' || p->answer[9] == '3'));
}
```

What's a healthy answer? Connecting isn't enough. A server whose database is gone still takes connections, and so does one that's stuck. So the probe sends a real request and wants a status of 2xx or 3xx within the `connect` limit.

`probes_start` spreads the checks over the interval. With 30 servers, 30 checks in the same millisecond would be a small attack of our own.

## Break it: try again

A server took a request and died without an answer. There are two others. Why not send it to the next one?

```c
// naive.c - no answer? Then the next server gets the request.
#include "net.h"
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

int main(int argc, char **argv) {
    static const char order[] = "POST /order HTTP/1.1\r\nHost: shop\r\nContent-Length: 6\r\n\r\nlamp=1";
    char answer[4096];
    for (int i = 1; i < argc; i++) {
        struct place p;
        net_place(argv[i], &p);
        int fd = socket(AF_INET, SOCK_STREAM, 0);
        ssize_t n = 0;
        if (connect(fd, (struct sockaddr *)&p.address, p.size) == 0) {
            write(fd, order, strlen(order));
            n = read(fd, answer, sizeof answer);
        }
        close(fd);
        if (n > 0) {
            printf("%.*s", (int)n, answer);
            return 0;
        }
        printf("%s didn't answer, trying the next one\n", argv[i]);
    }
    return 1;
}
```

Here are three servers with the same bug. They take the order, and crash before they can say so:

```text
$ ./naive 127.0.0.1:9121 127.0.0.1:9122 127.0.0.1:9123
127.0.0.1:9121 didn't answer, trying the next one
127.0.0.1:9122 didn't answer, trying the next one
127.0.0.1:9123 didn't answer, trying the next one
```

And this is what the servers wrote:

```text
127.0.0.1:9121: order taken, one lamp, 40 euros
127.0.0.1:9122: order taken, one lamp, 40 euros
127.0.0.1:9123: order taken, one lamp, 40 euros
```

Three lamps. "No answer" doesn't mean "nothing happened". It means **you don't know**. The request can be lost on the way there, or the answer on the way back, and from where you stand both look the same.

There's a second danger. Some request crashes a server, through a bug. With this program, that one request walks from server to server and brings all of them down.

## Step 4: when a second try is safe

It's safe as long as not a single byte was sent. If the **connection** can't be made, the server can't have done anything:

```c
/* Begins to connect to the next server. Nothing was sent yet, so any of them will do. */
static void connect_next(struct conn *c) {
    struct gate *g = c->gate;
    struct exchange *x = c->x;
    for (int n; (n = balance_pick(&g->balance, x->tried)) >= 0;) {
        x->tried |= (uint32_t)1 << n;
        x->backend = n;
        x->name = g->balance.list[n].name;
        g->balance.list[n].active++;
        x->server = (struct watch){ .fd = net_connect(&g->places[n]), .ready = server_ready };
        if (x->server.fd >= 0 && loop_want(g->loop, &x->server, POLLOUT)) {
            c->phase = CONNECT;
            deadline(c, g->limits.connect);
            return;
        }
        backend_failed(c);
        leave_server(c);
    }
    answer(c, 503, "Service Unavailable", "No server can take this request.\n");
}
```

`x->tried` remembers who we've asked already. In the worst case each server is asked once, and then it's over.

And once the request is on its way, there's exactly one attempt. If it fails, the visitor gets a `502` and decides. A person sees the message and looks into their orders. The test for it makes sure that nobody else is asked:

```c
static void test_broken_server(void) {
    world_open(&w, limits);
    int v = visitor(&w);
    say(&w, v, GET);
    int s = served(&w, 0);
    hear(&w, s);
    close(s);                                           /* it had the request, so nobody else may get it */
    CHECK(begins(hear(&w, v), BAD_GATEWAY));
    CHECK_INT(served(&w, 1 % SERVERS), -1);
```

> [!TIP]
> Some gateways repeat `GET` requests, because reading can be done twice. That's right as long as every program behind it keeps to the rule, and somebody always has a `GET /delete?id=5`. When a request really has to be repeated safely, the sender gives it a number of its own, and the server does each number only once. That's called an **idempotency key**, and payment services work with it.

## Step 5: when everybody is out

All checks have failed. Refuse everything?

```c
int balance_pick(struct balance *b, uint32_t tried) {
    int n = pick(b, tried, false);
    if (n >= 0 || tried != 0) return n;
    return pick(b, tried, true);        /* all are out: perhaps it's the checks that are wrong, so try one anyway */
}
```

Think about what's more likely: that all servers died in the same two seconds, or that something is wrong with the checks. Perhaps somebody changed the page they ask for. If the servers are really dead, trying costs nothing, because the visitor would have got an error anyway. If they aren't, this line has just saved the website.

A safety mechanism must not be able to do more damage than what it protects from.

## Practice

**1.** Server 2 has twice as many processors as the others. Give each backend a `weight`, and let it work on that many times more.

:::hint
You want to compare `active / weight`. Whole numbers cut off the rest, so multiply across instead. And think about what happens when nobody has anything to do.
:::

:::solution
Add `unsigned weight;` to `struct backend`, and set it to 1 in `gate_backend`, or to what follows a `*` in `-b 127.0.0.1:9002*2`. In `pick`, compare what each server would have **after** taking this request:

```c
/* a / b < c / d is the same as a * d < c * b, and nothing gets cut off */
static bool is_freer(const struct backend *x, const struct backend *best) {
    return (uint64_t)(x->active + 1) * best->weight < (uint64_t)(best->active + 1) * x->weight;
}
```

With the `+ 1`, a strong server is also preferred when all are idle.
:::

**2.** The check asks for `/`. Why do many teams make a page of its own for it, such as `/healthz`?

:::answer
The start page can be expensive, and it can fail for reasons that have nothing to do with this server. A page made for checks looks at what this server itself needs. But careful: if it also checks the database that all servers share, one slow database takes all servers out at once.
:::

**3.** A server answers every request within a millisecond, with `500 Internal Server Error`. What does "the least work" do with it?

:::answer
It loves it. The broken server is always free, so it gets the most requests. The check finds it only if `/` fails too. A next step would be to count answers with 5xx, and to take out a server that has far more of them than the others.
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
add_library(core STATIC core/buf.c core/http.c core/timers.c core/balance.c)
target_include_directories(core PUBLIC core)

# Everything with sockets, but without main: the tests use it too.
add_library(gate STATIC app/loop.c app/net.c app/gate.c app/health.c)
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

:::solution core/balance.h and core/balance.c
```c
// balance.h - which server gets the next request
#ifndef BALANCE_H
#define BALANCE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { MAX_BACKENDS = 32, FAILS_TO_LEAVE = 3, CHECKS_TO_RETURN = 2 };

struct backend {
    char name[64];                      /* as in "127.0.0.1:9001" */
    unsigned active;                    /* requests it's working on */
    bool out;                           /* it gets no requests at the moment */
    unsigned fails, checks;             /* in a row */
    uint64_t requests, errors;
};

struct balance {
    struct backend list[MAX_BACKENDS];
    size_t count, last;
};

/* The one with the least work, leaving out the ones in `tried` (bit n is backend n). -1 if none is left. */
int balance_pick(struct balance *b, uint32_t tried);

/* What we saw. Both say whether the backend has just left or returned. */
bool balance_failed(struct backend *b);
bool balance_worked(struct backend *b, bool was_check);

#endif
```

```c
// balance.c - which server gets the next request
#include "balance.h"

static int pick(struct balance *b, uint32_t tried, bool also_out) {
    int best = -1;
    for (size_t i = 1; i <= b->count; i++) {
        size_t n = (b->last + i) % b->count;            /* begin behind the last one, so that equals take turns */
        const struct backend *x = &b->list[n];
        if (tried >> n & 1 || (x->out && !also_out)) continue;
        if (best < 0 || x->active < b->list[best].active) best = (int)n;
    }
    if (best >= 0) b->last = (size_t)best;
    return best;
}

int balance_pick(struct balance *b, uint32_t tried) {
    int n = pick(b, tried, false);
    if (n >= 0 || tried != 0) return n;
    return pick(b, tried, true);        /* all are out: perhaps it's the checks that are wrong, so try one anyway */
}

bool balance_failed(struct backend *b) {
    b->checks = 0;
    if (b->out || ++b->fails < FAILS_TO_LEAVE) return false;
    b->out = true;
    return true;
}

bool balance_worked(struct backend *b, bool was_check) {
    b->fails = 0;
    if (!b->out || !was_check || ++b->checks < CHECKS_TO_RETURN) return false;
    b->out = false;
    b->checks = 0;
    return true;
}
```
:::

:::solution app/gate.h and app/gate.c
```c
// gate.h - takes requests and passes them on to the servers behind it
#ifndef GATE_H
#define GATE_H
#include "balance.h"
#include "loop.h"
#include "net.h"
#include <stdio.h>

struct limits {                         /* times in milliseconds */
    int head;                           /* for the whole head of a request */
    int idle;                           /* between two requests */
    int connect;                        /* to reach a server */
    int stall;                          /* without a single byte in either direction */
    int check;                          /* between two checks of a server; 0 for none */
    int connections;
};

extern const struct limits DEFAULT_LIMITS;

struct probe;

struct gate {
    struct loop *loop;
    struct limits limits;
    struct balance balance;
    struct place places[MAX_BACKENDS];
    FILE *log;                          /* one line for each request, or NULL */
    struct watch listener;
    struct conn *conns;                 /* a list of all of them */
    size_t open;
    struct probe *probes;
};

/* Fill in loop, limits, log and the backends first. */
bool gate_backend(struct gate *g, const char *text);
bool gate_open(struct gate *g, const struct place *listen);

void gate_close(struct gate *g);

/* health.c */
bool probes_start(struct gate *g);
void probes_stop(struct gate *g);
void gate_note(struct gate *g, const char *what, const struct backend *b);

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
    .head = 10000, .idle = 60000, .connect = 2000, .stall = 30000, .check = 2000, .connections = 10000,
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
    int backend;                        /* or -1 */
    const char *name;                   /* of the last one, for the log */
    uint32_t tried;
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
    if (x->backend >= 0) c->gate->balance.list[x->backend].active--;
    x->backend = -1;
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
        fprintf(log, "%s %d %llu bytes %lld ms %s %s\n", c->address, x->status, (unsigned long long)x->bytes,
                (long long)(c->gate->loop->now - x->began), x->name ? x->name : "-", x->what);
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

void gate_note(struct gate *g, const char *what, const struct backend *b) {
    if (g->log) fprintf(g->log, "backend %s %s\n", b->name, what);
}

static void backend_failed(struct conn *c) {
    struct backend *b = &c->gate->balance.list[c->x->backend];
    if (balance_failed(b)) gate_note(c->gate, "is out: it doesn't answer", b);
}

/* Begins to connect to the next server. Nothing was sent yet, so any of them will do. */
static void connect_next(struct conn *c) {
    struct gate *g = c->gate;
    struct exchange *x = c->x;
    for (int n; (n = balance_pick(&g->balance, x->tried)) >= 0;) {
        x->tried |= (uint32_t)1 << n;
        x->backend = n;
        x->name = g->balance.list[n].name;
        g->balance.list[n].active++;
        x->server = (struct watch){ .fd = net_connect(&g->places[n]), .ready = server_ready };
        if (x->server.fd >= 0 && loop_want(g->loop, &x->server, POLLOUT)) {
            c->phase = CONNECT;
            deadline(c, g->limits.connect);
            return;
        }
        backend_failed(c);
        leave_server(c);
    }
    answer(c, 503, "Service Unavailable", "No server can take this request.\n");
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
    connect_next(c);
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
        backend_failed(c);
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
    balance_worked(&c->gate->balance.list[x->backend], false);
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
    x->tried = 0;                       /* the next request is already here */
    x->server_ended = x->server_broken = false;
    x->name = NULL;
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
        x->server.fd = x->backend = -1;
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
            backend_failed(c);
            leave_server(c);
            connect_next(c);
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
        backend_failed(c);
        leave_server(c);
        connect_next(c);
        break;
    case ANSWER:
        if (!c->x->up.done) {
            refuse(c, 408, "Request Timeout", "The request took too long.\n", "too slow");
        } else {
            backend_failed(c);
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

bool gate_backend(struct gate *g, const char *text) {
    if (g->balance.count == MAX_BACKENDS || strlen(text) >= sizeof g->balance.list[0].name) return false;
    if (!net_place(text, &g->places[g->balance.count])) return false;
    struct backend *b = &g->balance.list[g->balance.count++];
    *b = (struct backend){ 0 };
    memcpy(b->name, text, strlen(text) + 1);
    return true;
}

bool gate_open(struct gate *g, const struct place *listen) {
    g->listener = (struct watch){ .fd = net_listen(listen), .ready = accept_ready };
    if (g->listener.fd < 0 || !loop_want(g->loop, &g->listener, POLLIN)) return false;
    return probes_start(g);
}

void gate_close(struct gate *g) {
    loop_want(g->loop, &g->listener, 0);
    close(g->listener.fd);
    g->listener.fd = -1;
    while (g->conns) end(g->conns);
    probes_stop(g);
}
```
:::

:::solution app/health.c
```c
// health.c - asks every server now and then whether it's well
#define _POSIX_C_SOURCE 200809L
#include "gate.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

struct probe {
    struct gate *gate;
    size_t number;
    struct watch watch;                 /* fd is -1 between two checks */
    struct timer timer;
    char answer[16];
    size_t size;
};

#define OWNER(pointer, type, member) ((type *)(void *)((char *)(pointer) - offsetof(type, member)))

static void finish(struct probe *p, bool well) {
    struct gate *g = p->gate;
    struct backend *b = &g->balance.list[p->number];
    if (p->watch.fd >= 0) {
        loop_want(g->loop, &p->watch, 0);
        close(p->watch.fd);
        p->watch.fd = -1;
    }
    if (well && balance_worked(b, true)) gate_note(g, "is back", b);
    if (!well && balance_failed(b)) gate_note(g, "is out: the check failed", b);
    timers_set(&g->loop->timers, &p->timer, g->loop->now + g->limits.check);
}

static void ready(struct watch *w, short events) {
    struct probe *p = OWNER(w, struct probe, watch);
    (void)events;
    if (w->want == POLLOUT) {
        static const char question[] = "GET / HTTP/1.1\r\nHost: torchgate-check\r\nConnection: close\r\n\r\n";
        int result = net_connect_result(w->fd);
        if (result == EINPROGRESS) return;
        /* A new connection has room for these few bytes, so there's no need to handle half of them. */
        if (result != 0 || write(w->fd, question, sizeof question - 1) != (ssize_t)sizeof question - 1 ||
            !loop_want(p->gate->loop, w, POLLIN)) finish(p, false);
        return;
    }
    ssize_t n = read(w->fd, p->answer + p->size, sizeof p->answer - p->size);
    if (n < 0 && (errno == EAGAIN || errno == EINTR)) return;
    if (n > 0) p->size += (size_t)n;
    if (n > 0 && p->size < 12) return;
    finish(p, p->size >= 12 && memcmp(p->answer, "HTTP/1.", 7) == 0 && (p->answer[9] == '2' || p->answer[9] == '3'));
}

static void time_is_up(struct timer *t) {
    struct probe *p = OWNER(t, struct probe, timer);
    struct gate *g = p->gate;
    if (p->watch.fd >= 0) {             /* the last check is still waiting for an answer */
        finish(p, false);
        return;
    }
    p->size = 0;
    p->watch = (struct watch){ .fd = net_connect(&g->places[p->number]), .ready = ready };
    if (p->watch.fd < 0 || !loop_want(g->loop, &p->watch, POLLOUT) ||
        !timers_set(&g->loop->timers, &p->timer, g->loop->now + g->limits.connect)) finish(p, false);
}

bool probes_start(struct gate *g) {
    if (g->limits.check == 0) return true;
    g->probes = calloc(g->balance.count, sizeof *g->probes);
    if (!g->probes) return false;
    for (size_t i = 0; i < g->balance.count; i++) {
        g->probes[i] = (struct probe){ .gate = g, .number = i, .watch.fd = -1, .timer.fire = time_is_up };
        /* Not all at the same moment */
        if (!timers_set(&g->loop->timers, &g->probes[i].timer, g->loop->now + (int64_t)i * g->limits.check / (int64_t)g->balance.count))
            return false;
    }
    return true;
}

void probes_stop(struct gate *g) {
    for (size_t i = 0; g->probes && i < g->balance.count; i++) {
        struct probe *p = &g->probes[i];
        timers_cancel(&g->loop->timers, &p->timer);
        if (p->watch.fd < 0) continue;
        loop_want(g->loop, &p->watch, 0);
        close(p->watch.fd);
    }
    free(g->probes);
    g->probes = NULL;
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
        { "check", &l->check },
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
        if (n == 0 && all[i].value != &l->check) return false;
        *all[i].value = (int)n;
        return true;
    }
    return false;
}

static int usage(void) {
    fprintf(stderr, "usage: torchgate -l ADDRESS:PORT -b ADDRESS:PORT [-b ...] [-o LIMIT=NUMBER ...]\n"
                    "  -l  where visitors come in\n"
                    "  -b  a server behind the gateway; give it once for each\n"
                    "  -o  head, idle, connect, stall, check (milliseconds) or connections\n");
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
    bool has_listen = false;
    loop_open(&loop, loop_clock);
    for (int c; (c = getopt(argc, argv, "l:b:o:")) != -1;) {
        bool ok = false;
        if (c == 'l') ok = has_listen = net_place(optarg, &listen);
        if (c == 'b') ok = gate_backend(&g, optarg);
        if (c == 'o') ok = set_limit(&g.limits, optarg);
        if (c != '?' && !ok) fprintf(stderr, "torchgate: can't use -%c %s\n", c, optarg);
        if (!ok) return usage();
    }
    if (optind != argc || !has_listen || g.balance.count == 0) return usage();
    signal(SIGPIPE, SIG_IGN);           /* writing to a closed connection is an error, and not the end of the program */
    setvbuf(stdout, NULL, _IOLBF, 0);                   /* so each line of the log is there at once */
    if (!gate_open(&g, &listen)) return fail("can't listen");
    for (;;) loop_round(&loop, -1);
}
```
:::

:::solution tests/test_core.c
```c
// The small parts: timers, balance
#include "check.h"
#include "balance.h"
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

static void test_balance(void) {
    struct balance b = { .count = 3, .last = 2 };
    for (int i = 0; i < 6; i++) CHECK_INT(balance_pick(&b, 0), i % 3);
    b.list[0].active = 2;
    b.list[1].active = 1;
    b.list[2].active = 1;
    CHECK_INT(balance_pick(&b, 0), 1);
    CHECK_INT(balance_pick(&b, 0), 2);
    CHECK_INT(balance_pick(&b, 1u << 1 | 1u << 2), 0);
    CHECK_INT(balance_pick(&b, 7), -1);

    struct backend *x = &b.list[1];
    CHECK(!balance_failed(x));
    CHECK(!balance_failed(x));
    CHECK(!balance_worked(x, false));           /* not three in a row */
    CHECK(!balance_failed(x));
    CHECK(!balance_failed(x));
    CHECK(balance_failed(x));
    CHECK(x->out);
    for (int i = 0; i < 6; i++) CHECK(balance_pick(&b, 0) != 1);
    CHECK(!balance_worked(x, true));
    CHECK(!balance_failed(x));                  /* and not two checks in a row */
    CHECK(!balance_worked(x, true));
    CHECK(balance_worked(x, true));
    CHECK(!x->out);

    for (int i = 0; i < 3; i++) b.list[i].out = true;
    CHECK(balance_pick(&b, 0) >= 0);            /* all out: better a try than nothing */
    CHECK_INT(balance_pick(&b, 1), -1);
}

int main(void) {
    test_timers();
    test_balance();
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
static struct limits limits;            /* like the usual ones, but without checks */

static bool begins(const char *text, const char *with) { return strncmp(text, with, strlen(with)) == 0; }
static bool ends(const char *text, const char *with) {
    size_t a = strlen(text), b = strlen(with);
    return a >= b && strcmp(text + a - b, with) == 0;
}

static void test_pass(void) {
    world_open(&w, limits);
    int v = visitor(&w);
    for (int i = 0; i < 4; i++) {                       /* four requests in one connection, and the servers take turns */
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

static void test_dead_server(void) {
    world_open(&w, limits);
    server_down(&w, 0);
    int v = visitor(&w);
    for (int i = 0; i < 4; i++) {
        say(&w, v, GET);
        int s = served(&w, 1);
        CHECK(s >= 0);
        say(&w, s, OK);
        CHECK_TEXT(hear(&w, v), OK);                    /* the visitor notices nothing */
        close(s);
    }
    server_down(&w, 1);
    say(&w, v, GET);
    CHECK(begins(hear(&w, v), "HTTP/1.1 503 Service Unavailable\r\n"));
    close(v);
    world_close(&w);
}

static void test_broken_server(void) {
    world_open(&w, limits);
    int v = visitor(&w);
    say(&w, v, GET);
    int s = served(&w, 0);
    hear(&w, s);
    close(s);                                           /* it had the request, so nobody else may get it */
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
    for (int i = 0; i < SERVERS; i++) CHECK_INT(w.gate.balance.list[i].active, 0);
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

static void answer_check(int n) {
    int s = served(&w, n);
    if (s < 0) return;
    hear(&w, s);
    say(&w, s, OK);
    close(s);
}

static void test_checks(void) {
    struct limits with = limits;
    with.check = 2000;
    world_open(&w, with);
    server_down(&w, 0);
    for (int i = 0; i < 6; i++) {
        world_wait(&w, 1000);
        answer_check(1);
    }
    CHECK(w.gate.balance.list[0].out);                  /* found out without a single visitor */
    CHECK(!w.gate.balance.list[1].out);
    server_up(&w, 0);
    for (int i = 0; i < 5; i++) {
        world_wait(&w, 1000);
        answer_check(0);
        answer_check(1);
    }
    CHECK(!w.gate.balance.list[0].out);
    for (int i = 0; i < 12; i++) {                      /* takes the connection, and never says a word */
        world_wait(&w, 1000);
        answer_check(1);
    }
    CHECK(w.gate.balance.list[0].out);
    world_close(&w);
}

int main(void) {
    signal(SIGPIPE, SIG_IGN);
    limits = DEFAULT_LIMITS;
    limits.check = 0;
    test_pass();
    test_pieces();
    test_smuggling();
    test_slow_visitor();
    test_dead_server();
    test_broken_server();
    test_pressure();
    test_full();
    test_checks();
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

enum { SERVERS = 2 };

struct world {
    struct loop loop;
    struct gate gate;
    int servers[SERVERS];               /* where the gateway comes in; -1 after server_down */
    char text[1 << 16];                 /* what hear() has heard last */
};

void world_open(struct world *w, struct limits limits);
void world_close(struct world *w);
void world_turn(struct world *w);       /* lets the gateway do everything it can do now */
void world_wait(struct world *w, int64_t ms);   /* lets time pass, in steps of at most a second */

int visitor(struct world *w);           /* a new connection to the gateway */
int served(struct world *w, int n);     /* the next connection of the gateway to server n, or -1 */
void server_down(struct world *w, int n);
void server_up(struct world *w, int n);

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
    for (int n = 0; n < SERVERS; n++) {
        char text[32];
        w->servers[n] = must(net_listen(&any));
        snprintf(text, sizeof text, "127.0.0.1:%d", net_port(w->servers[n]));
        if (!gate_backend(&w->gate, text)) must(-1);
    }
    w->gate.balance.last = SERVERS - 1;                 /* so server 0 gets the first request */
    if (!gate_open(&w->gate, &any)) must(-1);
}

void world_close(struct world *w) {
    gate_close(&w->gate);
    loop_close(&w->loop);
    for (int n = 0; n < SERVERS; n++)
        if (w->servers[n] >= 0) close(w->servers[n]);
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
    return w->servers[n] < 0 ? -1 : net_accept(w->servers[n], address, sizeof address);
}

void server_down(struct world *w, int n) {
    close(w->servers[n]);
    w->servers[n] = -1;
}

void server_up(struct world *w, int n) { w->servers[n] = must(net_listen(&w->gate.places[n])); }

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
> - Why does "the one with the least work" find slow servers by itself?
> - Why does it take three failures to leave?
> - A server didn't answer. What do you know now, and what don't you know?
> - Why does the gateway still try when every check has failed?

## Checkpoint

Servers can come and go, and the website stays. One program must still never stop, and that's yours. Next: [F2.5: Run for weeks](/tracks/c-full-scale/f2-5-run-for-weeks).
