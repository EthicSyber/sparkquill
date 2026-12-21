---
title: Threads and concurrency
group: Language
summary: Spawning threads, scoped threads, channels, Mutex and atomics, Send and Sync, data parallelism with rayon, and lazily initialised globals.
---
Rust's ownership rules make **data races a compile error**. If shared data isn't protected, the program won't build.

## Spawning a thread

```rust
use std::thread;
use std::time::Duration;

let handle = thread::spawn(|| {
    for i in 1..=3 {
        println!("worker {i}");
        thread::sleep(Duration::from_millis(10));
    }
    42 // a thread can return a value
});
let answer = handle.join().expect("the worker panicked"); // wait for it
println!("worker returned {answer}");
```

A spawned thread may outlive the function that started it, so its closure must own everything it uses: write `move ||`.

## Scoped threads: borrow local data

`thread::scope` guarantees every thread ends before the scope does, so threads can **borrow** local variables:

```rust
use std::thread;

let data = vec![3, 1, 4, 1, 5, 9, 2, 6];
let (left, right) = data.split_at(data.len() / 2);
let (a, b) = thread::scope(|s| {
    let t1 = s.spawn(|| left.iter().sum::<i32>());
    let t2 = s.spawn(|| right.iter().sum::<i32>());
    (t1.join().unwrap(), t2.join().unwrap())
});
println!("{a} + {b} = {}", a + b);
```

## Channels: pass messages

```rust
use std::sync::mpsc;
use std::thread;

let (tx, rx) = mpsc::channel();
for id in 0..3 {
    let tx = tx.clone();                 // one sender per producer
    thread::spawn(move || {
        tx.send(format!("result from worker {id}")).unwrap();
    });
}
drop(tx);                                // close our copy so the loop below ends
let mut results: Vec<String> = rx.iter().collect(); // receives until every sender is gone
results.sort();
println!("{results:#?}");
```

`mpsc` means "many producers, single consumer". `mpsc::sync_channel(n)` gives a bounded channel that blocks senders when it's full, which is a simple way to apply back-pressure.

## Shared state: Mutex and atomics

```rust
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::thread;

let counter = Arc::new(AtomicUsize::new(0));
let names = Arc::new(Mutex::new(Vec::new()));
thread::scope(|s| {
    for i in 0..4 {
        let (counter, names) = (Arc::clone(&counter), Arc::clone(&names));
        s.spawn(move || {
            counter.fetch_add(1, Ordering::Relaxed);
            names.lock().unwrap().push(format!("t{i}"));
        });
    }
});
let mut names = names.lock().unwrap().clone();
names.sort();
println!("{} {:?}", counter.load(Ordering::Relaxed), names);
```

> [!PITFALL]
> A `Mutex` guard holds the lock until it's dropped. Don't keep a guard alive while doing slow work or while taking a second lock in a different order in another thread: that's how deadlocks happen. Copy what you need out, then let the guard go.

## Send and Sync

| Trait | Means | Not implemented by |
|---|---|---|
| `Send` | can be **moved** to another thread | `Rc<T>`, raw pointers |
| `Sync` | can be **shared** (`&T`) between threads | `Cell<T>`, `RefCell<T>`, `Rc<T>` |

Both are automatic: a struct is `Send` if all its fields are. The compiler message "`Rc<…>` cannot be sent between threads safely" means: use `Arc` instead.

## Data parallelism with rayon

For "do this to every item, using all cores", the **rayon** crate turns `iter()` into `par_iter()`:

```rust
use rayon::prelude::*;

let total: u64 = (1..=1_000_000u64).into_par_iter().filter(|n| n % 7 == 0).map(|n| n * 2).sum();
let mut words = vec!["pear", "fig", "apple", "kiwi"];
words.par_sort_unstable();
println!("{total} {words:?}");
```

## Globals initialised once

```rust
use std::collections::HashMap;
use std::sync::LazyLock;

static PORTS: LazyLock<HashMap<u16, &'static str>> = LazyLock::new(|| {
    HashMap::from([(22, "ssh"), (80, "http"), (443, "https")]) // runs on first use, thread-safe
});

fn main() {
    println!("{:?}", PORTS.get(&22));
}
```

## Threads or async?

| Use | When |
|---|---|
| threads (`std::thread`, rayon) | CPU-heavy work, a handful of blocking jobs |
| async (tokio) | thousands of network connections or requests mostly waiting on I/O |

See [async](/rust-reference/async).
