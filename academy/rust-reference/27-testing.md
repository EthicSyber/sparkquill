---
title: Testing
group: Language
summary: Unit tests, integration tests and doc tests, assertions, testing errors and panics, test helpers, and running exactly the tests you want.
---
Testing is built into Rust and Cargo: no framework to install.

## Unit tests

Put them in a `tests` module at the bottom of the file they test. They can reach private functions.

```rust
pub fn slugify(title: &str) -> String {
    title
        .to_lowercase()
        .split(|c: char| !c.is_alphanumeric())
        .filter(|w| !w.is_empty())
        .collect::<Vec<_>>()
        .join("-")
}

#[cfg(test)] // compiled only for cargo test
mod tests {
    use super::*;

    #[test]
    fn joins_words_with_dashes() {
        assert_eq!(slugify("Hello, World!"), "hello-world");
    }

    #[test]
    fn empty_title_gives_empty_slug() {
        assert!(slugify("  !! ").is_empty(), "punctuation only should give nothing");
    }

    #[test]
    #[should_panic(expected = "index out of bounds")]
    fn indexing_past_the_end_panics() {
        let v: Vec<u8> = Vec::new();
        let _ = v[0];
    }

    #[test]
    fn can_use_question_mark() -> Result<(), std::num::ParseIntError> {
        let n: u32 = "42".parse()?; // a returned Err fails the test
        assert_eq!(n, 42);
        Ok(())
    }
}

fn main() {}
```

## Assertions

| Macro | Fails when |
|---|---|
| `assert!(cond)` / `assert!(cond, "msg {x}")` | `cond` is false |
| `assert_eq!(left, right)` | not equal; prints both values |
| `assert_ne!(a, b)` | equal |
| `assert_matches!(v, Pattern)` | the value doesn't fit the pattern (1.96+) |
| `assert!(matches!(r, Err(MyError::NotFound(_))))` | the same on older Rust |

## Integration tests

Files in `tests/` are separate crates that use your library **like an outside user** would (only its `pub` API):

```rust
// tests/slugs.rs
use mycrate::slugify;

#[test]
fn real_titles() {
    assert_eq!(slugify("Rust 2024: what's new?"), "rust-2024-what-s-new");
}
```

Shared helpers go in `tests/common/mod.rs` and are loaded with `mod common;`. To test a binary end to end, run it with the **assert_cmd** crate and use **tempfile** for scratch folders.

## Doc tests

Code blocks in `///` comments are compiled and run by `cargo test`, so examples in your docs can't go stale:

```rust
/// Adds VAT at 20%.
///
/// ```
/// assert_eq!(mycrate::with_vat(100), 120);
/// ```
pub fn with_vat(pence: u64) -> u64 {
    pence * 120 / 100
}
```

## Running tests

| Command | Runs |
|---|---|
| `cargo test` | everything: unit, integration and doc tests |
| `cargo test slug` | tests whose name contains `slug` |
| `cargo test --lib` / `--doc` / `--test slugs` | only unit / doc / one integration file |
| `cargo test -- --nocapture` | and show `println!` output |
| `cargo test -- --ignored` | only tests marked `#[ignore]` (slow ones) |
| `cargo test -- --test-threads=1` | one at a time (tests share a resource) |
| `cargo test --release` | with optimisations |

> [!TIP]
> Tests run in parallel by default. If two tests write the same file or environment variable, give each its own temporary folder instead of making them run one at a time.

## Beyond the basics

| Crate | For |
|---|---|
| **proptest** | property-based tests: generate hundreds of random inputs and shrink failures |
| **insta** | snapshot tests: compare output with a saved file |
| **assert_cmd** + **predicates** | run your CLI and check its output and exit code |
| **tempfile** | temporary files and folders cleaned up automatically |
| **criterion** | benchmarks with statistics |
| **cargo-nextest** | a faster test runner with better output |
| **cargo-llvm-cov** | code coverage |
