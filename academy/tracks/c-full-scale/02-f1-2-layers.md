---
title: "F1.2: Layers inside layers"
group: "Level 1: Solid (sparkscope)"
summary: Take a packet apart, header by header, treat every length in it as a claim, and test the decoder with packets you build yourself.
decks: [c-lang]
labs: [linux-networking]
tags: [c, networking, secure-coding]
---
## What you'll build

```text
$ sparkscope packets demo.pcap | head -n 6
     1  08:00:01  udp   10.20.0.21:42522       > 10.20.0.2:53              34
     2  08:00:01  udp   10.20.0.2:53           > 10.20.0.21:42522          50
     3  08:00:01  tcp   10.20.0.21:40941       > 203.0.113.40:443           0  S
     4  08:00:01  tcp   203.0.113.40:443       > 10.20.0.21:40941           0  SA
     5  08:00:01  tcp   10.20.0.21:40941       > 203.0.113.40:443           0  A
     6  08:00:01  tcp   10.20.0.21:40941       > 203.0.113.40:443         392  A
$ sparkscope packets demo.pcap | sed -n '1555,1558p'
  1555  08:03:10  tcp   10.20.0.99:51000       > 10.20.0.5:1                0  S
  1556  08:03:10  tcp   10.20.0.5:1            > 10.20.0.99:51000           0  AR
  1557  08:03:10  tcp   10.20.0.99:51000       > 10.20.0.5:2                0  S
  1558  08:03:10  tcp   10.20.0.5:2            > 10.20.0.99:51000           0  AR
```

Number, time, protocol, who to whom, how many bytes of data, and the flags of the connection.

## What you'll learn

- How a packet is built, and why one header leads to the next
- Telling apart "cut off", "damaged" and "not for us"
- Three lengths that say different things, and which one to believe
- Tests that make their own input, and tests that try every place to cut

## Step 1: what's in a packet

A packet is an envelope in an envelope in an envelope. Each header says what's in the next one:

```text
Ethernet   14 bytes    from which network card to which, and: "IPv4 inside"
IPv4       20 to 60    from which address to which, and: "TCP inside"
TCP        20 to 60    from which port to which, flags, and then the data
```

- An **address** says which machine, for example `10.20.0.21`. IPv4 has 4 bytes for it, IPv6 has 16.
- A **port** says which program on that machine. Web servers listen on 443, name servers on 53.
- TCP makes a **connection**. It starts with a packet that has the flag `S` (SYN), and the other side answers with `SA`. `F` ends it, and `R` means "go away".
- UDP has no connections, only single messages.

All of it ends up in one struct:

```c
struct packet {
    int64_t time;
    struct address from, to;
    uint8_t protocol;
    uint16_t from_port, to_port;        /* 0 if the protocol has none, or for a later fragment */
    uint8_t flags;                      /* TCP only */
    uint32_t size;                      /* bytes of data on the wire, without any headers */
    struct view data;                   /* the part of them that was captured */
};
```

There's no Ethernet in it, no header lengths and no checksums. The struct has what the **rest of the program** wants to know, and not what the packet looks like. Everything about headers stays in `packet.c`.

## Break it: a struct on top of the bytes

Many books and many programs do it like this:

```c
// naive.c - the headers as structs (the fields of the structs are left out here)
static void show(const uint8_t *bytes, size_t size) {
    const struct ipv4 *ip = (const void *)(bytes + sizeof(struct ethernet));
    const struct tcp_header *tcp = (const void *)((const uint8_t *)ip + (ip->version_length & 15) * 4);
    size_t headers = sizeof(struct ethernet) + (ip->version_length & 15) * 4 + (tcp->offset >> 4) * 4;
    printf("port %u > %u, %zu bytes of data\n", ntohs(tcp->from), ntohs(tcp->to), size - headers);
}
```

Give it a packet that opens a connection and carries no data at all. Then change **one byte** in it, the one with the length of the IPv4 header:

```text
$ ./naive
port 40000 > 443, 6 bytes of data
$ ./naive one-byte-changed
port 512 > 0, 18446744073709551602 bytes of data
```

- **6 bytes of data that don't exist.** Ethernet frames have to be at least 60 bytes long. This packet has 54, so the network card added 6 zeros. The size of the frame isn't the size of the packet.
- **18 billion billion bytes.** The header claims to be longer than the packet. `size - headers` goes below zero, and an unsigned number then starts again at the top. The next `memcpy` with that size is the end of the program, or worse.

UndefinedBehaviorSanitizer has one more complaint:

```text
runtime error: member access within misaligned address 0x50400000001e for type 'const struct ipv4',
which requires 4 byte alignment
```

The IPv4 header begins after 14 bytes, and 14 can't be divided by 4. Your laptop forgives that. Other processors don't, and a compiler may rely on it never happening.

## Step 2: read, then ask once

This is the same thing with a view:

```c
static enum packet_result read_ipv4(struct view v, struct packet *p) {
    struct view start = v;
    uint8_t first = view_u8(&v);
    view_take(&v, 1);
    uint32_t total = view_be16(&v);
    view_take(&v, 2);
    uint16_t fragment = view_be16(&v) & 0x1fff;
    view_take(&v, 1);
    p->protocol = view_u8(&v);
    view_take(&v, 2);
    p->from.family = p->to.family = 4;
    view_copy(&v, p->from.bytes, 4);
    view_copy(&v, p->to.bytes, 4);
    if (!v.ok) return PACKET_CUT;

    uint32_t header = (uint32_t)(first & 15) * 4;
    if (total == 0) total = (uint32_t)start.left;       /* a big packet that the network card will split */
    if (first >> 4 != 4 || header < 20 || total < header) return PACKET_BAD;
    v = limit(start, total);                            /* whatever follows is padding */
    view_take(&v, header);
    if (!v.ok) return PACKET_CUT;
    if (fragment != 0) {                                /* no ports in here, only more data */
        p->size = total - header;
        p->data = v;
        return PACKET_OK;
    }
    return read_transport(v, total - header, p);
}
```

Read it from top to bottom. First come all the fields, then one question: did we go past the end? After that come the questions about the **content**.

`view_take(&v, header)` jumps over the whole header, options included. That's why `start` was kept: the first fields were read to find out how long the header is, and then the jump is made from the beginning.

The line with `total == 0` is there because of real computers. With big transfers, the system hands the network card one huge packet and lets the card cut it up. A capture sees it before that, with a length of 0.

## Step 3: which length is true?

There are three:

| Length | Says | Can be wrong because |
|---|---|---|
| bytes in the file | what we may touch | never, `input.c` has read them |
| total length in the header | how long the packet was | somebody else wrote it |
| size of the frame | what was on the wire | there's padding at the end |

They're used for different things. The view has its limit from the **first** one, always. `limit` can make it shorter, when the header says that less belongs to the packet, and never longer:

```c
/* The part of v that belongs to a layer which says it has n more bytes. Less may have been captured. */
static struct view limit(struct view v, size_t n) {
    if (v.left > n) v.left = n;
    return v;
}
```

And `size`, which is what the report shows, comes from the **second** one. So a capture that kept only 96 bytes of each packet still gives the right number of transferred bytes.

## Step 4: four kinds of answers

```c
enum packet_result {
    PACKET_OK,
    PACKET_NOT_IP,                      /* fine, but nothing for us: ARP, spanning tree ... */
    PACKET_CUT,                         /* the headers go on after the end of what was captured */
    PACKET_BAD                          /* the headers contradict themselves */
};
```

It would be easier to return `false` for the last three. But they mean different things to the person who reads the report. Many `CUT` packets mean "capture again with a larger snapshot". One `BAD` packet is odd, and a thousand of them are an attack on somebody's decoder. `NOT_IP` means that all is well.

The compiler helps you with this. `main.c` has a `switch` over the results, without a `default`. If you add a fifth one, `-Wall` shows you every `switch` that doesn't know it yet.

## Step 5: IPv6 has a chain

IPv4 has its options inside of the header. IPv6 puts them into headers of their own, and each one names the next:

```c
static enum packet_result read_ipv6(struct view v, struct packet *p) {
    if (view_u8(&v) >> 4 != 6) return v.ok ? PACKET_BAD : PACKET_CUT;
    view_take(&v, 3);
    uint32_t size = view_be16(&v);
    uint8_t next = view_u8(&v);
    view_take(&v, 1);
    p->from.family = p->to.family = 6;
    view_copy(&v, p->from.bytes, 16);
    view_copy(&v, p->to.bytes, 16);
    if (!v.ok) return PACKET_CUT;
    if (size == 0) size = (uint32_t)v.left;
    v = limit(v, size);

    bool later_fragment = false;
    while (is_extension(next) && !later_fragment) {
        uint8_t kind = next;
        next = view_u8(&v);
        uint32_t length = view_u8(&v);
        uint32_t header = kind == 44 ? 8 : (length + 1) * 8;
        if (kind == 44) {
            later_fragment = view_be16(&v) >> 3 != 0;
            view_take(&v, 4);
        } else {
            view_take(&v, header - 2);
        }
        if (header > size) return PACKET_BAD;
        if (!v.ok) return PACKET_CUT;
        size -= header;
    }
    p->protocol = next;
    if (later_fragment) {
        p->size = size;
        p->data = v;
        return PACKET_OK;
    }
    return read_transport(v, size, p);
}
```

A loop that is controlled by the packet needs a reason to end. Here it's this: every round takes at least 8 bytes out of the view, and when there are none left, `v.ok` is false. Make that check for every loop you write over untrusted input: **what gets smaller in each round?**

And something that surprises many people: big packets can be sent in pieces, called fragments. Only the **first** piece has the port numbers in it. In the others there's data in the same place. If you read ports from there, you get numbers that look perfectly normal and mean nothing. So `packet.h` says "0 for a later fragment", and there's a test for it.

## Step 6: build what you need

Where do you get a packet with a VLAN tag, a header of 16 bytes, or a cut in the middle? You could search for captures on the internet. Better, build it:

```c
static void tcp_over_ipv4(void) {
    struct frame f = build_tcp("10.20.0.21", 40000, "203.0.113.10", 443,
                               (struct tcp){ .flags = "A", .data = "hello", .size = 5 });
    struct packet p;
    char text[ADDRESS_TEXT];
    CHECK_INT(f.size, 60);                              /* 54 bytes of headers, 5 of data, 1 of padding */
    CHECK_INT(read_frame(&f, &p), PACKET_OK);
    CHECK_TEXT(address_text(&p.from, text), "10.20.0.21");
    CHECK_TEXT(address_text(&p.to, text), "203.0.113.10");
    CHECK(p.from_port == 40000 && p.to_port == 443);
    CHECK_INT(p.flags, TCP_ACK);
    CHECK_INT(p.size, 5);
    CHECK(p.data.left == 5 && memcmp(p.data.at, "hello", 5) == 0);
}

static void inside_a_vlan(void) {
    struct frame f = build_udp("10.0.0.1", 1, "10.0.0.2", 2, "x", 1);
    struct packet p;
    memmove(f.bytes + 16, f.bytes + 12, f.size - 12);
    memcpy(f.bytes + 12, "\x81\x00\x00\x1e", 4);
    f.size += 4;
    CHECK_INT(read_frame(&f, &p), PACKET_OK);
    CHECK_INT(p.to_port, 2);
}
```

`build.c` makes a correct packet from what you give it. To get a wrong one, change a byte afterwards. The table reads like a list of lies:

```c
static void headers_that_lie(void) {
    static const struct { size_t at; uint8_t value; const char *what; } lies[] = {
        { 14, 0x65, "version 6 in an IPv4 packet" },
        { 14, 0x44, "an IPv4 header of 16 bytes" },
        { 14, 0x4f, "a header longer than the packet" },
        { 17, 19, "a packet shorter than its header" },
        { 17, 39, "a packet that ends inside the TCP header" },
        { 46, 0x40, "a TCP header of 16 bytes" },
        { 46, 0xf0, "a TCP header longer than the packet" },
    };
    for (size_t i = 0; i < sizeof lies / sizeof lies[0]; i++) {
        struct frame f = build_tcp("10.0.0.1", 1, "10.0.0.2", 2, (struct tcp){ .flags = "S" });
        struct packet p;
        f.bytes[lies[i].at] = lies[i].value;
        enum packet_result result = read_frame(&f, &p);
        if (result != PACKET_BAD) printf("%s:\n", lies[i].what);
        CHECK_INT(result, PACKET_BAD);
    }
}
```

Next to each lie, the test says what it is. In half a year, `{ 46, 0xf0 }` alone won't tell you anything.

And then the test that finds the most bugs for the least work:

```c
/* Cut after every possible byte: before the end of the headers there's no result, afterwards there is. */
static void cut_anywhere(void) {
    struct frame f = build_tcp("10.0.0.1", 1, "10.0.0.2", 2, (struct tcp){ .flags = "S" });
    struct packet p;
    for (f.size = 0; f.size < 54; f.size++) CHECK_INT(read_frame(&f, &p), PACKET_CUT);
    CHECK_INT(read_frame(&f, &p), PACKET_OK);
}
```

It doesn't pick a place to cut. It takes **all of them**. If one field in the decoder forgets to check, there's one length at which this fails.

> [!TIP]
> When a test makes both the input and the expected answer, it can be wrong in the same way as the program. So compare with somebody else at least once. If you have Wireshark, `tshark -r demo.pcap -T fields -e ip.src -e tcp.srcport -e tcp.len` prints the same facts. For this lesson, a script compared all 4,796 packets of the demo and some hundred from a real connection: no difference.

## Practice

**1.** `packet_read` fills a struct of its own and copies it to `*out` at the very end. Why not write to `*out` directly?

:::answer
If the packet turns out to be bad halfway through, `*out` would hold half of it: new addresses with the ports of the packet before. Somebody who forgets to check the result would then work with a mixture. This way there's a complete packet or the old value.
:::

**2.** An IPv4 header has a checksum. To check it, add up the header as 16-bit numbers, the checksum included. Whatever doesn't fit into 16 bits is added at the bottom again. If the result has all bits set, the header is undamaged. Write `ipv4_checksum_ok`.

:::hint
A view already gives you 16-bit numbers in network order. The sum of thirty of them fits easily into a `uint32_t`.
:::

:::solution
```c
/* Adds up the whole header, the checksum included. If nothing was damaged, all 16 bits are 1. */
bool ipv4_checksum_ok(struct view header) {
    uint32_t sum = 0;
    while (header.left >= 2) sum += view_be16(&header);
    while (sum >> 16) sum = (sum & 0xffff) + (sum >> 16);
    return sum == 0xffff;
}
```

The parameter is a copy of the view, so the function can use it up without disturbing anybody.
:::

**3.** Should sparkscope leave out packets with a wrong checksum?

:::answer
No. When you capture on the computer that sends, most checksums are wrong: the system leaves the calculation to the network card, and the capture sees the packet before that. You'd throw away half of the traffic. It's worth a counter, and not more.
:::

## The files

In `CMakeLists.txt`, add `core/packet.c` to the library and `packet` to the list of tests:

```cmake
add_library(core STATIC core/view.c core/capture.c core/packet.c)
```

```cmake
foreach(name view capture packet)
```

:::solution core/packet.h
```c
// packet.h - from the bytes of one packet to who talks to whom
#ifndef PACKET_H
#define PACKET_H
#include "view.h"

struct address {
    uint8_t bytes[16];                  /* IPv4 uses the first four */
    uint8_t family;                     /* 4, 6, or 0 for none */
};

enum { PROTO_ICMP = 1, PROTO_TCP = 6, PROTO_UDP = 17, PROTO_ICMP6 = 58 };
enum { TCP_FIN = 1, TCP_SYN = 2, TCP_RST = 4, TCP_ACK = 16 };

struct packet {
    int64_t time;
    struct address from, to;
    uint8_t protocol;
    uint16_t from_port, to_port;        /* 0 if the protocol has none, or for a later fragment */
    uint8_t flags;                      /* TCP only */
    uint32_t size;                      /* bytes of data on the wire, without any headers */
    struct view data;                   /* the part of them that was captured */
};

enum packet_result {
    PACKET_OK,
    PACKET_NOT_IP,                      /* fine, but nothing for us: ARP, spanning tree ... */
    PACKET_CUT,                         /* the headers go on after the end of what was captured */
    PACKET_BAD                          /* the headers contradict themselves */
};

enum packet_result packet_read(struct view frame, int64_t time, struct packet *out);

enum { ADDRESS_TEXT = 46 };
const char *address_text(const struct address *a, char out[ADDRESS_TEXT]);
bool address_equal(const struct address *a, const struct address *b);
const char *protocol_name(uint8_t protocol);

#endif
```
:::

:::solution core/packet.c
```c
// packet.c - Ethernet, then IPv4 or IPv6, then TCP or UDP. Every length is a claim to be checked.
#define _POSIX_C_SOURCE 200809L
#include "packet.h"
#include <arpa/inet.h>
#include <stdio.h>
#include <string.h>

enum { TYPE_IPV4 = 0x0800, TYPE_VLAN = 0x8100, TYPE_QINQ = 0x88a8, TYPE_IPV6 = 0x86dd };

/* The part of v that belongs to a layer which says it has n more bytes. Less may have been captured. */
static struct view limit(struct view v, size_t n) {
    if (v.left > n) v.left = n;
    return v;
}

static enum packet_result read_transport(struct view v, uint32_t size, struct packet *p) {
    uint32_t header;
    if (p->protocol == PROTO_TCP) {
        struct view start = v;
        p->from_port = view_be16(&v);
        p->to_port = view_be16(&v);
        view_take(&v, 8);                               /* sequence and acknowledgement numbers */
        header = (uint32_t)(view_u8(&v) >> 4) * 4;
        p->flags = view_u8(&v);
        if (!v.ok) return PACKET_CUT;
        if (header < 20) return PACKET_BAD;
        v = start;
    } else if (p->protocol == PROTO_UDP) {
        struct view start = v;
        header = 8;
        p->from_port = view_be16(&v);
        p->to_port = view_be16(&v);
        if (!v.ok) return PACKET_CUT;
        v = start;
    } else {
        header = 0;
    }
    if (header > size) return PACKET_BAD;
    view_take(&v, header);
    if (!v.ok) return PACKET_CUT;
    p->size = size - header;
    p->data = v;
    return PACKET_OK;
}

static enum packet_result read_ipv4(struct view v, struct packet *p) {
    struct view start = v;
    uint8_t first = view_u8(&v);
    view_take(&v, 1);
    uint32_t total = view_be16(&v);
    view_take(&v, 2);
    uint16_t fragment = view_be16(&v) & 0x1fff;
    view_take(&v, 1);
    p->protocol = view_u8(&v);
    view_take(&v, 2);
    p->from.family = p->to.family = 4;
    view_copy(&v, p->from.bytes, 4);
    view_copy(&v, p->to.bytes, 4);
    if (!v.ok) return PACKET_CUT;

    uint32_t header = (uint32_t)(first & 15) * 4;
    if (total == 0) total = (uint32_t)start.left;       /* a big packet that the network card will split */
    if (first >> 4 != 4 || header < 20 || total < header) return PACKET_BAD;
    v = limit(start, total);                            /* whatever follows is padding */
    view_take(&v, header);
    if (!v.ok) return PACKET_CUT;
    if (fragment != 0) {                                /* no ports in here, only more data */
        p->size = total - header;
        p->data = v;
        return PACKET_OK;
    }
    return read_transport(v, total - header, p);
}

static bool is_extension(uint8_t next) {
    return next == 0 || next == 43 || next == 44 || next == 60;
}

static enum packet_result read_ipv6(struct view v, struct packet *p) {
    if (view_u8(&v) >> 4 != 6) return v.ok ? PACKET_BAD : PACKET_CUT;
    view_take(&v, 3);
    uint32_t size = view_be16(&v);
    uint8_t next = view_u8(&v);
    view_take(&v, 1);
    p->from.family = p->to.family = 6;
    view_copy(&v, p->from.bytes, 16);
    view_copy(&v, p->to.bytes, 16);
    if (!v.ok) return PACKET_CUT;
    if (size == 0) size = (uint32_t)v.left;
    v = limit(v, size);

    bool later_fragment = false;
    while (is_extension(next) && !later_fragment) {
        uint8_t kind = next;
        next = view_u8(&v);
        uint32_t length = view_u8(&v);
        uint32_t header = kind == 44 ? 8 : (length + 1) * 8;
        if (kind == 44) {
            later_fragment = view_be16(&v) >> 3 != 0;
            view_take(&v, 4);
        } else {
            view_take(&v, header - 2);
        }
        if (header > size) return PACKET_BAD;
        if (!v.ok) return PACKET_CUT;
        size -= header;
    }
    p->protocol = next;
    if (later_fragment) {
        p->size = size;
        p->data = v;
        return PACKET_OK;
    }
    return read_transport(v, size, p);
}

enum packet_result packet_read(struct view frame, int64_t time, struct packet *out) {
    struct packet p = { .time = time };
    struct view v = frame;
    view_take(&v, 12);                                  /* the two hardware addresses */
    uint16_t type = view_be16(&v);
    for (int tags = 0; tags < 2 && (type == TYPE_VLAN || type == TYPE_QINQ); tags++) {
        view_take(&v, 2);
        type = view_be16(&v);
    }
    if (!v.ok) return PACKET_CUT;

    enum packet_result result = PACKET_NOT_IP;
    if (type == TYPE_IPV4) result = read_ipv4(v, &p);
    if (type == TYPE_IPV6) result = read_ipv6(v, &p);
    if (result == PACKET_OK) *out = p;
    return result;
}

const char *address_text(const struct address *a, char out[ADDRESS_TEXT]) {
    if (a->family == 0 || !inet_ntop(a->family == 4 ? AF_INET : AF_INET6, a->bytes, out, ADDRESS_TEXT))
        snprintf(out, ADDRESS_TEXT, "-");
    return out;
}

bool address_equal(const struct address *a, const struct address *b) {
    return a->family == b->family && memcmp(a->bytes, b->bytes, sizeof a->bytes) == 0;
}

const char *protocol_name(uint8_t protocol) {
    switch (protocol) {
    case PROTO_ICMP: return "icmp";
    case PROTO_TCP: return "tcp";
    case PROTO_UDP: return "udp";
    case PROTO_ICMP6: return "icmp6";
    default: return "other";
    }
}
```
:::

:::solution app/print.h and app/print.c
```c
// print.h - times and sizes as text
#ifndef PRINT_H
#define PRINT_H
#include "packet.h"

enum { TIME_TEXT = 32, SIZE_TEXT = 32, END_TEXT = ADDRESS_TEXT + 8 };

const char *time_text(int64_t time, const char *format, char out[TIME_TEXT]);
const char *size_text(uint64_t bytes, char out[SIZE_TEXT]);
const char *end_text(const struct address *a, uint16_t port, char out[END_TEXT]);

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
```
:::

:::solution app/main.c
```c
// main.c - the command line of sparkscope
#define _POSIX_C_SOURCE 200809L
#include "input.h"
#include "packet.h"
#include "print.h"
#include <string.h>

enum { EXIT_CLEAN = 0, EXIT_PROBLEM = 2 };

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

static int usage(void) {
    fprintf(stderr, "usage: sparkscope info FILE          what's in a capture\n"
                    "       sparkscope packets FILE       every packet\n");
    return EXIT_PROBLEM;
}

int main(int argc, char **argv) {
    const char *command = argc > 1 ? argv[1] : "";
    if (argc != 3) return usage();
    if (strcmp(command, "info") == 0) return info(argv[2]);
    if (strcmp(command, "packets") == 0) return packets(argv[2]);
    return usage();
}
```
:::

:::solution tests/test_packet.c
```c
#include "build.h"
#include "check.h"
#include "packet.h"

static enum packet_result read_frame(const struct frame *f, struct packet *p) {
    return packet_read(view_of(f->bytes, f->size), 0, p);
}

static void tcp_over_ipv4(void) {
    struct frame f = build_tcp("10.20.0.21", 40000, "203.0.113.10", 443,
                               (struct tcp){ .flags = "A", .data = "hello", .size = 5 });
    struct packet p;
    char text[ADDRESS_TEXT];
    CHECK_INT(f.size, 60);                              /* 54 bytes of headers, 5 of data, 1 of padding */
    CHECK_INT(read_frame(&f, &p), PACKET_OK);
    CHECK_TEXT(address_text(&p.from, text), "10.20.0.21");
    CHECK_TEXT(address_text(&p.to, text), "203.0.113.10");
    CHECK(p.from_port == 40000 && p.to_port == 443);
    CHECK_INT(p.flags, TCP_ACK);
    CHECK_INT(p.size, 5);
    CHECK(p.data.left == 5 && memcmp(p.data.at, "hello", 5) == 0);
}

static void udp_over_ipv6(void) {
    struct frame f = build_udp("2001:db8::21", 5000, "2001:db8::2", 53, "question", 8);
    struct packet p;
    char text[ADDRESS_TEXT];
    CHECK_INT(read_frame(&f, &p), PACKET_OK);
    CHECK_TEXT(address_text(&p.to, text), "2001:db8::2");
    CHECK(p.protocol == PROTO_UDP && p.to_port == 53 && p.size == 8);
}

static void inside_a_vlan(void) {
    struct frame f = build_udp("10.0.0.1", 1, "10.0.0.2", 2, "x", 1);
    struct packet p;
    memmove(f.bytes + 16, f.bytes + 12, f.size - 12);
    memcpy(f.bytes + 12, "\x81\x00\x00\x1e", 4);
    f.size += 4;
    CHECK_INT(read_frame(&f, &p), PACKET_OK);
    CHECK_INT(p.to_port, 2);
}

static void not_for_us(void) {
    struct frame f = build_arp();
    struct packet p;
    CHECK_INT(read_frame(&f, &p), PACKET_NOT_IP);
}

/* Only the first 60 bytes of a big packet were captured. We still know how big it was. */
static void a_short_snapshot(void) {
    static const uint8_t data[1000];
    struct frame f = build_tcp("10.0.0.1", 1, "10.0.0.2", 2, (struct tcp){ .flags = "A", .data = data, .size = 1000 });
    struct packet p;
    f.size = 60;
    CHECK_INT(read_frame(&f, &p), PACKET_OK);
    CHECK_INT(p.size, 1000);
    CHECK_INT(p.data.left, 6);
}

/* Cut after every possible byte: before the end of the headers there's no result, afterwards there is. */
static void cut_anywhere(void) {
    struct frame f = build_tcp("10.0.0.1", 1, "10.0.0.2", 2, (struct tcp){ .flags = "S" });
    struct packet p;
    for (f.size = 0; f.size < 54; f.size++) CHECK_INT(read_frame(&f, &p), PACKET_CUT);
    CHECK_INT(read_frame(&f, &p), PACKET_OK);
}

static void headers_that_lie(void) {
    static const struct { size_t at; uint8_t value; const char *what; } lies[] = {
        { 14, 0x65, "version 6 in an IPv4 packet" },
        { 14, 0x44, "an IPv4 header of 16 bytes" },
        { 14, 0x4f, "a header longer than the packet" },
        { 17, 19, "a packet shorter than its header" },
        { 17, 39, "a packet that ends inside the TCP header" },
        { 46, 0x40, "a TCP header of 16 bytes" },
        { 46, 0xf0, "a TCP header longer than the packet" },
    };
    for (size_t i = 0; i < sizeof lies / sizeof lies[0]; i++) {
        struct frame f = build_tcp("10.0.0.1", 1, "10.0.0.2", 2, (struct tcp){ .flags = "S" });
        struct packet p;
        f.bytes[lies[i].at] = lies[i].value;
        enum packet_result result = read_frame(&f, &p);
        if (result != PACKET_BAD) printf("%s:\n", lies[i].what);
        CHECK_INT(result, PACKET_BAD);
    }
}

/* A later fragment has data where the ports would be. */
static void a_later_fragment_has_no_ports(void) {
    struct frame f = build_udp("10.0.0.1", 1, "10.0.0.2", 2, "abcdefgh", 8);
    struct packet p;
    f.bytes[21] = 100;
    CHECK_INT(read_frame(&f, &p), PACKET_OK);
    CHECK(p.from_port == 0 && p.to_port == 0 && p.size == 16);
}

int main(void) {
    tcp_over_ipv4();
    udp_over_ipv6();
    inside_a_vlan();
    not_for_us();
    a_short_snapshot();
    cut_anywhere();
    headers_that_lie();
    a_later_fragment_has_no_ports();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - Why is the size of the frame not the size of the packet?
> - What's the difference between a packet that's cut off and one that's damaged?
> - How do you know that the loop over the IPv6 headers ends?
> - Why does a later fragment have no ports?

## Checkpoint

Every packet now has a sender, a receiver and a size, and no packet can make the program read where it shouldn't. Next: [F1.3: Packets become conversations](/tracks/c-full-scale/f1-3-conversations) puts together what belongs together, and somebody tries to stop you.
