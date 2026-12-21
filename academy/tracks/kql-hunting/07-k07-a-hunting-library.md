---
title: "K7: A hunting library"
group: "Part 4: Detection engineering"
summary: Stop copying the same filters between queries - stored functions with parameters and defaults, parser functions that give every source the same column names, a shared watchlist of trusted addresses, and keeping the library in version control.
status: outline
---
## What this module will cover

- `.create-or-alter function` with parameters, defaults, folders and docstrings
- parser functions in the style of Sentinel's ASIM: one schema over many tables
- watchlists and `datatable` lookups for trusted addresses and known admins
- `materialize()` and `toscalar()` inside functions
- a folder of `.kql` function files deployed with a script, and tests that call each one

## Project

**k7-library**: a set of stored functions (`FailedSignins()`, `SshEvents()`, `ProcessTree()`, `Beacons()`) with a deploy script for the emulator and the free cluster, and `check.sh` tests that call them.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
