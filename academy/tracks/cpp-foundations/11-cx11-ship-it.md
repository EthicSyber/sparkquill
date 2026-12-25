---
title: "CX11: Ship it"
group: "Part 3: Files, threads and strangers"
summary: Turn your tools into a project other people can build and trust, with CMake, static analysis, hardening, CI and signed releases.
status: outline
---
## What this module will cover

- CMake with targets and presets: one for work, one for release, one for each sanitizer
- `clang-tidy` and the C++ Core Guidelines, and which of their rules match your habits
- Hardening flags one by one, and how to check that a finished program really has them
- Libraries from others: fixed versions, checksums, and what to do when one has a hole
- CI on Linux and macOS, fuzzing in CI, and releases that people can verify
- What C++26 changes: a checked standard library, contracts, and values that nobody set
- **What goes wrong first:** a release built without any of the protections you tested with

## Project

**cpp-toolbox**: all your tools in one repository, built, tested, checked and released by a machine.

Like CX0–CX4, the full module will include a careless version to break, the build step by step, practice with hidden solutions, the project with its tests, a quick-reference table and a self-check.
