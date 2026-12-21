---
title: Async Rust
group: Language
summary: What async and await do, why you need a runtime, tokio basics, running tasks concurrently with join and spawn, timeouts, select, and the pitfalls of blocking.
---
## The idea

An `async fn` returns a **future**: a value that represents work that hasn't finished. `.await` pauses the current task until the future is ready, letting the thread run other tasks meanwhile. That makes async great for programs that spend their time **waiting** on the network.

Unlike C# and JavaScript, Rust has no built-in runtime. Futures do nothing until a runtime polls them. **tokio** is the one most crates use.

```toml
[dependencies]
tokio = { version = "1", features = ["full"] }
```

```rust
use std::time::Duration;
use tokio::time::sleep;

async fn fetch(id: u32) -> String {
    sleep(Duration::from_millis(100)).await; // stands in for a network call
    format!("item {id}")
}

#[tokio::main] // starts the runtime and runs main as a task
async fn main() {
    let one = fetch(1).await;
    println!("{one}");
}
```

## Concurrency: join and spawn

Awaiting one future after another runs them **in sequence**. To run them at the same time:

```rust
use std::time::{Duration, Instant};
use tokio::time::sleep;

async fn fetch(id: u32) -> String {
    sleep(Duration::from_millis(100)).await;
    format!("item {id}")
}

#[tokio::main]
async fn main() {
    let start = Instant::now();
    let (a, b, c) = tokio::join!(fetch(1), fetch(2), fetch(3)); // all three at once
    println!("{a}, {b}, {c} in about {} ms", start.elapsed().as_millis() / 100 * 100);

    let mut set = tokio::task::JoinSet::new();     // a dynamic number of tasks
    for id in 4..=8 {
        set.spawn(fetch(id));                      // each runs as its own task
    }
    let mut results = Vec::new();
    while let Some(res) = set.join_next().await {
        results.push(res.expect("task panicked"));
    }
    results.sort();
    println!("{results:?}");
}
```

| Tool | Use |
|---|---|
| `tokio::join!(a, b)` | wait for a fixed set of futures, all at once |
| `tokio::try_join!(a, b)` | the same, stopping at the first `Err` |
| `tokio::spawn(fut)` | run a future as an independent task (needs `'static`: move owned data in) |
| `JoinSet` | spawn many tasks and collect results as they finish |
| `futures::stream::iter(..).buffer_unordered(n)` | at most `n` at a time (the `futures` crate) |
| `tokio::sync::Semaphore` | limit concurrency across tasks |

## Timeouts and select

```rust
use std::time::Duration;
use tokio::time::{sleep, timeout};

#[tokio::main]
async fn main() {
    match timeout(Duration::from_millis(50), sleep(Duration::from_secs(5))).await {
        Ok(_) => println!("finished"),
        Err(_) => println!("timed out"),
    }

    tokio::select! { // whichever finishes first; the other is cancelled
        _ = sleep(Duration::from_millis(10)) => println!("fast branch"),
        _ = sleep(Duration::from_millis(500)) => println!("slow branch"),
    }
}
```

## Async channels and shared state

`tokio::sync` has async versions of the usual tools: `mpsc`, `oneshot`, `broadcast`, `watch`, `Mutex`, `RwLock`, `Semaphore`.

```rust
use tokio::sync::mpsc;

#[tokio::main]
async fn main() {
    let (tx, mut rx) = mpsc::channel::<u32>(16); // bounded
    tokio::spawn(async move {
        for n in 1..=3 { tx.send(n).await.unwrap(); }
    });
    while let Some(n) = rx.recv().await {
        println!("got {n}");
    }
}
```

## Pitfalls

> [!PITFALL]
> **Never block inside async code.** `std::thread::sleep`, heavy CPU loops and blocking file or database calls freeze every task on that thread. Use `tokio::time::sleep`, `tokio::fs`, async clients, or move the work off with `tokio::task::spawn_blocking(|| …)`.

- Holding a `std::sync::Mutex` guard across an `.await` makes the future non-`Send` and can deadlock. Drop the guard first, or use `tokio::sync::Mutex`.
- A future that is never awaited never runs (the compiler warns: "futures do nothing unless you `.await` or poll them").
- Async closures `async || { … }` are stable since 1.85, and async functions in traits since 1.75.

See [tokio and reqwest](/rust-reference/tokio-and-reqwest) for HTTP calls.
