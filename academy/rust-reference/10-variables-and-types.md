---
title: Variables and types
group: Language
summary: let, mut, const and static, shadowing, every scalar type, tuples and arrays, integer overflow, and converting between types.
---
## Bindings

```rust
let x = 5;           // immutable
let mut y = 10;      // mutable
y += x;
let z: i64;          // declared now, assigned once later
z = 3;
let x = "now a string"; // shadowing: a new binding that hides the old x
println!("{x} {y} {z}");
```

Shadowing is handy for "same thing, new form": `let input = input.trim();` or `let n: u32 = n.parse()?;`.

```rust
const SECONDS_PER_DAY: u64 = 24 * 60 * 60; // inlined everywhere; computed at compile time
static GREETING: &str = "hello";           // one fixed address for the whole program
println!("{SECONDS_PER_DAY} {GREETING}");
```

Use `const` for values; `static` is for the rare case you need one address (and `static mut` needs `unsafe`, so avoid it; use an atomic or `Mutex` instead).

## Scalar types

| Type | Size | Range / notes |
|---|---|---|
| `i8` `i16` `i32` `i64` `i128` | 1–16 bytes | signed; `i32` is the default integer |
| `u8` `u16` `u32` `u64` `u128` | 1–16 bytes | unsigned; `u8` is a byte |
| `isize` `usize` | pointer size | `usize` indexes collections and holds lengths |
| `f32` `f64` | 4 / 8 bytes | `f64` is the default float |
| `bool` | 1 byte | `true` / `false` |
| `char` | 4 bytes | one Unicode scalar value: `'a'`, `'é'`, `'🦀'` |
| `()` | 0 bytes | "unit": no meaningful value |

Literals: `98_222`, `0xff`, `0o77`, `0b1111_0000`, `b'A'` (a `u8`), `1e6`, `2.5f32`, `7u8`.

## Integer overflow

In debug builds, overflow **panics**; in release builds it wraps silently. When overflow is possible, say what you want:

```rust
let a: u8 = 250;
println!("{:?}", a.checked_add(10));    // None
println!("{}", a.wrapping_add(10));     // 4
println!("{}", a.saturating_add(10));   // 255
println!("{:?}", a.overflowing_add(10)); // (4, true)
```

## Tuples and arrays

```rust
let pair: (i32, &str) = (1, "one");
let (num, word) = pair;            // destructure
println!("{} {}", pair.0, pair.1); // or index by position
let grid = [[0u8; 3]; 2];          // 2 rows of 3 zeros
let days = ["Mon", "Tue", "Wed"];  // [&str; 3]
println!("{num} {word} {} {}", grid.len(), days[1]);
let first_two = &days[..2];        // a slice: &[&str]
println!("{first_two:?}");
```

Arrays have a fixed length that is part of their type (`[i32; 3]`). When the length changes at run time, use a `Vec`.

## Type inference and annotations

Rust infers most types. Annotate when there's a choice to make:

```rust
let n: u64 = "42".parse().unwrap();   // parse into what? say so on the binding...
let m = "42".parse::<u64>().unwrap(); // ...or with the turbofish
let v: Vec<String> = Vec::new();      // an empty Vec needs its element type
println!("{n} {m} {}", v.len());
```

## Converting between types

| From → to | Use |
|---|---|
| number → wider number | `u64::from(x)` or `x.into()` (can't fail) |
| number → narrower number | `u8::try_from(x)?` (fails if it doesn't fit) |
| any number → any number, truncating | `x as u8` (no check: `300 as u8` is 44) |
| float → int | `f.round() as i64` (`as` saturates at the limits; `NaN` becomes 0) |
| string → number | `"7".parse::<i32>()` → `Result` |
| number → string | `n.to_string()` or `format!("{n}")` |
| `&str` → `String` | `s.to_string()`, `String::from(s)`, `s.to_owned()`, `s.into()` |
| `String` → `&str` | `&s` or `s.as_str()` |
| `char` → digit | `c.to_digit(10)` → `Option<u32>` |

```rust
let big: i64 = 300;
let byte = u8::try_from(big);         // Err(TryFromIntError(()))
let wrapped = big as u8;              // 44: as truncates
let wide: f64 = f64::from(7u32);
println!("{byte:?} {wrapped} {wide}");
```

> [!PITFALL]
> `as` never fails, so it can silently lose data. Prefer `From`/`TryFrom` for integers, and keep `as` for float ↔ int and for when truncation is what you want.
