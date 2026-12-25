---
title: "CX7: emberconf, settings that survive anything"
group: "Part 2: Types you can trust"
summary: Read and save a settings file without ever losing it, and learn exceptions, std::expected and what a function promises when it fails.
status: outline
---
## What this module will cover

- Exceptions: `throw`, `try`, `catch`, and what happens to objects on the way out
- `std::expected`, for errors that are a normal part of the job, and when to use which
- The promises a function can make: nothing leaks, nothing changes, or it can't fail (`noexcept`)
- Saving in one step: write a new file, flush it, and rename it
- Tests that make every step fail once
- **What goes wrong first:** a crash in the middle of saving, and the settings are gone

## Project

**emberconf**: a settings library and a tool, `emberconf get|set FILE KEY [VALUE]`, that tells you the line and the reason when a file is wrong, and never leaves half a file behind.

Like CX0–CX4, the full module will include a careless version to break, the build step by step, practice with hidden solutions, the project with its tests, a quick-reference table and a self-check.
