---
title: Modules, crates and visibility
group: Language
summary: Packages, crates and modules; how files map to modules; pub and pub(crate); use, re-exports and paths; and splitting a program into a library and a binary.
---
## The layers

| Layer | What it is | Defined by |
|---|---|---|
| **workspace** | several packages built together | `[workspace]` in a top `Cargo.toml` |
| **package** | one `Cargo.toml`; at most one library, any number of binaries | `cargo new` |
| **crate** | one compilation unit: a library or a binary | `src/lib.rs`, `src/main.rs`, `src/bin/*.rs` |
| **module** | a namespace inside a crate | `mod name;` or `mod name { … }` |

## Files and modules

```text
src/
├── main.rs          crate root of the binary
├── lib.rs           crate root of the library (optional)
├── config.rs        mod config;            (declared in lib.rs or main.rs)
└── report/
    ├── mod.rs        or report.rs next to the folder
    └── html.rs      mod html;              (declared in report.rs / report/mod.rs)
```

A file is a module only when its parent **declares** it with `mod name;`. Creating `config.rs` on its own does nothing.

```rust
// src/lib.rs
pub mod config;      // loads src/config.rs
pub mod report;      // loads src/report.rs or src/report/mod.rs
mod util;            // private: only this crate can use it

pub use config::Config; // re-export: users write mycrate::Config
```

Inline modules are handy for small helpers and for tests:

```rust
mod units {
    pub const KIB: u64 = 1024;
    pub fn human(bytes: u64) -> String {
        if bytes >= KIB { format!("{:.1} KiB", bytes as f64 / KIB as f64) } else { format!("{bytes} B") }
    }
}

fn main() {
    println!("{}", units::human(5000));
}
```

## Visibility

Everything is **private** to its module by default.

| Write | Visible to |
|---|---|
| (nothing) | this module and its children |
| `pub` | everyone who can see the parent module |
| `pub(crate)` | the whole crate, but not other crates |
| `pub(super)` | the parent module |
| `pub(in crate::a::b)` | that module |

A `pub struct` with private fields can't be built outside its module except through your constructor, which is how you protect invariants:

```rust
mod bank {
    pub struct Balance { cents: i64 } // fields private
    impl Balance {
        pub fn new() -> Self { Balance { cents: 0 } }
        pub fn deposit(&mut self, c: i64) { assert!(c > 0, "deposits are positive"); self.cents += c; }
        pub fn cents(&self) -> i64 { self.cents }
    }
}

let mut b = bank::Balance::new();
b.deposit(500);
println!("{}", b.cents()); // b.cents = -1 would not compile here
```

## Paths and use

| Path | Starts from |
|---|---|
| `crate::config::Config` | this crate's root |
| `super::helper` | the parent module |
| `self::inner` | this module |
| `std::fs`, `serde::Serialize` | an external crate (the standard library counts) |

```rust
use std::collections::{HashMap, HashSet};   // several from one place
use std::io::{self, Write};                 // io itself, and io::Write
use std::fmt::Result as FmtResult;           // rename to avoid a clash
```

Conventions: import **types and traits** directly (`use std::collections::HashMap;`) and **functions by their module** (`use std::fs;` then `fs::read_to_string`), so it's clear where a call comes from.

## Library plus binary

Putting the logic in `src/lib.rs` and keeping `src/main.rs` thin makes the code testable and reusable:

```rust
// src/lib.rs
pub fn count_words(text: &str) -> usize {
    text.split_whitespace().count()
}
```

```rust
// src/main.rs  (the package is named wordy)
fn main() {
    let text = std::fs::read_to_string("notes.txt").unwrap_or_default();
    println!("{}", wordy::count_words(&text)); // the library is used by its package name
}
```

Extra binaries go in `src/bin/name.rs` and run with `cargo run --bin name`. The [Rust tools](/tracks/rust-tools) track uses this layout from R1 on.

## Workspaces

```toml
# Cargo.toml at the top of the repository
[workspace]
members = ["core", "cli", "server"]
resolver = "3"

[workspace.dependencies]
serde = { version = "1", features = ["derive"] }
```

Members then write `serde = { workspace = true }`. One `Cargo.lock` and one `target/` folder serve them all.
