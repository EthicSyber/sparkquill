---
title: "CX10: hashhunt, find duplicate files"
group: "Part 3: Files, threads and strangers"
summary: Search a whole disk with many threads, and learn jthread, mutexes, atomics, stopping cleanly and ThreadSanitizer.
status: outline
---
## What this module will cover

- `std::jthread` and `std::stop_token`: threads that end when you ask them to
- `std::mutex` with `std::scoped_lock`, condition variables, and a queue with a limit
- `std::atomic`, and when it isn't enough
- **ThreadSanitizer**, which finds two threads using one value at the same time
- Walking folders with `std::filesystem`: links, loops, and files that vanish while you look
- **What goes wrong first:** a counter that gives a different total each time

## Project

**hashhunt**: finds files with the same contents, compares them byte by byte before it calls them equal, and never deletes anything by itself.

Like CX0–CX4, the full module will include a careless version to break, the build step by step, practice with hidden solutions, the project with its tests, a quick-reference table and a self-check.
