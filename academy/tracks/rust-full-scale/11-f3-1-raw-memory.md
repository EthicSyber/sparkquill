---
title: "F3.1: A queue in raw memory"
group: "Level 3: Engine (cinderloop)"
summary: "Start your own async runtime at the very bottom, with unsafe code. Build a queue like the one in the standard library, write down what has to be true, and let Miri find the mistake that every test misses."
tags: [rust, memory]
---
## What you'll build

Level 3 goes below everything you've used so far. You'll write `cinderloop`, an async runtime: the thing that `tokio` is. At the end, the server from level 2 runs on it, and the real `redis-benchmark` can't tell the difference.

A runtime is mostly queues: tasks that can run, values between tasks. So here's the first piece, a queue in one block of memory:

```rust
let mut ring = Ring::new();
ring.push_back("tea");
ring.push_back("coffee");
assert_eq!(ring.pop_front(), Some("tea"));
```

The standard library has this as `VecDeque`, and in a normal program you'd use that one. Here, it's the smallest thing that shows what `unsafe` really asks of you.

## What you'll learn

- What `unsafe` allows, and what it doesn't switch off
- Writing down **invariants**, and one reason for each `unsafe` block
- Allocating, moving and freeing memory by hand
- What happens when a `drop` panics
- **Miri**, a slow computer that notices every broken rule

[Unsafe and FFI](/rust-reference/unsafe-and-ffi) explains the words. You also need Miri:

```bash
rustup toolchain install nightly --component miri,rust-src
cargo new --lib cinderloop && cd cinderloop
cargo add --dev proptest
```

## The plan

A queue in a `Vec` has a problem: taking something out at the front moves all the rest. A ring doesn't move anything. It remembers where the first value is, and at the end of the block, it goes on at the start:

```text
places   0    1    2    3    4    5    6    7
       [ F ][ G ][   ][   ][   ][ C ][ D ][ E ]
                                 ▲ head = 5, len = 5
```

Some places are empty here. In safe Rust, a `Vec<Option<T>>` could do this, with an extra mark for every value. We want memory that simply *isn't a value yet*, and that doesn't exist in safe Rust. So we keep track of it, and the compiler has to believe us.

## Step 1: what must be true

`unsafe` doesn't switch off the compiler. It only allows five more things, such as reading through a raw pointer. The rest is still checked. What changes is who's responsible: **you** now have to know that the pointer is right.

How do you know? You write down what is *always* true, and then make sure that each function leaves it that way:

```rust
/// What must be true between any two calls:
/// - `block` has room for `cap` values and comes from the global allocator, or `cap` is 0.
///   For types without a size, nothing is ever allocated, and `cap` is `usize::MAX`.
/// - `head < cap`, or both are 0, and `len <= cap`.
/// - The `len` places from `head` on, going round at the end, hold a value. The others don't.
pub struct Ring<T> {
    block: NonNull<T>,
    cap: usize,
    head: usize,
    len: usize,
    owns: PhantomData<T>,
}
```

This comment is the most important part of the file. Every `unsafe` block below leans on it. If you can't say why a block is allowed by pointing at one of these sentences, then it isn't.

All fields are private, so only this file can break the promise. That's the trick behind all safe Rust: `Vec`, `Arc` and `Mutex` are full of `unsafe` inside, and there's no way to misuse them from outside.

`PhantomData<T>` takes no space. It tells the compiler "this owns values of type `T`", which a pointer alone doesn't say.

### `Send` and `Sync` by hand

```rust
// SAFETY: a ring owns its values and shares nothing, like a `Vec`. So it may go wherever they may.
unsafe impl<T: Send> Send for Ring<T> {}
// SAFETY: with `&Ring<T>`, all one can get is `&T`.
unsafe impl<T: Sync> Sync for Ring<T> {}
```

The compiler gives these to a type automatically when all its fields have them. Raw pointers don't, as a precaution. So you have to say it, and you have to think about it: what can another thread do with `&Ring<T>`? It can get a `&T`, and nothing else. So `T: Sync` is what it takes.

> [!TIP]
> Add this to `Cargo.toml`, and clippy doesn't accept a block without a reason any more:
>
> ```toml
> [lints.clippy]
> undocumented_unsafe_blocks = "deny"
> ```

## Step 2: in and out

```rust
/// The place of the value number `n`, counted from the front.
fn place(&self, n: usize) -> usize {
    let until_end = self.cap - self.head;
    if n < until_end {
        self.head + n
    } else {
        n - until_end
    }
}

pub fn push_back(&mut self, value: T) {
    if self.len == self.cap {
        self.grow();
    }
    let place = self.place(self.len);
    // SAFETY: `len < cap`, so `place` is inside the block, and it's free.
    unsafe { self.block.add(place).write(value) };
    self.len += 1;
}

pub fn pop_front(&mut self) -> Option<T> {
    if self.len == 0 {
        return None;
    }
    let place = self.head;
    self.head = self.place(1);
    self.len -= 1;
    // SAFETY: there was a value at `head`. From now on, the place counts as free,
    // so nobody reads it a second time.
    Some(unsafe { self.block.add(place).read() })
}
```

`write` puts a value into a place *without* dropping what was there, because nothing was. An ordinary `*place = value` would first drop the "old value", which is just random bytes.

`read` makes a copy of the bytes. For a moment, the value exists twice. That's why `head` and `len` change **before**: from then on, the place counts as empty, and nobody will read or drop the first copy.

`place` looks as if it could be shorter, `(self.head + n) % self.cap`. For types without a size, such as `()`, `cap` is `usize::MAX`, and then the sum would overflow.

## Step 3: more room

```rust
    /// Moves everything into a block that's twice as large.
    #[cold]
    fn grow(&mut self) {
        assert!(!Self::NO_SIZE, "too many values");
        let cap = (self.cap * 2).max(4);
        let layout = Layout::array::<T>(cap).expect("too many values");
        // SAFETY: the layout isn't empty: `cap` is at least 4, and `T` has a size.
        let block = unsafe { alloc::alloc(layout) };
        let Some(block) = NonNull::new(block.cast::<T>()) else {
            alloc::handle_alloc_error(layout)
        };
        let (first, second) = self.parts();
        // SAFETY: the new block is larger than both parts together, and it's not the old one.
        unsafe {
            block.copy_from_nonoverlapping(first.cast(), first.len());
            let rest = block.add(first.len());
            rest.copy_from_nonoverlapping(second.cast(), second.len());
        }
        self.free_block();
        self.block = block;
        self.cap = cap;
        self.head = 0;
    }

    /// Gives the block back. The values in it have to be moved or dropped already.
    fn free_block(&mut self) {
        if self.cap > 0 && !Self::NO_SIZE {
            let layout = Layout::array::<T>(self.cap).expect("it worked in `grow`");
            // SAFETY: `grow` allocated the block with this very layout.
            unsafe { alloc::dealloc(self.block.as_ptr().cast(), layout) };
            self.cap = 0;
        }
    }
}
```

Three details that are easy to get wrong:

- `alloc` with a size of 0 isn't allowed. So types without a size never come here.
- It may return null, when there's no memory left. `handle_alloc_error` ends the program properly then.
- `dealloc` needs **exactly** the layout that `alloc` got. That's one more reason for `cap` to always be right.

## Step 4: when `drop` panics

```rust
pub fn clear(&mut self) {
    let (first, second) = self.parts();
    // First forget them, then drop them. If a `drop` panics, some values are never dropped,
    // but none is dropped twice.
    self.head = 0;
    self.len = 0;
    // SAFETY: these were all the values, and nobody else can reach them any more.
    unsafe {
        first.drop_in_place();
        second.drop_in_place();
    }
}
```

Why are the numbers set to 0 *before* the values are dropped? `drop` runs somebody else's code, and that code can panic. Then `clear` ends in the middle. If the ring still thought that it had these values, its own `Drop` would drop them all a second time.

This way round, a panic may mean that some values are never dropped. That's a **leak**, and it's harmless. Dropping twice isn't. When you can't have both, choose the leak.

```rust
fn a_panic_while_dropping_drops_nothing_twice() {
    let drops = Cell::new(0);
    let mut ring = Ring::new();
    for n in 0..4 {
        ring.push_back(Noisy {
            drops: &drops,
            panics: n == 1,
        });
    }
    assert!(catch_unwind(AssertUnwindSafe(|| ring.clear())).is_err());
    drop(ring);
    assert_eq!(drops.get(), 4);
}
```

With the two lines in the wrong order, this test fails: the ring drops its values again, and the second one panics again.

## Step 5: tests, and a model

`VecDeque` does the same, and it's been tested by millions of programs. So let both do the same random steps:

```rust
fn it_behaves_like_the_one_in_std(steps in prop::collection::vec(0..20u8, 0..200)) {
    let mut ring = Ring::new();
    let mut model = VecDeque::new();
    for (n, step) in steps.into_iter().enumerate() {
        match step {
            0 => {
                ring.clear();
                model.clear();
            }
            1..9 => prop_assert_eq!(ring.pop_front(), model.pop_front()),
            _ => {
                // A value on the heap, so that Miri sees every mistake with it.
                let value = Rc::new(n);
                ring.push_back(Rc::clone(&value));
                model.push_back(value);
            }
        }
        prop_assert_eq!(ring.len(), model.len());
        prop_assert!(ring.iter().eq(&model));
    }
}
```

`Rc` as a value isn't an accident. It lives on the heap, so each mistake with it touches memory that isn't ours any more.

## Break it: green tests, and still wrong

Here's how `clear` looked at first. `as_slices` already knew where the values are, so why not use it?

```rust
let (first, second) = self.as_slices();
let (first, second) = (ptr::from_ref(first), ptr::from_ref(second));
let (first, second) = (first.cast_mut(), second.cast_mut());
self.head = 0;
self.len = 0;
unsafe {
    ptr::drop_in_place(first);
    ptr::drop_in_place(second);
}
```

All tests were green, a thousand random runs included. Then Miri:

```text
$ cargo +nightly miri test
error: Undefined Behavior: trying to retag from <130735> for Unique permission at alloc41908[0x0],
       but that tag only grants SharedReadOnly permission for this location
help: <130735> was created by a SharedReadOnly retag at offsets [0x0..0x40]
   --> src/ring.rs:98:32
    |
 98 |         let (first, second) = (ptr::from_ref(first), ptr::from_ref(second));
    |                                ^^^^^^^^^^^^^^^^^^^^
```

`as_slices` returns `&[T]`. A `&` is a promise to the compiler: *nobody changes this as long as I have it.* The compiler uses that. It may keep a value in a register, or move a read past a write. Dropping a value changes it. So the pointer came from a promise not to write, and then we wrote.

`cast_mut` compiles, because it only changes the *type*. The permission stays what it was. A pointer in Rust isn't just a number. It also has a history.

That's **undefined behaviour**, and it doesn't mean "it crashes". It means that the compiler may assume it never happens. Today the program works. With the next version of the compiler, or with one more optimisation, it may not.

The fix is to never make a `&` when you want to write. `parts` returns raw pointers, and `as_slices` is built on top of that:

```rust
/// Where the values are, in order, in one or two pieces.
fn parts(&self) -> (NonNull<[T]>, NonNull<[T]>) {
    let first = self.len.min(self.cap - self.head);
    // SAFETY: `head` is inside the block, or both are 0.
    let start = unsafe { self.block.add(self.head) };
    (
        NonNull::slice_from_raw_parts(start, first),
        NonNull::slice_from_raw_parts(self.block, self.len - first),
    )
}

/// The values in order, in one or two pieces.
pub fn as_slices(&self) -> (&[T], &[T]) {
    let (first, second) = self.parts();
    // SAFETY: all these places hold values, and they can't change as long as `self` is borrowed.
    unsafe { (first.as_ref(), second.as_ref()) }
}
```

```text
$ cargo +nightly miri test
test a_panic_while_dropping_drops_nothing_twice ... ok
test every_value_is_dropped_once ... ok
test it_behaves_like_the_one_in_std ... ok
```

Miri doesn't run your program on the processor. It goes through it step by step, and it knows for each byte who may do what with it. That's more than a thousand times slower, so the random test runs only 20 times there.

> [!WARNING]
> Miri only sees what's *executed*. A line that no test reaches isn't checked. So it isn't a proof, and it's worth exactly as much as your tests are.

> [!INTERVIEW]
> *"When is it all right to use `unsafe`?"* When safe code can't do it, or when you've **measured** that it's too slow, and when the rule can be kept inside one small module. Then talk about how you check it: invariants in writing, a reason for each block, tests against a model, and Miri. "I was careful" isn't an answer.

## Practice

**1.** This version of `grow` copies everything at once. For which ring is it wrong, and how do you notice?

```rust
unsafe { block.copy_from_nonoverlapping(self.block.add(self.head), self.len) };
```

:::answer
For every ring that goes round at the end. It reads past the end of the old block. In the normal test run, the program died with `SIGSEGV`, and no word about where. Miri says it exactly: "attempting to access 32 bytes, but got alloc363586+0x10 which is only 16 bytes from the end of the allocation", with the line. As long as nobody pops, `head` is 0 and it works. So a test that only pushes doesn't find it.
:::

**2.** Write `pop_back`. What's the reason for its `unsafe` block?

:::solution
```rust
pub fn pop_back(&mut self) -> Option<T> {
    self.len = self.len.checked_sub(1)?;
    let place = self.place(self.len);
    // SAFETY: that was the last place with a value, and now it counts as free.
    Some(unsafe { self.block.add(place).read() })
}
```

Add it to the test with the model, too: one more number that calls `pop_back` on both.
:::

**3.** Why does `Ring<T>` need `T: Send` to be `Send` itself? Give an example of what would go wrong.

:::answer
`Rc` counts its owners without any protection. If a `Ring<Rc<u32>>` could go to another thread, both threads could change the same counter at the same time. The result would be a wrong count, and then memory that's freed while somebody still uses it. `unsafe impl<T> Send for Ring<T>`, without the condition, would allow exactly that, in completely safe code.
:::

## The project so far

:::solution Cargo.toml
```toml
[package]
name = "cinderloop"
version = "0.1.0"
edition = "2024"

[dependencies]

[dev-dependencies]
proptest = "1.12.0"

[lints.rust]
unsafe_op_in_unsafe_fn = "deny"

[lints.clippy]
undocumented_unsafe_blocks = "deny"
```
:::

:::solution src/lib.rs
```rust
//! An async runtime, built from the ground up.

pub mod ring;
```
:::

:::solution src/ring.rs
```rust
//! A queue in one block of memory. When it reaches the end, it goes on at the start.

use std::alloc::{self, Layout};
use std::fmt;
use std::marker::PhantomData;
use std::ptr::NonNull;

/// What must be true between any two calls:
/// - `block` has room for `cap` values and comes from the global allocator, or `cap` is 0.
///   For types without a size, nothing is ever allocated, and `cap` is `usize::MAX`.
/// - `head < cap`, or both are 0, and `len <= cap`.
/// - The `len` places from `head` on, going round at the end, hold a value. The others don't.
pub struct Ring<T> {
    block: NonNull<T>,
    cap: usize,
    head: usize,
    len: usize,
    owns: PhantomData<T>,
}

// SAFETY: a ring owns its values and shares nothing, like a `Vec`. So it may go wherever they may.
unsafe impl<T: Send> Send for Ring<T> {}
// SAFETY: with `&Ring<T>`, all one can get is `&T`.
unsafe impl<T: Sync> Sync for Ring<T> {}

impl<T> Ring<T> {
    const NO_SIZE: bool = size_of::<T>() == 0;

    pub const fn new() -> Self {
        Ring {
            block: NonNull::dangling(),
            cap: if Self::NO_SIZE { usize::MAX } else { 0 },
            head: 0,
            len: 0,
            owns: PhantomData,
        }
    }

    pub const fn len(&self) -> usize {
        self.len
    }

    pub const fn is_empty(&self) -> bool {
        self.len == 0
    }

    /// The place of the value number `n`, counted from the front.
    fn place(&self, n: usize) -> usize {
        let until_end = self.cap - self.head;
        if n < until_end {
            self.head + n
        } else {
            n - until_end
        }
    }

    pub fn push_back(&mut self, value: T) {
        if self.len == self.cap {
            self.grow();
        }
        let place = self.place(self.len);
        // SAFETY: `len < cap`, so `place` is inside the block, and it's free.
        unsafe { self.block.add(place).write(value) };
        self.len += 1;
    }

    pub fn pop_front(&mut self) -> Option<T> {
        if self.len == 0 {
            return None;
        }
        let place = self.head;
        self.head = self.place(1);
        self.len -= 1;
        // SAFETY: there was a value at `head`. From now on, the place counts as free,
        // so nobody reads it a second time.
        Some(unsafe { self.block.add(place).read() })
    }

    /// Where the values are, in order, in one or two pieces.
    fn parts(&self) -> (NonNull<[T]>, NonNull<[T]>) {
        let first = self.len.min(self.cap - self.head);
        // SAFETY: `head` is inside the block, or both are 0.
        let start = unsafe { self.block.add(self.head) };
        (
            NonNull::slice_from_raw_parts(start, first),
            NonNull::slice_from_raw_parts(self.block, self.len - first),
        )
    }

    /// The values in order, in one or two pieces.
    pub fn as_slices(&self) -> (&[T], &[T]) {
        let (first, second) = self.parts();
        // SAFETY: all these places hold values, and they can't change as long as `self` is borrowed.
        unsafe { (first.as_ref(), second.as_ref()) }
    }

    pub fn iter(&self) -> impl Iterator<Item = &T> {
        let (first, second) = self.as_slices();
        first.iter().chain(second)
    }

    pub fn clear(&mut self) {
        let (first, second) = self.parts();
        // First forget them, then drop them. If a `drop` panics, some values are never dropped,
        // but none is dropped twice.
        self.head = 0;
        self.len = 0;
        // SAFETY: these were all the values, and nobody else can reach them any more.
        unsafe {
            first.drop_in_place();
            second.drop_in_place();
        }
    }

    /// Moves everything into a block that's twice as large.
    #[cold]
    fn grow(&mut self) {
        assert!(!Self::NO_SIZE, "too many values");
        let cap = (self.cap * 2).max(4);
        let layout = Layout::array::<T>(cap).expect("too many values");
        // SAFETY: the layout isn't empty: `cap` is at least 4, and `T` has a size.
        let block = unsafe { alloc::alloc(layout) };
        let Some(block) = NonNull::new(block.cast::<T>()) else {
            alloc::handle_alloc_error(layout)
        };
        let (first, second) = self.parts();
        // SAFETY: the new block is larger than both parts together, and it's not the old one.
        unsafe {
            block.copy_from_nonoverlapping(first.cast(), first.len());
            let rest = block.add(first.len());
            rest.copy_from_nonoverlapping(second.cast(), second.len());
        }
        self.free_block();
        self.block = block;
        self.cap = cap;
        self.head = 0;
    }

    /// Gives the block back. The values in it have to be moved or dropped already.
    fn free_block(&mut self) {
        if self.cap > 0 && !Self::NO_SIZE {
            let layout = Layout::array::<T>(self.cap).expect("it worked in `grow`");
            // SAFETY: `grow` allocated the block with this very layout.
            unsafe { alloc::dealloc(self.block.as_ptr().cast(), layout) };
            self.cap = 0;
        }
    }
}

impl<T> Drop for Ring<T> {
    fn drop(&mut self) {
        self.clear();
        self.free_block();
    }
}

impl<T> Default for Ring<T> {
    fn default() -> Self {
        Ring::new()
    }
}

impl<T: fmt::Debug> fmt::Debug for Ring<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_list().entries(self.iter()).finish()
    }
}
```
:::

:::solution tests/ring.rs
```rust
use cinderloop::ring::Ring;
use proptest::prelude::*;
use std::cell::Cell;
use std::collections::VecDeque;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::rc::Rc;

/// Counts how often it's dropped, and panics if it's told to.
struct Noisy<'a> {
    drops: &'a Cell<u32>,
    panics: bool,
}

impl Drop for Noisy<'_> {
    fn drop(&mut self) {
        self.drops.set(self.drops.get() + 1);
        if self.panics {
            panic!("no");
        }
    }
}

#[test]
fn every_value_is_dropped_once() {
    let drops = Cell::new(0);
    let quiet = || Noisy {
        drops: &drops,
        panics: false,
    };
    let mut ring = Ring::new();
    for _ in 0..10 {
        ring.push_back(quiet());
    }
    drop(ring.pop_front());
    assert_eq!(drops.get(), 1);
    ring.clear();
    assert_eq!(drops.get(), 10);
    ring.push_back(quiet());
    drop(ring);
    assert_eq!(drops.get(), 11);
}

#[test]
fn a_panic_while_dropping_drops_nothing_twice() {
    let drops = Cell::new(0);
    let mut ring = Ring::new();
    for n in 0..4 {
        ring.push_back(Noisy {
            drops: &drops,
            panics: n == 1,
        });
    }
    assert!(catch_unwind(AssertUnwindSafe(|| ring.clear())).is_err());
    drop(ring);
    assert_eq!(drops.get(), 4);
}

#[test]
fn values_without_a_size_need_no_memory() {
    let mut ring = Ring::new();
    for _ in 0..100 {
        ring.push_back(());
        ring.push_back(());
        ring.pop_front();
    }
    assert_eq!(ring.iter().count(), 100);
}

/// Compiles only if a ring of long-lived values can be used as one of short-lived values.
#[test]
fn it_is_as_flexible_as_a_vec() {
    fn shorter<'a>(ring: Ring<&'static str>, _: &'a str) -> Ring<&'a str> {
        ring
    }
    let text = String::from("ember");
    assert!(shorter(Ring::new(), &text).is_empty());
    fn send<T: Send + Sync>(_: T) {}
    send(Ring::<String>::new());
}

proptest! {
    #![proptest_config(ProptestConfig {
        cases: if cfg!(miri) { 20 } else { 1000 },
        failure_persistence: None,
        ..ProptestConfig::default()
    })]

    #[test]
    fn it_behaves_like_the_one_in_std(steps in prop::collection::vec(0..20u8, 0..200)) {
        let mut ring = Ring::new();
        let mut model = VecDeque::new();
        for (n, step) in steps.into_iter().enumerate() {
            match step {
                0 => {
                    ring.clear();
                    model.clear();
                }
                1..9 => prop_assert_eq!(ring.pop_front(), model.pop_front()),
                _ => {
                    // A value on the heap, so that Miri sees every mistake with it.
                    let value = Rc::new(n);
                    ring.push_back(Rc::clone(&value));
                    model.push_back(value);
                }
            }
            prop_assert_eq!(ring.len(), model.len());
            prop_assert!(ring.iter().eq(&model));
        }
    }
}
```
:::

## Self-check

> [!CHECK]
> - Which sentence of the invariant does `pop_front` rely on?
> - Why is a leak better than dropping twice?
> - What's wrong with a pointer that came from a `&` and is used for writing?
> - What does Miri tell you when it finds nothing?

## Checkpoint

You've built a container from raw memory, and you can give a reason for every dangerous line. So far, only one thread has touched it. In [F3.2](/tracks/rust-full-scale/f3-2-without-a-lock), two threads share a queue, without a lock.
