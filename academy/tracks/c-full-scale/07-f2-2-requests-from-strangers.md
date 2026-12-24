---
title: "F2.2: Requests from strangers"
group: "Level 2: Running (torchgate)"
summary: Teach the gateway HTTP, and only the part of it that can't be misunderstood, because an attacker lives from two programs reading the same bytes differently.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, secure-coding, web-security]
---
## What you'll build

torchgate understands requests now. It writes a line for each one, and refuses what it doesn't understand:

```text
$ torchgate -l 127.0.0.1:8080 -b 127.0.0.1:9001
127.0.0.1 200 26 bytes GET /
127.0.0.1 200 5000000 bytes GET /bytes/5000000
127.0.0.1 400 0 bytes refused: a length and chunks
```

## What you'll learn

- What HTTP looks like on the wire, and where a message ends
- **Request smuggling**, an attack on the space between two programs
- Parsing without copying
- A connection as a machine with a few states

## Step 1: a request, byte by byte

This is what `curl` sends:

```text
POST /search HTTP/1.1\r\n
Host: shop.example\r\n
Content-Length: 5\r\n
\r\n
hello
```

First comes the **head**: a line with the method and the target, then headers, then an empty line. After it comes the **body**. A connection is often used for several requests, one behind the other. So the receiver has to know exactly where a body ends, because the next request begins there. There are two ways to say it:

- `Content-Length: 5` says the size in advance.
- `Transfer-Encoding: chunked` sends pieces. Each has its size in hexadecimal in front, and a piece of size 0 is the end. Servers use it when they don't know the size yet.

## Break it: two readers, two opinions

What if a request has **both**? Here's a program with two readers. One looks for the length first, the other for chunks. Each of them, alone, works perfectly:

```c
// naive.c - the same bytes, read by two programs
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char bytes[] =
    "POST /search HTTP/1.1\r\nHost: shop\r\nContent-Length: 47\r\nTransfer-Encoding: chunked\r\n\r\n"
    "0\r\n\r\n"
    "GET /admin/delete HTTP/1.1\r\nHost: shop\r\n\r\n";

/* This one looks for a length first. */
static const char *gateway(const char *body) {
    return body + atoi(strstr(bytes, "Content-Length: ") + 16);
}

/* This one looks for chunks first. */
static const char *server(const char *body) {
    for (;;) {
        char *data;
        long size = strtol(body, &data, 16);
        body = data + 2 + size + 2;
        if (size == 0) return body;
    }
}

static void show(const char *who, const char *(*body_end)(const char *body)) {
    const char *at = bytes;
    printf("%s sees:", who);
    while (*at) {
        printf("  %.*s", (int)strcspn(at, "\r"), at);
        const char *body = strstr(at, "\r\n\r\n") + 4;
        at = at == bytes ? body_end(body) : body;
    }
    printf("\n");
}

int main(void) {
    show("the gateway", gateway);
    show("the server ", server);
}
```

```text
$ ./naive
the gateway sees:  POST /search HTTP/1.1
the server  sees:  POST /search HTTP/1.1  GET /admin/delete HTTP/1.1
```

The gateway saw one harmless request and let it pass. The server saw two. The second one was never checked by anybody, and if the gateway is the place where access to `/admin` is blocked, it's now open.

This is **request smuggling**. It hit large websites again and again after 2019, and the cause was always the same: two programs, both correct in their own eyes, with different opinions about where a message ends.

You can't fix the servers behind you. But you can make sure that nothing ambiguous gets past you.

> [!NOTE]
> A gateway must not ask "can I read this somehow?". It has to ask "will everybody read this the same way?". When the answer isn't yes, refuse.

## Step 2: be strict

Old advice says: be generous in what you accept. For a gateway it's wrong. This decides where a body ends:

```c
/* Where does the body end? Two different answers in one head are an attack, so there may be only one. */
static const char *read_framing(struct head *h) {
    bool length = false, chunks = false;
    for (size_t i = 0; i < h->nheaders; i++) {
        const struct header *x = &h->headers[i];
        if (text_is(x->name, "Content-Length")) {
            if (length) return "two lengths";
            if (!read_length(x->value, &h->length)) return "a length that isn't a number";
            length = true;
        } else if (text_is(x->name, "Transfer-Encoding")) {
            if (chunks || !text_is(x->value, "chunked")) return "an encoding we don't know";
            chunks = true;
        }
    }
    if (length && chunks) return "a length and chunks";
    if (chunks && h->minor == 0) return "chunks in HTTP/1.0";
    if (length) h->framing = h->length > 0 ? BY_LENGTH : NO_BODY;
    if (chunks) h->framing = BY_CHUNKS;
    return NULL;
}
```

And here are the tricks as tests. Each of them is something that one program reads differently from another, or that has no business in a request:

```c
/* What one program reads differently from another, or what has no business in a request */
static void test_refused(void) {
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: 4\r\nTransfer-Encoding: chunked\r\n\r\n"), "a length and chunks");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: 4\r\nContent-Length: 5\r\n\r\n"), "two lengths");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: 4, 4\r\n\r\n"), "a length that isn't a number");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: +4\r\n\r\n"), "a length that isn't a number");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: 18446744073709551620\r\n\r\n"), "a length that isn't a number");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Transfer-Encoding: xchunked\r\n\r\n"), "an encoding we don't know");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Transfer-Encoding: chunked, identity\r\n\r\n"), "an encoding we don't know");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Transfer-Encoding : chunked\r\n\r\n"), "a header without a proper name");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST " folded: 1\r\n\r\n"), "a header without a proper name");
    CHECK_TEXT(problem("GET / HTTP/1.1\r\n" HOST "X: 1\nTransfer-Encoding: chunked\r\n\r\n"), "control characters in a header");
    CHECK_TEXT(problem("GET / HTTP/1.1\r\n" HOST "Connection: Content-Length\r\n\r\n"), "Connection names a header that can't be left out");
    CHECK_TEXT(problem("GET / HTTP/1.1\r\n" HOST "Host: b\r\n\r\n"), "not exactly one Host");
    CHECK_TEXT(problem("GET / HTTP/1.1\r\n\r\n"), "not exactly one Host");
    CHECK_TEXT(problem("GET http://b/ HTTP/1.1\r\n" HOST "\r\n"), "a target that isn't a path");
    CHECK_TEXT(problem("GET /\x1b[2J HTTP/1.1\r\n" HOST "\r\n"), "a strange target");
    CHECK_TEXT(problem("GET  / HTTP/1.1\r\n" HOST "\r\n"), "a strange target");
    CHECK_TEXT(problem("GET / HTTP/2.0\r\n" HOST "\r\n"), "a version we don't know");
    CHECK_TEXT(problem("POST / HTTP/1.0\r\nTransfer-Encoding: chunked\r\n\r\n"), "chunks in HTTP/1.0");

    char many[4096] = "GET / HTTP/1.1\r\n" HOST;
    for (int i = 0; i < MAX_HEADERS; i++) strcat(many, "X: 1\r\n");
    strcat(many, "\r\n");
    CHECK_TEXT(problem(many), "too many headers");
}
```

Look at `Transfer-Encoding : chunked`, with a space before the colon. Some servers ignore the space and see chunks. Others see an unknown header and use the length. That's already enough.

Or `X: 1\nTransfer-Encoding: chunked`. A line in HTTP ends with `\r\n`. Some programs also accept `\n` alone, and see a header there that the others don't.

`is_target` allows nothing but visible ASCII. That protects a second place: our log. Without it, a visitor could put a line break into the target and write log lines of their own.

## Step 3: parse without copying

`parse_request` allocates nothing and copies nothing. It gives you pieces of the buffer:

```c
struct text {                           /* a piece of the buffer; it doesn't end with '\0' */
    const char *at;
    size_t size;
};
```

Such a piece doesn't end with `'\0'`, so `strlen` and `strcmp` are out. For that there's `text_is`, and `%.*s` for printing. In return there's nothing to free, and no way to forget it. One rule comes with it: a `struct head` is only valid while the buffer doesn't move. That's why `read_request` in `gate.c` uses it and throws it away in the same function.

The parser only starts when the head is complete. `head_size` looks for the empty line, and it remembers how far it has looked. Without that, a visitor who sends a large head byte by byte makes you search the same 16 KB again for every single byte. That's cheap for them and expensive for you.

## Step 4: find the end of the body

The body isn't stored. It's passed on while it arrives, and all we keep is the place where we are:

```c
size_t body_take(struct body *b, const char *data, size_t size) {
    if (b->done || b->bad) return 0;
    if (b->framing == UNTIL_CLOSE) return size;
    size_t at = 0;
    while (at < size && !b->done) {
        if (b->framing == BY_LENGTH || b->state == DATA) {
            size_t n = size - at < b->left ? size - at : (size_t)b->left;
            at += n;
            b->left -= n;
            if (b->left > 0) break;
            if (b->framing == BY_LENGTH) b->done = true;
            else b->state = DATA_CR;
        } else if (!chunk_step(b, data[at++])) {
            b->bad = true;
            return 0;
        }
    }
    return at;
}
```

The network cuts data wherever it likes, even in the middle of `\r\n`. So this has to give the same result for every way of cutting, and that's exactly what the test does:

```c
/* However the network cuts a body into pieces, its end is at the same place. */
static void test_body(void) {
    const char *chunks = "5\r\nhello\r\n1A\r\nabcdefghijklmnopqrstuvwxyz\r\n0\r\n\r\nGET";
    for (size_t step = 1; step < 60; step++) {
        size_t taken;
        struct body b = take(BY_CHUNKS, 0, chunks, step, &taken);
        CHECK(b.done && !b.bad);
        CHECK_INT(taken, strlen(chunks) - 3);
        b = take(BY_LENGTH, 7, "1234567GET", step, &taken);
        CHECK(b.done);
        CHECK_INT(taken, 7);
    }
    const char *const bad[] = {
        "\r\n", "5;x=1\r\nhello\r\n", "0x5\r\n", "5\nhello", "5\r\nhelloXX", "0\r\nX: 1\r\n\r\n", "fffffffffffffffff\r\n", "-1\r\n", " 5\r\n",
    };
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        size_t taken;
        CHECK(take(BY_CHUNKS, 0, bad[i], 100, &taken).bad);
        CHECK(take(BY_CHUNKS, 0, bad[i], 1, &taken).bad);
    }
}
```

Chunks may have extensions (`5;name=value`) and headers after the last one. Hardly anybody uses them, and parsers disagree about them. torchgate refuses both.

## Step 5: write a new head

We don't pass on the head as it came. We write a new one, from what we have understood:

```c
bool write_request(struct buf *b, const struct head *h, const char *client) {
    size_t before = buf_used(b);
    return whole(b, before,
           add_text(b, h->method) && buf_add(b, " ", 1) && add_text(b, h->target) &&
           buf_print(b, " HTTP/1.%d\r\n", h->minor) && add_headers(b, h, "X-Forwarded-For") &&
           buf_print(b, "X-Forwarded-For: %s\r\nConnection: close\r\n\r\n", client));
}
```

That's the second half of the protection. Even if we had overlooked something strange, the server gets a clean head in our own words.

Two headers are ours. `X-Forwarded-For` says who the visitor is, because the server only sees the gateway. If the visitor has sent one, it's dropped, or anybody could pretend to be anybody. And `Connection: close` means one connection to the server for each request. A connection that's used again would save time. It would also put requests of different visitors behind each other, and that's what turns a small misunderstanding into somebody else's answer.

> [!PITFALL]
> `size_t before = buf_used(b);` has a line of its own, and it didn't at first. `whole(b, buf_used(b), add_text(...) && ...)` looks fine. But C doesn't say which argument is worked out first. Clang measured before writing and GCC after it, so the same test passed with one and failed with the other. Always test with two compilers.

## Step 6: a connection is a machine with states

A visitor's connection goes through these phases, and may start again from the beginning:

```c
enum phase {
    IDLE,                               /* nothing has arrived since the last answer */
    HEAD,                               /* a part of the head of a request is here */
    CONNECT,                            /* waiting for the connection to a server */
    ANSWER,                             /* waiting for the head of its answer */
    BODY,                               /* passing on the answer */
    LAST,                               /* sending the last bytes to the client */
    GOODBYE                             /* all is sent; waiting for the client to close */
};
```

`work` does one small thing that's possible in the current phase, and `step` calls it until there's nothing left to do. After that, it works out what to wait for. So it doesn't matter why we were called, or how much has arrived. There's one place that decides.

When the server fails, what we can still say depends on the phase:

| Phase | What we do |
|---|---|
| before the answer | a clean `502 Bad Gateway` |
| in the middle of the answer | break the connection, with a reset |

In the second case, the head with `200 OK` is already gone. If we just closed the connection, half a file could look like a whole one. With the reset, the visitor's program knows that something went wrong.

And `GOODBYE`? After the last answer we close our half and keep reading for a moment. If you close a socket while there are unread bytes in it, the system sends a reset, and the reset can overtake your answer. The visitor who sent too much would then never see the message that says so.

## Step 7: test it with the real thing

The tests from the last lesson had bytes. These have requests, and the most important one checks what did **not** happen:

```c
static void test_smuggling(void) {
    world_open(&w);
    int v = visitor(&w);
    say(&w, v, "POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 6\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\nG");
    CHECK(begins(hear(&w, v), "HTTP/1.1 400 Bad Request\r\n"));
    CHECK_INT(served(&w, 0), -1);                       /* no server has seen any of it */
    close(v);
    world_close(&w);
}
```

`test_pieces` sends a whole request byte by byte, and gets the answer the same way. If the phases have a gap somewhere, it shows up there.

## Practice

**1.** Two `Content-Length` headers with the **same** number aren't ambiguous. Why refuse them anyway?

:::answer
RFC 9112 allows a server to accept that. But no normal program sends it. If it arrives, somebody is trying something out, or something in between is broken. Every special case that you accept is one more that you have to get right.
:::

**2.** The server wants to know whether the visitor came through HTTPS. By convention that's in `X-Forwarded-Proto`. Send `X-Forwarded-Proto: http` with every request. What do you have to do with one that comes from the visitor?

:::hint
`add_headers` can leave out one header. Now it's two.
:::

:::solution
Drop it, for the same reason as `X-Forwarded-For`. In `add_headers`, use `if (is_private(h, x->name) || is_ours(x->name)) continue;` without the parameter `leave_out`, and add:

```c
/* Headers that only we may write. One from the visitor could be a lie. */
static bool is_ours(struct text name) { return text_is(name, "X-Forwarded-For") || text_is(name, "X-Forwarded-Proto"); }
```

Then add the new header in `write_request`. `write_response` now drops these two as well, which does no harm: they mean nothing in an answer.
:::

**3.** A visitor sends `GET / HTTP/1.1` with `Content-Length: 1000000000000`. What does torchgate do?

:::answer
It passes on the request and waits for the body, and never holds more than 16 KB of it. The number is only a counter. Today, though, it waits forever, and so does the visitor's connection. That's the next lesson.
:::

## The files

`app/relay.c` and `tests/test_relay.c` have done their work. Delete both.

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
add_library(core STATIC core/buf.c core/http.c)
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

enable_testing()
foreach(name http)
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

:::solution core/http.h and core/http.c
```c
// http.h - HTTP/1.1 (RFC 9112), and only what can't be misunderstood
#ifndef HTTP_H
#define HTTP_H
#include "buf.h"
#include <stdint.h>

enum { MAX_HEADERS = 100, MAX_HEAD = BUF_SIZE - 512 };  /* the rest is for the headers we add */

struct text {                           /* a piece of the buffer; it doesn't end with '\0' */
    const char *at;
    size_t size;
};

struct header {
    struct text name, value;
};

enum framing { NO_BODY, BY_LENGTH, BY_CHUNKS, UNTIL_CLOSE };

struct head {
    struct text method, target;         /* of a request */
    int status;                         /* of a response */
    struct text reason;
    int minor;                          /* 0 or 1, as in HTTP/1.1 */
    struct header headers[MAX_HEADERS];
    size_t nheaders;
    enum framing framing;               /* how to find the end of the body */
    uint64_t length;                    /* BY_LENGTH only */
    bool close;                         /* the other side wants to close the connection afterwards */
};

/* The size of the head with its empty line, or 0 if that hasn't arrived yet. *searched is where the last
   call stopped; begin with 0. */
size_t head_size(const char *data, size_t size, size_t *searched);

/* Both want a complete head. NULL if all is well, otherwise what's wrong. */
const char *parse_request(const char *data, size_t size, struct head *out);
const char *parse_response(const char *data, size_t size, bool to_head, struct head *out);

/* Write the head for the other side: without what was only meant for us, and with what we have to add.
   false if there's no room. */
bool write_request(struct buf *b, const struct head *h, const char *client);
bool write_response(struct buf *b, const struct head *h, bool close);

struct body {
    enum framing framing;
    uint64_t left;                      /* in the body, or in this chunk */
    int state;
    bool done, bad;
};

struct body body_start(const struct head *h);

/* How many of these bytes belong to the body. Stops at its end, and sets done; or sets bad. */
size_t body_take(struct body *b, const char *data, size_t size);

bool text_is(struct text t, const char *word);      /* upper or lower case doesn't matter */

#endif
```

```c
// http.c - reads and writes the heads of HTTP messages, and finds the end of a body
#include "http.h"
#include <string.h>

static char lower(char c) { return c >= 'A' && c <= 'Z' ? (char)(c - 'A' + 'a') : c; }

static bool same(struct text a, struct text b) {
    if (a.size != b.size) return false;
    for (size_t i = 0; i < a.size; i++)
        if (lower(a.at[i]) != lower(b.at[i])) return false;
    return true;
}

bool text_is(struct text t, const char *word) { return same(t, (struct text){ word, strlen(word) }); }

size_t head_size(const char *data, size_t size, size_t *searched) {
    for (size_t i = *searched; i + 4 <= size; i++) {
        if (data[i] == '\r' && memcmp(data + i, "\r\n\r\n", 4) == 0) return i + 4;
        *searched = i + 1;
    }
    return 0;
}

/* The characters of a method or a header name */
static bool is_token(struct text t) {
    for (size_t i = 0; i < t.size; i++) {
        char c = lower(t.at[i]);
        if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || (c != '\0' && strchr("!#$%&'*+-.^_`|~", c)))) return false;
    }
    return t.size > 0;
}

/* No control characters: above all no lone \r or \n, which some servers take for the end of a line. */
static bool is_clean(struct text t) {
    for (size_t i = 0; i < t.size; i++) {
        unsigned char c = (unsigned char)t.at[i];
        if ((c < ' ' && c != '\t') || c == 0x7f) return false;
    }
    return true;
}

/* What a target may contain: visible ASCII, so it can't disturb a log file or a terminal either. */
static bool is_target(struct text t) {
    for (size_t i = 0; i < t.size; i++)
        if (t.at[i] < '!' || t.at[i] > '~') return false;
    return t.size > 0;
}

/* Cuts off everything up to `end` and moves t behind it. */
static bool cut(struct text *t, const char *end, struct text *out) {
    size_t n = strlen(end);
    for (size_t i = 0; i + n <= t->size; i++) {
        if (memcmp(t->at + i, end, n) == 0) {
            *out = (struct text){ t->at, i };
            t->at += i + n;
            t->size -= i + n;
            return true;
        }
    }
    return false;
}

static bool read_version(struct text t, int *minor) {
    if (t.size != 8 || memcmp(t.at, "HTTP/1.", 7) != 0 || (t.at[7] != '0' && t.at[7] != '1')) return false;
    *minor = t.at[7] - '0';
    return true;
}

static bool read_length(struct text t, uint64_t *out) {
    uint64_t n = 0;
    if (t.size == 0 || t.size > 18) return false;       /* 18 digits always fit into 64 bits */
    for (size_t i = 0; i < t.size; i++) {
        if (t.at[i] < '0' || t.at[i] > '9') return false;
        n = n * 10 + (uint64_t)(t.at[i] - '0');
    }
    *out = n;
    return true;
}

static const char *read_headers(struct text rest, struct head *h) {
    struct text line;
    while (cut(&rest, "\r\n", &line) && line.size > 0) {
        struct header x;
        if (h->nheaders == MAX_HEADERS) return "too many headers";
        if (!cut(&line, ":", &x.name) || !is_token(x.name)) return "a header without a proper name";
        while (line.size > 0 && (line.at[0] == ' ' || line.at[0] == '\t')) line.at++, line.size--;
        while (line.size > 0 && (line.at[line.size - 1] == ' ' || line.at[line.size - 1] == '\t')) line.size--;
        if (!is_clean(line)) return "control characters in a header";
        x.value = line;
        h->headers[h->nheaders++] = x;
    }
    return NULL;
}

/* Where does the body end? Two different answers in one head are an attack, so there may be only one. */
static const char *read_framing(struct head *h) {
    bool length = false, chunks = false;
    for (size_t i = 0; i < h->nheaders; i++) {
        const struct header *x = &h->headers[i];
        if (text_is(x->name, "Content-Length")) {
            if (length) return "two lengths";
            if (!read_length(x->value, &h->length)) return "a length that isn't a number";
            length = true;
        } else if (text_is(x->name, "Transfer-Encoding")) {
            if (chunks || !text_is(x->value, "chunked")) return "an encoding we don't know";
            chunks = true;
        }
    }
    if (length && chunks) return "a length and chunks";
    if (chunks && h->minor == 0) return "chunks in HTTP/1.0";
    if (length) h->framing = h->length > 0 ? BY_LENGTH : NO_BODY;
    if (chunks) h->framing = BY_CHUNKS;
    return NULL;
}

/* Goes through a list such as "close, x-debug". */
static bool next_word(struct text *list, struct text *word) {
    while (list->size > 0) {
        if (!cut(list, ",", word)) {
            *word = *list;
            list->size = 0;
        }
        while (word->size > 0 && (word->at[0] == ' ' || word->at[0] == '\t')) word->at++, word->size--;
        while (word->size > 0 && (word->at[word->size - 1] == ' ' || word->at[word->size - 1] == '\t')) word->size--;
        if (word->size > 0) return true;
    }
    return false;
}

/* The Connection header names other headers that aren't passed on. It must not name one that others rely on. */
static const char *read_connection(struct head *h) {
    h->close = h->minor == 0;
    for (size_t i = 0; i < h->nheaders; i++) {
        if (!text_is(h->headers[i].name, "Connection")) continue;
        struct text list = h->headers[i].value, word;
        while (next_word(&list, &word)) {
            if (text_is(word, "close")) h->close = true;
            if (text_is(word, "Host") || text_is(word, "Content-Length") || text_is(word, "Transfer-Encoding"))
                return "Connection names a header that can't be left out";
        }
    }
    return NULL;
}

static const char *read_rest(struct text rest, struct head *h) {
    const char *problem = read_headers(rest, h);
    if (!problem) problem = read_framing(h);
    if (!problem) problem = read_connection(h);
    return problem;
}

const char *parse_request(const char *data, size_t size, struct head *h) {
    struct text rest = { data, size }, line, version;
    h->nheaders = 0;
    h->framing = NO_BODY;
    h->length = 0;
    if (!cut(&rest, "\r\n", &line)) return "no first line";
    if (!cut(&line, " ", &h->method) || !is_token(h->method)) return "a method that isn't a word";
    if (!cut(&line, " ", &h->target) || !is_target(h->target)) return "a strange target";
    if (h->target.at[0] != '/' && !text_is(h->target, "*")) return "a target that isn't a path";
    version = line;
    if (!read_version(version, &h->minor)) return "a version we don't know";
    const char *problem = read_rest(rest, h);
    if (problem) return problem;
    int hosts = 0;
    for (size_t i = 0; i < h->nheaders; i++) hosts += text_is(h->headers[i].name, "Host");
    if (hosts > 1 || (hosts == 0 && h->minor == 1)) return "not exactly one Host";
    return NULL;
}

const char *parse_response(const char *data, size_t size, bool to_head, struct head *h) {
    struct text rest = { data, size }, line, version, status;
    h->nheaders = 0;
    h->framing = UNTIL_CLOSE;
    h->length = 0;
    if (!cut(&rest, "\r\n", &line)) return "no first line";
    if (!cut(&line, " ", &version) || !read_version(version, &h->minor)) return "a version we don't know";
    if (!cut(&line, " ", &status)) {                    /* the reason may be missing */
        status = line;
        line.size = 0;
    }
    uint64_t number;
    if (status.size != 3 || !read_length(status, &number) || number < 100) return "a status that isn't one";
    h->status = (int)number;
    h->reason = line;
    if (!is_clean(h->reason)) return "control characters in the reason";
    const char *problem = read_rest(rest, h);
    if (!problem && (to_head || h->status < 200 || h->status == 204 || h->status == 304)) h->framing = NO_BODY;
    return problem;
}

/* Is this header only for the next machine, and not for the one behind it? */
static bool is_private(const struct head *h, struct text name) {
    static const char *const always[] = { "Connection", "Keep-Alive", "Proxy-Connection", "TE", "Trailer", "Upgrade" };
    for (size_t i = 0; i < sizeof always / sizeof always[0]; i++)
        if (text_is(name, always[i])) return true;
    for (size_t i = 0; i < h->nheaders; i++) {
        if (!text_is(h->headers[i].name, "Connection")) continue;
        struct text list = h->headers[i].value, word;
        while (next_word(&list, &word))
            if (same(word, name)) return true;
    }
    return false;
}

static bool add_text(struct buf *b, struct text t) { return buf_add(b, t.at, t.size); }

static bool add_headers(struct buf *b, const struct head *h, const char *leave_out) {
    for (size_t i = 0; i < h->nheaders; i++) {
        const struct header *x = &h->headers[i];
        if (is_private(h, x->name) || text_is(x->name, leave_out)) continue;
        if (!add_text(b, x->name) || !buf_add(b, ": ", 2) || !add_text(b, x->value) || !buf_add(b, "\r\n", 2)) return false;
    }
    return true;
}

/* What was written before the room ran out is taken back. */
static bool whole(struct buf *b, size_t before, bool ok) {
    if (!ok) b->end = b->start + before;
    return ok;
}

bool write_request(struct buf *b, const struct head *h, const char *client) {
    size_t before = buf_used(b);
    return whole(b, before,
           add_text(b, h->method) && buf_add(b, " ", 1) && add_text(b, h->target) &&
           buf_print(b, " HTTP/1.%d\r\n", h->minor) && add_headers(b, h, "X-Forwarded-For") &&
           buf_print(b, "X-Forwarded-For: %s\r\nConnection: close\r\n\r\n", client));
}

bool write_response(struct buf *b, const struct head *h, bool close) {
    size_t before = buf_used(b);
    return whole(b, before,
           buf_print(b, "HTTP/1.1 %d ", h->status) && add_text(b, h->reason) && buf_add(b, "\r\n", 2) &&
           add_headers(b, h, "") && buf_print(b, "%s\r\n", close ? "Connection: close\r\n" : ""));
}

enum { SIZE_FIRST, SIZE_MORE, SIZE_LF, DATA, DATA_CR, DATA_LF, LAST_CR, LAST_LF };

struct body body_start(const struct head *h) {
    return (struct body){ .framing = h->framing, .left = h->length, .state = SIZE_FIRST, .done = h->framing == NO_BODY };
}

static int hex(char c) {
    c = lower(c);
    return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
}

/* One byte of the frame around the chunks: "1a\r\n" data "\r\n" ... "0\r\n\r\n". Extensions and trailers are refused. */
static bool chunk_step(struct body *b, char c) {
    switch (b->state) {
    case SIZE_FIRST:
        b->left = 0;
        b->state = SIZE_MORE;
        if (hex(c) < 0) return false;
        /* fall through */
    case SIZE_MORE:
        if (c == '\r') {
            b->state = SIZE_LF;
            return true;
        }
        if (hex(c) < 0 || b->left >> 56 != 0) return false;
        b->left = b->left * 16 + (uint64_t)hex(c);
        return true;
    case SIZE_LF: b->state = b->left > 0 ? DATA : LAST_CR; return c == '\n';
    case DATA_CR: b->state = DATA_LF; return c == '\r';
    case DATA_LF: b->state = SIZE_FIRST; return c == '\n';
    case LAST_CR: b->state = LAST_LF; return c == '\r';
    case LAST_LF: b->done = true; return c == '\n';
    default: return false;
    }
}

size_t body_take(struct body *b, const char *data, size_t size) {
    if (b->done || b->bad) return 0;
    if (b->framing == UNTIL_CLOSE) return size;
    size_t at = 0;
    while (at < size && !b->done) {
        if (b->framing == BY_LENGTH || b->state == DATA) {
            size_t n = size - at < b->left ? size - at : (size_t)b->left;
            at += n;
            b->left -= n;
            if (b->left > 0) break;
            if (b->framing == BY_LENGTH) b->done = true;
            else b->state = DATA_CR;
        } else if (!chunk_step(b, data[at++])) {
            b->bad = true;
            return 0;
        }
    }
    return at;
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

struct gate {
    struct loop *loop;
    struct place server;
    FILE *log;                          /* one line for each request, or NULL */
    struct watch listener;
    struct conn *conns;                 /* a list of all of them */
    size_t open;
};

/* Fill in loop, server and log first. */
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
    int status;
    uint64_t bytes;
    char what[128];                     /* method and target, for the log */
    struct buf from_client, to_server, from_server, to_client;
};

struct conn {
    struct garbage garbage;
    struct gate *gate;
    struct conn *next, *before;
    struct watch client;
    struct exchange *x;
    enum phase phase;
    bool ended;                         /* the client won't send any more */
    char address[64];
};

#define OWNER(pointer, type, member) ((type *)(void *)((char *)(pointer) - offsetof(type, member)))

static void step(struct conn *c);
static void server_ready(struct watch *w, short events);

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
        fprintf(log, "%s %d %llu bytes %s\n", c->address, x->status, (unsigned long long)x->bytes, x->what);
    x->status = 0;
}

static void end(struct conn *c) {
    struct gate *g = c->gate;
    if (c->x) write_log(c);
    drop_exchange(c);
    loop_want(g->loop, &c->client, 0);
    close(c->client.fd);
    c->client.fd = -1;
    *(c->before ? &c->before->next : &g->conns) = c->next;
    if (c->next) c->next->before = c->before;
    g->open--;
    loop_free(g->loop, &c->garbage);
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
        return;
    }
    c->phase = IDLE;
    if (buf_used(&x->from_client) == 0) {
        drop_exchange(c);
        return;
    }
    /* The next request is already here. */
    x->server_ended = x->server_broken = false;
    x->server_searched = 0;
    x->from_server.start = x->from_server.end = 0;
    x->bytes = 0;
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
        }
    } else if (events & (POLLIN | POLLERR | POLLHUP) && !fill(w->fd, &x->from_server, &x->server_ended)) {
        x->server_ended = x->server_broken = true;
    }
    step(c);
}

static void accept_ready(struct watch *w, short events) {
    struct gate *g = OWNER(w, struct gate, listener);
    (void)events;
    for (int i = 0; i < 64; i++) {                      /* then the others get their turn */
        struct conn *c = calloc(1, sizeof *c);
        if (!c) return;
        c->client = (struct watch){ .fd = net_accept(w->fd, c->address, sizeof c->address), .ready = client_ready };
        if (c->client.fd < 0) {
            free(c);
            return;
        }
        c->gate = g;
        c->next = g->conns;
        if (g->conns) g->conns->before = c;
        g->conns = c;
        g->open++;
        if (!loop_want(g->loop, &c->client, POLLIN)) end(c);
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
    struct gate g = { .loop = &loop, .log = stdout };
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
    setvbuf(stdout, NULL, _IOLBF, 0);                   /* so each line of the log is there at once */
    if (!gate_open(&g, &listen)) return fail("can't listen");
    for (;;) loop_round(&loop, -1);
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

static bool begins(const char *text, const char *with) { return strncmp(text, with, strlen(with)) == 0; }
static bool ends(const char *text, const char *with) {
    size_t a = strlen(text), b = strlen(with);
    return a >= b && strcmp(text + a - b, with) == 0;
}

static void test_pass(void) {
    world_open(&w);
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
    world_open(&w);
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
    world_open(&w);
    int v = visitor(&w);
    say(&w, v, "POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 6\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\nG");
    CHECK(begins(hear(&w, v), "HTTP/1.1 400 Bad Request\r\n"));
    CHECK_INT(served(&w, 0), -1);                       /* no server has seen any of it */
    close(v);
    world_close(&w);
}

static void test_broken_server(void) {
    world_open(&w);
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

    world_turn(&w);
    CHECK_INT(w.gate.open, 0);
    world_close(&w);
}

/* The server sends as fast as it can, and the visitor doesn't read. The gateway must not collect it all. */
static void test_pressure(void) {
    static char lots[1 << 16];
    memset(lots, 'x', sizeof lots);
    world_open(&w);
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

int main(void) {
    signal(SIGPIPE, SIG_IGN);
    test_pass();
    test_pieces();
    test_smuggling();
    test_broken_server();
    test_pressure();
    return check_result();
}
```
:::

:::solution tests/test_http.c
```c
#include "check.h"
#include "http.h"
#include <stdlib.h>

#define HOST "Host: a\r\n"

static const char *request(const char *text, struct head *h) { return parse_request(text, strlen(text), h); }

/* What's wrong with it, or "" */
static const char *problem(const char *text) {
    struct head h;
    const char *p = request(text, &h);
    return p ? p : "";
}

static void test_head_size(void) {
    const char *text = "GET / HTTP/1.1\r\nHost: a\r\n\r\nrest";
    size_t searched = 0;
    for (size_t n = 0; n < 27; n++) CHECK_INT(head_size(text, n, &searched), 0);
    CHECK_INT(head_size(text, 31, &searched), 27);
}

static void test_request(void) {
    struct head h;
    CHECK(!request("POST /a?b=1 HTTP/1.1\r\nHost: x.example\r\nContent-Length:  12 \r\nConnection: close, X-Secret\r\nX-Secret: 1\r\n\r\n", &h));
    CHECK(text_is(h.method, "POST"));
    CHECK(text_is(h.target, "/a?b=1"));
    CHECK_INT(h.nheaders, 4);
    CHECK_INT(h.framing, BY_LENGTH);
    CHECK_INT(h.length, 12);
    CHECK(h.close);

    static struct buf b;
    CHECK(write_request(&b, &h, "192.0.2.7"));
    CHECK(buf_add(&b, "", 1));
    CHECK_TEXT(buf_at(&b), "POST /a?b=1 HTTP/1.1\r\nHost: x.example\r\nContent-Length: 12\r\n"
                           "X-Forwarded-For: 192.0.2.7\r\nConnection: close\r\n\r\n");
    CHECK(!request("GET / HTTP/1.0\r\n\r\n", &h));
    CHECK(h.close);
}

/* What one program reads differently from another, or what has no business in a request */
static void test_refused(void) {
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: 4\r\nTransfer-Encoding: chunked\r\n\r\n"), "a length and chunks");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: 4\r\nContent-Length: 5\r\n\r\n"), "two lengths");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: 4, 4\r\n\r\n"), "a length that isn't a number");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: +4\r\n\r\n"), "a length that isn't a number");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Content-Length: 18446744073709551620\r\n\r\n"), "a length that isn't a number");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Transfer-Encoding: xchunked\r\n\r\n"), "an encoding we don't know");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Transfer-Encoding: chunked, identity\r\n\r\n"), "an encoding we don't know");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST "Transfer-Encoding : chunked\r\n\r\n"), "a header without a proper name");
    CHECK_TEXT(problem("POST / HTTP/1.1\r\n" HOST " folded: 1\r\n\r\n"), "a header without a proper name");
    CHECK_TEXT(problem("GET / HTTP/1.1\r\n" HOST "X: 1\nTransfer-Encoding: chunked\r\n\r\n"), "control characters in a header");
    CHECK_TEXT(problem("GET / HTTP/1.1\r\n" HOST "Connection: Content-Length\r\n\r\n"), "Connection names a header that can't be left out");
    CHECK_TEXT(problem("GET / HTTP/1.1\r\n" HOST "Host: b\r\n\r\n"), "not exactly one Host");
    CHECK_TEXT(problem("GET / HTTP/1.1\r\n\r\n"), "not exactly one Host");
    CHECK_TEXT(problem("GET http://b/ HTTP/1.1\r\n" HOST "\r\n"), "a target that isn't a path");
    CHECK_TEXT(problem("GET /\x1b[2J HTTP/1.1\r\n" HOST "\r\n"), "a strange target");
    CHECK_TEXT(problem("GET  / HTTP/1.1\r\n" HOST "\r\n"), "a strange target");
    CHECK_TEXT(problem("GET / HTTP/2.0\r\n" HOST "\r\n"), "a version we don't know");
    CHECK_TEXT(problem("POST / HTTP/1.0\r\nTransfer-Encoding: chunked\r\n\r\n"), "chunks in HTTP/1.0");

    char many[4096] = "GET / HTTP/1.1\r\n" HOST;
    for (int i = 0; i < MAX_HEADERS; i++) strcat(many, "X: 1\r\n");
    strcat(many, "\r\n");
    CHECK_TEXT(problem(many), "too many headers");
}

static void test_response(void) {
    struct head h;
    const char *plain = "HTTP/1.1 200\r\nTransfer-Encoding: chunked\r\nKeep-Alive: 5\r\n\r\n";
    CHECK(!parse_response(plain, strlen(plain), false, &h));
    CHECK_INT(h.status, 200);
    CHECK_INT(h.framing, BY_CHUNKS);
    static struct buf b;
    CHECK(write_response(&b, &h, true));
    CHECK(buf_add(&b, "", 1));
    CHECK_TEXT(buf_at(&b), "HTTP/1.1 200 \r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n");
    CHECK(!parse_response(plain, strlen(plain), true, &h));
    CHECK_INT(h.framing, NO_BODY);
    const char *old = "HTTP/1.0 200 OK\r\n\r\n";
    CHECK(!parse_response(old, strlen(old), false, &h));
    CHECK_INT(h.framing, UNTIL_CLOSE);
    CHECK(parse_response("SSH-2.0-x\r\n\r\n", 13, false, &h) != NULL);
}

/* No room: nothing at all is written, and what was there stays. */
static void test_no_room(void) {
    static struct buf b;
    struct head h;
    CHECK(!request("GET / HTTP/1.1\r\n" HOST "\r\n", &h));
    b.end = BUF_SIZE - 50;
    CHECK(!write_request(&b, &h, "192.0.2.7"));
    CHECK_INT(buf_used(&b), BUF_SIZE - 50);
}

static struct body take(enum framing framing, uint64_t length, const char *data, size_t step, size_t *taken) {
    struct head h = { .framing = framing, .length = length };
    struct body b = body_start(&h);
    size_t size = strlen(data);
    *taken = 0;
    while (*taken < size && !b.done && !b.bad) {
        size_t n = size - *taken < step ? size - *taken : step;
        *taken += body_take(&b, data + *taken, n);
    }
    return b;
}

/* However the network cuts a body into pieces, its end is at the same place. */
static void test_body(void) {
    const char *chunks = "5\r\nhello\r\n1A\r\nabcdefghijklmnopqrstuvwxyz\r\n0\r\n\r\nGET";
    for (size_t step = 1; step < 60; step++) {
        size_t taken;
        struct body b = take(BY_CHUNKS, 0, chunks, step, &taken);
        CHECK(b.done && !b.bad);
        CHECK_INT(taken, strlen(chunks) - 3);
        b = take(BY_LENGTH, 7, "1234567GET", step, &taken);
        CHECK(b.done);
        CHECK_INT(taken, 7);
    }
    const char *const bad[] = {
        "\r\n", "5;x=1\r\nhello\r\n", "0x5\r\n", "5\nhello", "5\r\nhelloXX", "0\r\nX: 1\r\n\r\n", "fffffffffffffffff\r\n", "-1\r\n", " 5\r\n",
    };
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        size_t taken;
        CHECK(take(BY_CHUNKS, 0, bad[i], 100, &taken).bad);
        CHECK(take(BY_CHUNKS, 0, bad[i], 1, &taken).bad);
    }
}

int main(void) {
    test_head_size();
    test_request();
    test_refused();
    test_response();
    test_no_room();
    test_body();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - Why is a request with a length and chunks dangerous, although each server alone handles it?
> - Why does the gateway write a new head and not pass on the old one?
> - What does `head_size` remember, and which attack does that prevent?
> - Why does an answer that breaks off end with a reset?

## Checkpoint

Whatever gets through is understood the same way on both sides. But a visitor can still take a connection and keep it, forever. Next: [F2.3: Time](/tracks/c-full-scale/f2-3-time).
