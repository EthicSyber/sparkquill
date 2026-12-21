---
title: Rust syntax cheat sheet
group: Start here
summary: The whole language on one page, from variables to traits, with one short example each.
---
Every block on this page compiles. Follow the links for the details.

## Variables and types

```rust
let name = "Ada";            // immutable, type inferred (&str)
let mut count = 0;           // mutable
count += 1;
let age: u32 = 36;           // annotated
const MAX_USERS: usize = 100; // compile-time constant, type required
let (x, y) = (3, 4);         // destructuring a tuple
let x = x * 2;               // shadowing: a new x
let big = 1_000_000_u64;     // underscores and a type suffix
let pi = 3.14_f64;
let ok: bool = true;
let letter: char = 'R';      // a Unicode scalar, 4 bytes
let bytes: [u8; 3] = [1, 2, 3]; // fixed-size array
let scores = vec![90, 72, 88]; // Vec<i32>
```

More: [variables and types](/rust-reference/variables-and-types).

## Functions

```rust
fn area(width: f64, height: f64) -> f64 {
    width * height // the last expression is the return value (no semicolon)
}

fn greet(name: &str) {
    println!("Hello, {name}!");
}

fn divide(a: i32, b: i32) -> Option<i32> {
    if b == 0 {
        return None; // early return
    }
    Some(a / b)
}

fn main() {
    greet("Rust");
    println!("{}", area(2.0, 3.5));
    println!("{:?}", divide(7, 2));
}
```

## Control flow

```rust
let n = 7;
let kind = if n % 2 == 0 { "even" } else { "odd" }; // if is an expression

for i in 0..3 { println!("{i}"); }       // 0, 1, 2
for i in (1..=3).rev() { println!("{i}"); } // 3, 2, 1
for (i, s) in ["a", "b"].iter().enumerate() { println!("{i}: {s}"); }

let mut tries = 0;
while tries < 3 { tries += 1; }

let found = loop {
    tries += 1;
    if tries == 10 { break tries * 2; } // loop can return a value
};

'outer: for a in 0..5 {
    for b in 0..5 {
        if a * b == 6 { break 'outer; } // labelled break
    }
}
```

More: [functions and control flow](/rust-reference/functions-and-control-flow).

## Structs, enums and methods

```rust
#[derive(Debug, Clone, PartialEq)]
struct Point { x: f64, y: f64 }

impl Point {
    fn new(x: f64, y: f64) -> Self { Self { x, y } }      // associated function
    fn distance(&self, other: &Point) -> f64 {              // method
        ((self.x - other.x).powi(2) + (self.y - other.y).powi(2)).sqrt()
    }
    fn shift(&mut self, dx: f64) { self.x += dx; }          // changes self
}

#[derive(Debug)]
enum Shape {
    Circle { radius: f64 },
    Rect(f64, f64),
    Empty,
}

fn main() {
    let mut p = Point::new(0.0, 0.0);
    p.shift(3.0);
    println!("{:?} {}", p, p.distance(&Point { x: 3.0, y: 4.0 }));
    let s = Shape::Circle { radius: 1.5 };
    println!("{s:?}");
}
```

More: [structs, enums and methods](/rust-reference/structs-enums-and-methods).

## Pattern matching

```rust
enum Shape { Circle { radius: f64 }, Rect(f64, f64), Empty }

fn area(s: &Shape) -> f64 {
    match s {
        Shape::Circle { radius } => std::f64::consts::PI * radius * radius,
        Shape::Rect(w, h) => w * h,
        Shape::Empty => 0.0,
    }
}

fn describe(n: i32) -> &'static str {
    match n {
        0 => "zero",
        1..=9 => "small",
        x if x < 0 => "negative",
        _ => "big",
    }
}

fn main() {
    let maybe: Option<u32> = Some(3);
    if let Some(n) = maybe { println!("got {n}"); }
    let Some(n) = maybe else { return }; // let-else: bind or leave
    println!("{n} {} {}", area(&Shape::Rect(2.0, 3.0)), describe(-4));
}
```

More: [pattern matching](/rust-reference/pattern-matching).

## Ownership and borrowing

```rust
fn length(s: &str) -> usize { s.len() }       // borrows
fn shout(s: &mut String) { s.push('!'); }     // borrows mutably
fn consume(s: String) { println!("{s}"); }    // takes ownership

fn main() {
    let mut s = String::from("hi");
    println!("{}", length(&s));
    shout(&mut s);
    let t = s.clone();  // a real copy
    consume(s);         // s is moved; using s after this is an error
    println!("{t}");
}
```

More: [ownership and borrowing](/rust-reference/ownership-and-borrowing).

## Errors

```rust
use std::fs;
use std::num::ParseIntError;

fn parse_port(s: &str) -> Result<u16, ParseIntError> {
    let port = s.trim().parse::<u16>()?; // ? returns the error early
    Ok(port)
}

fn main() {
    match parse_port("8080") {
        Ok(p) => println!("port {p}"),
        Err(e) => eprintln!("bad port: {e}"),
    }
    let text = fs::read_to_string("missing.txt").unwrap_or_default();
    let n: i32 = "42".parse().expect("a number"); // panics with this message on failure
    println!("{} {n}", text.len());
}
```

More: [error handling](/rust-reference/error-handling).

## Traits and generics

```rust
use std::fmt::Display;

trait Describe {
    fn describe(&self) -> String;
    fn shout(&self) -> String { self.describe().to_uppercase() } // default method
}

struct Dog;
impl Describe for Dog {
    fn describe(&self) -> String { "a dog".into() }
}

fn print_all<T: Describe>(items: &[T]) {
    for item in items { println!("{}", item.describe()); }
}

fn largest<T: PartialOrd + Copy>(xs: &[T]) -> T {
    let mut best = xs[0];
    for &x in xs { if x > best { best = x; } }
    best
}

fn show(x: impl Display) { println!("[{x}]"); }

fn main() {
    print_all(&[Dog, Dog]);
    println!("{} {}", largest(&[3, 9, 2]), Dog.shout());
    show(4.5);
}
```

More: [traits and generics](/rust-reference/traits-and-generics).

## Closures and iterators

```rust
let nums = vec![1, 2, 3, 4, 5, 6];
let evens: Vec<i32> = nums.iter().filter(|&&n| n % 2 == 0).copied().collect();
let total: i32 = nums.iter().map(|n| n * n).sum();
let words = ["apple", "kiwi", "banana"];
let longest = words.iter().max_by_key(|w| w.len());
let offset = 10;
let add = |n: i32| n + offset; // captures offset
println!("{evens:?} {total} {longest:?} {}", add(5));
```

More: [closures and iterators](/rust-reference/closures-and-iterators).

## Collections and strings

```rust
use std::collections::{HashMap, HashSet};

let mut stock: HashMap<&str, u32> = HashMap::new();
stock.insert("apples", 3);
*stock.entry("pears").or_insert(0) += 5;
let seen: HashSet<char> = "hello".chars().collect();

let mut s = String::from("Hello");
s.push_str(", world");
let upper = s.to_uppercase();
let first_word = s.split(' ').next().unwrap_or("");
let line = format!("{s} has {} chars", s.chars().count());
println!("{stock:?} {} {upper} {first_word} {line}", seen.len());
```

More: [collections](/rust-reference/collections) and [strings](/rust-reference/strings-and-text).

## Modules and crates

```rust
mod geometry {
    pub fn square(x: f64) -> f64 { x * x } // pub: visible outside the module
    fn helper() {}                           // private to geometry
}

use geometry::square;

fn main() {
    println!("{}", square(3.0));
}
```

More: [modules, crates and visibility](/rust-reference/modules-crates-and-visibility).

## Printing and formatting

| Code | Prints |
|---|---|
| `println!("{x}")` | `x` with `Display` |
| `println!("{x:?}")` / `{x:#?}` | `Debug` / pretty `Debug` |
| `{:>8}` `{:<8}` `{:^8}` | right / left / centre in 8 columns |
| `{:08.2}` | zero-padded, 2 decimals: `00003.14` |
| `{:x}` `{:b}` `{:e}` | hex, binary, scientific |
| `{0} {0}` / `{name}` | positional / named argument |
| `eprintln!` | to standard error |
| `format!` | build a `String` instead of printing |
| `dbg!(expr)` | print file, line and value to stderr, then return the value |
