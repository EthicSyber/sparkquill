---
title: Traits and generics
group: Language
summary: Defining and implementing traits, default methods, generic functions and types, trait bounds and where clauses, impl Trait, dyn Trait, and the standard traits worth knowing.
---
## Traits

A trait is a set of methods a type promises to provide. It's Rust's version of an interface.

```rust
trait Summary {
    fn author(&self) -> String;                    // required
    fn summarize(&self) -> String {                // default, can be overridden
        format!("(read more from {})", self.author())
    }
}

struct Post { user: String, text: String }
struct Alert { level: u8 }

impl Summary for Post {
    fn author(&self) -> String { format!("@{}", self.user) }
    fn summarize(&self) -> String { format!("{}: {}", self.author(), self.text) }
}

impl Summary for Alert {
    fn author(&self) -> String { format!("system (level {})", self.level) }
}

fn main() {
    let p = Post { user: "ada".into(), text: "shipped!".into() };
    println!("{}\n{}", p.summarize(), Alert { level: 2 }.summarize());
}
```

## Generic functions and bounds

```rust
use std::fmt::Display;

fn largest<T: PartialOrd>(items: &[T]) -> Option<&T> {
    let mut best = items.first()?;
    for item in items {
        if item > best { best = item; }
    }
    Some(best)
}

fn report<T>(label: &str, value: T) -> String
where
    T: Display + Clone, // where clauses read better with several bounds
{
    format!("{label}: {value}")
}

fn main() {
    println!("{:?} {:?}", largest(&[3, 8, 1]), largest(&["pear", "apple"]));
    println!("{}", report("total", 42.5));
}
```

Generic code is **monomorphized**: the compiler writes a copy for each concrete type, so generics are as fast as hand-written code.

## Generic types

```rust
#[derive(Debug)]
struct Pair<T> { a: T, b: T }

impl<T: PartialOrd + Copy> Pair<T> {
    fn max(&self) -> T { if self.a > self.b { self.a } else { self.b } }
}

let p = Pair { a: 3, b: 9 };
println!("{:?} max {}", p, p.max());
```

## impl Trait and dyn Trait

```rust
use std::fmt::Display;

fn print_it(x: impl Display) { println!("{x}"); }          // argument: any one type that is Display

fn evens(limit: u32) -> impl Iterator<Item = u32> {        // return: some iterator, type hidden
    (0..limit).filter(|n| n % 2 == 0)
}

trait Shape { fn area(&self) -> f64; }
struct Square(f64);
struct Circle(f64);
impl Shape for Square { fn area(&self) -> f64 { self.0 * self.0 } }
impl Shape for Circle { fn area(&self) -> f64 { 3.14159 * self.0 * self.0 } }

fn main() {
    print_it("text");
    println!("{:?}", evens(10).collect::<Vec<_>>());
    let shapes: Vec<Box<dyn Shape>> = vec![Box::new(Square(2.0)), Box::new(Circle(1.0))]; // mixed types
    let total: f64 = shapes.iter().map(|s| s.area()).sum();
    println!("{total:.2}");
}
```

| | `impl Trait` / generics | `dyn Trait` |
|---|---|---|
| chosen | at compile time | at run time |
| speed | direct calls, inlined | a pointer lookup per call |
| mixed types in one `Vec` | no | yes (`Vec<Box<dyn Trait>>`) |
| use when | almost always | plugins, heterogeneous lists, smaller binaries |

## Standard traits worth knowing

| Trait | Lets you | Usually |
|---|---|---|
| `Debug` | `{:?}` | derive |
| `Display` | `{}` and `.to_string()` | implement by hand |
| `Clone`, `Copy` | duplicate | derive |
| `PartialEq`, `Eq`, `Hash` | `==`, map keys | derive |
| `PartialOrd`, `Ord` | `<`, `sort()` | derive or implement |
| `Default` | `T::default()` | derive |
| `From` / `Into` | `T::from(x)`, `x.into()` | implement `From`, get `Into` free |
| `TryFrom` / `TryInto` | conversions that can fail | implement `TryFrom` |
| `FromStr` | `"…".parse::<T>()` | implement |
| `AsRef<T>` | accept many types cheaply (`AsRef<Path>`) | use in bounds |
| `Iterator` | `for`, `map`, `filter`… | implement `next` |
| `IntoIterator` | `for x in your_type` | implement |
| `Drop` | cleanup code | implement (rarely) |
| `Deref` | `*x` and auto-deref for smart pointers | for wrappers only |
| `Error` | a proper error type | implement or use thiserror |
| `Send`, `Sync` | move / share between threads | automatic |

Implementing `Display` and `FromStr`:

```rust
use std::fmt;
use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Rgb(u8, u8, u8);

impl fmt::Display for Rgb {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "#{:02x}{:02x}{:02x}", self.0, self.1, self.2)
    }
}

impl FromStr for Rgb {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, Self::Err> {
        let hex = s.strip_prefix('#').ok_or("missing #")?;
        if hex.len() != 6 { return Err(format!("expected 6 hex digits, got {}", hex.len())); }
        let part = |i: usize| u8::from_str_radix(&hex[i..i + 2], 16).map_err(|e| e.to_string());
        Ok(Rgb(part(0)?, part(2)?, part(4)?))
    }
}

fn main() {
    let c: Rgb = "#ff8800".parse().unwrap();
    println!("{c} {:?} {:?}", c, "ff8800".parse::<Rgb>());
}
```

## Associated types and operator overloading

```rust
use std::ops::Add;

#[derive(Debug, Clone, Copy, PartialEq)]
struct Money { cents: i64 }

impl Add for Money {
    type Output = Money; // an associated type
    fn add(self, other: Money) -> Money { Money { cents: self.cents + other.cents } }
}

println!("{:?}", Money { cents: 150 } + Money { cents: 275 });
```

> [!NOTE]
> The **orphan rule**: you can implement a trait for a type only if your crate defines the trait or the type. To add `Display` to `Vec<T>`, wrap it in your own newtype first.
