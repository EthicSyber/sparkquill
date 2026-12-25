---
title: "CX5: gatelist, a list of who may come in"
group: "Part 2: Types you can trust"
summary: Build an allow list for network addresses, and learn to write classes whose objects can't exist in a wrong state.
status: outline
---
## What this module will cover

- `class`, `private` and `public`, and what an **invariant** is: a promise that an object keeps for its whole life
- Constructors that refuse bad values, and factory functions that return `std::optional`
- `const` member functions, `enum class`, and comparing with `<=>`
- Operators where they help, and `explicit` where a silent conversion would hurt
- **What goes wrong first:** an address range that means "everyone" because one number was missing

## Project

**gatelist**: `gatelist rules.txt 192.0.2.10` answers whether an address may come in, and which rule decided. Anything it doesn't understand is refused, never let through.

Like CX0–CX4, the full module will include a careless version to break, the build step by step, practice with hidden solutions, the project with its tests, a quick-reference table and a self-check.
