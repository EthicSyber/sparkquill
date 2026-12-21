---
title: Error handling
group: Language
summary: panic versus Result, the ? operator, Result and Option combinators, your own error enums, Box<dyn Error>, and when to use anyhow or thiserror.
---
## Two kinds of failure

| Kind | Example | Use |
|---|---|---|
| **Bug** or impossible state | index out of range, broken invariant | `panic!`, `unwrap`, `expect`, `assert!` |
| **Expected failure** | file missing, bad input, network down | `Result<T, E>`, and let the caller decide |

A panic unwinds the current thread and prints a message (set `RUST_BACKTRACE=1` to see where). It's not a way to report errors to users.

## Result and ?

```rust
use std::fs;
use std::io;

fn read_first_line(path: &str) -> Result<String, io::Error> {
    let text = fs::read_to_string(path)?; // on Err, return it from this function now
    Ok(text.lines().next().unwrap_or("").to_string())
}

fn main() {
    match read_first_line("/etc/hostname") {
        Ok(line) => println!("first line: {line}"),
        Err(e) if e.kind() == io::ErrorKind::NotFound => eprintln!("no such file"),
        Err(e) => eprintln!("error: {e}"),
    }
}
```

`?` works in any function that returns a `Result` (or `Option`). It also **converts** the error with `From`, so one function can use `?` on several error types if its own error type can be built from each.

`main` can return a `Result` too: an `Err` prints its `Debug` form and exits with code 1.

```rust
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let n: u32 = "42".parse()?;
    println!("{n}");
    Ok(())
}
```

## Combinators

| Method | Does |
|---|---|
| `r.map(f)` / `r.map_err(f)` | change the `Ok` / `Err` value |
| `r.and_then(f)` | chain another step that can fail |
| `r.unwrap_or(v)` / `unwrap_or_else(f)` / `unwrap_or_default()` | a fallback value |
| `r.ok()` | `Result` → `Option` (drops the error) |
| `opt.ok_or(e)` / `ok_or_else(f)` | `Option` → `Result` |
| `r.is_ok_and(f)` / `opt.is_some_and(f)` | test the value |
| `r.inspect_err(f)` | look at an error (log it) and pass it on |
| `iter.collect::<Result<Vec<_>, _>>()` | stop at the first error in a list |

```rust
let inputs = ["3", "14", "x", "15"];
let all: Result<Vec<u32>, _> = inputs.iter().map(|s| s.parse::<u32>()).collect();
let good: Vec<u32> = inputs.iter().filter_map(|s| s.parse().ok()).collect();
println!("{all:?}\n{good:?}");
```

## Your own error type

For a library, make an enum of what can go wrong, and implement `Display`, `Error` and `From`:

```rust
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    Missing(String),
    BadNumber { key: String, source: ParseIntError },
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::Missing(key) => write!(f, "missing setting {key}"),
            ConfigError::BadNumber { key, .. } => write!(f, "setting {key} is not a number"),
        }
    }
}

impl std::error::Error for ConfigError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            ConfigError::BadNumber { source, .. } => Some(source),
            _ => None,
        }
    }
}

fn port(settings: &[(&str, &str)]) -> Result<u16, ConfigError> {
    let raw = settings.iter().find(|(k, _)| *k == "port").map(|(_, v)| *v)
        .ok_or_else(|| ConfigError::Missing("port".into()))?;
    raw.parse().map_err(|source| ConfigError::BadNumber { key: "port".into(), source })
}

fn main() {
    println!("{:?}", port(&[("port", "8080")]));
    if let Err(e) = port(&[("port", "eighty")]) { println!("{e}"); }
}
```

That's a lot of boilerplate, which is why most projects use two crates (see [anyhow and thiserror](/rust-reference/anyhow-and-thiserror)):

- **thiserror** derives all of the above for your error enums. Use it in **libraries**.
- **anyhow** gives one `anyhow::Result<T>` that holds any error, plus `.context("what I was doing")`. Use it in **applications**.

```rust
use anyhow::{Context, Result};

fn load(path: &str) -> Result<usize> {
    let text = std::fs::read_to_string(path).with_context(|| format!("reading {path}"))?;
    Ok(text.lines().count())
}

fn main() {
    if let Err(e) = load("/no/such/file") {
        eprintln!("error: {e:#}"); // error: reading /no/such/file: No such file or directory (os error 2)
    }
}
```

## unwrap and expect

`unwrap()` and `expect("why this can't fail")` turn an `Err`/`None` into a panic. They're right in tests, examples, and when failure really means a bug. Prefer `expect` with a message that explains *why* it can't fail:

```rust
let re = regex::Regex::new(r"^\d{4}-\d{2}-\d{2}$").expect("the date pattern is valid");
println!("{}", re.is_match("2026-12-21"));
```
