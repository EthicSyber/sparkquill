---
title: "R9: Ship it"
group: "Part 3: Networked and shipped"
summary: Turn seek into a polished, published tool, with docs, a README, CI on three operating systems, release binaries, and publishing to crates.io.
status: outline
---
## What this module will cover

- Doc comments, examples that run as tests, and `cargo doc`
- Clippy lints in `Cargo.toml`, `cargo fmt --check`, and `cargo audit` in CI
- A GitHub Actions matrix (Linux, macOS, Windows) with caching
- Release builds: profiles, `strip`, static Linux binaries with musl, Apple Silicon and Windows
- Attaching binaries to a GitHub release when you push a tag
- Publishing to crates.io with trusted publishing, and semantic versioning

## Project

**ship seek**: take R4's `seek`, add docs and a README, set up CI and a tag-triggered release that builds binaries for three platforms and publishes the crate, so anyone can `cargo install seek-tool` or download a binary.

Like R1–R4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions.
