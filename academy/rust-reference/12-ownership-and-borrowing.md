---
title: Ownership and borrowing
group: Language
summary: The three ownership rules, moves, Copy and Clone, shared and mutable references, slices, and how to get past the borrow checker's most common complaints.
---
Ownership is how Rust frees memory without a garbage collector and without you calling `free`. It is the one idea that makes Rust different, so it's worth reading this page twice.

## The three rules

1. Every value has exactly **one owner** (a variable, a field, a collection slot).
2. When the owner goes **out of scope**, the value is **dropped** (its memory freed, its file closed).
3. Ownership can be **moved** to a new owner, after which the old one can't be used.

```rust
{
    let s = String::from("hello"); // s owns the String's heap memory
    println!("{s}");
}                                  // s goes out of scope: the String is dropped here
```

## Moves

Assigning or passing a heap-owning value **moves** it:

```rust
// does not compile
let a = String::from("hi");
let b = a;          // ownership moves to b
println!("{a}");    // error[E0382]: borrow of moved value: `a`
```

```rust
fn take(s: String) { println!("took {s}"); } // s is dropped at the end of take

fn main() {
    let name = String::from("Ada");
    take(name);          // moved into take
    // println!("{name}"); // error: value used after move
    let back = give();   // a return value moves out to the caller
    println!("{back}");
}

fn give() -> String { String::from("yours now") }
```

## Copy and Clone

Small types that live entirely on the stack implement **`Copy`**: they are copied, not moved, so the old variable stays usable. That covers integers, floats, `bool`, `char`, shared references `&T`, and tuples or arrays made only of `Copy` types.

```rust
let x = 5;
let y = x;           // copied
println!("{x} {y}"); // both fine

let s1 = String::from("data");
let s2 = s1.clone(); // an explicit, possibly expensive, deep copy
println!("{s1} {s2}");
```

Your own types can opt in with `#[derive(Clone, Copy)]` if all their fields are `Copy`.

## Borrowing: references

Most of the time you don't want to give a value away; you want to **lend** it. A reference borrows without taking ownership:

```rust
fn word_count(text: &str) -> usize {        // borrows, read-only
    text.split_whitespace().count()
}

fn add_signature(text: &mut String) {      // borrows, read-write
    text.push_str("\n-- sent from Rust");
}

fn main() {
    let mut note = String::from("ship it today");
    println!("{}", word_count(&note));     // lend
    add_signature(&mut note);              // lend mutably
    println!("{note}");                    // still the owner
}
```

## The borrowing rule

At any one time, a value can have **either**:

- any number of **shared** references `&T`, **or**
- exactly **one mutable** reference `&mut T`,

and every reference must be valid (it can't outlive the value).

```rust
// does not compile
let mut v = vec![1, 2, 3];
let first = &v[0];     // shared borrow...
v.push(4);             // error[E0502]: cannot borrow `v` as mutable because it is also borrowed as immutable
println!("{first}");   // ...still in use here
```

Why: `push` might reallocate the vector, which would leave `first` pointing at freed memory. The fix is to finish with the shared borrow first, or copy the value out:

```rust
let mut v = vec![1, 2, 3];
let first = v[0];      // copy the i32 out; no borrow kept
v.push(4);
println!("{first} {v:?}");
```

A borrow lasts until its **last use**, not until the end of the block ("non-lexical lifetimes"), so this is fine:

```rust
let mut s = String::from("a");
let r = &s;
println!("{r}");     // last use of r
s.push('b');         // OK: r is no longer live
println!("{s}");
```

## Slices

A slice borrows part of a collection: `&str` for strings, `&[T]` for arrays and vectors. Take slices as parameters so callers can pass more kinds of data:

```rust
fn sum(xs: &[i32]) -> i32 { xs.iter().sum() }
fn first_word(s: &str) -> &str { s.split(' ').next().unwrap_or("") }

let v = vec![1, 2, 3, 4];
let arr = [10, 20];
println!("{} {} {}", sum(&v), sum(&v[1..3]), sum(&arr));
let owned = String::from("hello world");
println!("{} {}", first_word(&owned), first_word("literal too"));
```

> [!TIP]
> Parameters: take `&str` not `&String`, `&[T]` not `&Vec<T>`, `&Path` not `&PathBuf`. Return owned values (`String`, `Vec<T>`) when you create new data.

## Choosing a parameter type

| You need to… | Take | Caller writes |
|---|---|---|
| read it | `&T` / `&str` / `&[T]` | `f(&x)` |
| change it in place | `&mut T` | `f(&mut x)` |
| keep it (store it in a struct, send it to a thread) | `T` (owned) | `f(x)` or `f(x.clone())` |
| maybe keep it | `impl Into<String>` | `f("text")` or `f(s)` |

## Getting unstuck

| Compiler says | Usually do |
|---|---|
| use of moved value | borrow (`&x`) instead of moving, or `.clone()` if you really need two copies |
| cannot borrow as mutable because it is also borrowed as immutable | finish using the shared reference first; copy the value out; split the work into two steps |
| cannot borrow as mutable more than once | use one `&mut` at a time; for two elements of a slice use `split_at_mut` or `get_disjoint_mut` |
| returns a reference to data owned by the current function | return the owned value (`String`, `Vec`) instead of a reference |
| borrowed value does not live long enough | make the owner live longer (declare it earlier), or own the data |
| cannot move out of index / borrowed content | `.clone()`, `std::mem::take(&mut v[i])`, or iterate by reference |

More in [compiler errors](/rust-reference/compiler-errors). When data really needs several owners, see [smart pointers](/rust-reference/smart-pointers) (`Rc`, `Arc`).
