---
title: Closures and iterators
group: Language
summary: Closures and how they capture (Fn, FnMut, FnOnce, move), iter versus iter_mut versus into_iter, every common adapter and consumer, and writing your own iterator.
---
## Closures

```rust
let tax_rate = 0.2;
let with_tax = |price: f64| price * (1.0 + tax_rate); // captures tax_rate by reference
let double = |x| x * 2;                                // types inferred from first use
let mut count = 0;
let mut tick = || count += 1;                          // captures count mutably
tick();
tick();
println!("{} {} {count}", with_tax(10.0), double(21));
```

How a closure captures decides which trait it implements:

| Trait | The closure… | Can be called |
|---|---|---|
| `Fn` | only reads what it captures | many times, even shared |
| `FnMut` | changes what it captures | many times, needs `mut` |
| `FnOnce` | moves something it captured out | once |

`move` makes a closure take ownership of what it uses. You need it when the closure outlives the current function, as with threads and returned closures:

```rust
fn make_counter() -> impl FnMut() -> u32 {
    let mut n = 0;
    move || { n += 1; n }
}

fn apply_twice(f: impl Fn(i32) -> i32, x: i32) -> i32 { f(f(x)) }

fn main() {
    let mut next = make_counter();
    println!("{} {} {}", next(), next(), apply_twice(|x| x + 10, 1));
}
```

## Three ways to iterate a collection

| Call | Yields | The collection afterwards |
|---|---|---|
| `v.iter()` / `for x in &v` | `&T` | unchanged, still usable |
| `v.iter_mut()` / `for x in &mut v` | `&mut T` | changed in place |
| `v.into_iter()` / `for x in v` | `T` | moved, gone |

## Adapters (lazy) and consumers

Adapters build a new iterator and do nothing until a **consumer** pulls items through:

```rust
let orders = vec![("ada", 120), ("linus", 45), ("ada", 80), ("grace", 300), ("linus", 15)];

let big: Vec<&str> = orders.iter().filter(|(_, amt)| *amt >= 100).map(|(who, _)| *who).collect();
let total: u32 = orders.iter().map(|(_, amt)| amt).sum();
let ada_count = orders.iter().filter(|(who, _)| *who == "ada").count();
let max = orders.iter().max_by_key(|(_, amt)| *amt);
let any_small = orders.iter().any(|&(_, amt)| amt < 20);
let first_linus = orders.iter().position(|&(who, _)| who == "linus");
println!("{big:?} {total} {ada_count} {max:?} {any_small} {first_linus:?}");
```

| Adapter | Does |
|---|---|
| `map(f)` | transform each item |
| `filter(p)` | keep items where `p` is true |
| `filter_map(f)` | map to `Option`, keep the `Some`s |
| `flat_map(f)` / `flatten()` | map to many items / unnest |
| `enumerate()` | `(index, item)` |
| `zip(other)` | pairs from two iterators |
| `chain(other)` | one after the other |
| `take(n)` / `skip(n)` | first `n` / all but the first `n` |
| `take_while(p)` / `skip_while(p)` | while a condition holds |
| `step_by(n)` | every `n`th item |
| `rev()` | backwards (double-ended iterators) |
| `peekable()` | look at the next item without taking it |
| `windows(n)` / `chunks(n)` | overlapping / non-overlapping groups (on slices) |
| `copied()` / `cloned()` | `&T` → `T` |
| `inspect(f)` | look at each item (debugging) |
| `scan(state, f)` | running state, such as running totals |

| Consumer | Returns |
|---|---|
| `collect()` | a `Vec`, `String`, `HashMap`, `HashSet`, `Result<Vec<_>, _>`… |
| `sum()` / `product()` | a number |
| `count()` | `usize` |
| `min()` / `max()` / `min_by_key(f)` / `max_by(f)` | `Option` |
| `fold(init, f)` / `reduce(f)` | one combined value |
| `any(p)` / `all(p)` | `bool` |
| `find(p)` / `position(p)` | `Option` of the item / its index |
| `last()` / `nth(n)` | `Option` |
| `for_each(f)` | `()` |
| `partition(p)` | two collections |
| `unzip()` | two collections from pairs |

## collect into different things

```rust
use std::collections::{HashMap, HashSet, BTreeMap};

let words = ["apple", "bob", "kayak", "apple", "zebra"];
let unique: HashSet<&str> = words.iter().copied().collect();
let lengths: HashMap<&str, usize> = words.iter().map(|w| (*w, w.len())).collect();
let joined: String = words.iter().map(|w| w.to_uppercase()).collect::<Vec<_>>().join(", ");
let mut counts: BTreeMap<&str, u32> = BTreeMap::new();
for w in words { *counts.entry(w).or_default() += 1; }
let (palindromes, others): (Vec<&str>, Vec<&str>) =
    words.iter().partition(|w| w.chars().eq(w.chars().rev()));
println!("{} {:?} {joined}\n{counts:?}\n{palindromes:?} {others:?}", unique.len(), lengths.get("bob"));
```

## Writing your own iterator

Implement `Iterator` (one method, `next`) and you get every adapter for free:

```rust
struct Fibonacci { a: u64, b: u64 }

impl Iterator for Fibonacci {
    type Item = u64;
    fn next(&mut self) -> Option<u64> {
        let current = self.a;
        (self.a, self.b) = (self.b, self.a.checked_add(self.b)?); // stops instead of overflowing
        Some(current)
    }
}

fn main() {
    let evens: Vec<u64> = Fibonacci { a: 0, b: 1 }.filter(|n| n % 2 == 0).take(6).collect();
    println!("{evens:?}"); // [0, 2, 8, 34, 144, 610]
    let from_fn = std::iter::successors(Some(1u32), |n| (*n < 100).then(|| n * 3));
    println!("{:?}", from_fn.collect::<Vec<_>>()); // [1, 3, 9, 27, 81, 243]
}
```

> [!TIP]
> Iterator chains compile to the same machine code as hand-written loops. Use whichever reads better; for more than three or four steps, a `for` loop is often clearer.
