---
title: "F3.3: Futures by hand"
group: "Level 3: Engine (cinderloop)"
summary: "Take async apart: a future is a state, a waker is a doorbell, and await is a loop. Build block_on, join and a channel that sleeps, and meet the bug that every runtime fears, the lost wake-up."
tags: [rust, concurrency]
---
## What you'll build

A channel where nobody goes round in circles, and the few lines that make it run:

```rust
let (mut sender, mut receiver) = channel(16);
let sending = async move { sender.send("ember").await };
let receiving = async move { receiver.recv().await };
let (_, got) = block_on(join(sending, receiving));
assert_eq!(got, Some("ember"));
```

There's no `tokio` in here. At the end of this lesson, there isn't a line of this that you haven't written yourself.

## What you'll learn

- What the compiler makes of an `async fn`, by writing it yourself
- `Future`, `Poll`, `Waker` and `Context`: four small types, and that's all
- Why there's `Pin`
- The **lost wake-up**, and the rule that prevents it
- A case where even `Release` and `Acquire` aren't enough

## The plan

An `async fn` doesn't do anything when you call it. It returns a value that remembers **where it is**. That's a future, and it has one method:

```rust
pub trait Future {
    type Output;
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output>;
}
```

`poll` means "go as far as you can". The answer is either `Ready(value)` or `Pending`, which means "I have to wait for something". And there's an agreement: whoever says `Pending` must make sure that the **waker** in `cx` is called when it's worth asking again. Otherwise nobody ever asks.

## Step 1: do the compiler's work

Here's a small `async fn`, and the same thing by hand:

```rust
//! The same thing twice: once as an `async fn`, and once as what the compiler makes of it.

use cinderloop::channel::{Receiver, channel};
use cinderloop::future::{block_on, join};
use std::pin::Pin;
use std::task::{Context, Poll, ready};

async fn sum(mut numbers: Receiver<u32>) -> u32 {
    let first = numbers.recv().await.unwrap_or(0);
    let second = numbers.recv().await.unwrap_or(0);
    first + second
}

/// Where `sum` can be when it isn't running, with everything that it still needs there.
enum Sum {
    WaitsForFirst { numbers: Receiver<u32> },
    WaitsForSecond { numbers: Receiver<u32>, first: u32 },
    Done,
}

impl Future for Sum {
    type Output = u32;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<u32> {
        loop {
            match &mut *self {
                Sum::WaitsForFirst { numbers } => {
                    let first = ready!(numbers.poll_recv(cx)).unwrap_or(0);
                    let Sum::WaitsForFirst { numbers } = std::mem::replace(&mut *self, Sum::Done)
                    else {
                        unreachable!()
                    };
                    *self = Sum::WaitsForSecond { numbers, first };
                }
                Sum::WaitsForSecond { numbers, first } => {
                    let sum = *first + ready!(numbers.poll_recv(cx)).unwrap_or(0);
                    *self = Sum::Done;
                    return Poll::Ready(sum);
                }
                Sum::Done => panic!("polled after it was done"),
            }
        }
    }
}

fn main() {
    let (mut sender, receiver) = channel(1);
    let (mut sender2, receiver2) = channel(1);
    let (first, second) = (sum(receiver), Sum::WaitsForFirst { numbers: receiver2 });
    println!("async fn: {} bytes", size_of_val(&first));
    println!(" by hand: {} bytes", size_of_val(&second));
    let sending = async {
        for n in [3, 4] {
            sender.send(n).await.unwrap();
            sender2.send(n).await.unwrap();
        }
    };
    println!("{:?}", block_on(join(join(first, second), sending)).0);
}
```

```text
$ cargo run --example by_hand
async fn: 104 bytes
 by hand: 40 bytes
(7, 7)
```

Every `await` is a place where the function can stop. So there's a state for each, and it holds *what's still needed afterwards*. The compiler builds exactly such an `enum`. It needs more room than ours, because it also stores the inner futures of `recv()`, and it isn't as good at throwing things away as you are.

This explains a lot that seems strange about `async`:

- A future does nothing until it's polled. It's only a value.
- A thousand waiting tasks cost a thousand small values, and not a thousand threads.
- Cancelling means dropping the value. There's nothing running that you'd have to stop.
- A large array that lives across an `await` makes the future large.

### Why `Pin`?

The compiler's version stores `numbers` *and* the future `numbers.recv()`, which borrows it. So one field points at another field **in the same value**. If you moved it, the pointer would still point to the old place.

`Pin<&mut Self>` is the promise that the value won't be moved any more. The macro `pin!` puts a future into a place on the stack and hides the name, so that nobody can move it out. Our own `Sum` has no such pointer. So it's `Unpin`, and `&mut *self` just works.

## Step 2: somebody who asks

```rust
/// Wakes a sleeping thread.
struct Alarm {
    thread: Thread,
    rung: AtomicBool,
}

impl Wake for Alarm {
    fn wake(self: Arc<Self>) {
        self.wake_by_ref();
    }

    fn wake_by_ref(self: &Arc<Self>) {
        self.rung.store(true, Ordering::Release);
        self.thread.unpark();
    }
}

/// Runs one future on this thread until it's done.
pub fn block_on<F: Future>(future: F) -> F::Output {
    let mut future = pin!(future);
    let alarm = Arc::new(Alarm {
        thread: thread::current(),
        rung: AtomicBool::new(false),
    });
    let waker = Waker::from(Arc::clone(&alarm));
    let mut cx = Context::from_waker(&waker);
    loop {
        if let Poll::Ready(output) = future.as_mut().poll(&mut cx) {
            return output;
        }
        // `park` may also return without a reason, so only the flag counts.
        while !alarm.rung.swap(false, Ordering::Acquire) {
            thread::park();
        }
    }
}
```

That's a complete runtime, for one future. Ask. If it's not ready, sleep until the alarm rings. Ask again.

`Wake` is the safe way to make a waker, from an `Arc` of something of your own. `park` puts the thread to sleep. If `unpark` came first, `park` returns at once, so nothing is lost there. The flag is needed because `park` may also return for no reason at all, and then we shouldn't ask.

## Step 3: two at once

```rust
/// Runs two futures at the same time on the same thread, and waits for both.
pub async fn join<A: Future, B: Future>(a: A, b: B) -> (A::Output, B::Output) {
    let (mut a, mut b) = (pin!(a), pin!(b));
    let (mut first, mut second) = (None, None);
    poll_fn(|cx| {
        // Whichever is done must never be polled again.
        if first.is_none()
            && let Poll::Ready(output) = a.as_mut().poll(cx)
        {
            first = Some(output);
        }
        if second.is_none()
            && let Poll::Ready(output) = b.as_mut().poll(cx)
        {
            second = Some(output);
        }
        match (first.take(), second.take()) {
            (Some(a), Some(b)) => Poll::Ready((a, b)),
            unfinished => {
                (first, second) = unfinished;
                Poll::Pending
            }
        }
    })
    .await
}
```

There's still only one thread. Both futures are asked in turn, and each goes as far as it can. That's what `tokio::join!` does. `poll_fn` makes a future out of a closure, so you don't need an own type.

## Step 4: a channel that sleeps

`spsc` can say "nothing there". Now somebody has to ring when something comes. The obvious code in the receiver:

```rust
match self.queue.try_recv() {
    Ok(value) => Poll::Ready(Some(value)),
    Err(Empty::ForEver) => Poll::Ready(None),
    Err(Empty::Yet) => {
        self.bell.listen(cx.waker());
        Poll::Pending
    }
}
```

Look, and if there's nothing, leave your number and go to sleep. The sender puts something in and rings. What could go wrong?

## Break it: asleep next to a full queue

```text
$ RUSTFLAGS="--cfg loom" cargo test --release --test loom
deadlock; threads = [(Id(0), Blocked(Location(None))), (Id(1), Terminated)]
```

Loom has found an order in which the receiver sleeps for ever:

```text
receiver                         sender
looks: nothing there
                                 puts a value in
                                 rings: nobody is listening
leaves its number
sleeps ... and nobody will ever ring again
```

This is the **lost wake-up**. The gap is a few nanoseconds wide. In a test run, you'll never hit it. In production, it means that one connection in a million "just hangs", with an idle processor and nothing in any log.

The rule against it is short: **leave your number first, and then look once more.** Now either the look finds the value, or the sender comes later and finds the number.

```rust
/// For futures that are written by hand.
pub fn poll_recv(&mut self, cx: &mut Context<'_>) -> Poll<Option<T>> {
    for listening in [false, true] {
        if listening {
            self.bells.arrived.listen(cx.waker());
        }
        match self.queue.try_recv() {
            Ok(value) => {
                self.bells.room.ring();
                return Poll::Ready(Some(value));
            }
            Err(Empty::ForEver) => return Poll::Ready(None),
            Err(Empty::Yet) => {}
        }
    }
    Poll::Pending
}
```

The first round is only there for speed. Most of the time, there's something in the queue, and then the bell isn't needed at all.

## Step 5: a cheap bell, and the hardest line in this level

The waker is in a `Mutex`, and most of the time nobody is listening. So the sender shouldn't have to take the lock just to find that out. A flag says whether anybody is there:

```rust
/// Wakes one task that waits for something to change.
///
/// The one who waits: `listen`, and then **look again** before going to sleep.
/// The one who changes something: change it, and then `ring`.
struct Bell {
    listening: AtomicBool,
    waker: Mutex<Option<Waker>>,
}

impl Bell {
    fn new() -> Self {
        Bell {
            listening: AtomicBool::new(false),
            waker: Mutex::new(None),
        }
    }

    fn listen(&self, waker: &Waker) {
        *self.waker.lock().unwrap() = Some(waker.clone());
        self.listening.store(true, Ordering::Release);
        // One side writes "I'm listening" and reads the queue, the other one writes the queue and
        // reads "is anybody listening?". With both fences, at least one of them sees the other.
        fence(Ordering::SeqCst);
    }

    fn ring(&self) {
        fence(Ordering::SeqCst);
        // Most of the time, nobody is listening, and this is all it costs.
        if self.listening.load(Ordering::Acquire) {
            self.listening.store(false, Ordering::Relaxed);
            let waker = self.waker.lock().unwrap().take();
            if let Some(waker) = waker {
                waker.wake();
            }
        }
    }
}
```

What are the two `fence`s for? Let's take them out:

```text
deadlock; threads = [(Id(0), Blocked(Location(None))), (Id(1), Blocked(Location(None)))]
```

Each side **writes one thing and then reads another**:

```text
receiver: write "I'm listening"      sender: write the value
          read the queue                     read "is anybody listening?"
```

It must not happen that *both* read the old state. But that's exactly what processors do, and this time Intel and AMD do it as well: a write goes into a small waiting line first, and the next read overtakes it. `Release` and `Acquire` don't help. They keep things in order that were *before a write* or *after a read*, and here it's a write followed by a read.

`fence(SeqCst)` empties the waiting line. It's one of the few instructions that all threads see in the same order. Of the two fences, one comes first, and whoever is second sees what the other one wrote.

> [!TIP]
> If you ever have two threads that each write something and then look at what the other one wrote, stop. It's this pattern, and nearly nobody gets it right the first time. A `Mutex` around both is always correct, and mostly fast enough. We use the fence because it's *measurable* here, and because loom has checked it.

> [!INTERVIEW]
> *"What happens when a future returns `Pending`, and who polls it again?"* The future has stored the waker somewhere, with a timer, a socket or a channel. When something happens there, somebody calls `wake`. That puts the task back into the runtime's queue. Nobody asks in a loop. If a future returns `Pending` without storing the waker, it's never polled again, and that's the most common mistake in futures written by hand.

## Practice

**1.** Why is `cx.waker()` stored anew at each `poll`? The first one would be enough, wouldn't it?

:::answer
The future may have moved to another task in the meantime. For example, somebody polls it once with a time limit, and then hands it to `spawn`. The old waker would then wake the wrong task. The rule is that only the waker of the *last* poll counts.
:::

**2.** Write `select`, which waits for whichever of two futures is done first.

:::solution
```rust
pub enum Either<A, B> {
    First(A),
    Second(B),
}

/// Waits for whichever is done first, and drops the other one.
pub async fn select<A: Future, B: Future>(a: A, b: B) -> Either<A::Output, B::Output> {
    let (mut a, mut b) = (pin!(a), pin!(b));
    poll_fn(|cx| {
        if let Poll::Ready(output) = a.as_mut().poll(cx) {
            return Poll::Ready(Either::First(output));
        }
        b.as_mut().poll(cx).map(Either::Second)
    })
    .await
}
```

When `select` is done, `a` and `b` go out of scope. So the loser is dropped in the middle of its work. That's where the rule about cancel safety in F2.4 comes from. This version also prefers `a` when both are ready. `tokio::select!` throws dice.
:::

**3.** What does `yield_now` do, and why does it call its own waker?

:::answer
It returns `Pending` once, so that others get a turn. By the agreement, whoever says `Pending` has to make sure that they're asked again. There's nothing to wait for, so it rings at once itself. Without this line, the task would sleep for ever.
:::

## The project so far

:::solution src/future.rs
```rust
//! The smallest things that futures need: somebody who runs them, and a way to combine them.

use std::future::poll_fn;
use std::pin::pin;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::task::{Context, Poll, Wake, Waker};
use std::thread::{self, Thread};

/// Wakes a sleeping thread.
struct Alarm {
    thread: Thread,
    rung: AtomicBool,
}

impl Wake for Alarm {
    fn wake(self: Arc<Self>) {
        self.wake_by_ref();
    }

    fn wake_by_ref(self: &Arc<Self>) {
        self.rung.store(true, Ordering::Release);
        self.thread.unpark();
    }
}

/// Runs one future on this thread until it's done.
pub fn block_on<F: Future>(future: F) -> F::Output {
    let mut future = pin!(future);
    let alarm = Arc::new(Alarm {
        thread: thread::current(),
        rung: AtomicBool::new(false),
    });
    let waker = Waker::from(Arc::clone(&alarm));
    let mut cx = Context::from_waker(&waker);
    loop {
        if let Poll::Ready(output) = future.as_mut().poll(&mut cx) {
            return output;
        }
        // `park` may also return without a reason, so only the flag counts.
        while !alarm.rung.swap(false, Ordering::Acquire) {
            thread::park();
        }
    }
}

/// Runs two futures at the same time on the same thread, and waits for both.
pub async fn join<A: Future, B: Future>(a: A, b: B) -> (A::Output, B::Output) {
    let (mut a, mut b) = (pin!(a), pin!(b));
    let (mut first, mut second) = (None, None);
    poll_fn(|cx| {
        // Whichever is done must never be polled again.
        if first.is_none()
            && let Poll::Ready(output) = a.as_mut().poll(cx)
        {
            first = Some(output);
        }
        if second.is_none()
            && let Poll::Ready(output) = b.as_mut().poll(cx)
        {
            second = Some(output);
        }
        match (first.take(), second.take()) {
            (Some(a), Some(b)) => Poll::Ready((a, b)),
            unfinished => {
                (first, second) = unfinished;
                Poll::Pending
            }
        }
    })
    .await
}

/// Lets all the others go first.
pub async fn yield_now() {
    let mut yielded = false;
    poll_fn(|cx| {
        if yielded {
            return Poll::Ready(());
        }
        yielded = true;
        cx.waker().wake_by_ref();
        Poll::Pending
    })
    .await
}
```
:::

:::solution src/channel.rs
```rust
//! A queue between two tasks. Whoever has to wait sleeps, instead of asking again and again.

use crate::spsc::{self, Empty};
use crate::sync::{Arc, AtomicBool, Mutex, Ordering, fence};
use std::future::poll_fn;
use std::task::{Context, Poll, Waker};

/// Wakes one task that waits for something to change.
///
/// The one who waits: `listen`, and then **look again** before going to sleep.
/// The one who changes something: change it, and then `ring`.
struct Bell {
    listening: AtomicBool,
    waker: Mutex<Option<Waker>>,
}

impl Bell {
    fn new() -> Self {
        Bell {
            listening: AtomicBool::new(false),
            waker: Mutex::new(None),
        }
    }

    fn listen(&self, waker: &Waker) {
        *self.waker.lock().unwrap() = Some(waker.clone());
        self.listening.store(true, Ordering::Release);
        // One side writes "I'm listening" and reads the queue, the other one writes the queue and
        // reads "is anybody listening?". With both fences, at least one of them sees the other.
        fence(Ordering::SeqCst);
    }

    fn ring(&self) {
        fence(Ordering::SeqCst);
        // Most of the time, nobody is listening, and this is all it costs.
        if self.listening.load(Ordering::Acquire) {
            self.listening.store(false, Ordering::Relaxed);
            let waker = self.waker.lock().unwrap().take();
            if let Some(waker) = waker {
                waker.wake();
            }
        }
    }
}

struct Bells {
    arrived: Bell,
    room: Bell,
}

pub struct Sender<T> {
    queue: spsc::Sender<T>,
    bells: Arc<Bells>,
}

pub struct Receiver<T> {
    queue: spsc::Receiver<T>,
    bells: Arc<Bells>,
}

/// A channel with room for at least `room` values.
pub fn channel<T>(room: usize) -> (Sender<T>, Receiver<T>) {
    let (sender, receiver) = spsc::channel(room);
    let bells = Arc::new(Bells {
        arrived: Bell::new(),
        room: Bell::new(),
    });
    let sender = Sender {
        queue: sender,
        bells: Arc::clone(&bells),
    };
    let receiver = Receiver {
        queue: receiver,
        bells,
    };
    (sender, receiver)
}

impl<T> Sender<T> {
    /// Waits for room. Gives the value back if the receiver is gone.
    pub async fn send(&mut self, value: T) -> Result<(), T> {
        let mut value = Some(value);
        poll_fn(|cx| self.poll_send(&mut value, cx)).await
    }

    fn poll_send(&mut self, value: &mut Option<T>, cx: &mut Context<'_>) -> Poll<Result<(), T>> {
        for listening in [false, true] {
            if listening {
                self.bells.room.listen(cx.waker());
            }
            let next = value.take().expect("polled again after it was done");
            if self.queue.is_closed() {
                return Poll::Ready(Err(next));
            }
            match self.queue.try_send(next) {
                Ok(()) => {
                    self.bells.arrived.ring();
                    return Poll::Ready(Ok(()));
                }
                Err(back) => *value = Some(back),
            }
        }
        Poll::Pending
    }
}

impl<T> Receiver<T> {
    /// Waits for the next value. `None` if the sender is gone and nothing is left.
    pub async fn recv(&mut self) -> Option<T> {
        poll_fn(|cx| self.poll_recv(cx)).await
    }

    /// For futures that are written by hand.
    pub fn poll_recv(&mut self, cx: &mut Context<'_>) -> Poll<Option<T>> {
        for listening in [false, true] {
            if listening {
                self.bells.arrived.listen(cx.waker());
            }
            match self.queue.try_recv() {
                Ok(value) => {
                    self.bells.room.ring();
                    return Poll::Ready(Some(value));
                }
                Err(Empty::ForEver) => return Poll::Ready(None),
                Err(Empty::Yet) => {}
            }
        }
        Poll::Pending
    }
}

impl<T> Drop for Sender<T> {
    fn drop(&mut self) {
        self.queue.close();
        self.bells.arrived.ring();
    }
}

impl<T> Drop for Receiver<T> {
    fn drop(&mut self) {
        self.queue.close();
        self.bells.room.ring();
    }
}
```
:::

:::solution tests/channel.rs
```rust
#![cfg(not(loom))]

use cinderloop::channel::channel;
use cinderloop::future::{block_on, join, yield_now};
use std::cell::RefCell;
use std::thread;

#[test]
fn two_futures_take_turns_on_one_thread() {
    let (mut sender, mut receiver) = channel(2);
    let sending = async move {
        for n in 0..100 {
            sender.send(n).await.unwrap();
        }
    };
    let receiving = async move {
        let mut got = Vec::new();
        while let Some(n) = receiver.recv().await {
            got.push(n);
        }
        got
    };
    let ((), got) = block_on(join(sending, receiving));
    assert!(got.into_iter().eq(0..100));
}

#[test]
fn it_works_between_two_threads() {
    let count = if cfg!(miri) { 100 } else { 200_000 };
    let (mut sender, mut receiver) = channel(16);
    let sending = thread::spawn(move || {
        block_on(async {
            for n in 0..count {
                sender.send(Box::new(n)).await.unwrap();
            }
        });
    });
    block_on(async {
        for n in 0..count {
            assert_eq!(receiver.recv().await.as_deref(), Some(&n));
        }
        assert_eq!(receiver.recv().await, None);
    });
    sending.join().unwrap();
}

#[test]
fn a_waiting_sender_hears_that_the_receiver_has_left() {
    let (mut sender, receiver) = channel(1);
    block_on(async {
        sender.send(1).await.unwrap();
        let (result, ()) = join(sender.send(2), async { drop(receiver) }).await;
        assert_eq!(result, Err(2));
    });
}

#[test]
fn yielding_lets_the_other_one_go_first() {
    let log = RefCell::new(String::new());
    let say = async |text: &str| {
        for letter in text.chars() {
            log.borrow_mut().push(letter);
            yield_now().await;
        }
    };
    block_on(join(say("ace"), say("bdf")));
    assert_eq!(log.into_inner(), "abcdef");
}
```
:::

:::solution Changes in the other files
`src/lib.rs` gets `pub mod channel;` and `pub mod future;`. In `src/sync.rs`, `Mutex` and `fence` are new. Both ends in `src/spsc.rs` get a method `close`, which stores `true` in `closed`, and their `Drop` calls it. In `Cargo.toml`, loom needs a feature:

```toml
loom = { version = "0.7.3", features = ["futures"] }
```

And one more test in `tests/loom.rs`, with `use loom::future::block_on;`:

```rust
fn nobody_sleeps_through_the_bell() {
    loom::model(|| {
        let (mut sender, mut receiver) = cinderloop::channel::channel(1);
        let sending = thread::spawn(move || {
            block_on(async {
                for n in 0..2 {
                    sender.send(n).await.unwrap();
                }
            });
        });
        block_on(async {
            assert_eq!(receiver.recv().await, Some(0));
            assert_eq!(receiver.recv().await, Some(1));
            assert_eq!(receiver.recv().await, None);
        });
        sending.join().unwrap();
    });
}
```
:::

## Self-check

> [!CHECK]
> - What's inside the value that an `async fn` returns?
> - What must a future have done before it returns `Pending`?
> - In which order do you leave your number and look at the queue?
> - When isn't `Release` with `Acquire` enough?

## Checkpoint

`async` isn't magic any more. It's an `enum`, a loop and a doorbell. So far, one thread runs one future. In [F3.4](/tracks/rust-full-scale/f3-4-threads-and-tasks), it's many threads and as many tasks as you like.
