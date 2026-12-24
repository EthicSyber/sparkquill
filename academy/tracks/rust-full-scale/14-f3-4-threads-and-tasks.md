---
title: "F3.4: Threads that run tasks"
group: "Level 3: Engine (cinderloop)"
summary: "Spawn, wake, join, abort: four threads run ten thousand tasks. One byte per task makes sure that no two threads ever run the same one, and that no wake-up is lost."
tags: [rust, concurrency]
---
## What you'll build

A runtime that takes tasks and runs them on several threads:

```rust
let runtime = Runtime::new(4)?;
let sum = runtime.block_on(async {
    let tasks: Vec<_> = (0..10_000).map(|n| spawn(async move { n * 2 })).collect();
    let mut sum = 0;
    for task in tasks {
        sum += task.await?;
    }
    Ok::<_, JoinError>(sum)
})?;
```

If a task panics, only that task ends, and whoever waits for it gets an error. If you drop the runtime, nothing is left over.

## What you'll learn

- A task's life as a small **state machine** in one atomic byte
- How that byte turns `unsafe` access into a safe one
- A lost wake-up that looks harmless in the code, and how loom finds it
- Panics as values, with `catch_unwind`
- Ending a runtime with tasks that wait for each other

## The plan

```text
spawn ──▶ queue ──▶ a thread polls it ──▶ Ready: leave the result, tell whoever waits
            ▲                       └──▶ Pending: put it aside
            └── wake ◀── a channel, a timer, a socket
```

The queue is the `Ring` from F3.1, behind a `Mutex` and with a `Condvar` for threads that have nothing to do. That part is quickly written. The difficulty is in the arrow at the bottom. `wake` can be called at **any** moment, from any thread, as often as somebody likes, and even while the task is running.

## Step 1: one byte for a whole life

What are the questions?

- The task is in the queue already, and is woken again. If it were put in twice, two threads could poll it at the same time.
- The task is *being polled* right now, and is woken. Putting it into the queue would be the same mistake. Ignoring it would be wrong as well: the poll may have looked at the channel already, just before the value came.

So a task has five states:

```rust
/// Waits for somebody to wake it.
const IDLE: u8 = 0;
/// Is in the queue, exactly once.
const QUEUED: u8 = 1;
/// One thread is polling it.
const RUNNING: u8 = 2;
/// One thread is polling it, and it was woken meanwhile. So it has to go round again.
const AGAIN: u8 = 3;
const DONE: u8 = 4;

pub(crate) struct State(AtomicU8);
```

```text
            wake                start              pause
   IDLE ──────────▶ QUEUED ──────────▶ RUNNING ──────────▶ IDLE
                      ▲                   │ wake
                      │      pause        ▼
                      └──────────────── AGAIN
```

`AGAIN` is the interesting one. It means "I'm running, and somebody rang". The thread that polls sees it at the end and puts the task back into the queue.

```rust
impl State {
    /// For a new task. It has to be put into the queue.
    pub fn queued() -> Self {
        State(AtomicU8::new(QUEUED))
    }

    /// Whoever gets `true` has to put the task into the queue.
    #[must_use]
    pub fn wake(&self) -> bool {
        let mut now = self.0.load(Ordering::Relaxed);
        loop {
            let next = match now {
                IDLE => QUEUED,
                RUNNING => AGAIN,
                DONE => return false,
                // Write it, although it's the same. The thread that polls next reads this,
                // and so it sees everything that happened before the task was woken.
                same => same,
            };
            match (self.0).compare_exchange_weak(now, next, Ordering::AcqRel, Ordering::Relaxed) {
                Ok(_) => return now == IDLE,
                Err(changed) => now = changed,
            }
        }
    }

    /// For the thread that took the task out of the queue. From now on, the task is its own.
    pub fn start(&self) {
        let before = self.0.swap(RUNNING, Ordering::Acquire);
        debug_assert_eq!(before, QUEUED);
    }

    /// The task has to wait. Whoever gets `true` has to put it back into the queue, because it was
    /// woken while it ran.
    #[must_use]
    pub fn pause(&self) -> bool {
        let idle = (self.0).compare_exchange(RUNNING, IDLE, Ordering::Release, Ordering::Relaxed);
        if idle.is_err() {
            self.0.swap(QUEUED, Ordering::AcqRel);
        }
        idle.is_err()
    }

    /// It will never run again.
    pub fn finish(&self) {
        self.0.store(DONE, Ordering::Release);
    }
}
```

`compare_exchange` means "if it's still what I think, change it, and otherwise tell me what it is now". Two threads can call `wake` at the same time, and exactly one gets `true`.

## Break it: "it's queued already, so there's nothing to do"

Look at the line `same => same`. It writes the value that's already there. Isn't that a waste? Let's do the obvious thing:

```rust
DONE | QUEUED | AGAIN => return false,
```

The task is in the queue. Somebody will poll it. What could go wrong?

```text
$ RUSTFLAGS="--cfg loom" cargo test --release --lib
test state::tests::no_change_is_missed ... FAILED
assertion failed: seen
```

Here's what loom found:

```text
thread A                               thread B
changes something
wake: it's QUEUED, so do nothing
                                       takes the task out of the queue
                                       polls it, and doesn't see A's change
                                       pause: IDLE
```

B polls *after* A made the change. Why doesn't B see it? Because nothing connects the two threads. A only **read** the state and left nothing behind. F3.2 had the rule: you see what another thread did only if you read something that it wrote with `Release`.

So `wake` has to write, even if the number stays the same. It's not about the number. It's about the parcel that comes with it. `start` picks it up with `Acquire`.

This is one of the most difficult mistakes in this whole track. On an ordinary PC, you'd most likely never notice it. With loom, it took less than a second to find.

```rust
/// Somebody changes something and wakes the task. It must run once more after the change.
#[test]
fn no_change_is_missed() {
    loom::model(|| {
        let state = Arc::new(State::queued());
        let changed = Arc::new(AtomicBool::new(false));
        let queue = Arc::new(loom::sync::Mutex::new(1));
        let other = {
            let (state, changed) = (Arc::clone(&state), Arc::clone(&changed));
            let queue = Arc::clone(&queue);
            thread::spawn(move || {
                changed.store(true, Ordering::Relaxed);
                if state.wake() {
                    *queue.lock().unwrap() += 1;
                }
            })
        };
        let mut seen = false;
        let mut run_all = || {
            while std::mem::take(&mut *queue.lock().unwrap()) == 1 {
                state.start();
                seen = changed.load(Ordering::Relaxed);
                if state.pause() {
                    *queue.lock().unwrap() += 1;
                }
            }
        };
        run_all();
        other.join().unwrap();
        run_all();
        assert!(seen);
    });
}
```

## Step 2: the task

```rust
pub(crate) struct Task<F: Future> {
    pub id: u64,
    pool: Arc<Pool>,
    state: State,
    aborted: AtomicBool,
    /// Only for the thread that is between `state.start()` and `state.pause()` or `finish()`.
    future: UnsafeCell<Option<F>>,
    slot: Arc<Slot<F::Output>>,
}

// SAFETY: only `future` isn't `Sync` by itself, and `state` gives it to one thread at a time.
// It moves between threads that way, so it has to be `Send`.
unsafe impl<F: Future + Send> Sync for Task<F> where F::Output: Send {}

/// A task whose type of future is forgotten, so that all fit into one queue.
pub(crate) trait Run: Send + Sync {
    /// For whoever has taken it out of the queue.
    fn run(self: Arc<Self>);
    fn abort(self: Arc<Self>);
```

The future is in an `UnsafeCell`, without a lock. That's allowed because `state` is the lock: between `start` and `pause`, exactly one thread is there. The comment on `unsafe impl Sync` says so, and one loom test checks precisely that sentence.

Each future has a type of its own, and all tasks have to fit into one queue. So the queue holds `Arc<dyn Run>`. Only the task itself knows its future's type.

```rust
fn run(self: Arc<Self>) {
    self.state.start();
    // SAFETY: after `start`, this thread is the only one here, until `pause` or `finish`.
    let place = unsafe { &mut *self.future.get() };
    let waker = Waker::from(Arc::clone(&self));
    let polled = match place {
        Some(_) if self.aborted.load(Ordering::Acquire) => Err(JoinError::Aborted),
        None => Err(JoinError::Aborted),
        Some(future) => {
            // SAFETY: the future stays in the `Arc` until it's dropped in its place, below.
            let future = unsafe { Pin::new_unchecked(future) };
            // The future is dropped after a panic, so nobody sees what it left half done.
            let poll = AssertUnwindSafe(|| future.poll(&mut Context::from_waker(&waker)));
            catch_unwind(poll).map_err(JoinError::Panicked)
        }
    };
    let output = match polled {
        Ok(Poll::Pending) => {
            if self.state.pause() {
                self.pool.clone().push(self);
            }
            return;
        }
        Ok(Poll::Ready(output)) => Ok(output),
        Err(error) => Err(error),
    };
    // Its `drop` is code of the user, too, and may panic.
    let dropped = catch_unwind(AssertUnwindSafe(|| *place = None));
    self.state.finish();
    self.pool.forget(self.id);
    self.slot
        .fill(dropped.map_err(JoinError::Panicked).and(output));
}
```

There's more in here than you'd think:

- **`Pin::new_unchecked`** promises that the future won't be moved. It's inside an `Arc`, nobody gets it out, and `*place = None` drops it right where it is.
- **`catch_unwind`** turns a panic into a value. Without it, the *thread* would end, and with every panic there'd be one less, until nobody works any more.
- `AssertUnwindSafe` says "I know that something may be half done". That's fine here, because the future is dropped right after.
- The future is dropped *before* the result is handed over. Whoever waits may rely on everything being cleaned up, such as a closed file.
- Even `drop` may panic, so it's inside a `catch_unwind` as well.

## Step 3: the waker is the task

```rust
    fn wake(self: Arc<Self>) {
        if self.state.wake() {
            self.pool.clone().push(self);
        }
    }

    fn wake_by_ref(self: &Arc<Self>) {
        if self.state.wake() {
            self.pool.push(Arc::clone(self) as Arc<dyn Run>);
        }
    }
}
```

A waker is an `Arc` of the task. `wake` means: change the state, and if you were the one who had to, put yourself into the queue. While a task waits, only its wakers keep it alive. If all of them are dropped, nobody can ever wake it, and it's freed.

## Step 4: the threads

```rust
/// Runs tasks until the queue is closed.
fn work(&self) {
    let nothing = |queue: &mut Queue| queue.ready.is_empty() && !queue.closed;
    loop {
        let mut queue = (self.arrived)
            .wait_while(lock(&self.queue), nothing)
            .unwrap_or_else(PoisonError::into_inner);
        if queue.closed {
            return;
        }
        let task = queue.ready.pop_front();
        drop(queue);
        if let Some(task) = task {
            task.run();
        }
    }
}
```

The lock is only held for taking a task out, and never while it runs.

`spawn` is a free function without a runtime as an argument. How does it know which one is meant? Each thread of a runtime has a **thread-local** variable for it, and `block_on` sets it as well. That's how `tokio::spawn` works too, and it explains the famous message "there is no reactor running": you called it on a thread that knows no runtime.

## Step 5: the end

```rust
/// Ends all tasks, on this thread.
fn abort_all(&self) {
    loop {
        let tasks: Vec<_> = lock(&self.tasks)
            .values()
            .filter_map(Weak::upgrade)
            .collect();
        if tasks.is_empty() {
            return;
        }
        tasks.into_iter().for_each(Run::abort);
        loop {
            // In a line of its own, so that the lock is gone before the task runs.
            let next = lock(&self.queue).ready.pop_front();
            let Some(task) = next else { break };
            task.run();
        }
    }
}
```

When a runtime is dropped, there are tasks that wait. Some are only kept alive by *other* tasks. Task A waits for task B, so B holds A's waker, and B waits for something that never comes. If you simply let go of the queue, they'd stay in memory for ever, together with their open files.

So the pool has a list of all tasks. It holds `Weak` pointers, which don't keep anything alive. At the end, each one is told to abort, and runs once more. `run` sees `aborted` and drops the future. New tasks may appear while that happens, because a `drop` can spawn something. That's why there's a loop around it.

There's one thing that can't work: a task that drops its own runtime. The thread would wait for itself. So there's a panic with a clear message, and not a program that hangs.

```rust
fn nothing_outlives_the_runtime() {
    let drops = Arc::new(AtomicU32::new(0));
    let runtime = Runtime::new(2).unwrap();
    runtime.block_on(async {
        for _ in 0..10 {
            let guard = CountDrop(Arc::clone(&drops));
            spawn(async move {
                // It waits for a task that never ends.
                let _guard = guard;
                let _ = spawn(pending::<()>()).await;
            });
        }
    });
    drop(runtime);
    assert_eq!(drops.load(Ordering::Relaxed), 10);
}
```

> [!INTERVIEW]
> *"What happens if I call `std::thread::sleep` in an async task?"* The thread that runs this task sleeps, and it can't poll any other task meanwhile. With four threads and four such tasks, everything stands still, new connections included. An `await` gives the thread back, and a blocking call doesn't. So use the asynchronous version, or move the work to a thread of its own, with `spawn_blocking`.

## Practice

**1.** In `pause`, the state is changed from `RUNNING` to `IDLE` with `compare_exchange`. Why not a simple `store(IDLE)`?

:::answer
Somebody may have called `wake` a moment ago, and the state is `AGAIN`. `store` would wipe that out, and the wake-up would be lost. `compare_exchange` fails in that case, and then the task goes back into the queue.
:::

**2.** Dropping a `JoinHandle` lets the task run on. Write a type that aborts its task when it's dropped.

:::solution
```rust
/// Aborts its task when it's dropped.
pub struct AbortOnDrop<T>(pub JoinHandle<T>);

impl<T> Drop for AbortOnDrop<T> {
    fn drop(&mut self) {
        self.0.abort();
    }
}
```

It's useful for tasks that make no sense without their parent. `tokio` has a `JoinSet` that does this for a whole group.
:::

**3.** A task is aborted while it's in the middle of `poll`. When does it really end?

:::answer
At its next `await` that has to wait. `abort` sets the flag and wakes the task, so its state becomes `AGAIN`. After `poll`, it goes back into the queue. At the next `run`, the flag is checked first, and the future is dropped. If the future finishes in the meantime, its result counts. A loop without any `await` can't be aborted at all.
:::

## The project so far

:::solution src/state.rs
```rust
//! Where a task is right now. It's what makes sure that no two threads ever run the same task,
//! and that no wake-up is lost.

use crate::sync::{AtomicU8, Ordering};

/// Waits for somebody to wake it.
const IDLE: u8 = 0;
/// Is in the queue, exactly once.
const QUEUED: u8 = 1;
/// One thread is polling it.
const RUNNING: u8 = 2;
/// One thread is polling it, and it was woken meanwhile. So it has to go round again.
const AGAIN: u8 = 3;
const DONE: u8 = 4;

pub(crate) struct State(AtomicU8);

impl State {
    /// For a new task. It has to be put into the queue.
    pub fn queued() -> Self {
        State(AtomicU8::new(QUEUED))
    }

    /// Whoever gets `true` has to put the task into the queue.
    #[must_use]
    pub fn wake(&self) -> bool {
        let mut now = self.0.load(Ordering::Relaxed);
        loop {
            let next = match now {
                IDLE => QUEUED,
                RUNNING => AGAIN,
                DONE => return false,
                // Write it, although it's the same. The thread that polls next reads this,
                // and so it sees everything that happened before the task was woken.
                same => same,
            };
            match (self.0).compare_exchange_weak(now, next, Ordering::AcqRel, Ordering::Relaxed) {
                Ok(_) => return now == IDLE,
                Err(changed) => now = changed,
            }
        }
    }

    /// For the thread that took the task out of the queue. From now on, the task is its own.
    pub fn start(&self) {
        let before = self.0.swap(RUNNING, Ordering::Acquire);
        debug_assert_eq!(before, QUEUED);
    }

    /// The task has to wait. Whoever gets `true` has to put it back into the queue, because it was
    /// woken while it ran.
    #[must_use]
    pub fn pause(&self) -> bool {
        let idle = (self.0).compare_exchange(RUNNING, IDLE, Ordering::Release, Ordering::Relaxed);
        if idle.is_err() {
            self.0.swap(QUEUED, Ordering::AcqRel);
        }
        idle.is_err()
    }

    /// It will never run again.
    pub fn finish(&self) {
        self.0.store(DONE, Ordering::Release);
    }
}

#[cfg(all(test, loom))]
mod tests {
    use super::*;
    use crate::sync::{Arc, UnsafeCell};
    use loom::sync::atomic::AtomicBool;
    use loom::thread;

    /// Somebody changes something and wakes the task. It must run once more after the change.
    #[test]
    fn no_change_is_missed() {
        loom::model(|| {
            let state = Arc::new(State::queued());
            let changed = Arc::new(AtomicBool::new(false));
            let queue = Arc::new(loom::sync::Mutex::new(1));
            let other = {
                let (state, changed) = (Arc::clone(&state), Arc::clone(&changed));
                let queue = Arc::clone(&queue);
                thread::spawn(move || {
                    changed.store(true, Ordering::Relaxed);
                    if state.wake() {
                        *queue.lock().unwrap() += 1;
                    }
                })
            };
            let mut seen = false;
            let mut run_all = || {
                while std::mem::take(&mut *queue.lock().unwrap()) == 1 {
                    state.start();
                    seen = changed.load(Ordering::Relaxed);
                    if state.pause() {
                        *queue.lock().unwrap() += 1;
                    }
                }
            };
            run_all();
            other.join().unwrap();
            run_all();
            assert!(seen);
        });
    }

    /// The task changes thread, and its memory has to come along.
    #[test]
    fn only_one_thread_at_a_time() {
        loom::model(|| {
            let state = Arc::new(State::queued());
            let future = Arc::new(UnsafeCell::new(0));
            state.start();
            let other = {
                let (state, future) = (Arc::clone(&state), Arc::clone(&future));
                thread::spawn(move || {
                    if state.wake() {
                        state.start();
                        // SAFETY: that's what is tested here. Loom reports it if it isn't true.
                        future.with_mut(|n| unsafe { *n += 1 });
                    }
                })
            };
            // SAFETY: as above.
            future.with_mut(|n| unsafe { *n += 1 });
            let _ = state.pause();
            other.join().unwrap();
        });
    }
}
```
:::

:::solution src/task.rs
```rust
//! One spawned future, with everything that belongs to it.

use crate::runtime::Pool;
use crate::state::State;
use std::any::Any;
use std::cell::UnsafeCell;
use std::fmt;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::pin::Pin;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::task::{Context, Poll, Wake, Waker};

pub(crate) struct Task<F: Future> {
    pub id: u64,
    pool: Arc<Pool>,
    state: State,
    aborted: AtomicBool,
    /// Only for the thread that is between `state.start()` and `state.pause()` or `finish()`.
    future: UnsafeCell<Option<F>>,
    slot: Arc<Slot<F::Output>>,
}

// SAFETY: only `future` isn't `Sync` by itself, and `state` gives it to one thread at a time.
// It moves between threads that way, so it has to be `Send`.
unsafe impl<F: Future + Send> Sync for Task<F> where F::Output: Send {}

/// A task whose type of future is forgotten, so that all fit into one queue.
pub(crate) trait Run: Send + Sync {
    /// For whoever has taken it out of the queue.
    fn run(self: Arc<Self>);
    fn abort(self: Arc<Self>);
}

impl<F> Task<F>
where
    F: Future + Send + 'static,
    F::Output: Send + 'static,
{
    pub fn new(id: u64, pool: Arc<Pool>, future: F) -> (Arc<Self>, JoinHandle<F::Output>) {
        let slot = Arc::new(Slot::default());
        let task = Arc::new(Task {
            id,
            pool,
            state: State::queued(),
            aborted: AtomicBool::new(false),
            future: UnsafeCell::new(Some(future)),
            slot: Arc::clone(&slot),
        });
        let handle = JoinHandle {
            task: Arc::clone(&task) as Arc<dyn Run>,
            slot,
        };
        (task, handle)
    }
}

impl<F> Run for Task<F>
where
    F: Future + Send + 'static,
    F::Output: Send + 'static,
{
    fn run(self: Arc<Self>) {
        self.state.start();
        // SAFETY: after `start`, this thread is the only one here, until `pause` or `finish`.
        let place = unsafe { &mut *self.future.get() };
        let waker = Waker::from(Arc::clone(&self));
        let polled = match place {
            Some(_) if self.aborted.load(Ordering::Acquire) => Err(JoinError::Aborted),
            None => Err(JoinError::Aborted),
            Some(future) => {
                // SAFETY: the future stays in the `Arc` until it's dropped in its place, below.
                let future = unsafe { Pin::new_unchecked(future) };
                // The future is dropped after a panic, so nobody sees what it left half done.
                let poll = AssertUnwindSafe(|| future.poll(&mut Context::from_waker(&waker)));
                catch_unwind(poll).map_err(JoinError::Panicked)
            }
        };
        let output = match polled {
            Ok(Poll::Pending) => {
                if self.state.pause() {
                    self.pool.clone().push(self);
                }
                return;
            }
            Ok(Poll::Ready(output)) => Ok(output),
            Err(error) => Err(error),
        };
        // Its `drop` is code of the user, too, and may panic.
        let dropped = catch_unwind(AssertUnwindSafe(|| *place = None));
        self.state.finish();
        self.pool.forget(self.id);
        self.slot
            .fill(dropped.map_err(JoinError::Panicked).and(output));
    }

    fn abort(self: Arc<Self>) {
        self.aborted.store(true, Ordering::Release);
        self.wake();
    }
}

impl<F> Wake for Task<F>
where
    F: Future + Send + 'static,
    F::Output: Send + 'static,
{
    fn wake(self: Arc<Self>) {
        if self.state.wake() {
            self.pool.clone().push(self);
        }
    }

    fn wake_by_ref(self: &Arc<Self>) {
        if self.state.wake() {
            self.pool.push(Arc::clone(self) as Arc<dyn Run>);
        }
    }
}

/// Where a task leaves its result.
struct Slot<T>(Mutex<Contents<T>>);

struct Contents<T> {
    output: Option<Result<T, JoinError>>,
    waiting: Option<Waker>,
}

impl<T> Default for Slot<T> {
    fn default() -> Self {
        Slot(Mutex::new(Contents {
            output: None,
            waiting: None,
        }))
    }
}

impl<T> Slot<T> {
    fn lock(&self) -> MutexGuard<'_, Contents<T>> {
        self.0.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn fill(&self, output: Result<T, JoinError>) {
        let mut contents = self.lock();
        contents.output = Some(output);
        let waiting = contents.waiting.take();
        drop(contents);
        if let Some(waker) = waiting {
            waker.wake();
        }
    }
}

/// Why a task has no result.
pub enum JoinError {
    Aborted,
    /// With what was given to `panic!`.
    Panicked(Box<dyn Any + Send>),
}

impl fmt::Debug for JoinError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        fmt::Display::fmt(self, f)
    }
}

impl fmt::Display for JoinError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let message = match self {
            JoinError::Aborted => return f.write_str("the task was aborted"),
            JoinError::Panicked(with) => with
                .downcast_ref::<&str>()
                .copied()
                .or_else(|| with.downcast_ref::<String>().map(String::as_str)),
        };
        write!(f, "the task panicked: {}", message.unwrap_or("no message"))
    }
}

impl std::error::Error for JoinError {}

/// Waits for a task's result. Without it, the task runs on by itself.
pub struct JoinHandle<T> {
    task: Arc<dyn Run>,
    slot: Arc<Slot<T>>,
}

impl<T> JoinHandle<T> {
    /// Drops the future at the next `await`, unless it's done before that.
    pub fn abort(&self) {
        Arc::clone(&self.task).abort();
    }
}

impl<T> Future for JoinHandle<T> {
    type Output = Result<T, JoinError>;

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        let mut contents = self.slot.lock();
        match contents.output.take() {
            Some(output) => Poll::Ready(output),
            None => {
                contents.waiting = Some(cx.waker().clone());
                Poll::Pending
            }
        }
    }
}
```
:::

:::solution src/runtime.rs
```rust
//! Threads that run tasks.

use crate::future;
use crate::ring::Ring;
use crate::task::{JoinHandle, Run, Task};
use std::cell::RefCell;
use std::collections::HashMap;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError, Weak};
use std::thread;

/// What the threads share.
#[derive(Default)]
pub(crate) struct Pool {
    queue: Mutex<Queue>,
    arrived: Condvar,
    /// All tasks that aren't done, to end them when the runtime ends.
    tasks: Mutex<HashMap<u64, Weak<dyn Run>>>,
    next_id: AtomicU64,
}

#[derive(Default)]
struct Queue {
    ready: Ring<Arc<dyn Run>>,
    closed: bool,
}

fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    mutex.lock().unwrap_or_else(PoisonError::into_inner)
}

impl Pool {
    pub fn push(&self, task: Arc<dyn Run>) {
        lock(&self.queue).ready.push_back(task);
        self.arrived.notify_one();
    }

    pub fn forget(&self, id: u64) {
        lock(&self.tasks).remove(&id);
    }

    fn spawn<F>(self: &Arc<Self>, future: F) -> JoinHandle<F::Output>
    where
        F: Future + Send + 'static,
        F::Output: Send + 'static,
    {
        let id = self.next_id.fetch_add(1, Ordering::Relaxed);
        let (task, handle) = Task::new(id, Arc::clone(self), future);
        let task: Arc<dyn Run> = task;
        lock(&self.tasks).insert(id, Arc::downgrade(&task));
        self.push(task);
        handle
    }

    /// Runs tasks until the queue is closed.
    fn work(&self) {
        let nothing = |queue: &mut Queue| queue.ready.is_empty() && !queue.closed;
        loop {
            let mut queue = (self.arrived)
                .wait_while(lock(&self.queue), nothing)
                .unwrap_or_else(PoisonError::into_inner);
            if queue.closed {
                return;
            }
            let task = queue.ready.pop_front();
            drop(queue);
            if let Some(task) = task {
                task.run();
            }
        }
    }

    /// Ends all tasks, on this thread.
    fn abort_all(&self) {
        loop {
            let tasks: Vec<_> = lock(&self.tasks)
                .values()
                .filter_map(Weak::upgrade)
                .collect();
            if tasks.is_empty() {
                return;
            }
            tasks.into_iter().for_each(Run::abort);
            loop {
                // In a line of its own, so that the lock is gone before the task runs.
                let next = lock(&self.queue).ready.pop_front();
                let Some(task) = next else { break };
                task.run();
            }
        }
    }
}

thread_local! {
    static CURRENT: RefCell<Option<Arc<Pool>>> = const { RefCell::new(None) };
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
    let pool = CURRENT.with_borrow(Clone::clone);
    pool.expect("`spawn` was called outside of a runtime")
        .spawn(future)
}

/// When it's dropped, all its tasks end. So one of its own tasks must not be the one that drops it.
pub struct Runtime {
    pool: Arc<Pool>,
    threads: Vec<thread::JoinHandle<()>>,
}

impl Runtime {
    /// Starts so many threads.
    pub fn new(threads: usize) -> std::io::Result<Self> {
        let mut runtime = Runtime {
            pool: Arc::default(),
            threads: Vec::new(),
        };
        for n in 0..threads.max(1) {
            let pool = Arc::clone(&runtime.pool);
            let thread = thread::Builder::new()
                .name(format!("cinderloop-{n}"))
                .spawn(move || {
                    let _entered = Entered::new(&pool);
                    pool.work();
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
        lock(&self.pool.queue).closed = true;
        self.pool.arrived.notify_all();
        for thread in self.threads.drain(..) {
            let _ = thread.join();
        }
        self.pool.abort_all();
    }
}
```
:::

:::solution src/lib.rs
```rust
//! An async runtime, built from the ground up.

pub mod channel;
pub mod future;
pub mod ring;
pub mod runtime;
pub mod spsc;
mod state;
mod sync;
mod task;

pub use runtime::{Runtime, spawn};
pub use task::{JoinError, JoinHandle};
```
:::

:::solution tests/runtime.rs
```rust
#![cfg(not(loom))]

use cinderloop::channel::channel;
use cinderloop::future::yield_now;
use cinderloop::{JoinError, Runtime, spawn};
use std::future::pending;
use std::sync::Arc;
use std::sync::atomic::{AtomicU32, Ordering};

const MANY: u32 = if cfg!(miri) { 20 } else { 10_000 };

#[test]
fn tasks_run_and_return_something() {
    let runtime = Runtime::new(4).unwrap();
    let sum = runtime.block_on(async {
        let tasks: Vec<_> = (0..MANY)
            .map(|n| {
                spawn(async move {
                    yield_now().await;
                    n
                })
            })
            .collect();
        let mut sum = 0;
        for task in tasks {
            sum += task.await.unwrap();
        }
        sum
    });
    assert_eq!(sum, MANY * (MANY - 1) / 2);
}

#[test]
fn a_ring_of_tasks_passes_a_number_on() {
    let runtime = Runtime::new(4).unwrap();
    let last = runtime.block_on(async {
        let (mut first, mut receiver) = channel(1);
        for _ in 0..MANY / 10 {
            let (mut sender, next) = channel(1);
            spawn(async move {
                while let Some(n) = receiver.recv().await {
                    if sender.send(n + 1).await.is_err() {
                        break;
                    }
                }
            });
            receiver = next;
        }
        first.send(0).await.unwrap();
        receiver.recv().await
    });
    assert_eq!(last, Some(MANY / 10));
}

#[test]
fn a_panic_ends_one_task_and_nothing_else() {
    let runtime = Runtime::new(1).unwrap();
    runtime.block_on(async {
        let error = spawn(async { panic!("oh {}", "no") }).await.unwrap_err();
        assert_eq!(error.to_string(), "the task panicked: oh no");
        assert_eq!(spawn(async { 1 }).await.unwrap(), 1);
    });
}

struct CountDrop(Arc<AtomicU32>);

impl Drop for CountDrop {
    fn drop(&mut self) {
        self.0.fetch_add(1, Ordering::Relaxed);
    }
}

#[test]
fn an_aborted_task_is_dropped() {
    let runtime = Runtime::new(2).unwrap();
    let drops = Arc::new(AtomicU32::new(0));
    let guard = CountDrop(Arc::clone(&drops));
    runtime.block_on(async {
        let task = spawn(async move {
            let _guard = guard;
            pending::<()>().await;
        });
        yield_now().await;
        task.abort();
        assert!(matches!(task.await, Err(JoinError::Aborted)));
    });
    assert_eq!(drops.load(Ordering::Relaxed), 1);
}

#[test]
fn nothing_outlives_the_runtime() {
    let drops = Arc::new(AtomicU32::new(0));
    let runtime = Runtime::new(2).unwrap();
    runtime.block_on(async {
        for _ in 0..10 {
            let guard = CountDrop(Arc::clone(&drops));
            spawn(async move {
                // It waits for a task that never ends.
                let _guard = guard;
                let _ = spawn(pending::<()>()).await;
            });
        }
    });
    drop(runtime);
    assert_eq!(drops.load(Ordering::Relaxed), 10);
}

#[test]
#[allow(clippy::async_yields_async)] // the task is awaited without the runtime
fn a_task_can_not_drop_its_own_runtime() {
    let runtime = Arc::new(Runtime::new(1).unwrap());
    let own = Arc::clone(&runtime);
    let task = runtime.block_on(async {
        spawn(async move {
            while Arc::strong_count(&own) > 1 {
                yield_now().await;
            }
            drop(own);
        })
    });
    drop(runtime);
    let error = cinderloop::future::block_on(task).unwrap_err().to_string();
    assert!(error.contains("dropped by one of its own tasks"), "{error}");
}

#[test]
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

`src/sync.rs` also exports `AtomicU8` now, for both cases.

## Self-check

> [!CHECK]
> - What does `AGAIN` mean, and who reads it?
> - Why does `wake` write a value that doesn't change?
> - What gives one thread the right to touch the future without a lock?
> - Why does the runtime need a list of all tasks?

## Checkpoint

You have a runtime that runs thousands of tasks, survives their panics and cleans up after itself. But it only knows itself. There's no clock and no network. They come in [F3.5](/tracks/rust-full-scale/f3-5-clock-and-network).
