---
title: "C6: portcheck, a TCP port checker"
group: "Part 3: Systems programming"
summary: Build a TCP port checker for your own hosts, and learn sockets, getaddrinfo, non-blocking connects with timeouts, poll and checking many ports at once.
status: outline
---
## What this module will cover

- Sockets: `socket`, `connect`, `close`, and what a TCP handshake looks like from C
- `getaddrinfo` for names and addresses, IPv4 and IPv6 alike, and `freeaddrinfo`
- Non-blocking sockets with `fcntl(O_NONBLOCK)`, and timeouts with `poll`
- Checking many ports at once with one `poll` call instead of threads
- Telling open, closed (connection refused) and filtered (timeout) ports apart with `getsockopt(SO_ERROR)`
- Reading a service banner (SSH and SMTP announce themselves)
- `SIGPIPE`, and why network tools set it to ignored

## Project

**portcheck**: `portcheck host 22,80,443,8000-8100` checks the ports with a per-port timeout and a limit on connections in flight, prints open ports with banners where the service sends one, and exits non-zero if an expected port is closed. Only scan hosts you own or have written permission to test.

Like C1–C4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions. The Rust track's R5 builds the same tool with threads, for comparison.
