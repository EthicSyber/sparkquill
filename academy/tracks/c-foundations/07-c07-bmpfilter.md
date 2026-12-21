---
title: "C7: bmpfilter, an image filter"
group: "Part 3: Systems programming"
summary: Read and write BMP image files byte by byte, apply filters, and learn binary file formats, endianness, why you parse bytes instead of casting structs, and how to fuzz a parser.
status: outline
---
## What this module will cover

- How a binary file format is laid out: headers, offsets and pixel data
- Little-endian versus big-endian, and reading integers byte by byte so the code works on any CPU
- Why `fread` into a `struct` breaks (padding, alignment, endianness), and the safe alternative
- Validating every size and offset from the file before using it, the bug class behind many image-library CVEs
- Filters: greyscale, invert, brightness, a box blur with edge handling
- Writing a valid file back, with row padding to 4 bytes
- Fuzzing the header parser with libFuzzer and ASan until it survives millions of inputs

## Project

**bmpfilter**: `bmpfilter -f grey,blur in.bmp out.bmp` reads 24-bit and 32-bit uncompressed BMPs, applies filters in order, and rejects every malformed file with a clear message instead of crashing, as proven by a fuzzing run.

Like C1–C4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions. See [bit manipulation](/c-reference/bit-manipulation) and [secure C](/c-reference/secure-c) in the meantime.
