---
title: "F2.2: Ten thousand clients"
group: "Level 2: Running (emberwire)"
summary: "One task for each client, one lock for the data, and a limit for everything: how many come in, how long they may be silent, and how much answer may pile up. Then find a slowdown that no test shows."
tags: [rust, networking, performance]
---
## What you'll build

The same server, for everybody at once. Nothing changes on the outside, except for the numbers:

```text
9000 clients connected and served: 49 MB of memory in all, 5 KB for each
50 clients, one request at a time:   about 130,000 requests a second
50 clients, 16 at a time:          over 2,000,000 requests a second
```

## What you'll learn

- Turning a loop over one client into a task for each
- Sharing data behind a `Mutex`, and why the lock may never be held at an `await`
- Limits that keep one client from hurting the others
- Back pressure: not answering faster than somebody reads
- Finding out where the time goes when every test is green

## The plan

A thread needs memory of its own, and switching between threads takes time. A **task** is just the state of one conversation, a few hundred bytes, and `tokio` runs thousands of them on a few threads. Whenever a task has to wait, its thread takes the next one. [The async reference](/rust-reference/async) explains the basics, and [uptime](/tracks/rust-tools/r06-uptime) uses them in a small project.

The protocol, the commands and the data stay as they are. That's what F2.1 was for. Two files are new: `server.rs` lets clients in, and `conn.rs` talks to one of them.

## Step 1: let them in

```bash
cargo add tokio -F rt-multi-thread,net,io-util,time,sync,macros
```

```rust
/// Serves clients for ever.
pub async fn serve(listener: TcpListener, limits: Limits) {
    let places = Arc::new(Semaphore::new(limits.clients));
    let shared = Arc::new(Shared {
        db: Mutex::default(),
        limits,
    });
    loop {
        let mut stream = match listener.accept().await {
            Ok((stream, _)) => stream,
            Err(error) => {
                // Usually too many open files. Going round at full speed wouldn't help.
                eprintln!("can't accept a client: {error}");
                sleep(Duration::from_millis(100)).await;
                continue;
            }
        };
        let shared = Arc::clone(&shared);
        let place = Arc::clone(&places).try_acquire_owned();
        tokio::spawn(async move {
            let Ok(_place) = place else {
                let sorry = stream.write_all(b"-ERR max number of clients reached\r\n");
                let _ = timeout(Duration::from_secs(1), sorry).await;
                return;
            };
            if let Err(error) = conn::talk(stream, &shared).await
                && error.kind() != io::ErrorKind::ConnectionReset
            {
                eprintln!("client gone: {error}");
            }
        });
    }
}
```

Three decisions are in here:

- **A limit on clients.** A `Semaphore` has a number of places. `try_acquire_owned` takes one or fails at once. The place moves into the task and is given back when the task ends, however it ends.
- **Tell them.** Whoever comes too late gets a sentence, and not just a closed connection. That sentence has a time limit of its own, because a client that doesn't read it would otherwise keep its task alive.
- **`accept` can fail**, most often because the process has too many files open. The connection stays in the queue then, so trying again at once would fail again, a million times a second. A short pause is all it takes.

## Step 2: talk to one

```rust
//! One client.

use crate::resp::Reply;
use crate::server::Shared;
use crate::{Progress, answer};
use std::io;
use std::sync::PoisonError;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpStream;
use tokio::time::timeout;

/// Room for each read. Without it, `read_buf` makes room for only 64 bytes.
const CHUNK: usize = 16 * 1024;

/// Buffers that grew larger than this for one big request are given back.
const KEEP: usize = 256 * 1024;

/// Talks to one client until it leaves.
pub(crate) async fn talk(mut stream: TcpStream, shared: &Shared) -> io::Result<()> {
    stream.set_nodelay(true)?;
    let mut input = Vec::new();
    let mut out = Vec::new();
    let mut need = 1;
    loop {
        while input.len() < need {
            input.reserve(CHUNK);
            let read = stream.read_buf(&mut input);
            if timeout(shared.limits.idle, read).await?? == 0 {
                return Ok(());
            }
        }
        // The lock is gone before anything waits for the network.
        let progress = {
            let mut db = shared.db.lock().unwrap_or_else(PoisonError::into_inner);
            answer(&input, &mut db, &mut out)
        };
        let Progress { used, need: more } = match progress {
            Ok(progress) => progress,
            Err(error) => {
                out.error(&format!("ERR {error}"));
                return timeout(shared.limits.write, stream.write_all(&out)).await?;
            }
        };
        timeout(shared.limits.write, stream.write_all(&out)).await??;
        out.clear();
        input.drain(..used);
        need = more;
        if need < KEEP {
            input.shrink_to(KEEP);
            out.shrink_to(KEEP);
        }
    }
}
```

Every `await` on the network has a time limit. A client that says nothing for five minutes is disconnected, and so is one that doesn't accept its answer within ten seconds. Without the first limit, connections from machines that were switched off would stay for ever, because nobody ever tells you that they're gone.

## Step 3: one lock, never held for long

All tasks use the same `Db`, so it's behind a `Mutex`. It's the ordinary one from the standard library and not the one from `tokio`. That's right as long as it's locked only for a moment, and here it's a few microseconds, for all the requests that have arrived together.

What must not happen is this:

```rust
// does not compile
let db = db.lock().unwrap();
let _ = stream.write_all(&db).await;
```

```text
error: future cannot be sent between threads safely
    = help: within `impl Future<Output = ()>`, the trait `Send` is not implemented for `std::sync::MutexGuard<'_, Vec<u8>>`
note: future is not `Send` as this value is used across an await
```

While the task waits for a slow client, it would keep the lock, and *everybody* would wait for that client. The compiler refuses it here, because `tokio::spawn` may move a task to another thread, and a lock has to be opened by the thread that closed it. So a rule about threads saves you from a mistake about time.

`tokio::sync::Mutex` would compile. It's a trap: the message is gone, and the problem isn't.

> [!NOTE]
> `unwrap_or_else(PoisonError::into_inner)`: when a thread panics while it holds a lock, the lock is "poisoned", and `lock` returns an `Err` from then on. For us, one failed request shouldn't stop all the others, so we take the data anyway. That's fine only because no command leaves the data half-changed.

## Step 4: enough is enough

Practice 3 of the last lesson asked about a client that wants 700 answers of 1 MB. Here's what a client does that asks 600 times, with 13 KB in all, and never reads:

```text
without a limit:   4 MB before, 576 MB after
with a limit:      4 MB before,   5 MB after
```

A dozen such clients, and the machine is out of memory. No rule of the protocol was broken. They only read slowly.

The limit is one line in `answer`:

```rust
/// Answers the requests in `input`, until there is no whole one left or `out` is full.
pub fn answer(input: &[u8], db: &mut Db, out: &mut Vec<u8>) -> Result<Progress, ProtocolError> {
    let mut used = 0;
    while out.len() < ENOUGH {
        match resp::parse(&input[used..])? {
            Parsed::Request { args, used: len } => {
                used += len;
                match Command::parse(&args) {
                    Ok(command) => db.run(&command, out),
                    Err(error) => out.error(&error.to_string()),
                }
            }
            Parsed::Incomplete { need } => return Ok(Progress { used, need }),
        }
    }
    Ok(Progress { used, need: 0 })
}
```

After 64 KB of answers, it stops and sends. `need: 0` says "I'm not finished, ask again right away". And because the next requests are only looked at *after* `write_all` is done, a client that doesn't read gets nothing more. Its requests stay in the network's buffers, those fill up, and then the *client* can't send any more. This chain is called **back pressure**: whoever is slow slows down himself, and nobody else.

> [!INTERVIEW]
> *"How can a slow client bring down a server?"* By making the server keep something for it: answers in memory, a thread, a lock, a file handle. Then say which limit is there for each. If you can't name one, you've found the hole.

## Break it: the read that's too small

All tests passed, so the next thing to do was to compare it with the simple server from F2.1. On one thread, with 16 requests at a time:

```text
F2.1, one client, 50 at a time:     1,165,000 requests a second
F2.2, first version, 16 at a time:    223,000 requests a second
```

The asynchronous version was five times *slower*. Tokio isn't that expensive, so something else had to be wrong. The number of reads gave it away: there were far too many of them. The first version looked like this:

```rust
let mut input = Vec::new();
stream.read_buf(&mut input).await?;
```

`read_buf` reads into the free room behind the data. An empty `Vec` has none, so `read_buf` makes some, and the amount is **64 bytes**. That's enough for one small request. It's answered and removed, the buffer is almost empty again, and so it never has a reason to grow. Sixteen requests are about 700 bytes, so each batch took more than ten reads and as many rounds through everything. One line fixes it:

```rust
input.reserve(CHUNK);
```

```text
before:    223,000 requests a second
after:   2,540,000 requests a second
```

Eleven times as fast, from one line, and no test could have shown it. Everything was *correct* before.

> [!TIP]
> Always have a number to compare with: an older version, a simpler one, or another program. "130,000 a second" sounds great on its own. You only see that something is wrong when a simpler program does better.

For comparison, the real Redis 7.0 on the same machine did 1,430,000 with 16 at a time. That doesn't make ours the better server. Redis checks memory limits, access rights and dozens of data types on the way, and we don't. It does show that nothing in our way is badly wrong.

One more thing in these numbers is worth knowing. With one thread or with four, the result was about the same. The time goes into the network, and into waiting for the one lock. Splitting the data into 16 parts with a lock each would help only if the commands took long, and ours don't. It's also why Redis got along with a single thread for so many years.

## Practice

**1.** The semaphore could also be used with `acquire_owned().await`, which waits until a place is free. What would be different for a client that comes too late?

:::answer
It would be connected and get no answer, for as long as the others stay. For a person that looks like "the server hangs", and for you nothing shows that there's a limit at all. With `try_acquire`, it hears at once what's wrong. Waiting is right when places become free quickly, for example with a limit on uploads that run at the same time.
:::

**2.** Add `MGET key key ...`, which answers with a list of values.

:::solution
```rust
Command::GetMany(keys) => {
    out.array(keys.len());
    for key in keys {
        match self.values.get(*key) {
            Some(value) => out.bulk(value),
            None => out.nil(),
        }
    }
}
```

Think of the limit of 64 KB. It's checked between two commands, and this is one command. With 10,000 keys of 8 MB, one single `MGET` collects 80 GB. A real server needs a limit here as well: count while you write, and answer with an error if it's too much.
:::

**3.** Why does `talk` shrink its buffers when they've grown?

:::answer
A `Vec` keeps its memory when it's emptied. After one single value of 8 MB, a connection that says only `PING` from then on would hold 8 MB for as long as it's open. With 10,000 connections, that's 80 GB for nothing.
:::

## The project so far

`command.rs`, `db.rs` and `resp.rs` stay as they were.

:::solution src/lib.rs
```rust
//! A server that speaks Redis's protocol.

pub mod command;
mod conn;
pub mod db;
pub mod resp;
pub mod server;

use command::Command;
use db::Db;
use resp::{Parsed, ProtocolError, Reply};

/// Stop answering and send, once this much is waiting.
const ENOUGH: usize = 64 * 1024;

/// How far `answer` got.
#[derive(Debug, PartialEq)]
pub struct Progress {
    /// These bytes of the input are done.
    pub used: usize,
    /// So much has to be there before it's worth asking again. 0 if there's more to do right now.
    pub need: usize,
}

/// Answers the requests in `input`, until there is no whole one left or `out` is full.
pub fn answer(input: &[u8], db: &mut Db, out: &mut Vec<u8>) -> Result<Progress, ProtocolError> {
    let mut used = 0;
    while out.len() < ENOUGH {
        match resp::parse(&input[used..])? {
            Parsed::Request { args, used: len } => {
                used += len;
                match Command::parse(&args) {
                    Ok(command) => db.run(&command, out),
                    Err(error) => out.error(&error.to_string()),
                }
            }
            Parsed::Incomplete { need } => return Ok(Progress { used, need }),
        }
    }
    Ok(Progress { used, need: 0 })
}
```
:::

:::solution src/server.rs
```rust
//! Takes clients in, up to a limit.

use crate::conn;
use crate::db::Db;
use std::io;
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tokio::io::AsyncWriteExt;
use tokio::net::TcpListener;
use tokio::sync::Semaphore;
use tokio::time::{sleep, timeout};

#[derive(Debug, Clone)]
pub struct Limits {
    pub clients: usize,
    /// How long a client may say nothing.
    pub idle: Duration,
    /// How long a client may take to accept an answer.
    pub write: Duration,
}

impl Default for Limits {
    fn default() -> Self {
        Limits {
            clients: 10_000,
            idle: Duration::from_secs(300),
            write: Duration::from_secs(10),
        }
    }
}

/// What all clients share.
pub(crate) struct Shared {
    pub db: Mutex<Db>,
    pub limits: Limits,
}

/// Serves clients for ever.
pub async fn serve(listener: TcpListener, limits: Limits) {
    let places = Arc::new(Semaphore::new(limits.clients));
    let shared = Arc::new(Shared {
        db: Mutex::default(),
        limits,
    });
    loop {
        let mut stream = match listener.accept().await {
            Ok((stream, _)) => stream,
            Err(error) => {
                // Usually too many open files. Going round at full speed wouldn't help.
                eprintln!("can't accept a client: {error}");
                sleep(Duration::from_millis(100)).await;
                continue;
            }
        };
        let shared = Arc::clone(&shared);
        let place = Arc::clone(&places).try_acquire_owned();
        tokio::spawn(async move {
            let Ok(_place) = place else {
                let sorry = stream.write_all(b"-ERR max number of clients reached\r\n");
                let _ = timeout(Duration::from_secs(1), sorry).await;
                return;
            };
            if let Err(error) = conn::talk(stream, &shared).await
                && error.kind() != io::ErrorKind::ConnectionReset
            {
                eprintln!("client gone: {error}");
            }
        });
    }
}
```
:::

:::solution src/main.rs
```rust
use emberwire::server::{Limits, serve};
use std::io;
use tokio::net::TcpListener;

#[tokio::main]
async fn main() -> io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:6380").await?;
    println!("listening on {}", listener.local_addr()?);
    serve(listener, Limits::default()).await;
    Ok(())
}
```
:::

:::solution tests/server.rs
```rust
#![allow(clippy::unwrap_used)]

use emberwire::server::{Limits, serve};
use std::net::SocketAddr;
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::time::timeout;

async fn start(limits: Limits) -> SocketAddr {
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let address = listener.local_addr().unwrap();
    tokio::spawn(serve(listener, limits));
    address
}

async fn send(stream: &mut TcpStream, line: &str) {
    let mut request = format!("*{}\r\n", line.split(' ').count());
    for word in line.split(' ') {
        request += &format!("${}\r\n{word}\r\n", word.len());
    }
    stream.write_all(request.as_bytes()).await.unwrap();
}

/// Reads exactly this answer, or fails.
async fn expect(stream: &mut TcpStream, answer: &str) {
    let mut buffer = vec![0; answer.len()];
    let read = timeout(Duration::from_secs(5), stream.read_exact(&mut buffer));
    read.await.expect("no answer").unwrap();
    assert_eq!(String::from_utf8_lossy(&buffer), answer);
}

/// Reads until the server hangs up.
async fn rest(stream: &mut TcpStream) -> String {
    let mut text = String::new();
    let read = timeout(Duration::from_secs(5), stream.read_to_string(&mut text));
    read.await.expect("still connected").unwrap();
    text
}

#[tokio::test]
async fn a_silent_client_does_not_keep_others_waiting() {
    let address = start(Limits::default()).await;
    let mut silent = TcpStream::connect(address).await.unwrap();
    silent.write_all(b"*2\r\n$3\r\nGE").await.unwrap();
    let mut other = TcpStream::connect(address).await.unwrap();
    send(&mut other, "SET a 1").await;
    expect(&mut other, "+OK\r\n").await;
    silent.write_all(b"T\r\n$1\r\na\r\n").await.unwrap();
    expect(&mut silent, "$1\r\n1\r\n").await;
}

#[tokio::test(flavor = "multi_thread")]
async fn no_count_is_lost() {
    let address = start(Limits::default()).await;
    let clients: Vec<_> = (0..20)
        .map(|_| {
            tokio::spawn(async move {
                let mut stream = TcpStream::connect(address).await.unwrap();
                for _ in 0..100 {
                    send(&mut stream, "INCR n").await;
                    while stream.read_u8().await.unwrap() != b'\n' {}
                }
            })
        })
        .collect();
    for client in clients {
        client.await.unwrap();
    }
    let mut stream = TcpStream::connect(address).await.unwrap();
    send(&mut stream, "GET n").await;
    expect(&mut stream, "$4\r\n2000\r\n").await;
}

#[tokio::test]
async fn limits_hold() {
    let address = start(Limits {
        clients: 1,
        idle: Duration::from_millis(200),
        ..Limits::default()
    })
    .await;
    let mut first = TcpStream::connect(address).await.unwrap();
    send(&mut first, "PING").await;
    expect(&mut first, "+PONG\r\n").await;
    let mut second = TcpStream::connect(address).await.unwrap();
    assert_eq!(
        rest(&mut second).await,
        "-ERR max number of clients reached\r\n"
    );
    // The first one says nothing for too long, and its place is free again.
    assert_eq!(rest(&mut first).await, "");
    let mut third = TcpStream::connect(address).await.unwrap();
    send(&mut third, "PING").await;
    expect(&mut third, "+PONG\r\n").await;
}

#[tokio::test]
async fn nonsense_is_answered_and_then_hung_up_on() {
    let address = start(Limits::default()).await;
    let mut stream = TcpStream::connect(address).await.unwrap();
    stream.write_all(b"GET / HTTP/1.1\r\n\r\n").await.unwrap();
    let mut first = [0; 44];
    stream.read_exact(&mut first).await.unwrap();
    assert_eq!(
        &first[..],
        b"-ERR Protocol error: expected '*', got 'G'\r\n".as_slice()
    );
}
```
:::

:::solution Changes in tests/protocol.rs
`answer` returns a `Progress` now, so `talk` checks `progress.used`. And there's a new test:

```rust
fn a_full_buffer_is_sent_before_the_rest_is_answered() {
    let mut input = request(&[b"SET", b"big", &[b'x'; 50_000]]);
    (0..100).for_each(|_| input.extend(request(&[b"GET", b"big"])));
    let mut out = Vec::new();
    let progress = answer(&input, &mut Db::default(), &mut out).unwrap();
    assert_eq!(progress.need, 0);
    assert!(out.len() < 150_000, "{} bytes", out.len());
}
```
:::

## Self-check

> [!CHECK]
> - What does the compiler say when a lock is held at an `await`, and what's the real danger?
> - Which four limits does one client run into, and what would happen without each?
> - How does a slow reader slow down only itself?
> - The server was slow, and every test was green. What showed the problem?

## Checkpoint

`emberwire` serves thousands of clients in a few megabytes, and none of them can take the server down by being slow, silent or greedy. Next, [F2.3](/tracks/rust-full-scale/f2-3-time) adds something that sounds harmless: values that disappear by themselves.
