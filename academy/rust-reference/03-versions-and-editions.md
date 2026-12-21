---
title: Versions, editions and toolchains
group: Start here
summary: How Rust releases work (a new stable every six weeks), what editions are, how rustup manages toolchains, and what recent releases added.
---
## Three ideas

- **Releases.** A new stable Rust comes out **every six weeks** (1.85, 1.86, …). Upgrading is safe: stable Rust promises that code which compiles today keeps compiling. Run `rustup update` now and then.
- **Editions.** Every three years or so, an **edition** (2015, 2018, 2021, **2024**) changes a few rules that would otherwise break old code: new keywords, different defaults. Each crate picks its edition in `Cargo.toml`, and crates of different editions link together without trouble.
- **Toolchains.** `rustup` installs and switches between toolchains: `stable`, `beta`, `nightly`, or a pinned version such as `1.100.0`.

```toml
[package]
name = "seek"
version = "0.1.0"
edition = "2024"        # cargo new writes the latest edition
rust-version = "1.85"   # the oldest compiler you support (MSRV)
```

## rustup commands

| Command | Does |
|---|---|
| `rustup update` | update every installed toolchain |
| `rustup show` | which toolchain is active here, and why |
| `rustc --version` / `cargo --version` | the active versions |
| `rustup toolchain install nightly` | add the nightly toolchain |
| `cargo +nightly build` | use a toolchain for one command |
| `rustup override set 1.85` | pin this folder to a version |
| `rustup component add clippy rustfmt rust-src` | add tools |
| `rustup target add aarch64-apple-darwin` | add a cross-compile target |
| `rustup doc --std` | open the standard library docs offline |

To pin a project for everyone, commit a `rust-toolchain.toml`:

```toml
[toolchain]
channel = "1.100"
components = ["clippy", "rustfmt"]
```

## What the 2024 edition changed

The 2024 edition (Rust 1.85, February 2025) is the current one. The changes you are most likely to notice:

- **let chains** in `if` and `while`: `if let Some(x) = a && x > 3 { … }` (stable from 1.88).
- `gen` is a reserved keyword (for future generators).
- `unsafe extern "C" { … }` blocks: declaring foreign functions now says `unsafe`, and `#[unsafe(no_mangle)]` marks unsafe attributes.
- `impl Trait` in return position captures all lifetimes in scope by default (use `+ use<'a>` to be precise).
- Temporaries in the tail expression of a block are dropped before the block's locals, which removes a class of borrow errors.
- `cargo fmt` uses the 2024 "style edition".

To move a crate up: `cargo fix --edition`, then change `edition` in `Cargo.toml`, then build and test.

## Recent releases

| Version | Date | Highlights |
|---|---|---|
| 1.85 | Feb 2025 | **2024 edition**, async closures (`async \|\| {}`), `#[diagnostic::do_not_recommend]` |
| 1.86 | Apr 2025 | trait upcasting (`&dyn Sub` → `&dyn Super`), `get_disjoint_mut`, `Vec::pop_if` |
| 1.87 | May 2025 | `std::io::pipe`, `Vec::extract_if`, `String::extend_from_within` |
| 1.88 | Jun 2025 | **let chains** (2024 edition), naked functions, `Cell::update`, Cargo cleans its cache automatically |
| 1.89 | Aug 2025 | `File::lock` and friends, `Result::flatten`, explicitly inferred const arguments (`_`) |
| 1.90 | Sep 2025 | LLD is the default linker on x86-64 Linux (faster links), `cargo publish --workspace` |
| 1.91 | Oct 2025 | `strict_*` integer arithmetic (panics on overflow even in release), `Path::file_prefix` |
| 1.92 | Dec 2025 | `RwLockWriteGuard::downgrade`, `Box::new_zeroed` |
| 1.93 | Jan 2026 | `<[T]>::as_array`, `VecDeque::pop_front_if`, `Duration::from_nanos_u128` |
| 1.94 | Mar 2026 | `array_windows`, `LazyLock::get`, Cargo `include` in config, TOML 1.1 in manifests |
| 1.95 | Apr 2026 | **`if let` guards** on match arms: `Some(x) if let Ok(n) = x.parse::<u8>() => …` |
| 1.96 | May 2026 | `assert_matches!`, new `core::range` types |
| 1.97 | Jul 2026 | `bit_width`, `highest_one`, `lowest_one` on integers; `build.warnings` in Cargo config |
| 1.98 | Aug 2026 | `str::substr_range`, `strip_circumfix`, `String::from_utf16le` |
| 1.99 | Oct 2026 | C-variadic function definitions, `Vec::into_parts`, `std::fs::set_times`, a `debug` Cargo profile |
| 1.100 | Nov 2026 | **the never type `!`** usable everywhere, the `Allocator` API, Cargo lints in `[lints.cargo]`, dependency cooldowns |

The full list is in each release's notes on the Rust blog, and in `RELEASES.md` in the rust-lang/rust repository.

> [!TIP]
> You don't need the newest features to learn Rust. Everything in the [Rust tools](/tracks/rust-tools) track works on any Rust from 1.85 with the 2024 edition.
