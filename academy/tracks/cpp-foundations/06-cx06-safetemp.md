---
title: "CX6: safetemp, files that clean up after themselves"
group: "Part 2: Types you can trust"
summary: Write types that own a file or a folder and always give it back, and learn RAII, moving, smart pointers and the rule of zero.
status: outline
---
## What this module will cover

- **RAII**: what a constructor takes, the destructor gives back, on every way out of a function
- Copying and moving, `std::unique_ptr` and `std::shared_ptr`, and who owns what
- The rule of zero and the rule of five
- Creating a file that nobody else can open or swap (`O_EXCL`, permissions, `mkstemp`)
- **What goes wrong first:** a file closed twice, and a temporary file whose name an attacker guessed

## Project

**safetemp**: a small library for temporary files and folders that are private, and that disappear even when the program fails, and a tool that uses it.

Like CX0–CX4, the full module will include a careless version to break, the build step by step, practice with hidden solutions, the project with its tests, a quick-reference table and a self-check.
