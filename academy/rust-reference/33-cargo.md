---
title: Cargo
group: Standard library and tools
summary: Every everyday Cargo command, Cargo.toml in detail (dependencies, features, profiles, lints), version requirements, and useful Cargo add-ons.
---
## Everyday commands

| Command | Does |
|---|---|
| `cargo new name` / `cargo new --lib name` | a new binary / library package, with a git repository |
| `cargo init` | turn the current folder into a package |
| `cargo check` | type-check without building (fastest feedback) |
| `cargo build` / `cargo build --release` | build into `target/debug` / `target/release` |
| `cargo run -- args` | build and run; arguments after `--` go to your program |
| `cargo run --bin name` / `--example name` | run another binary / an example |
| `cargo test` | run every test |
| `cargo add serde -F derive` | add a dependency (with a feature) |
| `cargo add --dev tempfile` | add a test-only dependency |
| `cargo remove serde` | remove one |
| `cargo update` / `cargo update -p serde` | move to the newest compatible versions |
| `cargo tree` / `cargo tree -i serde` | the dependency tree / who pulls in serde |
| `cargo doc --open` | build and open docs for your crate and every dependency |
| `cargo fmt` / `cargo clippy` | format / lint (see [Clippy and rustfmt](/rust-reference/clippy-rustfmt-and-docs)) |
| `cargo install ripgrep` | install a tool from crates.io into `~/.cargo/bin` |
| `cargo clean` | delete `target/` |
| `cargo publish` | upload to crates.io (see [publishing](/rust-reference/how-to-publish-a-crate)) |

## Cargo.toml

```toml
[package]
name = "seek"
version = "0.3.1"
edition = "2024"
rust-version = "1.85"
description = "Find text in files, fast"
license = "MIT"
repository = "https://github.com/you/seek"
readme = "README.md"
keywords = ["search", "grep", "cli"]
categories = ["command-line-utilities"]

[dependencies]
anyhow = "1"
clap = { version = "4", features = ["derive"] }
regex = "1"
serde = { version = "1", features = ["derive"], optional = true }

[dev-dependencies]
tempfile = "3"

[features]
default = []
json = ["dep:serde"]        # cargo build --features json

[profile.release]
lto = true                  # smaller, faster binary; slower build
codegen-units = 1
strip = true                # remove symbols

[lints.rust]
unsafe_code = "forbid"

[lints.clippy]
pedantic = { level = "warn", priority = -1 }
```

## Version requirements

Cargo uses semantic versioning. A plain `"1.2.3"` means `^1.2.3`: any version that is compatible.

| Requirement | Allows |
|---|---|
| `"1.2.3"` or `"^1.2.3"` | `>=1.2.3, <2.0.0` |
| `"0.13.5"` | `>=0.13.5, <0.14.0` (for 0.x, the minor number is the breaking one) |
| `"1"` | any 1.x |
| `"~1.2.3"` | `>=1.2.3, <1.3.0` |
| `"=1.2.3"` | exactly that version |
| `{ path = "../core" }` | a local crate |
| `{ git = "https://github.com/…", tag = "v1.0" }` | a git repository |

`Cargo.lock` records the exact versions picked. **Commit it** for programs so every build uses the same versions; libraries may commit it too (crates.io ignores it for dependents).

## Profiles

| Profile | Used by | Defaults |
|---|---|---|
| `dev` | `cargo build`, `run`, `test` | no optimisation, debug info, overflow checks |
| `release` | `--release` | `opt-level = 3`, no debug assertions |

```toml
[profile.dev.package."*"]
opt-level = 2   # optimise dependencies even in debug builds: big speed-up for image or crypto crates
```

## Folders Cargo knows about

```text
Cargo.toml
Cargo.lock
src/main.rs          the default binary
src/lib.rs           the library
src/bin/*.rs         extra binaries
examples/*.rs        cargo run --example name
tests/*.rs           integration tests
benches/*.rs         benchmarks
build.rs             a build script, run before compiling (C code, code generation)
target/              build output: add to .gitignore (cargo new does)
```

## Handy add-ons

| Tool | Install | Does |
|---|---|---|
| cargo-edit | built in now | `cargo add` / `cargo remove` are part of Cargo |
| cargo-watch / bacon | `cargo install bacon` | re-run check or tests when files change |
| cargo-nextest | `cargo install cargo-nextest` | faster tests, clearer output |
| cargo-audit | `cargo install cargo-audit` | check dependencies against the RustSec advisory database |
| cargo-deny | `cargo install cargo-deny` | licence, duplicate and advisory policies |
| cargo-outdated | `cargo install cargo-outdated` | list dependencies with newer major versions |
| cargo-expand | `cargo install cargo-expand` | show code after macro expansion |
| cargo-dist | `cargo install cargo-dist` | build release binaries and installers in CI |
| cargo-binstall | see its README | install prebuilt binaries instead of compiling |
