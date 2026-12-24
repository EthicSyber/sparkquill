---
title: "F1.4: What suspicion looks like"
group: "Level 1: Solid (sparkscope)"
summary: Read names out of DNS messages that may be built to hurt you, and write three rules that find a port scan, a beacon and data leaving through DNS.
decks: [c-lang]
labs: [linux-dns-and-routes]
tags: [c, networking, secure-coding]
---
## What you'll build

```text
$ sparkscope check demo.pcap; echo "exit code $?"
08:09:45  scan    10.20.0.99      tried 200 ports on 1 machine, and 2 answered
08:09:45  beacon  10.20.0.23      calls 198.51.100.66 port 443 (cdn-sync.example) every 30 s, 19 times so far
08:09:45  tunnel  10.20.0.22      asked for 60 different names in example.net, 39 characters long on average
exit code 1
sparkscope: left out: 10 not IP, 0 cut off, 0 damaged
$ sparkscope rules
scan    one machine knocks on many doors, and most stay closed
beacon  one machine calls the same place like a clock
tunnel  data leaves inside the names of DNS questions
```

Ten minutes of traffic, three sentences.

## What you'll learn

- Following pointers that somebody else wrote, without walking in circles
- Text from strangers on your screen
- Rules that are data, and a pattern that fits all of them: sort, then go through once
- Limits, and tests from both sides of them

## Step 1: what does an attack look like?

Nothing in these packets is broken. Each one alone is perfectly normal. Only **many together** have a shape:

| | What happens | What it looks like |
|---|---|---|
| **scan** | Somebody searches for open doors in the network | one client, many ports, nearly all of them refuse |
| **beacon** | A program on an infected computer asks its owner for orders | one client calls the same place, again and again, with the same pause |
| **tunnel** | Data is smuggled out through a firewall that only allows name lookups | very many different, very long names in one domain |

The first two can be seen in the flows. For the third, we need the names.

## Step 2: a name from a stranger

Before your browser goes to `www.example.com`, it asks a name server for the address, in a DNS message. A name in there is a row of labels, each after its length:

```text
 3 w w w  7 e x a m p l e  3 c o m  0
```

An answer often contains the same name again. To save room, DNS has a shortcut: a length of 192 or more means "go on reading at this position of the message". It's a **pointer**, and it comes from the network.

### Break it: a name that points at itself

```c
static void read_name(const uint8_t *message, size_t at, char *out) {
    while (message[at] != 0) {
        if (message[at] >= 0xc0) {
            at = (size_t)(message[at] & 0x3f) << 8 | message[at + 1];
            continue;
        }
        memcpy(out, message + at + 1, message[at]);
        out += message[at];
        *out++ = '.';
        at += message[at] + 1u;
    }
    *out = '\0';
}
```

It reads real messages correctly. Now a message with the label `a` at position 12, and behind it a pointer to position 12:

```text
$ ./naive good
www.example.com.
$ ./naive bad
Segmentation fault
```

`a.a.a.a.a.a.`, straight through the buffer and over the stack. The whole message is 20 bytes long. It doesn't even have to be sent to you: your program only has to **see** it.

### The version that ends

```c
/* Reads the name at v and moves v behind it. whole is the message, because a name can point back into it. */
static bool read_name(struct view whole, struct view *v, char out[DNS_NAME]) {
    struct view here = *v;
    size_t total = 0, length = 0;
    size_t earliest = (size_t)(v->at - whole.at);       /* a pointer must go to before this place */
    bool jumped = false;
    for (;;) {
        uint8_t n = view_u8(&here);
        if (!here.ok) return false;
        if (n >= 0xc0) {
            size_t target = (size_t)(n & 0x3f) << 8 | view_u8(&here);
            if (!here.ok || target >= earliest) return false;
            if (!jumped) *v = here;
            jumped = true;
            earliest = target;
            here = whole;
            view_take(&here, target);
            continue;
        }
        if (n > 63) return false;
        if (n == 0) break;
        total += n + 1u;
        struct view label = view_take(&here, n);
        if (!label.ok || total > 254) return false;
        if (length > 0) out[length++] = '.';
        while (label.left > 0) length = add_byte(out, length, view_u8(&label));
    }
    out[length] = '\0';
    if (!jumped) *v = here;
    return true;
}
```

A pointer is only allowed to go **further back** than any place we've been to in this name. `earliest` gets smaller with every jump, and it can't go below zero. So there's an end, whatever the message says. It's the question from F1.2 again: what gets smaller in each round?

You could also count the jumps and stop at 100. That works as well, but then you have a number that somebody has to choose, and that's wrong for someone. If there's a rule that comes from the thing itself, take that one.

`total` is the limit from the DNS standard: 255 bytes for a whole name. Our buffer has room for the longest text that can come out of that, and no name needs a bigger one.

## Step 3: text that does something

A label may contain **any** byte. If you print it as it is, somebody else writes on your screen. Terminals obey certain bytes: `ESC [ 2 J` clears the screen, others change the title or the color. A name with those in it could wipe out the very line that warns you about it.

```c
static size_t add_byte(char *out, size_t at, uint8_t b) {
    if (b >= 'A' && b <= 'Z') b = (uint8_t)(b - 'A' + 'a');
    if ((b >= 'a' && b <= 'z') || (b >= '0' && b <= '9') || b == '-' || b == '_') {
        out[at] = (char)b;
        return at + 1;
    }
    snprintf(out + at, 5, "\\%03u", b);
    return at + 4;
}
```

Letters, digits, `-` and `_` stay. Everything else is written as `\027`, as name servers do in their own files. Even a dot **inside** a label becomes `\046`, so that every real dot is a border between two labels. The rule for the tunnel relies on that.

```c
static void names_that_attack(void) {
    CHECK(!read_bytes(MESSAGE("\xc0\x0c")));            /* points at itself */
    CHECK(!read_bytes(MESSAGE("\1a\xc0\x0c")));         /* a.a.a.a.a... */
    CHECK(!read_bytes(MESSAGE("\xc0\x20")));            /* points forward */
    CHECK(!read_bytes(MESSAGE("\x40" "a\0")));          /* a label of 64 */
    CHECK(read_bytes(MESSAGE("\6a\x1b[2J.\0")));        /* would clear the reader's screen */
    CHECK_TEXT(dns.name, "a\\027\\0912j\\046");
}
```

Clean the text **where it comes in**. If you leave it to each place that prints, one of them will forget.

> [!PITFALL]
> Look at how the string `"\x40" "a\0"` is split. In C, `\x40a` is **one** number with three digits, because a hex escape goes on for as long as there are hex digits. Two strings next to each other are joined later, so the split ends the escape.

## Step 4: a rule is data

```c
const struct rule rules[] = {
    { "scan", "one machine knocks on many doors, and most stay closed", check_scan },
    { "beacon", "one machine calls the same place like a clock", check_beacon },
    { "tunnel", "data leaves inside the names of DNS questions", check_tunnel },
};
```

A name, a sentence for people, and a pointer to a function. `analysis_check` goes through the table and calls each one. It doesn't know what a scan is. A new rule is a function and one line, and nothing else in the program changes. `sparkscope rules` prints the same table, so the help can't be out of date.

Rules don't print either. They call `to.report(to.context, &finding)`. Who listens is decided elsewhere: today it's a function that prints, in the tests one that collects text, and in F1.5 one that writes JSON. The `context` is how C gives a function its own data: the caller puts a pointer in, and gets the same pointer back.

## Step 5: sort, then go through once

Each rule asks "how many of *these* belong to the same *that*?" You could build another hash table for each. There's a simpler way: sort, and everything that belongs together is side by side.

```c
/* One client tries many ports or many machines, and most of them don't answer. */
static void check_scan(struct evidence *e, struct reporter to) {
    qsort(e->flows, e->nflows, sizeof *e->flows, by_client);
    for (size_t start = 0, end; start < e->nflows; start = end) {
        struct flow *first = e->flows[start], *before = NULL;
        size_t closed = 0, open = 0, machines = 0;
        for (end = start; end < e->nflows && same_client(first, e->flows[end]); end++) {
            struct flow *f = e->flows[end];
            if (f->protocol != PROTO_TCP || !(f->side[CLIENT].flags & TCP_SYN)) continue;
            if (before && same_door(before, f)) continue;
            if (!before || !same_server(before, f)) machines++;
            if (f->side[SERVER].flags & TCP_SYN) open++;
            else closed++;
            before = f;
        }
        if (closed < SCAN_TARGETS || closed < open) continue;
        struct finding f = { .rule = "scan", .who = first->side[CLIENT].address };
        snprintf(f.text, sizeof f.text, "tried %zu ports on %zu machine%s, and %zu answered",
                 closed + open, machines, machines == 1 ? "" : "s", open);
        to.report(to.context, &f);
    }
}
```

This shape, with `start` and `end`, comes back in all three rules. The outer loop takes one group at a time, and the inner one looks for its end. Sorting 200,000 flows takes a fraction of a second, and there's no extra memory to manage.

The sorting function has a small trap in it. It compares client, then server, port, protocol, **and then the time**. Without the last one, equal flows could be in any order, and the beacon rule needs them in the right one.

What doesn't count as a scan is as important as what does. A port that was tried three times counts once, so a server that's switched off, with 50 programs waiting for it, is no scan. And if more doors open than stay closed, it's probably just a busy client.

## Step 6: like a clock

```c
/* The pause between the calls, if nearly all pauses are the same. Otherwise 0. */
static int64_t steady_pause(struct flow *const *flows, size_t n, int64_t *pauses) {
    size_t count = n - 1, near = 0;
    for (size_t i = 0; i < count; i++) pauses[i] = flows[i + 1]->first - flows[i]->first;
    qsort(pauses, count, sizeof *pauses, by_value);
    int64_t middle = pauses[count / 2];
    for (size_t i = 0; i < count; i++)
        if (llabs(pauses[i] - middle) <= middle * 15 / 100) near++;
    return middle >= BEACON_PAUSE * SECOND && near * 10 >= count * 9 ? middle : 0;
}
```

People click whenever they like. Programs have a timer. So the rule asks if the pauses are nearly the same.

The first idea is the **average**. But think of a laptop that sleeps for half an hour: 14 pauses of a minute and one of 31 minutes have an average of 3 minutes, and not one pause is close to that. The **middle** of the sorted list is still one minute. That's called the median, and it doesn't care about a few wild values. For the same reason, 9 of 10 pauses have to fit, not all of them.

Attackers know this too, and add a random part to the pause. 15% is allowed for that. A beacon that varies more, or that calls once a day, gets past this rule. No rule catches everything. Write down what yours **can't** see, or somebody will believe that silence means safety.

> [!NOTE]
> Many honest programs also call home like a clock: updates, chat, monitoring. A finding isn't a verdict. That's why the text says exactly what was seen, how often and where to, including the name if somebody looked it up. A person can then decide in seconds.

## Step 7: from both sides of the limit

```c
static void scan(void) {
    start();
    for (int port = 1; port <= 19; port++) knock(port, "10.0.0.9", "10.0.0.5", port, "RA");
    CHECK_TEXT(result(), "");

    start();
    for (int port = 1; port <= 19; port++) knock(port, "10.0.0.9", "10.0.0.5", port, "RA");
    knock(20, "10.0.0.9", "10.0.0.6", 1, NULL);
    knock(21, "10.0.0.9", "10.0.0.6", 22, "SA");
    CHECK_TEXT(result(), "scan 10.0.0.9 tried 21 ports on 2 machines, and 1 answered\n");

    start();                                            /* a server that's down isn't a scan */
    for (int i = 0; i < 50; i++) knock(i * i * SECOND, "10.0.0.9", "10.0.0.5", 443, NULL);
    CHECK_TEXT(result(), "");
}

static void beacon(void) {
    start();
    for (int i = 0; i < 10; i++) call((60 * i + i % 3) * SECOND, 5000 + i);
    CHECK_TEXT(result(), "beacon 10.0.0.9 calls 192.0.2.66 port 443 (no name was looked up) every 61 s, 10 times so far\n");

    start();                                            /* the laptop was asleep for half an hour */
    for (int i = 0; i < 16; i++) call((60 * i + (i > 7 ? 1800 : 0)) * SECOND, 5000 + i);
    CHECK(strstr(result(), "every 60 s, 16 times"));

    start();                                            /* a person */
    static const int times[] = { 0, 4, 60, 71, 200, 230, 231, 500, 900, 950 };
    for (int i = 0; i < 10; i++) call(times[i] * SECOND, 5000 + i);
    CHECK_TEXT(result(), "");
}
```

19 closed ports: nothing. 20: a finding. One test for each side of the limit. If you test only the finding, a rule that **always** reports would pass. And for a tool like this one, too many alarms are as bad as none, because after a week nobody reads them.

The tests build packets and send them through the whole core, from bytes to sentences. A helper called `knock` makes each case a single line, so you can see at a glance what's different between two of them.

## Practice

**1.** `domain_of` takes the last two labels as the domain. Where does that go wrong?

:::answer
In countries with a level in between: `shop.example.co.uk` gives `co.uk`, and all British companies become one domain. Programs that need it right use the Public Suffix List, a long file that browsers have as well. Here, the mistake can only lead to a false alarm for a client with 20 very long names, so the simple version is good enough. A comment that says so would be a good idea.
:::

**2.** Telnet (port 23) and FTP (port 21) send passwords as plain text. Write a rule that reports whoever uses them.

:::hint
You don't need to sort. Go through the flows, and report those in which both sides sent something. Fill in `subject`: F1.5 uses it to report the same thing only once.
:::

:::solution
```c
/* Telnet and FTP send passwords as plain text. */
static void check_cleartext(struct evidence *e, struct reporter to) {
    for (size_t i = 0; i < e->nflows; i++) {
        const struct side *client = &e->flows[i]->side[CLIENT], *server = &e->flows[i]->side[SERVER];
        if (e->flows[i]->protocol != PROTO_TCP || (server->port != 23 && server->port != 21)) continue;
        if (client->bytes == 0 || server->bytes == 0) continue;
        struct finding f = { .rule = "clear", .who = client->address };
        char address[ADDRESS_TEXT];
        snprintf(f.subject, sizeof f.subject, "%s port %u", address_text(&server->address, address), server->port);
        snprintf(f.text, sizeof f.text, "talks to %s, where passwords aren't encrypted", f.subject);
        to.report(to.context, &f);
    }
}
```

```c
{ "clear", "a protocol that sends passwords as plain text", check_cleartext },
```

```text
$ sparkscope check telnet.pcap
08:00:00  clear   10.0.0.1        talks to 10.0.0.2 port 23, where passwords aren't encrypted
```
:::

**3.** `check_beacon` allocates memory, and if there's none, it does nothing. Is that right?

:::answer
It's debatable. The other rules still run, but the user isn't told that one is missing, and we said that "nothing found" and "couldn't look" must never seem the same. A better version gives `check` a return value, and `analysis_check` passes the failure on. Try it: the compiler shows you every place that has to change.
:::

## The files

In `CMakeLists.txt`, the library gets `core/dns.c`, `core/rules.c` and `core/analysis.c`, and the list of tests gets `dns` and `rules`.

:::solution core/dns.h
```c
// dns.h - what a DNS message asks, and the address in its answer
#ifndef DNS_H
#define DNS_H
#include "packet.h"

enum { DNS_PORT = 53, DNS_NAME = 1025 };    /* 255 bytes, if every one of them had to be written as \ddd */

struct dns {
    char name[DNS_NAME];                    /* lower case, and safe to print */
    struct address answer;                  /* family 0 if there's none */
};

/* false if this isn't a DNS message with one question that we can read */
bool dns_read(struct view message, struct dns *out);

#endif
```
:::

:::solution core/dns.c
```c
// dns.c - DNS messages (RFC 1035). Names come from strangers, so nothing in them is trusted.
#include "dns.h"
#include <stdio.h>

enum { TYPE_A = 1, TYPE_AAAA = 28 };

static size_t add_byte(char *out, size_t at, uint8_t b) {
    if (b >= 'A' && b <= 'Z') b = (uint8_t)(b - 'A' + 'a');
    if ((b >= 'a' && b <= 'z') || (b >= '0' && b <= '9') || b == '-' || b == '_') {
        out[at] = (char)b;
        return at + 1;
    }
    snprintf(out + at, 5, "\\%03u", b);
    return at + 4;
}

/* Reads the name at v and moves v behind it. whole is the message, because a name can point back into it. */
static bool read_name(struct view whole, struct view *v, char out[DNS_NAME]) {
    struct view here = *v;
    size_t total = 0, length = 0;
    size_t earliest = (size_t)(v->at - whole.at);       /* a pointer must go to before this place */
    bool jumped = false;
    for (;;) {
        uint8_t n = view_u8(&here);
        if (!here.ok) return false;
        if (n >= 0xc0) {
            size_t target = (size_t)(n & 0x3f) << 8 | view_u8(&here);
            if (!here.ok || target >= earliest) return false;
            if (!jumped) *v = here;
            jumped = true;
            earliest = target;
            here = whole;
            view_take(&here, target);
            continue;
        }
        if (n > 63) return false;
        if (n == 0) break;
        total += n + 1u;
        struct view label = view_take(&here, n);
        if (!label.ok || total > 254) return false;
        if (length > 0) out[length++] = '.';
        while (label.left > 0) length = add_byte(out, length, view_u8(&label));
    }
    out[length] = '\0';
    if (!jumped) *v = here;
    return true;
}

bool dns_read(struct view message, struct dns *out) {
    struct view v = message;
    view_take(&v, 4);                                   /* id and flags */
    uint16_t questions = view_be16(&v), answers = view_be16(&v);
    view_take(&v, 4);
    if (!v.ok || questions != 1) return false;
    if (!read_name(message, &v, out->name)) return false;
    view_take(&v, 4);                                   /* type and class */
    if (!v.ok) return false;

    out->answer = (struct address){ 0 };
    for (uint16_t i = 0; i < answers && out->answer.family == 0; i++) {
        char ignored[DNS_NAME];
        if (!read_name(message, &v, ignored)) break;
        uint16_t type = view_be16(&v);
        view_take(&v, 6);                               /* class and time to live */
        struct view data = view_take(&v, view_be16(&v));
        if (!v.ok) break;
        if (type == TYPE_A && data.left == 4) {
            out->answer.family = 4;
            view_copy(&data, out->answer.bytes, 4);
        } else if (type == TYPE_AAAA && data.left == 16) {
            out->answer.family = 6;
            view_copy(&data, out->answer.bytes, 16);
        }
    }
    return true;
}
```
:::

:::solution core/rules.h
```c
// rules.h - what suspicious looks like
#ifndef RULES_H
#define RULES_H
#include "flow.h"

struct lookup {                             /* a name that somebody asked for */
    struct address client;
    char *name;
    struct address answer;                  /* family 0 in a question, or if there was none */
};

struct evidence {
    struct flow **flows;                    /* rules may sort both */
    size_t nflows;
    struct lookup *lookups;
    size_t nlookups;
};

struct finding {
    const char *rule;
    struct address who;
    char subject[160];                      /* rule, who and subject say whether it's the same finding again */
    char text[320];
};

struct reporter {
    void (*report)(void *context, const struct finding *f);
    void *context;
};

struct rule {
    const char *name, *about;
    void (*check)(struct evidence *e, struct reporter to);
};

extern const struct rule rules[];
extern const size_t nrules;

#endif
```
:::

:::solution core/rules.c
```c
// rules.c - every rule sorts the evidence so that what belongs together is side by side, then goes through once
#include "rules.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SECOND ((int64_t)1000000000)

enum {
    SCAN_TARGETS = 20,                      /* this many doors that didn't open */
    BEACON_TIMES = 8,                       /* this many calls to the same place */
    BEACON_PAUSE = 5,                       /* seconds; anything faster is a busy program */
    TUNNEL_NAMES = 20,                      /* this many different names in one domain */
    TUNNEL_LENGTH = 24                      /* and this long on average */
};

static int by_address(const struct address *a, const struct address *b) {
    if (a->family != b->family) return a->family < b->family ? -1 : 1;
    return memcmp(a->bytes, b->bytes, sizeof a->bytes);
}

static int by_number(int64_t a, int64_t b) { return (a > b) - (a < b); }

/* client, server, port, protocol, time */
static int by_client(const void *x, const void *y) {
    const struct flow *a = *(struct flow *const *)x, *b = *(struct flow *const *)y;
    int c = by_address(&a->side[CLIENT].address, &b->side[CLIENT].address);
    if (c == 0) c = by_address(&a->side[SERVER].address, &b->side[SERVER].address);
    if (c == 0) c = by_number(a->side[SERVER].port, b->side[SERVER].port);
    if (c == 0) c = by_number(a->protocol, b->protocol);
    if (c == 0) c = by_number(a->first, b->first);
    return c;
}

static bool same_client(const struct flow *a, const struct flow *b) {
    return address_equal(&a->side[CLIENT].address, &b->side[CLIENT].address);
}

static bool same_server(const struct flow *a, const struct flow *b) {
    return address_equal(&a->side[SERVER].address, &b->side[SERVER].address);
}

static bool same_door(const struct flow *a, const struct flow *b) {
    return same_server(a, b) && a->side[SERVER].port == b->side[SERVER].port && a->protocol == b->protocol;
}

/* One client tries many ports or many machines, and most of them don't answer. */
static void check_scan(struct evidence *e, struct reporter to) {
    qsort(e->flows, e->nflows, sizeof *e->flows, by_client);
    for (size_t start = 0, end; start < e->nflows; start = end) {
        struct flow *first = e->flows[start], *before = NULL;
        size_t closed = 0, open = 0, machines = 0;
        for (end = start; end < e->nflows && same_client(first, e->flows[end]); end++) {
            struct flow *f = e->flows[end];
            if (f->protocol != PROTO_TCP || !(f->side[CLIENT].flags & TCP_SYN)) continue;
            if (before && same_door(before, f)) continue;
            if (!before || !same_server(before, f)) machines++;
            if (f->side[SERVER].flags & TCP_SYN) open++;
            else closed++;
            before = f;
        }
        if (closed < SCAN_TARGETS || closed < open) continue;
        struct finding f = { .rule = "scan", .who = first->side[CLIENT].address };
        snprintf(f.text, sizeof f.text, "tried %zu ports on %zu machine%s, and %zu answered",
                 closed + open, machines, machines == 1 ? "" : "s", open);
        to.report(to.context, &f);
    }
}

static int by_value(const void *a, const void *b) { return by_number(*(const int64_t *)a, *(const int64_t *)b); }

/* The pause between the calls, if nearly all pauses are the same. Otherwise 0. */
static int64_t steady_pause(struct flow *const *flows, size_t n, int64_t *pauses) {
    size_t count = n - 1, near = 0;
    for (size_t i = 0; i < count; i++) pauses[i] = flows[i + 1]->first - flows[i]->first;
    qsort(pauses, count, sizeof *pauses, by_value);
    int64_t middle = pauses[count / 2];
    for (size_t i = 0; i < count; i++)
        if (llabs(pauses[i] - middle) <= middle * 15 / 100) near++;
    return middle >= BEACON_PAUSE * SECOND && near * 10 >= count * 9 ? middle : 0;
}

static const char *name_of(const struct evidence *e, const struct address *a) {
    for (size_t i = 0; i < e->nlookups; i++)
        if (address_equal(&e->lookups[i].answer, a)) return e->lookups[i].name;
    return "no name was looked up";
}

/* One client calls the same place again and again, like a clock. */
static void check_beacon(struct evidence *e, struct reporter to) {
    int64_t *pauses = malloc((e->nflows + 1) * sizeof *pauses);
    if (!pauses) return;
    qsort(e->flows, e->nflows, sizeof *e->flows, by_client);
    for (size_t start = 0, end; start < e->nflows; start = end) {
        struct flow *first = e->flows[start];
        end = start + 1;
        while (end < e->nflows && same_client(first, e->flows[end]) && same_door(first, e->flows[end])) end++;
        if (end - start < BEACON_TIMES) continue;
        int64_t pause = steady_pause(e->flows + start, end - start, pauses);
        if (pause == 0) continue;
        const struct side *server = &first->side[SERVER];
        struct finding f = { .rule = "beacon", .who = first->side[CLIENT].address };
        char address[ADDRESS_TEXT];
        snprintf(f.subject, sizeof f.subject, "%s port %u", address_text(&server->address, address), server->port);
        snprintf(f.text, sizeof f.text, "calls %s (%.100s) every %.0f s, %zu times so far", f.subject,
                 name_of(e, &server->address), (double)pause / (double)SECOND, end - start);
        to.report(to.context, &f);
    }
    free(pauses);
}

/* "example.net" in "www.example.net". A dot inside a label is written \046, so every '.' is a border. */
static const char *domain_of(const char *name) {
    const char *at = name + strlen(name);
    for (int dots = 0; at > name; at--)
        if (at[-1] == '.' && ++dots == 2) break;
    return at;
}

static int by_domain(const void *x, const void *y) {
    const struct lookup *a = x, *b = y;
    int c = by_address(&a->client, &b->client);
    if (c == 0) c = strcmp(domain_of(a->name), domain_of(b->name));
    if (c == 0) c = strcmp(a->name, b->name);
    return c;
}

/* Data that leaves inside the names of DNS questions: many different, long names in one domain. */
static void check_tunnel(struct evidence *e, struct reporter to) {
    qsort(e->lookups, e->nlookups, sizeof *e->lookups, by_domain);
    for (size_t start = 0, end; start < e->nlookups; start = end) {
        const struct lookup *first = &e->lookups[start];
        const char *domain = domain_of(first->name), *before = "";
        size_t names = 0, bytes = 0;
        for (end = start; end < e->nlookups; end++) {
            const struct lookup *l = &e->lookups[end];
            const char *d = domain_of(l->name);
            if (!address_equal(&l->client, &first->client) || strcmp(d, domain) != 0) break;
            if (strcmp(l->name, before) == 0) continue;
            names++;
            bytes += (size_t)(d - l->name);
            before = l->name;
        }
        if (names < TUNNEL_NAMES || bytes / names < TUNNEL_LENGTH) continue;
        struct finding f = { .rule = "tunnel", .who = first->client };
        snprintf(f.subject, sizeof f.subject, "%s", domain);
        snprintf(f.text, sizeof f.text, "asked for %zu different names in %s, %zu characters long on average",
                 names, f.subject, bytes / names);
        to.report(to.context, &f);
    }
}

const struct rule rules[] = {
    { "scan", "one machine knocks on many doors, and most stay closed", check_scan },
    { "beacon", "one machine calls the same place like a clock", check_beacon },
    { "tunnel", "data leaves inside the names of DNS questions", check_tunnel },
};
const size_t nrules = sizeof rules / sizeof rules[0];
```
:::

:::solution core/analysis.h
```c
// analysis.h - everything we know about a capture so far
#ifndef ANALYSIS_H
#define ANALYSIS_H
#include "rules.h"

struct analysis;

struct analysis *analysis_new(const uint8_t secret[16], struct flow_limits limits);
void analysis_free(struct analysis *a);

/* Takes one frame. false only if there's no memory. */
bool analysis_frame(struct analysis *a, struct view frame, int64_t time);

/* Runs every rule on what's there now. false only if there's no memory. */
bool analysis_check(struct analysis *a, struct reporter to);

struct totals {
    uint64_t packets, not_ip, cut, bad, forgotten;
};
struct totals analysis_totals(const struct analysis *a);
const struct flows *analysis_flows(const struct analysis *a);

#endif
```
:::

:::solution core/analysis.c
```c
// analysis.c - hands each packet to the parts that want it
#include "analysis.h"
#include "dns.h"
#include <stdlib.h>
#include <string.h>

enum { MAX_LOOKUPS = 65536 };               /* then the oldest go */

struct analysis {
    struct flows *flows;
    struct lookup *lookups;                 /* a ring: the newest overwrites the oldest */
    size_t nlookups, next;
    struct totals totals;
};

struct analysis *analysis_new(const uint8_t secret[16], struct flow_limits limits) {
    struct analysis *a = calloc(1, sizeof *a);
    if (!a) return NULL;
    a->flows = flows_new(secret, limits);
    a->lookups = calloc(MAX_LOOKUPS, sizeof *a->lookups);
    if (!a->flows || !a->lookups) {
        analysis_free(a);
        return NULL;
    }
    return a;
}

void analysis_free(struct analysis *a) {
    if (!a) return;
    for (size_t i = 0; i < a->nlookups; i++) free(a->lookups[i].name);
    free(a->lookups);
    flows_free(a->flows);
    free(a);
}

static bool add_lookup(struct analysis *a, const struct packet *p) {
    struct dns dns;
    if (!dns_read(p->data, &dns)) return true;
    size_t size = strlen(dns.name) + 1;
    char *name = malloc(size);
    if (!name) return false;
    memcpy(name, dns.name, size);
    struct lookup *l = &a->lookups[a->next];
    free(l->name);
    *l = (struct lookup){ .client = p->to_port == DNS_PORT ? p->from : p->to, .name = name, .answer = dns.answer };
    a->next = (a->next + 1) % MAX_LOOKUPS;
    if (a->nlookups < MAX_LOOKUPS) a->nlookups++;
    return true;
}

bool analysis_frame(struct analysis *a, struct view frame, int64_t time) {
    struct packet p;
    a->totals.packets++;
    switch (packet_read(frame, time, &p)) {
    case PACKET_NOT_IP: a->totals.not_ip++; return true;
    case PACKET_CUT: a->totals.cut++; return true;
    case PACKET_BAD: a->totals.bad++; return true;
    case PACKET_OK: break;
    }
    if (!flows_add(a->flows, &p)) return false;
    bool dns = p.protocol == PROTO_UDP && (p.to_port == DNS_PORT || p.from_port == DNS_PORT);
    return !dns || add_lookup(a, &p);
}

bool analysis_check(struct analysis *a, struct reporter to) {
    size_t nflows = flows_count(a->flows);
    struct evidence e = {
        .flows = malloc((nflows + 1) * sizeof *e.flows),
        .lookups = malloc((a->nlookups + 1) * sizeof *e.lookups),
        .nlookups = a->nlookups,
    };
    bool ok = e.flows && e.lookups;
    if (ok) {
        for (struct flow *f = flows_oldest(a->flows); f; f = f->newer) e.flows[e.nflows++] = f;
        memcpy(e.lookups, a->lookups, a->nlookups * sizeof *e.lookups);
        for (size_t i = 0; i < nrules; i++) rules[i].check(&e, to);
    }
    free(e.flows);
    free(e.lookups);
    return ok;
}

struct totals analysis_totals(const struct analysis *a) {
    struct totals t = a->totals;
    t.forgotten = flows_forgotten(a->flows);
    return t;
}

const struct flows *analysis_flows(const struct analysis *a) { return a->flows; }
```
:::

:::solution app/print.h and app/print.c
```c
// print.h - times, sizes and findings as text
#ifndef PRINT_H
#define PRINT_H
#include "flow.h"
#include "rules.h"

enum { TIME_TEXT = 32, SIZE_TEXT = 32, END_TEXT = ADDRESS_TEXT + 8 };

const char *time_text(int64_t time, const char *format, char out[TIME_TEXT]);
const char *size_text(uint64_t bytes, char out[SIZE_TEXT]);
const char *end_text(const struct address *a, uint16_t port, char out[END_TEXT]);
void print_flow(const struct flow *f);
void print_finding(const struct finding *f, int64_t now);

#endif
```

```c
// print.c - times, sizes and findings as text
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

void print_flow(const struct flow *f) {
    char start[TIME_TEXT], client[END_TEXT], server[END_TEXT], sent[SIZE_TEXT], got[SIZE_TEXT];
    const struct side *c = &f->side[CLIENT], *s = &f->side[SERVER];
    bool silent = f->protocol == PROTO_TCP && c->flags & TCP_SYN && !(s->flags & TCP_SYN);
    const char *note = !silent ? "" : s->flags & TCP_RST ? "  refused" : "  no answer";
    printf("%s  %-5s %-22s %-22s %6.1f s %9s %9s%s\n", time_text(f->first, "%H:%M:%S", start),
           protocol_name(f->protocol), end_text(&c->address, c->port, client), end_text(&s->address, s->port, server),
           (double)(f->last - f->first) / 1e9, size_text(c->bytes, sent), size_text(s->bytes, got), note);
}

void print_finding(const struct finding *f, int64_t now) {
    char time[TIME_TEXT], who[ADDRESS_TEXT];
    printf("%s  %-7s %-15s %s\n", time_text(now, "%H:%M:%S", time), f->rule, address_text(&f->who, who), f->text);
}
```
:::

:::solution app/main.c
```c
// main.c - the command line of sparkscope
#define _POSIX_C_SOURCE 200809L
#include "analysis.h"
#include "input.h"
#include "print.h"
#include <string.h>

enum { EXIT_CLEAN = 0, EXIT_FOUND = 1, EXIT_PROBLEM = 2 };

#define HOUR (3600 * (int64_t)1000000000)

static const struct flow_limits LIMITS = { .most = 200000, .keep = 1 * HOUR };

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

/* 16 bytes that nobody can guess. */
static bool random_secret(uint8_t secret[16]) {
    FILE *f = fopen("/dev/urandom", "rb");
    if (!f) return false;
    bool ok = fread(secret, 1, 16, f) == 16;
    fclose(f);
    return ok;
}

static struct analysis *start_analysis(void) {
    uint8_t secret[16];
    struct analysis *a = random_secret(secret) ? analysis_new(secret, LIMITS) : NULL;
    if (!a) fprintf(stderr, "sparkscope: can't start: no memory or no random numbers\n");
    return a;
}

/* What the reader has to know about the packets that aren't part of the result. */
static void print_left_out(const struct analysis *a) {
    struct totals t = analysis_totals(a);
    if (t.not_ip + t.cut + t.bad > 0)
        fprintf(stderr, "sparkscope: left out: %llu not IP, %llu cut off, %llu damaged\n",
                (unsigned long long)t.not_ip, (unsigned long long)t.cut, (unsigned long long)t.bad);
    if (t.forgotten > 0)
        fprintf(stderr, "sparkscope: too many conversations at once, %llu were forgotten\n",
                (unsigned long long)t.forgotten);
}

static int flows(const char *path) {
    struct analysis *a = start_analysis();
    if (!a) return EXIT_PROBLEM;
    struct input in;
    bool ok = input_open(&in, path);
    while (ok && input_next(&in)) {
        ok = analysis_frame(a, view_of(in.bytes, in.record.kept), in.record.time);
        if (!ok) snprintf(in.error, sizeof in.error, "no memory");
    }
    for (const struct flow *f = flows_oldest(analysis_flows(a)); f; f = f->newer) print_flow(f);
    print_left_out(a);
    analysis_free(a);
    return finish(&in, path, EXIT_CLEAN);
}

struct output {
    int64_t now;
    uint64_t count;
};

static void print_one(void *context, const struct finding *f) {
    struct output *out = context;
    out->count++;
    print_finding(f, out->now);
}

static int check(const char *path) {
    struct analysis *a = start_analysis();
    if (!a) return EXIT_PROBLEM;
    struct output out = { 0 };
    struct input in;
    bool ok = input_open(&in, path);
    while (ok && input_next(&in)) {
        out.now = in.record.time;
        ok = analysis_frame(a, view_of(in.bytes, in.record.kept), out.now);
        if (!ok) snprintf(in.error, sizeof in.error, "no memory");
    }
    if (ok && !analysis_check(a, (struct reporter){ print_one, &out }))
        snprintf(in.error, sizeof in.error, "no memory");
    print_left_out(a);
    analysis_free(a);
    return finish(&in, path, out.count > 0 ? EXIT_FOUND : EXIT_CLEAN);
}

static int list_rules(void) {
    for (size_t i = 0; i < nrules; i++) printf("%-7s %s\n", rules[i].name, rules[i].about);
    return EXIT_CLEAN;
}

static int usage(void) {
    fprintf(stderr, "usage: sparkscope info FILE          what's in a capture\n"
                    "       sparkscope packets FILE       every packet\n"
                    "       sparkscope flows FILE         every conversation\n"
                    "       sparkscope check FILE         what looks suspicious\n"
                    "       sparkscope rules              what it looks for\n");
    return EXIT_PROBLEM;
}

int main(int argc, char **argv) {
    const char *command = argc > 1 ? argv[1] : "";
    if (argc == 2 && strcmp(command, "rules") == 0) return list_rules();
    if (argc != 3) return usage();
    if (strcmp(command, "info") == 0) return info(argv[2]);
    if (strcmp(command, "packets") == 0) return packets(argv[2]);
    if (strcmp(command, "flows") == 0) return flows(argv[2]);
    if (strcmp(command, "check") == 0) return check(argv[2]);
    return usage();
}
```
:::

:::solution tests/test_dns.c
```c
#include "build.h"
#include "check.h"
#include "dns.h"

static struct dns dns;

static bool read_bytes(const void *bytes, size_t size) { return dns_read(view_of(bytes, size), &dns); }

static void a_question(void) {
    uint8_t m[512];
    size_t n = build_dns(m, "WWW.Example.com", NULL);
    CHECK(read_bytes(m, n));
    CHECK_TEXT(dns.name, "www.example.com");
    CHECK_INT(dns.answer.family, 0);
}

static void an_answer_with_a_pointer(void) {
    uint8_t m[512];
    char text[ADDRESS_TEXT];
    size_t n = build_dns(m, "www.example.com", "203.0.113.10");
    CHECK(read_bytes(m, n));
    CHECK_TEXT(address_text(&dns.answer, text), "203.0.113.10");
    for (size_t cut = 0; cut < 33; cut++) CHECK(!read_bytes(m, cut));
}

#define HEADER "\0\7\1\0\0\1\0\0\0\0\0\0"
#define MESSAGE(name) HEADER name "\0\1\0\1", sizeof HEADER name "\0\1\0\1" - 1

static void names_that_attack(void) {
    CHECK(!read_bytes(MESSAGE("\xc0\x0c")));            /* points at itself */
    CHECK(!read_bytes(MESSAGE("\1a\xc0\x0c")));         /* a.a.a.a.a... */
    CHECK(!read_bytes(MESSAGE("\xc0\x20")));            /* points forward */
    CHECK(!read_bytes(MESSAGE("\x40" "a\0")));          /* a label of 64 */
    CHECK(read_bytes(MESSAGE("\6a\x1b[2J.\0")));        /* would clear the reader's screen */
    CHECK_TEXT(dns.name, "a\\027\\0912j\\046");
}

static void a_name_may_have_255_bytes(void) {
    uint8_t m[12 + 256 + 4] = HEADER;
    for (size_t i = 0; i < 4; i++) m[12 + i * 64] = 63;
    m[12 + 3 * 64] = 61;
    CHECK(read_bytes(m, 12 + 255 + 4));                 /* 63 + 63 + 63 + 61, all bytes 0 */
    CHECK_INT(strlen(dns.name), 250 * 4 + 3);
    m[12 + 3 * 64] = 62;
    CHECK(!read_bytes(m, sizeof m));
}

int main(void) {
    a_question();
    an_answer_with_a_pointer();
    names_that_attack();
    a_name_may_have_255_bytes();
    return check_result();
}
```
:::

:::solution tests/test_rules.c
```c
#include "analysis.h"
#include "build.h"
#include "check.h"

#define SECOND ((int64_t)1000000000)

static struct analysis *a;
static char found[2000];

static void note(void *context, const struct finding *f) {
    (void)context;
    char who[ADDRESS_TEXT];
    size_t n = strlen(found);
    snprintf(found + n, sizeof found - n, "%s %s %s\n", f->rule, address_text(&f->who, who), f->text);
}

static void start(void) {
    static const uint8_t secret[16];
    a = analysis_new(secret, (struct flow_limits){ .most = 10000, .keep = 3600 * SECOND });
}

static void add(int64_t time, struct frame f) { analysis_frame(a, view_of(f.bytes, f.size), time); }

static const char *result(void) {
    found[0] = '\0';
    CHECK(analysis_check(a, (struct reporter){ note, NULL }));
    analysis_free(a);
    return found;
}

static void knock(int64_t time, const char *client, const char *server, int port, const char *answer) {
    add(time, build_tcp(client, 50000, server, port, (struct tcp){ .flags = "S" }));
    if (answer) add(time + 1, build_tcp(server, port, client, 50000, (struct tcp){ .flags = answer }));
}

static void scan(void) {
    start();
    for (int port = 1; port <= 19; port++) knock(port, "10.0.0.9", "10.0.0.5", port, "RA");
    CHECK_TEXT(result(), "");

    start();
    for (int port = 1; port <= 19; port++) knock(port, "10.0.0.9", "10.0.0.5", port, "RA");
    knock(20, "10.0.0.9", "10.0.0.6", 1, NULL);
    knock(21, "10.0.0.9", "10.0.0.6", 22, "SA");
    CHECK_TEXT(result(), "scan 10.0.0.9 tried 21 ports on 2 machines, and 1 answered\n");

    start();                                            /* a server that's down isn't a scan */
    for (int i = 0; i < 50; i++) knock(i * i * SECOND, "10.0.0.9", "10.0.0.5", 443, NULL);
    CHECK_TEXT(result(), "");
}

static void call(int64_t time, int port) {
    add(time, build_tcp("10.0.0.9", port, "192.0.2.66", 443, (struct tcp){ .flags = "S" }));
}

static void beacon(void) {
    start();
    for (int i = 0; i < 10; i++) call((60 * i + i % 3) * SECOND, 5000 + i);
    CHECK_TEXT(result(), "beacon 10.0.0.9 calls 192.0.2.66 port 443 (no name was looked up) every 61 s, 10 times so far\n");

    start();                                            /* the laptop was asleep for half an hour */
    for (int i = 0; i < 16; i++) call((60 * i + (i > 7 ? 1800 : 0)) * SECOND, 5000 + i);
    CHECK(strstr(result(), "every 60 s, 16 times"));

    start();                                            /* a person */
    static const int times[] = { 0, 4, 60, 71, 200, 230, 231, 500, 900, 950 };
    for (int i = 0; i < 10; i++) call(times[i] * SECOND, 5000 + i);
    CHECK_TEXT(result(), "");
}

static void ask(int i, const char *format) {
    char name[128];
    uint8_t m[512];
    snprintf(name, sizeof name, format, i);
    size_t n = build_dns(m, name, NULL);
    add(i, build_udp("10.0.0.9", 5000 + i, "10.0.0.2", 53, m, n));
}

static void tunnel(void) {
    start();
    for (int i = 0; i < 30; i++) ask(i, "%030d.t.example.net");
    CHECK_TEXT(result(), "tunnel 10.0.0.9 asked for 30 different names in example.net, 33 characters long on average\n");

    start();                                            /* the same long name, again and again */
    for (int i = 0; i < 30; i++) ask(7, "%030d.t.example.net");
    CHECK_TEXT(result(), "");

    start();
    for (int i = 0; i < 30; i++) ask(i, "host%d.example.net");
    CHECK_TEXT(result(), "");
}

int main(void) {
    scan();
    beacon();
    tunnel();
    return check_result();
}
```
:::

## Self-check

> [!CHECK]
> - Why does `read_name` always come to an end?
> - What could a name do to your terminal, and where is that prevented?
> - Why the median, and not the average?
> - What does a rule know about how its findings are shown?

## Checkpoint

sparkscope finds all three things that shouldn't be in the demo, and leaves the four people who only visited websites alone. Next: [F1.5: While it happens](/tracks/c-full-scale/f1-5-live) connects it to a real network, and tries hard to break it first.
