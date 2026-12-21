---
title: "R7: tripwire, a file integrity monitor"
group: "Part 3: Networked and shipped"
summary: Hash every file in a folder with SHA-256, save a baseline, and report files that were added, removed or changed, using rayon to hash on every core.
status: outline
---
## What this module will cover

- Hashing files in chunks with the **sha2** crate (constant memory for any file size)
- Hex encoding, and why SHA-256 and not a fast non-cryptographic hash
- A baseline as JSON with serde, keyed by relative path
- Comparing two `BTreeMap`s to find added, removed and modified files
- Parallel hashing with **rayon**, and measuring the speed-up
- Exit codes for automation, and storing the baseline somewhere an attacker can't edit it

## Project

**tripwire**: `tripwire init /etc` records a baseline; `tripwire check /etc` reports every added, removed and changed file (with old and new hashes) and exits with code 1 if anything changed. Ignore rules (`*.log`, `cache/`) come from a TOML file.

Like R1–R4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions.
