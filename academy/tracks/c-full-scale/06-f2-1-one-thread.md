---
title: "F2.1: One thread, thousands of connections"
group: "Level 2: Running (torchgate)"
summary: Start a gateway that stands in front of web servers - one loop that waits for every connection at the same time, and never holds more than it can pass on.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, concurrency]
---
## What you'll build

Big websites don't let visitors talk to their web servers directly. In front of them stands a program that takes all connections, looks at the requests, and passes each one to a server that has time for it. nginx and HAProxy are such programs. In this level you build one: **torchgate**.

```text
                      ┌─ web server 1
visitors ─ torchgate ─┼─ web server 2
                      └─ web server 3
```

sparkscope read a file and was done. torchgate is never done. It has thousands of visitors at once, some of them slow and some of them hostile. Its servers crash and come back. And it should run for weeks without anybody looking.

Today it learns to pass bytes on, in both directions, for everybody at the same time:

```text
$ torchgate -l 127.0.0.1:8080 -b 127.0.0.1:9001 &
$ curl http://127.0.0.1:8080/
hello from 127.0.0.1:9001
```

## What you'll learn

- Why waiting is the main problem of a server, and how one thread waits for everything
- Sockets that never block
- **Backpressure**: slowing down the fast side, so that memory stays small
- Freeing memory while somebody else may still point to it
- Testing a server without starting one

You don't need to know network programming. Three words are enough to begin: a **socket** is a connection as the program sees it, a file descriptor to read from and write to. A **listener** is a socket that gives you new connections. And `127.0.0.1` is the address of your own computer, so nothing in this level leaves it.

## Break it: one after the other

The obvious gateway takes a visitor, asks the server, copies the answer, and takes the next visitor:

```c
// naive.c - one visitor after the other
#include "net.h"
#include <stdio.h>
#include <sys/socket.h>
#include <unistd.h>

int main(void) {
    struct place here, server;
    char bytes[65536];
    net_place("127.0.0.1:8080", &here);
    net_place("127.0.0.1:9001", &server);
    int listener = net_listen(&here);
    net_wait(listener);                                 /* every call waits until there's something */
    for (;;) {
        int client = accept(listener, NULL, NULL);
        ssize_t n = read(client, bytes, sizeof bytes);  /* the request */
        int behind = socket(AF_INET, SOCK_STREAM, 0);
        connect(behind, (struct sockaddr *)&server.address, server.size);
        write(behind, bytes, (size_t)n);
        while ((n = read(behind, bytes, sizeof bytes)) > 0) write(client, bytes, (size_t)n);
        close(behind);
        close(client);
    }
}
```

It works:

```text
$ backend 127.0.0.1:9001 & ./naive &
$ curl http://127.0.0.1:8080/
hello from 127.0.0.1:9001
```

Now one visitor connects and says nothing at all. A phone in a tunnel does that, without meaning any harm. Then somebody else comes:

```text
$ (sleep 4 | nc 127.0.0.1 8080) &
$ curl -m 3 http://127.0.0.1:8080/; echo "exit $?"
exit 28
```

28 means "too slow". `read` waits for the silent visitor, and while it waits, the program does nothing else. One visitor has closed the shop for everybody.

The usual answer is a thread for each visitor. The demo server in `tools/backend.c` is made like that, and for small things it's fine. Here's what it costs when 5,000 visitors are connected and silent, next to the program from this level:

| | Memory | Threads |
|---|---|---|
| `backend`, a thread for each | 129 MB | 4,507 |
| `torchgate`, one for all | 6 MB | 1 |

There are 4,507 threads and not 5,001, because the system refused to make more. And the threads have a second price: everything they share needs locks. A program with one thread has no such mistakes to make.

## Step 1: the project

```bash
mkdir -p torchgate/core torchgate/app torchgate/tests torchgate/tools
cd torchgate && git init
```

The shape is the one you know from level 1. `core/` decides and never touches the outside, `app/` has the sockets. If you haven't done level 1: [F1.1](/tracks/c-full-scale/f1-1-bytes-you-cant-trust) explains why it's worth it.

Take `tools/backend.c` and `tests/check.h` from [the files](#the-files) without studying them. The first is a web server to play with, the second is the test framework from level 1.

## Step 2: sockets that don't wait

Every socket gets the flag `O_NONBLOCK` as soon as it exists:

```c
static bool prepare(int fd) {
    int yes = 1;
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &yes, sizeof yes);     /* send small answers at once */
    return fcntl(fd, F_SETFL, O_NONBLOCK) == 0 && fcntl(fd, F_SETFD, FD_CLOEXEC) == 0;
}

int net_connect(const struct place *p) {
    int fd = socket(p->address.ss_family, SOCK_STREAM, 0);
    if (fd < 0) return -1;
    if (!prepare(fd)) return close_and_fail(fd);
    if (connect(fd, (const struct sockaddr *)&p->address, p->size) != 0 && errno != EINPROGRESS) return close_and_fail(fd);
    return fd;
}
```

From now on, `read` on an empty socket doesn't wait. It returns -1 with `errno == EAGAIN`, which means "nothing there, ask again later". `write` does the same when the other side isn't taking anything.

`connect` changes too. Reaching another machine takes time, so it only **begins**, and `EINPROGRESS` is the normal case. When the socket becomes writable, the attempt is over, and `net_connect_result` says how it went.

There's one more trap in this file. `net_place` reads `127.0.0.1:9001`, and it only takes numbers. Looking up a name like `shop.example` asks another machine and can take five seconds. There's no non-blocking version of that in C. So the program refuses names, instead of standing still once in a while for reasons nobody will find.

## Step 3: wait for everything at once

If nothing ever waits, the program would have to ask 5,000 sockets again and again. `poll` turns that around. You give it a list of sockets with what you're interested in, and it sleeps until something is possible on one of them.

On top of it we put a small interface:

```c
struct watch {
    int fd;
    short want;                         /* POLLIN, POLLOUT, both, or 0 */
    size_t slot;
    void (*ready)(struct watch *w, short events);
};
```

A `watch` is one socket, what we want to know about it (`POLLIN` for "there's something to read", `POLLOUT` for "there's room to write"), and the function to call. The loop knows nothing about visitors or servers. This is all of its work:

```c
void loop_round(struct loop *l, int most) {
    size_t count = l->count;                            /* new ones have to wait for the next round */
    int n = poll(l->fds, (nfds_t)count, most);
    for (size_t i = 0; i < count && n > 0; i++) {
        if (l->fds[i].revents == 0) continue;
        n--;
        struct watch *w = l->watches[i];
        if (!w) continue;                               /* an earlier one has ended it in this round */
        short events = (short)(l->fds[i].revents & (w->want | POLLERR | POLLHUP));
        if (events != 0) w->ready(w, events);
    }
    close_gaps(l);
    collect_garbage(l);
}
```

There's a rule for every `ready` function: **do what's possible now, and return.** A function that takes one second stops everybody for one second.

How does the function find its connection, when it only gets a `struct watch *`? The watch is a member of a bigger struct, and we know how far from the beginning. So we count back:

```c
#define OWNER(pointer, type, member) ((type *)(void *)((char *)(pointer) - offsetof(type, member)))
```

## Step 4: who may free it, and when?

`poll` can report ten sockets in one round. The third one ends its connection, and its struct is freed. What if the seventh socket belongs to the same connection? Then the loop calls a function with a pointer to memory that's gone.

This is the classic bug of event loops, and it likes to show up once a week, under load, on somebody else's machine. Two rules prevent it:

1. `loop_want(..., 0)` forgets a socket at once. The loop sees the gap and goes on.
2. Structs are never freed directly. `loop_free` puts them on a list, and the list is emptied at the end of the round, when nobody can point to them any more.

## Step 5: a connection and its two buffers

```c
struct side {                           /* the client, or the server */
    struct watch watch;
    struct conn *conn;
    struct buf in;                      /* what came from this side and isn't on the other one yet */
    bool ended;                         /* it won't send any more */
    bool told;                          /* and the other side knows */
};

struct conn {
    struct garbage garbage;
    struct gate *gate;
    struct conn *next, *before;
    struct side client, server;
    bool connected;
};
```

Each side has a buffer for what has come from it and isn't passed on yet. A buffer is 16 KB and never grows. Which leads to the most important function of this lesson:

```c
/* We read from a side only while there's room, and wait for it to take something only if there is something. */
static short wants(const struct side *me, const struct side *other) {
    short want = 0;
    if (!me->ended && buf_room(&me->in) > 0) want |= POLLIN;
    if (buf_used(&other->in) > 0) want |= POLLOUT;
    return want;
}
```

Say the server sends at full speed, and the visitor has a slow phone. The buffer fills up. Then `POLLIN` disappears from what we want, and we stop reading. The system's own buffers fill up too, and TCP tells the server to pause. The slowness of the visitor travels back to the one who produces the data. That's **backpressure**, and it needs no code beyond this `if`.

Without it, the gateway would collect whatever the visitor hasn't taken. A hundred visitors who each ask for a large file and don't read it would then be the end of the machine.

The second `if` is just as important. A socket almost always has room to write. If you always asked for `POLLOUT`, `poll` would never sleep, and the program would use a whole processor to do nothing.

## Step 6: the end of a connection

A TCP connection ends in each direction separately. `read` returning 0 means "I won't send any more", and not "I'm gone". A visitor may send a question, close its half, and still wait for the answer. So the end of one direction is passed on like everything else:

```c
/* Sends what has arrived on one side to the other. false if the connection is broken. */
static bool pass_on(struct side *from, struct side *to) {
    while (buf_used(&from->in) > 0) {
        ssize_t n = write(to->watch.fd, buf_at(&from->in), buf_used(&from->in));
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return errno == EAGAIN || errno == EWOULDBLOCK;      /* it's full: later */
        buf_drop(&from->in, (size_t)n);
    }
    if (from->ended && !from->told) {
        shutdown(to->watch.fd, SHUT_WR);
        from->told = true;
    }
    return true;
}
```

When both sides have been told, the connection is finished.

Look at the line with `n < 0` again. It tells three kinds of "didn't work" apart: `EINTR` means "try again now", `EAGAIN` means "later", and everything else means the connection is broken.

And `main.c` has one line that's easy to forget:

```c
signal(SIGPIPE, SIG_IGN);
```

Writing to a connection that the other side has closed sends your program a signal, and the signal ends it. One impatient visitor would end the whole gateway. With this line, `write` returns -1 with `EPIPE`, like any other error.

## Step 7: test a server without starting one

How do you test "nobody waits for a silent visitor"? Starting programs and calling `sleep` gives tests that are slow and fail on a busy computer. There's a better way, because nothing in this program waits. The test can play **all the roles in one thread**: the visitors, the server, and the turns of the loop:

```c
static void test_nobody_waits(void) {
    world_open(&w);
    int quiet = visitor(&w), v = visitor(&w);           /* the first one never says anything */
    say(&w, v, "hello");
    int a = served(&w, 0), b = served(&w, 0);
    CHECK_TEXT(hear(&w, a), "");
    CHECK_TEXT(hear(&w, b), "hello");
    CHECK_INT(w.gate.open, 2);
    close(quiet);
    close(v);
    close(a);
    close(b);
    world_turn(&w);
    CHECK_INT(w.gate.open, 0);
    world_close(&w);
}
```

`tests/world.c` provides the words: `visitor` connects, `served` is the server taking the connection, `say` and `hear` talk. The system picks free ports, so tests can run side by side.

The most valuable test in the file sends 50 MB to a visitor who doesn't read, and checks that most of it is still at the server:

```c
/* The server sends as fast as it can, and the visitor doesn't read. The gateway must not collect it all. */
static void test_pressure(void) {
    static char lots[1 << 16];
    memset(lots, 'x', sizeof lots);
    world_open(&w);
    int v = visitor(&w), s = served(&w, 0);
    size_t left = 50000000, got = 0;
    for (int quiet = 0; quiet < 3; quiet++) {
        for (ssize_t n; (n = write(s, lots, sizeof lots)) > 0; quiet = 0) left -= (size_t)n;
        world_turn(&w);
    }
    CHECK(left > 10000000);                             /* the rest waits at the server, where it belongs */
    while (got < 50000000) {
        size_t n = strlen(hear(&w, v));
        got += n;
        if (n == 0 && left == 0) break;
        while (left > 0) {
            ssize_t sent = write(s, lots, left < sizeof lots ? left : sizeof lots);
            if (sent <= 0) break;
            left -= (size_t)sent;
        }
    }
    CHECK_INT(got, 50000000);                           /* and nothing is lost */
    close(s);
    close(v);
    world_close(&w);
}
```

```text
$ ctest --test-dir build
1/1 Test #1: relay ............................   Passed
100% tests passed, 0 tests failed out of 1
```

## Practice

**1.** `struct buf` never grows. Wouldn't it be more robust if it could?

:::answer
No, the fixed size is the promise. Two buffers of 16 KB for each connection means that 1,000 connections need 32 MB, whatever the visitors do. A buffer that grows moves the decision about your memory to the other side.
:::

**2.** Somebody changes `wants` so that it always includes `POLLIN`, even when the buffer is full. What happens?

:::answer
`poll` returns at once, because there's something to read. There's no room, so nothing is read, and `poll` returns at once again. The program works, and one processor runs at 100%. You'd find this with `top`, and in no test that only compares answers.
:::

**3.** `accept_ready` takes one connection in each round. When 500 visitors arrive in the same moment, that's 500 rounds. Let it take up to 64 at a time.

:::hint
`net_accept` returns -1 when nobody is waiting, because the listener doesn't block either. Rename the function, and call it in a loop.
:::

:::solution
Rename `accept_ready` to `accept_one`, and let it take the gate and return a `bool`: `false` where it returns without a connection, `true` at the end. Then:

```c
static void accept_ready(struct watch *w, short events) {
    struct gate *g = OWNER(w, struct gate, listener);
    (void)events;
    for (int i = 0; i < 64 && accept_one(g); i++) {}
}
```

Why not all of them? Because the visitors who are already here are waiting too. The number says how long newcomers may keep the loop busy.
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
add_library(core STATIC core/buf.c)
target_include_directories(core PUBLIC core)

# Everything with sockets, but without main: the tests use it too.
add_library(gate STATIC app/loop.c app/net.c app/relay.c)
target_include_directories(gate PUBLIC app)
target_link_libraries(gate PUBLIC core)

add_executable(torchgate app/main.c)
target_link_libraries(torchgate PRIVATE gate)
install(TARGETS torchgate)

add_executable(backend tools/backend.c)
target_link_libraries(backend PRIVATE gate Threads::Threads)

enable_testing()
add_library(world STATIC tests/world.c)
target_include_directories(world PUBLIC tests)
target_link_libraries(world PUBLIC gate)
foreach(name relay)
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE world)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
```
:::

:::solution .gitignore
```text
build*/
fuzzing/
corpus/
crash-*
```
:::

:::solution core/buf.h and core/buf.c
```c
// buf.h - bytes on their way from one side to the other
#ifndef BUF_H
#define BUF_H
#include <stdbool.h>
#include <stddef.h>

enum { BUF_SIZE = 16384 };

struct buf {
    size_t start, end;                  /* what's inside is data[start] to data[end - 1] */
    char data[BUF_SIZE];
};

static inline size_t buf_used(const struct buf *b) { return b->end - b->start; }
static inline size_t buf_room(const struct buf *b) { return BUF_SIZE - buf_used(b); }
static inline const char *buf_at(const struct buf *b) { return b->data + b->start; }

/* Where new bytes go. Moves what's inside to the front first, so that all the room is in one piece. */
char *buf_tail(struct buf *b);
void buf_drop(struct buf *b, size_t n);

/* All of it or nothing. */
bool buf_add(struct buf *b, const void *data, size_t n);
bool buf_print(struct buf *b, const char *format, ...)
#ifdef __GNUC__
    __attribute__((format(printf, 2, 3)))
#endif
    ;

#endif
```

```c
// buf.c - bytes on their way from one side to the other
#include "buf.h"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

char *buf_tail(struct buf *b) {
    if (b->start > 0) {
        memmove(b->data, b->data + b->start, buf_used(b));
        b->end -= b->start;
        b->start = 0;
    }
    return b->data + b->end;
}

void buf_drop(struct buf *b, size_t n) {
    b->start += n;
    if (b->start == b->end) b->start = b->end = 0;
}

bool buf_add(struct buf *b, const void *data, size_t n) {
    if (n > buf_room(b)) return false;
    memcpy(buf_tail(b), data, n);
    b->end += n;
    return true;
}

bool buf_print(struct buf *b, const char *format, ...) {
    char *tail = buf_tail(b);
    size_t room = buf_room(b);
    va_list args;
    va_start(args, format);
    int n = vsnprintf(tail, room, format, args);
    va_end(args);
    if (n < 0 || (size_t)n >= room) return false;
    b->end += (size_t)n;
    return true;
}
```
:::

:::solution app/gate.h
```c
// gate.h - takes connections and passes everything on to the server behind it
#ifndef GATE_H
#define GATE_H
#include "loop.h"
#include "net.h"

struct gate {
    struct loop *loop;
    struct place server;
    struct watch listener;
    struct conn *conns;                 /* a list of all of them */
    size_t open;
};

/* Fill in loop and server first. */
bool gate_open(struct gate *g, const struct place *listen);

void gate_close(struct gate *g);

#endif
```
:::

:::solution app/loop.h and app/loop.c
```c
// loop.h - one thread that waits for everything at the same time
#ifndef LOOP_H
#define LOOP_H
#include <poll.h>
#include <stdbool.h>
#include <stddef.h>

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
    struct garbage *garbage;
    struct pollfd *fds;                 /* these two have the same order */
    struct watch **watches;
    size_t count, room;
};

void loop_close(struct loop *l);

/* Says what to wait for on w->fd from now on. 0 forgets it, and must be called before the fd is closed. */
bool loop_want(struct loop *l, struct watch *w, short want);

/* Frees it at the end of this round. Until then, an event that's already on its way may still point to it. */
void loop_free(struct loop *l, struct garbage *g);

/* Waits until something happens, at most `most` milliseconds (-1: as long as it takes), and handles it. */
void loop_round(struct loop *l, int most);

#endif
```

```c
// loop.c - one thread that waits for everything at the same time
#define _POSIX_C_SOURCE 200809L
#include "loop.h"
#include <stdlib.h>

static void collect_garbage(struct loop *l) {
    while (l->garbage) {
        struct garbage *g = l->garbage;
        l->garbage = g->next;
        free(g);
    }
}

void loop_close(struct loop *l) {
    collect_garbage(l);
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
    size_t count = l->count;                            /* new ones have to wait for the next round */
    int n = poll(l->fds, (nfds_t)count, most);
    for (size_t i = 0; i < count && n > 0; i++) {
        if (l->fds[i].revents == 0) continue;
        n--;
        struct watch *w = l->watches[i];
        if (!w) continue;                               /* an earlier one has ended it in this round */
        short events = (short)(l->fds[i].revents & (w->want | POLLERR | POLLHUP));
        if (events != 0) w->ready(w, events);
    }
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
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static int usage(void) {
    fprintf(stderr, "usage: torchgate -l ADDRESS:PORT -b ADDRESS:PORT\n"
                    "  -l  where visitors come in\n"
                    "  -b  the server behind the gateway\n");
    return 2;
}

static int fail(const char *what) {
    fprintf(stderr, "torchgate: %s: %s\n", what, strerror(errno));
    return 1;
}

int main(int argc, char **argv) {
    struct loop loop = { 0 };
    struct gate g = { .loop = &loop };
    struct place listen;
    bool has_listen = false, has_server = false;
    for (int c; (c = getopt(argc, argv, "l:b:")) != -1;) {
        bool ok = false;
        if (c == 'l') ok = has_listen = net_place(optarg, &listen);
        if (c == 'b') ok = has_server = net_place(optarg, &g.server);
        if (c != '?' && !ok) fprintf(stderr, "torchgate: can't use -%c %s\n", c, optarg);
        if (!ok) return usage();
    }
    if (optind != argc || !has_listen || !has_server) return usage();
    signal(SIGPIPE, SIG_IGN);           /* writing to a closed connection is an error, and not the end of the program */
    if (!gate_open(&g, &listen)) return fail("can't listen");
    for (;;) loop_round(&loop, -1);
}
```
:::

:::solution app/net.h and app/net.c
```c
// net.h - sockets that never make anybody wait
#ifndef NET_H
#define NET_H
#include <stdbool.h>
#include <stddef.h>
#include <sys/socket.h>

struct place {                          /* an address with its port */
    struct sockaddr_storage address;
    socklen_t size;
};

/* Reads "127.0.0.1:8080" or "[::1]:8080". Numbers only: looking up a name could take seconds. */
bool net_place(const char *text, struct place *out);

/* All of these give -1 if it fails, and errno says why. */
int net_listen(const struct place *p);
int net_accept(int listener, char *text, size_t size);  /* text gets the address of the visitor */
int net_connect(const struct place *p);                 /* only begins to connect */
int net_connect_result(int fd);                         /* 0, EINPROGRESS, or why it failed */
void net_cut(int fd);                                   /* closing will look like an error to the other side */
int net_port(int fd);
void net_wait(int fd);                                  /* from now on, this one does wait: for simple tools */

#endif
```

```c
// net.c - sockets that never make anybody wait
#define _POSIX_C_SOURCE 200809L
#include "net.h"
#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

bool net_place(const char *text, struct place *out) {
    char host[64];
    const char *colon = strrchr(text, ':');
    if (!colon || (size_t)(colon - text) >= sizeof host) return false;
    const char *start = text, *end = colon;
    if (*start == '[' && end > start && end[-1] == ']') {
        start++;
        end--;
    }
    snprintf(host, sizeof host, "%.*s", (int)(end - start), start);
    struct addrinfo hints = { .ai_flags = AI_NUMERICHOST | AI_NUMERICSERV, .ai_socktype = SOCK_STREAM }, *found;
    if (getaddrinfo(host, colon + 1, &hints, &found) != 0) return false;
    memcpy(&out->address, found->ai_addr, found->ai_addrlen);
    out->size = found->ai_addrlen;
    freeaddrinfo(found);
    return true;
}

static int close_and_fail(int fd) {
    int why = errno;
    close(fd);
    errno = why;
    return -1;
}

static bool prepare(int fd) {
    int yes = 1;
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &yes, sizeof yes);     /* send small answers at once */
    return fcntl(fd, F_SETFL, O_NONBLOCK) == 0 && fcntl(fd, F_SETFD, FD_CLOEXEC) == 0;
}

int net_listen(const struct place *p) {
    int fd = socket(p->address.ss_family, SOCK_STREAM, 0), yes = 1;
    if (fd < 0) return -1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof yes);     /* or a restart has to wait a minute */
    if (!prepare(fd) || bind(fd, (const struct sockaddr *)&p->address, p->size) != 0 || listen(fd, 1024) != 0)
        return close_and_fail(fd);
    return fd;
}

int net_accept(int listener, char *text, size_t size) {
    struct place p = { .size = sizeof p.address };
    int fd = accept(listener, (struct sockaddr *)&p.address, &p.size);
    if (fd < 0) return -1;
    if (!prepare(fd)) return close_and_fail(fd);
    if (getnameinfo((struct sockaddr *)&p.address, p.size, text, (socklen_t)size, NULL, 0, NI_NUMERICHOST) != 0)
        snprintf(text, size, "unknown");
    return fd;
}

int net_connect(const struct place *p) {
    int fd = socket(p->address.ss_family, SOCK_STREAM, 0);
    if (fd < 0) return -1;
    if (!prepare(fd)) return close_and_fail(fd);
    if (connect(fd, (const struct sockaddr *)&p->address, p->size) != 0 && errno != EINPROGRESS) return close_and_fail(fd);
    return fd;
}

int net_connect_result(int fd) {
    int result = 0;
    socklen_t size = sizeof result;
    if (getsockopt(fd, SOL_SOCKET, SO_ERROR, &result, &size) != 0) return errno;
    struct place p = { .size = sizeof p.address };
    if (result == 0 && getpeername(fd, (struct sockaddr *)&p.address, &p.size) != 0) return EINPROGRESS;
    return result;
}

void net_cut(int fd) {
    struct linger l = { .l_onoff = 1, .l_linger = 0 };
    setsockopt(fd, SOL_SOCKET, SO_LINGER, &l, sizeof l);
}

int net_port(int fd) {
    struct place p = { .size = sizeof p.address };
    char port[8] = "0";
    if (getsockname(fd, (struct sockaddr *)&p.address, &p.size) != 0) return -1;
    getnameinfo((struct sockaddr *)&p.address, p.size, NULL, 0, port, sizeof port, NI_NUMERICSERV);
    int n = 0;
    for (const char *c = port; *c; c++) n = n * 10 + (*c - '0');
    return n;
}

void net_wait(int fd) { fcntl(fd, F_SETFL, 0); }
```
:::

:::solution app/relay.c
```c
// relay.c - passes on everything, in both directions, without looking at it
#define _POSIX_C_SOURCE 200809L
#include "buf.h"
#include "gate.h"
#include <errno.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <unistd.h>

struct side {                           /* the client, or the server */
    struct watch watch;
    struct conn *conn;
    struct buf in;                      /* what came from this side and isn't on the other one yet */
    bool ended;                         /* it won't send any more */
    bool told;                          /* and the other side knows */
};

struct conn {
    struct garbage garbage;
    struct gate *gate;
    struct conn *next, *before;
    struct side client, server;
    bool connected;
};

#define OWNER(pointer, type, member) ((type *)(void *)((char *)(pointer) - offsetof(type, member)))

static void end(struct conn *c) {
    struct gate *g = c->gate;
    struct side *both[] = { &c->client, &c->server };
    for (int i = 0; i < 2; i++) {
        if (both[i]->watch.fd < 0) continue;
        loop_want(g->loop, &both[i]->watch, 0);
        close(both[i]->watch.fd);
        both[i]->watch.fd = -1;
    }
    *(c->before ? &c->before->next : &g->conns) = c->next;
    if (c->next) c->next->before = c->before;
    g->open--;
    loop_free(g->loop, &c->garbage);
}

/* Sends what has arrived on one side to the other. false if the connection is broken. */
static bool pass_on(struct side *from, struct side *to) {
    while (buf_used(&from->in) > 0) {
        ssize_t n = write(to->watch.fd, buf_at(&from->in), buf_used(&from->in));
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return errno == EAGAIN || errno == EWOULDBLOCK;      /* it's full: later */
        buf_drop(&from->in, (size_t)n);
    }
    if (from->ended && !from->told) {
        shutdown(to->watch.fd, SHUT_WR);
        from->told = true;
    }
    return true;
}

/* We read from a side only while there's room, and wait for it to take something only if there is something. */
static short wants(const struct side *me, const struct side *other) {
    short want = 0;
    if (!me->ended && buf_room(&me->in) > 0) want |= POLLIN;
    if (buf_used(&other->in) > 0) want |= POLLOUT;
    return want;
}

static void step(struct conn *c) {
    struct loop *l = c->gate->loop;
    if (!pass_on(&c->client, &c->server) || !pass_on(&c->server, &c->client) || (c->client.told && c->server.told) ||
        !loop_want(l, &c->client.watch, wants(&c->client, &c->server)) ||
        !loop_want(l, &c->server.watch, wants(&c->server, &c->client))) end(c);
}

static void ready(struct watch *w, short events) {
    struct side *s = OWNER(w, struct side, watch);
    struct conn *c = s->conn;
    if (!c->connected) {                                /* only the server is watched before that */
        if (net_connect_result(w->fd) != 0) {
            end(c);
            return;
        }
        c->connected = true;
    } else if (events & (POLLIN | POLLERR | POLLHUP) && buf_room(&s->in) > 0) {
        char *tail = buf_tail(&s->in);
        ssize_t n = read(w->fd, tail, buf_room(&s->in));
        if (n < 0 && errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR) {
            end(c);
            return;
        }
        if (n == 0) s->ended = true;
        if (n > 0) s->in.end += (size_t)n;
    }
    step(c);
}

static void accept_ready(struct watch *w, short events) {
    struct gate *g = OWNER(w, struct gate, listener);
    char address[64];
    (void)events;
    struct conn *c = calloc(1, sizeof *c);
    if (!c) return;
    c->client.watch = (struct watch){ .fd = net_accept(w->fd, address, sizeof address), .ready = ready };
    if (c->client.watch.fd < 0) {
        free(c);
        return;
    }
    c->gate = g;
    c->client.conn = c->server.conn = c;
    c->server.watch = (struct watch){ .fd = net_connect(&g->server), .ready = ready };
    c->next = g->conns;
    if (g->conns) g->conns->before = c;
    g->conns = c;
    g->open++;
    if (c->server.watch.fd < 0 || !loop_want(g->loop, &c->server.watch, POLLOUT)) end(c);
}

bool gate_open(struct gate *g, const struct place *listen) {
    g->listener = (struct watch){ .fd = net_listen(listen), .ready = accept_ready };
    return g->listener.fd >= 0 && loop_want(g->loop, &g->listener, POLLIN);
}

void gate_close(struct gate *g) {
    while (g->conns) end(g->conns);
    loop_want(g->loop, &g->listener, 0);
    close(g->listener.fd);
}
```
:::

:::solution tools/backend.c
```c
// backend.c - a small web server to try the gateway with. One thread for each connection, and it trusts everybody.
#define _POSIX_C_SOURCE 200809L
#include "net.h"
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static const char *name;

static void say(int fd, const char *text, size_t size) {
    while (size > 0) {
        ssize_t n = write(fd, text, size);
        if (n <= 0) return;
        text += n;
        size -= (size_t)n;
    }
}

/* /          says who it is
   /slow/N    the same after N milliseconds
   /bytes/N   N bytes
   /chunks    an answer in pieces */
static void reply(int fd, const char *request) {
    char target[256] = "", text[512];
    sscanf(request, "%*15s %255s", target);
    long n = 0;
    if (sscanf(target, "/slow/%ld", &n) == 1) nanosleep(&(struct timespec){ .tv_sec = n / 1000, .tv_nsec = n % 1000 * 1000000 }, NULL);
    if (strcmp(target, "/chunks") == 0) {
        snprintf(text, sizeof text, "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n6\r\nfirst\n\r\n7\r\nsecond\n\r\n0\r\n\r\n");
        say(fd, text, strlen(text));
        return;
    }
    if (sscanf(target, "/bytes/%ld", &n) == 1 && n > 0) {
        static const char x[4096];
        snprintf(text, sizeof text, "HTTP/1.1 200 OK\r\nContent-Length: %ld\r\nConnection: close\r\n\r\n", n);
        say(fd, text, strlen(text));
        for (; n > 0; n -= (long)sizeof x) say(fd, x, n < (long)sizeof x ? (size_t)n : sizeof x);
        return;
    }
    char body[128];
    int size = snprintf(body, sizeof body, "hello from %s\n", name);
    snprintf(text, sizeof text, "HTTP/1.1 200 OK\r\nContent-Length: %d\r\nConnection: close\r\n\r\n%s", size, body);
    say(fd, text, strlen(text));
}

static void *serve(void *argument) {
    int fd = (int)(intptr_t)argument;
    char request[20000];
    size_t used = 0;
    ssize_t n;
    while (used < sizeof request - 1 && (n = read(fd, request + used, sizeof request - 1 - used)) > 0) {
        used += (size_t)n;
        request[used] = '\0';
        if (strstr(request, "\r\n\r\n")) {
            reply(fd, request);
            break;
        }
    }
    close(fd);
    return NULL;
}

int main(int argc, char **argv) {
    struct place p;
    if (argc != 2 || !net_place(argv[1], &p)) {
        fprintf(stderr, "usage: backend ADDRESS:PORT\n");
        return 2;
    }
    name = argv[1];
    signal(SIGPIPE, SIG_IGN);
    int listener = net_listen(&p);
    if (listener < 0) {
        perror("backend");
        return 1;
    }
    net_wait(listener);
    pthread_attr_t small;
    pthread_attr_init(&small);
    pthread_attr_setdetachstate(&small, PTHREAD_CREATE_DETACHED);
    pthread_attr_setstacksize(&small, 128 * 1024);
    for (;;) {
        int fd = accept(listener, NULL, NULL);
        pthread_t t;
        if (fd >= 0 && pthread_create(&t, &small, serve, (void *)(intptr_t)fd) != 0) close(fd);
    }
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

:::solution tests/test_relay.c
```c
#define _POSIX_C_SOURCE 200809L
#include "check.h"
#include "world.h"
#include <signal.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <unistd.h>

static struct world w;

static void test_both_ways(void) {
    world_open(&w);
    int v = visitor(&w), s = served(&w, 0);
    CHECK(s >= 0);
    say(&w, v, "anybody there?");
    CHECK_TEXT(hear(&w, s), "anybody there?");
    say(&w, s, "yes");
    CHECK_TEXT(hear(&w, v), "yes");
    shutdown(v, SHUT_WR);                               /* only one direction ends */
    CHECK_TEXT(hear(&w, s), "(closed)");
    say(&w, s, "and one more thing");
    CHECK_TEXT(hear(&w, v), "and one more thing");
    close(s);
    CHECK_TEXT(hear(&w, v), "(closed)");
    CHECK_INT(w.gate.open, 0);
    close(v);
    world_close(&w);
}

static void test_nobody_waits(void) {
    world_open(&w);
    int quiet = visitor(&w), v = visitor(&w);           /* the first one never says anything */
    say(&w, v, "hello");
    int a = served(&w, 0), b = served(&w, 0);
    CHECK_TEXT(hear(&w, a), "");
    CHECK_TEXT(hear(&w, b), "hello");
    CHECK_INT(w.gate.open, 2);
    close(quiet);
    close(v);
    close(a);
    close(b);
    world_turn(&w);
    CHECK_INT(w.gate.open, 0);
    world_close(&w);
}

static void test_dead_server(void) {
    world_open(&w);
    close(w.servers[0]);
    int v = visitor(&w);
    CHECK_TEXT(hear(&w, v), "(closed)");
    CHECK_INT(w.gate.open, 0);
    close(v);
    w.servers[0] = -1;
    world_close(&w);
}

/* The server sends as fast as it can, and the visitor doesn't read. The gateway must not collect it all. */
static void test_pressure(void) {
    static char lots[1 << 16];
    memset(lots, 'x', sizeof lots);
    world_open(&w);
    int v = visitor(&w), s = served(&w, 0);
    size_t left = 50000000, got = 0;
    for (int quiet = 0; quiet < 3; quiet++) {
        for (ssize_t n; (n = write(s, lots, sizeof lots)) > 0; quiet = 0) left -= (size_t)n;
        world_turn(&w);
    }
    CHECK(left > 10000000);                             /* the rest waits at the server, where it belongs */
    while (got < 50000000) {
        size_t n = strlen(hear(&w, v));
        got += n;
        if (n == 0 && left == 0) break;
        while (left > 0) {
            ssize_t sent = write(s, lots, left < sizeof lots ? left : sizeof lots);
            if (sent <= 0) break;
            left -= (size_t)sent;
        }
    }
    CHECK_INT(got, 50000000);                           /* and nothing is lost */
    close(s);
    close(v);
    world_close(&w);
}

int main(void) {
    signal(SIGPIPE, SIG_IGN);
    test_both_ways();
    test_nobody_waits();
    test_dead_server();
    test_pressure();
    return check_result();
}
```
:::

:::solution tests/world.h and tests/world.c
```c
// world.h - a gateway with visitors and servers around it, all in one thread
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

void world_open(struct world *w);
void world_close(struct world *w);
void world_turn(struct world *w);       /* lets the gateway do everything it can do now */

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

void world_open(struct world *w) {
    memset(w, 0, sizeof *w);
    w->gate.loop = &w->loop;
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

Build it, and try it with two terminals:

```bash
cmake -S . -B build -DSANITIZE=ON && cmake --build build && ctest --test-dir build
build/backend 127.0.0.1:9001 &
build/torchgate -l 127.0.0.1:8080 -b 127.0.0.1:9001
```

## Self-check

> [!CHECK]
> - Why can't one thread simply call `read` on one visitor after the other?
> - What stops a fast server from filling the gateway's memory?
> - Why does a program with `POLLOUT` always set use a whole processor?
> - Why is a connection freed at the end of a round?

## Checkpoint

You have a gateway for bytes. It doesn't know what it's carrying, so it can't share requests between servers or refuse the bad ones. Next: [F2.2: Requests from strangers](/tracks/c-full-scale/f2-2-requests-from-strangers), where two programs read the same bytes and see different things.
