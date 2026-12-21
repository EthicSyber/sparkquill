---
title: "R9: Ship it"
group: "Part 3: Networked and shipped"
summary: Turn R4's seek into a tool anyone can install, with doc comments and doc tests, lints in Cargo.toml, a release profile, CI on Linux, macOS and Windows, a minimum Rust version, a security audit, release binaries for five platforms, and publishing to crates.io with trusted publishing.
labs: [rust-cargo-workflow]
---
## What you'll build

You'll take `seek` from [R4](/tracks/rust-tools/r04-seek) and do everything that turns a working program into a project other people can trust and install:

```text
$ cargo install seek-tool
$ seek --version
seek 1.0.0
```

```text
.github/workflows/ci.yml        fmt, Clippy, tests and docs on Linux, macOS and Windows; MSRV; audit
.github/workflows/release.yml   on a version tag: binaries for 5 platforms, a GitHub release, crates.io
Cargo.toml                      metadata, lints, release profile
README.md  CHANGELOG.md  LICENSE
```

Push a tag such as `v1.0.0` and, ten minutes later, there's a GitHub release with binaries for Linux (x86-64 and ARM), macOS (Apple Silicon and Intel) and Windows, a `SHA256SUMS` file, and the crate on crates.io. Nothing is uploaded from your laptop, and no long-lived token is stored anywhere.

## What you'll learn

- Doc comments, examples that run as tests, and `cargo doc`
- Package metadata for crates.io, and choosing a crate name
- Lints in `Cargo.toml` (`missing_docs`, Clippy's `pedantic` group) and fixing what they find
- A release profile: LTO, `codegen-units`, `strip`, `panic = "abort"`
- CI with GitHub Actions: a three-OS matrix, caching, warnings as errors
- A minimum supported Rust version (MSRV), and `cargo audit`
- A tag-triggered release that builds, packages, checksums and publishes
- Semantic versioning: what makes a change major, minor or patch

## Step 1: documentation that's tested

`///` comments document the item below them; `//!` at the top of `lib.rs` documents the crate itself. Code blocks inside them are **compiled and run** by `cargo test`, so examples can't go stale:

```rust
// src/lib.rs (excerpt)
//! seek: search files for a pattern, like a small grep.
//!
//! The `seek` command is built on this library, and you can use it too:
//!
//! ```
//! use seek::{PatternOptions, build_regex, search};
//!
//! let re = build_regex("todo", &PatternOptions { ignore_case: true, ..Default::default() })?;
//! let hits = search("fix bugs\nTODO: tests\n".as_bytes(), &re)?;
//! assert_eq!(hits[0].line_no, 2);
//! assert_eq!(hits[0].text, "TODO: tests");
//! # Ok::<(), Box<dyn std::error::Error>>(())
//! ```
```

A line starting with `# ` runs but is hidden in the rendered docs; here it lets the example use `?`. Functions that return `Result` get an `# Errors` section saying when they fail:

```rust
// src/lib.rs (excerpt)
/// Builds the regex for `pattern` with the given options.
///
/// ```
/// use seek::{PatternOptions, build_regex};
///
/// let re = build_regex("a.b", &PatternOptions { fixed: true, ..Default::default() }).unwrap();
/// assert!(re.is_match("x a.b y"));
/// assert!(!re.is_match("axb"));
/// ```
///
/// # Errors
///
/// Returns the regex crate's error when `pattern` is not a valid regular expression,
/// such as `(` with no closing bracket.
pub fn build_regex(pattern: &str, opts: &PatternOptions) -> Result<Regex, regex::Error> {
```

```bash
cargo test                                  # unit, integration and doc tests
cargo doc --no-deps --open                  # the HTML docs docs.rs will build
```

When you publish, docs.rs builds these docs for every version automatically.

## Step 2: Cargo.toml for the world

```toml
[package]
name = "seek-tool"                 # "seek" is taken on crates.io; the command is still `seek`
version = "1.0.0"
edition = "2024"
rust-version = "1.85"              # the oldest Rust that builds it (edition 2024 needs 1.85)
description = "Search files for a pattern: a small, fast grep with colour and smart defaults"
license = "MIT"
repository = "https://github.com/YOUR-NAME/seek"
readme = "README.md"
keywords = ["grep", "search", "cli", "regex"]
categories = ["command-line-utilities", "text-processing"]
exclude = [".github/", "tests/fixtures/"]

[lib]
name = "seek"                      # `use seek::...` in code and tests

[[bin]]
name = "seek"
path = "src/main.rs"
```

Crate names on crates.io are first come, first served, and `seek` was taken long ago. Publishing as `seek-tool` while keeping the library and binary named `seek` means users still type `seek`. Check a name before you fall in love with it: `cargo search seek` or the crates.io website. clap's `#[command(version)]` uses the **package** name, so the binary sets `#[command(name = "seek", version, about)]` to print `seek 1.0.0`.

`description`, `license` and either `repository` or `documentation` are required to publish. Up to five `keywords` and a few `categories` (from crates.io's fixed list) help people find it. `cargo package --list` shows exactly which files will be uploaded.

## Step 3: lints in Cargo.toml

Lints in `Cargo.toml` apply to everyone who builds the project, in every editor and in CI:

```toml
[lints.rust]
unsafe_code = "forbid"
missing_docs = "warn"

[lints.clippy]
pedantic = { level = "warn", priority = -1 }
module_name_repetitions = "allow"
must_use_candidate = "allow"
```

Clippy's `pedantic` group is strict and occasionally wrong for a project, so it's switched on as a group (`priority = -1` lets the individual lines below override it) and two noisy lints are allowed. On `seek` it found 16 things:

| Lint | Found | Fix |
|---|---|---|
| `missing_docs` | undocumented struct fields, a function and the crate | add `///` and `//!` comments |
| `missing_errors_doc` | four functions returning `Result` with no `# Errors` section | add the sections |
| `needless_pass_by_value` | a test helper taking `PatternOptions` by value | take `&PatternOptions` |
| `struct_excessive_bools` | the clap `Args` struct has six `bool`s | allowed on that struct: each is an independent flag |

Allowing a lint on one item, with a comment saying why, is fine: `#[allow(clippy::struct_excessive_bools)] // each bool is an independent command-line flag`. Allowing it for the whole crate hides the next real case.

## Step 4: a release profile

```toml
[profile.release]
lto = true              # optimise across crates: smaller, faster binary
codegen-units = 1       # slower build, better code
strip = true            # drop debug symbols from the binary
panic = "abort"         # no unwinding machinery; a panic ends the program
```

On Linux x86-64 this took `seek` from 3,552,632 bytes to 2,113,496 (about 40% smaller), at the cost of a slower release build. `panic = "abort"` is fine for a command-line tool; don't use it in a library others build, where the profile is theirs to choose anyway (profiles only apply to the top-level project).

## Step 5: CI on every push

```yaml
# .github/workflows/ci.yml
name: CI
on:
  push:
    branches: [main]
  pull_request:

env:
  CARGO_TERM_COLOR: always
  RUSTFLAGS: -D warnings          # any compiler warning fails the build

jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, macos-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
        with:
          components: clippy, rustfmt
      - uses: Swatinem/rust-cache@v2
      - run: cargo fmt --check
      - run: cargo clippy --all-targets --locked
      - run: cargo test --locked
      - run: cargo doc --no-deps --locked
        env:
          RUSTDOCFLAGS: -D warnings

  msrv:                            # the oldest Rust we promise in Cargo.toml still builds it
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@1.85
      - run: cargo build --locked

  audit:                           # known vulnerabilities in dependencies (RustSec database)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
      - run: cargo install cargo-audit --locked
      - run: cargo audit
```

Choices worth copying:

- **Three operating systems.** Paths, line endings and terminal behaviour differ; tests that pass on your Mac can fail on Windows. `fail-fast: false` shows every failing OS, not just the first.
- **`RUSTFLAGS: -D warnings`** in CI only: a new warning fails the build, but you aren't blocked locally while experimenting.
- **`--locked`** builds with exactly the versions in `Cargo.lock`; commit the lock file for binaries.
- **MSRV job.** `rust-version = "1.85"` is a promise; the job builds with 1.85 so a newer feature can't sneak in. (`seek` builds on 1.85.1 with its current dependencies.)
- **`cargo audit`** checks `Cargo.lock` against the RustSec advisory database. For `seek` it loaded 1,667 advisories, scanned 60 crates and found nothing.
- **`Swatinem/rust-cache`** caches compiled dependencies between runs.

## Step 6: release on a tag

```yaml
# .github/workflows/release.yml
name: Release
on:
  push:
    tags: ["v*.*.*"]

jobs:
  build:
    strategy:
      matrix:
        include:
          - { os: ubuntu-latest,  target: x86_64-unknown-linux-musl, ext: "" }
          - { os: ubuntu-24.04-arm, target: aarch64-unknown-linux-musl, ext: "" }
          - { os: macos-latest,   target: aarch64-apple-darwin,      ext: "" }
          - { os: macos-15-intel, target: x86_64-apple-darwin,       ext: "" }
          - { os: windows-latest, target: x86_64-pc-windows-msvc,    ext: ".exe" }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
        with:
          targets: ${{ matrix.target }}
      - run: cargo test --locked
      - run: cargo build --release --locked --target ${{ matrix.target }}
      - name: Package
        shell: bash
        run: |
          name="seek-${GITHUB_REF_NAME}-${{ matrix.target }}"
          mkdir "$name"
          cp "target/${{ matrix.target }}/release/seek${{ matrix.ext }}" README.md LICENSE "$name/"
          if [ "${{ runner.os }}" = "Windows" ]; then
            7z a "$name.zip" "$name" > /dev/null
            echo "ASSET=$name.zip" >> "$GITHUB_ENV"
          else
            tar czf "$name.tar.gz" "$name"
            echo "ASSET=$name.tar.gz" >> "$GITHUB_ENV"
          fi
      - uses: actions/upload-artifact@v7
        with:
          name: ${{ matrix.target }}
          path: ${{ env.ASSET }}

  release:                         # one job creates the release, after every build passed
    needs: build
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - uses: actions/download-artifact@v8
        with:
          path: dist
          merge-multiple: true
      - name: Checksums and release
        run: |
          cd dist
          sha256sum * > SHA256SUMS
          gh release create "$GITHUB_REF_NAME" --repo "$GITHUB_REPOSITORY" --generate-notes ./*
        env:
          GH_TOKEN: ${{ github.token }}

  publish:                         # crates.io, with trusted publishing: no token stored anywhere
    needs: release
    runs-on: ubuntu-latest
    environment: crates-io
    permissions:
      id-token: write
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
      - uses: rust-lang/crates-io-auth-action@v1
        id: auth
      - run: cargo publish --locked
        env:
          CARGO_REGISTRY_TOKEN: ${{ steps.auth.outputs.token }}
```

Three jobs, each needing the one before:

1. **build** runs on five runners, one per target. Each runs the tests, builds a release binary and packages it with the README and licence (`.tar.gz`, or `.zip` on Windows), then uploads it as a workflow artifact. Native runners (including GitHub's ARM Linux and Intel Mac runners) mean no cross-compiling tricks; the Linux builds use **musl**, so they're fully static and run on any distribution (see [cross-compile and release](/rust-reference/how-to-cross-compile-and-release)).
2. **release** waits for every build, downloads all the archives, writes `SHA256SUMS`, and creates the GitHub release with generated notes. Doing this once, in one job, avoids five jobs racing to create the same release.
3. **publish** runs `cargo publish` with **trusted publishing**: crates.io trusts tokens that GitHub issues to this repository's `release.yml` in the `crates-io` environment, and `crates-io-auth-action` exchanges one for a crates.io token that expires in minutes. No secret to leak or rotate. Set it up once under the crate's **Settings → Trusted Publishing** after a first manual `cargo publish`; [publish a crate](/rust-reference/how-to-publish-a-crate) has the details.

Before tagging, check locally:

```bash
cargo publish --dry-run           # package, build the package from scratch, stop before uploading
cargo package --list              # exactly what will be uploaded
cargo build --release --target x86_64-unknown-linux-musl
file target/x86_64-unknown-linux-musl/release/seek       # "static-pie linked"
```

Then release:

```bash
# bump version in Cargo.toml, add a CHANGELOG entry, commit
git tag v1.0.0
git push origin main v1.0.0
```

## Step 7: versions that mean something

Crates use **semantic versioning**, and Cargo relies on it: a dependency of `seek-tool = "1.0"` accepts any `1.x.y`.

| Change | Bump | Examples for seek |
|---|---|---|
| Breaks existing users | **major** (`2.0.0`) | rename a flag, change the output format scripts parse, remove a public function |
| Adds something, breaks nothing | **minor** (`1.1.0`) | a new `--max-depth` flag, a new public function |
| Fixes a bug, adds nothing | **patch** (`1.0.1`) | a crash on empty files, a wrong exit code |

For a command-line tool the "API" includes flags, output that scripts read, and exit codes. Before 1.0, Cargo treats `0.x` minor bumps as breaking, which is the conventional place to experiment. `cargo semver-checks` can verify a library's public API didn't break by accident.

## Practice

**1.** A doc example in `search`'s comment uses `?`, and `cargo test` fails with "the `?` operator can only be used in a function that returns `Result` or `Option`". Why, and what's the fix?

:::answer
Each doc example is wrapped in a `fn main()` that returns `()`, so `?` has nowhere to send the error. End the example with a hidden line `# Ok::<(), Box<dyn std::error::Error>>(())`: rustdoc then makes `main` return that type.
:::

**2.** Add a `--max-depth N` flag to `seek`. Which version number does the next release get?

:::hint
walkdir's builder has `.max_depth(n)`; pass an `Option<usize>` through `WalkOptions`. It adds a feature without breaking anything.
:::

:::answer
A minor bump: `1.1.0`. Existing commands and output behave exactly as before.
:::

**3.** Why build release binaries on five native runners instead of cross-compiling everything on one Linux machine?

:::answer
Cross-compiling to macOS and Windows from Linux needs their SDKs and linkers, which is fiddly (and Apple's licence restricts the macOS SDK to Apple hardware). Native runners build each target with its normal toolchain, and can also **run the tests** on that platform before building the release, which cross-compiling can't.
:::

## Project solution

> [!PROJECT]
> Ship `seek`:
> 1. every public item and the crate have doc comments, with at least two doc tests and `# Errors` sections; `cargo doc` builds with no warnings;
> 2. `Cargo.toml` has the metadata crates.io needs, lints (`missing_docs`, Clippy `pedantic`), an MSRV and a release profile, and `cargo publish --dry-run` succeeds;
> 3. CI checks formatting, Clippy, tests and docs on Linux, macOS and Windows, builds with the MSRV, and runs `cargo audit`;
> 4. pushing a `v*.*.*` tag builds and packages binaries for five targets, creates one GitHub release with checksums, and publishes to crates.io with trusted publishing;
> 5. the project has a README with install instructions, a CHANGELOG and a LICENSE.

:::hint
Do the lints first: fixing them is mostly writing docs. Run each CI command locally (`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test`, `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`) before pushing the workflow.
:::

:::solution Project solution
`Cargo.toml`:

```toml
[package]
name = "seek-tool"                 # "seek" is taken on crates.io; the command is still `seek`
version = "1.0.0"
edition = "2024"
rust-version = "1.85"              # the oldest Rust that builds it (edition 2024 needs 1.85)
description = "Search files for a pattern: a small, fast grep with colour and smart defaults"
license = "MIT"
repository = "https://github.com/YOUR-NAME/seek"
readme = "README.md"
keywords = ["grep", "search", "cli", "regex"]
categories = ["command-line-utilities", "text-processing"]
exclude = [".github/", "tests/fixtures/"]

[lib]
name = "seek"                      # `use seek::...` in code and tests

[[bin]]
name = "seek"
path = "src/main.rs"

[dependencies]
clap = { version = "4.6.10", features = ["derive"] }
regex = "1.13.2"
walkdir = "3.1.1"

[dev-dependencies]
assert_cmd = "2.2.2"
predicates = "3.1.4"
tempfile = "3.27.0"

[lints.rust]
unsafe_code = "forbid"
missing_docs = "warn"

[lints.clippy]
pedantic = { level = "warn", priority = -1 }
module_name_repetitions = "allow"
must_use_candidate = "allow"

[profile.release]
lto = true              # optimise across crates: smaller, faster binary
codegen-units = 1       # slower build, better code
strip = true            # drop debug symbols from the binary
panic = "abort"         # no unwinding machinery; a panic ends the program
```

The workflows are in steps 5 and 6. `README.md` has four short parts: one sentence on what `seek` does, a terminal example, a bullet list of features (recursive, skips hidden and build folders, regex or fixed text, colour only on terminals, grep exit codes), and how to install (`cargo install seek-tool`, or a binary from the releases page), ending with the licence.

The source code is R4's `seek`, plus the doc comments from step 1, `&PatternOptions` in the test helper, the `#[allow]` on `Args`, and `#[command(name = "seek", version, about)]`. Checked locally:

```text
$ cargo test
test result: ok. 6 passed; 0 failed        (unit tests)
test result: ok. 6 passed; 0 failed        (CLI tests)
test result: ok. 2 passed; 0 failed        (doc tests)
$ cargo +1.85 build --locked
    Finished `dev` profile [unoptimized + debuginfo] target(s) in 6.80s
$ cargo publish --dry-run
   Uploading seek-tool v1.0.0
warning: aborting upload due to dry run
```
:::

> [!CHALLENGE]
> Add shell completions and a man page: clap's companion crates `clap_complete` and `clap_mangen` can generate them from the same `Args` struct in a `build.rs` or a small `xtask`. Ship them inside each release archive, and add a Homebrew formula (or let `cargo dist init` generate installers for you) so Mac users can `brew install` it.

## Quick reference

| Need | Use |
|---|---|
| Document an item / the crate | `///` above it / `//!` at the top of `lib.rs` |
| Example that's also a test | a code block in a doc comment; `# ` hides a line |
| Build docs | `cargo doc --no-deps --open` |
| Lints for everyone | `[lints.rust]` and `[lints.clippy]` in `Cargo.toml` |
| Allow one lint on one item | `#[allow(clippy::name)] // why` |
| Smaller, faster binary | `[profile.release]` with `lto`, `codegen-units = 1`, `strip` |
| Oldest supported Rust | `rust-version = "1.85"`, checked with `cargo +1.85 build` |
| Known-vulnerable dependencies | `cargo install cargo-audit`, then `cargo audit` |
| What will be published | `cargo package --list`, `cargo publish --dry-run` |
| Static Linux binary | `--target x86_64-unknown-linux-musl` |
| Release from CI | tag `vX.Y.Z`, build matrix, one release job, trusted publishing |

## Self-check

**Q1.** What does `cargo test` run that a plain `#[test]` suite doesn't cover?

:::answer
Doc tests: every code example in `///` and `//!` comments is compiled and run, so the documentation's examples are checked on every test run and can't drift from the code.
:::

**Q2.** Why does the release workflow create the GitHub release in a separate job instead of in each build job?

:::answer
Five build jobs run in parallel; if each tried to create the release, they'd race (one creates it, the others fail or duplicate). One job that runs after all builds succeed creates the release once with every file, and no release appears at all if any platform failed.
:::

**Q3.** What makes trusted publishing safer than storing a crates.io API token as a repository secret?

:::answer
There's no long-lived token to steal. GitHub issues a short-lived identity token to that specific workflow run, crates.io checks it matches the repository, workflow and environment you configured, and returns a crates.io token that expires within minutes. A leaked secret can't be reused, and there's nothing to rotate.
:::
