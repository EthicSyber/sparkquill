---
title: "Optional: Rust next to C# and Python"
group: Start here
summary: An optional side-by-side map for readers who already know C# or Python, plus the Rust ideas that have no twin in either.
---
This page is optional. Nothing else on this shelf or in the [Rust tools](/tracks/rust-tools) track assumes you know another language. If you already know C# or Python, the table maps those ideas to Rust, and the section after it covers what is new for everyone.

## Side by side

| Idea | C# | Python | Rust |
|---|---|---|---|
| variable | `var x = 5;` | `x = 5` | `let x = 5;` (immutable) / `let mut x = 5;` |
| constant | `const int Max = 10;` | `MAX = 10` (by convention) | `const MAX: i32 = 10;` |
| string | `string` | `str` | `String` (owned) and `&str` (borrowed) |
| list | `List<int>` | `list` | `Vec<i32>` |
| dictionary | `Dictionary<K, V>` | `dict` | `HashMap<K, V>` |
| null | `null`, `int?` | `None` | `Option<T>`: `Some(x)` or `None` |
| exceptions | `try` / `catch` / `throw` | `try` / `except` / `raise` | `Result<T, E>` and `?`; `panic!` for bugs |
| class | `class` | `class` | `struct` + `impl` block |
| interface | `interface` | protocol / ABC | `trait` |
| generics | `List<T>`, `where T : IComparable` | `list[T]` (hints only) | `Vec<T>`, `T: PartialOrd` |
| lambda | `x => x + 1` | `lambda x: x + 1` | `\|x\| x + 1` |
| LINQ / comprehension | `xs.Where(...).Select(...)` | `[f(x) for x in xs if p(x)]` | `xs.iter().filter(...).map(...).collect()` |
| switch | `switch` expression | `match` | `match` (must cover every case) |
| string interpolation | `$"Hi {name}"` | `f"Hi {name}"` | `format!("Hi {name}")` |
| package manager | NuGet, `dotnet add package` | pip / uv | Cargo, `cargo add` |
| project file | `.csproj` | `pyproject.toml` | `Cargo.toml` |
| tests | xUnit, `[Fact]` | pytest | `#[test]`, `cargo test` (built in) |
| async | `async Task<T>`, `await` | `async def`, `await` | `async fn`, `.await` (needs a runtime: tokio) |
| memory | garbage collector | reference counting + GC | **ownership**: freed when the owner goes out of scope |

## What is new in Rust

**1. Ownership instead of a garbage collector.** Each value has one owner. Assigning a `String` to another variable or passing it to a function **moves** it; the old name can't be used again. To lend it out, pass a reference: `&s` (read) or `&mut s` (write). Read [ownership and borrowing](/rust-reference/ownership-and-borrowing) first.

```rust
let a = String::from("hi");
let b = a;            // moved: a is no longer usable
let c = b.clone();    // an explicit copy
println!("{b} {c}");
```

**2. One writer or many readers.** At any moment you can have *either* one `&mut` reference *or* any number of `&` references to a value. This rule is what makes Rust free of data races.

**3. Immutable by default.** `let` can't change. Add `mut` when it must.

**4. Errors are values.** There are no exceptions. A function that can fail returns `Result<T, E>`, and the caller must deal with it, usually with `?` to pass it up.

```rust
fn read_number(path: &str) -> Result<i64, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?; // C#: File.ReadAllText, but the error is returned
    Ok(text.trim().parse()?)
}
```

**5. Everything is an expression.** `if`, `match` and blocks produce values, and the last expression of a function (without a semicolon) is its return value.

```rust
let n = 4;
let label = match n { 0 => "none", 1 => "one", _ => "many" };
let doubled = { let x = n * 2; x + 1 }; // a block's value
```

**6. No inheritance.** Share behaviour with traits and composition. A trait can have default methods, which covers most of what base classes are used for.

**7. The compiler is strict, and helpful.** The first weeks are "fighting the borrow checker". Read the whole error: it usually says exactly what to change. See [compiler errors](/rust-reference/compiler-errors).

## Habits to unlearn

| From | Habit | In Rust |
|---|---|---|
| C# | `null` checks everywhere | `Option` makes "maybe missing" part of the type; no null checks needed elsewhere |
| C# | `throw` for expected failures | return `Err(...)` |
| Python | mutate anything anywhere | plan who owns data; pass `&mut` explicitly |
| Python | duck typing | a generic needs a trait bound saying what it can do |
| Both | getters and setters | public fields are fine inside a crate; methods when you need rules |
| Both | catch-all `catch` / `except` | handle each `Err` variant, or pass it up with `?` |
