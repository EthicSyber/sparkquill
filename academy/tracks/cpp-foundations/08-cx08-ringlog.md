---
title: "CX8: ringlog, the last thousand events"
group: "Part 2: Types you can trust"
summary: Write a container of your own that works for any type, and learn templates, concepts, iterators and ranges.
status: outline
---
## What this module will cover

- Function and class templates, and why they live in headers
- **Concepts**: saying what a type must be able to do, and getting an error a person can read
- Iterators, so that `for` loops and the standard algorithms work with your type
- Ranges and views: `filter`, `transform`, `take`
- `constexpr` and `static_assert`: tests that run while you compile
- **What goes wrong first:** an index that wraps the wrong way, and an iterator that outlives its container

## Project

**ringlog**: a ring buffer with a fixed size that never grows, whatever is thrown at it, and `ringlog -n 1000 'error'`, which shows what happened just before a matching line.

Like CX0–CX4, the full module will include a careless version to break, the build step by step, practice with hidden solutions, the project with its tests, a quick-reference table and a self-check.
