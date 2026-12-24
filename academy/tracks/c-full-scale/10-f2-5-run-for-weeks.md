---
title: "F2.5: Run for weeks"
group: "Level 2: Running (torchgate)"
summary: Stop without cutting anybody off, show what's going on inside, hold thousands of connections, and let chaos search for the last bugs.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, reliability, performance, testing]
---
## What you'll build

You press Ctrl+C while somebody is waiting for a slow page. They still get it:

```text
$ torchgate -l 127.0.0.1:8080 -a 127.0.0.1:8081 -b 127.0.0.1:9001 -b 127.0.0.1:9002
torchgate: ready, up to 9936 connections
^C
torchgate: stopping, still open: 1
torchgate: stopped, cut off: 0
```

And while it runs, it tells you how it's doing:

```text
$ curl http://127.0.0.1:8081/metrics
torchgate_connections_open 2
torchgate_backend_up{backend="127.0.0.1:9001"} 1
torchgate_backend_active{backend="127.0.0.1:9002"} 1
...
```

## What you'll learn

- Signals, and the only safe thing to do in one
- Stopping in two steps: no new work, then finish the old
- Numbers from the inside, in the format that Prometheus collects
- Why `poll` gets slow with many connections, measured, and what `epoll` does differently
- Chaos tests that you can repeat

## Break it: the Tuesday update

Every program that runs for weeks is stopped at some point, for a new version. This is the program from the last lesson, stopped while a request is running:

```text
$ curl http://127.0.0.1:8080/slow/2000 &
$ kill %1
curl: (52) Empty reply from server
```

Update five times a week, with a hundred requests running each time, and that's 500 people a week who see an error. Nobody writes to you about it. They just think that the website is a bit unreliable.

## Step 1: a signal is an interruption

`kill` and Ctrl+C send a signal. Your program stops wherever it is, runs the signal's function, and goes on. "Wherever it is" can be in the middle of `malloc`. If the function then calls `malloc` too, it finds half-changed lists, and the program hangs or crashes. Once a year, and never when you're looking.

So the function does one thing that's allowed there. It writes a byte into a pipe:

```c
/* A signal can arrive in the middle of anything, so this does nothing but write one byte. The loop does the rest. */
static void on_signal(int number) {
    (void)number;
    int before = errno;
    ssize_t ignored = write(signal_pipe[1], "s", 1);
    (void)ignored;
    errno = before;
}
```

The other end of the pipe is a watch in the loop, like every socket. The signal becomes an ordinary event, and it's handled at a moment when everything is in order. This old trick is known as the **self-pipe**.

`errno` is saved and put back. Otherwise the interrupted code could look at `errno` and find the one from this `write`.

## Step 2: stop in two steps

```c
void gate_drain(struct gate *g) {
    g->draining = true;
    stop_watch(g, &g->listener);
    for (struct conn *c = g->conns, *next; c; c = next) {
        next = c->next;
        if (c->phase == IDLE) end(c);
        else if (c->x && c->phase != BODY) c->x->close = true;
    }
}
```

First, no new visitors: the listener closes, and connections without a request too. Then those who are waiting get their answer, now with `Connection: close`. The main loop ends when nobody is left, or after `drain` milliseconds, because somebody could be downloading for an hour. And whoever presses Ctrl+C twice means it.

```c
    int64_t last = 0, next_flush = loop.now;
    while (!g.draining || g.open > 0) {
        loop_round(&loop, 1000);
        if (loop.now >= next_flush) {
            fflush(stdout);
            next_flush = loop.now + 1000;
        }
        if (signals > 0 && !g.draining) {
            fprintf(stderr, "torchgate: stopping, still open: %zu\n", g.open);
            gate_drain(&g);
            last = loop.now + g.limits.drain;
        }
        if (g.draining && (signals > 1 || loop.now >= last)) break;
    }
    fprintf(stderr, "torchgate: stopped, cut off: %zu\n", g.open);
    gate_close(&g);
```

> [!TIP]
> There's a small gap in this, and you should know it. A visitor whose connection is idle can send a request in the very moment when we close it. Browsers then try again on their own. If you need more, start the new version first, let the load balancer in front switch over, and stop the old one afterwards.

## Step 3: numbers from the inside

When somebody says "the website was slow yesterday at nine", a log with a million lines doesn't help much. Counters do. Every request adds to them:

```c
void stats_answer(struct stats *s, int status, uint64_t bytes, int64_t ms) {
    int step = 0;
    while (step < TIME_STEPS - 1 && ms > (int64_t)1 << step) step++;
    s->answers[status / 100 < 6 ? status / 100 : 0]++;
    s->bytes += bytes;
    s->times[step]++;
    s->total_ms += (uint64_t)ms;
}
```

Why no average? If 99 requests take 1 ms and one takes 10 seconds, the average is 101 ms. That describes nobody. So the times go into steps that double: up to 1 ms, 2 ms, 4 ms and so on. From these you can see that almost all requests were quick, and a few were terrible. It costs 16 numbers, however many requests there are.

They come out on a **listener of its own**, given with `-a`. The names of your servers and the number of your visitors are nobody else's business, so that address should only be reachable from inside.

The log stays, but `main.c` now writes it once a second instead of after each line. A terminal or a disk that's stuck can still stop the program, because a file can't be told to never wait. If that matters to you, send the log through a pipe to a program that can afford to wait.

## Step 4: how many files may I open?

Each connection is an open file for the system, and a running request needs two. Many systems allow only 256 or 1,024 for each program unless you ask. So the program asks for what it needs, and lowers its own limit if it doesn't get it:

```c
/* Each request needs two open files. Asks the system for enough, and is content with what it gets. */
static int allowed_connections(int wanted) {
    struct rlimit r;
    if (getrlimit(RLIMIT_NOFILE, &r) != 0) return wanted;
    rlim_t need = (rlim_t)wanted * 2 + 128;
    if (r.rlim_cur != RLIM_INFINITY && r.rlim_cur < need) {
        r.rlim_cur = r.rlim_max == RLIM_INFINITY || r.rlim_max > need ? need : r.rlim_max;
        setrlimit(RLIMIT_NOFILE, &r);
        getrlimit(RLIMIT_NOFILE, &r);
    }
    if (r.rlim_cur == RLIM_INFINITY || r.rlim_cur >= need) return wanted;
    return r.rlim_cur > 256 ? (int)((r.rlim_cur - 128) / 2) : 64;
}
```

The first line of output says the result. If it says 64 where you expected 10,000, you'll know on the first day, and not when it's full.

## Step 5: measure, then change the engine

`tools/load.c` is a visitor times fifty. It keeps some connections busy and opens others that just sit there, as browsers do. On a machine with 4 processors, with load, gateway and servers all on it:

| 50 busy, and so many idle | with `poll` | with `epoll` |
|---|---|---|
| 0 | 29,693 a second | 26,191 a second |
| 1,000 | 18,260 | 21,328 |
| 5,000 | 8,011 | 26,794 |
| 9,000 | **2,937** | **23,733** |

The idle ones do nothing, and still they make the `poll` version ten times slower. `poll` gets the whole list each time. For two sockets with news, the system looks at 9,000, and then our loop does it again.

`epoll` turns it around. You tell the system once what you're interested in, and it only reports what has happened:

```c
static bool waiter_want(struct waiter *p, struct watch *w, short want) {
    struct epoll_event e = { .events = (uint32_t)want, .data.ptr = w };
    int what = want == 0 ? EPOLL_CTL_DEL : w->want == 0 ? EPOLL_CTL_ADD : EPOLL_CTL_MOD;
    return epoll_ctl(p->epoll, what, w->fd, &e) == 0;
}

static void waiter_round(struct waiter *p, int most, struct loop *l) {
    int n = epoll_wait(p->epoll, p->events, BATCH, most);
    l->now = l->clock();
    for (int i = 0; i < n; i++) {
        struct watch *w = p->events[i].data.ptr;
        short events = (short)p->events[i].events;
        events = (short)(events & (w->want | POLLERR | POLLHUP));
        if (w->want != 0 && events != 0) w->ready(w, events);       /* an earlier one may have changed its mind */
    }
```

With few connections, `poll` is even a little faster, because every change with `epoll` is a call into the system. The numbers also jump by 10 or 20 percent from run to run. Only the big difference means something.

`epoll` exists only on Linux. A Mac has `kqueue`, which works in a similar way. There, torchgate still uses `poll`, and all of the difference is inside of `loop.c`. No other file has changed for it. That's what the small interface from the first lesson was for.

## Step 6: chaos with a number

Your tests check the cases you thought of. This one has twelve visitors and twelve server connections that do **anything**: send half a request, garbage, or the answer to nothing, close, reset, stop reading. Servers disappear and return, and time jumps:

```c
static void act(int *fd, const char *const *texts, unsigned count) {
    char piece[256], nowhere[4096];
    const char *text = texts[pick(count)];
    size_t size = strlen(text);
    ssize_t n = 0;
    switch (pick(8)) {
    case 0:
        close(*fd);
        *fd = -1;
        break;
    case 1:
        net_cut(*fd);
        close(*fd);
        *fd = -1;
        break;
    case 2: shutdown(*fd, SHUT_WR); break;
    case 3: n = write(*fd, text, pick((unsigned)size)); break;
    case 4:
        memset(piece, 'x', sizeof piece);
        n = write(*fd, piece, sizeof piece);
        break;
    case 5: n = read(*fd, nowhere, sizeof nowhere); break;
    default: n = write(*fd, text, size); break;
    }
    (void)n;                                            /* it may fail; that's the point */
}
```

What can you even expect from such a mess? Three things that must always be true. No sanitizer complains. After the longest deadline, no connection is left. And no server is still counted as working on something:

```c
static void run(uint32_t seed) {
    int visitors[VISITORS], workers[WORKERS];
    struct limits limits = DEFAULT_LIMITS;
    limits.connections = 8;
    state = seed;
    world_open(&w, limits);
    for (int i = 0; i < VISITORS; i++) visitors[i] = -1;
    for (int i = 0; i < WORKERS; i++) workers[i] = -1;
    for (int step = 0; step < STEPS; step++) {
        int *v = &visitors[pick(VISITORS)], *s = &workers[pick(WORKERS)];
        int n = (int)pick(SERVERS);
        char address[64];
        if (*v < 0) *v = visitor(&w);
        else act(v, requests, sizeof requests / sizeof requests[0]);
        if (*s >= 0) act(s, answers, sizeof answers / sizeof answers[0]);
        else if (w.servers[n] >= 0) *s = net_accept(w.servers[n], address, sizeof address);
        if (pick(200) == 0 && w.servers[n] >= 0) server_down(&w, n);
        else if (pick(50) == 0 && w.servers[n] < 0) server_up(&w, n);
        loop_round(&w.loop, 0);
        if (pick(20) == 0) world_wait(&w, pick(8000));
    }
    gate_drain(&w.gate);
    world_wait(&w, 100000);                             /* long enough for every deadline there is */
    CHECK_INT(w.gate.open, 0);
    for (int i = 0; i < SERVERS; i++) CHECK_INT(w.gate.balance.list[i].active, 0);
    CHECK(w.gate.stats.answers[2] > 0 && w.gate.stats.answers[4] > 0 && w.gate.stats.answers[5] > 0);
    for (int i = 0; i < VISITORS; i++)
        if (visitors[i] >= 0) close(visitors[i]);
    for (int i = 0; i < WORKERS; i++)
        if (workers[i] >= 0) close(workers[i]);
    world_close(&w);
}
```

A connection that's forgotten in one rare case would never show up in a normal test. In real life, it's the program that has to be restarted every three weeks and nobody knows why.

The randomness comes from a seed. When seed 3 fails, `test_chaos 3` fails again, every time, with your debugger attached.

## Step 7: run it for real

`tests/program.sh` starts the real program with real servers. It kills one of them and checks that no visitor notices. Then it stops the gateway in the middle of a slow request:

```text
$ ctest --test-dir build
1/6 Test #1: http .............................   Passed
2/6 Test #2: core .............................   Passed
3/6 Test #3: gate .............................   Passed
4/6 Test #4: chaos ............................   Passed
5/6 Test #5: program ..........................   Passed
6/6 Test #6: shape ............................   Passed
100% tests passed, 0 tests failed out of 6
```

And before you trust it with a website, let it work for a while. This is one run of 44 seconds, with 100 busy visitors, 300 attackers with `slow` in every round, and a server that was killed and started again four times:

| | |
|---|---|
| Requests answered with 200 | 1,102,040 |
| Slow ones thrown out with 408 | 1,200 |
| Errors with 502 | 129 |
| Memory at the start, after each round, and at the end | 2.0, 5.7, 8.1, 8.3, 8.4, 8.4 MB |
| Open files before and after | 8 and 8 |

The 129 errors are the requests that were on the server in the moment it was killed. We can't know whether it had done them, so the visitors are told. Every other visitor was sent to the server that was alive.

The memory climbs and then levels off. If it went up by the same amount in each round, you'd be looking at a leak.

The fuzz target from level 1 has a cousin here, `fuzz/fuzz_http.c`. It checks something stronger than "no crash": what `write_request` writes must be read by our own parser as **one** request, with the same body. 2.1 million inputs in 46 seconds found no exception.

## Practice

**1.** Whoever stands in front of torchgate wants to know whether to send it visitors. Let the admin address answer `/ready`: `200` normally, and `503` while it's stopping.

:::hint
The admin listener stays open while the program drains. Look at how `/metrics` gets its answer.
:::

:::solution
In `read_request`, before the line with `/metrics`:

```c
if (text_is(h.target, "/ready")) {
    if (c->gate->draining) answer(c, 503, "Service Unavailable", "stopping\n");
    else answer(c, 200, "OK", "ready\n");
    return true;
}
```

Try it with `curl http://127.0.0.1:8081/ready` during a slow request, after Ctrl+C.
:::

**2.** Which numbers would you put on a screen on the wall, and which one should wake you up at night?

:::answer
On the wall: requests a second, the share of 5xx answers, the time within which 99% are done, open connections, and servers that are up. Waking you up: only what visitors feel **and** you can do something about, such as "more than 1% of all answers have been 5xx for five minutes". One dead server of three isn't a reason to get up. That's what the gateway is for.
:::

**3.** torchgate uses one processor. How would you use eight?

:::answer
Start eight of them. With the socket option `SO_REUSEPORT`, several programs can listen on the same port on Linux, and the system spreads new connections over them. They share nothing, so there's nothing to lock. nginx does it in a similar way. But measure first: one processor managed more than 20,000 requests a second here, and most websites never see that many.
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
option(USE_POLL "Use poll, even where there is epoll" OFF)
option(FUZZ "Build the fuzz target (needs Clang and SANITIZE)" OFF)

add_compile_options(-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wstrict-prototypes)
if(WERROR)
  add_compile_options(-Werror)
endif()
if(SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
  add_link_options(-fsanitize=address,undefined)
endif()
if(USE_POLL)
  add_compile_definitions(USE_POLL)
endif()
if(FUZZ)
  add_compile_options(-fsanitize=fuzzer-no-link)
endif()
find_package(Threads REQUIRED)

# The core decides. It gets bytes and gives answers, and never touches a socket or a clock.
add_library(core STATIC core/buf.c core/http.c core/timers.c core/balance.c core/stats.c)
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
add_executable(load tools/load.c)
target_link_libraries(load PRIVATE gate)

enable_testing()
foreach(name http core)
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE core)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
add_library(world STATIC tests/world.c)
target_include_directories(world PUBLIC tests)
target_link_libraries(world PUBLIC gate)
foreach(name gate chaos)
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE world)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
add_test(NAME program COMMAND sh ${CMAKE_SOURCE_DIR}/tests/program.sh $<TARGET_FILE:torchgate> $<TARGET_FILE:backend>)
if(NOT SANITIZE)                                        # the sanitizers add calls of their own
  add_test(NAME shape COMMAND sh ${CMAKE_SOURCE_DIR}/tests/shape.sh $<TARGET_FILE:core>)
endif()

if(FUZZ)
  add_executable(fuzz_http fuzz/fuzz_http.c)
  target_link_libraries(fuzz_http PRIVATE core)
  target_link_options(fuzz_http PRIVATE -fsanitize=fuzzer)
endif()
```
:::

:::solution core/stats.h and core/stats.c
```c
// stats.h - what the gateway has done so far, in numbers
#ifndef STATS_H
#define STATS_H
#include "balance.h"
#include "buf.h"

enum { TIME_STEPS = 16 };               /* up to 1 ms, 2 ms, 4 ms ... and the last one is for everything longer */

struct stats {
    uint64_t connections, refused;
    uint64_t answers[6];                /* by the first digit of the status */
    uint64_t bytes;
    uint64_t times[TIME_STEPS];
    uint64_t total_ms;
};

void stats_answer(struct stats *s, int status, uint64_t bytes, int64_t ms);

/* In the text format that Prometheus reads. false if there's no room. */
bool stats_print(struct buf *b, const struct stats *s, const struct balance *servers, size_t open);

#endif
```

```c
// stats.c - what the gateway has done so far, in numbers
#include "stats.h"

void stats_answer(struct stats *s, int status, uint64_t bytes, int64_t ms) {
    int step = 0;
    while (step < TIME_STEPS - 1 && ms > (int64_t)1 << step) step++;
    s->answers[status / 100 < 6 ? status / 100 : 0]++;
    s->bytes += bytes;
    s->times[step]++;
    s->total_ms += (uint64_t)ms;
}

bool stats_print(struct buf *b, const struct stats *s, const struct balance *servers, size_t open) {
    bool ok = buf_print(b, "torchgate_connections_open %zu\ntorchgate_connections_total %llu\ntorchgate_refused_total %llu\n"
                           "torchgate_answer_bytes_total %llu\n", open, (unsigned long long)s->connections,
                        (unsigned long long)s->refused, (unsigned long long)s->bytes);
    for (int i = 1; i < 6; i++)
        ok = ok && buf_print(b, "torchgate_answers_total{status=\"%dxx\"} %llu\n", i, (unsigned long long)s->answers[i]);
    ok = ok && buf_print(b, "# TYPE torchgate_seconds histogram\n");
    uint64_t sum = 0;
    for (int i = 0; i < TIME_STEPS - 1; i++) {
        sum += s->times[i];
        ok = ok && buf_print(b, "torchgate_seconds_bucket{le=\"%g\"} %llu\n", (double)(1 << i) / 1000, (unsigned long long)sum);
    }
    sum += s->times[TIME_STEPS - 1];
    ok = ok && buf_print(b, "torchgate_seconds_bucket{le=\"+Inf\"} %llu\ntorchgate_seconds_sum %g\ntorchgate_seconds_count %llu\n",
                         (unsigned long long)sum, (double)s->total_ms / 1000, (unsigned long long)sum);
    for (size_t i = 0; i < servers->count; i++) {
        const struct backend *x = &servers->list[i];
        ok = ok && buf_print(b, "torchgate_backend_up{backend=\"%s\"} %d\ntorchgate_backend_active{backend=\"%s\"} %u\n"
                                "torchgate_backend_requests_total{backend=\"%s\"} %llu\ntorchgate_backend_errors_total{backend=\"%s\"} %llu\n",
                             x->name, !x->out, x->name, x->active, x->name, (unsigned long long)x->requests, x->name,
                             (unsigned long long)x->errors);
    }
    return ok;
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
#include "stats.h"
#include <stdio.h>

struct limits {                         /* times in milliseconds */
    int head;                           /* for the whole head of a request */
    int idle;                           /* between two requests */
    int connect;                        /* to reach a server */
    int stall;                          /* without a single byte in either direction */
    int check;                          /* between two checks of a server; 0 for none */
    int drain;                          /* to finish what's running when we stop */
    int connections;
};

extern const struct limits DEFAULT_LIMITS;

struct probe;

struct gate {
    struct loop *loop;
    struct limits limits;
    struct balance balance;
    struct place places[MAX_BACKENDS];
    struct stats stats;
    FILE *log;                          /* one line for each request, or NULL */
    struct watch listener, admin;
    struct conn *conns;                 /* a list of all of them */
    size_t open;
    bool draining;
    struct probe *probes;
};

/* Fill in loop, limits, log and the backends first. admin may be NULL. */
bool gate_backend(struct gate *g, const char *text);
bool gate_open(struct gate *g, const struct place *listen, const struct place *admin);

/* No new connections. What's running may finish. */
void gate_drain(struct gate *g);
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
    .head = 10000, .idle = 60000, .connect = 2000, .stall = 30000, .check = 2000, .drain = 30000, .connections = 10000,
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
    bool admin;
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
    struct gate *g = c->gate;
    struct exchange *x = c->x;
    if (x->status == 0 || c->admin) return;
    int64_t ms = g->loop->now - x->began;
    stats_answer(&g->stats, x->status, x->bytes, ms);
    if (g->log)
        fprintf(g->log, "%s %d %llu bytes %lld ms %s %s\n", c->address, x->status, (unsigned long long)x->bytes, (long long)ms,
                x->name ? x->name : "-", x->what);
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
    if (!g->draining) loop_want(g->loop, &g->listener, POLLIN);         /* there's room again */
    if (g->admin.fd >= 0) loop_want(g->loop, &g->admin, POLLIN);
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
    c->gate->stats.refused++;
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
    b->errors++;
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
    x->close = h.close || c->gate->draining;
    x->up = body_start(&h);
    if (c->admin) {
        struct buf page = { 0 };
        if (!stats_print(&page, &c->gate->stats, &c->gate->balance, c->gate->open)) page.data[0] = '\0';
        if (text_is(h.target, "/metrics")) answer(c, 200, "OK", page.data);
        else answer(c, 404, "Not Found", "Only /metrics is here.\n");
        return true;
    }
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
    if (x->close || c->gate->draining) {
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
            c->gate->balance.list[x->backend].requests++;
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

static void accept_all(struct gate *g, struct watch *w, bool admin) {
    for (int i = 0; i < 64; i++) {                      /* then the others get their turn */
        if (!admin && g->open >= (size_t)g->limits.connections) {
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
        c->admin = admin;
        c->timer.fire = time_is_up;
        c->next = g->conns;
        if (g->conns) g->conns->before = c;
        g->conns = c;
        g->open++;
        g->stats.connections++;
        if (!loop_want(g->loop, &c->client, POLLIN) || !deadline(c, g->limits.head)) end(c);
    }
}

static void listener_ready(struct watch *w, short events) {
    (void)events;
    accept_all(OWNER(w, struct gate, listener), w, false);
}

static void admin_ready(struct watch *w, short events) {
    (void)events;
    accept_all(OWNER(w, struct gate, admin), w, true);
}

bool gate_backend(struct gate *g, const char *text) {
    if (g->balance.count == MAX_BACKENDS || strlen(text) >= sizeof g->balance.list[0].name) return false;
    if (!net_place(text, &g->places[g->balance.count])) return false;
    struct backend *b = &g->balance.list[g->balance.count++];
    *b = (struct backend){ 0 };
    memcpy(b->name, text, strlen(text) + 1);
    return true;
}

bool gate_open(struct gate *g, const struct place *listen, const struct place *admin) {
    g->listener = (struct watch){ .fd = net_listen(listen), .ready = listener_ready };
    if (g->listener.fd < 0) return false;
    g->admin = (struct watch){ .fd = admin ? net_listen(admin) : -1, .ready = admin_ready };
    if (admin && (g->admin.fd < 0 || !loop_want(g->loop, &g->admin, POLLIN))) return false;
    return loop_want(g->loop, &g->listener, POLLIN) && probes_start(g);
}

static void stop_watch(struct gate *g, struct watch *w) {
    if (w->fd < 0) return;
    loop_want(g->loop, w, 0);
    close(w->fd);
    w->fd = -1;
}

void gate_drain(struct gate *g) {
    g->draining = true;
    stop_watch(g, &g->listener);
    for (struct conn *c = g->conns, *next; c; c = next) {
        next = c->next;
        if (c->phase == IDLE) end(c);
        else if (c->x && c->phase != BODY) c->x->close = true;
    }
}

void gate_close(struct gate *g) {
    gate_drain(g);
    while (g->conns) end(g->conns);
    stop_watch(g, &g->admin);
    probes_stop(g);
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
    struct waiter *waiter;
};

bool loop_open(struct loop *l, int64_t (*clock)(void));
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
// loop.c - one thread that waits for everything at the same time: with epoll on Linux, with poll elsewhere
#define _POSIX_C_SOURCE 200809L
#include "loop.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

int64_t loop_clock(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

#if defined(__linux__) && !defined(USE_POLL)
#include <sys/epoll.h>

enum { BATCH = 256 };

struct waiter {
    int epoll;
    struct epoll_event events[BATCH];
};

static struct waiter *waiter_open(void) {
    struct waiter *p = malloc(sizeof *p);
    if (p && (p->epoll = epoll_create1(EPOLL_CLOEXEC)) < 0) {
        free(p);
        return NULL;
    }
    return p;
}

static void waiter_close(struct waiter *p) {
    close(p->epoll);
    free(p);
}

static bool waiter_want(struct waiter *p, struct watch *w, short want) {
    struct epoll_event e = { .events = (uint32_t)want, .data.ptr = w };
    int what = want == 0 ? EPOLL_CTL_DEL : w->want == 0 ? EPOLL_CTL_ADD : EPOLL_CTL_MOD;
    return epoll_ctl(p->epoll, what, w->fd, &e) == 0;
}

static void waiter_round(struct waiter *p, int most, struct loop *l) {
    int n = epoll_wait(p->epoll, p->events, BATCH, most);
    l->now = l->clock();
    for (int i = 0; i < n; i++) {
        struct watch *w = p->events[i].data.ptr;
        short events = (short)p->events[i].events;
        events = (short)(events & (w->want | POLLERR | POLLHUP));
        if (w->want != 0 && events != 0) w->ready(w, events);       /* an earlier one may have changed its mind */
    }
}

#else

struct waiter {
    struct pollfd *fds;
    struct watch **watches;
    size_t count, room;
};

static struct waiter *waiter_open(void) { return calloc(1, sizeof(struct waiter)); }

static void waiter_close(struct waiter *p) {
    free(p->fds);
    free(p->watches);
    free(p);
}

static bool waiter_want(struct waiter *p, struct watch *w, short want) {
    if (w->want == 0) {
        if (p->count == p->room) {
            size_t room = p->room ? p->room * 2 : 64;
            struct pollfd *fds = realloc(p->fds, room * sizeof *fds);
            if (!fds) return false;
            p->fds = fds;
            struct watch **watches = realloc(p->watches, room * sizeof(struct watch *));
            if (!watches) return false;
            p->watches = watches;
            p->room = room;
        }
        w->slot = p->count++;
        p->watches[w->slot] = w;
        p->fds[w->slot].fd = w->fd;
        p->fds[w->slot].revents = 0;
    }
    p->fds[w->slot].events = want;
    if (want == 0) {
        p->fds[w->slot].fd = -1;                        /* poll passes over it, and the round clears it away */
        p->watches[w->slot] = NULL;
    }
    return true;
}

static void waiter_round(struct waiter *p, int most, struct loop *l) {
    size_t count = p->count;
    int n = poll(p->fds, (nfds_t)count, most);
    l->now = l->clock();
    for (size_t i = 0; i < count && n > 0; i++) {
        short events = p->fds[i].revents;
        if (events == 0) continue;
        n--;
        struct watch *w = p->watches[i];
        if (!w) continue;                               /* an earlier one has ended it in this round */
        events = (short)(events & (w->want | POLLERR | POLLHUP));
        if (events != 0) w->ready(w, events);
    }
    size_t kept = 0;
    for (size_t i = 0; i < p->count; i++) {
        if (!p->watches[i]) continue;
        p->fds[kept] = p->fds[i];
        p->watches[kept] = p->watches[i];
        p->watches[kept]->slot = kept;
        kept++;
    }
    p->count = kept;
}

#endif

bool loop_open(struct loop *l, int64_t (*clock)(void)) {
    *l = (struct loop){ .clock = clock, .now = clock(), .waiter = waiter_open() };
    return l->waiter != NULL;
}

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
    if (l->waiter) waiter_close(l->waiter);
    l->waiter = NULL;
}

bool loop_want(struct loop *l, struct watch *w, short want) {
    if (w->want == want) return true;
    if (!waiter_want(l->waiter, w, want)) return false;
    w->want = want;
    return true;
}

void loop_free(struct loop *l, struct garbage *g) {
    g->next = l->garbage;
    l->garbage = g;
}

void loop_round(struct loop *l, int most) {
    int64_t wait = timers_wait(&l->timers, l->clock());
    if (wait >= 0 && (most < 0 || wait < most)) most = (int)(wait < 60000 ? wait : 60000);
    waiter_round(l->waiter, most, l);
    for (struct timer *t; (t = timers_due(&l->timers, l->now)) != NULL;) t->fire(t);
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
#include <fcntl.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <unistd.h>

static int signal_pipe[2];
static int signals;

/* A signal can arrive in the middle of anything, so this does nothing but write one byte. The loop does the rest. */
static void on_signal(int number) {
    (void)number;
    int before = errno;
    ssize_t ignored = write(signal_pipe[1], "s", 1);
    (void)ignored;
    errno = before;
}

static void signal_ready(struct watch *w, short events) {
    char bytes[16];
    (void)events;
    ssize_t n = read(w->fd, bytes, sizeof bytes);
    if (n > 0) signals += (int)n;
}

static bool catch_signals(struct loop *l, struct watch *w) {
    if (pipe(signal_pipe) != 0) return false;
    for (int i = 0; i < 2; i++)
        if (fcntl(signal_pipe[i], F_SETFL, O_NONBLOCK) != 0 || fcntl(signal_pipe[i], F_SETFD, FD_CLOEXEC) != 0) return false;
    struct sigaction a = { .sa_handler = on_signal };
    sigaction(SIGTERM, &a, NULL);
    sigaction(SIGINT, &a, NULL);
    signal(SIGPIPE, SIG_IGN);           /* writing to a closed connection is an error, and not the end of the program */
    *w = (struct watch){ .fd = signal_pipe[0], .ready = signal_ready };
    return loop_want(l, w, POLLIN);
}

/* Each request needs two open files. Asks the system for enough, and is content with what it gets. */
static int allowed_connections(int wanted) {
    struct rlimit r;
    if (getrlimit(RLIMIT_NOFILE, &r) != 0) return wanted;
    rlim_t need = (rlim_t)wanted * 2 + 128;
    if (r.rlim_cur != RLIM_INFINITY && r.rlim_cur < need) {
        r.rlim_cur = r.rlim_max == RLIM_INFINITY || r.rlim_max > need ? need : r.rlim_max;
        setrlimit(RLIMIT_NOFILE, &r);
        getrlimit(RLIMIT_NOFILE, &r);
    }
    if (r.rlim_cur == RLIM_INFINITY || r.rlim_cur >= need) return wanted;
    return r.rlim_cur > 256 ? (int)((r.rlim_cur - 128) / 2) : 64;
}

static bool set_limit(struct limits *l, const char *text) {
    const struct { const char *name; int *value; } all[] = {
        { "head", &l->head }, { "idle", &l->idle }, { "connect", &l->connect }, { "stall", &l->stall },
        { "check", &l->check }, { "drain", &l->drain }, { "connections", &l->connections },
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
    fprintf(stderr, "usage: torchgate -l ADDRESS:PORT -b ADDRESS:PORT [-b ...] [-a ADDRESS:PORT] [-o LIMIT=NUMBER ...]\n"
                    "  -l  where visitors come in\n"
                    "  -b  a server behind the gateway; give it once for each\n"
                    "  -a  where the numbers are (/metrics); keep this one private\n"
                    "  -o  head, idle, connect, stall, check, drain (milliseconds) or connections\n");
    return 2;
}

static int fail(const char *what) {
    fprintf(stderr, "torchgate: %s: %s\n", what, strerror(errno));
    return 1;
}

int main(int argc, char **argv) {
    static struct gate g;
    struct loop loop;
    struct place listen, admin;
    bool has_listen = false, has_admin = false;
    g.limits = DEFAULT_LIMITS;
    g.log = stdout;
    for (int c; (c = getopt(argc, argv, "l:a:b:o:")) != -1;) {
        bool ok = false;
        if (c == 'l') ok = has_listen = net_place(optarg, &listen);
        if (c == 'a') ok = has_admin = net_place(optarg, &admin);
        if (c == 'b') ok = gate_backend(&g, optarg);
        if (c == 'o') ok = set_limit(&g.limits, optarg);
        if (c != '?' && !ok) fprintf(stderr, "torchgate: can't use -%c %s\n", c, optarg);
        if (!ok) return usage();
    }
    if (optind != argc || !has_listen || g.balance.count == 0) return usage();

    struct watch pipe_watch;
    g.limits.connections = allowed_connections(g.limits.connections);
    g.loop = &loop;
    if (!loop_open(&loop, loop_clock) || !catch_signals(&loop, &pipe_watch)) return fail("can't start");
    if (!gate_open(&g, &listen, has_admin ? &admin : NULL)) return fail("can't listen");
    fprintf(stderr, "torchgate: ready, up to %d connections\n", g.limits.connections);

    int64_t last = 0, next_flush = loop.now;
    while (!g.draining || g.open > 0) {
        loop_round(&loop, 1000);
        if (loop.now >= next_flush) {
            fflush(stdout);
            next_flush = loop.now + 1000;
        }
        if (signals > 0 && !g.draining) {
            fprintf(stderr, "torchgate: stopping, still open: %zu\n", g.open);
            gate_drain(&g);
            last = loop.now + g.limits.drain;
        }
        if (g.draining && (signals > 1 || loop.now >= last)) break;
    }
    fprintf(stderr, "torchgate: stopped, cut off: %zu\n", g.open);
    gate_close(&g);
    loop_close(&loop);
    return 0;
}
```
:::

:::solution tools/load.c
```c
// load.c - many visitors at once, to measure how a server behaves with them
#define _POSIX_C_SOURCE 200809L
#include "http.h"
#include "loop.h"
#include "net.h"
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

enum { MAX_TIMES = 1 << 22 };

struct client {
    struct watch watch;
    int64_t began;                      /* microseconds */
    bool connected, close, in_body;
    size_t searched;
    struct body body;
    struct buf in;
};

static struct loop loop;
static struct place target;
static char question[512];
static size_t question_size;
static uint32_t *times;                 /* of all answers, in microseconds */
static size_t done, failed;
static bool stop;

#define OWNER(pointer, type, member) ((type *)(void *)((char *)(pointer) - offsetof(type, member)))

static int64_t microseconds(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000000 + t.tv_nsec / 1000;
}

static void ready(struct watch *w, short events);

static void hang_up(struct client *c) {
    if (c->watch.fd < 0) return;
    loop_want(&loop, &c->watch, 0);
    close(c->watch.fd);
    c->watch.fd = -1;
}

static void dial(struct client *c) {
    hang_up(c);
    if (stop) return;
    c->connected = false;
    c->in.start = c->in.end = 0;
    c->began = microseconds();
    c->watch = (struct watch){ .fd = net_connect(&target), .ready = ready };
    if (c->watch.fd < 0 || !loop_want(&loop, &c->watch, POLLOUT)) {
        fprintf(stderr, "load: can't connect: %s\n", strerror(errno));
        exit(1);
    }
}

static void ask(struct client *c) {
    c->searched = 0;
    c->in_body = false;
    if (write(c->watch.fd, question, question_size) != (ssize_t)question_size) {
        failed++;
        dial(c);
        return;
    }
    loop_want(&loop, &c->watch, POLLIN);
}

static void answered(struct client *c) {
    int64_t now = microseconds();
    if (done < MAX_TIMES) times[done] = (uint32_t)(now - c->began);
    done++;
    if (stop) return;
    if (c->close) {
        dial(c);
        return;
    }
    c->began = now;
    ask(c);
}

static void ready(struct watch *w, short events) {
    struct client *c = OWNER(w, struct client, watch);
    (void)events;
    if (!c->connected) {
        int result = net_connect_result(w->fd);
        if (result == EINPROGRESS) return;
        if (result != 0) {
            failed++;
            dial(c);
            return;
        }
        c->connected = true;
        ask(c);
        return;
    }
    ssize_t n = read(w->fd, buf_tail(&c->in), buf_room(&c->in));
    if (n < 0 && errno == EAGAIN) return;
    if (n <= 0) {
        failed++;
        dial(c);
        return;
    }
    c->in.end += (size_t)n;
    if (!c->in_body) {
        struct head h;
        size_t size = head_size(buf_at(&c->in), buf_used(&c->in), &c->searched);
        if (size == 0) return;
        if (parse_response(buf_at(&c->in), size, false, &h) || h.status != 200) {
            failed++;
            dial(c);
            return;
        }
        c->close = h.close;
        c->body = body_start(&h);
        c->in_body = true;
        buf_drop(&c->in, size);
    }
    buf_drop(&c->in, body_take(&c->body, buf_at(&c->in), buf_used(&c->in)));
    if (c->body.done) answered(c);
}

static int compare(const void *a, const void *b) {
    uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b;
    return (x > y) - (x < y);
}

int main(int argc, char **argv) {
    int clients = 50, seconds = 5, idle = 0;
    const char *path = "/";
    for (int c; (c = getopt(argc, argv, "c:t:i:p:")) != -1;) {
        if (c == 'c') clients = atoi(optarg);
        if (c == 't') seconds = atoi(optarg);
        if (c == 'i') idle = atoi(optarg);
        if (c == 'p') path = optarg;
        if (c == '?') return 2;
    }
    if (optind + 1 != argc || !net_place(argv[optind], &target) || clients < 1 || seconds < 1 || idle < 0) {
        fprintf(stderr, "usage: load [-c BUSY] [-i IDLE] [-t SECONDS] [-p PATH] ADDRESS:PORT\n");
        return 2;
    }
    struct rlimit r;
    if (getrlimit(RLIMIT_NOFILE, &r) == 0) {
        r.rlim_cur = r.rlim_max < 100000 ? r.rlim_max : 100000;
        setrlimit(RLIMIT_NOFILE, &r);
    }
    signal(SIGPIPE, SIG_IGN);
    question_size = (size_t)snprintf(question, sizeof question, "GET %s HTTP/1.1\r\nHost: load\r\n\r\n", path);
    times = malloc(MAX_TIMES * sizeof *times);
    struct client *list = calloc((size_t)clients, sizeof *list);
    if (!times || !list || !loop_open(&loop, loop_clock)) return 1;

    /* The idle ones say nothing at all. They are only there. */
    int here = 0;
    for (int i = 0; i < idle; i++) {
        int fd = net_connect(&target);
        if (fd < 0) break;
        struct pollfd p = { .fd = fd, .events = POLLOUT };
        poll(&p, 1, 2000);
        if (net_connect_result(fd) == 0) here++;
    }
    for (int i = 0; i < clients; i++) {
        list[i].watch.fd = -1;
        dial(&list[i]);
    }
    int64_t begin = microseconds(), last = begin + (int64_t)seconds * 1000000;
    while (microseconds() < last) loop_round(&loop, 100);
    double took = (double)(microseconds() - begin) / 1000000;
    stop = true;
    size_t kept = done < MAX_TIMES ? done : MAX_TIMES;
    qsort(times, kept, sizeof *times, compare);
    printf("%d busy, %d idle: %.0f answers a second, %zu failed", clients, here, (double)done / took, failed);
    if (kept > 0)
        printf(", half within %.2f ms, 99%% within %.2f ms, slowest %.2f ms", times[kept / 2] / 1000.0, times[kept * 99 / 100] / 1000.0,
               times[kept - 1] / 1000.0);
    printf("\n");
    for (int i = 0; i < clients; i++) hang_up(&list[i]);
    free(list);
    free(times);
    loop_close(&loop);
    return failed > 0;
}
```
:::

:::solution tests/program.sh
```sh
#!/bin/sh
# The whole program with real servers, as it will be used. Usage: program.sh TORCHGATE BACKEND
gate=$1 backend=$2 failed=0
curl="curl -s --noproxy 127.0.0.1 --max-time 10"
a=127.0.0.1:18301 b=127.0.0.1:18302 front=127.0.0.1:18300 numbers=127.0.0.1:18309

fail() { echo "$1"; failed=1; }

"$backend" $a & one=$!
"$backend" $b & two=$!
"$gate" -l $front -a $numbers -b $a -b $b -o check=200 > gate.log 2> gate.err & main=$!
trap 'kill $one $two $main 2>/dev/null' EXIT
for i in 1 2 3 4 5 6 7 8 9 10; do $curl -o /dev/null http://$front/ && break; sleep 0.2; done

[ "$(for i in 1 2 3 4; do $curl http://$front/; done | sort | uniq -c | wc -l)" = 2 ] || fail "not both servers were asked"
[ "$($curl http://$front/bytes/5000000 | wc -c)" -eq 5000000 ] || fail "a large answer is not complete"
[ "$($curl http://$front/chunks)" = "$(printf 'first\nsecond')" ] || fail "an answer in chunks is wrong"
$curl http://$numbers/metrics | grep -q 'torchgate_backend_up{backend="'$a'"} 1' || fail "the numbers are missing"

kill $one                                       # one server goes, and nobody notices
for i in 1 2 3 4 5 6 7 8; do $curl http://$front/ | grep -q "hello from $b" || fail "a visitor noticed the dead server"; done
sleep 1
$curl http://$numbers/metrics | grep -q 'torchgate_backend_up{backend="'$a'"} 0' || fail "the dead server is still in"

$curl http://$front/slow/700 > slow.txt & slow=$!
sleep 0.3
kill -TERM $main                                # what is running may finish
wait $slow
wait $main || fail "it didn't stop properly"
grep -q "hello from" slow.txt || fail "a running request was cut off"
grep -q " 200 .* GET /slow/700" gate.log || fail "the log is not complete"
tail -n 1 gate.err | grep -q "stopped, cut off: 0" || fail "$(cat gate.err)"

"$gate" -l $front > /dev/null 2>&1 && fail "it started without servers"
"$gate" -l localhost:80 -b $a > /dev/null 2>&1 && fail "it took a name for an address"
"$gate" -l $front -b $a -o idle=0 > /dev/null 2>&1 && fail "it took a limit of 0"
rm -f gate.log gate.err slow.txt
exit $failed
```
:::

:::solution tests/shape.sh
```sh
#!/bin/sh
# The core may only call what is on this list. Usage: shape.sh libcore.a
allowed='^(malloc|calloc|realloc|free|vsnprintf|bzero|bcmp|mem[a-z]+|str[a-z]+|_+.*_chk|_+stack_chk.*)$'
export LC_ALL=C

# nm prints what each file defines (T, D, R ...) and what it needs from others (U). A Mac adds a _ to every name.
names() { nm "$1" 2>/dev/null | awk -v want="$2" 'NF > 1 && $(NF - 1) ~ want { sub(/^_/, "", $NF); print $NF }' | sort -u; }
names "$1" '^[A-TV-Z]$' > shape.has
names "$1" '^U$' > shape.needs
extra=$(comm -13 shape.has shape.needs | grep -Ev "$allowed")
seen=$(grep -c -x realloc shape.needs)
rm -f shape.has shape.needs
if [ "$seen" != 1 ]; then
    echo "nm didn't even find realloc, so this test can't see anything"
    exit 1
fi
if [ -n "$extra" ]; then
    echo "the core calls something from outside:" $extra
    exit 1
fi
```
:::

:::solution tests/test_chaos.c
```c
// Visitors and servers that do anything at any time. The same seed always gives the same disaster.
#define _POSIX_C_SOURCE 200809L
#include "check.h"
#include "world.h"
#include <signal.h>
#include <stdlib.h>
#include <unistd.h>

enum { VISITORS = 12, WORKERS = 12, STEPS = 1000 };

static struct world w;
static uint32_t state;

static unsigned pick(unsigned n) {
    state = state * 1664525 + 1013904223;
    return (state >> 16) % n;
}

static const char *const requests[] = {
    "GET / HTTP/1.1\r\nHost: a\r\n\r\n",
    "POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 5\r\n\r\nhello",
    "POST / HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nhello\r\n0\r\n\r\n",
    "HEAD / HTTP/1.1\r\nHost: a\r\nConnection: close\r\n\r\n",
    "GET / HTTP/1.0\r\n\r\n",
    "POST / HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\nxyz\r\n",
    "GARBAGE\r\n\r\n",
    "GET / HTTP/1.1\r\nHo",
};
static const char *const answers[] = {
    "HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello",
    "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nhello\r\n0\r\n\r\n",
    "HTTP/1.1 100 Continue\r\n\r\n",
    "HTTP/1.0 200 OK\r\n\r\nhello",
    "HTTP/1.1 204 No Content\r\n\r\n",
    "HTTP/1.1 200 OK\r\nContent-Length: 50\r\n\r\nhello",
    "garbage\r\n\r\n",
};

static void act(int *fd, const char *const *texts, unsigned count) {
    char piece[256], nowhere[4096];
    const char *text = texts[pick(count)];
    size_t size = strlen(text);
    ssize_t n = 0;
    switch (pick(8)) {
    case 0:
        close(*fd);
        *fd = -1;
        break;
    case 1:
        net_cut(*fd);
        close(*fd);
        *fd = -1;
        break;
    case 2: shutdown(*fd, SHUT_WR); break;
    case 3: n = write(*fd, text, pick((unsigned)size)); break;
    case 4:
        memset(piece, 'x', sizeof piece);
        n = write(*fd, piece, sizeof piece);
        break;
    case 5: n = read(*fd, nowhere, sizeof nowhere); break;
    default: n = write(*fd, text, size); break;
    }
    (void)n;                                            /* it may fail; that's the point */
}

static void run(uint32_t seed) {
    int visitors[VISITORS], workers[WORKERS];
    struct limits limits = DEFAULT_LIMITS;
    limits.connections = 8;
    state = seed;
    world_open(&w, limits);
    for (int i = 0; i < VISITORS; i++) visitors[i] = -1;
    for (int i = 0; i < WORKERS; i++) workers[i] = -1;
    for (int step = 0; step < STEPS; step++) {
        int *v = &visitors[pick(VISITORS)], *s = &workers[pick(WORKERS)];
        int n = (int)pick(SERVERS);
        char address[64];
        if (*v < 0) *v = visitor(&w);
        else act(v, requests, sizeof requests / sizeof requests[0]);
        if (*s >= 0) act(s, answers, sizeof answers / sizeof answers[0]);
        else if (w.servers[n] >= 0) *s = net_accept(w.servers[n], address, sizeof address);
        if (pick(200) == 0 && w.servers[n] >= 0) server_down(&w, n);
        else if (pick(50) == 0 && w.servers[n] < 0) server_up(&w, n);
        loop_round(&w.loop, 0);
        if (pick(20) == 0) world_wait(&w, pick(8000));
    }
    gate_drain(&w.gate);
    world_wait(&w, 100000);                             /* long enough for every deadline there is */
    CHECK_INT(w.gate.open, 0);
    for (int i = 0; i < SERVERS; i++) CHECK_INT(w.gate.balance.list[i].active, 0);
    CHECK(w.gate.stats.answers[2] > 0 && w.gate.stats.answers[4] > 0 && w.gate.stats.answers[5] > 0);
    for (int i = 0; i < VISITORS; i++)
        if (visitors[i] >= 0) close(visitors[i]);
    for (int i = 0; i < WORKERS; i++)
        if (workers[i] >= 0) close(workers[i]);
    world_close(&w);
}

int main(int argc, char **argv) {
    signal(SIGPIPE, SIG_IGN);
    unsigned first = argc > 1 ? (unsigned)atoi(argv[1]) : 1, last = argc > 1 ? first : 5;
    for (unsigned seed = first; seed <= last; seed++) {
        int before = check_failures;
        run(seed);
        if (check_failures != before) printf("run it again with: test_chaos %u\n", seed);
    }
    return check_result();
}
```
:::

:::solution tests/test_core.c
```c
// The small parts: timers, balance, stats
#include "check.h"
#include "stats.h"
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

static void test_stats(void) {
    static struct stats s;
    static struct balance b = { .count = 1, .list = { { .name = "192.0.2.1:80", .out = true } } };
    static struct buf page;
    stats_answer(&s, 200, 100, 0);
    stats_answer(&s, 502, 50, 3);
    stats_answer(&s, 200, 1, 1000000);
    CHECK(stats_print(&page, &s, &b, 7));
    CHECK(buf_add(&page, "", 1));
    const char *text = buf_at(&page);
    CHECK(strstr(text, "torchgate_connections_open 7\n"));
    CHECK(strstr(text, "torchgate_answer_bytes_total 151\n"));
    CHECK(strstr(text, "torchgate_answers_total{status=\"2xx\"} 2\n"));
    CHECK(strstr(text, "torchgate_seconds_bucket{le=\"0.002\"} 1\n"));
    CHECK(strstr(text, "torchgate_seconds_bucket{le=\"0.004\"} 2\n"));
    CHECK(strstr(text, "torchgate_seconds_bucket{le=\"16.384\"} 2\n"));
    CHECK(strstr(text, "torchgate_seconds_bucket{le=\"+Inf\"} 3\n"));
    CHECK(strstr(text, "torchgate_backend_up{backend=\"192.0.2.1:80\"} 0\n"));

    b.count = MAX_BACKENDS;                     /* the longest page there can be */
    for (int i = 0; i < MAX_BACKENDS; i++)
        b.list[i] = (struct backend){ .name = "[2001:db8:1111:2222:3333:4444:5555:6666]:65535", .requests = 1000000000000, .errors = 1000000000000 };
    page.start = page.end = 0;
    CHECK(stats_print(&page, &s, &b, 100000));
}

int main(void) {
    test_timers();
    test_balance();
    test_stats();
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
    CHECK_INT(w.gate.stats.answers[2], 4);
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
    CHECK_INT(w.gate.stats.refused, 1);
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

static void test_drain(void) {
    world_open(&w, limits);
    int idle = visitor(&w), busy = visitor(&w);
    struct place p = { .size = sizeof p.address };
    getsockname(w.gate.listener.fd, (struct sockaddr *)&p.address, &p.size);
    say(&w, busy, GET);
    int s = served(&w, 0);
    gate_drain(&w.gate);
    CHECK_TEXT(hear(&w, idle), "(closed)");
    CHECK_INT(w.gate.open, 1);
    int late = net_connect(&p);
    if (late >= 0) {
        CHECK_TEXT(hear(&w, late), "(cut)");
        close(late);
    }
    say(&w, s, OK);
    CHECK_TEXT(hear(&w, busy), "HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok(closed)");
    close(s);
    close(busy);
    close(idle);
    world_turn(&w);
    CHECK_INT(w.gate.open, 0);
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
    test_drain();
    test_full();
    test_checks();
    return check_result();
}
```
:::

:::solution tests/world.c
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
    if (!loop_open(&w->loop, fake_clock)) must(-1);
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
    if (!gate_open(&w->gate, &any, NULL)) must(-1);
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

:::solution fuzz/fuzz_http.c
```c
// fuzz_http.c - whatever arrives, nothing is read outside of the buffer, and what we send on is understood the same way again
#include "http.h"
#include <stdlib.h>
#include <string.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    char *copy = malloc(size + 1);              /* exactly as large as needed, so the sanitizer sees one byte too many */
    if (!copy) return 0;
    memcpy(copy, data, size);
    size_t searched = 0, head = head_size(copy, size, &searched);
    static struct buf out;
    struct head h, again;
    out.start = out.end = 0;
    if (head > 0 && !parse_request(copy, head, &h) && write_request(&out, &h, "192.0.2.1")) {
        searched = 0;
        if (head_size(buf_at(&out), buf_used(&out), &searched) != buf_used(&out)) abort();     /* one request became two */
        const char *problem = parse_request(buf_at(&out), buf_used(&out), &again);
        if (problem && strcmp(problem, "too many headers") != 0) abort();
        if (!problem && (again.framing != h.framing || again.length != h.length)) abort();
    }
    if (head > 0 && !parse_response(copy, head, false, &h)) {
        struct body b = body_start(&h);
        size_t rest = size - head, n = body_take(&b, copy + head, rest);
        if (n > rest) abort();
    }
    free(copy);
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
          - { os: ubuntu-latest, cc: clang, sanitize: "ON", poll: "ON" }
          - { os: macos-latest, cc: clang, sanitize: "OFF" }
          - { os: macos-latest, cc: clang, sanitize: "ON" }
    runs-on: ${{ matrix.os }}
    env:
      CC: ${{ matrix.cc }}
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build -DWERROR=ON -DSANITIZE=${{ matrix.sanitize }} -DUSE_POLL=${{ matrix.poll || 'OFF' }}
      - run: cmake --build build --parallel
      - run: ctest --test-dir build --output-on-failure

  fuzz:
    runs-on: ubuntu-latest
    env:
      CC: clang
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build -DSANITIZE=ON -DFUZZ=ON
      - run: cmake --build build --parallel
      - run: mkdir -p corpus && build/fuzz_http -max_total_time=120 -max_len=2048 corpus
```
:::

If you have Clang, let the fuzzer run for a while:

```bash
CC=clang cmake -S . -B fuzzing -DSANITIZE=ON -DFUZZ=ON && cmake --build fuzzing
mkdir -p corpus && fuzzing/fuzz_http -max_total_time=60 -max_len=2048 corpus
```

## Self-check

> [!CHECK]
> - Why does the signal's function only write one byte?
> - What are the two steps of stopping, and why is there a limit?
> - Why does an average hide the visitors who have a problem?
> - Why does `poll` get slower with connections that do nothing?
> - What can a chaos test check, when nobody knows what the right answer is?

## Checkpoint

Level 2 is finished. You've written a server that refuses what's ambiguous, survives slow visitors and dead servers, and stops politely. You know what it does when things go wrong, because you made them go wrong. In level 3 you build something that others only import: **ashpack**, a library that reads and writes gzip files, and a program checks every byte of it against the original.
