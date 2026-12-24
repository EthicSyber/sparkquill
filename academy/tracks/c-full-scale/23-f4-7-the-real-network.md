---
title: "F4.7: The real network"
group: "Level 4: Expert (pyrewire)"
summary: Connect your TCP to Linux with a network card made of software, and let curl download 200 MB from a program that you know down to the last bit.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, linux, testing]
---
## What you'll build

```text
$ sudo build/pyrewire web &
http://10.9.0.2 is there
$ curl http://10.9.0.2/
Every packet of this page was made by pyrewire.
Try /bytes/1000000 as well.
$ time curl -s http://10.9.0.2/bytes/200000000 | wc -c
200000000
0.358 s
```

The address 10.9.0.2 belongs to no computer. There's only your program. It answers the TCP of Linux, and `curl` doesn't notice any difference.

## What you'll learn

- **TUN**: a network card that's a file
- Connecting a pure core to the real world
- Testing against an implementation that isn't yours
- What's still missing in your TCP

## Step 1: a card without a cable

Linux can make a network card that's made of software only. What the system sends to it, a program can **read** from a file. What the program **writes** arrives as if it had come over a cable. VPN programs work like this.

```c
int tun_open(const char *name, const char *address) {
    int fd = open("/dev/net/tun", O_RDWR | O_NONBLOCK | O_CLOEXEC), s = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    struct ifreq r = named(name);
    r.ifr_flags = IFF_TUN | IFF_NO_PI;                  /* whole IP packets, and nothing in front of them */
    bool good = fd >= 0 && s >= 0 && ioctl(fd, TUNSETIFF, &r) == 0;
    good = good && set_address(s, named(name), SIOCSIFADDR, address) == 0;
    good = good && set_address(s, named(name), SIOCSIFNETMASK, "255.255.255.0") == 0;
    r = named(name);
    good = good && ioctl(s, SIOCGIFFLAGS, &r) == 0;
    r.ifr_flags |= IFF_UP;
    good = good && ioctl(s, SIOCSIFFLAGS, &r) == 0;
    if (!good) fprintf(stderr, "pyrewire: can't make a network card: %s%s\n", strerror(errno), errno == EPERM || errno == EACCES ? " (it needs root)" : "");
    if (s >= 0) close(s);
    if (good) return fd;
    if (fd >= 0) close(fd);
    return -1;
}
```

The card gets the address 10.9.0.1, and the system now sends everything for 10.9.0.x there. We're 10.9.0.2. This needs `root`, because whoever controls a network card can read everything that goes through it.

> [!NOTE]
> This only works on Linux. On a Mac, use Docker, in the folder of the project:
>
> `docker run -it --rm --cap-add NET_ADMIN --device /dev/net/tun -v "$PWD":/w -w /w gcc:14 bash`
>
> Inside, install `cmake` with `apt-get update && apt-get install -y cmake`, and build into a folder of its own, for example `build-linux`. We haven't tried this on a Mac. Everything from the other lessons runs without Docker.

## Step 2: the real clock

And now it pays off that the core knows neither time nor files. Not a **single** line in `core/` has changed for this lesson. `real.c` gives it the real time and real packets instead of simulated ones:

```c
static void send_all(struct link *l, uint64_t now) {
    uint8_t packet[PACKET];
    for (size_t n; (n = stack_output(&l->stack, now, packet)) > 0;)
        if (!unlucky(l) && write(l->fd, packet, n) < 0) break;          /* full: that's like a lost packet */
}

/* Sends all that has to go out, and then waits until something happens. */
static void turn(struct link *l) {
    uint8_t packet[65536];
    uint64_t now = clock_now();
    send_all(l, now);
    uint64_t next = stack_next(&l->stack);
    int wait = next == 0 || next > now + SECOND ? 1000 : next > now ? (int)((next - now) / 1000) + 1 : 0;
    struct pollfd p = { .fd = l->fd, .events = POLLIN };
    poll(&p, 1, wait);
    now = clock_now();
    for (int i = 0; i < 64; i++) {
        ssize_t n = read(l->fd, packet, sizeof packet);
        if (n <= 0) break;
        if (unlucky(l)) continue;
        stack_input(&l->stack, packet, (size_t)n, now);
        send_all(l, now);                               /* each packet gets its answer, or Linux can't count them */
    }
    stack_timer(&l->stack, now);
}
```

It's the same loop as in `world.c`: send what's there, wait for the next event, pass it on. The simulation let the clock jump, and here `poll` really waits.

The web server on top of it is small, but it has learned from [torchgate](/tracks/c-full-scale/f2-3-time): whoever does nothing for 30 seconds has to go.

## Step 3: two strangers understand each other

So far, both sides were by you. If you had misunderstood the standard, both would have misunderstood it in the same way, and all tests would be green. Linux was written by other people, from the same document.

`tests/linux.sh` tries it in both directions. `curl` downloads from pyrewire, five times at once, and pyrewire downloads from a web server under Linux:

```text
$ sudo sh tests/linux.sh build/pyrewire
pyrewire and Linux understand each other
```

It worked at the first attempt. That's not because we're so good. The mistakes had been found before, in the simulation, where they're cheap.

You can bring the bad network along too. With `-l 3`, our program throws away three percent of all packets in both directions:

```text
$ sudo build/pyrewire web -l 3 &
$ time curl -s http://10.9.0.2/bytes/3000000 | wc -c
3000000
5.908 s
```

Much slower, but complete. Now Linux has to deal with losses as well.

## Break it: pull the plug

Start a large download, and stop the program in the middle of it, for five seconds:

```text
$ curl -s http://10.9.0.2/bytes/100000000 | wc -c &
$ kill -STOP $(pidof pyrewire); sleep 5
$ kill -CONT $(pidof pyrewire)
100000000
```

For Linux it looked as if somebody had pulled out the cable. It asked again a few times, and when the answers came back, everything went on as if nothing had happened. That's TCP. The whole effort of seven lessons is in this one moment that nobody notices.

## Step 4: what's missing

You could use this program, but you shouldn't build your bank on it. To be honest about it:

- **SACK**: the receiver says exactly which pieces it has. With several losses at once, that's a lot faster.
- **Window scaling**: 64 KB on the way are too little for fast lines over long distances. With 100 ms there and back, you'll never get more than 650 KB per second.
- **Time stamps**: they allow more exact measurements, and protect against very old segments on very fast lines.
- **Keepalive**: if the other side is unplugged and we have nothing to say, we never notice it.
- **IPv6**, and IP packets that arrive in pieces.

The TCP of Linux has tens of thousands of lines, and more than thirty years of experience behind it. Yours has about a thousand. But all the ideas are in there, and you can read the rest now.

## Practice

**1.** `curl -I http://10.9.0.2/` asks for the head only, with `HEAD` instead of `GET`. Add it to `http.c`.

:::hint
`HEAD /` is one letter longer than `GET /`. The answer is the same, but nothing may follow after the empty line.
:::

:::solution
Rename the function to `full_answer`, make it `static`, and give it one more parameter, `const char *method`. It takes the place of `"GET "` in the `memcmp`. Below it comes a new `http_answer`:

```c
size_t http_answer(const char *request, size_t size, char *out, size_t room, uint64_t *more) {
    bool only_head = size > 5 && memcmp(request, "HEAD ", 5) == 0;
    if (only_head) request++, size--;                   /* now it begins with "EAD " */
    size_t n = full_answer(request, size, only_head ? "EAD " : "GET ", out, room, more);
    if (!only_head || n == 0) return n;
    *more = 0;
    return (size_t)(strstr(out, "\r\n\r\n") - out) + 4;
}
```

`Content-Length` stays as it is, because it says what a `GET` would bring.
:::

**2.** Watch a connection with `sudo tcpdump -ni pyre0` while you use `curl`. Who sends the first FIN?

:::answer
pyrewire. The answer says `Connection: close`, and our server closes right after it. The FIN is even in the same packet as the text of the page. So the minute of waiting is ours too.
:::

**3.** On your way through this level, where did the simulation help you, and where couldn't it?

:::answer
It finds everything that has to do with order, loss and time, and it can repeat it. It can't find what you've misunderstood in the standard, because both sides are yours. It also doesn't know what isn't in it, such as a card whose queue is full. That's why you need both.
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

add_executable(pyrewire app/main.c app/http.c app/real.c app/tun.c)
target_link_libraries(pyrewire PRIVATE sim)

enable_testing()
set(TESTS wire tcp world ways attack)
foreach(name ${TESTS})
  add_executable(test_${name} tests/test_${name}.c)
  target_link_libraries(test_${name} PRIVATE sim)
  add_test(NAME ${name} COMMAND test_${name})
endforeach()
add_executable(test_http tests/test_http.c app/http.c)
target_include_directories(test_http PRIVATE app)
add_test(NAME http COMMAND test_http)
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

:::solution app/http.h and app/http.c
```c
// http.h - just enough of a web server to be asked by a real browser
#ifndef HTTP_H
#define HTTP_H
#include <stddef.h>
#include <stdint.h>

/* Looks at what a visitor has said so far. 0: there's more to come. Otherwise the beginning of the answer is in
   `out`, that's its size, and *more is how many bytes of `x` have to follow. */
size_t http_answer(const char *request, size_t size, char *out, size_t room, uint64_t *more);

#endif
```

```c
// http.c - just enough of a web server
#include "http.h"
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static size_t answer(char *out, size_t room, const char *status, uint64_t more, const char *text) {
    int n = snprintf(out, room, "HTTP/1.1 %s\r\nContent-Type: text/plain\r\nContent-Length: %llu\r\nConnection: close\r\n\r\n%s", status,
                     (unsigned long long)(more + strlen(text)), text);
    return n > 0 && (size_t)n < room ? (size_t)n : 0;
}

size_t http_answer(const char *request, size_t size, char *out, size_t room, uint64_t *more) {
    char path[128];
    *more = 0;
    bool whole = false;
    for (size_t i = 3; i < size && !whole; i++) whole = memcmp(request + i - 3, "\r\n\r\n", 4) == 0;
    if (!whole) return 0;
    const char *end = size > 4 && memcmp(request, "GET ", 4) == 0 ? memchr(request + 4, ' ', size - 4) : NULL;
    if (!end || (size_t)(end - request - 4) >= sizeof path) return answer(out, room, "400 Bad Request", 0, "I only understand GET.\n");
    snprintf(path, sizeof path, "%.*s", (int)(end - request - 4), request + 4);
    if (strcmp(path, "/") == 0) return answer(out, room, "200 OK", 0, "Every packet of this page was made by pyrewire.\nTry /bytes/1000000 as well.\n");
    if (strncmp(path, "/bytes/", 7) == 0 && path[7] >= '0' && path[7] <= '9' && strlen(path + 7) < 12) {
        *more = strtoull(path + 7, NULL, 10);
        return answer(out, room, "200 OK", *more, "");
    }
    return answer(out, room, "404 Not Found", 0, "There's nothing here.\n");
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
#include "real.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int usage(void) {
    fprintf(stderr, "usage: pyrewire sim [options]       two computers and a bad network\n"
                    "       pyrewire search [-s SEED] [-N COUNT]   one network after the other\n"
                    "       pyrewire attack KIND         reset, data or flood: somebody who sends false packets\n"
                    "       pyrewire web [-l PERCENT]    a web server for Linux, at http://10.9.0.2\n"
                    "       pyrewire get ADDRESS PATH    asks a web server on this computer: 10.9.0.1:8000\n"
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
    if (strcmp(command, "web") == 0 && optind == argc) return web(p.road.lose);
    if (strcmp(command, "get") == 0 && optind + 2 == argc) return get(argv[optind], argv[optind + 1], p.road.lose);
    return usage();
}
```
:::

:::solution app/real.h and app/real.c
```c
// real.h - pyrewire talks to Linux
#ifndef REAL_H
#define REAL_H

int web(int lose);                                              /* thousandths */
int get(const char *address, const char *path, int lose);       /* address: 10.9.0.1:8000 */

#endif
```

```c
// real.c - pyrewire talks to Linux, over a network card made of software
#define _POSIX_C_SOURCE 200809L
#include "real.h"
#include "http.h"
#include "stack.h"
#include "tun.h"
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum { OURS = 0x0a090002, REQUEST = 4096, IDLE = 30 * SECOND };

struct link {
    struct stack stack;
    int fd, lose;
};

struct visitor {
    struct conn *c;
    char request[REQUEST], head[512];
    size_t asked, head_size, said;
    uint64_t more, deadline;
};

static uint64_t clock_now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * SECOND + (uint64_t)t.tv_nsec / 1000 + 1;
}

static bool link_open(struct link *l, uint16_t port, int lose) {
    uint64_t key[2];
    FILE *f = fopen("/dev/urandom", "rb");
    bool good = f && fread(key, sizeof key, 1, f) == 1;
    if (f) fclose(f);
    if (!good) return false;
    stack_init(&l->stack, OURS, port, 65535, key);
    l->lose = lose;
    l->fd = tun_open("pyre0", "10.9.0.1");
    return l->fd >= 0;
}

static bool unlucky(const struct link *l) { return rand() % 1000 < l->lose; }

static void send_all(struct link *l, uint64_t now) {
    uint8_t packet[PACKET];
    for (size_t n; (n = stack_output(&l->stack, now, packet)) > 0;)
        if (!unlucky(l) && write(l->fd, packet, n) < 0) break;          /* full: that's like a lost packet */
}

/* Sends all that has to go out, and then waits until something happens. */
static void turn(struct link *l) {
    uint8_t packet[65536];
    uint64_t now = clock_now();
    send_all(l, now);
    uint64_t next = stack_next(&l->stack);
    int wait = next == 0 || next > now + SECOND ? 1000 : next > now ? (int)((next - now) / 1000) + 1 : 0;
    struct pollfd p = { .fd = l->fd, .events = POLLIN };
    poll(&p, 1, wait);
    now = clock_now();
    for (int i = 0; i < 64; i++) {
        ssize_t n = read(l->fd, packet, sizeof packet);
        if (n <= 0) break;
        if (unlucky(l)) continue;
        stack_input(&l->stack, packet, (size_t)n, now);
        send_all(l, now);                               /* each packet gets its answer, or Linux can't count them */
    }
    stack_timer(&l->stack, now);
}

/* false: this visitor is done. */
static bool serve(struct visitor *v, uint64_t now) {
    static const uint8_t filling[4096] = "";
    uint32_t n;
    if (now > v->deadline || v->c->state == CLOSED) {
        conn_abort(v->c);
        return false;
    }
    if (v->head_size == 0) {
        v->asked += conn_read(v->c, (uint8_t *)v->request + v->asked, (uint32_t)(sizeof v->request - v->asked));
        v->head_size = http_answer(v->request, v->asked, v->head, sizeof v->head, &v->more);
        if (v->head_size == 0) return v->asked < sizeof v->request && !conn_at_end(v->c);
    }
    if (v->said < v->head_size) {
        n = conn_write(v->c, (const uint8_t *)v->head + v->said, (uint32_t)(v->head_size - v->said));
        v->said += n;
    }
    while (v->said == v->head_size && v->more > 0) {
        n = conn_write(v->c, filling, v->more < sizeof filling ? (uint32_t)v->more : (uint32_t)sizeof filling);
        if (n == 0) return true;
        v->more -= n;
        v->deadline = now + IDLE;                       /* it goes on, so they may stay */
    }
    return v->said < v->head_size;
}

int web(int lose) {
    static struct link l;
    static struct visitor *visitors[MOST_CONNS];
    if (!link_open(&l, 80, lose)) return 1;
    printf("http://10.9.0.2 is there\n");
    fflush(stdout);
    for (;;) {
        turn(&l);
        uint64_t now = clock_now();
        for (int i = 0; i < MOST_CONNS; i++) {
            struct visitor *v = visitors[i];
            struct conn *c;
            if (!v && (c = stack_accept(&l.stack))) {
                v = visitors[i] = calloc(1, sizeof *v);
                if (!v) return 1;
                v->c = c;
                v->deadline = now + IDLE;
            }
            if (!v || serve(v, now)) continue;
            stack_release(&l.stack, v->c);
            free(v);
            visitors[i] = NULL;
        }
    }
}

int get(const char *address, const char *path, int lose) {
    static struct link l;
    unsigned a, b, c, d, port;
    char request[600];
    uint8_t piece[4096];
    if (sscanf(address, "%3u.%3u.%3u.%3u:%5u", &a, &b, &c, &d, &port) != 5 || a > 255 || b > 255 || c > 255 || d > 255 || port > 65535) {
        fprintf(stderr, "pyrewire: an address looks like 10.9.0.1:8000\n");
        return 2;
    }
    if (!link_open(&l, 0, lose)) return 1;
    int n = snprintf(request, sizeof request, "GET %s HTTP/1.0\r\nHost: %u.%u.%u.%u\r\n\r\n", path, a, b, c, d);
    struct conn *to = stack_connect(&l.stack, a << 24 | b << 16 | c << 8 | d, (uint16_t)port, (uint16_t)(40000 + clock_now() % 20000), clock_now());
    if (!to || n < 0 || (size_t)n >= sizeof request) return 1;
    conn_write(to, (const uint8_t *)request, (uint32_t)n);
    while (!conn_at_end(to)) {
        turn(&l);
        for (uint32_t got; (got = conn_read(to, piece, sizeof piece)) > 0;) fwrite(piece, 1, got, stdout);
    }
    bool good = to->state != CLOSED;
    if (!good) fprintf(stderr, "pyrewire: %s\n", ending_text(to->ending));
    conn_close(to);
    while (to->state != CLOSED && to->state != TIME_WAIT) turn(&l);     /* say goodbye */
    close(l.fd);
    return good && fflush(stdout) == 0 ? 0 : 1;
}
```
:::

:::solution app/tun.h and app/tun.c
```c
// tun.h - a network card made of software: what Linux sends to it, a program can read, and the other way round
#ifndef TUN_H
#define TUN_H

/* Makes the card `name` with this address, for example 10.9.0.1. Needs root. Returns -1 and says why, or a file. */
int tun_open(const char *name, const char *address);

#endif
```

```c
// tun.c - a network card made of software. Only Linux has it like this.
#define _GNU_SOURCE
#include "tun.h"
#include <stdbool.h>
#include <stdio.h>
#ifdef __linux__
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/if.h>
#include <linux/if_tun.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

static struct ifreq named(const char *name) {
    struct ifreq r;
    memset(&r, 0, sizeof r);
    snprintf(r.ifr_name, sizeof r.ifr_name, "%s", name);
    return r;
}

static int set_address(int s, struct ifreq r, unsigned long what, const char *address) {
    struct sockaddr_in a = { .sin_family = AF_INET };
    if (inet_pton(AF_INET, address, &a.sin_addr) != 1) return -1;
    memcpy(&r.ifr_addr, &a, sizeof a);
    return ioctl(s, what, &r);
}

int tun_open(const char *name, const char *address) {
    int fd = open("/dev/net/tun", O_RDWR | O_NONBLOCK | O_CLOEXEC), s = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    struct ifreq r = named(name);
    r.ifr_flags = IFF_TUN | IFF_NO_PI;                  /* whole IP packets, and nothing in front of them */
    bool good = fd >= 0 && s >= 0 && ioctl(fd, TUNSETIFF, &r) == 0;
    good = good && set_address(s, named(name), SIOCSIFADDR, address) == 0;
    good = good && set_address(s, named(name), SIOCSIFNETMASK, "255.255.255.0") == 0;
    r = named(name);
    good = good && ioctl(s, SIOCGIFFLAGS, &r) == 0;
    r.ifr_flags |= IFF_UP;
    good = good && ioctl(s, SIOCSIFFLAGS, &r) == 0;
    if (!good) fprintf(stderr, "pyrewire: can't make a network card: %s%s\n", strerror(errno), errno == EPERM || errno == EACCES ? " (it needs root)" : "");
    if (s >= 0) close(s);
    if (good) return fd;
    if (fd >= 0) close(fd);
    return -1;
}
#else
int tun_open(const char *name, const char *address) {
    fprintf(stderr, "pyrewire: %s (%s) can only be made on Linux; F4.7 says how to do it in Docker\n", name, address);
    return -1;
}
#endif
```
:::

:::solution tests/linux.sh
```sh
#!/bin/sh
# pyrewire against the TCP of Linux. Needs root, curl and python3. Usage: sudo sh tests/linux.sh build/pyrewire
program=$1 dir=$(mktemp -d)
trap 'kill $web $python 2> /dev/null; rm -rf "$dir"' EXIT
fail() { echo "$1"; exit 1; }
get() { curl -s --noproxy '*' -m 60 "$@"; }

for loss in 0 3; do
    "$program" web -l "$loss" > "$dir/out" & web=$!
    sleep 1
    grep -q there "$dir/out" || fail "it doesn't start"
    get http://10.9.0.2/ | grep -q "made by pyrewire" || fail "no page"
    for i in 1 2 3 4 5; do get http://10.9.0.2/bytes/1000000 | wc -c > "$dir/$i" & pids="$pids $!"; done
    wait $pids
    for i in 1 2 3 4 5; do [ "$(cat "$dir/$i")" -eq 1000000 ] || fail "a download is incomplete"; done
    kill "$web"; wait "$web" 2> /dev/null; pids=
done

head -c 2000000 /dev/urandom > "$dir/file"
(cd "$dir" && exec python3 -m http.server 8000 > /dev/null 2>&1) & python=$!
sleep 1
"$program" get -l 1 10.9.0.1:8000 /file | tail -c 2000000 | cmp - "$dir/file" || fail "the file is different"
echo "pyrewire and Linux understand each other"
```
:::

:::solution tests/test_http.c
```c
// The small web server
#include "check.h"
#include "http.h"

int main(void) {
    char out[512];
    uint64_t more;
    static const char *whole = "GET /bytes/1000 HTTP/1.1\r\nHost: x\r\n\r\n";
    for (size_t n = 0; n < strlen(whole); n++) CHECK_INT(http_answer(whole, n, out, sizeof out, &more), 0);
    CHECK(http_answer(whole, strlen(whole), out, sizeof out, &more) > 0);
    CHECK_INT(more, 1000);
    CHECK(strstr(out, "200 OK") && strstr(out, "Content-Length: 1000\r\n"));
    static const struct { const char *request, *status; } cases[] = {
        { "GET / HTTP/1.1\r\n\r\n", "200 OK" }, { "GET /no HTTP/1.1\r\n\r\n", "404" }, { "GET /bytes/ HTTP/1.1\r\n\r\n", "404" },
        { "GET /bytes/999999999999999 HTTP/1.1\r\n\r\n", "404" }, { "POST / HTTP/1.1\r\n\r\n", "400" }, { "GET\r\n\r\n", "400" }, { "\r\n\r\n", "400" },
    };
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; i++) {
        size_t n = http_answer(cases[i].request, strlen(cases[i].request), out, sizeof out, &more);
        CHECK(n > 0 && n == strlen(out) && strstr(out, cases[i].status));
        CHECK_INT(more, 0);
    }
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

  fuzz:
    runs-on: ubuntu-latest
    env:
      CC: clang
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build -DSANITIZE=ON -DFUZZ=ON
      - run: cmake --build build --parallel
      - run: mkdir -p corpus && build/fuzz_tcp -max_total_time=120 -max_len=600 corpus

  linux:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - run: cmake -S . -B build && cmake --build build --parallel
      - run: sudo sh tests/linux.sh build/pyrewire
```
:::

## Self-check

> [!CHECK]
> - What does a program get when it reads from a TUN device?
> - Why didn't the core have to change?
> - What does a test against Linux show that no simulation can show?
> - Why can this TCP never be fast over a long distance?

## Checkpoint

That was the last level. Look back for a moment. You began with a file that lied about its length. Since then you've built a program that watches a network, one that carries thousands of connections, a library that measures itself against the best there is, and now the thing that everything else stands on.

What stays isn't the four programs. It's the way of working: a pure core and a thin edge, checks for everything that comes from outside, measuring before guessing, and saying what has to be true so clearly that a machine can look for the case in which it isn't. That works in every language, and for every project that you'll build from here on.
