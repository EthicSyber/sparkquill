---
title: "F3.6: Fast, and proven"
group: "Level 3: Engine (cinderloop)"
summary: "Put level 2's server on your own runtime and race tokio. Find out where the time goes, give each thread its own queue, let idle threads steal, and check every rule in CI."
tags: [rust, performance, concurrency]
---
## What you'll build

The server from level 2, on the runtime from level 3, against the version with `tokio`. Requests per second, on four threads, with the real `redis-benchmark`:

```text
                                 F3.5      now    tokio
one client                     19,500   28,800   29,200
50 clients                    140,000  178,000  139,000
50 clients, 16 SET at once      1.4 M    1.5 M    2.0 M
50 clients, 16 GET at once      2.1 M    2.5 M    1.9 M
```

That's no typo. In a benchmark this simple, about 1,500 lines of your own keep up with `tokio`. At the end of this lesson, you'll also know why you should use `tokio` anyway.

## What you'll learn

- Why a design that keeps the network out of the protocol pays off
- Counting **hops** between threads, and removing them
- One queue for each thread, and **work stealing**
- Waking exactly as many threads as needed
- **Fairness**: what a task that never waits does to all the others
- Miri, loom and the thread sanitizer in CI, and what each of them can't see

## Step 1: the move

Put a new program next to the two others:

```bash
cargo new cinderwire && cd cinderwire
cargo add --path ../cinderloop
cargo add --path ../emberwire
```

```rust
//! Level 2's server, on a runtime of our own. Its protocol and its data never knew about `tokio`.

use cinderloop::net::{TcpListener, TcpStream};
use cinderloop::time::{Elapsed, sleep, timeout};
use cinderloop::{Runtime, spawn};
use emberwire::Progress;
use emberwire::command::Command;
use emberwire::db::{Db, now};
use emberwire::resp::Reply;
use std::io;
use std::sync::{Arc, Mutex};
use std::time::Duration;

fn main() -> io::Result<()> {
    let threads = std::env::args().nth(1).and_then(|n| n.parse().ok());
    let runtime = Runtime::new(threads.unwrap_or(4))?;
    runtime.block_on(async {
        let listener = TcpListener::bind("127.0.0.1:6381")?;
        println!("listening on {}", listener.local_addr()?);
        let db = Arc::new(Mutex::new(Db::default()));
        spawn(sweep(Arc::clone(&db)));
        loop {
            let (stream, address) = listener.accept().await?;
            let db = Arc::clone(&db);
            spawn(async move {
                if let Err(error) = talk(stream, &db).await {
                    eprintln!("{address}: {error}");
                }
            });
        }
    })
}

async fn sweep(db: Arc<Mutex<Db>>) {
    loop {
        sleep(Duration::from_millis(100)).await;
        db.lock().unwrap().sweep(now(), 500);
    }
}

async fn talk(stream: TcpStream, db: &Mutex<Db>) -> io::Result<()> {
    let mut chunk = vec![0; 16 * 1024];
    let (mut input, mut out) = (Vec::new(), Vec::new());
    let mut need = 1;
    loop {
        while input.len() < need {
            let read = timeout(Duration::from_secs(300), stream.read(&mut chunk));
            match read.await.map_err(too_slow)?? {
                0 => return Ok(()),
                len => input.extend_from_slice(&chunk[..len]),
            }
        }
        let progress = {
            let mut db = db.lock().unwrap();
            let now = now();
            emberwire::answer(&input, &mut out, |command, out| match command {
                Command::Ping(None) => out.simple("PONG"),
                Command::Ping(Some(text)) => out.bulk(text),
                Command::Data(data) => db.run(data, now, out),
                _ => out.error("ERR not in this version"),
            })
        };
        let used = match progress {
            Ok(Progress { used, need: more }) => {
                need = more;
                used
            }
            Err(error) => {
                out.error(&format!("ERR {error}"));
                return stream.write_all(&out).await;
            }
        };
        let write = timeout(Duration::from_secs(10), stream.write_all(&out));
        write.await.map_err(too_slow)??;
        out.clear();
        input.drain(..used);
    }
}

fn too_slow(_: Elapsed) -> io::Error {
    io::ErrorKind::TimedOut.into()
}
```

The parser, the commands, the data and the expiry are used **unchanged**. In F2.1, the protocol was written as functions over bytes, without a network. Then it was a nice way to test. Now you change the whole engine underneath, and not one line of it has to know.

(Publish and subscribe, the journal and the password are missing in this version. They use `tokio`'s own tools and would have to be moved one by one.)

## Step 2: where does the time go?

With one client, the first version was a third slower than `tokio`: 19,500 against 29,200. There's no waiting for a lock with one client. So what is it? Follow one request:

```text
driver's thread:  epoll says "news" ─▶ wakes the task ─▶ wakes a thread
worker's thread:  gets up ─▶ polls the task ─▶ reads, answers ─▶ sleeps
```

Two threads for one request. Waking up a thread costs several microseconds, which is more than all the work for a `GET`. This is called a **hop**.

So why have a driver thread at all? **Whoever has nothing to do could wait for the network.** When news arrives, it's awake already, and it runs the task itself. No hop.

And with many tasks, there's a second problem. All threads share one queue. Spawning 300,000 tasks and waiting for them:

```text
                       F3.5       now     tokio
spawn and join       8.3 µs    1.2 µs    0.4 µs
100 tasks take turns 368 ns    203 ns     58 ns
```

8.3 microseconds for a task that does nothing! Four threads fight for one lock, and each new task wakes a thread that finds the queue empty again.

## Step 3: a queue for each thread

```rust
/// Tasks that can run now.
type Ready = Ring<Arc<dyn Run>>;

/// What the threads share.
///
/// Locks are always taken in this order: first `shared`, then one of `own`. Never two of `own`.
pub(crate) struct Pool {
    driver: Arc<Driver>,
    /// One queue for each thread. Only an idle thread looks into another one's.
    own: Box<[Mutex<Ready>]>,
    shared: Mutex<Shared>,
    arrived: Condvar,
    /// How many threads have nothing to do, and wait or are about to.
    idle: AtomicUsize,
    /// How many are looking for something in all queues. As long as there is one, nobody else
    /// has to be woken.
    searching: AtomicUsize,
    /// All tasks that aren't done, to end them when the runtime ends.
    tasks: [Mutex<HashMap<u64, Weak<dyn Run>>>; 16],
    next_id: AtomicU64,
}
```

- Each thread has **its own** queue. A task that wakes another one puts it there. That's good for speed, since the other one probably needs the same data, and it's still in this core's memory.
- What comes from outside goes into the shared queue.
- Each own queue still has a `Mutex`. Nearly always, only its owner uses it, and a lock that nobody else wants costs about as much as the atomics you'd use instead. `tokio` has a lock-free queue there. We could measure whether it's worth it, once something else isn't slower.

```rust
pub fn push(&self, task: Arc<dyn Run>) {
    // The caller can also be a thread of another runtime.
    match PLACE.get().filter(|place| ptr::eq(place.pool, self)) {
        None => lock(&self.shared).ready.push_back(task),
        Some(place) => {
            lock(&self.own[place.n]).push_back(task);
            if place.driving {
                // As soon as it's back, this thread looks at its queue.
                return;
            }
        }
    }
    self.call_one();
}

/// Wakes a thread, unless all are busy or one is already looking for work.
fn call_one(&self) {
    // The other side is in `wait`: "I'm idle", a fence, a look at the queues.
    fence(Ordering::SeqCst);
    if self.idle.load(Ordering::Relaxed) == 0 || self.searching.load(Ordering::Relaxed) > 0 {
        return;
    }
    let mut shared = lock(&self.shared);
    if shared.sleeping > shared.called {
        shared.called += 1;
        // On behalf of the one that wakes up, so that the next `push` doesn't call as well.
        self.searching.fetch_add(1, Ordering::Relaxed);
        self.arrived.notify_one();
    } else if shared.driver == Driving::Waiting {
        // It's on its way back, so nobody has to interrupt it again.
        shared.driver = Driving::Looking;
        self.driver.interrupt();
    }
}
```

The comparison with `place.pool` deserves a word. The first version didn't have it, and all the tests were green. Then came a test with **two** runtimes that talk to each other:

```text
thread 'cinderloop-2' panicked at src/runtime.rs:66:40:
index out of bounds: the len is 1 but the index is 2
```

Thread 2 of the large runtime woke a task of the small one, and wanted to put it into "its own" queue, in the wrong pool. A thread-local variable is a global variable in disguise. Whenever you use one, ask what happens if there are two of the thing that it stands for.

## Step 4: steal

One thread has a hundred tasks, and three have none. Then the idle ones help themselves:

```rust
/// Takes half of what another thread has, or something from outside.
fn search(&self, n: usize) -> Option<Arc<dyn Run>> {
    self.searching.fetch_add(1, Ordering::Relaxed);
    self.search_on(n)
}

/// The same for a thread that counts as searching already.
fn search_on(&self, n: usize) -> Option<Arc<dyn Run>> {
    let mut found = lock(&self.shared).ready.pop_front();
    for other in (1..self.own.len()).map(|k| (n + k) % self.own.len()) {
        if found.is_some() {
            break;
        }
        let mut queue = lock(&self.own[other]);
        let half = queue.len().div_ceil(2);
        let mut loot: Vec<_> = (0..half).filter_map(|_| queue.pop_front()).collect();
        drop(queue);
        found = loot.pop();
        let mut own = lock(&self.own[n]);
        loot.into_iter().for_each(|task| own.push_back(task));
    }
    let was_last = self.searching.fetch_sub(1, Ordering::SeqCst) == 1;
    // Whoever pushed meanwhile has relied on us. But now we're busy, so it's another one's turn.
    if was_last && found.is_some() {
        self.call_one();
    }
    found
}
```

A thief takes **half**. If it took one, it would be back at once. If it took everything, the victim would have to go stealing next. With half, the work spreads out quickly.

Look at the lock in `search_on`. The loot is put into a `Vec` first, then the victim's lock is given back, and only then is the own one taken. If a thread held both, two threads that steal from each other would wait for each other for ever.

## Step 5: how many should wake up?

A hundred tasks arrive at once. Wake up all threads? Or one for each task? `searching` answers this: **as long as somebody is looking, nobody else is woken.** If the one who's looking finds something, it wakes the next one, because there may be more. So the number of threads grows step by step, as long as there's work. And a single task wakes at most one thread.

```rust
/// Waits until there's something to do: with the driver, or asleep. `false` if the runtime has
/// ended.
fn wait(&self, n: usize, events: &mut Events) -> bool {
    let mut shared = lock(&self.shared);
    let driving = shared.driver == Driving::Nobody;
    if driving {
        shared.driver = Driving::Waiting;
    } else {
        shared.sleeping += 1;
    }
    self.idle.fetch_add(1, Ordering::Relaxed);
    // The other side is in `call_one`. Either it sees that we're idle, or we see its task here.
    fence(Ordering::SeqCst);
    let nothing = shared.ready.is_empty() && self.own.iter().all(|own| lock(own).is_empty());
    let mut was_called = false;
    if driving && nothing && !shared.closed {
        drop(shared);
        self.drive(n, events, true);
        shared = lock(&self.shared);
    } else if driving {
        shared.driver = Driving::Nobody;
    } else {
        while nothing && shared.called == 0 && !shared.closed {
            shared = (self.arrived.wait(shared)).unwrap_or_else(PoisonError::into_inner);
        }
        shared.sleeping -= 1;
        was_called = shared.called > 0;
        shared.called -= usize::from(was_called);
    }
    self.idle.fetch_sub(1, Ordering::Relaxed);
    let open = !shared.closed;
    drop(shared);
    if was_called && let Some(task) = self.search_on(n) {
        task.run();
    }
    open
}
```

You know this pattern by now. "I'm idle", a fence, a look at the queues. On the other side, in `call_one`: put the task in, a fence, "is anybody idle?". It's the bell from F3.3 for the third time in this level, once for a task, once for a socket and now for a thread. **Whoever wants to sleep says so first, and then looks once more.**

## Break it: a task that never waits

Give one thread two tasks. One always has something to do, and the other one sleeps for 10 ms, five times:

```rust
fn main() -> std::io::Result<()> {
    Runtime::new(1)?.block_on(async {
        spawn(async {
            loop {
                yield_now().await;
            }
        });
        let waiting = spawn(async {
            for _ in 0..5 {
                let start = Instant::now();
                sleep(Duration::from_millis(10)).await;
                println!("slept for {:.1} ms", start.elapsed().as_secs_f64() * 1e3);
            }
        });
        let _ = waiting.await;
    });
    Ok(())
}
```

If a thread only looks at the network and the clock when its queue is empty, this prints nothing at all. The queue is *never* empty. The first task is fair and calls `yield_now` each time, and yet the timer never rings.

So there's `PATIENCE`. After 61 tasks, the thread looks at the driver and at the shared queue, even if there's more to do:

```rust
/// What thread number `n` does until the runtime ends.
fn work(&self, n: usize) {
    /// After so many tasks, it also looks at the network and at what came from outside.
    const PATIENCE: u32 = 61;
    self.set_place(n, false);
    let mut events = Events::new();
    let mut ran = 0;
    loop {
        ran += 1;
        if ran % PATIENCE == 0 && !self.look_outside(n, &mut events) {
            return;
        }
        // In a line of its own, so that the lock is gone before the task runs.
        let next = lock(&self.own[n]).pop_front();
        if let Some(task) = next.or_else(|| self.search(n)) {
            task.run();
        } else if !self.wait(n, &mut events) {
            return;
        }
    }
}
```

```text
$ cargo run --release --example greedy
slept for 10.0 ms
slept for 10.0 ms
slept for 10.0 ms
slept for 10.0 ms
slept for 10.0 ms
```

Why 61? It should be large enough that the look doesn't cost anything, and small enough that nobody waits for long. `tokio` and Go both use 61. It's a prime number, so it doesn't fall into step with a program that does something every 10 or every 64 times.

This doesn't help against a task that computes for a second *without any* `await`. Nobody can take the thread away from it. It gets worse: if this very thread was the one with the driver, and the others are asleep, then nobody watches the network for that second. `tokio` has the same weakness. The rule is that **a task gives the thread back within a fraction of a millisecond**, and long calculations belong on a thread of their own.

> [!INTERVIEW]
> *"What is work stealing good for?"* Each thread has its own queue, so there's no fighting for a shared one. But then the work can be spread unevenly, and idle threads take half of a busy one's queue. Then name the price: a task can continue on any thread after each `await`. That's why `tokio::spawn` asks for `Send`. A runtime with one thread for each core and no stealing doesn't need that.

## Step 6: prove it, every time

You have three tools now, and none of them can do it all:

| Tool | Finds | Doesn't see |
|---|---|---|
| **Miri** | every broken rule in `unsafe` code, on the paths it runs | the network, and most orders between threads |
| **loom** | every order between threads, in small models | anything that isn't built with its types |
| **thread sanitizer** | data races in the real program, at nearly full speed | orders that didn't happen in this run |

So use all three, on each change:

```yaml
name: ci
on: [push, pull_request]

jobs:
  test:
    strategy:
      matrix:
        os: [ubuntu-latest, macos-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v7
      - run: cargo fmt --check
      - run: cargo clippy --all-targets -- -D warnings
      - run: cargo test
      - run: cargo test --release

  every-order:
    runs-on: ubuntu-latest
    env:
      RUSTFLAGS: --cfg loom
      LOOM_MAX_PREEMPTIONS: 3
    steps:
      - uses: actions/checkout@v7
      - run: cargo test --release --lib --test loom

  every-rule:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - run: rustup toolchain install nightly --component miri,rust-src
      - run: cargo +nightly miri test
      - run: cargo +nightly test --tests -Zbuild-std --target x86_64-unknown-linux-gnu
        env:
          RUSTFLAGS: -Zsanitizer=thread
```

`LOOM_MAX_PREEMPTIONS: 3` tells loom to interrupt a thread at most three times in one run. Then the channel test takes two seconds. Without a limit, it wasn't finished after two minutes. Nearly all real mistakes show up with two or three.

And be honest about the gap. The new code in `wait` and `call_one` uses `std`'s `Mutex` and `Condvar`, so loom doesn't check it. What speaks for it is the pattern, which loom has checked in `channel.rs`, together with the sanitizer and many runs in a loop. That's less than a proof, so it belongs into the documentation.

> [!TIP]
> Few people have ever written a runtime, and "I've read about it" is easy to tell apart from "I've done it". If you put this on GitHub, write a README with the table from the top, the three kinds of tests, **and what it can't do**. The last part is what shows an experienced reader that you know what you're talking about.

## So why `tokio`?

You're as fast in a small benchmark. What you don't have:

- twenty kinds of tools that are all cancel safe and documented, such as `select!`, `JoinSet`, `watch` and `broadcast`
- Windows, files, child processes, signals, and a clock that can be stopped in tests
- `tokio-console`, tracing, metrics
- ten years in which thousands of programs have run into the rare orders that you haven't seen yet

You've built this to *understand* it, and that remains when you go back to `tokio`. You know why a task must be `Send`, what "cancel safe" protects, why a blocking call stops everything, and what "there is no reactor running" wants to tell you.

## Practice

**1.** A thief takes tasks from the *front* of the victim's queue. What would be different if it took them from the back?

:::answer
The tasks at the front have waited longest. If a thief takes them, they run soon. At the back are the ones that were just woken, and their data is probably still in the victim's core. So the front is better for fairness *and* for speed. `tokio` even has an extra place for the task that was woken last. It runs next, and it can't be stolen for a moment.
:::

**2.** A program spawns 10,000 tasks from the main thread, which isn't one of the runtime's. Where do they go, and what does that cost?

:::answer
All of them go into the shared queue, each with a lock, and with a look at whether somebody has to be woken. That's the slowest way in. If you spawn *one* task that then spawns the 10,000, they go into the own queue of one thread, and the others steal from it. In `measure.rs`, `block_on` runs on the main thread, so it shows the slow way.
:::

**3.** Our `block_on` runs its future on the calling thread, which is outside. In `cinderwire`, that's the loop with `accept`. Is that a problem?

:::hint
How many hops does a new connection make?
:::

:::answer
A small one. News about the listener reaches a thread of the runtime, and it has to wake the main thread. That's a hop for each new connection, and not for each request. With clients that connect once and stay, you won't notice. With a new connection for each request, you would. Then put the loop into a task: `runtime.block_on(async { spawn(accept_loop()).await })`.
:::

## The project so far

:::solution src/runtime.rs
```rust
//! Threads that run tasks.

use crate::driver::Driver;
use crate::future;
use crate::ring::Ring;
use crate::task::{JoinHandle, Run, Task};
use polling::Events;
use std::cell::{Cell, RefCell};
use std::collections::HashMap;
use std::ptr;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering, fence};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError, Weak};
use std::thread;

/// Tasks that can run now.
type Ready = Ring<Arc<dyn Run>>;

/// What the threads share.
///
/// Locks are always taken in this order: first `shared`, then one of `own`. Never two of `own`.
pub(crate) struct Pool {
    driver: Arc<Driver>,
    /// One queue for each thread. Only an idle thread looks into another one's.
    own: Box<[Mutex<Ready>]>,
    shared: Mutex<Shared>,
    arrived: Condvar,
    /// How many threads have nothing to do, and wait or are about to.
    idle: AtomicUsize,
    /// How many are looking for something in all queues. As long as there is one, nobody else
    /// has to be woken.
    searching: AtomicUsize,
    /// All tasks that aren't done, to end them when the runtime ends.
    tasks: [Mutex<HashMap<u64, Weak<dyn Run>>>; 16],
    next_id: AtomicU64,
}

#[derive(Default)]
struct Shared {
    /// Tasks that were woken from outside.
    ready: Ready,
    closed: bool,
    /// How many threads wait for `arrived`, and how many of them were called and aren't up yet.
    sleeping: usize,
    called: usize,
    /// Whether a thread is with the driver, and what it does there.
    driver: Driving,
}

#[derive(Default, Clone, Copy, PartialEq)]
enum Driving {
    #[default]
    Nobody,
    /// A thread is there and comes back soon.
    Looking,
    /// A thread is there and stays until something happens.
    Waiting,
}

fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    mutex.lock().unwrap_or_else(PoisonError::into_inner)
}

impl Pool {
    pub fn push(&self, task: Arc<dyn Run>) {
        // The caller can also be a thread of another runtime.
        match PLACE.get().filter(|place| ptr::eq(place.pool, self)) {
            None => lock(&self.shared).ready.push_back(task),
            Some(place) => {
                lock(&self.own[place.n]).push_back(task);
                if place.driving {
                    // As soon as it's back, this thread looks at its queue.
                    return;
                }
            }
        }
        self.call_one();
    }

    /// Wakes a thread, unless all are busy or one is already looking for work.
    fn call_one(&self) {
        // The other side is in `wait`: "I'm idle", a fence, a look at the queues.
        fence(Ordering::SeqCst);
        if self.idle.load(Ordering::Relaxed) == 0 || self.searching.load(Ordering::Relaxed) > 0 {
            return;
        }
        let mut shared = lock(&self.shared);
        if shared.sleeping > shared.called {
            shared.called += 1;
            // On behalf of the one that wakes up, so that the next `push` doesn't call as well.
            self.searching.fetch_add(1, Ordering::Relaxed);
            self.arrived.notify_one();
        } else if shared.driver == Driving::Waiting {
            // It's on its way back, so nobody has to interrupt it again.
            shared.driver = Driving::Looking;
            self.driver.interrupt();
        }
    }

    pub fn forget(&self, id: u64) {
        lock(self.tasks(id)).remove(&id);
    }

    fn tasks(&self, id: u64) -> &Mutex<HashMap<u64, Weak<dyn Run>>> {
        &self.tasks[id as usize % self.tasks.len()]
    }

    fn spawn<F>(self: &Arc<Self>, future: F) -> JoinHandle<F::Output>
    where
        F: Future + Send + 'static,
        F::Output: Send + 'static,
    {
        let id = self.next_id.fetch_add(1, Ordering::Relaxed);
        let (task, handle) = Task::new(id, Arc::clone(self), future);
        let task: Arc<dyn Run> = task;
        lock(self.tasks(id)).insert(id, Arc::downgrade(&task));
        self.push(task);
        handle
    }

    /// What thread number `n` does until the runtime ends.
    fn work(&self, n: usize) {
        /// After so many tasks, it also looks at the network and at what came from outside.
        const PATIENCE: u32 = 61;
        self.set_place(n, false);
        let mut events = Events::new();
        let mut ran = 0;
        loop {
            ran += 1;
            if ran % PATIENCE == 0 && !self.look_outside(n, &mut events) {
                return;
            }
            // In a line of its own, so that the lock is gone before the task runs.
            let next = lock(&self.own[n]).pop_front();
            if let Some(task) = next.or_else(|| self.search(n)) {
                task.run();
            } else if !self.wait(n, &mut events) {
                return;
            }
        }
    }

    fn set_place(&self, n: usize, driving: bool) {
        PLACE.set(Some(Place {
            pool: self,
            n,
            driving,
        }));
    }

    /// Looks at everything that a busy thread would miss. `false` if the runtime has ended.
    fn look_outside(&self, n: usize, events: &mut Events) -> bool {
        let mut shared = lock(&self.shared);
        if let Some(task) = shared.ready.pop_front() {
            lock(&self.own[n]).push_back(task);
        }
        if shared.driver == Driving::Nobody {
            shared.driver = Driving::Looking;
            drop(shared);
            self.drive(n, events, false);
            shared = lock(&self.shared);
        }
        !shared.closed
    }

    /// Lets the driver do its work on this thread. What it wakes goes into this thread's queue.
    fn drive(&self, n: usize, events: &mut Events, wait: bool) {
        self.set_place(n, true);
        self.driver.turn(events, wait);
        self.set_place(n, false);
        lock(&self.shared).driver = Driving::Nobody;
        // This thread takes the first task itself. Waking another one just for that would take
        // longer than most tasks do.
        if lock(&self.own[n]).len() > 1 {
            self.call_one();
        }
    }

    /// Takes half of what another thread has, or something from outside.
    fn search(&self, n: usize) -> Option<Arc<dyn Run>> {
        self.searching.fetch_add(1, Ordering::Relaxed);
        self.search_on(n)
    }

    /// The same for a thread that counts as searching already.
    fn search_on(&self, n: usize) -> Option<Arc<dyn Run>> {
        let mut found = lock(&self.shared).ready.pop_front();
        for other in (1..self.own.len()).map(|k| (n + k) % self.own.len()) {
            if found.is_some() {
                break;
            }
            let mut queue = lock(&self.own[other]);
            let half = queue.len().div_ceil(2);
            let mut loot: Vec<_> = (0..half).filter_map(|_| queue.pop_front()).collect();
            drop(queue);
            found = loot.pop();
            let mut own = lock(&self.own[n]);
            loot.into_iter().for_each(|task| own.push_back(task));
        }
        let was_last = self.searching.fetch_sub(1, Ordering::SeqCst) == 1;
        // Whoever pushed meanwhile has relied on us. But now we're busy, so it's another one's turn.
        if was_last && found.is_some() {
            self.call_one();
        }
        found
    }

    /// Waits until there's something to do: with the driver, or asleep. `false` if the runtime has
    /// ended.
    fn wait(&self, n: usize, events: &mut Events) -> bool {
        let mut shared = lock(&self.shared);
        let driving = shared.driver == Driving::Nobody;
        if driving {
            shared.driver = Driving::Waiting;
        } else {
            shared.sleeping += 1;
        }
        self.idle.fetch_add(1, Ordering::Relaxed);
        // The other side is in `call_one`. Either it sees that we're idle, or we see its task here.
        fence(Ordering::SeqCst);
        let nothing = shared.ready.is_empty() && self.own.iter().all(|own| lock(own).is_empty());
        let mut was_called = false;
        if driving && nothing && !shared.closed {
            drop(shared);
            self.drive(n, events, true);
            shared = lock(&self.shared);
        } else if driving {
            shared.driver = Driving::Nobody;
        } else {
            while nothing && shared.called == 0 && !shared.closed {
                shared = (self.arrived.wait(shared)).unwrap_or_else(PoisonError::into_inner);
            }
            shared.sleeping -= 1;
            was_called = shared.called > 0;
            shared.called -= usize::from(was_called);
        }
        self.idle.fetch_sub(1, Ordering::Relaxed);
        let open = !shared.closed;
        drop(shared);
        if was_called && let Some(task) = self.search_on(n) {
            task.run();
        }
        open
    }

    /// Ends all tasks, on this thread.
    fn abort_all(&self) {
        loop {
            let mut alive = Vec::new();
            for tasks in &self.tasks {
                alive.extend(lock(tasks).values().filter_map(Weak::upgrade));
            }
            if alive.is_empty() {
                return;
            }
            alive.into_iter().for_each(Run::abort);
            let next = || {
                let left = self.own.iter().find_map(|own| lock(own).pop_front());
                left.or_else(|| lock(&self.shared).ready.pop_front())
            };
            while let Some(task) = next() {
                task.run();
            }
        }
    }
}

/// What a thread of a runtime has to know about itself, for `push`.
#[derive(Clone, Copy)]
struct Place {
    /// Only for comparing.
    pool: *const Pool,
    n: usize,
    /// It's with the driver.
    driving: bool,
}

thread_local! {
    static CURRENT: RefCell<Option<Arc<Pool>>> = const { RefCell::new(None) };
    static PLACE: Cell<Option<Place>> = const { Cell::new(None) };
}

/// Makes a pool the current one on this thread, until it's dropped.
struct Entered(Option<Arc<Pool>>);

impl Entered {
    fn new(pool: &Arc<Pool>) -> Self {
        Entered(CURRENT.replace(Some(Arc::clone(pool))))
    }
}

impl Drop for Entered {
    fn drop(&mut self) {
        CURRENT.set(self.0.take());
    }
}

fn current() -> Arc<Pool> {
    let pool = CURRENT.with_borrow(Clone::clone);
    pool.expect("this only works inside of a runtime")
}

pub(crate) fn driver() -> Arc<Driver> {
    Arc::clone(&current().driver)
}

/// Starts a task on the runtime that runs the caller.
///
/// # Panics
///
/// If there is no runtime on this thread.
pub fn spawn<F>(future: F) -> JoinHandle<F::Output>
where
    F: Future + Send + 'static,
    F::Output: Send + 'static,
{
    current().spawn(future)
}

/// When it's dropped, all its tasks end. So one of its own tasks must not be the one that drops it.
pub struct Runtime {
    pool: Arc<Pool>,
    threads: Vec<thread::JoinHandle<()>>,
}

impl Runtime {
    /// Starts so many threads.
    pub fn new(threads: usize) -> std::io::Result<Self> {
        let threads = threads.max(1);
        let pool = Arc::new(Pool {
            driver: Arc::new(Driver::new()?),
            own: (0..threads).map(|_| Mutex::default()).collect(),
            shared: Mutex::default(),
            arrived: Condvar::new(),
            idle: AtomicUsize::new(0),
            searching: AtomicUsize::new(0),
            tasks: Default::default(),
            next_id: AtomicU64::new(0),
        });
        let mut runtime = Runtime {
            pool,
            threads: Vec::new(),
        };
        for n in 0..threads {
            let pool = Arc::clone(&runtime.pool);
            let thread = thread::Builder::new()
                .name(format!("cinderloop-{n}"))
                .spawn(move || {
                    let _entered = Entered::new(&pool);
                    pool.work(n);
                })?;
            runtime.threads.push(thread);
        }
        Ok(runtime)
    }

    /// Runs a future on this thread. The tasks that it spawns run on the runtime's threads.
    pub fn block_on<F: Future>(&self, future: F) -> F::Output {
        let _entered = Entered::new(&self.pool);
        future::block_on(future)
    }
}

impl Drop for Runtime {
    fn drop(&mut self) {
        let own = |thread: &thread::JoinHandle<()>| thread.thread().id() == thread::current().id();
        if self.threads.iter().any(own) {
            // This thread would wait for itself, for ever.
            if !thread::panicking() {
                panic!("a runtime was dropped by one of its own tasks");
            }
            return;
        }
        lock(&self.pool.shared).closed = true;
        self.pool.arrived.notify_all();
        self.pool.driver.interrupt();
        for thread in self.threads.drain(..) {
            let _ = thread.join();
        }
        self.pool.abort_all();
    }
}
```
:::

:::solution src/driver.rs
```rust
//! Waits for everything that comes from outside: the network and the clock.

use polling::{Event, Events, PollMode, Poller};
use std::collections::{BTreeMap, HashMap};
use std::future::poll_fn;
use std::io::{self, ErrorKind};
use std::os::fd::{AsFd, AsRawFd};
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::task::{Context, Poll, Waker};
use std::time::{Duration, Instant};

pub(crate) struct Driver {
    poller: Poller,
    sockets: Mutex<HashMap<usize, Arc<Socket>>>,
    /// The next one to ring is always the first.
    timers: Mutex<BTreeMap<TimerKey, Waker>>,
    next_socket: AtomicUsize,
    next_timer: AtomicU64,
}

/// Two timers may be due at the same moment, so there's a number as well.
pub(crate) type TimerKey = (Instant, u64);

/// What the driver knows about a socket.
#[derive(Default)]
struct Socket {
    reading: Mutex<Direction>,
    writing: Mutex<Direction>,
}

#[derive(Default)]
struct Direction {
    /// The system has said that something is possible, and nobody has tried since.
    ready: bool,
    waiting: Option<Waker>,
}

fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    mutex.lock().unwrap_or_else(PoisonError::into_inner)
}

impl Driver {
    pub fn new() -> io::Result<Self> {
        Ok(Driver {
            poller: Poller::new()?,
            sockets: Mutex::default(),
            timers: Mutex::default(),
            next_socket: AtomicUsize::new(0),
            next_timer: AtomicU64::new(0),
        })
    }

    /// Waits until something happens, or only looks whether something has. Then it wakes whoever
    /// waited for it. Only one thread at a time may be in here, and `events` is its scratch paper.
    pub fn turn(&self, events: &mut Events, wait: bool) {
        let first = lock(&self.timers).first_key_value().map(|(key, _)| key.0);
        let pause = first.map(|at| at.saturating_duration_since(Instant::now()));
        let pause = if wait { pause } else { Some(Duration::ZERO) };
        events.clear();
        if let Err(error) = self.poller.wait(events, pause) {
            // There's nothing it could do without the system's help.
            assert_eq!(error.kind(), ErrorKind::Interrupted, "can't wait: {error}");
        }
        for event in events.iter() {
            let Some(socket) = lock(&self.sockets).get(&event.key).cloned() else {
                continue; // closed a moment ago
            };
            // After an error, it's both: trying will show what's wrong.
            if event.readable {
                Direction::is_ready(&socket.reading);
            }
            if event.writable {
                Direction::is_ready(&socket.writing);
            }
        }
        self.ring(Instant::now());
    }

    /// Ends the wait in `turn`, or the next one if nobody is waiting.
    pub fn interrupt(&self) {
        let _ = self.poller.notify();
    }

    fn ring(&self, now: Instant) {
        loop {
            let mut timers = lock(&self.timers);
            let Some(first) = timers.first_entry() else {
                return;
            };
            if first.key().0 > now {
                return;
            }
            let waker = first.remove();
            // Waking may run code of the user, which may start a timer.
            drop(timers);
            waker.wake();
        }
    }

    pub fn timer_key(&self, at: Instant) -> TimerKey {
        (at, self.next_timer.fetch_add(1, Ordering::Relaxed))
    }

    /// Sets a timer, or gives it a new waker.
    pub fn set_timer(&self, key: TimerKey, waker: Waker) {
        let mut timers = lock(&self.timers);
        timers.insert(key, waker);
        let is_first = timers
            .first_key_value()
            .is_some_and(|(first, _)| *first == key);
        drop(timers);
        if is_first {
            // The driver sleeps for too long now. This wakes it up, and it looks again.
            self.interrupt();
        }
    }

    pub fn remove_timer(&self, key: TimerKey) {
        lock(&self.timers).remove(&key);
    }
}

impl Direction {
    fn is_ready(direction: &Mutex<Direction>) {
        let mut direction = lock(direction);
        direction.ready = true;
        let waiting = direction.waiting.take();
        drop(direction);
        if let Some(waker) = waiting {
            waker.wake();
        }
    }
}

/// A socket that the driver watches, until it's dropped.
pub(crate) struct Watched<S: AsFd> {
    pub inner: S,
    key: usize,
    socket: Arc<Socket>,
    driver: Arc<Driver>,
}

impl<S: AsFd> Watched<S> {
    /// The socket must never block.
    pub fn new(inner: S, driver: &Arc<Driver>) -> io::Result<Self> {
        let key = driver.next_socket.fetch_add(1, Ordering::Relaxed);
        let socket = Arc::<Socket>::default();
        lock(&driver.sockets).insert(key, Arc::clone(&socket));
        let watched = Watched {
            inner,
            key,
            socket,
            driver: Arc::clone(driver),
        };
        let raw = watched.inner.as_fd().as_raw_fd();
        // SAFETY: a socket has to be deleted before it's closed. `drop` does that, and `inner`
        // is dropped after it.
        unsafe { (driver.poller).add_with_mode(raw, Event::all(key), PollMode::Edge)? };
        Ok(watched)
    }

    /// Tries to read, and tries again whenever the system says that it's worth it.
    pub async fn read<T>(&self, mut read: impl FnMut(&S) -> io::Result<T>) -> io::Result<T> {
        poll_fn(|cx| self.poll(&self.socket.reading, cx, &mut read)).await
    }

    pub async fn write<T>(&self, mut write: impl FnMut(&S) -> io::Result<T>) -> io::Result<T> {
        poll_fn(|cx| self.poll(&self.socket.writing, cx, &mut write)).await
    }

    fn poll<T>(
        &self,
        direction: &Mutex<Direction>,
        cx: &mut Context<'_>,
        attempt: &mut impl FnMut(&S) -> io::Result<T>,
    ) -> Poll<io::Result<T>> {
        loop {
            match attempt(&self.inner) {
                Err(error) if error.kind() == ErrorKind::WouldBlock => {}
                Err(error) if error.kind() == ErrorKind::Interrupted => continue,
                result => return Poll::Ready(result),
            }
            // The system reports a change only once. If it did so since the attempt, try again.
            let mut direction = lock(direction);
            if !std::mem::take(&mut direction.ready) {
                direction.waiting = Some(cx.waker().clone());
                return Poll::Pending;
            }
        }
    }
}

impl<S: AsFd> Drop for Watched<S> {
    fn drop(&mut self) {
        lock(&self.driver.sockets).remove(&self.key);
        let _ = self.driver.poller.delete(&self.inner);
    }
}
```
:::

:::solution New in tests/runtime.rs
```rust
fn two_runtimes_can_talk_to_each_other() {
    let (large, small) = (Runtime::new(4).unwrap(), Runtime::new(1).unwrap());
    let (mut to_small, mut from_large) = channel(1);
    let (mut to_large, mut from_small) = channel(1);
    small.block_on(async {
        spawn(async move {
            while let Some(n) = from_large.recv().await {
                to_large.send(n + 1).await.unwrap();
            }
        });
    });
    let last = large.block_on(async {
        let task = spawn(async move {
            let mut n = 0;
            while n < 1000 {
                to_small.send(n).await.unwrap();
                n = from_small.recv().await.unwrap();
            }
            n
        });
        task.await.unwrap()
    });
    assert_eq!(last, 1000);
}
```
:::

:::solution examples/measure.rs
```rust
//! What spawning a task and taking turns cost. Replace four names, and it measures `tokio`.

use cinderloop::future::yield_now;
use cinderloop::{Runtime, spawn};
use std::time::Instant;

const COUNT: u32 = 300_000;

/// The best of five, per task or turn.
fn measure(name: &str, mut run: impl FnMut()) {
    let times = [0; 5].map(|_| {
        let start = Instant::now();
        run();
        start.elapsed() / COUNT
    });
    println!("{name}: {:?}", times.into_iter().min().unwrap_or_default());
}

fn main() -> std::io::Result<()> {
    let runtime = Runtime::new(4)?;
    measure("spawn and join", || {
        runtime.block_on(async {
            let tasks: Vec<_> = (0..COUNT).map(|n| spawn(async move { n })).collect();
            for task in tasks {
                let _ = task.await;
            }
        });
    });
    measure("100 tasks take turns", || {
        runtime.block_on(async {
            let turns = || async {
                for _ in 0..COUNT / 100 {
                    yield_now().await;
                }
            };
            let tasks: Vec<_> = (0..100).map(|_| spawn(turns())).collect();
            for task in tasks {
                let _ = task.await;
            }
        });
    });
    Ok(())
}
```
:::

:::solution examples/greedy.rs
```rust
//! One task that always has something to do, next to one that waits for the clock.
use cinderloop::future::yield_now;
use cinderloop::time::sleep;
use cinderloop::{Runtime, spawn};
use std::time::{Duration, Instant};

fn main() -> std::io::Result<()> {
    Runtime::new(1)?.block_on(async {
        spawn(async {
            loop {
                yield_now().await;
            }
        });
        let waiting = spawn(async {
            for _ in 0..5 {
                let start = Instant::now();
                sleep(Duration::from_millis(10)).await;
                println!("slept for {:.1} ms", start.elapsed().as_secs_f64() * 1e3);
            }
        });
        let _ = waiting.await;
    });
    Ok(())
}
```
:::

## Self-check

> [!CHECK]
> - What is a hop, and which one did this lesson remove?
> - Why does a thief take half?
> - When is a thread woken, and when isn't it, although there's a new task?
> - What does each of the three tools find that the others don't?

## Checkpoint

That's level 3. You've gone from raw memory to a runtime that carries a real server. On the way, you've met the same rule three times: say that you're going to sleep, and then look again. Everything so far has happened on one machine, though. In level 4, there are several, and any of them can disappear at any moment.
