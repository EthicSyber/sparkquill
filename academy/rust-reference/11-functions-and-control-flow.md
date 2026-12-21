---
title: Functions and control flow
group: Language
summary: Functions, statements versus expressions, if, match, loop, while and for, ranges, labelled breaks, let chains and early returns.
---
## Functions

```rust
fn add(a: i32, b: i32) -> i32 {
    a + b // no semicolon: this expression is the return value
}

fn log(msg: &str) {          // no return type means it returns ()
    println!("[log] {msg}");
}

fn min_max(xs: &[i32]) -> Option<(i32, i32)> { // return several values in a tuple
    let first = *xs.first()?;                  // ? on an Option returns None early
    Some(xs.iter().fold((first, first), |(lo, hi), &x| (lo.min(x), hi.max(x))))
}

fn main() {
    log(&add(2, 3).to_string());
    println!("{:?}", min_max(&[4, -1, 9]));
}
```

- Parameter types are always written; return types are written unless it's `()`.
- Rust has no default arguments and no overloading. Use separate names (`new`, `with_capacity`), an `Option` parameter, or a builder struct.
- A function's name is `snake_case`; types are `PascalCase`; constants are `SCREAMING_SNAKE_CASE`.

## Statements and expressions

A **statement** ends with `;` and produces `()`. An **expression** produces a value. Adding a `;` turns an expression into a statement, which is the most common cause of "expected `i32`, found `()`":

```rust
fn double(x: i32) -> i32 {
    x * 2   // ✅ returns x * 2
    // x * 2;  ❌ would return ()
}
println!("{}", double(4));
```

## if

```rust
let temp = 23;
if temp > 30 {
    println!("hot");
} else if temp > 15 {
    println!("mild");
} else {
    println!("cold");
}
let coat = if temp < 10 { "yes" } else { "no" }; // both arms must have the same type
println!("{coat}");
```

The condition must be a `bool`; there's no "truthy" `0` or empty string.

## let chains (2024 edition)

Join `let` patterns and conditions with `&&`:

```rust
let input = Some("42");
if let Some(s) = input
    && let Ok(n) = s.parse::<u32>()
    && n > 10
{
    println!("big number {n}");
}
```

## Loops

```rust
for i in 0..5 { print!("{i} "); }        // 0 1 2 3 4 (end excluded)
for i in 0..=5 { print!("{i} "); }       // 0..5 inclusive
for i in (0..10).step_by(3) { print!("{i} "); } // 0 3 6 9
for c in "abc".chars().rev() { print!("{c}"); }
println!();

let names = vec!["ada", "linus"];
for name in &names { println!("{name}"); }  // borrow: names is still usable
for (i, name) in names.iter().enumerate() { println!("{i}: {name}"); }

let mut n = 27u64;
let mut steps = 0;
while n != 1 {
    n = if n % 2 == 0 { n / 2 } else { 3 * n + 1 };
    steps += 1;
}
println!("{steps} steps");
```

`loop` repeats forever until `break`, and `break value` makes the loop an expression:

```rust
let mut attempts = 0;
let code = loop {
    attempts += 1;
    if attempts == 3 {
        break 200;
    }
};
println!("{code} after {attempts}");
```

Labels break or continue an outer loop:

```rust
'rows: for row in 0..10 {
    for col in 0..10 {
        if row * col > 20 { continue 'rows; }
        if row == 8 { break 'rows; }
    }
}
```

> [!NOTE]
> `for x in v` **moves** `v` (you can't use it afterwards). Loop over `&v` to borrow, or `&mut v` to change items in place: `for x in &mut v { *x += 1; }`.

## Early exits

| Code | Leaves |
|---|---|
| `return x;` | the function, with `x` |
| `?` | the function, with the `Err` or `None` |
| `break` / `break value` | the innermost loop |
| `continue` | to the next iteration |
| `let Some(x) = opt else { return; };` | binds `x`, or runs the `else` (which must leave) |
| `std::process::exit(1)` | the whole program, now (destructors don't run) |
