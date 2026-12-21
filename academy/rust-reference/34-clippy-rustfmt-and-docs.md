---
title: Clippy, rustfmt and docs
group: Standard library and tools
summary: Formatting with rustfmt, linting with Clippy (and the lints worth turning on), writing doc comments, and checking it all in CI.
---
## rustfmt: one style for everyone

```bash
cargo fmt            # format the whole package
cargo fmt --check    # fail if anything isn't formatted (for CI)
```

A `rustfmt.toml` changes a few options; most projects leave the defaults:

```toml
max_width = 110
```

## Clippy: the linter

Clippy knows hundreds of patterns that are wrong, slow, or have a simpler form.

```bash
cargo clippy                                  # lint
cargo clippy --fix                            # apply the safe suggestions
cargo clippy --all-targets -- -D warnings     # lint tests too, and fail on any warning (CI)
```

Lint groups:

| Group | On by default | Catches |
|---|---|---|
| `clippy::correctness` | yes, as errors | code that is almost certainly a bug |
| `clippy::suspicious`, `style`, `complexity`, `perf` | yes, as warnings | odd, unidiomatic, overcomplicated or slow code |
| `clippy::pedantic` | no | stricter style; good for libraries |
| `clippy::nursery` | no | new lints, may have false positives |
| `clippy::restriction` | no | pick single lints, such as `unwrap_used` |

Turn lints on for the whole package in `Cargo.toml`:

```toml
[lints.clippy]
pedantic = { level = "warn", priority = -1 }
unwrap_used = "warn"
module_name_repetitions = "allow"
```

Or on one item, with a reason:

```rust
#[expect(clippy::cast_possible_truncation, reason = "values are percentages, 0..=100")]
fn to_byte(pct: u32) -> u8 {
    pct as u8
}
println!("{}", to_byte(97));
```

`#[expect]` is better than `#[allow]`: it warns you when the lint no longer fires, so stale exceptions don't pile up.

## Doc comments

```rust
//! Inner doc comment: describes the module or crate it is in (top of lib.rs).

/// Returns the share of `part` in `whole` as a percentage, rounded down.
///
/// # Examples
///
/// ```
/// assert_eq!(mycrate::percent(1, 4), Some(25));
/// ```
///
/// Returns `None` when `whole` is zero, instead of panicking.
pub fn percent(part: u64, whole: u64) -> Option<u64> {
    (part * 100).checked_div(whole)
}

fn main() { println!("{:?}", percent(1, 0)); }
```

- `///` documents the item below; `//!` documents the enclosing module or crate.
- Doc comments are Markdown. Link to other items with `` [`Config`] `` or `` [`std::fs::read`] ``.
- Common sections: `# Examples`, `# Errors`, `# Panics`, `# Safety` (for `unsafe fn`).
- Code blocks in docs are run by `cargo test` (see [testing](/rust-reference/testing)).
- `cargo doc --open` builds the HTML; crates.io crates get docs on docs.rs automatically.

## A CI check

```yaml
# .github/workflows/ci.yml
name: ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
        with:
          components: clippy, rustfmt
      - uses: Swatinem/rust-cache@v2
      - run: cargo fmt --check
      - run: cargo clippy --all-targets -- -D warnings
      - run: cargo test
```
