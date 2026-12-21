---
title: Lifetimes
group: Language
summary: What lifetime annotations like 'a mean, the elision rules that let you skip them, structs that hold references, and 'static.
---
Every reference has a **lifetime**: the stretch of code in which it is valid. The compiler works most of them out itself. You write them (`'a`) only when a function or struct relates several references and the compiler can't guess how.

## The classic example

```rust
// does not compile
fn longer(a: &str, b: &str) -> &str { // error[E0106]: missing lifetime specifier
    if a.len() >= b.len() { a } else { b }
}
```

The result borrows from `a` *or* `b`, so the compiler needs to know how long it may live. Say "the result lives as long as both inputs":

```rust
fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

fn main() {
    let x = String::from("rustacean");
    let result;
    {
        let y = String::from("crab");
        result = longer(&x, &y);
        println!("{result}"); // fine: y is still alive
    }
}
```

A lifetime annotation **doesn't change** how long anything lives. It describes a relationship so the compiler can check every caller.

## Elision: when you can skip them

The compiler fills in lifetimes with three rules:

1. Each reference parameter gets its own lifetime.
2. If there is exactly **one** input lifetime, the output gets it: `fn first_word(s: &str) -> &str`.
3. In a method with `&self` or `&mut self`, the output gets `self`'s lifetime.

So you only write lifetimes when there are several reference inputs and a reference output that isn't from `self`.

## Structs that hold references

A struct that borrows needs a lifetime parameter, and can't outlive what it borrows:

```rust
struct Highlight<'a> {
    line: &'a str,
    start: usize,
}

impl<'a> Highlight<'a> {
    fn text(&self) -> &'a str { &self.line[self.start..] }
}

fn main() {
    let log = String::from("ERROR disk full");
    let h = Highlight { line: &log, start: 6 };
    println!("{}", h.text());
}
```

> [!TIP]
> When you're learning, prefer structs that **own** their data (`String`, `Vec<T>`). Borrowing structs are an optimisation for parsers and views; reach for them when you have a reason.

## 'static

`'static` means "can live for the whole program". String literals are `&'static str` because they're baked into the binary. A **type** with a `'static` bound (`T: 'static`) means it holds no short-lived borrows, which `thread::spawn` requires:

```rust
fn label() -> &'static str { "constant text" }

let owned = String::from("moved into the thread");
let handle = std::thread::spawn(move || owned.len()); // owned data is 'static
println!("{} {}", label(), handle.join().unwrap());
```

> [!PITFALL]
> If the compiler suggests adding `'static` to fix an error, it is usually the wrong fix. It means "borrow for ever", which you rarely want. Own the data or shorten the borrow instead.

## Reading lifetime syntax

| Syntax | Means |
|---|---|
| `&'a T` | a reference valid for `'a` |
| `fn f<'a>(x: &'a T) -> &'a U` | the result borrows from `x` |
| `struct S<'a> { r: &'a str }` | `S` can't outlive what `r` points to |
| `T: 'a` | `T` contains no references shorter than `'a` |
| `'_` | "some lifetime, infer it": `impl Display for Wrapper<'_>` |
| `'static` | the whole program |
