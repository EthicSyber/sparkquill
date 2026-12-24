---
title: "F3.5: The clock and the network"
group: "Level 3: Engine (cinderloop)"
summary: "One thread waits for thousands of sockets and timers at once. Ask the system the right question, handle an answer that comes only once, and build sleep, timeout and TCP on top."
tags: [rust, networking]
---
## What you'll build

Everything that a server needs:

```rust
let listener = TcpListener::bind("127.0.0.1:7000")?;
loop {
    let (stream, _) = listener.accept().await?;
    spawn(async move {
        let mut buffer = [0; 4096];
        while let Ok(Ok(len @ 1..)) = timeout(MINUTE, stream.read(&mut buffer)).await {
            stream.write_all(&buffer[..len]).await?;
        }
        Ok::<_, io::Error>(())
    });
}
```

That's an echo server for as many clients as you like, and it's running on *your* runtime.

## What you'll learn

- How one thread can wait for ten thousand sockets
- "Ready" and "done", two ways to talk to an operating system
- **Edge triggered**: news that's told only once, and what you must do about it
- Timers in a sorted map, and waking up a sleeper that sleeps too long
- Keeping a promise to a crate with `unsafe` functions

```bash
cargo add polling socket2 libc@0.2
```

## The plan

Normally, `read` waits until something comes, and it blocks the whole thread. A socket can be switched to **non-blocking**. Then `read` returns at once, and if there's nothing, it says `WouldBlock`.

And when is it worth trying again? Asking all the time would waste a processor. So the system offers one call that waits for *many* sockets at once and says which of them have news. On Linux it's called `epoll`, and on macOS and BSD `kqueue`. The crate `polling` gives both the same face, so your runtime works on your laptop and on the server.

That makes a **driver**: a thread that does nothing but this.

```text
task: read ─▶ WouldBlock ─▶ leave the waker with the driver ─▶ Pending
                                                 │
driver: wait for all sockets and the next timer ─┴─▶ news! ─▶ wake
```

You can watch it with `strace`: when nothing happens, there's one thread in `epoll_wait`, and all the others sleep.

## Step 1: what the driver knows

```rust
pub(crate) struct Driver {
    poller: Poller,
    sockets: Mutex<HashMap<usize, Arc<Socket>>>,
    /// The next one to ring is always the first.
    timers: Mutex<BTreeMap<TimerKey, Waker>>,
    next_socket: AtomicUsize,
    next_timer: AtomicU64,
    closed: AtomicBool,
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
```

Each socket has two directions, because one task may read while another one writes. Each direction has a waker and a small flag, `ready`. The flag is what this lesson is about.

## Step 2: one round

```rust
/// Waits and wakes, until it's closed. It has a thread of its own.
pub fn work(&self) {
    let mut events = Events::new();
    while !self.closed.load(Ordering::Acquire) {
        let first = lock(&self.timers).first_key_value().map(|(key, _)| key.0);
        let pause = first.map(|at| at.saturating_duration_since(Instant::now()));
        events.clear();
        if let Err(error) = self.poller.wait(&mut events, pause) {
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
}
```

How long may it sleep? Until the first timer rings, and without a timer for as long as it likes. All the network's news ends the wait earlier.

## Step 3: try first, then wait

```rust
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
```

`Edge` mode tells you about a *change*: "something has arrived". It tells you **once**. If you don't read all of it, there won't be a second message, because from the system's point of view, nothing has changed since then. The other mode, level triggered, repeats its message for as long as there's something to read. That's easier to use, but the driver would be told again and again about sockets that nobody is reading right now.

So there are two rules, and both are in this function:

1. **Always try first.** Never wait for news before trying. The data may have been there for a long time.
2. **After `WouldBlock`, look at the flag before you sleep.**

You know the second one. It's the lost wake-up from F3.3, in new clothes.

## Break it: without the flag

What if we just leave the waker there after `WouldBlock`?

```text
task                                   driver
read: WouldBlock
                                       news! is anybody waiting? no
leaves the waker
Pending ... and the news won't come again
```

Here is the test with 200 clients and 50 rounds each, thirty times in a row:

```text
without the flag:   9 of 30 runs hang
with the flag:      0 of 30
```

In 21 of 30 runs, everything was fine! That's what makes these bugs so expensive. They pass on your machine, and they pass in CI if you press the button again.

With the flag, the driver writes "there was news" when nobody is there. `poll` finds it, resets it, and simply tries again.

> [!TIP]
> When a test "sometimes" hangs, don't run it again. It has just found something. Run it a hundred times in a loop, and count.

## Step 4: promises to `polling`

```rust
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
```

`add_with_mode` is an `unsafe fn`. Its documentation says why: the socket must be deleted from the poller before it's closed. Otherwise the system could give the same number to a *new* socket, and we'd get news about a stranger.

How do you keep such a promise in a program where every task can end at any moment? With a type. `Watched` owns the socket, and its `Drop` deletes it first. Rust runs `drop` of the outer value before the fields go. So the order is guaranteed, whatever happens, and the `SAFETY` comment can point to it.

## Step 5: the clock

```rust
pub struct Sleep {
    key: TimerKey,
    driver: Arc<Driver>,
}

impl Future for Sleep {
    type Output = ();

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        // First set it, then look at the clock: the other way round, it could ring in between.
        self.driver.set_timer(self.key, cx.waker().clone());
        if Instant::now() >= self.key.0 {
            return Poll::Ready(());
        }
        Poll::Pending
    }
}

impl Drop for Sleep {
    fn drop(&mut self) {
        self.driver.remove_timer(self.key);
    }
}
```

The timers are in a `BTreeMap`, sorted by time, as in F2.3. The key is the moment and a number, since two timers can be due at the same moment.

```rust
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
        let _ = self.poller.notify();
    }
}
```

The driver may be asleep, and it has decided to wake up in a minute. Now somebody sets a timer for a millisecond. So whenever a timer is the new *first* one, the driver has to be woken. `notify` does that. If the driver isn't asleep yet, it's remembered, so there's no gap here either.

When a `Sleep` is dropped, its timer is removed. That's not a detail: `timeout` around each `read` sets a timer for a minute, and it's nearly always dropped after a millisecond. With 100,000 requests a second, 6 million dead timers would pile up in that minute.

```rust
/// Drops the future if it isn't done in time.
pub async fn timeout<F: Future>(time: Duration, future: F) -> Result<F::Output, Elapsed> {
    let (mut future, mut sleep) = (pin!(future), pin!(sleep(time)));
    poll_fn(|cx| {
        if let Poll::Ready(output) = future.as_mut().poll(cx) {
            return Poll::Ready(Ok(output));
        }
        sleep.as_mut().poll(cx).map(|()| Err(Elapsed))
    })
    .await
}
```

There it is: `timeout`, in ten lines. Two futures in turns, and whoever is first wins. The other one is dropped.

## Step 6: TCP

With `Watched`, the network is nearly nothing:

```rust
    /// Returns how much was read. 0 means that the other side has finished.
    pub async fn read(&self, buffer: &mut [u8]) -> io::Result<usize> {
        self.0.read(|mut stream| stream.read(buffer)).await
    }

    /// Not cancel safe: if it's dropped, nobody knows how much was written.
    pub async fn write_all(&self, mut bytes: &[u8]) -> io::Result<()> {
        while !bytes.is_empty() {
            match self.0.write(|mut stream| stream.write(bytes)).await? {
                0 => return Err(ErrorKind::WriteZero.into()),
                written => bytes = &bytes[written..],
            }
        }
        Ok(())
    }
}
```

The most complicated part is `connect`. It takes as long as a trip round the world, and it mustn't block. So it's started, the system says "in progress", and it's done when the socket can be *written to*. Whether it worked is a separate question, and you have to ask it with `take_error`:

```rust
pub async fn connect(address: SocketAddr) -> io::Result<Self> {
    let socket = Socket::new(
        Domain::for_address(address),
        Type::STREAM,
        Some(Protocol::TCP),
    )?;
    socket.set_nonblocking(true)?;
    let started = socket.connect(&SockAddr::from(address));
    let stream = TcpStream::new(socket.into())?;
    match started {
        // It has begun, and that's all we wanted.
        Err(error) if error.raw_os_error() == Some(libc::EINPROGRESS) => {}
        result => result?,
    }
    // It's done once it can be written to, or once there's an error.
    let is_connected = |socket: &net::TcpStream| {
        if let Some(error) = socket.take_error()? {
            return Err(error);
        }
        match socket.peer_addr() {
            Err(error) if error.kind() == ErrorKind::NotConnected => {
                Err(ErrorKind::WouldBlock.into())
            }
            result => result.map(drop),
        }
    };
    stream.0.write(is_connected).await?;
    Ok(stream)
}
```

Now a test in which both sides have to wait again and again. 20 MB go to the echo server and come back, at the same time, through buffers that hold much less:

```rust
fn a_large_text_goes_both_ways_at_once() {
    const SIZE: usize = 20_000_000;
    let runtime = Runtime::new(2).unwrap();
    runtime.block_on(async {
        let stream = TcpStream::connect(start_echo()).await.unwrap();
        let text: Vec<u8> = (0..SIZE).map(|n| (n / 7) as u8).collect();
        let sending = async { stream.write_all(&text).await.unwrap() };
        let receiving = async {
            let (mut got, mut buffer) = (Vec::new(), vec![0; 65536]);
            while got.len() < SIZE {
                let len = stream.read(&mut buffer).await.unwrap();
                got.extend_from_slice(&buffer[..len]);
            }
            got
        };
        let ((), got) = timeout(Duration::from_secs(20), join(sending, receiving))
            .await
            .expect("it got stuck");
        assert!(got == text);
    });
}
```

`join` lets one task do both directions. If it first sent everything and then read, it would hang for ever: the server's answers would fill all the buffers, then the server would stop reading, and then nobody could send any more. It's a deadlock with one task on each side.

> [!INTERVIEW]
> *"How does `epoll` help to serve ten thousand connections?"* The program doesn't ask each socket, it asks the system once: "which of these have news?". The answer has only those, so quiet connections cost nothing but a bit of memory. Then compare: a thread for each connection works as well up to a few thousand, and it's simpler. And if you want to go further, mention `io_uring`. There you hand over the work itself, and you're told when it's *done*, not when it's worth trying.

## Practice

**1.** The documentation of `accept` says "only one task at a time may wait here". What happens with two?

:::answer
Each direction has room for one waker. The second task overwrites the first one's, and the first is never woken again. `tokio` keeps a list of wakers in each socket for this. You could also say it with the type: with `&mut self`, it wouldn't be possible at all.
:::

**2.** Write an `Interval` that rings every 20 ms. What's the difference between that and `sleep(20 ms)` in a loop?

:::solution
```rust
/// Rings again and again, always the same time apart.
pub struct Interval {
    next: Instant,
    period: Duration,
}

impl Interval {
    pub fn new(period: Duration) -> Self {
        Interval {
            next: Instant::now(),
            period,
        }
    }

    pub async fn tick(&mut self) {
        sleep_until(self.next).await;
        self.next += self.period;
    }
}
```

In a loop with `sleep`, the time for the work is added each time, so it slowly drifts away. `Interval` counts from the *planned* moment. If one round takes too long, though, it catches up without a pause. That's the question from F2.3 about missed ticks, and now you'd have to decide it yourself.
:::

**3.** Files on a disk don't work with `epoll`. A file is always "ready", and `read` blocks anyway. What do runtimes do?

:::answer
They have extra threads just for that. `tokio::fs::read` sends the work to one of them, waits asynchronously for the result, and the threads for tasks stay free. That's why `tokio::fs` isn't faster than `std::fs`, and for many small files it's even slower. With `io_uring`, files work properly, too.
:::

## The project so far

:::solution src/driver.rs
```rust
//! Waits for everything that comes from outside: the network and the clock.

use polling::{Event, Events, PollMode, Poller};
use std::collections::{BTreeMap, HashMap};
use std::future::poll_fn;
use std::io::{self, ErrorKind};
use std::os::fd::{AsFd, AsRawFd};
use std::sync::atomic::{AtomicBool, AtomicU64, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::task::{Context, Poll, Waker};
use std::time::Instant;

pub(crate) struct Driver {
    poller: Poller,
    sockets: Mutex<HashMap<usize, Arc<Socket>>>,
    /// The next one to ring is always the first.
    timers: Mutex<BTreeMap<TimerKey, Waker>>,
    next_socket: AtomicUsize,
    next_timer: AtomicU64,
    closed: AtomicBool,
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
            closed: AtomicBool::new(false),
        })
    }

    /// Waits and wakes, until it's closed. It has a thread of its own.
    pub fn work(&self) {
        let mut events = Events::new();
        while !self.closed.load(Ordering::Acquire) {
            let first = lock(&self.timers).first_key_value().map(|(key, _)| key.0);
            let pause = first.map(|at| at.saturating_duration_since(Instant::now()));
            events.clear();
            if let Err(error) = self.poller.wait(&mut events, pause) {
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
    }

    pub fn close(&self) {
        self.closed.store(true, Ordering::Release);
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
            let _ = self.poller.notify();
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

:::solution src/time.rs
```rust
//! Waiting for a moment.

use crate::driver::{Driver, TimerKey};
use crate::runtime;
use std::future::poll_fn;
use std::pin::{Pin, pin};
use std::sync::Arc;
use std::task::{Context, Poll};
use std::time::{Duration, Instant};

pub fn sleep(time: Duration) -> Sleep {
    sleep_until(Instant::now() + time)
}

pub fn sleep_until(at: Instant) -> Sleep {
    let driver = runtime::driver();
    Sleep {
        key: driver.timer_key(at),
        driver,
    }
}

pub struct Sleep {
    key: TimerKey,
    driver: Arc<Driver>,
}

impl Future for Sleep {
    type Output = ();

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        // First set it, then look at the clock: the other way round, it could ring in between.
        self.driver.set_timer(self.key, cx.waker().clone());
        if Instant::now() >= self.key.0 {
            return Poll::Ready(());
        }
        Poll::Pending
    }
}

impl Drop for Sleep {
    fn drop(&mut self) {
        self.driver.remove_timer(self.key);
    }
}

#[derive(Debug, PartialEq)]
pub struct Elapsed;

impl std::fmt::Display for Elapsed {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("it took too long")
    }
}

impl std::error::Error for Elapsed {}

/// Drops the future if it isn't done in time.
pub async fn timeout<F: Future>(time: Duration, future: F) -> Result<F::Output, Elapsed> {
    let (mut future, mut sleep) = (pin!(future), pin!(sleep(time)));
    poll_fn(|cx| {
        if let Poll::Ready(output) = future.as_mut().poll(cx) {
            return Poll::Ready(Ok(output));
        }
        sleep.as_mut().poll(cx).map(|()| Err(Elapsed))
    })
    .await
}
```
:::

:::solution src/net.rs
```rust
//! TCP, for tasks.

use crate::driver::Watched;
use crate::runtime;
use socket2::{Domain, Protocol, SockAddr, Socket, Type};
use std::io::{self, ErrorKind, Read, Write};
use std::net::{self, SocketAddr, ToSocketAddrs};

pub struct TcpListener(Watched<net::TcpListener>);

impl TcpListener {
    pub fn bind(address: impl ToSocketAddrs) -> io::Result<Self> {
        let listener = net::TcpListener::bind(address)?;
        listener.set_nonblocking(true)?;
        Ok(TcpListener(Watched::new(listener, &runtime::driver())?))
    }

    pub fn local_addr(&self) -> io::Result<SocketAddr> {
        self.0.inner.local_addr()
    }

    /// Only one task at a time may wait here.
    pub async fn accept(&self) -> io::Result<(TcpStream, SocketAddr)> {
        let (stream, address) = self.0.read(net::TcpListener::accept).await?;
        Ok((TcpStream::new(stream)?, address))
    }
}

/// One task may read while another one writes.
pub struct TcpStream(Watched<net::TcpStream>);

impl TcpStream {
    fn new(stream: net::TcpStream) -> io::Result<Self> {
        stream.set_nonblocking(true)?;
        stream.set_nodelay(true)?;
        Ok(TcpStream(Watched::new(stream, &runtime::driver())?))
    }

    pub async fn connect(address: SocketAddr) -> io::Result<Self> {
        let socket = Socket::new(
            Domain::for_address(address),
            Type::STREAM,
            Some(Protocol::TCP),
        )?;
        socket.set_nonblocking(true)?;
        let started = socket.connect(&SockAddr::from(address));
        let stream = TcpStream::new(socket.into())?;
        match started {
            // It has begun, and that's all we wanted.
            Err(error) if error.raw_os_error() == Some(libc::EINPROGRESS) => {}
            result => result?,
        }
        // It's done once it can be written to, or once there's an error.
        let is_connected = |socket: &net::TcpStream| {
            if let Some(error) = socket.take_error()? {
                return Err(error);
            }
            match socket.peer_addr() {
                Err(error) if error.kind() == ErrorKind::NotConnected => {
                    Err(ErrorKind::WouldBlock.into())
                }
                result => result.map(drop),
            }
        };
        stream.0.write(is_connected).await?;
        Ok(stream)
    }

    /// Returns how much was read. 0 means that the other side has finished.
    pub async fn read(&self, buffer: &mut [u8]) -> io::Result<usize> {
        self.0.read(|mut stream| stream.read(buffer)).await
    }

    /// Not cancel safe: if it's dropped, nobody knows how much was written.
    pub async fn write_all(&self, mut bytes: &[u8]) -> io::Result<()> {
        while !bytes.is_empty() {
            match self.0.write(|mut stream| stream.write(bytes)).await? {
                0 => return Err(ErrorKind::WriteZero.into()),
                written => bytes = &bytes[written..],
            }
        }
        Ok(())
    }
}
```
:::

:::solution src/runtime.rs
```rust
//! Threads that run tasks.

use crate::driver::Driver;
use crate::future;
use crate::ring::Ring;
use crate::task::{JoinHandle, Run, Task};
use std::cell::RefCell;
use std::collections::HashMap;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError, Weak};
use std::thread;

/// What the threads share.
pub(crate) struct Pool {
    driver: Arc<Driver>,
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
    /// Starts so many threads for tasks, and one that waits for the network and the clock.
    pub fn new(threads: usize) -> std::io::Result<Self> {
        let pool = Arc::new(Pool {
            driver: Arc::new(Driver::new()?),
            queue: Mutex::default(),
            arrived: Condvar::new(),
            tasks: Mutex::default(),
            next_id: AtomicU64::new(0),
        });
        let driver = Arc::clone(&pool.driver);
        let thread = thread::Builder::new().name("cinderloop-io".into());
        let mut runtime = Runtime {
            pool,
            threads: vec![thread.spawn(move || driver.work())?],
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
        self.pool.driver.close();
        for thread in self.threads.drain(..) {
            let _ = thread.join();
        }
        self.pool.abort_all();
    }
}
```
:::

:::solution tests/net.rs
```rust
#![cfg(not(any(loom, miri)))] // Miri doesn't know enough about the network

use cinderloop::future::{join, yield_now};
use cinderloop::net::{TcpListener, TcpStream};
use cinderloop::time::{Elapsed, sleep, timeout};
use cinderloop::{Runtime, spawn};
use std::future::pending;
use std::io;
use std::net::SocketAddr;
use std::sync::mpsc;
use std::time::{Duration, Instant};

fn millis(n: u64) -> Duration {
    Duration::from_millis(n)
}

/// Sends everything back.
async fn echo(stream: TcpStream) -> io::Result<()> {
    let mut buffer = [0; 4096];
    loop {
        match stream.read(&mut buffer).await? {
            0 => return Ok(()),
            len => stream.write_all(&buffer[..len]).await?,
        }
    }
}

fn start_echo() -> SocketAddr {
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let address = listener.local_addr().unwrap();
    spawn(async move {
        loop {
            let (stream, _) = listener.accept().await.unwrap();
            spawn(echo(stream));
        }
    });
    address
}

#[test]
fn many_clients_get_their_own_bytes_back() {
    let runtime = Runtime::new(4).unwrap();
    runtime.block_on(async {
        let address = start_echo();
        let clients: Vec<_> = (0..200u8)
            .map(|n| {
                spawn(async move {
                    let stream = TcpStream::connect(address).await.unwrap();
                    for round in 0..50 {
                        let sent = [n, round, n ^ round];
                        stream.write_all(&sent).await.unwrap();
                        let (mut got, mut len) = ([0; 3], 0);
                        while len < 3 {
                            len += stream.read(&mut got[len..]).await.unwrap();
                        }
                        assert_eq!(got, sent);
                    }
                })
            })
            .collect();
        for client in clients {
            client.await.unwrap();
        }
    });
}

/// More than the system can hold, so both sides have to wait for each other again and again.
#[test]
fn a_large_text_goes_both_ways_at_once() {
    const SIZE: usize = 20_000_000;
    let runtime = Runtime::new(2).unwrap();
    runtime.block_on(async {
        let stream = TcpStream::connect(start_echo()).await.unwrap();
        let text: Vec<u8> = (0..SIZE).map(|n| (n / 7) as u8).collect();
        let sending = async { stream.write_all(&text).await.unwrap() };
        let receiving = async {
            let (mut got, mut buffer) = (Vec::new(), vec![0; 65536]);
            while got.len() < SIZE {
                let len = stream.read(&mut buffer).await.unwrap();
                got.extend_from_slice(&buffer[..len]);
            }
            got
        };
        let ((), got) = timeout(Duration::from_secs(20), join(sending, receiving))
            .await
            .expect("it got stuck");
        assert!(got == text);
    });
}

#[test]
fn nobody_there_is_an_error() {
    let runtime = Runtime::new(1).unwrap();
    runtime.block_on(async {
        // Bind, look at the port, and close again.
        let address = TcpListener::bind("127.0.0.1:0").unwrap().local_addr();
        let error = TcpStream::connect(address.unwrap()).await.err().unwrap();
        assert_eq!(error.kind(), io::ErrorKind::ConnectionRefused);
    });
}

#[test]
fn timers_ring_in_order() {
    let runtime = Runtime::new(2).unwrap();
    let (sender, receiver) = mpsc::channel();
    let start = Instant::now();
    runtime.block_on(async {
        let tasks = [60, 20, 40].map(|n| {
            let sender = sender.clone();
            spawn(async move {
                sleep(millis(n)).await;
                sender.send(n).unwrap();
            })
        });
        for task in tasks {
            task.await.unwrap();
        }
    });
    assert_eq!(receiver.try_iter().collect::<Vec<_>>(), [20, 40, 60]);
    assert!(start.elapsed() >= millis(60));
}

#[test]
fn a_time_limit_ends_what_takes_too_long() {
    let runtime = Runtime::new(1).unwrap();
    runtime.block_on(async {
        assert_eq!(timeout(millis(10), pending::<()>()).await, Err(Elapsed));
        assert_eq!(timeout(millis(10_000), yield_now()).await, Ok(()));
    });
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
libc = "0.2"
polling = "3.12.0"
socket2 = "0.6.7"

[dev-dependencies]
proptest = "1.12.0"

[target.'cfg(loom)'.dependencies]
loom = { version = "0.7.3", features = ["futures"] }

[lints.rust]
unsafe_op_in_unsafe_fn = "deny"
unexpected_cfgs = { level = "warn", check-cfg = ["cfg(loom)"] }

[lints.clippy]
undocumented_unsafe_blocks = "deny"
```
:::

`src/lib.rs` gets `mod driver;`, `pub mod net;` and `pub mod time;`. `tests/runtime.rs` starts with `#![cfg(not(any(loom, miri)))]` now, because Miri knows only a part of what the driver needs from the system.

## Self-check

> [!CHECK]
> - What does `WouldBlock` mean, and what do you do then?
> - Which two rules follow from "news is told only once"?
> - Why does setting a timer sometimes have to wake the driver?
> - How does `Watched` keep the promise that `polling` asks for?

## Checkpoint

Your runtime talks to the world. It's complete, and it isn't fast yet. In [F3.6](/tracks/rust-full-scale/f3-6-fast-and-proven), it competes with `tokio`, and level 2's server moves in.
