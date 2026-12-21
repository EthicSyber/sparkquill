---
title: "C4: logwatch, an SSH attack spotter"
group: "Part 2: Libraries and real data"
summary: Build logwatch, which reads Linux auth logs and flags hosts guessing SSH passwords, and learn to parse untrusted text safely with getline, strstr and bounded sscanf, validate IPs with inet_pton, use getopt, and grow arrays with realloc.
labs: [linux-incident-triage, linux-pipes-and-text]
---
## What you'll build

Any server with SSH open to the internet sees password guessing within minutes. `logwatch` reads the auth log, counts failed logins per source address, and flags the hosts worth blocking, and especially any host that **succeeded after failing**, which may be a compromised account:

```text
$ logwatch sample-auth.log
16 lines, 3 hosts

HOST                 FAILED  INVALID       OK  USERS TRIED
203.0.113.9               6        4        0  root,admin,oracle,test,ubuntu  <- flagged
192.0.2.44                5        0        1  bob  <- ALERT: login succeeded after failures
198.51.100.7              1        0        1  alice

2 host(s) at or over 5 failures
$ echo $?
3
```

`INVALID` counts attempts on accounts that don't exist (a sign of a scripted scan), and the exit code says whether anything was flagged, so `logwatch` can run from cron or a monitoring script. The Rust track builds the same idea as [authscan](/tracks/rust-tools/r03-authscan); comparing the two is a good way to see what Rust's checks save you from writing by hand.

## What you'll learn

- Treating every input line as **untrusted**: bounded parsing, no assumptions
- `getline` for lines of any length
- `strstr`, `strncmp` and `sscanf` with field widths
- Validating IPv4 and IPv6 addresses with `inet_pton`
- `getopt` for options with values, like `-t 10`
- A growable array of structs with `realloc`
- Separating the parser into its own file so it can be unit-tested
- Exit codes that carry meaning for scripts

## The input

On Debian and Ubuntu, sshd logs to `/var/log/auth.log`; on Fedora and RHEL to `/var/log/secure`. Systems that log only to the journal can produce the same lines with `journalctl -u ssh --no-pager` (the unit is `sshd` on some systems). The lines that matter:

```text
Mar  3 10:15:01 web1 sshd[2231]: Failed password for root from 203.0.113.9 port 51022 ssh2
Mar  3 10:15:05 web1 sshd[2233]: Failed password for invalid user admin from 203.0.113.9 port 51030 ssh2
Mar  3 10:21:02 web1 sshd[2301]: Accepted password for bob from 192.0.2.44 port 60100 ssh2
Mar  3 10:14:58 web1 sshd[2229]: Accepted publickey for alice from 198.51.100.7 port 40011 ssh2: ED25519 SHA256:Zx1
```

The addresses here come from the ranges reserved for documentation (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `2001:db8::/32`), so examples never point at a real network.

> [!WARNING]
> Log lines contain text an attacker chose: the user name in `Failed password for invalid user <name>` is whatever they typed. A parser that copies it into a fixed buffer without a limit is a buffer overflow waiting for the right user name. Every copy in this module has an explicit size.

## Step 1: lines of any length

`fgets` with a fixed buffer splits long lines in two. POSIX `getline` grows its buffer as needed:

```c
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    char *line = NULL;      // getline allocates and grows this
    size_t cap = 0;
    ssize_t len;
    size_t count = 0;
    while ((len = getline(&line, &cap, stdin)) != -1)
        count++;
    free(line);             // one free at the end, not per line
    printf("%zu lines\n", count);
    return 0;
}
```

`getline` returns the line length (including the `'\n'`), or `-1` at the end or on error. The same buffer is reused for every line. `_POSIX_C_SOURCE` makes the declaration visible under strict `-std=c17` (see [POSIX files and processes](/c-reference/posix-files-and-processes)).

## Step 2: a parser with a small interface

Put the parsing in `parse.c` behind a tiny header. The rest of the program never touches the raw line:

```c
// parse.h (excerpt)
enum { USER_MAX = 32, IP_MAX = 45 };           /* 45 = longest IPv6 text form */

enum event_kind { EV_NONE, EV_FAILED, EV_ACCEPTED };

struct event {
    enum event_kind kind;
    char user[USER_MAX + 1];
    char ip[IP_MAX + 1];
    int invalid_user;
};

enum event_kind parse_line(const char *line, struct event *ev);
```

Fixed-size arrays inside the struct mean an `event` needs no `malloc` and no `free`. The `+ 1` leaves room for the `'\0'`.

## Step 3: finding the parts

`strstr(haystack, needle)` returns a pointer to the first match, or `NULL`. Step through the line with a pointer:

```c
// parse.c (excerpt)
static const char failed[] = "Failed password for ";
static const char invalid[] = "invalid user ";

const char *p = strstr(line, failed);
if (p) {
    p += sizeof failed - 1;                    // skip past the phrase
    if (strncmp(p, invalid, sizeof invalid - 1) == 0) {
        p += sizeof invalid - 1;
        ev->invalid_user = 1;
    }
    /* p now points at "root from 203.0.113.9 port ..." */
}
```

`sizeof failed - 1` is the phrase's length without its `'\0'`, worked out by the compiler. Declaring each phrase once as an array keeps the text and its length in sync.

## Step 4: bounded sscanf

`sscanf` can pull the user and address out of `"root from 203.0.113.9 port 51022"` in one call, **if** every `%s` has a width:

```c
#include <stdio.h>

int main(void) {
    char user[33], ip[46];
    const char *rest = "root from 203.0.113.9 port 51022 ssh2";
    if (sscanf(rest, "%32s from %45s port", user, ip) == 2)
        printf("user=%s ip=%s\n", user, ip);
    return 0;
}
```

```text
user=root ip=203.0.113.9
```

`%32s` reads at most 32 characters and then adds the `'\0'`, so it fits a 33-byte array. A bare `%s` has no limit at all: it's as dangerous as `gets`. The return value is the number of fields filled; anything other than 2 means the line wasn't in the expected shape, so the parser rejects it.

> [!PITFALL]
> The width is one less than the array size. `char user[32]` with `%32s` can write 33 bytes. The project ties them together with `USER_MAX` (array `USER_MAX + 1`, width 32), and the unit tests include a 100-character user name to prove nothing overflows.

## Step 5: is that really an address?

Text that looks like `from X` could be anything. `inet_pton` ("presentation to network") converts text to a binary address and returns `1` only for a valid one:

```c
#define _POSIX_C_SOURCE 200809L
#include <arpa/inet.h>
#include <stdio.h>

static int is_ip(const char *text) {
    unsigned char buf[sizeof(struct in6_addr)];     // 16 bytes: big enough for either
    return inet_pton(AF_INET, text, buf) == 1 || inet_pton(AF_INET6, text, buf) == 1;
}

int main(void) {
    const char *tests[] = {"203.0.113.9", "2001:db8::7", "256.1.1.1", "not-an-ip", "10.0.0"};
    for (int i = 0; i < 5; i++) printf("%-12s %d\n", tests[i], is_ip(tests[i]));
    return 0;
}
```

```text
203.0.113.9  1
2001:db8::7  1
256.1.1.1    0
not-an-ip    0
10.0.0       0
```

Validating means a forged line can't put arbitrary text in the report's HOST column, and the counts group correctly.

## Step 6: a growable array of hosts

Each host gets a `struct host` with its counters and the first five user names it tried. The hosts live in an array that doubles when full:

```c
// logwatch.c (excerpt)
struct hosts { struct host *items; size_t len, cap; };

static struct host *host_get(struct hosts *hs, const char *ip) {
    for (size_t i = 0; i < hs->len; i++)
        if (strcmp(hs->items[i].ip, ip) == 0) return &hs->items[i];
    if (hs->len == hs->cap) {
        size_t cap = hs->cap ? hs->cap * 2 : 16;
        struct host *p = realloc(hs->items, cap * sizeof *p);
        if (!p) return NULL;
        hs->items = p;
        hs->cap = cap;
    }
    struct host *h = &hs->items[hs->len++];
    memset(h, 0, sizeof *h);
    snprintf(h->ip, sizeof h->ip, "%s", ip);
    return h;
}
```

`realloc(NULL, n)` acts like `malloc(n)`, so the first call needs no special case.

> [!PITFALL]
> A pointer returned by `host_get` points **into** the array. The next `host_get` may `realloc` the array to a new address, leaving the old pointer dangling. Use each `struct host *` right away and don't keep it across calls, or store indexes instead.

The search is linear, which is fine for a few thousand attackers. For millions of lines from a big botnet, swap in the hash table from [C2](/tracks/c-foundations/c02-wordfreq), keyed by IP.

## Step 7: options with getopt

```c
// logwatch.c (excerpt)
while ((ch = getopt(argc, argv, "t:n:h")) != -1) {
    switch (ch) {
    case 't': if (!parse_positive(optarg, &threshold)) { usage(stderr); return EXIT_USAGE; } break;
    case 'n': if (!parse_positive(optarg, &top)) { usage(stderr); return EXIT_USAGE; } break;
    case 'h': usage(stdout); return EXIT_SUCCESS;
    default:  usage(stderr); return EXIT_USAGE;
    }
}
```

A colon after a letter (`t:`) means the option takes a value, which `getopt` puts in `optarg`. `-t 10` and `-t10` both work. After the loop, `argv[optind]` is the first file name. See the [CLI how-to](/c-reference/how-to-cli-tool).

## Step 8: report and exit code

Sort hosts by failures with `qsort` (as in C2), print the table with fixed-width `printf` fields (`%-18s` pads on the right, `%8zu` on the left), and choose the exit code:

| Code | Means |
|---|---|
| `0` | read everything, nothing at or over the threshold |
| `1` | a file couldn't be read |
| `2` | bad options |
| `3` | at least one host flagged |

A cron job can then run `logwatch /var/log/auth.log || mail -s "SSH alert" you@example.com`, or a script can test for exactly `3`.

## Practice

**1.** Why is the parser's user array `USER_MAX + 1` bytes when the format uses `%32s`?

:::answer
`%32s` stores up to 32 characters **plus** a terminating `'\0'`, so it needs 33 bytes. `USER_MAX` is 32, the array is `USER_MAX + 1`. If the array were 32 bytes, a 32-character user name would write one byte past the end.
:::

**2.** Add `-u` to print the users table instead: each user name tried, how many failures, and from how many different hosts.

:::hint
Make a second growable array keyed by user name, holding a count and a small list (or a C2 hash table) of IPs seen. Fill it in `scan` alongside the hosts.
:::

**3.** Some systems log `Failed publickey for root from ...` or `Invalid user test from 203.0.113.9 port 4444` (without "Failed password"). Extend `parse_line` and the tests to count both as failures.

:::solution
Add the phrases and reuse `parse_user_ip`. For `Invalid user X from IP port N` the shape after the phrase is the same:

```c
// parse.c (excerpt)
static const char failed_key[] = "Failed publickey for ";
static const char invalid_line[] = "Invalid user ";

if ((p = strstr(line, failed_key)) != NULL) {
    if (!parse_user_ip(p + sizeof failed_key - 1, ev)) { memset(ev, 0, sizeof *ev); return EV_NONE; }
    return ev->kind = EV_FAILED;
}
if ((p = strstr(line, invalid_line)) != NULL) {
    if (!parse_user_ip(p + sizeof invalid_line - 1, ev)) { memset(ev, 0, sizeof *ev); return EV_NONE; }
    ev->invalid_user = 1;
    return ev->kind = EV_FAILED;
}
```

Note that sshd usually logs `Invalid user` **and** a later `Failed password for invalid user` for the same attempt, so counting both doubles that attempt. Decide which one to count, and add a test line for each case.
:::

## Project solution

> [!PROJECT]
> Build `logwatch`:
> 1. `parse.h` / `parse.c` turn one line into an event (failed or accepted login, user, IP, invalid-user flag) and reject anything malformed, with bounded copies only;
> 2. `logwatch [-t THRESHOLD] [-n TOP] [FILE...]` reads files or standard input and prints hosts sorted by failures, with the users each tried (first five);
> 3. hosts at or over the threshold (default 5) are flagged, and a host with a successful login after failures gets an ALERT;
> 4. exit codes: 0 nothing flagged, 1 read error, 2 bad usage, 3 flagged;
> 5. `make test` runs the parser tests and the exit-code checks under ASan and UBSan.

:::hint
Test the parser with hostile lines before writing the report: empty lines, lines from other programs, truncated lines, a bad IP, and a user name far longer than `USER_MAX`.
:::

:::solution Project solution
`parse.h`:

```c
// parse.h - recognise SSH login events in auth.log lines
#ifndef PARSE_H
#define PARSE_H

enum { USER_MAX = 32, IP_MAX = 45 };           /* 45 = longest IPv6 text form */

enum event_kind { EV_NONE, EV_FAILED, EV_ACCEPTED };

struct event {
    enum event_kind kind;
    char user[USER_MAX + 1];
    char ip[IP_MAX + 1];
    int invalid_user;                          /* 1 if sshd said the account doesn't exist */
};

/* Fills ev from one log line. Returns ev->kind; EV_NONE for lines that are not
   sshd login results or are malformed (ev is then left with kind EV_NONE). */
enum event_kind parse_line(const char *line, struct event *ev);

#endif
```

`parse.c`:

```c
// parse.c
#define _POSIX_C_SOURCE 200809L
#include "parse.h"
#include <arpa/inet.h>
#include <stdio.h>
#include <string.h>

/* True if text is a valid IPv4 or IPv6 address. */
static int is_ip(const char *text) {
    unsigned char buf[sizeof(struct in6_addr)];
    return inet_pton(AF_INET, text, buf) == 1 || inet_pton(AF_INET6, text, buf) == 1;
}

/* Parses "USER from IP port N" at s. */
static int parse_user_ip(const char *s, struct event *ev) {
    char user[USER_MAX + 1], ip[IP_MAX + 1];
    /* Widths stop sscanf overflowing the arrays: %32s writes at most 32 chars plus NUL. */
    if (sscanf(s, "%32s from %45s port", user, ip) != 2) return 0;
    if (!is_ip(ip)) return 0;
    memcpy(ev->user, user, sizeof user);
    memcpy(ev->ip, ip, sizeof ip);
    return 1;
}

enum event_kind parse_line(const char *line, struct event *ev) {
    memset(ev, 0, sizeof *ev);
    if (strstr(line, " sshd[") == NULL) return EV_NONE;

    static const char failed[] = "Failed password for ";
    static const char invalid[] = "invalid user ";
    static const char accepted[] = "Accepted ";

    const char *p = strstr(line, failed);
    if (p) {
        p += sizeof failed - 1;
        if (strncmp(p, invalid, sizeof invalid - 1) == 0) {
            p += sizeof invalid - 1;
            ev->invalid_user = 1;
        }
        if (!parse_user_ip(p, ev)) { memset(ev, 0, sizeof *ev); return EV_NONE; }
        return ev->kind = EV_FAILED;
    }
    p = strstr(line, accepted);
    if (p) {
        p = strstr(p, " for ");                  /* "Accepted publickey for alice from ..." */
        if (!p || !parse_user_ip(p + 5, ev)) { memset(ev, 0, sizeof *ev); return EV_NONE; }
        return ev->kind = EV_ACCEPTED;
    }
    return EV_NONE;
}
```

`logwatch.c`:

```c
// logwatch.c - spot SSH password guessing in auth.log files
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "parse.h"

enum { EXIT_USAGE = 2, EXIT_ALERT = 3, USERS_KEPT = 5 };

struct host {
    char ip[IP_MAX + 1];
    size_t failures;
    size_t invalid;                    /* failures for accounts that don't exist */
    size_t accepted;                   /* successful logins */
    size_t accepted_after_failures;    /* successes after this host had failed */
    char users[USERS_KEPT][USER_MAX + 1];
    size_t nusers;
    int more_users;                    /* tried more names than we kept */
};

struct hosts { struct host *items; size_t len, cap; };

/* Finds the host with this IP, adding it if it's new. NULL if out of memory. */
static struct host *host_get(struct hosts *hs, const char *ip) {
    for (size_t i = 0; i < hs->len; i++)
        if (strcmp(hs->items[i].ip, ip) == 0) return &hs->items[i];
    if (hs->len == hs->cap) {
        size_t cap = hs->cap ? hs->cap * 2 : 16;
        struct host *p = realloc(hs->items, cap * sizeof *p);
        if (!p) return NULL;
        hs->items = p;
        hs->cap = cap;
    }
    struct host *h = &hs->items[hs->len++];
    memset(h, 0, sizeof *h);
    snprintf(h->ip, sizeof h->ip, "%s", ip);
    return h;
}

static void remember_user(struct host *h, const char *user) {
    for (size_t i = 0; i < h->nusers; i++)
        if (strcmp(h->users[i], user) == 0) return;
    if (h->nusers < USERS_KEPT) snprintf(h->users[h->nusers++], USER_MAX + 1, "%s", user);
    else h->more_users = 1;
}

static int scan(FILE *f, struct hosts *hs, size_t *lines) {
    char *line = NULL;
    size_t cap = 0;
    int rc = 0;
    while (getline(&line, &cap, f) != -1) {
        (*lines)++;
        struct event ev;
        if (parse_line(line, &ev) == EV_NONE) continue;
        struct host *h = host_get(hs, ev.ip);
        if (!h) { rc = -1; break; }
        if (ev.kind == EV_FAILED) {
            h->failures++;
            if (ev.invalid_user) h->invalid++;
            remember_user(h, ev.user);
        } else {
            h->accepted++;
            if (h->failures > 0) h->accepted_after_failures++;
        }
    }
    if (ferror(f)) rc = -1;
    free(line);
    return rc;
}

static int by_failures(const void *a, const void *b) {
    const struct host *x = a, *y = b;
    if (x->failures != y->failures) return x->failures < y->failures ? 1 : -1;
    return strcmp(x->ip, y->ip);
}

static void usage(FILE *out) {
    fputs("usage: logwatch [-t THRESHOLD] [-n TOP] [FILE...]\n"
          "Report hosts with failed SSH logins in auth.log files (or standard input).\n"
          "  -t N  flag hosts with at least N failures (default 5)\n"
          "  -n N  show at most N hosts (default 10)\n"
          "Exit codes: 0 nothing flagged, 1 error, 2 bad usage, 3 hosts flagged.\n", out);
}

static int parse_positive(const char *s, long *out) {
    char *end;
    errno = 0;
    long v = strtol(s, &end, 10);
    if (errno || *end || v < 1) return 0;
    *out = v;
    return 1;
}

int main(int argc, char **argv) {
    long threshold = 5, top = 10;
    int ch;
    while ((ch = getopt(argc, argv, "t:n:h")) != -1) {
        switch (ch) {
        case 't': if (!parse_positive(optarg, &threshold)) { usage(stderr); return EXIT_USAGE; } break;
        case 'n': if (!parse_positive(optarg, &top)) { usage(stderr); return EXIT_USAGE; } break;
        case 'h': usage(stdout); return EXIT_SUCCESS;
        default:  usage(stderr); return EXIT_USAGE;
        }
    }

    struct hosts hs = {0};
    size_t lines = 0;
    int status = EXIT_SUCCESS;
    if (optind == argc && scan(stdin, &hs, &lines) != 0) {
        perror("logwatch: stdin");
        status = EXIT_FAILURE;
    }
    for (int i = optind; i < argc; i++) {
        FILE *f = fopen(argv[i], "r");
        if (!f) {
            fprintf(stderr, "logwatch: %s: %s\n", argv[i], strerror(errno));
            status = EXIT_FAILURE;
            continue;
        }
        if (scan(f, &hs, &lines) != 0) {
            fprintf(stderr, "logwatch: %s: read error or out of memory\n", argv[i]);
            status = EXIT_FAILURE;
        }
        fclose(f);
    }

    if (hs.len > 1)                                    /* qsort(NULL, 0, ...) is undefined */
        qsort(hs.items, hs.len, sizeof *hs.items, by_failures);
    size_t flagged = 0;
    printf("%zu lines, %zu hosts\n\n", lines, hs.len);
    printf("%-18s %8s %8s %8s  %s\n", "HOST", "FAILED", "INVALID", "OK", "USERS TRIED");
    for (size_t i = 0; i < hs.len && i < (size_t)top; i++) {
        const struct host *h = &hs.items[i];
        if (h->failures == 0) break;
        int alert = h->failures >= (size_t)threshold;
        flagged += (size_t)alert;
        printf("%-18s %8zu %8zu %8zu  ", h->ip, h->failures, h->invalid, h->accepted);
        for (size_t u = 0; u < h->nusers; u++) printf("%s%s", u ? "," : "", h->users[u]);
        if (h->more_users) printf(",...");
        if (alert) printf("  <- %s", h->accepted_after_failures ? "ALERT: login succeeded after failures" : "flagged");
        putchar('\n');
    }
    if (flagged) printf("\n%zu host(s) at or over %ld failures\n", flagged, threshold);
    free(hs.items);
    if (status == EXIT_SUCCESS && flagged) status = EXIT_ALERT;
    return status;
}
```

`test_parse.c`:

```c
// test_parse.c
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "parse.h"

int main(void) {
    struct event ev;

    assert(parse_line("Mar  3 10:15:01 web1 sshd[2231]: Failed password for root from 203.0.113.9 port 51022 ssh2", &ev) == EV_FAILED);
    assert(strcmp(ev.user, "root") == 0 && strcmp(ev.ip, "203.0.113.9") == 0 && !ev.invalid_user);

    assert(parse_line("Mar  3 10:15:05 web1 sshd[2231]: Failed password for invalid user admin from 2001:db8::7 port 51030 ssh2", &ev) == EV_FAILED);
    assert(strcmp(ev.user, "admin") == 0 && strcmp(ev.ip, "2001:db8::7") == 0 && ev.invalid_user);

    assert(parse_line("Mar  3 10:16:00 web1 sshd[2240]: Accepted publickey for alice from 198.51.100.7 port 40022 ssh2: ED25519 SHA256:abc", &ev) == EV_ACCEPTED);
    assert(strcmp(ev.user, "alice") == 0 && strcmp(ev.ip, "198.51.100.7") == 0);

    /* Not sshd, not a login result, or malformed: ignored. */
    assert(parse_line("Mar  3 10:17:00 web1 CRON[99]: Failed password for root from 1.2.3.4 port 1 ssh2", &ev) == EV_NONE);
    assert(parse_line("Mar  3 10:17:00 web1 sshd[2241]: Connection closed by 203.0.113.9 port 51040", &ev) == EV_NONE);
    assert(parse_line("Mar  3 10:17:00 web1 sshd[2241]: Failed password for root from not-an-ip port 1 ssh2", &ev) == EV_NONE);
    assert(parse_line("Mar  3 10:17:00 web1 sshd[2241]: Failed password for ", &ev) == EV_NONE);
    assert(parse_line("", &ev) == EV_NONE);

    /* A user name longer than USER_MAX is cut, never overflowing ev.user. */
    char longline[512];
    snprintf(longline, sizeof longline,
             "Mar  3 10:18:00 web1 sshd[1]: Failed password for invalid user %0100d from 203.0.113.9 port 2 ssh2", 0);
    assert(parse_line(longline, &ev) == EV_NONE);   /* the rest of the name breaks "from" */

    puts("all tests passed");
    return 0;
}
```

`Makefile`:

```makefile
# Makefile
CC      ?= cc
CFLAGS  ?= -std=c17 -Wall -Wextra -Wpedantic -O2 -g
SAN     := -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all

.PHONY: all test clean

all: logwatch

logwatch: logwatch.c parse.c parse.h
	$(CC) $(CFLAGS) logwatch.c parse.c -o $@

test: test_parse.c parse.c parse.h logwatch.c
	$(CC) $(SAN) test_parse.c parse.c -o test_parse
	./test_parse
	$(CC) $(SAN) logwatch.c parse.c -o logwatch_san
	./logwatch_san sample-auth.log > /dev/null; test $$? -eq 3
	./logwatch_san -t 100 sample-auth.log > /dev/null
	@echo "logwatch exit codes OK"

clean:
	rm -f logwatch test_parse logwatch_san
```

`sample-auth.log`:

```text
Mar  3 10:14:58 web1 sshd[2229]: Accepted publickey for alice from 198.51.100.7 port 40011 ssh2: ED25519 SHA256:Zx1
Mar  3 10:15:01 web1 sshd[2231]: Failed password for root from 203.0.113.9 port 51022 ssh2
Mar  3 10:15:03 web1 sshd[2231]: Failed password for root from 203.0.113.9 port 51022 ssh2
Mar  3 10:15:05 web1 sshd[2233]: Failed password for invalid user admin from 203.0.113.9 port 51030 ssh2
Mar  3 10:15:07 web1 sshd[2233]: Failed password for invalid user oracle from 203.0.113.9 port 51030 ssh2
Mar  3 10:15:09 web1 sshd[2235]: Failed password for invalid user test from 203.0.113.9 port 51036 ssh2
Mar  3 10:15:12 web1 sshd[2235]: Failed password for invalid user ubuntu from 203.0.113.9 port 51036 ssh2
Mar  3 10:15:20 web1 sshd[2237]: Connection closed by 203.0.113.9 port 51040 [preauth]
Mar  3 10:20:41 web1 sshd[2301]: Failed password for bob from 192.0.2.44 port 60100 ssh2
Mar  3 10:20:45 web1 sshd[2301]: Failed password for bob from 192.0.2.44 port 60100 ssh2
Mar  3 10:20:49 web1 sshd[2301]: Failed password for bob from 192.0.2.44 port 60100 ssh2
Mar  3 10:20:52 web1 sshd[2301]: Failed password for bob from 192.0.2.44 port 60100 ssh2
Mar  3 10:20:56 web1 sshd[2301]: Failed password for bob from 192.0.2.44 port 60100 ssh2
Mar  3 10:21:02 web1 sshd[2301]: Accepted password for bob from 192.0.2.44 port 60100 ssh2
Mar  3 10:30:00 web1 CRON[2400]: pam_unix(cron:session): session opened for user root
Mar  3 11:02:13 web1 sshd[2502]: Failed password for alice from 198.51.100.7 port 40100 ssh2
```

```bash
make test
make && ./logwatch sample-auth.log
sudo ./logwatch /var/log/auth.log            # a real server (Debian, Ubuntu)
journalctl -u ssh --no-pager | ./logwatch    # systems that log to the journal
```
:::

> [!CHALLENGE]
> Add `--since HH:MM` to only count lines from that time on (parse the timestamp at the start of each line with `sscanf("%*s %*d %d:%d")`), and `-b` to print `ip`-per-line output ready for a firewall: `logwatch -b /var/log/auth.log | xargs -n1 sudo ufw deny from`. Think about what an attacker could do if a forged log line made it into that list, and how `inet_pton` already protects you.

## Quick reference

| Need | Use |
|---|---|
| Lines of any length | `getline(&line, &cap, f)`; free `line` once at the end |
| Find a phrase | `strstr(s, "phrase")` returns a pointer or `NULL` |
| Compare a prefix | `strncmp(p, prefix, sizeof prefix - 1) == 0` |
| Pull out fields | `sscanf(s, "%32s from %45s", a, b) == 2` (widths always) |
| Validate an address | `inet_pton(AF_INET, s, buf) == 1` (or `AF_INET6`) |
| Options with values | `getopt(argc, argv, "t:n:h")` and `optarg` |
| Growable array | `realloc(items, cap * sizeof *items)` into a temporary |
| Safe copy into a fixed array | `snprintf(dst, sizeof dst, "%s", src)` |
| Padded table columns | `printf("%-18s %8zu", ip, n)` |

## Self-check

**Q1.** What could go wrong with `sscanf(rest, "%s from %s", user, ip)`?

:::answer
No widths means no limit: an attacker who tries a 500-character user name makes `sscanf` write 500 bytes into a 33-byte array, a stack buffer overflow from a log line. Always give `%s` a width one less than the array size.
:::

**Q2.** Why does `logwatch` validate the IP even though sshd wrote it?

:::answer
The parser only sees text. Other programs, or an attacker who can write to syslog or chooses a crafted user name containing `from`, can produce lines that look like sshd's. Validating with `inet_pton` means only real addresses reach the report or any blocklist built from it.
:::

**Q3.** After `struct host *h = host_get(&hs, "1.2.3.4");` the code calls `host_get` again for another IP and then increments `h->failures`. What's the bug?

:::answer
The second `host_get` can `realloc` the array, moving it. `h` still points at the old memory, so the increment writes into freed memory (use after free). Use `h` before the next `host_get`, or keep an index instead of a pointer.
:::
