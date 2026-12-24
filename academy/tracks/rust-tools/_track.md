---
title: "Rust tools: build fast, safe software"
summary: Learn Rust by building command-line tools you will actually use, from a word counter to a log analyzer and a grep of your own, with ownership, errors, traits and testing explained along the way.
project: 12 useful tools → your own Rust toolbox
school: Rust
order: 30
decks: [rust]
quiz: rust-tools-quiz
labs: [rust-evcxr-basics, rust-cargo-workflow]
tags: [rust]
---
## How this track works

This track teaches Rust **tool by tool**. Every module builds one complete program and introduces the parts of Rust that program needs. When a module uses something new, it links to the [Rust reference](/rust-reference/glossary) so you can read the details there and come back.

Every module has:

- **What you'll build** and **what you'll learn**
- the build, step by step, with hints and pitfalls
- practice tasks with hidden solutions
- the full project solution, with tests, formatted with `cargo fmt` and clean under `cargo clippy`
- stretch goals, a quick-reference table and a self-check

> [!TIP]
> No other programming language is assumed: R0 starts from installing Rust. The one idea to get early is [ownership](/rust-reference/ownership-and-borrowing); this track practises it in every module.

## The path

| Module | Project | You'll learn |
|---|---|---|
| R0 | Set up your workshop | rustup, Cargo, VS Code with rust-analyzer, check, run, test, fmt, clippy |
| R1 | `tally`, a word counter | ownership, `String` and `&str`, structs, traits, reading files and stdin |
| R2 | `todo`, a task list | enums, `match`, clap subcommands, serde and JSON, thiserror and anyhow |
| R3 | `authscan`, a login attack detector | regex, `HashMap`, time windows, traits, sorting, reports |
| R4 | `seek`, your own grep | walkdir, regex options, colour on terminals, exit codes, CLI tests |
| R5 | `portprobe`, a TCP port checker | threads, channels, timeouts, `std::net` |
| R6 | `uptime`, a website checker | async with tokio, reqwest, concurrency limits |
| R7 | `tripwire`, a file integrity monitor | SHA-256 hashing, rayon, baselines in JSON |
| R8 | A notes API | axum, SQLite, shared state, integration tests |
| R9 | Ship it | docs, CI, cross-compiled binaries, publishing to crates.io |
| R10 | `tagwire`, a decoder for untrusted bytes | code that never panics, strict types, Clippy lints, tracing, proptest, fuzzing |
| R11 | `kiln`, a store that survives a crash | append-only files, checksums, `sync_data`, compaction, file locks, crash tests |

All twelve modules are written, from setup to a released tool, one that strangers can't knock over, and a small database.

## Related

- [Rust reference](/rust-reference/glossary): terms, syntax, the standard library and crates
- The **Rust** quiz deck and the Rust code labs, linked on each module
