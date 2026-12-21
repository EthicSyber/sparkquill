---
title: Compiler errors, decoded
group: Troubleshooting
summary: The Rust compiler errors you will meet most often, what each one really means, and the usual fix, with the exact messages from Rust 1.100.
---
Rust's compiler is strict but helpful. Read the **whole** message: the `help:` and `note:` lines usually say exactly what to do. For a long explanation with examples, run `rustc --explain E0382`.

## Ownership and borrowing

| Error | Message starts | Means | Usual fix |
|---|---|---|---|
| **E0382** | borrow of moved value: `v` | you used a value after moving it | borrow with `&v` instead of moving; or `.clone()`; or restructure so the move comes last |
| **E0499** | cannot borrow `s` as mutable more than once at a time | two `&mut` to the same value alive together | finish with one before taking the other; for two slice elements use `split_at_mut` |
| **E0502** | cannot borrow `v` as mutable because it is also borrowed as immutable | a `&` is still in use when you take `&mut` | copy the value out, or end the shared borrow first (often: changing a `Vec` while looping over it, so collect changes and apply them after the loop) |
| **E0505** | cannot move out of `x` because it is borrowed | a move while a reference to it is alive | use the reference first, or clone |
| **E0507** | cannot move out of index of `Vec<String>` | `let s = v[0];` tries to take the `String` out | borrow `&v[0]`, `.clone()`, or `std::mem::take(&mut v[0])` |
| **E0597** | `s` does not live long enough | a reference outlives the value it points to | declare the owner in an outer scope, or store an owned value |
| **E0106** | missing lifetime specifier | a returned reference could come from several inputs | add `<'a>` (see [lifetimes](/rust-reference/lifetimes)), or return an owned `String` |
| **E0515** | cannot return reference to local variable | returning `&` to something the function owns | return the owned value itself |
| **E0373** | closure may outlive the current function, but it borrows `s` | a thread or task borrows a local | write `move \|\|`, or use `thread::scope` |
| **E0384** | cannot assign twice to immutable variable `x` | changing a `let` binding | `let mut x` |
| **E0596** | cannot borrow `v` as mutable, as it is not declared as mutable | calling a `&mut self` method on a non-`mut` binding | `let mut v` |

The classic E0502, changing a vector while looping over it:

```rust
// does not compile
let mut v = vec![1, 2];
for x in &v {
    v.push(*x); // error[E0502]: cannot borrow `v` as mutable because it is also borrowed as immutable
}
```

```rust
let mut v = vec![1, 2];
let extra: Vec<i32> = v.iter().map(|x| x * 10).collect(); // read first
v.extend(extra);                                          // then change
println!("{v:?}");
```

## Types

| Error | Message starts | Means | Usual fix |
|---|---|---|---|
| **E0308** | mismatched types: expected `i32`, found `&str` | a value of the wrong type | convert (`.parse()`, `.to_string()`, `as`, `.into()`) |
| **E0308** | mismatched types: expected `i32`, found `()` | the last line of a function ends with `;` | remove the semicolon so it's the return value |
| **E0277** | the trait bound `f64: Ord` is not satisfied | the type lacks a trait the code needs | implement or derive it, or use another method (`sort_by(\|a, b\| a.total_cmp(b))` for floats) |
| **E0277** | `P` doesn't implement `std::fmt::Display` | `{}` on a type without `Display` | use `{:?}` with `#[derive(Debug)]`, or implement `Display` |
| **E0277** | the `?` operator can only be used in a function that returns `Result` or `Option` | `?` inside a function returning `()` | make it return `Result<(), E>` (`main` too) |
| **E0277** | `Rc<i32>` cannot be sent between threads safely | non-thread-safe type sent to a thread | `Arc` instead of `Rc`, `Mutex` instead of `RefCell` |
| **E0282** / **E0283** | type annotations needed | the compiler can't pick a type (often `collect` or `parse`) | `let v: Vec<_> = …collect();` or `parse::<u32>()` |
| **E0599** | no method named `x` found | wrong type, a missing `use` of a trait, or a missing Cargo feature | check the type; `use std::io::Write;`; enable the feature |
| **E0425** / **E0433** | cannot find value / cannot find module or crate | a typo, a missing `use`, or a crate not in `Cargo.toml` | fix the name; `cargo add crate` |
| **E0004** | non-exhaustive patterns: `E::B` not covered | a `match` misses a case | add the arm (or `_ =>` if you really mean "everything else") |

## Reading a borrow error

```text
error[E0502]: cannot borrow `v` as mutable because it is also borrowed as immutable
 --> src/main.rs:4:9
  |
3 |       for x in &v {
  |       -        --
  |       |        |
  |       |        immutable borrow occurs here
  |  _____|        immutable borrow later used here
  | |
4 | |         v.push(*x);
  | |         ^^^^^^^^^^ mutable borrow occurs here
5 | |     }
  | |_____- this for loop borrows `v` immutably, preventing mutation within its body
```

Read the labels in order: **where** the first borrow starts (`&v`), **where** it's still in use (the whole loop), and **where** the conflicting one happens (`push`). The last line even names the cause. The fix is nearly always to move the conflicting line outside that span.

## Warnings worth fixing

| Warning | Means |
|---|---|
| unused variable `x` | delete it, or name it `_x` if it's needed for its side effect |
| unused `Result` that must be used | an error is being ignored: handle it, or `let _ = …;` on purpose |
| unused import | delete the `use` |
| variable does not need to be mutable | delete `mut` |
| unreachable pattern | an earlier arm already matches everything this one would |

`cargo fix` applies the compiler's machine-applicable suggestions; `cargo clippy --fix` does the same for Clippy's.
