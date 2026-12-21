---
title: Macros
group: Language
summary: The standard macros you'll use every day, writing your own with macro_rules!, and what derive and attribute macros are.
---
A macro is code that writes code at compile time. You can tell a macro call by its `!`.

## Macros you'll use every day

| Macro | Does |
|---|---|
| `println!`, `print!`, `eprintln!` | print with formatting |
| `format!` | build a `String` |
| `write!`, `writeln!` | format into a file, buffer or `Formatter` |
| `vec![1, 2, 3]`, `vec![0; n]` | build a `Vec` |
| `panic!("msg {x}")` | stop with an error |
| `assert!(cond)`, `assert_eq!(a, b)`, `assert_ne!` | check in tests (and at run time) |
| `debug_assert!` | like `assert!`, debug builds only |
| `assert_matches!(v, Some(1..=5))` | check a value against a pattern (Rust 1.96+) |
| `matches!(v, Pattern)` | `bool`: does the value fit the pattern? |
| `dbg!(expr)` | print file, line, expression and value; returns the value |
| `todo!()`, `unimplemented!()` | a placeholder that compiles and panics if reached |
| `unreachable!()` | "this can't happen" |
| `include_str!("file.txt")` | embed a file's text in the binary at compile time |
| `env!("CARGO_PKG_VERSION")` | read an environment variable at compile time |
| `concat!`, `stringify!`, `line!`, `file!` | build strings from tokens and source positions |
| `cfg!(target_os = "linux")` | `bool` for conditional code |

```rust
let version = env!("CARGO_PKG_VERSION");
let squared = dbg!(7 * 7); // prints [src/…:2:15] 7 * 7 = 49 to stderr
let mut out = String::new();
use std::fmt::Write;
writeln!(out, "v{version}: {squared}").unwrap();
print!("{out}");
if cfg!(debug_assertions) { println!("debug build"); }
```

## Writing your own: macro_rules!

Declarative macros match on syntax patterns. Use them to remove repetitive code that a function can't (because it needs to accept a variable number of arguments, or generate items):

```rust
macro_rules! hashmap {
    ($($key:expr => $value:expr),* $(,)?) => {{
        let mut map = std::collections::HashMap::new();
        $( map.insert($key, $value); )*
        map
    }};
}

macro_rules! newtype {
    ($name:ident, $inner:ty) => {
        #[derive(Debug, Clone, Copy, PartialEq)]
        struct $name($inner);
    };
}

newtype!(Celsius, f64);
newtype!(UserId, u32);

fn main() {
    let ports = hashmap! { "ssh" => 22, "http" => 80, "https" => 443 };
    println!("{:?} {:?} {:?}", ports.get("ssh"), Celsius(21.5), UserId(7));
}
```

| Fragment | Matches |
|---|---|
| `$x:expr` | an expression |
| `$t:ty` | a type |
| `$i:ident` | a name |
| `$p:pat` | a pattern |
| `$l:literal` | a literal |
| `$b:block` | a `{ … }` block |
| `$tt:tt` | any single token tree |
| `$( … ),*` / `$( … );+` | repeat, comma-separated, zero or more / one or more |

## Procedural macros

These are Rust programs that run inside the compiler. You mostly **use** them:

| Kind | Looks like | Examples |
|---|---|---|
| derive | `#[derive(Serialize)]` | serde, clap `Parser`, thiserror `Error` |
| attribute | `#[tokio::main]`, `#[test]` | tokio, axum handlers |
| function-like | `sqlx::query!("…")` | SQL checked at compile time |

Writing one needs its own crate with `proc-macro = true` and the `syn` and `quote` crates. Reach for a function, a generic, or `macro_rules!` first.

> [!TIP]
> To see what a macro expands to, install `cargo-expand` (`cargo install cargo-expand`) and run `cargo expand`.
