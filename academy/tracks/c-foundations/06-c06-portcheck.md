---
title: "C6: portcheck, a TCP port checker"
group: "Part 3: Systems programming"
summary: Build a TCP port checker for your own hosts, and learn sockets, getaddrinfo, non-blocking connects with timeouts, poll and checking many ports at once.
labs: [linux-incident-triage]
---
## What you'll build

`portcheck` answers the first question in any network check: what is this machine exposing? It connects to a list of TCP ports and reports which ones are listening, with the banner the service announces itself with:

```text
$ portcheck 127.0.0.1 1-10000
127.0.0.1 (127.0.0.1): 10000 ports in 49.5 ms
 2024/tcp  open
 2222/tcp  open
 8080/tcp  open      http-alt
3 open
$ portcheck -b -a localhost 22,80,2222,8080
localhost (127.0.0.1): 4 ports in 1001.5 ms
   22/tcp  closed    ssh
   80/tcp  closed    http
 2222/tcp  open                "SSH-2.0-OpenSSH_9.6 demo"
 8080/tcp  open      http-alt
2 open
$ portcheck 8.8.8.8 53
portcheck: 8.8.8.8 is not a private or loopback address.
Only scan machines you own or have written permission to test; then add --i-own-this.
```

Ten thousand ports take 50 ms on your own machine, in a single thread, because `portcheck` keeps 64 connections in flight at once and lets the kernel tell it which ones finished. The exit code is `0` only if **every** port you listed is open, so `portcheck web1 22,443 || alert` works as a health check.

The Rust track builds the same tool as [portprobe](/tracks/rust-tools/r05-portprobe) with a pool of threads. Comparing the two shows the two classic answers to "do many slow things at once": threads, or one thread and an event loop.

> [!WARNING]
> Scanning machines you don't own or have written permission to test can break the law and the terms of your internet provider or cloud host. `portcheck` refuses public addresses unless you add `--i-own-this`. Practise on your own computer, your home lab, or a lab VM.

## What you'll learn

- Sockets: `socket`, `connect` and `close`, and what a TCP handshake looks like from C
- `getaddrinfo` and `freeaddrinfo`, for names and addresses, IPv4 and IPv6 alike
- Open, closed and filtered ports, and how to tell them apart
- Non-blocking sockets with `fcntl(O_NONBLOCK)` and timeouts with `poll`
- `getsockopt(SO_ERROR)` to find out how a connect ended
- Many connections at once from one thread, with a limit on how many are in flight
- Reading a service banner safely, and why network tools ignore `SIGPIPE`
- Checking address ranges with bit operations

## Open, closed, filtered

A TCP connection starts with a handshake: the client sends `SYN`, a listening server answers `SYN-ACK`, the client sends `ACK`. What comes back to the first `SYN` tells you the port's state:

| Reply | State | What `connect` reports |
|---|---|---|
| `SYN-ACK` | **open**: a program is listening | success |
| `RST` (reset) | **closed**: the host is up, nothing listens | `ECONNREFUSED` |
| nothing | **filtered**: a firewall dropped the packet, or the host is down | nothing for a long time, then `ETIMEDOUT` |
| an ICMP error | unreachable | `EHOSTUNREACH` or `ENETUNREACH` |

Filtered is the slow one. With no reply, Linux resends the `SYN` 6 times (`/proc/sys/net/ipv4/tcp_syn_retries`), doubling the wait each time, so a plain `connect` to a dropped port takes about **two minutes** to give up. That's why a port checker needs its own timeout.

## Step 1: one blocking connect

`getaddrinfo` turns a host name (or an address in text) and a port into a linked list of socket addresses, ready for `socket` and `connect`. It handles IPv4 and IPv6, `/etc/hosts` and DNS, and you never fill in a `struct sockaddr_in` by hand:

```c
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <netdb.h>
#include <netinet/in.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

/* connect1 HOST PORT: one blocking TCP connect to every address HOST resolves to */
int main(int argc, char *argv[]) {
    if (argc != 3) { fprintf(stderr, "usage: connect1 HOST PORT\n"); return 2; }
    struct addrinfo hints = {.ai_family = AF_UNSPEC, .ai_socktype = SOCK_STREAM};
    struct addrinfo *res;
    int rc = getaddrinfo(argv[1], argv[2], &hints, &res);
    if (rc != 0) { fprintf(stderr, "%s: %s\n", argv[1], gai_strerror(rc)); return 2; }

    int ok = 0;
    for (struct addrinfo *ai = res; ai; ai = ai->ai_next) {
        char ip[INET6_ADDRSTRLEN];
        getnameinfo(ai->ai_addr, ai->ai_addrlen, ip, sizeof ip, NULL, 0, NI_NUMERICHOST);
        int fd = socket(ai->ai_family, ai->ai_socktype, ai->ai_protocol);
        if (fd < 0) { perror("socket"); continue; }
        if (connect(fd, ai->ai_addr, ai->ai_addrlen) == 0) {
            printf("%s port %s: open\n", ip, argv[2]);
            ok = 1;
        } else {
            printf("%s port %s: %s\n", ip, argv[2], strerror(errno));
        }
        close(fd);
    }
    freeaddrinfo(res);
    return ok ? 0 : 1;
}
```

```text
$ ./connect1 localhost 2222
127.0.0.1 port 2222: open
$ ./connect1 localhost 22
127.0.0.1 port 22: Connection refused
$ ./connect1 nope.invalid 22
nope.invalid: Name or service not known
```

`AF_UNSPEC` asks for both IPv4 and IPv6 results. `getaddrinfo` returns its own error codes, not `errno` values, so they're printed with `gai_strerror`. Every successful `getaddrinfo` needs one `freeaddrinfo`.

> [!TIP]
> To try a filtered port on Linux without a remote firewall, drop packets to one local port (as root, in a VM or container): `iptables -A INPUT -p tcp -i lo --dport 47555 -j DROP`. Then `./connect1 127.0.0.1 47555` sits there for about two minutes. Remove the rule afterwards with `-D` instead of `-A`.

## Step 2: a timeout with non-blocking connect and poll

Put the socket in non-blocking mode and `connect` returns at once with `EINPROGRESS`: the handshake carries on in the kernel. `poll` then waits, with a timeout, until the socket is **writable**, which is how the kernel says the connect has finished, one way or the other. `getsockopt(SO_ERROR)` says which way:

```c
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <sys/socket.h>
#include <unistd.h>

/* Returns 0 if open, an errno value if it failed, or ETIMEDOUT after timeout_ms. */
int connect_timeout(const struct sockaddr *addr, socklen_t len, int timeout_ms) {
    int fd = socket(addr->sa_family, SOCK_STREAM, 0);
    if (fd < 0) return errno;
    int flags = fcntl(fd, F_GETFL, 0);
    if (flags < 0 || fcntl(fd, F_SETFL, flags | O_NONBLOCK) < 0) { int e = errno; close(fd); return e; }

    int result = 0;
    if (connect(fd, addr, len) != 0) {
        if (errno != EINPROGRESS) { result = errno; goto done; }        // refused at once
        struct pollfd p = {.fd = fd, .events = POLLOUT};
        int n = poll(&p, 1, timeout_ms);
        if (n == 0) { result = ETIMEDOUT; goto done; }                  // filtered
        if (n < 0) { result = errno; goto done; }
        socklen_t sl = sizeof result;
        if (getsockopt(fd, SOL_SOCKET, SO_ERROR, &result, &sl) < 0) result = errno;
    }
done:
    close(fd);
    return result;
}
```

`goto done` is the usual C pattern for "clean up on every path": there's one `close`, and no early `return` can skip it.

> [!PITFALL]
> A writable socket does **not** mean the connect worked. A refused connect also makes the socket writable (and sets `POLLERR`). Always read `SO_ERROR` before calling a port open.

## Step 3: many connections at once

One timeout per port is still slow if you wait for them one at a time: 1,000 filtered ports at one second each is 17 minutes. Threads are one answer (the Rust version uses them). The other is to start many non-blocking connects and wait on **all** of them with one `poll` call:

```c
// scan.c (excerpt)
while (next < n || nslots > 0) {
    /* 1. Fill free slots with new connections, up to max_inflight. */
    /* 2. poll every slot, with a timeout until the earliest deadline. */
    /* 3. For each slot: finished -> record the state and close it;
                         past its deadline -> filtered, close it;
                         otherwise keep it for the next round. */
}
```

Each slot remembers its socket, which port it's for, and a **deadline** on the monotonic clock. `CLOCK_MONOTONIC` never jumps when the system clock is changed, so it's the right clock for timeouts:

```c
// scan.c (excerpt)
static long long now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (long long)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}
```

The limit on connections in flight (`-c`, 64 by default) matters. Every socket is a file descriptor, and processes have a limit (`ulimit -n`, often 1024). Firewalls and the target itself may also treat hundreds of simultaneous connections as an attack. A smaller number is gentler; a bigger one is faster on a fast network.

> [!NOTE]
> `poll` is POSIX and works everywhere, but it scans the whole array on every call. For tens of thousands of sockets, Linux has `epoll` and macOS and the BSDs have `kqueue`, which only report the sockets that changed. Libraries like libuv (behind Node.js) and Rust's tokio are built on them.

## Step 4: banners

Many services speak first. SSH sends its version, SMTP and FTP send a greeting. After a connect succeeds, `portcheck -b` waits (up to the same timeout) for the socket to become readable and keeps the first line:

```c
// scan.c (excerpt)
static void keep_banner(char *dst, size_t size, const char *buf, size_t len) {
    size_t k = 0;
    for (size_t i = 0; i < len && buf[i] != '\n' && buf[i] != '\r' && k + 1 < size; i++)
        dst[k++] = (buf[i] >= 0x20 && buf[i] < 0x7f) ? buf[i] : '?';
    dst[k] = '\0';
}
```

The banner comes from the other side of the network, so it's **untrusted**: it can be any length, contain no newline, or contain terminal escape sequences that recolour or rewrite your screen. `keep_banner` copies at most `size - 1` bytes and replaces anything that isn't printable ASCII with `?`.

Services such as HTTP wait for the client to speak first, so they send nothing and `-b` simply waits out the timeout for them; that's why the second example above took one second.

> [!WARNING]
> Writing to a socket the other side has closed raises `SIGPIPE`, whose default action ends your program without a message. `portcheck` only reads, but every network tool should still start with `signal(SIGPIPE, SIG_IGN)`: then the write fails with `EPIPE` and you can handle it like any other error. (Linux also offers the `MSG_NOSIGNAL` flag for `send`, and macOS the `SO_NOSIGPIPE` socket option.)

## Step 5: is it my address?

The guard against scanning other people's machines checks the resolved address against the private and loopback ranges. For IPv4, convert to host byte order with `ntohl` and compare the top bits:

```c
// ports.c (excerpt)
static int private_v4(uint32_t a) {
    return (a >> 24) == 127                           /* 127.0.0.0/8    loopback */
        || (a >> 24) == 10                            /* 10.0.0.0/8 */
        || (a >> 20) == ((172u << 4) | 1)             /* 172.16.0.0/12 */
        || (a >> 16) == ((192u << 8) | 168)           /* 192.168.0.0/16 */
        || (a >> 16) == ((169u << 8) | 254);          /* 169.254.0.0/16 link-local */
}
```

A `/12` network shares its top 12 bits, so shifting right by `32 - 12 = 20` keeps exactly those bits. For IPv6 the check covers `::1`, `fc00::/7` (unique-local), `fe80::/10` (link-local), and IPv4-mapped addresses like `::ffff:192.168.0.1`: their last four bytes are copied out with `memcpy` and checked by `private_v4`. Without that rule, `::ffff:192.168.0.1` would be refused and a careless version could let `::ffff:8.8.8.8` through. [Bit manipulation](/c-reference/bit-manipulation) covers the shifts and masks.

> [!NOTE]
> An earlier version of `ports.c` built a temporary `struct sockaddr_in` for the mapped case and passed it back into `is_private_addr`. Its tests passed at `-O1` and failed at `-O2`: a strict-aliasing bug, and the reason the Makefile now runs the unit tests in both builds. [C9](/tracks/c-foundations/c09-ship-it) tells the story.

## Step 6: a port list without duplicates

`22,80,443,8000-8100,80` should become a sorted list with each port once. A bitmap with one bit per possible port (65,536 bits, 8 KB) does both jobs: set the bit for every port, then walk the bitmap from 1 to 65535:

```c
#include <stdint.h>

static uint64_t seen[65536 / 64];

void mark(unsigned port) { seen[port / 64] |= UINT64_C(1) << (port % 64); }
int  is_marked(unsigned port) { return (seen[port / 64] >> (port % 64)) & 1; }
```

The parser reads numbers with `strtol`, checks every one is from 1 to 65535, rejects ranges that run backwards, and names the bad item in its message:

```text
$ portcheck 127.0.0.1 22,80-x
portcheck: bad port or range '80-x' (use 1-65535, like 22,80,8000-8100)
```

## Practice

**1.** Why does `portcheck` use `CLOCK_MONOTONIC` and not `time(NULL)` for deadlines?

:::answer
The wall clock can jump: NTP corrections, daylight-saving changes or an administrator setting the time. A jump backwards would make deadlines never arrive, a jump forwards would time out everything at once. `CLOCK_MONOTONIC` only moves forwards at a steady rate. `time` also only has one-second resolution, far too coarse for a 200 ms timeout.
:::

**2.** A user runs `portcheck -c 5000 host 1-65535`. What limit protects the program, and what would happen without it?

:::answer
`-c` is capped at 1024, which is also the size of the `slots` and `pollfd` arrays in `scan`. Without the cap, 5,000 slots would overflow those stack arrays, and `socket` would start failing with `EMFILE` once the process ran out of file descriptors (`ulimit -n`). Validating options before using them as sizes is the same rule as validating sizes read from a file.
:::

**3.** Add `--json` output: an array of objects such as `{"port": 22, "state": "open", "service": "ssh", "banner": "SSH-2.0-..."}`.

:::hint
The banner is already printable ASCII, but it can still contain `"` and `\`, which must be escaped as `\"` and `\\` in JSON. Write a small `print_json_string` function and test it with a banner containing both.
:::

**4.** Make `portcheck` try **every** address a name resolves to, not just the first, and print a block of results per address (useful for hosts with both IPv4 and IPv6).

:::solution
Loop over the `addrinfo` list in `main`, apply the private-address check to each, and call `scan` once per address, reusing the `results` array:

```c
// portcheck.c (excerpt)
for (struct addrinfo *ai = res; ai; ai = ai->ai_next) {
    if (!is_private_addr(ai->ai_addr) && !own_it) { /* print the refusal, skip this address */ continue; }
    if (scan(ai->ai_addr, ai->ai_addrlen, ports, n, &opt, results) != 0) { /* report */ break; }
    print_results(host, ai, results, n, show_all);
}
```

Decide what the exit code means now: `0` only if every port is open on every address is the strictest choice, and the one that fits a health check.
:::

## Project solution

> [!PROJECT]
> Build `portcheck`:
> 1. `portcheck [-a] [-b] [-t MS] [-c N] [-4|-6] [--i-own-this] HOST PORTS` resolves `HOST` with `getaddrinfo` and checks every port in `PORTS` (`22,80,8000-8100`);
> 2. non-blocking connects, at most `N` in flight (default 64), each with its own timeout (default 1000 ms), all waited on with one `poll`;
> 3. open ports are listed with a service name, and with `-b` the first line of the banner, sanitised; `-a` lists closed and filtered ports too;
> 4. public addresses are refused without `--i-own-this`; exit codes: `0` every port open, `1` some port not open, `2` bad input;
> 5. `make test` runs unit tests for the port parser and the address check (under ASan and UBSan, and again in an optimised build), and `test.sh` against local listeners.

:::hint
Write `parse_ports` and `is_private_addr` first, with their tests: they're pure functions. Then `connect_timeout` from Step 2 for one port, then turn it into the slot loop in `scan`.
:::

:::solution Project solution
`ports.h`:

```c
// ports.h - port lists, address checks and service names for portcheck
#ifndef PORTS_H
#define PORTS_H
#include <stddef.h>
#include <stdint.h>
#include <sys/socket.h>

/* Parses "22,80,8000-8100" into a sorted list without duplicates.
   Returns 0 and sets *out (free it) and *n, or -1 with a message in err. */
int parse_ports(const char *spec, uint16_t **out, size_t *n, char *err, size_t errsize);

/* 1 for loopback, private (RFC 1918), link-local, IPv6 unique-local and link-local. */
int is_private_addr(const struct sockaddr *sa);

/* A likely service for well-known ports, or "" */
const char *service_name(unsigned port);

#endif
```

`ports.c`:

```c
// ports.c
#define _POSIX_C_SOURCE 200809L
#include "ports.h"
#include <ctype.h>
#include <errno.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Reads a port number at *s and advances past it. Returns 1..65535 or -1. */
static long read_port(const char **s) {
    if (!isdigit((unsigned char)**s)) return -1;
    char *end;
    errno = 0;
    long v = strtol(*s, &end, 10);
    if (errno != 0 || v < 1 || v > 65535) return -1;
    *s = end;
    return v;
}

int parse_ports(const char *spec, uint16_t **out, size_t *n, char *err, size_t errsize) {
    static const size_t words = 65536 / 64;
    uint64_t *seen = calloc(words, sizeof *seen);         /* one bit per port: sorts and dedups */
    if (!seen) { snprintf(err, errsize, "out of memory"); return -1; }
    const char *s = spec;
    size_t count = 0;
    for (;;) {
        const char *item = s;
        long lo = read_port(&s), hi = lo;
        if (lo > 0 && *s == '-') { s++; hi = read_port(&s); }
        if (lo < 0 || hi < 0 || (*s != ',' && *s != '\0')) {
            size_t len = strcspn(item, ",");
            snprintf(err, errsize, "bad port or range '%.*s' (use 1-65535, like 22,80,8000-8100)",
                     (int)(len > 40 ? 40 : len), item);
            free(seen);
            return -1;
        }
        if (lo > hi) { snprintf(err, errsize, "range %ld-%ld runs backwards", lo, hi); free(seen); return -1; }
        for (long p = lo; p <= hi; p++) {
            uint64_t bit = UINT64_C(1) << (p % 64);
            if (!(seen[p / 64] & bit)) { seen[p / 64] |= bit; count++; }
        }
        if (*s == '\0') break;
        s++;                                              /* skip the comma */
    }
    uint16_t *list = malloc(count * sizeof *list);
    if (!list) { snprintf(err, errsize, "out of memory"); free(seen); return -1; }
    size_t k = 0;
    for (unsigned p = 1; p <= 65535; p++)
        if (seen[p / 64] & (UINT64_C(1) << (p % 64))) list[k++] = (uint16_t)p;
    free(seen);
    *out = list;
    *n = count;
    return 0;
}

/* a is an IPv4 address in host byte order */
static int private_v4(uint32_t a) {
    return (a >> 24) == 127                           /* 127.0.0.0/8    loopback */
        || (a >> 24) == 10                            /* 10.0.0.0/8 */
        || (a >> 20) == ((172u << 4) | 1)             /* 172.16.0.0/12 */
        || (a >> 16) == ((192u << 8) | 168)           /* 192.168.0.0/16 */
        || (a >> 16) == ((169u << 8) | 254);          /* 169.254.0.0/16 link-local */
}

int is_private_addr(const struct sockaddr *sa) {
    if (sa->sa_family == AF_INET)
        return private_v4(ntohl(((const struct sockaddr_in *)sa)->sin_addr.s_addr));
    if (sa->sa_family == AF_INET6) {
        const unsigned char *b = ((const struct sockaddr_in6 *)sa)->sin6_addr.s6_addr;
        static const unsigned char loopback[16] = {[15] = 1};
        if (memcmp(b, loopback, 16) == 0) return 1;       /* ::1 */
        if ((b[0] & 0xfe) == 0xfc) return 1;              /* fc00::/7  unique-local */
        if (b[0] == 0xfe && (b[1] & 0xc0) == 0x80) return 1;  /* fe80::/10 link-local */
        static const unsigned char mapped[12] = {[10] = 0xff, [11] = 0xff};
        if (memcmp(b, mapped, 12) == 0) {                 /* ::ffff:a.b.c.d, check the IPv4 part */
            uint32_t v4;
            memcpy(&v4, b + 12, 4);                       /* network byte order, like sin_addr */
            return private_v4(ntohl(v4));
        }
    }
    return 0;
}

const char *service_name(unsigned port) {
    switch (port) {
    case 21: return "ftp";
    case 22: return "ssh";
    case 23: return "telnet";
    case 25: return "smtp";
    case 53: return "dns";
    case 80: return "http";
    case 110: return "pop3";
    case 143: return "imap";
    case 443: return "https";
    case 445: return "smb";
    case 3306: return "mysql";
    case 3389: return "rdp";
    case 5432: return "postgres";
    case 6379: return "redis";
    case 8080: return "http-alt";
    default: return "";
    }
}
```

`scan.h`:

```c
// scan.h - check many TCP ports at once with non-blocking sockets and poll
#ifndef SCAN_H
#define SCAN_H
#include <stddef.h>
#include <stdint.h>
#include <sys/socket.h>

enum port_state { PORT_OPEN, PORT_CLOSED, PORT_FILTERED, PORT_ERROR };

struct port_result {
    uint16_t port;
    enum port_state state;
    int err;                    /* errno for PORT_ERROR */
    char banner[80];            /* first line the service sent, printable characters only */
};

struct scan_options {
    int timeout_ms;             /* per connection, and per banner read */
    int max_inflight;           /* connections open at the same time */
    int banners;                /* 1: after connecting, wait for the service to say something */
};

/* Checks every port on the address in addr (its port is ignored). results must have n
   entries; they come back in the same order as ports. Returns 0, or -1 if poll failed. */
int scan(const struct sockaddr *addr, socklen_t addrlen, const uint16_t *ports, size_t n,
         const struct scan_options *opt, struct port_result *results);

const char *state_name(enum port_state s);

#endif
```

`scan.c`:

```c
// scan.c
#define _POSIX_C_SOURCE 200809L
#include "scan.h"
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum { MAX_INFLIGHT = 1024 };
enum slot_phase { CONNECTING, READING };

struct slot {
    int fd;
    size_t idx;                 /* which result this connection is for */
    enum slot_phase phase;
    long long deadline;         /* milliseconds on the monotonic clock */
};

static long long now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (long long)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

/* Copies the first line of buf, keeping printable ASCII only (a banner is untrusted input). */
static void keep_banner(char *dst, size_t size, const char *buf, size_t len) {
    size_t k = 0;
    for (size_t i = 0; i < len && buf[i] != '\n' && buf[i] != '\r' && k + 1 < size; i++)
        dst[k++] = (buf[i] >= 0x20 && buf[i] < 0x7f) ? buf[i] : '?';
    dst[k] = '\0';
}

/* Starts a non-blocking connect. Returns the fd (connect in progress or done), or -1 with
   the result already filled in. *done is set when the connect finished at once. */
static int start_connect(const struct sockaddr *addr, socklen_t addrlen, uint16_t port,
                         struct port_result *r, int *done) {
    struct sockaddr_storage ss;
    memcpy(&ss, addr, addrlen);
    if (ss.ss_family == AF_INET) ((struct sockaddr_in *)&ss)->sin_port = htons(port);
    else ((struct sockaddr_in6 *)&ss)->sin6_port = htons(port);

    *done = 0;
    int fd = socket(ss.ss_family, SOCK_STREAM, 0);
    if (fd < 0) { r->state = PORT_ERROR; r->err = errno; return -1; }
    int flags = fcntl(fd, F_GETFL, 0);
    if (flags < 0 || fcntl(fd, F_SETFL, flags | O_NONBLOCK) < 0) {
        r->state = PORT_ERROR; r->err = errno; close(fd); return -1;
    }
    if (connect(fd, (struct sockaddr *)&ss, addrlen) == 0) { *done = 1; return fd; }
    if (errno == EINPROGRESS) return fd;
    r->state = errno == ECONNREFUSED ? PORT_CLOSED : PORT_ERROR;  /* failed straight away */
    r->err = errno;
    close(fd);
    return -1;
}

int scan(const struct sockaddr *addr, socklen_t addrlen, const uint16_t *ports, size_t n,
         const struct scan_options *opt, struct port_result *results) {
    int max = opt->max_inflight < 1 ? 1 : opt->max_inflight > MAX_INFLIGHT ? MAX_INFLIGHT : opt->max_inflight;
    struct slot slots[MAX_INFLIGHT];
    struct pollfd pfds[MAX_INFLIGHT];
    int nslots = 0;
    size_t next = 0;                                  /* next port to start */

    for (size_t i = 0; i < n; i++)
        results[i] = (struct port_result){.port = ports[i], .state = PORT_FILTERED};

    while (next < n || nslots > 0) {
        /* 1. Fill free slots with new connections. */
        while (nslots < max && next < n) {
            size_t i = next++;
            int done;
            int fd = start_connect(addr, addrlen, ports[i], &results[i], &done);
            if (fd < 0) continue;                     /* closed or error: already recorded */
            if (done && !opt->banners) { results[i].state = PORT_OPEN; close(fd); continue; }
            if (done) results[i].state = PORT_OPEN;
            slots[nslots++] = (struct slot){fd, i, done ? READING : CONNECTING, now_ms() + opt->timeout_ms};
        }
        if (nslots == 0) continue;

        /* 2. Wait until something happens or the earliest deadline passes. */
        long long now = now_ms(), soonest = slots[0].deadline;
        for (int s = 0; s < nslots; s++) {
            pfds[s] = (struct pollfd){.fd = slots[s].fd,
                                      .events = slots[s].phase == CONNECTING ? POLLOUT : POLLIN};
            if (slots[s].deadline < soonest) soonest = slots[s].deadline;
        }
        int wait = soonest > now ? (int)(soonest - now) : 0;
        if (poll(pfds, (nfds_t)nslots, wait) < 0) {
            if (errno == EINTR) continue;
            for (int s = 0; s < nslots; s++) close(slots[s].fd);
            return -1;
        }

        /* 3. Handle every slot that is ready or out of time; keep the rest. */
        now = now_ms();
        int kept = 0;
        for (int s = 0; s < nslots; s++) {
            struct slot *sl = &slots[s];
            struct port_result *r = &results[sl->idx];
            int finished = 0;
            if (pfds[s].revents && sl->phase == CONNECTING) {
                int soerr = 0;
                socklen_t len = sizeof soerr;
                if (getsockopt(sl->fd, SOL_SOCKET, SO_ERROR, &soerr, &len) < 0) soerr = errno;
                if (soerr == 0) {
                    r->state = PORT_OPEN;
                    if (opt->banners) { sl->phase = READING; sl->deadline = now + opt->timeout_ms; }
                    else finished = 1;
                } else {
                    r->state = soerr == ECONNREFUSED ? PORT_CLOSED
                             : soerr == ETIMEDOUT || soerr == EHOSTUNREACH || soerr == ENETUNREACH ? PORT_FILTERED
                             : PORT_ERROR;
                    r->err = soerr;
                    finished = 1;
                }
            } else if (pfds[s].revents && sl->phase == READING) {
                char buf[256];
                ssize_t got = read(sl->fd, buf, sizeof buf);
                if (got > 0) keep_banner(r->banner, sizeof r->banner, buf, (size_t)got);
                finished = 1;                         /* data, end of stream or an error: done */
            } else if (now >= sl->deadline) {
                finished = 1;                         /* CONNECTING: stays filtered; READING: open, silent */
            }
            if (finished) close(sl->fd);
            else slots[kept++] = *sl;
        }
        nslots = kept;
    }
    return 0;
}

const char *state_name(enum port_state s) {
    switch (s) {
    case PORT_OPEN: return "open";
    case PORT_CLOSED: return "closed";
    case PORT_FILTERED: return "filtered";
    default: return "error";
    }
}
```

`portcheck.c`:

```c
// portcheck.c - check which TCP ports are open on a host you own
#define _POSIX_C_SOURCE 200809L
#include <arpa/inet.h>
#include <getopt.h>
#include <netdb.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "ports.h"
#include "scan.h"

static void usage(FILE *f) {
    fputs("usage: portcheck [-a] [-b] [-t MS] [-c N] [-4|-6] [--i-own-this] HOST PORTS\n"
          "  PORTS      like 22,80,443,8000-8100\n"
          "  -a         show closed and filtered ports too\n"
          "  -b         read the banner open services send (SSH, SMTP, FTP)\n"
          "  -t MS      timeout per connection in milliseconds (default 1000)\n"
          "  -c N       connections in flight at once (default 64, max 1024)\n"
          "  -4, -6     use IPv4 or IPv6 only\n"
          "  --i-own-this  allow a public address (only with permission!)\n"
          "exit: 0 every port open, 1 some port not open, 2 bad input\n", f);
}

static int parse_int(const char *s, int lo, int hi, int *out) {
    char *end;
    long v = strtol(s, &end, 10);
    if (*s == '\0' || *end != '\0' || v < lo || v > hi) return -1;
    *out = (int)v;
    return 0;
}

int main(int argc, char *argv[]) {
    struct scan_options opt = {.timeout_ms = 1000, .max_inflight = 64};
    int show_all = 0, own_it = 0, family = AF_UNSPEC;
    static const struct option longopts[] = {
        {"i-own-this", no_argument, NULL, 'I'},
        {"help", no_argument, NULL, 'h'},
        {0},
    };
    int c;
    while ((c = getopt_long(argc, argv, "abt:c:46h", longopts, NULL)) != -1) {
        switch (c) {
        case 'a': show_all = 1; break;
        case 'b': opt.banners = 1; break;
        case 't': if (parse_int(optarg, 1, 60000, &opt.timeout_ms) != 0) { fputs("portcheck: -t needs 1-60000\n", stderr); return 2; } break;
        case 'c': if (parse_int(optarg, 1, 1024, &opt.max_inflight) != 0) { fputs("portcheck: -c needs 1-1024\n", stderr); return 2; } break;
        case '4': family = AF_INET; break;
        case '6': family = AF_INET6; break;
        case 'I': own_it = 1; break;
        case 'h': usage(stdout); return 0;
        default: usage(stderr); return 2;
        }
    }
    if (argc - optind != 2) { usage(stderr); return 2; }
    const char *host = argv[optind], *spec = argv[optind + 1];

    char err[128];
    uint16_t *ports;
    size_t n;
    if (parse_ports(spec, &ports, &n, err, sizeof err) != 0) {
        fprintf(stderr, "portcheck: %s\n", err);
        return 2;
    }

    struct addrinfo hints = {.ai_family = family, .ai_socktype = SOCK_STREAM};
    struct addrinfo *res;
    int gai = getaddrinfo(host, NULL, &hints, &res);
    if (gai != 0) {
        fprintf(stderr, "portcheck: %s: %s\n", host, gai_strerror(gai));
        free(ports);
        return 2;
    }
    char ip[INET6_ADDRSTRLEN];
    const void *raw = res->ai_family == AF_INET
        ? (const void *)&((struct sockaddr_in *)res->ai_addr)->sin_addr
        : (const void *)&((struct sockaddr_in6 *)res->ai_addr)->sin6_addr;
    inet_ntop(res->ai_family, raw, ip, sizeof ip);

    if (!is_private_addr(res->ai_addr) && !own_it) {
        fprintf(stderr, "portcheck: %s is not a private or loopback address.\n"
                        "Only scan machines you own or have written permission to test; then add --i-own-this.\n", ip);
        freeaddrinfo(res);
        free(ports);
        return 2;
    }

    signal(SIGPIPE, SIG_IGN);                     /* a peer that hangs up must not kill us */
    struct port_result *results = calloc(n, sizeof *results);
    if (!results) { perror("portcheck"); freeaddrinfo(res); free(ports); return 2; }

    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    int rc = scan(res->ai_addr, res->ai_addrlen, ports, n, &opt, results);
    clock_gettime(CLOCK_MONOTONIC, &t1);
    double ms = (double)(t1.tv_sec - t0.tv_sec) * 1000 + (double)(t1.tv_nsec - t0.tv_nsec) / 1e6;
    freeaddrinfo(res);
    if (rc != 0) { perror("portcheck: poll"); free(results); free(ports); return 2; }

    printf("%s (%s): %zu port%s in %.1f ms\n", host, ip, n, n == 1 ? "" : "s", ms);
    size_t open = 0;
    for (size_t i = 0; i < n; i++) {
        const struct port_result *r = &results[i];
        if (r->state == PORT_OPEN) open++;
        else if (!show_all) continue;
        char line[256];
        int len = snprintf(line, sizeof line, "%5u/tcp  %-9s %-9s %s%s%s%s", (unsigned)r->port,
                           state_name(r->state), service_name(r->port),
                           r->state == PORT_ERROR ? strerror(r->err) : "",
                           r->banner[0] ? "\"" : "", r->banner, r->banner[0] ? "\"" : "");
        if (len < 0) continue;
        if ((size_t)len >= sizeof line) len = (int)sizeof line - 1;
        while (len > 0 && line[len - 1] == ' ') len--;    /* no trailing spaces */
        printf("%.*s\n", len, line);
    }
    printf("%zu open\n", open);
    free(results);
    free(ports);
    return open == n ? 0 : 1;
}
```

`test_ports.c`:

```c
// test_ports.c
#define _POSIX_C_SOURCE 200809L
#include <arpa/inet.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ports.h"

static int private_text(const char *text) {
    struct sockaddr_storage ss = {0};
    if (strchr(text, ':')) {
        struct sockaddr_in6 *a = (struct sockaddr_in6 *)&ss;
        a->sin6_family = AF_INET6;
        assert(inet_pton(AF_INET6, text, &a->sin6_addr) == 1);
    } else {
        struct sockaddr_in *a = (struct sockaddr_in *)&ss;
        a->sin_family = AF_INET;
        assert(inet_pton(AF_INET, text, &a->sin_addr) == 1);
    }
    return is_private_addr((struct sockaddr *)&ss);
}

int main(void) {
    char err[128];
    uint16_t *p;
    size_t n;

    assert(parse_ports("443,22,80,22", &p, &n, err, sizeof err) == 0);
    assert(n == 3 && p[0] == 22 && p[1] == 80 && p[2] == 443);   /* sorted, no duplicates */
    free(p);

    assert(parse_ports("8000-8100,8050", &p, &n, err, sizeof err) == 0);
    assert(n == 101 && p[0] == 8000 && p[100] == 8100);
    free(p);

    assert(parse_ports("1-65535", &p, &n, err, sizeof err) == 0 && n == 65535 && p[65534] == 65535);
    free(p);

    const char *bad[] = {"", "0", "65536", "80,", ",80", "abc", "10-", "-10", "20-10", "80 ", "+80",
                         "99999999999999999999"};
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        if (parse_ports(bad[i], &p, &n, err, sizeof err) != -1) {
            fprintf(stderr, "accepted bad spec '%s'\n", bad[i]);
            return 1;
        }
    }
    assert(parse_ports("20-10", &p, &n, err, sizeof err) == -1 && strcmp(err, "range 20-10 runs backwards") == 0);

    const char *yes[] = {"127.0.0.1", "10.1.2.3", "172.16.0.1", "172.31.255.255", "192.168.1.10",
                         "169.254.1.1", "::1", "fd00::1", "fe80::1", "::ffff:192.168.0.1"};
    const char *no[] = {"8.8.8.8", "172.15.0.1", "172.32.0.1", "192.0.2.1", "1.1.1.1",
                        "2001:db8::1", "::ffff:8.8.8.8"};
    for (size_t i = 0; i < sizeof yes / sizeof yes[0]; i++)
        if (!private_text(yes[i])) { fprintf(stderr, "%s should be private\n", yes[i]); return 1; }
    for (size_t i = 0; i < sizeof no / sizeof no[0]; i++)
        if (private_text(no[i])) { fprintf(stderr, "%s should not be private\n", no[i]); return 1; }

    assert(strcmp(service_name(22), "ssh") == 0 && strcmp(service_name(12345), "") == 0);
    puts("all tests passed");
    return 0;
}
```

`listeners.py` starts two local services for the tests, one that sends a banner and one that stays silent:

```python
"""listeners.py PORT_BANNER PORT_SILENT - two local TCP listeners for test.sh.
The first sends an SSH-style banner, the second accepts and says nothing."""
import socket, sys, threading

def serve(port, banner):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", port))
    s.listen(64)
    while True:
        c, _ = s.accept()
        if banner:
            try:
                c.sendall(banner)
            except OSError:
                pass
        threading.Timer(3, c.close).start()

threading.Thread(target=serve, args=(int(sys.argv[1]), b"SSH-2.0-OpenSSH_9.6 demo\r\n"), daemon=True).start()
serve(int(sys.argv[2]), b"")
```

`test.sh`:

```bash
#!/bin/sh
# test.sh - runs portcheck against local listeners and checks output and exit codes.
set -u
PC=${1:-./portcheck}
A=47022; B=47080; C=47099                         # banner, silent, nothing listening
python3 listeners.py $A $B &
srv=$!
trap 'kill $srv 2>/dev/null' EXIT
sleep 0.5
pass=0; fail=0
expect() {   # expect NAME CODE PATTERN -- ARGS...
    name=$1 code=$2 pattern=$3; shift 4
    out=$("$PC" "$@" 2>&1); rc=$?
    if [ $rc -eq "$code" ] && printf '%s\n' "$out" | grep -q -- "$pattern"; then pass=$((pass + 1))
    else fail=$((fail + 1)); printf 'FAIL %s (exit %s)\n%s\n' "$name" "$rc" "$out"; fi
}
expect "open ports"       0 "2 open"                         -- 127.0.0.1 $A,$B
expect "closed port"      1 "1 open"                         -- 127.0.0.1 $A,$C
expect "show all"         1 "$C/tcp  closed"                 -- -a 127.0.0.1 $A,$C
expect "banner"           0 '"SSH-2.0-OpenSSH_9.6 demo"'     -- -b -t 500 127.0.0.1 $A
expect "silent banner"    0 "$B/tcp  open"                   -- -b -t 200 127.0.0.1 $B
expect "localhost name"   0 "localhost (127.0.0.1)"          -- -4 localhost $A
expect "range"            1 "2 open"                         -- -c 8 127.0.0.1 47000-47100
expect "bad ports"        2 "bad port or range '70000'"      -- 127.0.0.1 70000
expect "public refused"   2 "not a private or loopback"      -- 192.0.2.1 80
expect "bad host"         2 "portcheck: no-such-host.invalid" -- no-such-host.invalid 80
expect "usage"            2 "usage:"                         -- 127.0.0.1
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
```

`Makefile`:

```makefile
# Makefile
CC      ?= cc
CFLAGS  ?= -std=c17 -Wall -Wextra -Wpedantic -O2 -g
SAN     := -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all
SRC     := ports.c scan.c
HDR     := ports.h scan.h

.PHONY: all test clean

all: portcheck

portcheck: portcheck.c $(SRC) $(HDR)
	$(CC) $(CFLAGS) portcheck.c $(SRC) -o $@

test: test_ports.c portcheck.c $(SRC) $(HDR)
	$(CC) $(SAN) test_ports.c ports.c -o test_ports
	./test_ports
	$(CC) $(CFLAGS) test_ports.c ports.c -o test_ports_O2
	./test_ports_O2
	$(CC) $(SAN) portcheck.c $(SRC) -o portcheck_san
	./test.sh ./portcheck_san

clean:
	rm -f portcheck test_ports test_ports_O2 portcheck_san
```

```text
$ make test
cc -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all test_ports.c ports.c -o test_ports
./test_ports
all tests passed
cc -std=c17 -Wall -Wextra -Wpedantic -O2 -g test_ports.c ports.c -o test_ports_O2
./test_ports_O2
all tests passed
cc -std=c17 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all portcheck.c ports.c scan.c -o portcheck_san
./test.sh ./portcheck_san
11 passed, 0 failed
$ portcheck -a -t 300 127.0.0.1 47555,2222      # 47555 dropped by the iptables rule from Step 1
127.0.0.1 (127.0.0.1): 2 ports in 300.6 ms
 2222/tcp  open
47555/tcp  filtered
1 open
```
:::

> [!CHALLENGE]
> Add `-r RATE` to start at most `RATE` connections per second, so a scan of a production host stays polite. Then add a `-f FILE` mode that reads `host ports` lines and checks every host, turning `portcheck` into a small monitoring tool for cron: one line per host, exit code `1` if anything expected is down.

## Quick reference

| Need | Use |
|---|---|
| Name or address to sockets | `getaddrinfo(host, port, &hints, &res)`, then `freeaddrinfo(res)` |
| Its error message | `gai_strerror(rc)` (not `strerror`) |
| Address as text | `getnameinfo(..., NI_NUMERICHOST)` or `inet_ntop` |
| A TCP socket | `socket(ai->ai_family, SOCK_STREAM, 0)` |
| Non-blocking | `fcntl(fd, F_SETFL, flags \| O_NONBLOCK)` |
| Wait with a timeout | `poll(fds, n, timeout_ms)`: `0` means timed out |
| How a connect ended | `getsockopt(fd, SOL_SOCKET, SO_ERROR, &err, &len)` |
| Closed vs filtered | `ECONNREFUSED` vs no answer (`ETIMEDOUT`) |
| Steady clock | `clock_gettime(CLOCK_MONOTONIC, &ts)` |
| Survive a closed peer | `signal(SIGPIPE, SIG_IGN)` |
| Network to host order | `ntohl`, `ntohs`; the other way `htonl`, `htons` |

## Self-check

**Q1.** After a non-blocking `connect`, `poll` reports the socket writable. Is the port open?

:::answer
Not necessarily. A finished connect makes the socket writable whether it succeeded or was refused. Read `getsockopt(SO_ERROR)`: `0` means open, `ECONNREFUSED` means closed.
:::

**Q2.** Why does a plain blocking `connect` to a firewalled port take about two minutes on Linux?

:::answer
The firewall drops the `SYN` without replying, so the kernel keeps retrying (`tcp_syn_retries`, 6 by default) with a doubling wait between attempts before giving up with `ETIMEDOUT`. A port checker sets its own much shorter timeout with non-blocking sockets and `poll`.
:::

**Q3.** Why does `portcheck` replace non-printable bytes in banners?

:::answer
The banner is chosen by whoever runs the service. Printed raw, control characters and terminal escape sequences could hide lines, fake output, or change the terminal's state. Keeping printable ASCII only, with a length limit, makes the output safe to show and to log.
:::

**Q4.** Why does the IPv6 check look inside `::ffff:a.b.c.d` addresses?

:::answer
They are IPv4 addresses written in IPv6 form, and a dual-stack socket can reach the IPv4 host through them. Checking the IPv4 part gives the right answer for both kinds: `::ffff:192.168.0.1` is private and allowed, `::ffff:8.8.8.8` is public and refused. The unit tests include one of each.
:::
