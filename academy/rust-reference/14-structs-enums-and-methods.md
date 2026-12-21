---
title: Structs, enums and methods
group: Language
summary: Named, tuple and unit structs, impl blocks, constructors, enums with data, Option, derive, and the builder pattern.
---
## Structs

```rust
#[derive(Debug, Clone, PartialEq)]
struct User {
    name: String,
    email: String,
    active: bool,
    logins: u32,
}

struct Meters(f64);     // tuple struct: a "newtype" that wraps one value
struct Marker;          // unit struct: no fields

fn main() {
    let ada = User { name: "Ada".into(), email: "ada@example.com".into(), active: true, logins: 0 };
    let name = String::from("Linus");
    let linus = User { name, email: "linus@example.com".into(), ..ada.clone() }; // field shorthand and update syntax
    let d = Meters(5.0);
    println!("{} {} {}", linus.name, linus.active, d.0);
    println!("{ada:#?}");
}
```

Newtypes like `Meters(f64)` cost nothing at run time and stop you mixing up a distance with a speed.

## impl blocks and methods

```rust
#[derive(Debug)]
struct Account { owner: String, balance_cents: i64 }

impl Account {
    // associated function (no self): a constructor by convention named new
    fn new(owner: impl Into<String>) -> Self {
        Self { owner: owner.into(), balance_cents: 0 }
    }
    fn balance(&self) -> i64 { self.balance_cents }          // reads
    fn deposit(&mut self, cents: i64) { self.balance_cents += cents; } // changes
    fn close(self) -> i64 { self.balance_cents }             // consumes the account
}

fn main() {
    let mut acct = Account::new("Ada");
    acct.deposit(2_500);
    println!("{} has {}", acct.owner, acct.balance());
    let final_balance = acct.close(); // acct can't be used after this
    println!("{final_balance}");
}
```

| Receiver | Means | Call when |
|---|---|---|
| `&self` | borrow to read | most methods |
| `&mut self` | borrow to change | setters, `push`, `deposit` |
| `self` | take ownership | conversions (`into_*`), builders, "close" |

## Enums

An enum is one of several **variants**, and each variant can carry its own data:

```rust
#[derive(Debug)]
enum Command {
    Quit,
    Move { x: i32, y: i32 },
    Say(String),
    Color(u8, u8, u8),
}

impl Command {
    fn describe(&self) -> String {
        match self {
            Command::Quit => "quit".to_string(),
            Command::Move { x, y } => format!("move to {x},{y}"),
            Command::Say(text) => format!("say {text:?}"),
            Command::Color(r, g, b) => format!("color #{r:02x}{g:02x}{b:02x}"),
        }
    }
}

fn main() {
    for c in [Command::Move { x: 1, y: 2 }, Command::Say("hi".into()), Command::Color(255, 128, 0), Command::Quit] {
        println!("{}", c.describe());
    }
}
```

C-like enums can have numbers: `enum Level { Low = 1, High = 3 }`, then `Level::High as u8`.

## Option: a value or nothing

```rust
fn find_user(id: u32) -> Option<&'static str> {
    match id { 1 => Some("ada"), 2 => Some("linus"), _ => None }
}

let name = find_user(3).unwrap_or("guest");
let upper = find_user(1).map(|n| n.to_uppercase());
if let Some(n) = find_user(2) { println!("found {n}"); }
println!("{name} {upper:?} {}", find_user(9).is_none());
```

Useful `Option` methods: `unwrap_or`, `unwrap_or_default`, `unwrap_or_else(|| …)`, `map`, `and_then`, `filter`, `ok_or(err)` (to a `Result`), `take()`, `is_some_and(|x| …)`, `?`.

## derive

| Derive | Gives you |
|---|---|
| `Debug` | `{:?}` printing |
| `Clone` / `Copy` | `.clone()` / implicit copies |
| `PartialEq` / `Eq` | `==` and `!=` |
| `PartialOrd` / `Ord` | `<`, `>`, sorting (field order decides) |
| `Hash` | use as a `HashMap` key or in a `HashSet` (with `Eq`) |
| `Default` | `Type::default()` with every field's default |

## The builder pattern

Rust has no named or default arguments; a builder gives you both:

```rust
#[derive(Debug, Default)]
struct Request { url: String, timeout_secs: u64, retries: u32 }

impl Request {
    fn builder(url: &str) -> Self { Self { url: url.into(), timeout_secs: 30, ..Default::default() } }
    fn timeout(mut self, secs: u64) -> Self { self.timeout_secs = secs; self }
    fn retries(mut self, n: u32) -> Self { self.retries = n; self }
}

let req = Request::builder("https://example.com").timeout(5).retries(3);
println!("{req:?}");
```
