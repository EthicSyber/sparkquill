---
title: "C9: Ship it"
group: "Part 4: Memory and shipping"
summary: Turn your tools into a project others can build and trust, with CMake, CI on Linux and macOS, warnings as errors, hardening flags, fuzzing in CI, a man page and tagged releases.
status: outline
---
## What this module will cover

- One CMake project for all your tools and the `strbuf` library, with `ctest`
- `compile_commands.json`, clangd, `clang-tidy` and `clang-format` in the workflow
- GitHub Actions: GCC and Clang on Linux, Clang on macOS, sanitizer and Valgrind jobs
- Release builds with hardening flags, checked with `checksec`
- A short fuzzing job in CI for every parser
- A man page, `make install` with `PREFIX`, and versioned release archives on GitHub

## Project

**Your C toolbox**: `hexview`, `wordfreq`, `logwatch`, `minish` and `portcheck` in one repository that builds with one command on Linux and macOS, runs every test under sanitizers in CI, and publishes release binaries when you push a version tag.

Like C1–C4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions. [Build tools](/c-reference/build-tools) and [testing C code](/c-reference/how-to-test-c-code) cover the basics now.
