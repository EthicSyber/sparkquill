---
title: "R5: portprobe, a TCP port checker"
group: "Part 2: Real-world tools"
summary: Check which TCP ports are open on your own machines, using threads, channels and connection timeouts from std::net.
status: outline
---
## What this module will cover

- `std::net`: `SocketAddr`, `TcpStream::connect_timeout`, `ToSocketAddrs` for host names
- Parsing port lists and ranges (`22,80,8000-8100`) into a `Vec<u16>`, with good errors
- A fixed pool of worker threads fed by a channel, and results sent back on another
- `thread::scope`, `Arc` and `mpsc`, and why the program can't have a data race
- Timeouts, and telling "closed" (refused) apart from "filtered" (no answer)
- Sorting and printing results, with well-known service names

## Project

**portprobe**: `portprobe 192.168.1.10 --ports 1-1024 --workers 64 --timeout 300ms` lists the open ports and their likely services. A safety check refuses targets outside private and loopback ranges unless `--i-own-this` is given, because scanning machines you don't own can be illegal.

Like R1–R4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions.
