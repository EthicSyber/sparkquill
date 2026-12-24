---
title: "F3.2: Two threads, no lock"
group: "Level 3: Engine (cinderloop)"
summary: "Pass values between two threads with atomics alone. Learn what Release and Acquire promise, let loom try every possible order, and find out why the same benchmark gives such different answers."
tags: [rust, concurrency, performance]
---
## What you'll build

A queue for exactly one sender and one receiver. It's called SPSC, for "single producer, single consumer". Ten million numbers from one thread to another:

```text
 Mutex<VecDeque>:  54.1 to 144.3 ns for each number
 std::sync::mpsc:  14.0 to  15.1 ns for each number
            spsc:   1.4 to  17.3 ns for each number
```

The last line needs an explanation, and you'll get it.

## What you'll learn

- Why threads don't agree about the order in which things happen
- `Relaxed`, `Release` and `Acquire`, as promises
- `loom`, which tries **all** orders and not just the usual ones
- How two threads slow each other down without sharing a single value
- Turning "only one may call this" into something the compiler checks

## The plan

The ring from F3.1 has a `head` and a `len`, and both sides would change `len`. That's the end of it without a lock. So use two numbers that only ever go up:

- `sent`: how many values were ever put in. **Only the sender writes it.**
- `taken`: how many were ever taken out. **Only the receiver writes it.**

The value number `n` is in the place `n % size`. If the size is a power of two, that's `n & (size - 1)`, which is faster and still right when the counter starts again at 0.

With this, each place has one owner at any time. The places from `taken` to `sent` belong to the receiver, and the others to the sender. No place is ever used by both. But the *handing over* needs care.

## Step 1: what "before" means between threads

The sender does two things: write the value, then raise `sent`. Does the receiver see them in this order?

**Not by itself.** The compiler may swap two writes if one thread alone can't tell the difference. Processors do that, too, and phones and Macs with ARM chips do it a lot. So the receiver could see the new number and still find the old bytes in the place.

You have to ask for the order, and the two sides have to do it together:

- `Release` when writing: *everything I did before this belongs to it.*
- `Acquire` when reading: *if I see your number, I also see everything that belongs to it.*
- `Relaxed` promises only the number itself, and nothing about anything else.

Think of a parcel. `Release` closes the box and puts it on the counter. `Acquire` takes the box and opens it. Whoever only *hears* that there's a box doesn't know what's inside.

## Step 2: send and receive

```rust
/// Two processor cores that write to the same 64 bytes (128 on some) slow each other down,
/// even if they write to different ones of them.
#[repr(align(128))]
struct Apart<T>(T);

/// Both counters only ever go up, and on a 32-bit machine they start again at 0 at some point.
/// That's all right, because the number of places is a power of two. The value number `n` is in the place `n & mask`.
///
/// - The places `taken..sent` hold values and belong to the receiver.
/// - The others are free and belong to the sender.
struct Shared<T> {
    places: Box<[UnsafeCell<MaybeUninit<T>>]>,
    /// Only the sender changes it.
    sent: Apart<AtomicUsize>,
    /// Only the receiver changes it.
    taken: Apart<AtomicUsize>,
    closed: AtomicBool,
}

// SAFETY: at any time, each place belongs to one side only, and it's handed over with `Release`
// and `Acquire`. Values move from one thread to the other, so they have to be `Send`.
unsafe impl<T: Send> Sync for Shared<T> {}
```

`MaybeUninit` is the type for "memory that may not be a value yet". `UnsafeCell` is the only way in Rust to change something behind a `&`. `Mutex` and `Cell` are made of it as well.

```rust
/// Gives the value back if there's no room.
pub fn try_send(&mut self, value: T) -> Result<(), T> {
    let room = self.shared.places.len();
    if self.sent.wrapping_sub(self.taken) == room {
        // `Acquire`: the receiver has finished reading the places that it says are free.
        self.taken = self.shared.taken.0.load(Ordering::Acquire);
        if self.sent.wrapping_sub(self.taken) == room {
            return Err(value);
        }
    }
    self.shared.place(self.sent).with_mut(|place| {
        // SAFETY: the place is free, so it's ours, and the receiver stays away from it.
        unsafe { (*place).write(value) };
    });
    self.sent = self.sent.wrapping_add(1);
    // `Release`: whoever sees this number also sees the value that was written before.
    self.shared.sent.0.store(self.sent, Ordering::Release);
    Ok(())
}
```

```rust
pub fn try_recv(&mut self) -> Result<T, Empty> {
    if self.taken == self.sent {
        // In this order: whatever was sent before closing is seen after it.
        let closed = self.shared.closed.load(Ordering::Acquire);
        self.sent = self.shared.sent.0.load(Ordering::Acquire);
        if self.taken == self.sent {
            return Err(if closed { Empty::ForEver } else { Empty::Yet });
        }
    }
    let value = self.shared.place(self.taken).with_mut(|place| {
        // SAFETY: the place holds a value, and it's ours until we say that it's free.
        unsafe { (*place).assume_init_read() }
    });
    self.taken = self.taken.wrapping_add(1);
    // `Release`: whoever sees that the place is free also sees that we're done with it.
    self.shared.taken.0.store(self.taken, Ordering::Release);
    Ok(value)
}
```

There's a pair of `Release` and `Acquire` for each direction. One hands over full places, and the other one gives them back empty. The second is easy to forget: the receiver must have *finished* reading before the sender writes over it.

Look at `closed` in `try_recv`, too. It's read **before** `sent`. The other way round, this could happen: we see "nothing there", then the sender sends one last value and closes, and we see "closed". The value would be lost. Ask first whether it's over, and then look one last time.

### The type does the counting

"Exactly one sender" is a rule that this code relies on. If two threads called `try_send` at the same time, both would write to the same place. But there's no warning in the documentation, because it can't happen. `try_send` needs `&mut self`, and `Sender` has no `Clone`. Whoever wants to use it from two threads can't even write that down.

## Break it: one word

Change `Release` to `Relaxed` in `try_send`:

```rust
self.shared.sent.0.store(self.sent, Ordering::Relaxed);
```

```text
$ cargo test
test everything_arrives_in_order ... ok
```

A million values arrive, all in order. On an Intel or AMD processor, you can run this for a year: they never swap two writes, so `Release` costs nothing there and changes nothing. On an ARM chip, or after a change in the compiler, it breaks once in a while, and nobody will find out why.

You can't find this by trying it often. You need something that knows the *rules*. Miri does:

```text
error: Undefined Behavior: Data race detected between (1) retag write on thread `unnamed-2`
       and (2) retag read of type `std::mem::MaybeUninit<std::boxed::Box<i32>>`
```

And there's something stronger.

## Step 3: try every order

`loom` runs a small test again and again. Each time, it lets the threads take their steps in another order, and it lets each read return any value that the rules allow. It doesn't stop until it has tried them all.

For that, it has to replace everything that threads share. So one small file decides where these things come from:

```rust
//! What threads share. In tests with `--cfg loom`, it all comes from loom, which tries every order.

#[cfg(loom)]
pub use loom::{
    cell::UnsafeCell,
    sync::Arc,
    sync::atomic::{AtomicBool, AtomicUsize, Ordering},
};
#[cfg(not(loom))]
pub use std::{
    sync::Arc,
    sync::atomic::{AtomicBool, AtomicUsize, Ordering},
};

/// Like the one in `std`, with loom's way of asking for access.
#[cfg(not(loom))]
#[derive(Debug, Default)]
pub struct UnsafeCell<T>(std::cell::UnsafeCell<T>);

#[cfg(not(loom))]
impl<T> UnsafeCell<T> {
    pub const fn new(value: T) -> Self {
        UnsafeCell(std::cell::UnsafeCell::new(value))
    }

    pub fn with_mut<R>(&self, f: impl FnOnce(*mut T) -> R) -> R {
        f(self.0.get())
    }
}
```

```toml
[target.'cfg(loom)'.dependencies]
loom = "0.7"
```

```rust
fn values_arrive_whole_and_in_order() {
    loom::model(|| {
        let (mut sender, mut receiver) = channel(2);
        let sending = thread::spawn(move || {
            for n in 0..3 {
                let mut value = Box::new(n);
                while let Err(back) = sender.try_send(value) {
                    value = back;
                    thread::yield_now();
                }
            }
        });
        let mut expected = 0;
        loop {
            match receiver.try_recv() {
                Ok(value) => {
                    assert_eq!(*value, expected);
                    expected += 1;
                }
                Err(Empty::Yet) => thread::yield_now(),
                Err(Empty::ForEver) => break,
            }
        }
        assert_eq!(expected, 3);
        sending.join().unwrap();
    });
}
```

```text
$ RUSTFLAGS="--cfg loom" cargo test --release --test loom
test values_arrive_whole_and_in_order ... ok
test nothing_is_lost_when_one_side_leaves ... ok
```

And with the wrong word:

```text
Causality violation: Concurrent write accesses to `UnsafeCell`.
```

Three values and two places are enough. A mistake with three values is the same as with three million. Keep the tests small, because the number of orders explodes: each value more makes many times as many.

> [!INTERVIEW]
> *"What does `Ordering::Release` do?"* It's a promise to whoever reads this very write with `Acquire`: they also see everything I did before. Then add what it's **not**: it doesn't make anything faster to arrive, and it isn't a lock. If you know one more sentence, say that `Relaxed` is fine for a counter, where the number is all there is.

## Step 4: why isn't it faster?

A simple version of this queue is correct, and hardly better than the one in `std`. Two things are in the way, and you can't see either of them in the code.

**Asking the other side is expensive.** Each core has its own small and fast memory. When the other core has just changed `taken`, the new value has to be fetched from over there, and that takes as long as a hundred additions. So `try_send` remembers the last answer and only asks when it seems to be full. One question is enough for many values.

**Neighbours disturb each other.** Memory moves between cores in pieces of 64 bytes. If `sent` and `taken` are in the same piece, each write by one side takes the piece away from the other, although they use different numbers. That's **false sharing**. `#[repr(align(128))]` puts them far apart.

Now measure, each version five times:

```text
always ask the other side:    7.4 to 23.7 ns
counters side by side:        1.5 to 29.1 ns
both improved:                1.4 to 17.3 ns
```

What do you do with numbers like these? Not take the average! There are *two* situations in there:

- **The sides are far apart.** The queue is half full, each side works in its own part, and rarely asks. That's the 1.4 ns.
- **The receiver is right behind the sender.** The queue is always nearly empty, so each value needs a question to the other core, whatever we do. That's the 17 ns.

Which one you get depends on tiny differences in speed. So the honest result is a sentence: *up to ten times as fast as `std` when there's something in the queue, and about the same when there isn't.* If you'd only seen the best run, you'd promise too much. With only the worst, you'd have thrown the improvement away.

## Practice

**1.** Who drops the values that were sent and never taken? And why is `Relaxed` enough there?

:::answer
`Drop for Shared`. It runs when the last of the two `Arc`s goes, so both sides are gone. `Arc` uses `Release` and `Acquire` itself when it counts down, so the thread that does the cleaning sees everything the other one did. Whoever is alone doesn't need an order any more.
:::

**2.** In `try_recv`, `closed` and `sent` are read with `Acquire`. Somebody swaps the two lines. Would the tests find it?

:::hint
Which of the two loom tests lets the sender leave while the receiver is still looking?
:::

:::answer
The ordinary test almost never: the sender would have to send and close exactly between two instructions. The first loom test does, because it tries that order as well. The receiver would leave with `ForEver`, although a value is still there, and `assert_eq!(expected, 3)` fails. Try it!
:::

**3.** Why doesn't `Sender` have a method `len`, "how many are in the queue right now"?

:::answer
It could only say how many there *were*. When the answer arrives, the other side may have taken half of them. Every use of such a number is a trap, such as "if there's one in there, `recv` can't fail". It's fine for a dashboard, and then it should be called something like `len_estimate`.
:::

## The project so far

:::solution src/spsc.rs
```rust
//! A queue for exactly one sender and one receiver, without a lock.

use crate::sync::{Arc, AtomicBool, AtomicUsize, Ordering, UnsafeCell};
use std::mem::MaybeUninit;

/// Two processor cores that write to the same 64 bytes (128 on some) slow each other down,
/// even if they write to different ones of them.
#[repr(align(128))]
struct Apart<T>(T);

/// Both counters only ever go up, and on a 32-bit machine they start again at 0 at some point.
/// That's all right, because the number of places is a power of two. The value number `n` is in the place `n & mask`.
///
/// - The places `taken..sent` hold values and belong to the receiver.
/// - The others are free and belong to the sender.
struct Shared<T> {
    places: Box<[UnsafeCell<MaybeUninit<T>>]>,
    /// Only the sender changes it.
    sent: Apart<AtomicUsize>,
    /// Only the receiver changes it.
    taken: Apart<AtomicUsize>,
    closed: AtomicBool,
}

// SAFETY: at any time, each place belongs to one side only, and it's handed over with `Release`
// and `Acquire`. Values move from one thread to the other, so they have to be `Send`.
unsafe impl<T: Send> Sync for Shared<T> {}

impl<T> Shared<T> {
    fn place(&self, n: usize) -> &UnsafeCell<MaybeUninit<T>> {
        &self.places[n & (self.places.len() - 1)]
    }
}

pub struct Sender<T> {
    shared: Arc<Shared<T>>,
    sent: usize,
    /// What `taken` was the last time we looked. Looking costs time, so do it only if we must.
    taken: usize,
}

pub struct Receiver<T> {
    shared: Arc<Shared<T>>,
    taken: usize,
    sent: usize,
}

/// Room for at least `room` values.
pub fn channel<T>(room: usize) -> (Sender<T>, Receiver<T>) {
    let places = (0..room.next_power_of_two()).map(|_| UnsafeCell::new(MaybeUninit::uninit()));
    let shared = Arc::new(Shared {
        places: places.collect(),
        sent: Apart(AtomicUsize::new(0)),
        taken: Apart(AtomicUsize::new(0)),
        closed: AtomicBool::new(false),
    });
    let sender = Sender {
        shared: Arc::clone(&shared),
        sent: 0,
        taken: 0,
    };
    let receiver = Receiver {
        shared,
        taken: 0,
        sent: 0,
    };
    (sender, receiver)
}

impl<T> Sender<T> {
    /// Gives the value back if there's no room.
    pub fn try_send(&mut self, value: T) -> Result<(), T> {
        let room = self.shared.places.len();
        if self.sent.wrapping_sub(self.taken) == room {
            // `Acquire`: the receiver has finished reading the places that it says are free.
            self.taken = self.shared.taken.0.load(Ordering::Acquire);
            if self.sent.wrapping_sub(self.taken) == room {
                return Err(value);
            }
        }
        self.shared.place(self.sent).with_mut(|place| {
            // SAFETY: the place is free, so it's ours, and the receiver stays away from it.
            unsafe { (*place).write(value) };
        });
        self.sent = self.sent.wrapping_add(1);
        // `Release`: whoever sees this number also sees the value that was written before.
        self.shared.sent.0.store(self.sent, Ordering::Release);
        Ok(())
    }

    /// Whether the receiver is gone.
    pub fn is_closed(&self) -> bool {
        self.shared.closed.load(Ordering::Acquire)
    }
}

#[derive(Debug, PartialEq)]
pub enum Empty {
    /// Nothing right now.
    Yet,
    /// Nothing any more: the sender is gone, and everything it sent has been taken.
    ForEver,
}

impl<T> Receiver<T> {
    pub fn try_recv(&mut self) -> Result<T, Empty> {
        if self.taken == self.sent {
            // In this order: whatever was sent before closing is seen after it.
            let closed = self.shared.closed.load(Ordering::Acquire);
            self.sent = self.shared.sent.0.load(Ordering::Acquire);
            if self.taken == self.sent {
                return Err(if closed { Empty::ForEver } else { Empty::Yet });
            }
        }
        let value = self.shared.place(self.taken).with_mut(|place| {
            // SAFETY: the place holds a value, and it's ours until we say that it's free.
            unsafe { (*place).assume_init_read() }
        });
        self.taken = self.taken.wrapping_add(1);
        // `Release`: whoever sees that the place is free also sees that we're done with it.
        self.shared.taken.0.store(self.taken, Ordering::Release);
        Ok(value)
    }
}

impl<T> Drop for Sender<T> {
    fn drop(&mut self) {
        self.shared.closed.store(true, Ordering::Release);
    }
}

impl<T> Drop for Receiver<T> {
    fn drop(&mut self) {
        self.shared.closed.store(true, Ordering::Release);
    }
}

impl<T> Drop for Shared<T> {
    fn drop(&mut self) {
        // Both sides are gone, and `Arc` has made sure that we see all they did.
        let mut n = self.taken.0.load(Ordering::Relaxed);
        while n != self.sent.0.load(Ordering::Relaxed) {
            self.place(n).with_mut(|place| {
                // SAFETY: it was sent and never taken.
                unsafe { (*place).assume_init_drop() };
            });
            n = n.wrapping_add(1);
        }
    }
}
```
:::

:::solution tests/spsc.rs
```rust
#![cfg(not(loom))]

use cinderloop::spsc::{Empty, channel};
use std::sync::Arc;
use std::thread;

#[test]
fn it_is_full_and_empty_at_the_right_moments() {
    let (mut sender, mut receiver) = channel(2);
    assert_eq!(receiver.try_recv(), Err(Empty::Yet));
    assert_eq!(sender.try_send(1), Ok(()));
    assert_eq!(sender.try_send(2), Ok(()));
    assert_eq!(sender.try_send(3), Err(3));
    assert_eq!(receiver.try_recv(), Ok(1));
    assert_eq!(sender.try_send(3), Ok(()));
    drop(sender);
    assert_eq!(receiver.try_recv(), Ok(2));
    assert_eq!(receiver.try_recv(), Ok(3));
    assert_eq!(receiver.try_recv(), Err(Empty::ForEver));
}

#[test]
fn values_nobody_took_are_dropped() {
    let value = Arc::new(());
    let (mut sender, mut receiver) = channel(4);
    for _ in 0..3 {
        sender.try_send(Arc::clone(&value)).unwrap();
    }
    drop(receiver.try_recv());
    assert_eq!(Arc::strong_count(&value), 3);
    drop(receiver);
    assert!(sender.is_closed());
    drop(sender);
    assert_eq!(Arc::strong_count(&value), 1);
}

#[test]
fn everything_arrives_in_order() {
    let count = if cfg!(miri) { 200 } else { 1_000_000 };
    let (mut sender, mut receiver) = channel(64);
    thread::scope(|scope| {
        scope.spawn(move || {
            for n in 0..count {
                let mut value = Box::new(n);
                while let Err(back) = sender.try_send(value) {
                    value = back;
                    thread::yield_now();
                }
            }
        });
        let mut expected = 0;
        loop {
            match receiver.try_recv() {
                Ok(value) => {
                    assert_eq!(*value, expected);
                    expected += 1;
                }
                Err(Empty::Yet) => thread::yield_now(),
                Err(Empty::ForEver) => break,
            }
        }
        assert_eq!(expected, count);
    });
}
```
:::

:::solution tests/loom.rs
```rust
//! Tries every order in which two threads can take their steps:
//! RUSTFLAGS="--cfg loom" cargo test --release --test loom
#![cfg(loom)]

use cinderloop::spsc::{Empty, channel};
use loom::thread;

#[test]
fn values_arrive_whole_and_in_order() {
    loom::model(|| {
        let (mut sender, mut receiver) = channel(2);
        let sending = thread::spawn(move || {
            for n in 0..3 {
                let mut value = Box::new(n);
                while let Err(back) = sender.try_send(value) {
                    value = back;
                    thread::yield_now();
                }
            }
        });
        let mut expected = 0;
        loop {
            match receiver.try_recv() {
                Ok(value) => {
                    assert_eq!(*value, expected);
                    expected += 1;
                }
                Err(Empty::Yet) => thread::yield_now(),
                Err(Empty::ForEver) => break,
            }
        }
        assert_eq!(expected, 3);
        sending.join().unwrap();
    });
}

#[test]
fn nothing_is_lost_when_one_side_leaves() {
    loom::model(|| {
        let (mut sender, receiver) = channel(2);
        let sending = thread::spawn(move || {
            let _ = sender.try_send(Box::new(1));
            let _ = sender.try_send(Box::new(2));
        });
        drop(receiver);
        sending.join().unwrap();
    });
}
```
:::

:::solution examples/race.rs
```rust
//! Ten million numbers from one thread to another, in several ways, five times each.
use cinderloop::spsc::{self, Empty};
use std::collections::VecDeque;
use std::hint::spin_loop;
use std::sync::{Mutex, mpsc};
use std::thread;
use std::time::Instant;

const COUNT: u64 = 10_000_000;
const ROOM: usize = 1024;

/// Runs both sides and returns how many nanoseconds one number took.
fn race(send: impl FnOnce() + Send, receive: impl FnOnce() -> u64) -> f64 {
    let start = Instant::now();
    let sum = thread::scope(|scope| {
        scope.spawn(send);
        receive()
    });
    assert_eq!(sum, COUNT * (COUNT - 1) / 2);
    start.elapsed().as_nanos() as f64 / COUNT as f64
}

fn with_mutex() -> f64 {
    let queue = Mutex::new(VecDeque::with_capacity(ROOM));
    race(
        || {
            for n in 0..COUNT {
                loop {
                    let mut queue = queue.lock().unwrap();
                    if queue.len() < ROOM {
                        queue.push_back(n);
                        break;
                    }
                    drop(queue);
                    spin_loop();
                }
            }
        },
        || {
            let (mut sum, mut got) = (0, 0);
            while got < COUNT {
                match queue.lock().unwrap().pop_front() {
                    Some(n) => (sum, got) = (sum + n, got + 1),
                    None => spin_loop(),
                }
            }
            sum
        },
    )
}

fn with_std() -> f64 {
    let (sender, receiver) = mpsc::sync_channel(ROOM);
    race(
        move || (0..COUNT).for_each(|n| sender.send(n).unwrap()),
        || receiver.iter().sum(),
    )
}

fn with_ours() -> f64 {
    let (mut sender, mut receiver) = spsc::channel(ROOM);
    race(
        move || {
            for n in 0..COUNT {
                while sender.try_send(n).is_err() {
                    spin_loop();
                }
            }
        },
        || {
            let mut sum = 0;
            loop {
                match receiver.try_recv() {
                    Ok(n) => sum += n,
                    Err(Empty::Yet) => spin_loop(),
                    Err(Empty::ForEver) => return sum,
                }
            }
        },
    )
}

fn main() {
    let ways: [(&str, fn() -> f64); 3] = [
        ("Mutex<VecDeque>", with_mutex),
        ("std::sync::mpsc", with_std),
        ("spsc", with_ours),
    ];
    for (name, way) in ways {
        let mut times = [0; 5].map(|_| way());
        times.sort_by(f64::total_cmp);
        println!(
            "{name:>16}: {:5.1} to {:5.1} ns for each number",
            times[0], times[4]
        );
    }
}
```
:::

:::solution Cargo.toml
```toml
[package]
name = "cinderloop"
version = "0.1.0"
edition = "2024"

[dependencies]

[dev-dependencies]
proptest = "1.12.0"

[target.'cfg(loom)'.dependencies]
loom = "0.7.3"

[lints.rust]
unsafe_op_in_unsafe_fn = "deny"
unexpected_cfgs = { level = "warn", check-cfg = ["cfg(loom)"] }

[lints.clippy]
undocumented_unsafe_blocks = "deny"
```
:::

`src/lib.rs` gets the lines `pub mod spsc;` and `mod sync;`. `tests/ring.rs` starts with `#![cfg(not(loom))]` now, so it isn't run with loom.

## Self-check

> [!CHECK]
> - What can go wrong between two threads if both write and read in the right order in the code?
> - Which `Acquire` belongs to which `Release` here?
> - Why does a test with a million values prove less than one with three?
> - What is false sharing, and how do you get rid of it?

## Checkpoint

Two threads exchange values without ever waiting for each other. But when the queue is empty, the receiver goes round in circles and heats the room. In [F3.3](/tracks/rust-full-scale/f3-3-futures-by-hand), it learns to sleep, and you'll find out what `await` really is.
