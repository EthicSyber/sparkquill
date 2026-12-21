---
title: "C8: an arena allocator"
group: "Part 4: Memory and shipping"
summary: Write your own memory allocator, an arena that frees everything at once, and learn alignment, how malloc works, memory layout, and how to benchmark C code.
status: outline
---
## What this module will cover

- What `malloc` and `free` do underneath, and what they cost
- Arenas (region allocators): allocate by moving a pointer, free everything in one call
- Alignment: `alignof`, `max_align_t`, and rounding an address up safely
- Growing an arena in blocks, and handing out memory that never moves
- Telling ASan about your allocator with its poisoning interface, so it still finds overflows
- Benchmarking with `clock_gettime`, and why `-O2` results can surprise you
- Using the arena in the C4 log parser to drop most `malloc` calls

## Project

**arena**: a small library (`arena.h` / `arena.c`) with `arena_alloc`, `arena_strdup`, `arena_reset` and `arena_free`, tested under ASan, plus a benchmark that compares it with `malloc` for many small allocations.

Like C1–C4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions. [Dynamic memory](/c-reference/dynamic-memory) has the background.
