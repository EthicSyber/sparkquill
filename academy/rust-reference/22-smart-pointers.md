---
title: Smart pointers
group: Language
summary: Box, Rc, Arc, Cell, RefCell, Mutex and RwLock, Weak, Cow, and a table for choosing between them.
---
A smart pointer owns data and adds a behaviour: heap allocation, shared ownership, or checking borrows at run time.

## Box: on the heap

```rust
#[derive(Debug)]
enum Expr {
    Num(f64),
    Add(Box<Expr>, Box<Expr>), // a recursive type needs a Box: its size must be known
    Mul(Box<Expr>, Box<Expr>),
}

fn eval(e: &Expr) -> f64 {
    match e {
        Expr::Num(n) => *n,
        Expr::Add(a, b) => eval(a) + eval(b),
        Expr::Mul(a, b) => eval(a) * eval(b),
    }
}

fn main() {
    let e = Expr::Add(Box::new(Expr::Num(2.0)), Box::new(Expr::Mul(Box::new(Expr::Num(3.0)), Box::new(Expr::Num(4.0)))));
    println!("{}", eval(&e)); // 14
}
```

Also use `Box<dyn Trait>` for trait objects and `Box<dyn Error>` for "any error".

## Rc and Arc: several owners

`Rc<T>` (reference counted) lets several parts of a program own the same value. Cloning an `Rc` copies a pointer and bumps a counter; the value is dropped when the last `Rc` goes. `Arc<T>` is the same with an atomic counter, so it's safe across threads.

```rust
use std::rc::Rc;

let config = Rc::new(String::from("theme=dark"));
let for_header = Rc::clone(&config);  // cheap: no copy of the String
let for_footer = Rc::clone(&config);
println!("{} owners, {for_header}", Rc::strong_count(&config));
drop(for_footer);
println!("{} owners", Rc::strong_count(&config));
```

`Rc` and `Arc` only give **shared** (`&`) access. To change the value, combine them with a cell or a lock.

## Cell and RefCell: change through a shared reference

"Interior mutability": the borrow rules are checked at **run time** instead of compile time.

```rust
use std::cell::{Cell, RefCell};
use std::rc::Rc;

let hits = Cell::new(0);          // Copy types: get and set, no references handed out
hits.set(hits.get() + 1);

let log = Rc::new(RefCell::new(Vec::new()));
let writer = Rc::clone(&log);
writer.borrow_mut().push("started");   // a run-time-checked &mut
log.borrow_mut().push("finished");
println!("{} {:?}", hits.get(), log.borrow());
```

> [!PITFALL]
> Calling `borrow_mut()` while another `borrow()` of the same `RefCell` is alive **panics** ("already borrowed"). Keep `RefCell` borrows short, and don't hold one across a call that might borrow again.

## Mutex and RwLock: change across threads

```rust
use std::sync::{Arc, Mutex};
use std::thread;

let total = Arc::new(Mutex::new(0u64));
let handles: Vec<_> = (1..=4).map(|i| {
    let total = Arc::clone(&total);
    thread::spawn(move || {
        *total.lock().unwrap() += i * 10; // the lock is released when the guard is dropped
    })
}).collect();
for h in handles { h.join().unwrap(); }
println!("{}", total.lock().unwrap()); // 100
```

`RwLock` allows many readers *or* one writer; use it when reads far outnumber writes. For a single number, an atomic (`AtomicU64`) is simpler still.

## Weak: break cycles

Two `Rc`s pointing at each other never reach a count of zero, so they leak. Make the back-pointer (child → parent, cache → owner) a `Weak`, and `upgrade()` it when you need it:

```rust
use std::rc::{Rc, Weak};
use std::cell::RefCell;

struct Node { name: String, parent: RefCell<Weak<Node>> }

let root = Rc::new(Node { name: "root".into(), parent: RefCell::new(Weak::new()) });
let leaf = Rc::new(Node { name: "leaf".into(), parent: RefCell::new(Weak::new()) });
*leaf.parent.borrow_mut() = Rc::downgrade(&root);
let parent_name = leaf.parent.borrow().upgrade().map(|p| p.name.clone());
println!("{} -> {parent_name:?}", leaf.name);
```

## Cow: borrow when you can, own when you must

```rust
use std::borrow::Cow;

fn redact(input: &str) -> Cow<'_, str> {
    if input.contains("password") {
        Cow::Owned(input.replace("password", "********")) // allocates only when needed
    } else {
        Cow::Borrowed(input)
    }
}

println!("{} | {}", redact("user=ada"), redact("password=hunter2"));
```

## Choosing

| Need | Single thread | Across threads |
|---|---|---|
| heap allocation, one owner | `Box<T>` | `Box<T>` |
| several owners, read only | `Rc<T>` | `Arc<T>` |
| several owners, and change it | `Rc<RefCell<T>>` | `Arc<Mutex<T>>` / `Arc<RwLock<T>>` |
| a counter or flag | `Cell<T>` | `AtomicUsize`, `AtomicBool` |
| initialise once, lazily | `OnceCell` / `LazyCell` | `OnceLock` / `LazyLock` |
| avoid a cycle | `Weak<T>` | `sync::Weak<T>` |
