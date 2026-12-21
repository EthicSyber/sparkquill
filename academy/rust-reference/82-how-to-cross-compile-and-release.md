---
title: "How to: cross-compile and release binaries"
group: How to
summary: Build small release binaries, compile for other platforms with targets, static Linux builds with musl, Apple Silicon and Windows, and attach binaries to GitHub releases.
---
A Rust program compiles to one native executable with no runtime to install. That makes sharing easy: build it once per platform and hand out the file.

## 1. A small, fast release build

```toml
[profile.release]
lto = true           # link-time optimisation across crates
codegen-units = 1    # better optimisation, slower build
strip = true         # remove symbols: often halves the size
panic = "abort"      # smaller; skip unwinding (only if you don't catch panics)
```

```bash
cargo build --release
ls -lh target/release/linecount
```

## 2. Targets

A **target triple** names a platform: architecture, vendor, OS and C library.

| Platform | Target |
|---|---|
| Linux x86-64 | `x86_64-unknown-linux-gnu` |
| Linux x86-64, fully static | `x86_64-unknown-linux-musl` |
| Linux ARM64 (Raspberry Pi 4/5, AWS Graviton) | `aarch64-unknown-linux-gnu` |
| macOS Apple Silicon | `aarch64-apple-darwin` |
| macOS Intel | `x86_64-apple-darwin` |
| Windows x86-64 | `x86_64-pc-windows-msvc` |
| WebAssembly | `wasm32-unknown-unknown`, `wasm32-wasip2` |

```bash
rustup target list --installed
rustup target add x86_64-unknown-linux-musl
cargo build --release --target x86_64-unknown-linux-musl
file target/x86_64-unknown-linux-musl/release/linecount   # "static-pie linked": no shared libraries needed
```

A **musl** build runs on any Linux, whatever its glibc version: ideal for servers and containers (`FROM scratch`). Pure-Rust projects need nothing else; if a dependency compiles C code, also install `musl-tools`.

## 3. When you need a linker for another OS

Pure-Rust crates cross-compile easily; the hard part is the **linker** and any C libraries. Options, easiest first:

| Tool | How |
|---|---|
| build on each OS in CI | a GitHub Actions matrix with `ubuntu-latest`, `macos-latest`, `windows-latest` (below) |
| **cross** | `cargo install cross`, then `cross build --target aarch64-unknown-linux-gnu --release` (uses Docker images with the right linkers) |
| **cargo-zigbuild** | uses Zig as the linker: `cargo zigbuild --target aarch64-unknown-linux-gnu --release` |
| macOS universal binary | build both Apple targets, then `lipo -create -output app a/app b/app` |

> [!TIP]
> On a Mac with Apple Silicon you can build both Apple targets locally: `rustup target add x86_64-apple-darwin`, then `cargo build --release --target x86_64-apple-darwin`.

## 4. Release binaries from GitHub Actions

```yaml
# .github/workflows/binaries.yml
name: binaries
on:
  push:
    tags: ["v*.*.*"]
permissions:
  contents: write          # to create the release
jobs:
  build:
    strategy:
      matrix:
        include:
          - { os: ubuntu-latest,  target: x86_64-unknown-linux-musl, ext: "" }
          - { os: macos-latest,   target: aarch64-apple-darwin,      ext: "" }
          - { os: windows-latest, target: x86_64-pc-windows-msvc,    ext: ".exe" }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
        with:
          targets: ${{ matrix.target }}
      - run: cargo build --release --locked --target ${{ matrix.target }}
      - shell: bash
        run: |
          name=linecount-${GITHUB_REF_NAME}-${{ matrix.target }}${{ matrix.ext }}
          cp target/${{ matrix.target }}/release/linecount${{ matrix.ext }} "$name"
          gh release create "$GITHUB_REF_NAME" --generate-notes 2>/dev/null || true
          gh release upload "$GITHUB_REF_NAME" "$name" --clobber
        env:
          GH_TOKEN: ${{ github.token }}
```

For installers, shell and PowerShell install scripts and Homebrew formulas, **cargo-dist** (`cargo dist init`) generates a complete release workflow for you.

## 5. Checklist before you tag

- `cargo build --release --locked` works from a clean checkout.
- `--version` prints the right version (clap's `#[command(version)]` reads `Cargo.toml`).
- The binary runs on a machine **without** Rust installed.
- Release notes say what changed.
- On macOS, binaries downloaded from the web are quarantined; users run `xattr -d com.apple.quarantine ./linecount`, or you sign and notarise them.
