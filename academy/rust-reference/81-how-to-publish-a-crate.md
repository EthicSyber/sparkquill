---
title: "How to: publish a crate"
group: How to
summary: Prepare Cargo.toml, check the package, log in, publish to crates.io, release new versions with semver, and publish from GitHub Actions with trusted publishing.
---
## 1. Pick a name and fill in the metadata

Names on crates.io are first come, first served and can't be renamed. Search crates.io first. Then:

```toml
[package]
name = "linecount"
version = "0.1.0"
edition = "2024"
rust-version = "1.85"
description = "Count lines, and lines matching a word, in files or stdin"
license = "MIT"                 # or "MIT OR Apache-2.0", the Rust community default
repository = "https://github.com/you/linecount"
readme = "README.md"
keywords = ["cli", "lines", "count"]           # up to 5
categories = ["command-line-utilities"]        # from crates.io/category_slugs
exclude = ["/.github", "/tests/fixtures/big"]  # keep the upload small
```

`description` and `license` (or `license-file`) are required.

## 2. Check the package

```bash
cargo fmt --check && cargo clippy --all-targets -- -D warnings && cargo test
cargo package --list          # exactly which files will be uploaded
cargo publish --dry-run       # build the package as crates.io would, without uploading
```

## 3. Log in and publish

Create an API token at crates.io → Account Settings → API Tokens (scope it to `publish-new` and `publish-update`), then:

```bash
cargo login                   # paste the token; it is stored in ~/.cargo/credentials.toml
cargo publish
```

> [!WARNING]
> **A published version is permanent.** You can `cargo yank --version 0.1.0` to stop new projects depending on it, but the code stays downloadable. Never publish a secret: check `cargo package --list` first.

## 4. New versions

Bump `version` following semantic versioning, commit, tag and publish:

| Change | Before 1.0 | From 1.0 |
|---|---|---|
| breaking (removed or changed public items) | `0.1.0` → `0.2.0` | `1.4.2` → `2.0.0` |
| new features, nothing broken | `0.1.0` → `0.1.1` | `1.4.2` → `1.5.0` |
| bug fixes only | `0.1.0` → `0.1.1` | `1.4.2` → `1.4.3` |

The **cargo-semver-checks** tool compares your public API with the last release and tells you if a change is breaking.

## 5. Publish from GitHub Actions (trusted publishing)

crates.io supports trusted publishing: GitHub proves who is publishing, so no long-lived token sits in your repository secrets. Configure it under the crate's **Settings → Trusted Publishing** on crates.io (owner, repository, workflow file name and, optionally, an environment), then:

```yaml
# .github/workflows/release.yml
name: release
on:
  push:
    tags: ["v*.*.*"]
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: crates-io
    permissions:
      id-token: write          # lets the job request a short-lived crates.io token
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
      - uses: rust-lang/crates-io-auth-action@v1
        id: auth
      - run: cargo publish
        env:
          CARGO_REGISTRY_TOKEN: ${{ steps.auth.outputs.token }}
```

The first version of a new crate must be published by hand (step 3); trusted publishing takes over from the second.

## 6. Docs

docs.rs builds documentation for every published version automatically. Add a crate-level `//!` doc comment at the top of `lib.rs` with an example, and a `README.md`: crates.io shows the README on the crate's page.
