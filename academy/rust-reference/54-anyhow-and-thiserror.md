---
title: anyhow and thiserror
group: Crates
summary: The two error crates nearly every project uses, thiserror for typed errors in libraries and anyhow for context-rich errors in applications, and how they fit together.
---
```toml
[dependencies]
anyhow = "1"
thiserror = "2"
```

| | thiserror | anyhow |
|---|---|---|
| for | libraries, and modules whose callers match on errors | applications, `main`, scripts |
| gives | derive `Error` + `Display` + `From` for **your** enum | one `anyhow::Error` that holds **any** error |
| callers can | `match` on each variant | print it, add context, downcast if they must |

## thiserror: typed errors without boilerplate

```rust
use thiserror::Error;

#[derive(Debug, Error)]
pub enum StoreError {
    #[error("task {0} not found")]
    NotFound(u32),
    #[error("title can't be empty")]
    EmptyTitle,
    #[error("couldn't read the task file")]
    Io(#[from] std::io::Error),                     // From<io::Error>, and source() points at it
    #[error("task file is not valid JSON (line {line})")]
    Corrupt { line: usize, #[source] source: serde_json::Error },
}

fn find(id: u32) -> Result<String, StoreError> {
    let text = std::fs::read_to_string("/tmp/does-not-exist.json")?; // io::Error → StoreError::Io
    text.lines().nth(id as usize).map(str::to_string).ok_or(StoreError::NotFound(id))
}

fn main() {
    match find(3) {
        Err(StoreError::NotFound(id)) => println!("no task {id}"),
        Err(e) => println!("{e} ({:?})", std::error::Error::source(&e).map(|s| s.to_string())),
        Ok(t) => println!("{t}"),
    }
}
```

## anyhow: context all the way up

```rust
use anyhow::{bail, ensure, Context, Result};

fn load_port(path: &str) -> Result<u16> {
    let text = std::fs::read_to_string(path)
        .with_context(|| format!("couldn't read config {path}"))?;
    let line = text.lines().find(|l| l.starts_with("port="))
        .context("config has no port= line")?;            // works on Option too
    let port: u16 = line["port=".len()..].trim().parse()
        .with_context(|| format!("bad port in {path}"))?;
    ensure!(port >= 1024, "port {port} needs root; pick 1024 or above");
    if port == 8443 { bail!("8443 is reserved for the admin panel"); }
    Ok(port)
}

fn main() -> Result<()> {
    std::fs::write("/tmp/sq-port.conf", "name=demo\nport=80x\n")?;
    if let Err(e) = load_port("/tmp/sq-port.conf") {
        println!("{e}");      // the outermost message only
        println!("{e:#}");    // the whole chain on one line
        println!("{e:?}");    // the chain on several lines ("Caused by:")
    }
    Ok(())
}
```

Output:

```text
bad port in /tmp/sq-port.conf
bad port in /tmp/sq-port.conf: invalid digit found in string
bad port in /tmp/sq-port.conf

Caused by:
    invalid digit found in string
```

| anyhow item | Does |
|---|---|
| `anyhow::Result<T>` | `Result<T, anyhow::Error>` |
| `.context("msg")` / `.with_context(\|\| …)` | wrap an error (or a `None`) with what you were doing |
| `bail!("msg {x}")` | return an error now |
| `ensure!(cond, "msg")` | `bail!` unless the condition holds |
| `anyhow!("msg")` | build an error value |
| `e.downcast_ref::<StoreError>()` | look for a specific error type inside |

## Using both

A common layout: the library part of your crate (`lib.rs`) returns `Result<T, StoreError>` (thiserror), and `main.rs` returns `anyhow::Result<()>`, adding context with each `?`. Because `StoreError` implements `std::error::Error`, `?` converts it into `anyhow::Error` automatically. The [Rust tools](/tracks/rust-tools) track uses exactly this from R2 on.
