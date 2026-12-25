---
title: "CX9: pngpeek, look inside a picture"
group: "Part 3: Files, threads and strangers"
summary: Read a binary file that may be lying to you, and learn std::span, byte order, checked arithmetic and fuzzing.
status: outline
---
## What this module will cover

- Bytes, `std::byte` and `std::span`: a pointer that knows its size
- Byte order, and reading numbers from bytes without undefined behavior
- Sizes from a file: check them against what's really there, without overflow
- **Fuzzing**: a program that invents millions of broken files, with libFuzzer
- Hidden data in pictures: text chunks, and bytes after the end
- **What goes wrong first:** a picture of 30 bytes that asks for 4 gigabytes of memory

## Project

**pngpeek**: lists the parts of a PNG file, checks their checksums, and reports what doesn't belong there.

Like CX0–CX4, the full module will include a careless version to break, the build step by step, practice with hidden solutions, the project with its tests, a quick-reference table and a self-check.
